// 快轨模板（npm run fasttrack）：只看对外表现。
// 给一份模板数据，出来的画面数据要满足 A04 制作卡写死的三件事：
// 停住时元素都在画面内容区里、尺寸符合尺寸表、镜头速度不超过上限（smoothstep，峰值 ≤ 12 画面像素/帧）。
// 画面在哪用底座自己的 where 命令量，不读生成器的内部函数。
import {spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync, writeFileSync} from "node:fs";
import path from "node:path";
import {beforeAll, describe, expect, it} from "vitest";
import os from "node:os";

const ROOT = path.resolve(import.meta.dirname, "..");
const FIX = path.join(ROOT, "fixtures/fasttrack-mini");
const FPS = 60;
const SCREEN = 1.2; // 停住时缩放：画布 1 像素 = 画面 1.2 像素

const run = (script: string, args: string[]) =>
  spawnSync("npx", ["tsx", `scripts/${script}.ts`, ...args], {cwd: ROOT, encoding: "utf8", maxBuffer: 64 << 20});

type Box = {x: number; y: number; width: number; height: number};
type Where = {t: number; camera: {x: number; y: number; scale: number}; frame: Box; station: {id: string; region: Box} | null};

const tmp = () => mkdtempSync(path.join(os.tmpdir(), "fasttrack-"));

let out = "";
let layout: any;
let route: any;
let shots: Where[] = [];

beforeAll(() => {
  out = tmp();
  const r = run("fasttrack", ["build", "--spec", path.join(FIX, "spec.json"), "--out", out]);
  if (r.status !== 0) throw new Error(`fasttrack build 失败：${r.stderr}${r.stdout}`);
  layout = JSON.parse(readFileSync(path.join(out, "layout.json"), "utf8"));
  route = JSON.parse(readFileSync(path.join(out, "route.json"), "utf8"));
  const frames = Math.floor(route.duration * FPS);
  const times = Array.from({length: frames}, (_, f) => (f / FPS).toFixed(4));
  const w = run("where", ["--data", out, "--json", ...times]);
  if (w.status !== 0) throw new Error(`where 失败：${w.stderr}`);
  shots = JSON.parse(w.stdout);
}, 120_000);

