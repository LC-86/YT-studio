// 编译和迁移在对外接口上的表现：库函数和 npm run anchors 命令。
import {execFileSync, spawnSync} from "node:child_process";
import {cpSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {compile} from "../scripts/lib/anchors/compile";
import {liftLayout} from "../scripts/lib/anchors/lift-layout";
import {pairWords} from "../scripts/lib/anchors/words";
import {layoutWith, script, source, timedWords} from "./anchors-support";

const stage = path.resolve(import.meta.dirname, "..");

const card = (id: string, extra: Record<string, unknown>) => ({type: "group", id, ...extra});
const compiled = (src: Parameters<typeof compile>[0], words = timedWords()) => {
  const r = compile(src, words);
  if (!r.ok) throw new Error(r.problems.map((p) => `${p.where}：${p.message}`).join("\n"));
  return r.layout.stations[0].elements;
};
const problems = (layout: unknown) => {
  const r = compile(source({layout}), timedWords());
  return r.ok ? [] : r.problems.map((p) => `${p.where}：${p.message}`);
};

describe("布局编译", () => {
  it("数字相对 at，子元素沿用祖先的 at，字符串各自求值，输出里没有 at", () => {
    const [el] = compiled(
      source({
        layout: layoutWith([
          card("outer", {
            at: "P01:then-0.1",
            opacity: {keys: [{t: 0, v: 0}, {t: 0.2, v: 1}]},
            show: [{from: 0, to: "@later-0.2"}],
            children: [
              card("inherits", {wipe: {over: {start: 0, end: 1}, keys: [{t: 0, v: 0}, {t: 1, v: 1}]}}),
              card("later", {at: "P02:pay", show: [{from: 0}], rotate: {spring: {start: 0.5, damping: 1, stiffness: 1, mass: 1}, from: 0, to: 9}}),
            ],
          }),
        ]),
      }),
    );
    expect(el).not.toHaveProperty("at");
    expect(el.show).toEqual([{from: 2.4, to: 5.3}]);
    expect(el.opacity.keys.map((k: any) => k.t)).toEqual([2.4, 2.6]);
    const [inherits, later] = el.children;
    expect(inherits.wipe.over).toEqual({start: 2.4, end: 3.4});
    // over 下的 keys[].t 是进度，弹簧的 from/to 是值，都不动
    expect(inherits.wipe.keys.map((k: any) => k.t)).toEqual([0, 1]);
    expect(later.rotate).toMatchObject({spring: {start: 6}, from: 0, to: 9});
  });

  it("引用被删掉的词时报错，写明文件、字段和元素", () => {
    const layout = layoutWith([card("receipt", {at: "P01:zzz", show: [{from: 0}]}), card("other", {show: [{from: "P02:gone"}]})]);
    expect(problems(layout)).toEqual([
      expect.stringContaining('layout.src.json › stations[0].elements[0].at（元素 receipt）：段 P01 里没有词 "zzz"'),
      expect.stringContaining("layout.src.json › stations[0].elements[1].show[0].from（元素 other）"),
    ]);
  });

  it("元素之间成环时报错并列出环", () => {
    const layout = layoutWith([card("a", {at: "@b", show: [{from: 0}]}), card("b", {at: "@a", show: [{from: 0}]})]);
    expect(problems(layout).join("\n")).toMatch(/成环：@\w → @\w → @\w/);
  });

  it("段里插入一个词后，其他引用只跟着新时间走，不串位", () => {
    const layout = layoutWith([
      card("a", {at: "P01:pay#2", show: [{from: 0}]}),
      card("b", {at: "P01:later", show: [{from: 0}]}),
      card("c", {at: "P02:pay", show: [{from: 0}]}),
    ]);
    const words = timedWords();
    const line = words.sentences[0].lines[0];
    line.splice(2, 0, {text: "really", start: 1.9, end: 2.0});
    for (const w of line.slice(3)) {
      w.start += 0.3;
      w.end += 0.3;
    }
    words.sentences[0].end += 0.3;
    const longer = compiled(source({layout, script: script.replace("me now", "me really now")}), words);
    expect(longer.map((e: any) => e.show[0].from)).toEqual([3.3, 3.8, 5.5]);
  });
});

describe("lift", () => {
  const lift = (elements: unknown[]) => {
    const original = layoutWith(elements);
    const lifted = liftLayout(original, pairWords(script, timedWords())).layout;
    return {original, lifted};
  };

  it("阶梯第一项的 0 写成 \"=0\"，别处的 0 按相对 at 处理；编译回来逐值相同", () => {
    const {original, lifted} = lift([
      card("steps", {
        show: [{from: 2.4}],
        background: {steps: [{t: 0, v: "transparent"}, {t: 3.1, v: "ink"}]},
        opacity: {steps: [{t: 0, v: 0}, {t: 2.6, v: 1}]},
        translateY: {keys: [{t: 0, v: -30}, {t: 2.5, v: 0}]},
      }),
    ]);
    const el = (lifted.stations[0].elements as any[])[0];
    expect(el.at).toBe("P01:then-0.1");
    expect(el.background.steps.map((s: any) => s.t)).toEqual(["=0", 0.7]);
    expect(el.opacity.steps[0].t).toBe("=0");
    expect(el.translateY.keys[0].t).toBe(-2.4);
    expect(compiled(source({layout: lifted}))).toEqual(original.stations[0].elements);
  });

  it("离得最近的是词尾时写词尾；同一段重复的词带 #次数", () => {
    const {lifted} = lift([card("tail", {show: [{from: 4.0}]}), card("second", {show: [{from: 2.8}]})]);
    expect((lifted.stations[0].elements as any[]).map((e) => e.at)).toEqual(["P01:later~+0.1", "P01:pay#2-0.2"]);
  });
});

describe("命令", {timeout: 60_000}, () => {
  const run = (...args: string[]) => spawnSync("npx", ["tsx", "scripts/anchors.ts", ...args], {cwd: stage, encoding: "utf8"});

  /** 用样例 fixtures/minimal 搭一个期目录：数据照抄，配音稿由时间表的词拼出 */
  const episode = () => {
    const dir = mkdtempSync(path.join(tmpdir(), "anchors-"));
    cpSync(path.join(stage, "fixtures/minimal"), path.join(dir, "data"), {recursive: true});
    const words = JSON.parse(readFileSync(path.join(dir, "data/words.json"), "utf8"));
    mkdirSync(path.join(dir, "source"));
    writeFileSync(path.join(dir, "script.txt"), words.sentences.map((s: any) => s.lines.flat().map((w: any) => w.text).join(" ")).join("\n\n"));
    execFileSync(
      "npx",
      ["tsx", "scripts/anchors.ts", "lift", "--data", path.join(dir, "data"), "--script", path.join(dir, "script.txt"), "--out", path.join(dir, "source")],
      {cwd: stage},
    );
    return dir;
  };

  it("往返：lift 后 check 一致，compile 写出同样的数据；词整体后移时布局全跟着走", () => {
    const dir = episode();
    const check = run("check", "--episode", dir);
    expect(check.status, check.stderr).toBe(0);
    expect(check.stdout).toMatch(/layout 一致，route 一致，words 一致/);

    const out = path.join(dir, "out");
    expect(run("compile", "--episode", dir, "--out", out).status).toBe(0);
    for (const name of ["layout.json", "route.json", "words.json"]) {
      expect(JSON.parse(readFileSync(path.join(out, name), "utf8"))).toEqual(JSON.parse(readFileSync(path.join(dir, "data", name), "utf8")));
    }

    const shift = run("check", "--episode", dir, "--shift", "10");
    expect(shift.status, shift.stderr).toBe(0);
    expect(shift.stdout).toMatch(/布局：\d+ 个时间值全部 \+10 秒/);
  });

  it("时间写死成绝对秒时：check 仍一致，平移自测报出来", () => {
    const dir = episode();
    const data = JSON.parse(readFileSync(path.join(dir, "data/layout.json"), "utf8"));
    // 原样当源数据用 = 全部时间写死
    writeFileSync(path.join(dir, "source/layout.src.json"), JSON.stringify(data));
    // 路线也换成写死的原数据（原样的布局里没有 at，路线不能再引用元素事件）；源里的动作只有最后一个写 end
    const route = JSON.parse(readFileSync(path.join(dir, "data/route.json"), "utf8"));
    for (const action of route.zig.actions.slice(0, -1)) delete action.end;
    writeFileSync(path.join(dir, "source/route.src.json"), JSON.stringify(route));
    expect(run("check", "--episode", dir).status).toBe(0);
    const shift = run("check", "--episode", dir, "--shift", "10");
    expect(shift.status).toBe(1);
    expect(shift.stderr).toContain("平移自测不通过");
    expect(shift.stderr).toContain("layout.json › ");
  });

  it("--audio-src 只改写旁白路径；绝对路径退出码 2、不写产物", () => {
    const dir = episode();
    const file = path.join(dir, "source/route.src.json");
    const route = JSON.parse(readFileSync(file, "utf8"));
    route.audio = [{src: "narration.wav"}];
    writeFileSync(file, JSON.stringify(route));
    const out = path.join(dir, "out");
    const r = run("compile", "--episode", dir, "--out", out, "--audio-src", "demo/new.wav");
    expect(r.status, r.stderr).toBe(0);
    expect(JSON.parse(readFileSync(path.join(out, "route.json"), "utf8")).audio).toEqual([{src: "demo/new.wav"}]);

    const bad = path.join(dir, "bad");
    expect(run("compile", "--episode", dir, "--out", bad, "--audio-src", "/tmp/new.wav").status).toBe(2);
    expect(() => readFileSync(path.join(bad, "route.json"))).toThrow();
  });

  it("引用解不出时退出码 1、不写产物；缺文件时退出码 2", () => {
    const dir = episode();
    const file = path.join(dir, "source/layout.src.json");
    writeFileSync(file, readFileSync(file, "utf8").replace(/"at": "[^"]+"/, '"at": "P01:zzz"'));
    const out = path.join(dir, "out");
    const r = run("compile", "--episode", dir, "--out", out);
    expect(r.status).toBe(1);
    expect(r.stderr).toContain("layout.src.json");
    expect(() => readFileSync(path.join(out, "layout.json"))).toThrow();
    expect(run("check", "--episode", path.join(dir, "nowhere")).status).toBe(2);
  });
});
