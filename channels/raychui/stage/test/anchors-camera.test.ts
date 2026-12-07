// 镜头段表：切段往返、停留吸收、运动段不变、相撞和提醒。
// 画布和路线底子取样例 fixtures/minimal，时间部分换成这里的小例子。
import {spawnSync} from "node:child_process";
import {existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {compile} from "../scripts/lib/anchors/compile";
import {liftRoute} from "../scripts/lib/anchors/lift-route";
import {pairWords} from "../scripts/lib/anchors/words";

const stage = path.resolve(import.meta.dirname, "..");
const fixture = (name: string) => JSON.parse(readFileSync(path.join(stage, "fixtures/minimal", name), "utf8"));

const script = "Alpha bravo charlie delta.\n\nEcho foxtrot golf hotel.\n";
/** 第 n 个词从 1+2n 秒起，长 0.5 秒；map 换一版配音 */
const timedWords = (map: (t: number) => number = (t) => t) => {
  const sentence = (texts: string[], first: number) => {
    const words = texts.map((text, i) => ({text, start: map(1 + 2 * (first + i)), end: map(1.5 + 2 * (first + i))}));
    return {start: words[0].start, end: words[words.length - 1].end, lines: [words]};
  };
  return {version: 1, sentences: [sentence(["Alpha", "bravo", "charlie", "delta."], 0), sentence(["Echo", "foxtrot", "golf", "hotel."], 4)]};
};

const layout = () => {
  const l = fixture("layout.json");
  for (const s of l.stations) s.elements = [];
  return l;
};

const cam = (t: number, x: number, ease = "linear") => ({t, x, y: 900, scale: 1, ease});
/** 三次运动：跟着走路（2→3）、跟着指（6→6.5）、什么都不跟（12→13，缓入缓出）；停留里有缓移 */
const route = () => ({
  ...fixture("route.json"),
  duration: 20,
  camera: {
    keys: [cam(0, 600), cam(1, 610), cam(2, 620), cam(2.5, 740), cam(3, 860), cam(6, 860), cam(6.25, 930), cam(6.5, 1000), cam(9, 1005), cam(12, 1010), cam(13, 1300, "cubic"), cam(20, 1300)],
  },
  zig: {
    height: 500,
    path: [{t: 0, x: 600, y: 900}, {t: 2, x: 600, y: 900}, {t: 3, x: 850, y: 900}],
    actions: [
      {action: "idle", facing: "right", start: 0, end: 2},
      {action: "walk", facing: "right", start: 2, end: 3},
      {action: "talk", facing: "right", start: 3, end: 5.8},
      {action: "point", facing: "right", start: 5.8, end: 7},
      {action: "idle", facing: "right", start: 7, end: 20},
    ],
    source: {kind: "library", items: {}},
  },
  audio: [],
  sfx: [],
});

const lifted = () => {
  const data = route();
  const r = liftRoute(data, pairWords(script, timedWords()), []);
  return {source: {layout: layout(), route: r.route, script}, original: data, camera: r.camera};
};
const compiled = (source: ReturnType<typeof lifted>["source"], words = timedWords()) => {
  const r = compile(source, words, {validate: false});
  if (!r.ok) throw new Error(r.problems.map((p) => `${p.where}：${p.message}`).join("\n"));
  return r;
};
const moves = (source: any) => source.route.camera.segments.filter((s: any) => s.kind === "move");
/** 第三段运动挂在 foxtrot 的词尾：把它挪到别处 */
const foxtrotEndsAt = (end: number) => {
  const words = timedWords();
  Object.assign(words.sentences[1].lines[0][1], {start: end - 0.5, end});
  return words;
};
/** 产物里某时刻的关键帧 */
const keyAt = (out: any, t: number) => out.route.camera.keys.find((k: any) => Math.abs(k.t - t) < 1e-5);

describe("切段和挂基准", () => {
  const {source, original, camera} = lifted();

  it("停留和运动交替，盖满全片；切完拼回去和原来逐值相同", () => {
    expect(source.route.camera.keys).toBeUndefined();
    expect(source.route.camera.segments.map((s: any) => s.kind)).toEqual(["hold", "move", "hold", "move", "hold", "move", "hold"]);
    const r = compile(source, timedWords());
    expect(r.ok ? r.route.camera : r.problems).toEqual(original.camera);
  });

  it("运动段开始：和走路重叠过半挂出发点，旁边有触发动作挂动作，否则挂词并列进清单", () => {
    expect(moves(source).map((s: any) => s.start)).toEqual(["@k001", "@a003+0.2", "P02:foxtrot~+0.5"]);
    expect(camera.unfollowed.map((m) => m.id)).toEqual(["c005"]);
  });
});

describe("换一版配音", () => {
  const {source} = lifted();

  it("运动段的采样一个不变：输出时刻减段开始就是源里的相对秒", () => {
    for (const map of [(t: number) => t * 1.3, (t: number) => t * 0.97, (t: number) => t + 4]) {
      const out = compiled(source, timedWords(map));
      moves(source).forEach((m: any) => {
        const start = out.eventTime(m.id);
        for (const [rel, x, y, scale] of m.samples) {
          expect(keyAt(out, start + rel)).toMatchObject({x, y, scale});
        }
      });
    }
  });

  it("停留段变长变短，缓移起止取景不变、中间按进度走", () => {
    const out = compiled(source, timedWords((t) => t * 1.5));
    // 第一段停留：原 0–2 秒，缓移 600 → 610（中点）→ 620
    const first = out.camera!.segments[0];
    expect(first.end).toBeGreaterThan(2);
    expect(keyAt(out, 0).x).toBe(600);
    expect(keyAt(out, first.end / 2).x).toBe(610);
    expect(keyAt(out, first.end).x).toBe(620);
  });

  it("两段运动撞在一起：编译失败，写明哪两段、缺多少秒", () => {
    // 第三段运动提前到 5.5 秒开始，而第二段（跟着指，6–6.5 秒）还没完
    const r = compile(source, foxtrotEndsAt(5));
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.problems.map((p) => p.message)).toContain("运动相撞：c003（6–6.5 秒）和 c005（5.5 秒开始），缺 1 秒");
  });

  it("停留段太短、缓移太快、空白等待各给一条", () => {
    // 第三段运动 6.6 秒开始，和第二段之间只剩 0.1 秒
    expect(compiled(source, foxtrotEndsAt(6.1)).warnings.join("\n")).toMatch(/停留段太短：c004 只有 0\.1 秒/);

    const fast = structuredClone(source);
    fast.route.camera.segments[0].drift[2][1] = 900;
    expect(compiled(fast).warnings.join("\n")).toMatch(/缓移会被判成镜头移动：c000/);

    // 13.5 秒以后：镜头停着，口播在 15.5 秒说完，小炸一直 idle
    expect(compiled(source).reminders.join("\n")).toMatch(/15\.5–20 秒/);
  });
});