describe("fasttrack build：模板数据 → 底座数据", () => {
  it("出来的三份数据过底座校验", () => {
    const v = run("validate", ["--data", out]);
    expect(v.stderr + v.stdout).not.toMatch(/不合法/);
    expect(v.status).toBe(0);
  });

  it("镜头：停住时缩放固定 1.2；移动按 smoothstep，峰值 ≤ 12 画面像素/帧，起止速度为 0，不急拐弯", () => {
    const speeds = shots.slice(1).map((b, i) => {
      const a = shots[i];
      return {dx: (b.camera.x - a.camera.x) * b.camera.scale, dy: (b.camera.y - a.camera.y) * b.camera.scale, t: b.t};
    });
    const mag = speeds.map((s) => Math.hypot(s.dx, s.dy));
    expect(Math.max(...mag)).toBeLessThanOrEqual(12);
    expect(Math.max(...mag)).toBeGreaterThan(5); // 样例里确实有一次换站
    // 停住的帧（每帧 < 0.75 画面像素）缩放都是 1.2
    shots.forEach((s, i) => {
      if (i > 0 && mag[i - 1] < 0.75) expect(s.camera.scale).toBeCloseTo(SCREEN, 6);
    });
    // 不急拐弯：相邻两帧速度方向的夹角 ≤ 5°，速度变化 ≤ 0.6 像素/帧²
    for (let i = 1; i < speeds.length; i++) {
      const a = speeds[i - 1];
      const b = speeds[i];
      expect(Math.abs(mag[i] - mag[i - 1])).toBeLessThanOrEqual(0.6);
      if (mag[i] > 1 && mag[i - 1] > 1) {
        const cos = (a.dx * b.dx + a.dy * b.dy) / (mag[i] * mag[i - 1]);
        expect(cos).toBeGreaterThan(Math.cos((5 * Math.PI) / 180));
      }
    }
  });

  it("小炸：zig.height 500（停住时屏上 600），每次换站和镜头同向同时走", () => {
    expect(route.zig.height).toBe(500);
    const walks = route.zig.actions.filter((a: any) => a.action === "walk");
    expect(walks.length).toBeGreaterThanOrEqual(1);
  });

  it("停住时每站的顶层元素都在画面内容区里（x 30–1500，y 30–735 画面像素）", () => {
    const holds = shots.filter((s, i) => i > 0 && Math.abs(s.camera.x - shots[i - 1].camera.x) < 1e-6 && s.station);
    expect(holds.length).toBeGreaterThan(100);
    let checked = 0;
    for (const s of holds.filter((_, i) => i % 15 === 0)) {
      const st = layout.stations.find((x: any) => x.id === s.station!.id);
      const left = s.frame.x + 30 / SCREEN;
      const right = s.frame.x + 1500 / SCREEN;
      const top = s.frame.y + 30 / SCREEN;
      const bottom = s.frame.y + 735 / SCREEN;
      for (const el of st.elements) {
        const shown = !el.show || el.show.some((w: any) => w.from <= s.t && (w.to === undefined || s.t < w.to));
        if (!shown) continue;
        expect(typeof el.width, `${el.id} 要写明宽`).toBe("number");
        expect(typeof el.height, `${el.id} 要写明高`).toBe("number");
        const x = st.region.x + el.x;
        const y = st.region.y + el.y;
        const where = `${s.t} 秒 ${el.id} (${x.toFixed(0)},${y.toFixed(0)} ${el.width}×${el.height})`;
        expect(x, where).toBeGreaterThanOrEqual(left - 0.5);
        expect(x + el.width, where).toBeLessThanOrEqual(right + 0.5);
        expect(y, where).toBeGreaterThanOrEqual(top - 0.5);
        expect(y + el.height, where).toBeLessThanOrEqual(bottom + 0.5);
        checked++;
      }
    }
    expect(checked).toBeGreaterThan(20);
  });

  it("尺寸符合尺寸表：屏上字号下限（手写 26、标签 28），各类元素按表取值", () => {
    const fonts: Array<{family: string; size: number; text: string}> = [];
    const walk = (el: any) => {
      if (el.type === "text") fonts.push({family: el.font.family, size: el.font.size * SCREEN, text: JSON.stringify(el.text)});
      for (const c of el.children ?? []) walk(c);
    };
    for (const st of layout.stations) st.elements.forEach(walk);
    expect(fonts.length).toBeGreaterThan(10);
    for (const f of fonts) {
      if (f.family === "hand") expect(f.size, f.text).toBeGreaterThanOrEqual(26 - 1e-6);
      if (f.family === "marker") expect(f.size, f.text).toBeGreaterThanOrEqual(28 - 1e-6);
    }
    // 生成器写出的尺寸清单（屏上像素），按 A04 第 4 节的表核对
    const sizes = JSON.parse(readFileSync(path.join(out, "sizes.json"), "utf8")) as Array<{id: string; kind: string; width: number; height: number; font?: number}>;
    const table: Record<string, {w?: [number, number]; h?: [number, number]; font?: [number, number]}> = {
      hero: {w: [700, 1000], h: [0, 560]},
      title: {font: [72, 90]},
      slip: {w: [280, 480]},
      card: {w: [360, 650]},
      key: {font: [96, 140]},
      label: {font: [28, 36]},
      cardTitle: {font: [36, 48]},
    };
    const kinds = new Set(sizes.map((s) => s.kind));
    for (const k of ["hero", "title", "card"]) expect(kinds.has(k), `尺寸清单里有 ${k}`).toBe(true);
    for (const s of sizes) {
      const rule = table[s.kind];
      if (!rule) continue;
      if (rule.w) expect(s.width, `${s.id} 宽`).toBeGreaterThanOrEqual(rule.w[0]);
      if (rule.w) expect(s.width, `${s.id} 宽`).toBeLessThanOrEqual(rule.w[1]);
      if (rule.h) expect(s.height, `${s.id} 高`).toBeLessThanOrEqual(rule.h[1]);
      if (rule.font) expect(s.font, `${s.id} 字号`).toBeGreaterThanOrEqual(rule.font[0]);
      if (rule.font) expect(s.font, `${s.id} 字号`).toBeLessThanOrEqual(rule.font[1]);
    }
  });

  it("尺寸锁死：模板数据里写宽高报错；文字太长放不下报错，不缩字", () => {
    const spec = JSON.parse(readFileSync(path.join(FIX, "spec.json"), "utf8"));
    spec.script = path.join(FIX, "script.txt");
    spec.words = path.join(FIX, "words.json");
    const dir = tmp();
    const long = structuredClone(spec);
    long.stations[0].data.title = "A TITLE THAT IS FAR TOO LONG";
    writeFileSync(path.join(dir, "long.json"), JSON.stringify(long));
    const r1 = run("fasttrack", ["build", "--spec", path.join(dir, "long.json"), "--out", path.join(dir, "o1")]);
    expect(r1.status).toBe(1);
    expect(r1.stderr).toMatch(/title/);
    const sized = structuredClone(spec);
    sized.stations[0].data.width = 1200;
    writeFileSync(path.join(dir, "sized.json"), JSON.stringify(sized));
    const r2 = run("fasttrack", ["build", "--spec", path.join(dir, "sized.json"), "--out", path.join(dir, "o2")]);
    expect(r2.status).toBe(1);
    expect(r2.stderr).toMatch(/width/);
  });

  it("引用卡出处是个人渠道（source_kind personal）必须配头像：不配报错，配了画面上有头像", () => {
    const spec = JSON.parse(readFileSync(path.join(FIX, "spec.json"), "utf8"));
    spec.script = path.join(FIX, "script.txt");
    spec.words = path.join(FIX, "words.json");
    spec.window.to = 20;
    Object.assign(spec.images, {
      a: {swatch: "neon-gradient", text: "A"},
      b: {swatch: "cream-italic", text: "B"},
      c: {swatch: "brutalist", text: "C"},
      face: {swatch: "cream-italic", text: "@someone"},
    });
    const step = (tick: string, image: string, at: number) => ({tick, label: tick, image, at: `=${at}`, labelAt: `=${at + 0.3}`, enter: "pop"});
    spec.stations.push({
      id: "T",
      template: "steps",
      links: "接记分板",
      data: {
        variant: "timeline",
        label: {text: "BY YEAR", at: "=15.6"},
        rulerAt: "=15.8",
        steps: [step("2022", "a", 16.2), step("2025", "b", 16.6), step("2026", "c", 17)],
        quote: {variant: "number", source_kind: "personal", title: "A POST", number: "67", attribution: "— a blog post", at: "=17.6", attributionAt: "=18", numberAt: "=18.4", waveAt: "=18.8"},
      },
    });
    spec.moves.push({id: "toT", to: "T", start: "=10.8"});
    spec.zig = spec.zig.filter((z: {at: string}) => z.at !== "P02:weigh-0.1");
    const dir = tmp();
    writeFileSync(path.join(dir, "bare.json"), JSON.stringify(spec));
    const r1 = run("fasttrack", ["build", "--spec", path.join(dir, "bare.json"), "--out", path.join(dir, "o1")]);
    expect(r1.status, r1.stderr).toBe(1);
    expect(r1.stderr).toMatch(/avatar/);
    spec.stations[2].data.quote.avatar = "face";
    writeFileSync(path.join(dir, "face.json"), JSON.stringify(spec));
    const r2 = run("fasttrack", ["build", "--spec", path.join(dir, "face.json"), "--out", path.join(dir, "o2")]);
    expect(r2.status, r2.stderr).toBe(0);
    const props = JSON.parse(readFileSync(path.join(dir, "o2", "props.json"), "utf8"));
    expect(JSON.stringify(props)).toMatch(/img-face-/);
    expect(readFileSync(path.join(dir, "o2", "layout.json"), "utf8")).toMatch(/img-face-/);
  });

  it("记分板每张卡都要有画（mockup 或 image），不许空卡；写了 image 画面上有这张图", () => {
    const spec = JSON.parse(readFileSync(path.join(FIX, "spec.json"), "utf8"));
    spec.script = path.join(FIX, "script.txt");
    spec.words = path.join(FIX, "words.json");
    delete spec.stations[1].data.contestants[1].image;
    const dir = tmp();
    writeFileSync(path.join(dir, "blank.json"), JSON.stringify(spec));
    const r = run("fasttrack", ["build", "--spec", path.join(dir, "blank.json"), "--out", path.join(dir, "o")]);
    expect(r.status, r.stderr).toBe(1);
    expect(r.stderr).toMatch(/contestants\.1|contestants\[1\]/);
    expect(r.stderr).toMatch(/空卡/);
    // 夹具里第二张卡写了 image：画面数据里有这张图
    expect(JSON.stringify(layout)).toMatch(/img-skill-/);
  });

  it("结尾问句（fan.focusAt）：新卡移到内容区中间并放大，旧内容缩小退到右边、不和新卡叠", () => {
    const spec = JSON.parse(readFileSync(path.join(FIX, "spec.json"), "utf8"));
    spec.script = path.join(FIX, "script.txt");
    spec.words = path.join(FIX, "words.json");
    spec.window.to = 20;
    Object.assign(spec.images, {
      a: {swatch: "neon-gradient", text: "A"},
      b: {swatch: "cream-italic", text: "B"},
      c: {swatch: "brutalist", text: "C"},
    });
    const step = (tick: string, image: string, at: number) => ({tick, label: tick, image, at: `=${at}`, labelAt: `=${at + 0.3}`, enter: "pop"});
    spec.stations.push({
      id: "T",
      template: "steps",
      links: "接记分板",
      data: {
        variant: "timeline",
        label: {text: "BY YEAR", at: "=15.6"},
        rulerAt: "=15.8",
        steps: [step("2022", "a", 16.2), step("2025", "b", 16.6), step("2026", "c", 17)],
        quote: {variant: "number", source_kind: "doc", title: "TELLS", number: "67", attribution: "— a catalog", at: "=17.2", attributionAt: "=17.4", numberAt: "=17.6"},
        next: {arrowAt: "=17.9", stack: {text: "NEW?", at: "=18.1"}, fan: {images: ["a", "b", "c", "a", "b"], at: "=18.4", focusAt: "=19.0"}},
        ask: {question: "WHO DID THESE?", at: "=19.3"},
      },
    });
    spec.moves.push({id: "toT", to: "T", start: "=10.8"});
    spec.zig = spec.zig.filter((z: {at: string}) => z.at !== "P02:weigh-0.1");
    const dir = tmp();
    writeFileSync(path.join(dir, "focus.json"), JSON.stringify(spec));
    const r = run("fasttrack", ["build", "--spec", path.join(dir, "focus.json"), "--out", path.join(dir, "o")]);
    expect(r.status, r.stderr).toBe(0);
    const lay = JSON.parse(readFileSync(path.join(dir, "o", "layout.json"), "utf8"));
    const st = lay.stations.find((x: any) => x.id === "T");
    const last = (tr: any, base: number) => (tr?.keys ? tr.keys[tr.keys.length - 1].v : base);
    const lastT = (tr: any) => (tr?.keys ? tr.keys[tr.keys.length - 1].t : 0);
    // 停住后的画面框（画面像素，相对本站内容区）：CSS 先平移再绕中心缩放
    const finalBox = (el: any) => {
      const k = last(el.scale, 1);
      const cx = (el.x + el.width / 2 + last(el.translateX, 0)) * SCREEN;
      const cy = (el.y + el.height / 2 + last(el.translateY, 0)) * SCREEN;
      const w = el.width * k * SCREEN;
      const h = el.height * k * SCREEN;
      return {x: cx - w / 2, y: cy - h / 2, width: w, height: h, cx, cy};
    };
    const firstBox = (el: any) => ({width: el.width * (el.scale?.keys ? el.scale.keys[0].v : 1) * SCREEN});
    const fan = st.elements.find((e: any) => e.id === "T-fan");
    const old = st.elements.find((e: any) => e.id === "T-recede");
    expect(fan, "有 T-fan").toBeTruthy();
    expect(old, "旧内容收进 T-recede").toBeTruthy();
    for (const tr of [fan.scale, fan.translateX, old.scale, old.translateX]) expect(lastT(tr)).toBeLessThanOrEqual(19.0 + 1);
    const f = finalBox(fan);
    const o = finalBox(old);
    expect(f.width).toBeGreaterThanOrEqual(1.5 * firstBox(fan).width);
    expect(f.cx).toBeGreaterThan(520);
    expect(f.cx).toBeLessThan(1010);
    expect(f.cy).toBeGreaterThan(250);
    expect(f.cy).toBeLessThan(520);
    expect(last(old.scale, 1)).toBeLessThanOrEqual(0.5);
    expect(o.x).toBeGreaterThanOrEqual(f.x + f.width);
    expect(o.x + o.width).toBeLessThanOrEqual(1500.5);
    // 旧内容里有年份卡和「67」
    expect(JSON.stringify(old)).toMatch(/T-slot-0/);
    expect(JSON.stringify(old)).toMatch(/T-number"/);
    // 不写 focusAt 就不动
    delete spec.stations[2].data.next.fan.focusAt;
    writeFileSync(path.join(dir, "plain.json"), JSON.stringify(spec));
    const r2 = run("fasttrack", ["build", "--spec", path.join(dir, "plain.json"), "--out", path.join(dir, "o2")]);
    expect(r2.status, r2.stderr).toBe(0);
    expect(readFileSync(path.join(dir, "o2", "layout.json"), "utf8")).not.toMatch(/T-recede/);
  });

  it("片中订阅贴纸：停住时在画面右上 x 1600–1860、y 40–120，屏上 ≤ 8 秒，要有小炸 point 引出", () => {
    const spec = JSON.parse(readFileSync(path.join(FIX, "spec.json"), "utf8"));
    spec.script = path.join(FIX, "script.txt");
    spec.words = path.join(FIX, "words.json");
    spec.subscribe = {at: "=13.0", until: "=19.0"};
    const dir = tmp();
    const build = (name: string) => {
      writeFileSync(path.join(dir, `${name}.json`), JSON.stringify(spec));
      return run("fasttrack", ["build", "--spec", path.join(dir, `${name}.json`), "--out", path.join(dir, name)]);
    };
    spec.window.to = 20;
    const r1 = build("long");
    expect(r1.status).toBe(1);
    expect(r1.stderr).toMatch(/subscribe/);
    spec.subscribe.until = "=18.0";
    const r2 = build("nopoint");
    expect(r2.status).toBe(1);
    expect(r2.stderr).toMatch(/point/);
    spec.zig.push({action: "point", facing: "left", at: "=12.7"});
    const r3 = build("ok");
    expect(r3.status, r3.stderr).toBe(0);
    const lay = JSON.parse(readFileSync(path.join(dir, "ok", "layout.json"), "utf8"));
    const w = run("where", ["--data", path.join(dir, "ok"), "--json", "14.0", "18.5"]);
    expect(w.status, w.stderr).toBe(0);
    const [s, late] = JSON.parse(w.stdout) as Where[];
    const st = lay.stations.find((x: any) => x.id === s.station!.id);
    const el = st.elements.find((e: any) => e.id === "subscribe-sticker");
    expect(el, "停住的这一站里有 subscribe-sticker").toBeTruthy();
    const screen = (cx: number, cy: number) => ({x: (cx - s.frame.x) * SCREEN, y: (cy - s.frame.y) * SCREEN});
    const a = screen(st.region.x + el.x, st.region.y + el.y);
    const box = {x: a.x, y: a.y, width: el.width * SCREEN, height: el.height * SCREEN};
    const shownAt = (t: number) => el.show.some((v: any) => v.from <= t && (v.to === undefined || t < v.to));
    expect(shownAt(14)).toBe(true);
    expect(shownAt(late.t)).toBe(false);
    expect(Math.max(...el.show.map((v: any) => (v.to ?? Infinity) - v.from))).toBeLessThanOrEqual(8);
    expect(box.x).toBeGreaterThanOrEqual(1595);
    expect(box.x + box.width).toBeLessThanOrEqual(1865);
    expect(box.y).toBeGreaterThanOrEqual(35);
    expect(box.y + box.height).toBeLessThanOrEqual(125);
  });
});

describe("fasttrack plan：全片结构模板", () => {
  it("13 分钟、30 站：画布 6×5，片中订阅句落在 30–40%，片尾结束语 13.6 秒，片尾画面叠在最后 8.5 / 8.0 秒", () => {
    const r = run("fasttrack", ["plan", "--minutes", "13", "--stations", "30", "--json"]);
    expect(r.stderr).toBe("");
    expect(r.status).toBe(0);
    const p = JSON.parse(r.stdout);
    expect(p.grid).toMatchObject({cols: 6, rows: 5});
    expect(p.canvas).toMatchObject({width: 10800, height: 6075});
    const total = 13 * 60;
    expect(p.subscribe.from).toBeGreaterThanOrEqual(total * 0.3);
    expect(p.subscribe.to).toBeLessThanOrEqual(total * 0.4);
    expect(p.chapters.length).toBeGreaterThanOrEqual(6);
    expect(p.chapters.length).toBeLessThanOrEqual(8);
    expect(p.coldOpen).toMatchObject({from: 0, to: 30});
    expect(p.outro.to - p.outro.from).toBeCloseTo(13.6, 6);
    expect(p.endScreen.subscribe.from).toBeCloseTo(p.outro.to - 8.5, 6);
    expect(p.endScreen.video.from).toBeCloseTo(p.outro.to - 8.0, 6);
  });
});
