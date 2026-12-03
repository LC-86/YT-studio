import {FPS, RULER} from "./theme";

/**
 * Public parameters of the time-comparison master (inputs/*.json).
 * Every time is in seconds from the start of THIS clip (0 = first sample of the voice clip).
 */
export type Item = {
  /** State word, e.g. "Current", "Goal", "Stretch", "Before", "Measured". Shown as "Label:". */
  label: string;
  /** Value with its unit exactly as shown, e.g. "10 s", "200 ms", "3 h". Appears in one piece. */
  value: string;
  /** The same value in seconds. Places the flag on the shared ruler. */
  seconds: number;
  /** Clip time of the word that should land the number (e.g. onset of "ten"). */
  at: number;
  /** "actual" = already happened / current state (solid card); "target" = not reached yet (dashed card). */
  status: "actual" | "target";
  /** The payoff number (yellow, larger). Default: the last item. At most one. */
  key?: boolean;
  /** Index of an earlier item: draw a straight arrow from it to this one, ending as this number lands. */
  from?: number;
  /** Optional small line under the value, e.g. "= 0.2 s". Written 0.55 s after the number. */
  note?: string;
};

export type Chunk = {text: string; start: number; end: number; reveal?: boolean};
export type Cue = {end?: number; chunks: Chunk[]};

export type ComparisonInput = {
  id: string;
  notes?: string;
  /** Short English heading, e.g. "Slow page". */
  title: string;
  /** What the ruler measures, e.g. "load time". The unit word is added automatically. */
  quantity: string;
  evidence: {kind: "hypothetical" | "measured" | "reported"; source?: string; at?: number};
  items: Item[];
  /** The one method / takeaway: a dashed path from item[from] to item[to] with a handwritten label. */
  method: {text: string; from: number; to: number; at: number; end?: number};
  /**
   * Optional callback to the section the narration is closing (e.g. "That was range: …").
   * Its own spot on the sheet: stamp + line + up to 3 sticky notes, optionally stamped FILED;
   * at `until` the camera pans over to the title.
   */
  recap?: {stamp: string; line: string; notes: Array<{title: string; text: string}>; filedAt?: number; until: number} | null;
  lead?: {text: string; at: number} | null;
  /** Closing beat after the last number: a taped sticky note. Keep it to a few words (the caption carries the sentence). */
  outro?: {text: string; at: number} | null;
  /** Either {source, start, end} on the episode WAV, or {clip} = an already cut voice clip. */
  audio: {source?: string; start?: number; end?: number; clip?: string};
  captions: Cue[];
  endHold?: number;
  axisUnit?: Unit;
  // Written by scripts/build.mjs, not by producers:
  voiceDuration?: number;
  voiceInPicture?: boolean;
};

export type Unit = "ms" | "s" | "min" | "h" | "d";
export const UNIT_SEC: Record<Unit, number> = {ms: 0.001, s: 1, min: 60, h: 3600, d: 86400};
const UNIT_WORD: Record<Unit, string> = {ms: "milliseconds", s: "seconds", min: "minutes", h: "hours", d: "days"};

export const STAMP_TEXT = {hypothetical: "SUPPOSE", measured: "MEASURED", reported: "REPORTED"} as const;

export type Axis = {unit: Unit; max: number; step: number; ticks: number[]; caption: string; x: (sec: number) => number; x0: number; x1: number};

export type Timeline = {
  voiceEnd: number;
  hold: number;
  duration: number; // frames
  intro: boolean;
  pan: [number, number] | null;
  tilt: [number, number] | null;
  ruler: [number, number];
  evidenceAt: number;
  /** "title": the stamp lands beside the opening title (its index-line spot is not on screen yet). */
  evidenceSpot: "title" | "index";
  /** Zig's one pointing gesture toward the ruler: start time (raise 0.4 s, hold 0.35 s, lower 0.4 s). */
  zigAct: number;
  method: [number, number];
  keyIndex: number;
};

const UNIT_RE: Array<[RegExp, number]> = [
  [/^(ms|msec|millisecond|milliseconds)$/i, 0.001],
  [/^(s|sec|secs|second|seconds)$/i, 1],
  [/^(min|mins|minute|minutes)$/i, 60],
  [/^(h|hr|hrs|hour|hours)$/i, 3600],
  [/^(d|day|days)$/i, 86400],
  [/^(wk|week|weeks)$/i, 604800],
];

/** "200 ms" → 0.2; null when the text is not "<number> <unit>". */
export const parseValue = (v: string): number | null => {
  const m = v.trim().match(/^([0-9][0-9,]*(?:\.[0-9]+)?)\s*([a-zA-Z]+)\.?$/);
  if (!m) return null;
  const n = Number(m[1].replace(/,/g, ""));
  const u = UNIT_RE.find(([re]) => re.test(m[2]));
  return u ? n * u[1] : null;
};

const fmt = (n: number) => String(Math.round(n * 100) / 100);

