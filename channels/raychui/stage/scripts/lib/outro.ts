// 把片尾结束语（一组可复用的数据：outro.json 加它的 words.json 和录音）接到某一期的末尾。
//
// 结束语的时间都相对它自己的开头；接上时整体移到 at（本期里结束语开始的时刻：全景停稳后小炸起跳的那一刻）：
// - 路线：追加一条从 at + voice.at 开始播的结束语录音（audio[].at），本期原有的音轨不动；加上前景小炸 front
//   （动作和关键帧移 at，最后一个动作延到片尾）；片长定为口播说完后 tail 秒（1–2 秒）。
//   结束语自带的音效（sfx）移 at 后接在本期音效之后（片长之外的去掉）。
// - 逐词时间表：结束语的字幕句移 at + voice.at，接在本期最后一句之后，作为独立的一段；本期原有的句子一个字不动。
// - 画布布局原样。
// 路线里已经带着结束语时（锚点编译器的产物）只补字幕，见 restoreOutroCaptions。
// 镜头、画布上的小炸不动：全景和小炸停在哪里由本期路线负责（结束语开始时镜头要已停在全景，小炸站着）。
type Raw = {layout: unknown; route: any; words: any};

export type Outro = {
  version: 1;
  text: string;
  /** src 相对本期素材根（本期素材根取大文件库根时就是大文件库里的路径）；at 是录音在结束语里开始的时刻 */
  voice: {src: string; at: number; seconds: number; sha256?: string};
  words: string;
  /** 结束语总长、口播说完的时刻（相对结束语开头） */
  duration: number;
  speechEnd: number;
  front: {frame?: {width: number; height: number}; resolution?: number; actions: any[]; keys: any[]; backdrop?: any; buttons?: any};
  /** 可省：结束语自带的音效（起跳、落地、挥手等），at 相对结束语开头；src 相对本期素材根，同 route.sfx */
  sfx?: Array<{src: string; at: number; volume: number}>;
};

export type OutroWords = {version: 1; sentences: any[]};

export type AttachOptions = {
  /** 本期里结束语开始的时刻（秒） */
  at: number;
  /** 口播说完后留几秒（1–2），默认按 outro.json（duration − speechEnd） */
  tail?: number;
  /** 录音在本期素材根下的路径，默认 outro.voice.src */
  audioSrc?: string;
};

const r3 = (v: number) => Math.round(v * 1000) / 1000;

const lastWordEnd = (words: any): number => {
  let end = 0;
  for (const s of words.sentences) for (const line of s.lines) for (const w of line) end = Math.max(end, w.end);
  return end;
};

/** 结束语的字幕句整体移到 speechAt（录音在本期里开始的时刻） */
const captionsAt = (outroWords: OutroWords, speechAt: number): any[] =>
  outroWords.sentences.map((s: any) => ({
    start: r3(s.start + speechAt),
    end: r3(s.end + speechAt),
    lines: s.lines.map((line: any[]) => line.map((w) => ({text: w.text, start: r3(w.start + speechAt), end: r3(w.end + speechAt)}))),
  }));

const appendCaptions = (words: any, moved: any[]) => {
  const last = words.sentences[words.sentences.length - 1];
  if (last && moved.length && last.end > moved[0].start) {
    throw new Error(`本期最后一句字幕到 ${last.end} 秒才撤下，晚于结束语第一句出现（${moved[0].start} 秒）；at 要往后放`);
  }
  words.sentences = [...words.sentences, ...moved];
};

/** 两个时刻差在取整误差内（编译产物留 6 位小数，这里留 3 位） */
const same = (a: number, b: number) => Math.abs(a - b) <= 0.002;

/**
 * 路线里已经带着这一段结束语时（锚点编译器的产物：画面和录音跟着配音移过了，重新对齐出的逐词时间表只有正文），
 * 只按路线里录音开始的时刻把字幕补回去。字幕已经在就原样返回。
 * 返回 null：路线里不是这段结束语（动作或录音时刻对不上，或和给定的 at 不同）。
 */