describe("源里的写法", () => {
  const {source, original} = lifted();

  it("仍可写原来的 keys；samples 里不能写表达式；keys 和 segments 只能二选一", () => {
    const plain = structuredClone(source);
    plain.route.camera = {keys: original.camera.keys};
    const r = compile(plain, timedWords());
    expect(r.ok ? r.route.camera : r.problems).toEqual(original.camera);

    const bad = structuredClone(source);
    bad.route.camera.segments[1].samples[1][0] = "@k001+0.5";
    expect(compile(bad, timedWords()).ok).toBe(false);
    const both = structuredClone(source);
    both.route.camera.keys = original.camera.keys;
    expect(compile(both, timedWords()).ok).toBe(false);
  });

  it("镜头段是事件：别处可以引用开始和结束", () => {
    const refs = structuredClone(source);
    refs.route.sfx = [{src: "sfx/pop.wav", at: "@c001.end+0.5", volume: 0.4}, {src: "sfx/pop.wav", at: "@c002.end", volume: 0.4}];
    const out = compiled(refs).route;
    expect(out.sfx.map((s: any) => s.at)).toEqual([3.5, 6]);
  });
});

describe("命令", {timeout: 60_000}, () => {
  const dir = () => {
    const episode = mkdtempSync(path.join(tmpdir(), "anchors-camera-"));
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
  const anchors = (...args: string[]) => spawnSync("npx", ["tsx", "scripts/anchors.ts", ...args], {cwd: stage, encoding: "utf8"});

  it("--shift 报运动段全部后移；有运动段写死时不通过", () => {
    const episode = dir();
    const ok = anchors("check", "--episode", episode, "--shift", "10");
    expect(ok.status, ok.stderr).toBe(0);
    expect(ok.stdout).toContain("镜头：运动段 3 个，全部 +10 秒");

    const file = path.join(episode, "source/route.src.json");
    const pinned = JSON.parse(readFileSync(file, "utf8"));
    pinned.camera.segments[5].start = "=12";
    writeFileSync(file, JSON.stringify(pinned));
    expect(anchors("check", "--episode", episode).status).toBe(0);
    const bad = anchors("check", "--episode", episode, "--shift", "10");
    expect(bad.status).toBe(1);
    expect(bad.stderr).toContain("camera.segments[5]");
  });

  it("相撞时 --stretch 列出原时刻、退出码 1，compile 不写产物", () => {
    const episode = dir();
    const stretch = anchors("check", "--episode", episode, "--stretch", "0.05", "--paras", "P01-P02");
    expect(stretch.status).toBe(1);
    expect(stretch.stdout).toContain("运动段 3 个，时长与采样不变 3 个");
    expect(stretch.stdout).toMatch(/镜头相撞 [1-9]\d* 条：\n {2}运动相撞：.*原时刻：/);

    writeFileSync(path.join(episode, "new-words.json"), JSON.stringify(timedWords((t) => t * 0.05)));
    const out = path.join(episode, "out");
    const r = anchors("compile", "--episode", episode, "--words", path.join(episode, "new-words.json"), "--out", out);
    expect(r.status).toBe(1);
    expect(r.stderr).toContain("运动相撞");
    expect(existsSync(out)).toBe(false);
  });
});