/** Ruler scale for the values; x0/x1 are the ruler ends in COMPARE-zone pixels (layout picks them). */
export const makeAxis = (input: ComparisonInput, x0: number = RULER.x0, x1: number = RULER.x1): Axis => {
  const maxSec = Math.max(...input.items.map((i) => i.seconds));
  const unit: Unit =
    input.axisUnit ?? (maxSec < 1 ? "ms" : maxSec <= 120 ? "s" : maxSec <= 7200 ? "min" : maxSec <= 172800 ? "h" : "d");
  const maxU = maxSec / UNIT_SEC[unit];
  let best = {score: Infinity, max: maxU, step: maxU / 10};
  for (let e = -3; e <= 4; e++) {
    for (const m of [1, 2, 5]) {
      const step = m * 10 ** e;
      const n = Math.ceil(maxU / step - 1e-9);
      if (n < 4 || n > 12) continue;
      const max = n * step;
      const score = Math.abs(n - 10) + ((max - maxU) / maxU) * 20;
      if (score < best.score) best = {score, max, step};
    }
  }
  const n = Math.round(best.max / best.step);
  const ticks = Array.from({length: n + 1}, (_, i) => Number(fmt(i * best.step)));
  const caption = `${input.title} · ${input.quantity} (${UNIT_WORD[unit]})`;
  const x = (sec: number) => x0 + (sec / UNIT_SEC[unit] / best.max) * (x1 - x0);
  return {unit, max: best.max, step: best.step, ticks, caption, x, x0, x1};
};

export const tickLabel = (axis: Axis, v: number, last: boolean) => (last ? `${fmt(v)} ${axis.unit}` : fmt(v));

const isStr = (v: unknown): v is string => typeof v === "string" && v.trim() !== "";
const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

