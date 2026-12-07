// 纸飞机（01-page-three #13）用到的底座能力：道具挂在脚下（anchor: "feet"）、画在身后（behind）、
// 随时间转（holds[].rotate）、拿起前和放下后留在纸上（holds[].onPage）；以及飞行这种非走路的快速移动不算滑步。
import {spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {beforeAll, describe, expect, it} from "vitest";
import {analyzeRoute} from "../scripts/lib/previz-report";
import {takeZig} from "../scripts/lib/zig-take";
import {routeSchema} from "../src/contract/schema";
import {formatProblems, validateEpisode} from "../src/contract/validate";
import {onPageNow, pageFade} from "../src/Zig";
import {ROOT, readFixture, v11LibraryRouteRaw} from "./support";

const MEDIA = process.env.RAYCHUI_MEDIA_ROOT;
const ITEM = {anchor: "feet", dx: -100, dy: -50, width: 200};

/** v11 的路线（动作库取用）末尾加一段：站进纸飞机、起飞、飞 6,600 画布像素、落地 */
const flight = () => {
  const r = v11LibraryRouteRaw();
  r.duration = 50;
  // 38–39.2 秒原地起飞；39.2–44.7 秒沿一条拱起的弧线飞到画布右上（约 2,500 画布像素，5.5 秒）
  r.zig.path.push({t: 39.2, x: 1100, y: 1540});
  for (const u of [0.25, 0.5, 0.75, 1]) {
    r.zig.path.push({t: 39.2 + 5.5 * u, x: 1100 + 1900 * u, y: Math.round(1540 - 1240 * u - 400 * Math.sin(Math.PI * u)), ease: "linear"});
  }
  r.zig.path.push({t: 50, x: 3000, y: 300});
  r.zig.actions[r.zig.actions.length - 1].end = 38;
  r.zig.actions.push(
    {action: "plane_takeoff", facing: "right", start: 38, end: 39.2},
    {action: "plane_fly", facing: "right", start: 39.2, end: 44.7},
    {action: "plane_land", facing: "right", start: 44.7, end: 45.9},
    {action: "idle", facing: "right", start: 45.9, end: 50},
  );
  r.zig.source.items["plane-back"] = {src: "props/pen.png", ...ITEM, behind: true};
  r.zig.source.items["plane-front"] = {src: "props/pen.png", ...ITEM};
  const rotate = {keys: [{t: 39.2, v: 0}, {t: 40, v: -12, ease: "cubic"}, {t: 44, v: 8}, {t: 44.7, v: 0, ease: "cubic"}]};
  r.zig.holds.push({item: "plane-back", start: 38, end: 45.9, rotate, onPage: true}, {item: "plane-front", start: 38, end: 45.9, rotate, onPage: true});
  return r;
};
const data = (route: unknown) => ({layout: readFixture("v11", "layout.json"), route, words: readFixture("v11", "words.json")});

describe("纸飞机：格式与校验", () => {
  it("anchor feet、behind、holds 的 rotate（动画轨道）和 onPage 合法；不写时数据里没有", () => {
    const r = validateEpisode(data(flight()));
    if (!r.ok) throw new Error(formatProblems(r.problems));
    const plain = routeSchema.parse(v11LibraryRouteRaw());
    expect(plain.zig.holds[0].onPage).toBeUndefined();
    expect(plain.zig.holds[0].rotate).toBeUndefined();
  });

  it("onPage 可只要一头：before 只在拿起之前留在纸上，after 只在放下之后；拿着的时候都不算；别的写法不合法", () => {
    const h = (onPage?: boolean | "before" | "after") => ({item: "plane-front", start: 38, end: 45.9, onPage});
    const at = (o: boolean | "before" | "after" | undefined) => [10, 38, 42, 45.89, 45.9, 60].map((t) => onPageNow(h(o), t));
    expect(at(true)).toEqual([true, false, false, false, true, true]);
    expect(at("before")).toEqual([true, false, false, false, false, false]);
    expect(at("after")).toEqual([false, false, false, false, true, true]);
    expect(at(undefined)).toEqual([false, false, false, false, false, false]);
    expect(at(false)).toEqual([false, false, false, false, false, false]);
    for (const o of ["before", "after"] as const) {
      const r = flight();
      for (const x of r.zig.holds.slice(-2)) x.onPage = o as never;
      const v = validateEpisode(data(r));
      if (!v.ok) throw new Error(formatProblems(v.problems));
    }
    const bad = flight();
    bad.zig.holds[bad.zig.holds.length - 1].onPage = "both" as never;
    expect(validateEpisode(data(bad)).ok).toBe(false);
  });

  it("until：放下后只留到那一刻；只和 true / after 一起用，要晚于 end", () => {
    const h = {item: "plane-front", start: 38, end: 45.9, onPage: "after" as const, until: 46.2};
    expect([10, 42, 45.9, 46.1, 46.2, 60].map((t) => onPageNow(h, t))).toEqual([false, false, true, true, false, false]);
    expect([10, 46.1, 46.2].map((t) => onPageNow({...h, onPage: true}, t))).toEqual([true, true, false]);
    const ok = flight();
    for (const x of ok.zig.holds.slice(-2)) Object.assign(x, {onPage: "after", until: 46.2});
    const v = validateEpisode(data(ok));
    if (!v.ok) throw new Error(formatProblems(v.problems));
    const early = flight();
    Object.assign(early.zig.holds[early.zig.holds.length - 1], {onPage: "after", until: 45});
    const a = validateEpisode(data(early));
    expect(a.ok ? "" : formatProblems(a.problems)).toMatch(/zig\.holds\[\d+\]\.until：until（45）必须晚于放下的时刻 end（45\.9）/);
    const before = flight();
    Object.assign(before.zig.holds[before.zig.holds.length - 1], {onPage: "before", until: 46.2});
    const b = validateEpisode(data(before));
    expect(b.ok ? "" : formatProblems(b.problems)).toMatch(/until 只和 onPage: true 或 "after" 一起用/);
  });

  it("fade：留在纸上的最后几秒淡出；只和 until 一起用，不长过放下到 until 之间", () => {
    const h = {item: "plane-front", start: 38, end: 45.9, onPage: "after" as const, until: 46.3, fade: 0.2};
    expect([30, 45.9, 46.1, 46.2, 46.3].map((t) => Math.round(pageFade(h, t) * 100) / 100)).toEqual([1, 1, 1, 0.5, 0]);
    expect(pageFade({end: 45.9, until: 46.3}, 46.2)).toBe(1);
    const ok = flight();
    for (const x of ok.zig.holds.slice(-2)) Object.assign(x, {onPage: "after", until: 46.3, fade: 0.3});
    const v = validateEpisode(data(ok));
    if (!v.ok) throw new Error(formatProblems(v.problems));
    const long = flight();
    Object.assign(long.zig.holds[long.zig.holds.length - 1], {onPage: "after", until: 46.3, fade: 1});
    const a = validateEpisode(data(long));
    expect(a.ok ? "" : formatProblems(a.problems)).toMatch(/zig\.holds\[\d+\]\.fade：fade（1）不能长过放下到 until 之间/);
    const alone = flight();
    Object.assign(alone.zig.holds[alone.zig.holds.length - 1], {onPage: "after", fade: 0.3});
    const b = validateEpisode(data(alone));
    expect(b.ok ? "" : formatProblems(b.problems)).toMatch(/fade 只和 until 一起用/);
  });

  it("from、fadeIn：拿起之前只从 from 起留在纸上、头 fadeIn 秒淡入；只和 true / before 一起用，要早于 start", () => {
    const h = {item: "plane-front", start: 38, end: 45.9, onPage: "before" as const, from: 37, fadeIn: 0.4};
    expect([10, 36.9, 37, 37.5, 38, 46].map((t) => onPageNow(h, t))).toEqual([false, false, true, true, false, false]);
    expect([37, 37.2, 37.4, 37.9].map((t) => Math.round(pageFade(h, t) * 100) / 100)).toEqual([0, 0.5, 1, 1]);
    expect(pageFade({...h, onPage: true, until: 46.3, fade: 0.2} as never, 46.2)).toBeCloseTo(0.5);
    const ok = flight();
    for (const x of ok.zig.holds.slice(-2)) Object.assign(x, {onPage: true, from: x.start - 1, fadeIn: 0.4});
    const v = validateEpisode(data(ok));
    if (!v.ok) throw new Error(formatProblems(v.problems));
    const late = flight();
    const last = late.zig.holds[late.zig.holds.length - 1];
    Object.assign(last, {onPage: true, from: last.start + 0.5});
    const a = validateEpisode(data(late));
    expect(a.ok ? "" : formatProblems(a.problems)).toMatch(/zig\.holds\[\d+\]\.from：from（[\d.]+）必须早于拿起的时刻 start/);
    const after = flight();
    const l2 = after.zig.holds[after.zig.holds.length - 1];
    Object.assign(l2, {onPage: "after", from: l2.start - 1});
    const b = validateEpisode(data(after));
    expect(b.ok ? "" : formatProblems(b.problems)).toMatch(/from 只和 onPage: true 或 "before" 一起用/);
    const alone = flight();
    Object.assign(alone.zig.holds[alone.zig.holds.length - 1], {onPage: true, fadeIn: 0.3});
    const c = validateEpisode(data(alone));
    expect(c.ok ? "" : formatProblems(c.problems)).toMatch(/fadeIn 只和 from 一起用/);
  });

  it("rotate 关键帧倒序、整段序列帧的小炸用 rotate/onPage 都报出位置", () => {
    const r = flight();
    r.zig.holds[r.zig.holds.length - 1].rotate = {keys: [{t: 40, v: 0}, {t: 39, v: 1}]};
    const a = validateEpisode(data(r));
    expect(a.ok ? "" : formatProblems(a.problems)).toMatch(/zig\.holds\[\d+\]\.rotate\.keys\[1\]\.t：关键帧时间倒序/);
    const seq = readFixture("v11", "route.json");
    seq.zig.holds[0].onPage = true;
    const b = validateEpisode(data(seq));
    expect(b.ok ? "" : formatProblems(b.problems)).toMatch(/zig\.holds\[0\]：rotate、onPage 只能在按动作库取用小炸时用/);
  });
});

describe.skipIf(!MEDIA)("纸飞机：飞行不算走路、不算滑步", () => {
  it("预演分析只把 walk 段当走路，飞行段沿 path 走、不进滑步表", async () => {
    const route = routeSchema.parse(flight());
    const plan = await takeZig(route);
    const walkActions = route.zig.actions.filter((a) => a.action === "walk").length;
    expect(plan.walks.length).toBe(walkActions);
    expect(plan.walks.every((w) => route.zig.actions[w.action].action === "walk")).toBe(true);
    const v = validateEpisode(data(flight()));
    if (!v.ok) throw new Error(formatProblems(v.problems));
    const a = analyzeRoute(v.data.layout, route, plan);
    expect(a.walks.every((w) => w.end <= 38)).toBe(true);
    expect(a.slides.every((w) => w.end <= 38)).toBe(true);
  }, 300_000);
});

// 真渲：纯色的两层道具（后蓝前红）挂在脚下，看层次和“留在纸上”
describe.skipIf(!MEDIA)("纸飞机：渲染", () => {
  const tmp = mkdtempSync(path.join(tmpdir(), "stage-plane-"));
  const px: Record<number, (x: number, y: number) => [number, number, number]> = {};
  const FR = [30, 90, 228];

  beforeAll(() => {
    const assets = path.join(tmp, "assets");
    mkdirSync(assets);
    for (const n of ["paper"]) spawnSync("ln", ["-s", path.join(MEDIA as string, "reference/v11/assets", n), path.join(assets, n)]);
    const mk = spawnSync("uv", ["run", "--quiet", "--with", "pillow", "python", "-I", "-c",
      "import sys\nfrom PIL import Image\nImage.new('RGBA',(200,100),(30,60,220,255)).save(sys.argv[1]+'/back.png')\nImage.new('RGBA',(200,100),(220,30,30,255)).save(sys.argv[1]+'/front.png')", assets], {encoding: "utf8"});
    expect(mk.status, mk.stderr).toBe(0);
    const dir = path.join(tmp, "data");
    mkdirSync(dir);
    const route = {
      version: 1, duration: 4,
      camera: {keys: [{t: 0, x: 800, y: 400, scale: 1}]},
      zig: {
        height: 500,
        path: [{t: 0, x: 600, y: 500}, {t: 2, x: 600, y: 500}, {t: 3.5, x: 1000, y: 500, ease: "linear"}],
        actions: [
          {action: "idle", facing: "right", start: 0, end: 1},
          {action: "plane_fly", facing: "right", start: 1, end: 2},
          {action: "walk", facing: "right", start: 2, end: 3.5},
          {action: "idle", facing: "right", start: 3.5, end: 4},
        ],
        holds: [{item: "b", start: 1, end: 2, onPage: true}, {item: "f", start: 1, end: 2, onPage: true}],
        source: {kind: "library", items: {b: {src: "back.png", anchor: "feet", dx: -100, dy: -160, width: 200, behind: true}, f: {src: "front.png", anchor: "feet", dx: -100, dy: -50, width: 200}}},
      },
      audio: [], sfx: [],
    };
    const layout = {version: 1, canvas: {width: 3200, height: 1800, color: "paper", paper: {src: "paper/lab-notes-canvas.png"}}, stations: [{id: "s", region: {x: 0, y: 0, width: 10, height: 10}, elements: []}]};
    for (const [n, v] of Object.entries({layout, route, words: {version: 1, sentences: []}})) writeFileSync(path.join(dir, `${n}.json`), JSON.stringify(v));
    for (const f of FR) {
      const r = spawnSync("npx", ["tsx", "scripts/render.ts", "--data", dir, "--assets", assets, "--out", path.join(tmp, `f${f}`), "--sequence", "--frames", `${f}-${f}`], {cwd: ROOT, encoding: "utf8"});
      expect(r.status, r.stderr).toBe(0);
      const dump = spawnSync("uv", ["run", "--quiet", "--with", "pillow", "python", "-I", "-c",
        "import sys,glob,json\nfrom PIL import Image\nim=Image.open(glob.glob(sys.argv[1]+'/*.png')[0]).convert('RGB')\nprint(json.dumps([list(im.getdata()),im.size]))", path.join(tmp, `f${f}`)], {encoding: "utf8", maxBuffer: 1 << 28});
      const [pixels, [w]] = JSON.parse(dump.stdout) as [Array<[number, number, number]>, [number, number]];
      px[f] = (x, y) => pixels[Math.round(y) * w + Math.round(x)];
    }
  }, 600_000);

  // 他画出来的脚下那一点：路线脚底点 + (289 − 322, 824 − 849) × 500/874；画面 = 画布 − (160, 40)
  const g = {x: 600 + (289 - 322) * (500 / 874) - 160, y: 500 + (824 - 849) * (500 / 874) - 40};
  const red = (p: number[]) => p[0] > 180 && p[1] < 80 && p[2] < 80;
  const blue = (p: number[]) => p[2] > 180 && p[0] < 80;
  const ink = (p: number[]) => Math.max(...p) < 90;
  const scan = (f: number, x0: number, y0: number, x1: number, y1: number, test: (p: number[]) => boolean) => {
    let n = 0;
    for (let y = y0; y < y1; y += 2) for (let x = x0; x < x1; x += 2) if (test(px[f](x, y))) n++;
    return n;
  };

  it("拿起之前道具已在纸上，挂在他画出来的脚下：前层整片压在他身上，后层被他挡住一部分", () => {
    for (const f of [30, 90]) {
      expect(red(px[f](g.x, g.y + 40)), `${f}`).toBe(true);
      expect(red(px[f](g.x - 95, g.y - 45))).toBe(true);
      expect(scan(f, g.x - 95, g.y - 45, g.x + 95, g.y + 45, ink)).toBe(0); // 前层之上没有他的线条
      expect(scan(f, g.x - 95, g.y - 155, g.x + 95, g.y - 55, blue)).toBeGreaterThan(200);
      expect(scan(f, g.x - 95, g.y - 155, g.x + 95, g.y - 55, ink)).toBeGreaterThan(20); // 他在后层之前
    }
  });

  it("放下之后道具留在放下时的位置，他走开了", () => {
    expect(red(px[228](g.x, g.y + 40))).toBe(true);
    expect(blue(px[228](g.x, g.y - 110))).toBe(true);
    expect(scan(228, g.x - 95, g.y - 155, g.x + 95, g.y + 45, ink)).toBe(0);
    expect(scan(228, g.x + 300, g.y - 300, g.x + 520, g.y + 20, ink)).toBeGreaterThan(50); // 他在右边 400 画布像素处
  });
});
