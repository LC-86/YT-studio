// 验收：纸面部件库（channels/raychui/parts/）接入底座。
// ① v11 的数据改用部件库表达后，展开结果与抽取部件前的 v11 数据完全相同（库贴图与 v11 原图逐字节相同），
//    所以底座渲出的画面不变；真正的画面对比见 npm run check:v11。
// ② 每件部件有两组文字或数据不同的预览数据，只换数据、不改部件代码就能通过底座校验。
// ③ 部件名、可替换项写错时，报错指明位置。
import {readFileSync} from "node:fs";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {LIBRARY_FROM_V11} from "../../parts/src/library";
import {CATALOG, buildPreviewEpisode, loadSamples} from "../../parts/src/preview";
import {formatProblems, validateEpisode} from "../src/contract/validate";

const FIX = path.resolve(import.meta.dirname, "../fixtures/v11");
const read = (file: string) => JSON.parse(readFileSync(file, "utf8"));
const v11 = () => ({
  layout: read(path.join(FIX, "layout.json")),
  route: read(path.join(FIX, "route.json")),
  words: read(path.join(FIX, "words.json")),
});

/** 把库贴图路径换回 v11 素材里的原路径 */
const toV11Paths = (x: unknown): unknown => {
  if (typeof x === "string") return LIBRARY_FROM_V11[x] ?? x;
  if (Array.isArray(x)) return x.map(toV11Paths);
  if (x && typeof x === "object") return Object.fromEntries(Object.entries(x).map(([k, v]) => [k, toV11Paths(v)]));
  return x;
};

/** 遍历原始布局数据里的元素，包括部件参数里夹带的元素 */
const walkRaw = (els: any[], visit: (el: any) => void) => {
  for (const el of els) {
    visit(el);
    walkRaw(el.children ?? [], visit);
    walkRaw(el.params?.before ?? [], visit);
    walkRaw(el.params?.children ?? [], visit);
  }
};

describe("底座用部件库重渲 v11", () => {
  it("v11 的胶带、印章、便签、贴片、会动的贴纸都从部件库引用", () => {
    const layout = v11().layout;
    const all = [...layout.decor.flatMap((d: any) => d.elements), ...layout.stations.flatMap((s: any) => s.elements)];
    const counts: Record<string, number> = {};
    const raw: string[] = [];
    let tapes = 0;
    walkRaw(all, (el) => {
      if (el.type === "part") {
        counts[el.part] = (counts[el.part] ?? 0) + 1;
        tapes += el.params?.tapes?.length ?? 0;
      }
      if (el.type === "image" && typeof el.src === "string" && /(tape|sticky|stamp|photo|cutout)-/.test(el.src)) raw.push(el.src);
    });
    expect(raw).toEqual([]);
    expect(counts).toEqual({stamp: 7, "sticky-note": 7, patch: 4, "live-sticker": 2});
    expect(tapes).toBe(13);
  });

  it("展开后与抽取部件前的 v11 布局相同", () => {
    const now = validateEpisode(v11());
    if (!now.ok) throw new Error(formatProblems(now.problems));
    const before = validateEpisode({...v11(), layout: read(path.join(import.meta.dirname, "v11-layout-before-parts.json"))});
    if (!before.ok) throw new Error(formatProblems(before.problems));
    expect(toV11Paths(now.data.layout)).toEqual(before.data.layout);
  });
});

describe("部件预览：每件两组数据，不改部件代码", () => {
  const samples = loadSamples();

  it("部件目录里的每一件都有预览数据", () => {
    expect(samples.map((s) => s.entry).sort()).toEqual(CATALOG.map((c) => c.entry).sort());
  });

  for (const c of CATALOG) {
    describe(c.entry, () => {
      const s = samples.find((x) => x.entry === c.entry);

      it("有两组，文字或数据不同", () => {
        expect(s?.sets.length).toBe(2);
        const [a, b] = s!.sets;
        expect(JSON.stringify(a.elements) + JSON.stringify(a.make)).not.toBe(JSON.stringify(b.elements) + JSON.stringify(b.make));
      });

      it("每组都用到这件部件", () => {
        for (const set of s!.sets) {
          const used = new Set<string>();
          walkRaw(set.elements, (el) => el.type === "part" && used.add(el.part));
          const made = new Set((set.make ?? []).map((m) => m[0]));
          for (const p of c.uses.parts ?? []) expect(used, `${set.name} 用到部件 ${p}`).toContain(p);
          for (const r of c.uses.make ?? []) expect(made, `${set.name} 用到贴图工序 ${r}`).toContain(r);
        }
      });
    });
  }

  it("全部预览数据放进一期，底座校验通过", () => {
    const ep = buildPreviewEpisode(samples);
    const r = validateEpisode(ep);
    if (!r.ok) throw new Error(formatProblems(r.problems));
  });
});

describe("部件写错时的报错", () => {
  const withElement = (el: unknown) => {
    const d = v11();
    d.layout.stations[0].elements.push(el);
    const r = validateEpisode(d);
    if (r.ok) throw new Error("预期不合法，但校验通过了");
    return formatProblems(r.problems);
  };

  it("部件名不存在", () => {
    expect(withElement({type: "part", part: "ruler", params: {}})).toMatch(/^layout\.json › stations\[0\]\.elements\[\d+\]\.part：/m);
  });

  it("可替换项写错", () => {
    const msg = withElement({type: "part", part: "sticky-note", params: {paper: "yellow", width: "wide", title: "x"}});
    expect(msg).toMatch(/^layout\.json › stations\[0\]\.elements\[\d+\]\.params\.width：/m);
  });

  it("胶带颜色不在库里", () => {
    const msg = withElement({type: "part", part: "tape", params: {color: "pink"}});
    expect(msg).toMatch(/^layout\.json › stations\[0\]\.elements\[\d+\]\.params\.color：/m);
  });
});