/** Throws one readable error listing every problem; returns the derived beat timeline. */
export const validate = (input: ComparisonInput): Timeline => {
  const e: string[] = [];
  if (!isStr(input.title)) e.push("title must be a short English heading");
  if (!isStr(input.quantity)) e.push('quantity must say what is measured, e.g. "load time"');
  if (!input.evidence || !(input.evidence.kind in STAMP_TEXT)) e.push('evidence.kind must be "hypothetical", "measured" or "reported"');
  const items = Array.isArray(input.items) ? input.items : [];
  if (items.length < 2 || items.length > 3) e.push("items must hold 2 or 3 durations");
  items.forEach((it, i) => {
    const p = `items[${i}]`;
    if (!isStr(it.label)) e.push(`${p}.label is required (state word)`);
    if (!isStr(it.value)) e.push(`${p}.value is required, e.g. "10 s"`);
    if (!isNum(it.seconds) || it.seconds < 0) e.push(`${p}.seconds must be a number >= 0`);
    if (!isNum(it.at)) e.push(`${p}.at must be the clip time of its spoken number`);
    if (it.status !== "actual" && it.status !== "target") e.push(`${p}.status must be "actual" or "target"`);
    if (i > 0 && isNum(it.at) && isNum(items[i - 1].at) && it.at <= items[i - 1].at + 0.35) {
      e.push(`${p}.at must come at least 0.35 s after items[${i - 1}].at (list items in the order they are spoken)`);
    }
    if (it.from !== undefined && (!Number.isInteger(it.from) || it.from < 0 || it.from >= i)) {
      e.push(`${p}.from must point to an earlier item (0..${i - 1})`);
    }
    if (isStr(it.value) && isNum(it.seconds)) {
      const parsed = parseValue(it.value);
      if (parsed !== null && Math.abs(parsed - it.seconds) > Math.max(1e-6, it.seconds * 0.01)) {
        e.push(`${p}: value "${it.value}" is ${parsed} s but seconds is ${it.seconds}`);
      }
    }
  });
  if (items.filter((i) => i.key).length > 1) e.push("only one item may be key");
  const m = input.method;
  if (!m || !isStr(m.text)) e.push("method.text is required (the one method / takeaway)");
  else {
    if (!Number.isInteger(m.from) || !Number.isInteger(m.to) || m.from === m.to || !items[m.from] || !items[m.to]) {
      e.push("method.from and method.to must be two different item indexes");
    } else if (isNum(m.at) && m.at < items[m.from].at) {
      e.push("method.at must come after items[method.from] has landed");
    }
    if (!isNum(m.at)) e.push("method.at is required");
    if (m.end !== undefined && (!isNum(m.end) || m.end <= m.at + 0.3)) e.push("method.end must be > method.at + 0.3");
  }
  const a = input.audio ?? {};
  const fromSource = isStr(a.source) && isNum(a.start) && isNum(a.end) && a.end > a.start;
  if (!fromSource && !isStr(a.clip)) e.push("audio needs {source, start, end} (start < end) or {clip}");
  const vd = input.voiceDuration ?? (fromSource ? (a.end as number) - (a.start as number) : undefined);
  if (!isNum(vd) || vd <= 0) e.push("voiceDuration is unknown: run scripts/build.mjs, which measures the clip");
  if (!Array.isArray(input.captions)) e.push("captions must be an array (can be empty)");
  else
    input.captions.forEach((c, i) => {
      if (!Array.isArray(c.chunks) || c.chunks.length === 0) e.push(`captions[${i}].chunks must not be empty`);
      else if (c.chunks.some((k) => !isStr(k.text) || !isNum(k.start) || !isNum(k.end) || k.end < k.start)) {
        e.push(`captions[${i}]: every chunk needs text, start <= end`);
      }
    });
  if (e.length) throw new Error(`time-comparison input "${input.id}":\n- ${e.join("\n- ")}`);

  const voiceEnd = vd as number;
  const first = items[0].at;
  const last = items[items.length - 1].at;
  const k = items.findIndex((i) => i.key);
  const keyIndex = k >= 0 ? k : items.length - 1;
  // Landing spot before the first number: the camera moves down to the ruler 2.0–1.0 s before it,
  // the ruler draws while the camera moves (no empty paper) and its index line settles >= 1 s before it.
  const r = input.recap;
  if (r) {
    if (!isStr(r.stamp) || !isStr(r.line) || !isNum(r.until)) e.push("recap needs stamp, line and until");
    if (!Array.isArray(r.notes) || r.notes.length > 3 || r.notes.some((n) => !isStr(n.title) || typeof n.text !== "string")) {
      e.push("recap.notes must be 0-3 {title, text}");
    }
    if (r.filedAt !== undefined && (!isNum(r.filedAt) || r.filedAt >= r.until)) e.push("recap.filedAt must come before recap.until");
    if (isNum(r.until) && r.until < 0.8) e.push("recap.until must be >= 0.8 s (time to see the recap)");
  }
  const pan: [number, number] | null = r && isNum(r.until) ? [r.until, r.until + 1.2] : null;
  const tilt: [number, number] = [first - 2.0, first - 1.0];
  const intro = tilt[0] >= (pan ? pan[1] + 1.0 : 1.0);
  if (pan && !intro) e.push(`recap.until ${r?.until} leaves no time for the title: it must be <= ${(first - 4.2).toFixed(2)}, or set recap to null`);
  const ruler: [number, number] = intro ? [tilt[0] + 0.3, tilt[1] + 0.05] : [Math.max(0, first - 1.45), first - 0.9];
  if (first < 1.0) e.push(`items[0].at is ${first}; the ruler needs >= 1 s on screen before the first number`);
  if (input.lead) {
    if (!isStr(input.lead.text) || !isNum(input.lead.at)) e.push("lead needs text and at");
    else if (!intro) e.push("lead needs an intro: items[0].at must be >= 3.0 s, otherwise set lead to null");
    else if (input.lead.at > tilt[0] - 1.0) {
      e.push(`lead.at ${input.lead.at} is too late: it must be <= ${(tilt[0] - 1.0).toFixed(2)} (1 s before the camera moves to the ruler)`);
    } else if (pan && input.lead.at < pan[1] - 0.3) {
      e.push(`lead.at ${input.lead.at} is too early: the title is on screen from ${(pan[1] - 0.3).toFixed(2)} (after the recap pan)`);
    }
  }
  if (input.outro) {
    if (!isStr(input.outro.text) || !isNum(input.outro.at)) e.push("outro needs text and at");
    else if (input.outro.at < last + 0.5) e.push("outro.at must come >= 0.5 s after the last number");
  }
  const ev = input.evidence.at;
  if (ev !== undefined && (!isNum(ev) || ev < 0 || ev > first)) e.push("evidence.at must be between 0 and items[0].at");
  // An early stamp (e.g. on "Say…") lands beside the title while the index line is still below the frame.
  const evidenceSpot: "title" | "index" = intro && ev !== undefined && ev < tilt[0] + 0.6 && (!pan || ev >= pan[1] - 0.3) ? "title" : "index";
  if (intro && ev !== undefined && pan && ev < pan[1] - 0.3) e.push(`evidence.at must be >= ${(pan[1] - 0.3).toFixed(2)} (after the recap pan)`);
  const evidenceAt = ev ?? ruler[1] - 0.15;
  const zigAct = Math.max(0, (intro ? tilt[1] : ruler[1]) - 0.45);
  const method: [number, number] = [m.at, m.end ?? m.at + 1.4];
  if (last > voiceEnd) e.push("the last number lands after the voice clip ends");
  // The last number must stay readable >= 3 s; a silent END HOLD (max 2 s) fills the gap.
  const hold = input.endHold ?? Math.min(2, Math.max(0, Math.round((3 - (voiceEnd - last)) * 10) / 10));
  if (!isNum(hold) || hold < 0) e.push("endHold must be >= 0");
  if (e.length) throw new Error(`time-comparison input "${input.id}":\n- ${e.join("\n- ")}`);
  return {
    voiceEnd,
    hold,
    duration: Math.ceil((voiceEnd + hold) * FPS),
    intro,
    pan: intro ? pan : null,
    tilt: intro ? tilt : null,
    ruler,
    evidenceAt,
    evidenceSpot,
    zigAct,
    method,
    keyIndex,
  };
};
