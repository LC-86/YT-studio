// 从全片数据截出到某一时刻为止的一份（流程第 08 步交“开头部分”时用；检查工具按 route.json 的 duration 核对成片）。
//
// - 画布布局原样；片长改为截止时刻。
// - 字幕：保留在截止时刻前结束的句子；截止时刻落在一句中间时报错（截在句末，留一点尾巴）。
// - 镜头、小炸位置：截止时刻之后的关键帧去掉；截止时刻落在一段移动中间时补关键帧，
//   缓动段按帧补（每 1/60 秒一个），截出范围内每一帧的取景和位置都与全片相同。
// - 小炸动作、手持道具：截止时刻之后开始的去掉，跨过截止时刻的截短。音效：之后的去掉。
// - 旁白：在最后一个保留的词和下一个词的中点收住（audio[].end），不把下一句的开头带进来。
import {sampleKeys} from "../../src/anim";

type Raw = {layout: any; route: any; words: any};
type Key = {t: number; ease?: "linear" | "cubic"; [k: string]: unknown};

const FPS = 60;
const r6 = (v: number) => Math.round(v * 1e6) / 1e6;
const r3 = (v: number) => Math.round(v * 1e3) / 1e3;

/** 截短一串关键帧（fields 是要插值的字段名） */
const cutKeys = (keys: Key[], end: number, fields: string[]): Key[] => {
  const kept = keys.filter((k) => k.t <= end);
  const next = keys.find((k) => k.t > end);
  if (!next || kept.length === 0 || kept[kept.length - 1].t === end) return kept;
  const at = (t: number): Key => {
    const k: Key = {t: r6(t), ease: "linear"};
    for (const f of fields) k[f] = r6(sampleKeys(keys.map((q) => ({t: q.t, v: q[f] as number, ease: q.ease})), t));
    return k;
  };
  const from = kept[kept.length - 1].t;
  const add: Key[] = [];
  if ((next.ease ?? "linear") !== "linear") {
    for (let f = Math.floor(from * FPS) + 1; f / FPS < end - 1e-9; f++) if (f / FPS > from + 1e-9) add.push(at(f / FPS));
  }
  add.push(at(end));
  return [...kept, ...add];
};

export const cutEpisode = (d: Raw, end: number): Raw => {
  const {layout, route, words} = structuredClone(d);
  if (!(end > 0) || !(end < route.duration)) throw new Error(`截止时刻 ${end} 不在片内（0–${route.duration} 秒之间）`);

  const sentences: any[] = [];
  let dropped: any[] = [];
  words.sentences.forEach((s: any, i: number) => {
    if (s.end <= end) sentences.push(s);
    else if (s.start < end) throw new Error(`截止时刻 ${end} 落在字幕句子 sentences[${i}] 中间（${s.start}–${s.end} 秒），请截在句末`);
    else dropped.push(s);
  });
  dropped = dropped.flatMap((s) => s.lines.flat());
  const keptWords = sentences.flatMap((s) => s.lines.flat());

  route.duration = end;
  route.camera.keys = cutKeys(route.camera.keys, end, ["x", "y", "scale"]);
  route.zig.path = cutKeys(route.zig.path, end, ["x", "y"]);
  route.zig.actions = route.zig.actions.filter((a: any) => a.start < end).map((a: any) => ({...a, end: Math.min(a.end, end)}));
  route.zig.holds = (route.zig.holds ?? []).filter((h: any) => h.start < end).map((h: any) => ({...h, end: Math.min(h.end, end)}));
  route.sfx = (route.sfx ?? []).filter((s: any) => s.at < end);
  if (dropped.length && keptWords.length) {
    const stop = r3(Math.min(end, (keptWords[keptWords.length - 1].end + dropped[0].start) / 2));
    route.audio = (route.audio ?? []).map((a: any) => ({...a, end: Math.min(a.end ?? Infinity, stop)}));
  } else {
    route.audio = (route.audio ?? []).map((a: any) => (a.end !== undefined && a.end > end ? {...a, end} : a));
  }
  return {layout, route, words: {...words, sentences}};
};
