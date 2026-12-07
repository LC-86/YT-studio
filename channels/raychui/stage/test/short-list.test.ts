// npm run short -- list / sheet（第 12 步选段、写镜头前看全片这一段）。第一期 Prompt 独立验证时记下的卡点各留一条：
// - list 报的“出现”是加进画布的时刻，元素后来才滑出来时镜头会先停在一块空纸上（卡点 9）；
// - 片尾起点小炸停在哪、朝哪边，list 没报（卡点 15）；
// - 候选对照图没有现成命令（卡点 12）。
import {execFileSync, spawnSync} from "node:child_process";
import {existsSync, mkdtempSync, readdirSync, writeFileSync} from "node:fs";
import os from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {listSegment} from "../scripts/lib/short-list";

const ROOT = path.resolve(import.meta.dirname, "..");

const layout = {
  stations: [
    {
      id: "s",
      region: {x: 1000, y: 0, width: 4000, height: 1000},
      elements: [
        // 1 秒加进画布，但压在别的东西后面，5–5.6 秒才滑出来（第一期季报后面的记录卡）
        {type: "image", id: "card", src: "a.png", x: 100, y: 100, width: 200, show: [{from: 1}],
          translateX: {keys: [{t: 5, v: -300}, {t: 5.6, v: 0, ease: "cubic"}]}, translateY: {keys: [{t: 5, v: 280}, {t: 5.6, v: 0, ease: "cubic"}]}},
        // 2 秒加进画布，淡入
        {type: "part", part: "sticky-note", id: "note", x: 400, y: 100, show: [{from: 2}], opacity: {keys: [{t: 2, v: 0}, {t: 2.3, v: 1}]}},
        // 一开头就在，6–6.6 秒往旁边让开：是让位，不是移入
        {type: "group", id: "page", x: 0, y: 0, width: 1000, height: 600, translateX: {keys: [{t: 6, v: 0}, {t: 6.6, v: -110, ease: "cubic"}]}},
        // 3 秒起从左往右划开
        {type: "text", id: "wiped", text: "why?", x: 700, y: 300, show: [{from: 3}], wipe: {keys: [{t: 3, v: 0}, {t: 3.5, v: 1}]}},
      ],
    },
  ],
  decor: [],
};

const route = {
  frame: {width: 1280, height: 720},
  camera: {keys: [{t: 0, x: 1800, y: 500, scale: 1}]},
  zig: {
    height: 500,
    path: [
      {t: 0, x: 1100, y: 900},
      {t: 8, x: 1100, y: 900},
      {t: 10, x: 1900, y: 900, ease: "linear"},
    ],
    actions: [
      {action: "present", facing: "left", start: 0, end: 8},
      {action: "walk", facing: "right", start: 8, end: 10},
    ],
  },
  sfx: [],
};

const full = {layout, route, words: {sentences: []}};
const el = (r: ReturnType<typeof listSegment>, id: string) => r.stations[0].elements.find((e) => e.id === id)!;

describe("list：元素第一次看得见的时刻", () => {
  const r = listSegment(full, 0.5, 9);

  it("加进画布后才滑出来的元素：看得见按滑出开始算，并报出滑出的起止", () => {
    expect(el(r, "card").added).toBe(1);
    expect(el(r, "card").visible).toBe(5);
    expect(el(r, "card").enter).toEqual([5, 5.6]);
  });

  it("淡入、划开的元素：看得见是透明度或划开刚大于 0 的那一帧", () => {
    expect(el(r, "note").visible).toBeGreaterThan(2);
    expect(el(r, "note").visible).toBeLessThanOrEqual(2.05);
    expect(el(r, "note").enter).toBeUndefined();
    expect(el(r, "wiped").visible).toBeGreaterThan(3);
    expect(el(r, "wiped").visible).toBeLessThanOrEqual(3.05);
  });

  it("一开头就在、段内往旁边让开的元素：看得见是开头，让开那段记作段内移动，不算移入", () => {
    expect(el(r, "page").added).toBeUndefined();
    expect(el(r, "page").visible).toBe(0);
    expect(el(r, "page").enter).toBeUndefined();
    expect(el(r, "page").moves).toEqual([[6, 6.6]]);
  });
});

describe("list：to 时刻带路角色的位置和朝向", () => {
  it("to 落在一段走路中间：报走到的位置、朝向、动作，以及这段路从哪到哪", () => {
    const z = listSegment(full, 0.5, 9).zig.atTo;
    expect(z).toMatchObject({t: 9, x: 1500, y: 900, facing: "right", action: "walk"});
    expect(z.walking).toEqual({from: {t: 8, x: 1100, y: 900}, to: {t: 10, x: 1900, y: 900}});
  });

  it("to 时站着：报站的位置和朝向，不在走", () => {
    const z = listSegment(full, 0.5, 7).zig.atTo;
    expect(z).toMatchObject({t: 7, x: 1100, y: 900, facing: "left", action: "present", walking: null});
  });
});

describe("sheet：候选对照图", () => {
  const tsx = path.join(ROOT, "node_modules", ".bin", "tsx");
  const short = (args: string[]) => spawnSync(tsx, ["scripts/short.ts", "sheet", ...args], {cwd: ROOT, encoding: "utf8"});

  it("按每段起止截 4 帧横拼成一张，文件名是段号", () => {
    const dir = mkdtempSync(path.join(os.tmpdir(), "short-sheet-"));
    const film = path.join(dir, "film.mp4");
    execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=30:duration=8", "-pix_fmt", "yuv420p", film]);
    const cands = path.join(dir, "cands.txt");
    writeFileSync(cands, "# 段号 起 止\nC01 0 3.5\n\nC02\t3\t7.5\n");
    const out = path.join(dir, "out");
    const r = short(["--film", film, "--cands", cands, "--out", out]);
    expect(r.status, r.stderr).toBe(0);
    expect(readdirSync(out).sort()).toEqual(["C01.jpg", "C02.jpg"]);
    const size = execFileSync("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path.join(out, "C02.jpg")], {encoding: "utf8"}).trim();
    expect(size).toBe("1920,270");
  });

  it("单段用 --from --to --id；起止不对、缺成片时报错，不写文件", () => {
    const dir = mkdtempSync(path.join(os.tmpdir(), "short-sheet-"));
    const out = path.join(dir, "out");
    const bad = short(["--film", path.join(dir, "none.mp4"), "--from", "3", "--to", "2", "--id", "C09", "--out", out]);
    expect(bad.status).toBe(1);
    expect(existsSync(path.join(out, "C09.jpg"))).toBe(false);
  });
});
