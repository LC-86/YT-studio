// 真渲：前景小炸从全景里画布上的他那里接过他，跳到前面；画布上的他同时消失。
// 同一份数据只改画面尺寸（route.json 的 frame，镜头 scale 跟着折算），前景小炸的位置和大小按画面高度等比。
// 需要 RAYCHUI_MEDIA_ROOT、uv（动作库按 2 倍重画）；约一分钟。
import {spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {beforeAll, describe, expect, it} from "vitest";
import {ROOT, readFixture} from "./support";

const MEDIA = process.env.RAYCHUI_MEDIA_ROOT;
const BEFORE = 90; // 1.5 秒：前景小炸还没出现
const AFTER = 210; // 3.5 秒：已落地站定

/** 一张空画布（纸张、一个空站点），画布上的小炸站在左下；2.0 秒起跳，2.78 秒落在画面右侧 */
const data = (frame: {width: number; height: number}) => {
  const k = frame.height / 1080;
  const layout = {
    version: 1,
    canvas: {width: 3200, height: 1800, color: "paper", paper: {src: "paper/lab-notes-canvas.png"}},
    stations: [{id: "s", region: {x: 0, y: 0, width: 100, height: 100}, elements: []}],
  };
  const v11 = readFixture("v11", "route.json");
  const route = {
    version: 1,
    duration: 4,
    frame,
    camera: {keys: [{t: 0, x: 1600, y: 900, scale: 0.6 * k}]},
    zig: {
      height: 500,
      path: [{t: 0, x: 700, y: 1500}],
      actions: [{action: "idle", facing: "right", start: 0, end: 4}],
      source: {...v11.zig.source, items: {}},
    },
    front: {
      frame: {width: 1920, height: 1080},
      actions: [
        {action: "jump_in", facing: "left", start: 2, end: 3.1},
        {action: "idle", facing: "left", start: 3.1, end: 4},
      ],
      keys: [
        {t: 2.24, from: "canvas"},
        {t: 2.78, x: 1390, y: 930, height: 1010, hop: 260, ease: "linear"},
      ],
    },
    audio: [],
    sfx: [],
  };
  return {layout, route, words: {version: 1, sentences: []}};
};

/** 每帧深色墨迹（小炸的线条）的外框 [x0, y0, x1, y1]，分左右两半各算一个 */
const inkBoxes = (dir: string) => {
  const py = spawnSync(
    "uv",
    [
      "run", "--quiet", "--with", "pillow", "--with", "numpy", "python", "-I", "-c",
      [
        "import sys, glob, json, numpy as np",
        "from PIL import Image",
        "out = {}",
        "for f in sorted(glob.glob(sys.argv[1] + '/*.png')):",
        "    a = np.array(Image.open(f).convert('RGB')).astype(int)",
        "    ink = a.max(axis=2) < 80",
        "    w = ink.shape[1]",
        "    boxes = []",
        "    for half in (ink[:, : w // 2], ink[:, w // 2 :]):",
        "        ys, xs = np.nonzero(half)",
        "        boxes.append(None if len(xs) < 50 else [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])",
        "    if boxes[1]: boxes[1] = [boxes[1][0] + w // 2, boxes[1][1], boxes[1][2] + w // 2, boxes[1][3]]",
        "    out[f.split('/')[-1]] = boxes",
        "print(json.dumps(out))",
      ].join("\n"),
      dir,
    ],
    {encoding: "utf8"},
  );
  if (py.status !== 0) throw new Error(py.stderr);
  return JSON.parse(py.stdout) as Record<string, Array<[number, number, number, number] | null>>;
};

describe.skipIf(!MEDIA)("前景小炸：渲染", () => {
  const tmp = mkdtempSync(path.join(tmpdir(), "stage-front-"));
  const got: Record<string, ReturnType<typeof inkBoxes>> = {};

  beforeAll(() => {
    for (const frame of [{width: 1920, height: 1080}, {width: 1280, height: 720}]) {
      const name = `${frame.width}x${frame.height}`;
      const dir = path.join(tmp, name);
      mkdirSync(dir);
      for (const [n, v] of Object.entries(data(frame))) writeFileSync(path.join(dir, `${n}.json`), JSON.stringify(v));
      for (const f of [BEFORE, AFTER]) {
        const r = spawnSync(
          "npx",
          ["tsx", "scripts/render.ts", "--data", dir, "--assets", path.join(MEDIA as string, "reference/v11/assets"), "--out", path.join(dir, `f${f}`), "--sequence", "--frames", `${f}-${f}`],
          {cwd: ROOT, encoding: "utf8"},
        );
        expect(r.status, r.stderr).toBe(0);
      }
      got[name] = {...inkBoxes(path.join(dir, `f${BEFORE}`)), ...inkBoxes(path.join(dir, `f${AFTER}`))};
    }
  }, 600_000);

  const box = (name: string, f: number) => got[name][Object.keys(got[name]).find((k) => k.includes(String(f)))!];

  it("起跳前只有画布上的小炸（左边）；落地后画布上的他消失，前景小炸站在右边、个子大", () => {
    const [left0, right0] = box("1920x1080", BEFORE);
    expect(left0).not.toBeNull();
    expect(right0).toBeNull();
    const [left1, right1] = box("1920x1080", AFTER);
    expect(left1).toBeNull();
    expect(right1).not.toBeNull();
    const [x0, y0, x1, y1] = right1!;
    expect(y1 - y0).toBeGreaterThan(540); // 占画面高度一半以上
    expect(y1).toBeLessThan(950); // 脚在 930 左右（加鞋和线宽）
    expect((x0 + x1) / 2).toBeGreaterThan(1250);
    expect((x0 + x1) / 2).toBeLessThan(1550);
  });

  it("换成 1280×720 只改数据：前景小炸的位置和大小正好是 2/3", () => {
    const big = box("1920x1080", AFTER)[1]!;
    const small = box("1280x720", AFTER)[1]!;
    big.forEach((v, i) => expect(Math.abs(small[i] - (v * 2) / 3)).toBeLessThan(4));
  });
});
