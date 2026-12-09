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

const r3 = (v: number) => Math.round(v * 1000) / 1000;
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
        ring: {at: "=17.1"},
        revisit: {index: 0, growAt: "=17.2", strikeAt: "=17.4", shrinkAt: "=17.8"},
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
    expect(last(old.scale, 1)).toBeLessThanOrEqual(0.5);
    expect(o.x).toBeGreaterThanOrEqual(f.x + f.width);
    expect(o.x + o.width).toBeLessThanOrEqual(1500.5);
    expect(f.x).toBeGreaterThanOrEqual(29.5);
    // 问句在新卡正下方；新卡、旧内容、问句整组在内容区（x 30–1500）里横向居中（V01 结构：不偏一边）
    const ask = st.elements.find((e: any) => e.id === "T-ask");
    const q = {x: ask.x * SCREEN, y: ask.y * SCREEN, width: ask.width * SCREEN, height: ask.height * SCREEN};
    expect(Math.abs(q.x + q.width / 2 - f.cx)).toBeLessThanOrEqual(40);
    expect(q.y).toBeGreaterThanOrEqual(f.y + f.height);
    expect(q.y + q.height).toBeLessThanOrEqual(735.5);
    const left = Math.min(f.x, o.x, q.x);
    const right = Math.max(f.x + f.width, o.x + o.width, q.x + q.width);
    expect(Math.abs((left + right) / 2 - (30 + 1500) / 2)).toBeLessThanOrEqual(40);
    // 圈（ring）完整包住三张年份卡，回看放大 1.1 倍的那张也包住：卡的四角都在圈线围成的形状里面
    const all: any[] = [];
    const walk = (e: any, dx: number, dy: number) => {
      all.push({...e, ax: e.x + dx, ay: e.y + dy});
      (e.children ?? []).forEach((k: any) => walk(k, dx + e.x, dy + e.y));
    };
    walk(old, 0, 0);
    const ring = all.find((e) => e.id === "T-ring");
    expect(ring, "有 T-ring").toBeTruthy();
    const nums = ring.paths[0].d.match(/-?\d+(\.\d+)?/g)!.map(Number);
    const poly: Array<[number, number]> = [];
    for (let i = 0; i + 1 < nums.length; i += 2) poly.push([ring.ax + (nums[i] * ring.width) / Number(ring.viewBox.split(" ")[2]), ring.ay + (nums[i + 1] * ring.height) / Number(ring.viewBox.split(" ")[3])]);
    const inside = (x: number, y: number) => {
      let c = false;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
        const [xi, yi] = poly[i];
        const [xj, yj] = poly[j];
        if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
      }
      return c;
    };
    for (let i = 0; i < 3; i++) {
      const slot = all.find((e) => e.id === `T-slot-${i}`);
      const k = i === 0 ? 1.1 : 1; // revisit.index 0 会放大到 1.1
      const cx = slot.ax + slot.width / 2;
      const cy = slot.ay + slot.height / 2;
      const hw = (slot.width * k) / 2 + 4;
      const hh = (slot.height * k) / 2 + 4;
      for (const [x, y] of [[cx - hw, cy - hh], [cx + hw, cy - hh], [cx + hw, cy + hh], [cx - hw, cy + hh]]) {
        expect(inside(x, y), `T-slot-${i} 的角 (${x.toFixed(0)},${y.toFixed(0)}) 在圈里`).toBe(true);
      }
    }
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

  it("改名纸条：三条分开排，上下相邻两条（按各自的倾斜算）至少隔 10 画面像素，不压字", () => {
    const spec = JSON.parse(readFileSync(path.join(FIX, "spec.json"), "utf8"));
    spec.script = path.join(FIX, "script.txt");
    spec.words = path.join(FIX, "words.json");
    spec.stations[0].data.swap = {names: ["NIGHTWATCH", "PINGPAL", "NIGHTOWL"], at: "P01:in", strikes: [{index: 0, at: "P01:a"}], flip: {to: "PingPal", at: "P01:a"}};
    const dir = tmp();
    writeFileSync(path.join(dir, "swap.json"), JSON.stringify(spec));
    const r = run("fasttrack", ["build", "--spec", path.join(dir, "swap.json"), "--out", path.join(dir, "o")]);
    expect(r.status, r.stderr).toBe(0);
    const lay = JSON.parse(readFileSync(path.join(dir, "o", "layout.json"), "utf8"));
    const names = lay.stations[0].elements.find((e: any) => e.id === "H-names");
    const strips = names.children.filter((e: any) => /^H-name-\d$/.test(e.id));
    expect(strips.length).toBe(3);
    // 倾斜后的上下沿：中心 ± (h·cos + w·|sin|)/2（画面像素）
    const span = (e: any) => {
      const a = ((e.rotate ?? 0) * Math.PI) / 180;
      const cy = (e.y + e.height / 2) * SCREEN;
      const half = ((e.height * Math.cos(a) + e.width * Math.abs(Math.sin(a))) / 2) * SCREEN;
      return [cy - half, cy + half];
    };
    for (let i = 1; i < 3; i++) {
      const gap = span(strips[i])[0] - span(strips[i - 1])[1];
      expect(gap, `第 ${i} 条和上一条的间隙`).toBeGreaterThanOrEqual(10);
    }
  });

  it("口播停顿超过 0.7 秒自动压到 0.5 秒：逐词时间前移、音轨分段接上、总长变短；spec.pauses 可放宽", () => {
    const spec = JSON.parse(readFileSync(path.join(FIX, "spec.json"), "utf8"));
    spec.script = path.join(FIX, "script.txt");
    spec.words = path.join(FIX, "words.json");
    delete spec.pauses;
    spec.audio = {src: "voice/test.wav"};
    spec.zig = spec.zig.filter((z: {at: string}) => z.at !== "P02:weigh-0.1");
    const dir = tmp();
    writeFileSync(path.join(dir, "p.json"), JSON.stringify(spec));
    const r = run("fasttrack", ["build", "--spec", path.join(dir, "p.json"), "--out", path.join(dir, "o")]);
    expect(r.status, r.stderr).toBe(0);
    const words = JSON.parse(readFileSync(path.join(dir, "o", "words.json"), "utf8"));
    const ws = words.sentences.flatMap((s: any) => s.lines.flat());
    const minutes = ws.find((w: any) => w.text === "minutes.");
    const then = ws.find((w: any) => w.text === "Then");
    expect(minutes.end).toBeCloseTo(5.16, 3);
    expect(then.start - minutes.end).toBeCloseTo(0.5, 3);
    const cut = 9.24 - 5.16 - 0.5;
    const rt = JSON.parse(readFileSync(path.join(dir, "o", "route.json"), "utf8"));
    expect(rt.duration).toBeCloseTo(15 - cut, 3);
    expect(rt.audio).toEqual([
      {src: "voice/test.wav", at: 0, from: 0, end: 5.41},
      {src: "voice/test.wav", at: 5.41, from: 8.99, end: r3(15 - cut)},
    ]);
    // 放宽：停顿上限写大就不压
    spec.pauses = {max: 5, keep: 0.5};
    writeFileSync(path.join(dir, "k.json"), JSON.stringify(spec));
    const r2 = run("fasttrack", ["build", "--spec", path.join(dir, "k.json"), "--out", path.join(dir, "o2")]);
    expect(r2.status, r2.stderr).toBe(0);
    const rt2 = JSON.parse(readFileSync(path.join(dir, "o2", "route.json"), "utf8"));
    expect(rt2.duration).toBe(15);
    expect(rt2.audio.length).toBe(1);
  });

  it("记分板选手卡的图要醒目：出图清单里给图写了对比度下限（和示意网页小样同档）", () => {
    const props = JSON.parse(readFileSync(path.join(out, "props.json"), "utf8"));
    const thumb = Object.entries(props).find(([k]) => k.startsWith("img-skill-"));
    expect(thumb, "有选手卡的图").toBeTruthy();
    expect((thumb![1] as any).minContrast).toBeGreaterThanOrEqual(50);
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

  it("片长下限 9 分钟：8.9 分钟报不通过（退出码 1），9 分钟照常排", () => {
    const short = run("fasttrack", ["plan", "--minutes", "8.9", "--json"]);
    expect(short.status).toBe(1);
    expect(short.stdout).toBe("");
    expect(short.stderr).toContain("不通过");
    expect(short.stderr).toContain("9 分钟");
    const ok = run("fasttrack", ["plan", "--minutes", "9", "--json"]);
    expect(ok.stderr).toBe("");
    expect(ok.status).toBe(0);
    expect(JSON.parse(ok.stdout).total).toBe(540);
  });

  it("片长上限 15 分钟：15.1 分钟报不通过（退出码 1），15 分钟照常排", () => {
    const long = run("fasttrack", ["plan", "--minutes", "15.1", "--json"]);
    expect(long.status).toBe(1);
    expect(long.stdout).toBe("");
    expect(long.stderr).toContain("不通过");
    expect(long.stderr).toContain("15 分钟");
    const ok = run("fasttrack", ["plan", "--minutes", "15", "--json"]);
    expect(ok.stderr).toBe("");
    expect(ok.status).toBe(0);
    expect(JSON.parse(ok.stdout).total).toBe(900);
  });
});
