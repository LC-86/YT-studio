// 路线的事件化：lift 给每类对象挑什么基准、换一版配音后落在哪、撞车和走路步速怎么报。
// 画布和路线底子取样例 fixtures/minimal，时间部分换成这里的小例子。
import {spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, readFileSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {compile} from "../scripts/lib/anchors/compile";
import {liftLayout} from "../scripts/lib/anchors/lift-layout";
import {liftRoute} from "../scripts/lib/anchors/lift-route";
import {pairWords} from "../scripts/lib/anchors/words";

const stage = path.resolve(import.meta.dirname, "..");
const fixture = (name: string) => JSON.parse(readFileSync(path.join(stage, "fixtures/minimal", name), "utf8"));

const script = "Alpha bravo charlie delta.\n\nEcho foxtrot golf hotel.\n";
/** 第 n 个词从 1+2n 秒起，长 0.5 秒 */
const timedWords = () => {
  const sentence = (texts: string[], first: number) => {
    const words = texts.map((text, i) => ({text, start: 1 + 2 * (first + i), end: 1.5 + 2 * (first + i)}));
    return {start: words[0].start, end: words[words.length - 1].end, lines: [words]};
  };
  return {version: 1, sentences: [sentence(["Alpha", "bravo", "charlie", "delta."], 0), sentence(["Echo", "foxtrot", "golf", "hotel."], 4)]};
};
type Words = ReturnType<typeof timedWords>;
/** 每个时间按 map 换算后的时间表 */
const retimed = (map: (t: number) => number): Words => {
  const words = timedWords();
  for (const s of words.sentences) {
    for (const x of [s, ...s.lines.flat()]) Object.assign(x, {start: map(x.start), end: map(x.end)});
  }
  return words;
};

const layout = () => {
  const l = fixture("layout.json");
  l.stations[0].elements = [{type: "group", id: "card", show: [{from: 5.2}]}];
  l.stations[1].elements = [];
  return l;
};

const act = (action: string, start: number, end: number) => ({action, facing: "right", start, end});
const key = (t: number, x: number) => ({t, x, y: 900});
const sound = (at: number) => ({src: "sfx/pop.wav", at, volume: 0.4});

const route = () => ({
  ...fixture("route.json"),
  duration: 20,
  camera: {keys: [{t: 0, x: 760, y: 640, scale: 0.8}]},
  zig: {
    height: 500,
    // 一段单独的走路（2→3.1），一段中间不停的两段式走路（7→8→9.2）
    path: [key(0, 600), key(2, 600), key(3.1, 850), key(7, 850), key(8, 1100), key(9.2, 1300), key(12, 1300)],
    actions: [
      act("idle", 0, 2),
      act("walk", 2, 3.1),
      act("talk", 3.1, 4.9),
      act("point", 4.9, 5.8),
      act("talk", 5.8, 6.4),
      act("think", 6.4, 7),
      act("walk", 7, 9.2),
      act("nod", 9.2, 11),
      act("push", 11, 12),
      act("idle", 12, 17),
    ],
    holds: [
      {item: "pen", start: 3.2, end: 4.9, onPage: true, until: 5.5, rotate: {keys: [{t: 3.2, v: 0}, {t: 4, v: 9}]}},
      {item: "pen", start: 1.2, end: 1.8},
    ],
    source: {kind: "library", items: {pen: {src: "props/pen.png", dx: 0, dy: 0, width: 90}}},
  },
  front: {
    actions: [act("jump_in", 17, 18), act("wave_big", 18, 20)],
    keys: [{t: 17.2, from: "canvas"}],
    backdrop: {blur: 7, from: 17.2, to: 18},
  },
  audio: [{src: "audio/voice.wav"}, {src: "audio/outro.wav", at: 17.5}],
  sfx: [sound(5.4), sound(11.2), sound(14.2), sound(18.5)],
});

const lifted = (data: any = route()) => {
  const table = pairWords(script, timedWords());
  const l = liftLayout(layout(), table);
  const r = liftRoute(data, table, l.appearances);
  return {source: {layout: l.layout, route: r.route, script}, original: data};
};
const compiled = (source: ReturnType<typeof lifted>["source"], words: Words = timedWords(), options?: {validate: boolean}) => {
  const r = compile(source, words, options);
  if (!r.ok) throw new Error(r.problems.map((p) => `${p.where}：${p.message}`).join("\n"));
  return r;
};

describe("lift 给路线挑基准", () => {
  const {source, original} = lifted();
  const r = source.route;

  it("编译回来和原数据逐值相同", () => {
    expect(compiled(source).route).toEqual(original);
  });

  it("路径：终点挂词，起点和中间点挂下一个点，停着的挂相邻的点，0 秒起点写死", () => {
    expect(r.zig.path.map((k: any) => [k.id, k.t])).toEqual([
      ["k000", "=0"],
      ["k001", "@k002-1.1"],
      ["k002", "P01:bravo+0.1"],
      ["k003", "@k004-1"],
      ["k004", "@k005-1.2"],
      ["k005", "P02:echo+0.2"],
      ["k006", "@k005+2.8"],
    ]);
  });

  it("动作：走路挂出发点，触发动作挂元素，走路和触发之后的接上一个，其余挂词；只有最后一个写 end", () => {
    expect(r.zig.actions.map((a: any) => a.start)).toEqual([
      "=0",
      "@k001",
      "@a001+1.1",
      "@card-0.3",
      "@a003+0.9",
      "P01:delta-0.6",
      "@k003",
      "@a006+2.2",
      "P02:foxtrot",
      "@a008+1",
    ]);
    expect(r.zig.actions.map((a: any) => a.end)).toEqual([...Array(9).fill(undefined), "@outro"]);
  });

  it("道具挂动作，转角跟道具自己走；钉在 0 秒的动作不当基准", () => {
    const [held, early] = r.zig.holds;
    expect([held.start, held.end, held.until]).toEqual(["@a002+0.1", "@a003", "@a003+0.6"]);
    expect(held.rotate.keys.map((k: any) => k.t)).toEqual(["@h000", "@h000+0.8"]);
    expect([early.start, early.end]).toEqual(["P01:alpha+0.2", "@a001-0.2"]);
  });

  it("音效挂元素、触发动作或词；结束语里的东西全挂 @outro", () => {
    expect(r.sfx.map((s: any) => s.at)).toEqual(["@card+0.2", "@a008+0.2", "P02:golf~+0.7", "@outro+1.5"]);
    expect(r.events).toEqual({outro: "P02:$+1.5"});
    expect(r.duration).toBe("@outro+3");
    expect(r.audio[1].at).toBe("@outro+0.5");
    expect(r.front.actions.map((a: any) => [a.start, a.end])).toEqual([
      ["@outro", "@outro+1"],
      ["@outro+1", "@outro+3"],
    ]);
    expect([r.front.keys[0].t, r.front.backdrop.from, r.front.backdrop.to]).toEqual(["@outro+0.2", "@outro+0.2", "@outro+1"]);
  });
});

describe("换一版配音", () => {
  const {source, original} = lifted();

  it("最后一句晚说完 2 秒：结束语整块平移 2 秒，前面不动", () => {
    const words = timedWords();
    words.sentences[1].end += 2;
    words.sentences[1].lines[0][3].end += 2;
    const out = compiled(source, words).route;
    expect(out.duration).toBe(22);
    expect(out.front.actions.map((a: any) => [a.start, a.end])).toEqual([
      [19, 20],
      [20, 22],
    ]);
    expect([out.front.keys[0].t, out.front.backdrop.from, out.audio[1].at, out.sfx[3].at]).toEqual([19.2, 19.2, 19.5, 20.5]);
    expect(out.zig.actions[9].end).toBe(19);
    expect(out.zig.actions.slice(0, 9)).toEqual(original.zig.actions.slice(0, 9));
  });

  it("配音拉长：两段式走路的总时长和每一段都不变，触发动作仍早元素 0.3 秒", () => {
    const out = compiled(source, retimed((t) => t * 1.2), {validate: false});
    const [from, middle, to] = out.route.zig.path.slice(3, 6).map((k: any) => k.t);
    expect(to - from).toBeCloseTo(2.2, 5);
    expect(middle - from).toBeCloseTo(1, 5);
    expect(out.eventTime("card") - out.route.zig.actions[3].start).toBeCloseTo(0.3, 5);
  });

  it("动作撞在一起时编译失败，写明谁撞了谁、差多少秒", () => {
    const words = timedWords();
    words.sentences[0].lines[0][3].start = 6.2; // delta 提前，P01:delta-0.6 落到 5.6，早于上一个动作的 5.8
    const r = compile(source, words);
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.problems[0].message).toMatch(/zig\.actions\[5\]（a005）.*撞上 zig\.actions\[4\]（a004）.*差 0\.2 秒/);
  });

  it("走路太快时给警告，不拦编译", () => {
    const data = route();
    data.zig.path[2].x = data.zig.path[3].x = 1500;
    const {warnings} = compiled(lifted(data).source);
    expect(warnings).toEqual([expect.stringMatching(/走路步子跟不上：zig\.actions\[1\]（a001）.*818 画布像素\/秒/)]);
  });

  it("源里中间的动作写了 end 是错误", () => {
    const bad = structuredClone(source);
    bad.route.zig.actions[0].end = "=2";
    const r = compile(bad, timedWords());
    expect(r.ok ? [] : r.problems.map((p) => p.where)).toEqual(["route.src.json › zig.actions.0.end"]);
  });
});