export const restoreOutroCaptions = (route: any, words: any, outro: Outro, outroWords: OutroWords, at?: number): {words: any; at: number; added: number} | null => {
  const actions: any[] = route.front?.actions ?? [];
  if (!actions.length) return null;
  const from: number = actions[0].start;
  if (at !== undefined && !same(at, from)) return null;
  const performed = actions.every((a, i) => {
    const o = outro.front.actions[i];
    return o && a.action === o.action && same(a.start - from, o.start);
  });
  const voice = (route.audio ?? []).find((a: any) => a.at !== undefined && same(a.at, from + outro.voice.at));
  if (!performed || !voice) return null;

  const moved = captionsAt(outroWords, voice.at);
  const starts = (sentences: any[]): number[] => sentences.flatMap((s) => s.lines.flat().map((w: any) => w.start));
  const expected = starts(moved);
  const present = starts(words.sentences).filter((t) => t >= voice.at - 0.002);
  if (present.length === expected.length && present.every((t, i) => same(t, expected[i]))) return {words, at: from, added: 0};
  const out = structuredClone(words);
  appendCaptions(out, moved);
  return {words: out, at: from, added: moved.length};
};

/** 返回接好的三份数据和提醒（不致命的问题）；不能接时抛错，说明原因 */
export const attachOutro = (d: Raw, outro: Outro, outroWords: OutroWords, o: AttachOptions): {data: Raw; notes: string[]} => {
  const {layout, route, words} = structuredClone(d);
  const notes: string[] = [];
  const at = o.at;
  if (!(at >= 0)) throw new Error(`at（${at}）要是不小于 0 的秒数`);
  if (route.front) throw new Error("本期路线已经有前景小炸（front），不能再接一段结束语");
  const tail = o.tail ?? r3(outro.duration - outro.speechEnd);
  if (!(tail >= 1 && tail <= 2)) throw new Error(`口播说完后留的时间要在 1–2 秒（现在 ${tail}）`);

  const spoken = lastWordEnd(words);
  if (at < spoken) throw new Error(`at（${at}）早于本期最后一个词说完（${spoken}），结束语要接在本期口播之后`);
  const speechAt = r3(at + outro.voice.at);
  const duration = r3(at + outro.speechEnd + tail);
  if (route.duration > duration) {
    throw new Error(`本期路线的片长 ${route.duration} 秒比结束语结束（${duration} 秒）还长，at 要往后放或先截短本期`);
  }

  // 提醒：镜头在结束语里还在动、画布上的小炸起跳时还在走
  const moving = route.camera.keys.filter((k: any) => k.t > at);
  if (moving.length) notes.push(`镜头在 at（${at}）之后还有 ${moving.length} 个关键帧：结束语开始时镜头应已停在全景`);
  const acting = route.zig.actions.find((a: any) => a.start <= at && at < a.end);
  if (acting?.action === "walk") notes.push(`画布上的小炸在 at（${at}）还在走（zig.actions），起跳前应已站定`);

  // 字幕：接在本期最后一句之后
  appendCaptions(words, captionsAt(outroWords, speechAt));

  // 路线：片长、录音、前景小炸
  route.duration = duration;
  route.audio = [...(route.audio ?? []), {src: o.audioSrc ?? outro.voice.src, at: speechAt}];
  const sfx = (outro.sfx ?? []).map((x) => ({...x, at: r3(x.at + at)})).filter((x) => x.at < duration);
  if (sfx.length < (outro.sfx ?? []).length) notes.push(`结束语有 ${(outro.sfx ?? []).length - sfx.length} 条音效落在片长之外，已去掉`);
  route.sfx = [...(route.sfx ?? []), ...sfx].sort((a: any, b: any) => a.at - b.at);
  const actions = outro.front.actions
    .map((a: any) => ({...a, start: r3(a.start + at), end: r3(a.end + at)}))
    .filter((a: any) => a.start < duration);
  actions[actions.length - 1].end = duration;
  route.front = {
    ...(outro.front.frame ? {frame: outro.front.frame} : {}),
    ...(outro.front.resolution === undefined ? {} : {resolution: outro.front.resolution}),
    actions,
    keys: outro.front.keys.map((k: any) => ({...k, t: r3(k.t + at)})),
    ...(outro.front.backdrop
      ? {backdrop: {...outro.front.backdrop, from: r3(outro.front.backdrop.from + at), to: r3(outro.front.backdrop.to + at)}}
      : {}),
    ...(outro.front.buttons
      ? {
          buttons: {
            ...outro.front.buttons,
            from: r3(outro.front.buttons.from + at),
            to: r3(outro.front.buttons.to + at),
            items: outro.front.buttons.items.map((b: any) => ({...b, at: r3(b.at + at)})),
          },
        }
      : {}),
  };
  return {data: {layout, route, words}, notes};
};
