// 验收：画布比纸张贴图大时，纸张按原始比例平铺（canvas.paper.tile），不拉伸；不写 tile 的数据照旧铺满（v11 不受影响）。
import {execFileSync, spawnSync} from "node:child_process";
import {mkdtempSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {formatProblems, validateEpisode} from "../src/contract/validate";
import {paperTiles} from "../src/paper";
import {ROOT, readFixture} from "./support";

const minimal = () => ({
  layout: readFixture("minimal", "layout.json"),
  route: readFixture("minimal", "route.json"),
  words: readFixture("minimal", "words.json"),
});

describe("纸张平铺：格式", () => {
  it("tile 写宽高（正整数）合法", () => {
    const d = minimal();
    d.layout.canvas.paper.tile = {width: 3192, height: 1800};
    const r = validateEpisode(d);
    if (!r.ok) throw new Error(formatProblems(r.problems));
    expect(r.data.layout.canvas.paper.tile).toEqual({width: 3192, height: 1800});
  });

  it("tile 宽高不是正整数时报出位置", () => {
    const d = minimal();
    d.layout.canvas.paper.tile = {width: 0, height: 12.5};
    const r = validateEpisode(d);
    expect(r.ok).toBe(false);
    if (r.ok) return;
    const text = formatProblems(r.problems);
    expect(text).toMatch(/layout\.json › canvas\.paper\.tile\.width/);
    expect(text).toMatch(/layout\.json › canvas\.paper\.tile\.height/);
  });

  it("不写 tile 时数据里也没有 tile（v11 照旧铺满）", () => {
    const r = validateEpisode(minimal());
    if (!r.ok) throw new Error(formatProblems(r.problems));
    expect(r.data.layout.canvas.paper.tile).toBeUndefined();
  });
});

describe("纸张平铺：格子", () => {
  it("从 (0,0) 起按 tile 大小排满画布，最后一行一列可以超出画布", () => {
    const cells = paperTiles(22200, 3700, {width: 3192, height: 1800});
    expect(cells.length).toBe(7 * 3);
    expect(cells[0]).toEqual({x: 0, y: 0});
    expect(cells).toContainEqual({x: 6 * 3192, y: 2 * 1800});
    const maxX = Math.max(...cells.map((c) => c.x)) + 3192;
    const maxY = Math.max(...cells.map((c) => c.y)) + 1800;
    expect(maxX).toBeGreaterThanOrEqual(22200);
    expect(maxY).toBeGreaterThanOrEqual(3700);
  });

  it("画布正好是整数倍时不多出一行一列", () => {
    expect(paperTiles(6384, 1800, {width: 3192, height: 1800}).length).toBe(2);
  });
});

// 真渲一帧：画布 7000 宽，镜头 1:1 看在两块纸的接缝上。方格线间距必须仍是 24 像素（贴图原样），
// 拉伸时间距会变成 24 × 7000/3200 ≈ 52。接缝处不能多出或少掉格线。
const MEDIA = process.env.RAYCHUI_MEDIA_ROOT;
describe.skipIf(!MEDIA)("纸张平铺：渲染", () => {
  it("接缝两侧方格线间距都是 24 像素", () => {
    const dir = mkdtempSync(path.join(tmpdir(), "stage-tile-"));
    const d = minimal();
    d.layout.canvas = {width: 7000, height: 1800, color: "paper", paper: {src: "paper/lab-notes-canvas.png", tile: {width: 3192, height: 1800}}};
    d.layout.decor = [];
    d.layout.stations = [{id: "s", region: {x: 0, y: 0, width: 100, height: 100}, elements: []}];
    // 镜头中心放在接缝 x=3192 上，缩放 1：画面横跨 2552–3832
    d.route.camera = {keys: [{t: 0, x: 3192, y: 900, scale: 1}]};
    d.route.zig.path = [{t: 0, x: 6800, y: 1700}];
    d.route.audio = [];
    d.route.sfx = [];
    d.words.sentences = [];
    for (const [n, v] of Object.entries({"layout.json": d.layout, "route.json": d.route, "words.json": d.words})) {
      writeFileSync(path.join(dir, n), JSON.stringify(v));
    }
    const out = path.join(dir, "frames");
    const r = spawnSync("npx", ["tsx", "scripts/render.ts", "--data", dir, "--assets", path.join(MEDIA as string, "reference/v11/assets"), "--out", out, "--sequence", "--frames", "0-0"], {
      cwd: ROOT,
      encoding: "utf8",
    });
    expect(r.status, r.stderr).toBe(0);
    // 读出画面中间一行的亮度，找竖格线的位置
    const py = spawnSync(
      "uv",
      [
        "run",
        "--quiet",
        "--with",
        "pillow",
        "python",
        "-I",
        "-c",
        [
          "import sys,glob",
          "from PIL import Image",
          "f=sorted(glob.glob(sys.argv[1]+'/*.png'))[0]",
          "im=Image.open(f).convert('L'); w,h=im.size",
          "col=[sum(im.getpixel((x,y)) for y in range(200,500))/300 for x in range(w)]",
          "m=sum(col)/w",
          "print(' '.join(str(x) for x in range(w) if col[x]<m-4))",
        ].join("\n"),
        out,
      ],
      {encoding: "utf8"},
    );
    expect(py.status, py.stderr).toBe(0);
    const lines = py.stdout.trim().split(/\s+/).map(Number);
    const gaps = lines.slice(1).map((x, i) => x - lines[i]);
    // 画面 1280 宽、1:1：约 53 条格线，间距全部为 24
    expect(lines.length).toBeGreaterThan(45);
    expect(new Set(gaps)).toEqual(new Set([24]));
    // 接缝在画面 x=640 处，两侧各有格线
    expect(lines.some((x) => x < 640) && lines.some((x) => x > 640)).toBe(true);
  }, 300_000);
});

it("导出的布局契约包含可选的正整数纸张平铺尺寸", () => {
  const layout = JSON.parse(execFileSync("npm", ["run", "--silent", "schema", "--", "--only", "layout"],
    {cwd: ROOT, encoding: "utf8"}));
  const paper = layout.properties.canvas.properties.paper;
  expect(paper.required).not.toContain("tile");
  expect(paper.properties.tile.required).toEqual(["width", "height"]);
  for (const dimension of ["width", "height"]) {
    expect(paper.properties.tile.properties[dimension]).toMatchObject({type: "integer", exclusiveMinimum: 0});
  }
});