describe("命令", {timeout: 60_000}, () => {
  const dir = () => {
    const episode = mkdtempSync(path.join(tmpdir(), "anchors-route-"));
    const {source, original} = lifted();
    for (const [folder, files] of [
      ["data", {"layout.json": layout(), "route.json": original, "words.json": timedWords()}],
      ["source", {"layout.src.json": source.layout, "route.src.json": source.route}],
    ] as const) {
      mkdirSync(path.join(episode, folder));
      for (const [name, value] of Object.entries(files)) writeFileSync(path.join(episode, folder, name), JSON.stringify(value));
    }
    writeFileSync(path.join(episode, "source/script.txt"), script);
    return episode;
  };
  const check = (episode: string, ...args: string[]) =>
    spawnSync("npx", ["tsx", "scripts/anchors.ts", "check", "--episode", episode, ...args], {cwd: stage, encoding: "utf8"});

  it("--shift 查到路线；路线时间写死时报出来", () => {
    const episode = dir();
    const ok = check(episode, "--shift", "10");
    expect(ok.status, ok.stderr).toBe(0);
    expect(ok.stdout).toMatch(/路线（不含镜头）：\d+ 个时间值全部 \+10 秒/);

    const file = path.join(episode, "source/route.src.json");
    const pinned = JSON.parse(readFileSync(file, "utf8"));
    pinned.sfx[2].at = "=14.2";
    writeFileSync(file, JSON.stringify(pinned));
    expect(check(episode).status).toBe(0);
    const bad = check(episode, "--shift", "10");
    expect(bad.status).toBe(1);
    expect(bad.stderr).toContain("route.json › sfx[2].at");
  });

  it("--stretch 报走路时长和冲突：没撞写无冲突，撞了逐条列出、退出码 1", () => {
    const episode = dir();
    const longer = check(episode, "--stretch", "1.1", "--paras", "P01-P02");
    expect(longer.status, longer.stderr).toBe(0);
    expect(longer.stdout).toContain("走路段 3 个，时长不变 3 个");
    expect(longer.stdout).toContain("无冲突");
    const shorter = check(episode, "--stretch", "0.5", "--paras", "P01");
    expect(shorter.status).toBe(1);
    expect(shorter.stdout).toMatch(/冲突 \d+ 条：\n {2}zig\./);
    expect(check(episode, "--stretch", "1.1").status).toBe(2);
  });
});
