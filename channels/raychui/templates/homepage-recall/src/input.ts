import {FPS} from "./theme";

/**
 * Public parameters of the homepage-recall master.
 * All times are seconds on the SOURCE narration track (the episode timetable),
 * so a producer can copy them straight from 旁白时间表 / waveform notes.
 */
export type PageCopy = {
  /** Small pencil note above the clipping, e.g. "Hypothetical home page". "" hides it. */
  label: string;
  /** Brand name next to the logo mark. "" = logo mark only. */
  brand: string;
  /** Header links. [] = neutral grey bars (no extra words to read). */
  nav: string[];
  /** Small coloured line above the headline. "" hides it. */
  eyebrow: string;
  headline: string;
  subtitle: string;
  /** Who it is for, e.g. "For small-business owners". "" hides it. */
  audience: string;
  /** Button label. "" hides the button. */
  cta: string;
  /** Small text beside the button. "" hides it. */
  ctaNote: string;
  /** Right-hand illustration: "abstract" (soft printed shapes) or "none" (copy uses full width). */
  heroArt: "abstract" | "none";
};

export type CaptionChunk = {text: string; start: number; end: number};
export type CaptionCue = {start: number; end: number; chunks: CaptionChunk[]};

export type RecallInput = {
  id: string;
  notes?: string;
  page: PageCopy;
  /** Investigation note written on the kraft during the setup line, rubbed out for the rule. null = rule only. */
  setupNote: {kicker: string; text: string} | null;
  audio: {
    /** Path inside the public dir, written by scripts/prepare.mjs. */
    file: string;
    /** Narration WAV, relative to $YT_STUDIO_ROOT (resolved by scripts/prepare.mjs only). */
    source: string;
    sourceStart: number;
    sourceEnd: number;
    gainDb: number;
  };
  durationSec: number;
  reveal: {
    /** Source time of the first fully readable frame. Must land exactly on a frame. */
    at: number;
    /** Readable frames. The channel lock is 300 (5.000 s at 60 fps). */
    readFrames: number;
  };
  /** Anchor words written on the kraft cover at the spoken onset of each question. */
  questions: Array<{anchor: string; at: number}>;
  captions: CaptionCue[];
};

export type Anchors = {
  /** Frame of the first fully readable frame of the page. */
  reveal: number;
  /** First frame on which the page is no longer readable (= reveal + readFrames); the flap lands a few frames later. */
  cover: number;
  questions: number[];
  setupLine: number;
  duration: number;
};

export const sourceToFrame = (input: RecallInput, t: number): number => (t - input.audio.sourceStart) * FPS;

const isStr = (v: unknown): v is string => typeof v === "string";
const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

export const validateInput = (input: RecallInput): Anchors => {
  const errors: string[] = [];
  const p = input.page as Partial<PageCopy> | undefined;
  if (!p) errors.push("page is missing");
  else {
    for (const k of ["label", "brand", "eyebrow", "headline", "subtitle", "audience", "cta", "ctaNote"] as const) {
      if (!isStr(p[k])) errors.push(`page.${k} must be a string ("" to hide)`);
    }
    if (isStr(p.headline) && p.headline.trim() === "") errors.push("page.headline must not be empty");
    if (!Array.isArray(p.nav) || !p.nav.every(isStr)) errors.push("page.nav must be an array of strings");
    if (p.heroArt !== "abstract" && p.heroArt !== "none") errors.push('page.heroArt must be "abstract" or "none"');
  }
  if (input.setupNote !== null && (!input.setupNote || !isStr(input.setupNote.kicker) || !isStr(input.setupNote.text))) {
    errors.push("setupNote must be {kicker, text} or null");
  }
  const a = input.audio;
  if (!a || !isStr(a.file) || !isNum(a.sourceStart) || !isNum(a.sourceEnd) || a.sourceEnd <= a.sourceStart) {
    errors.push("audio needs file, sourceStart < sourceEnd");
  }
  if (!isNum(input.durationSec) || input.durationSec <= 0) errors.push("durationSec must be > 0");
  if (!input.reveal || !isNum(input.reveal.at) || !Number.isInteger(input.reveal.readFrames)) {
    errors.push("reveal needs at (seconds) and readFrames (integer)");
  }
  if (!Array.isArray(input.questions) || input.questions.length === 0) errors.push("questions must be a non-empty array");
  if (!Array.isArray(input.captions)) errors.push("captions must be an array");
  if (errors.length) throw new Error(`homepage-recall input "${input.id}":\n- ${errors.join("\n- ")}`);

  const exact = sourceToFrame(input, input.reveal.at);
  const reveal = Math.round(exact);
  if (Math.abs(exact - reveal) > 0.02) {
    throw new Error(
      `reveal.at ${input.reveal.at}s falls between frames (${exact.toFixed(3)}). ` +
        `Pick audio.sourceStart = reveal.at - N/${FPS} for a whole N, e.g. ${(input.reveal.at - Math.round(exact) / FPS).toFixed(3)}.`,
    );
  }
  if (input.reveal.readFrames !== 300) {
    console.warn(`homepage-recall: readFrames is ${input.reveal.readFrames}, the channel lock is 300 (5 s).`);
  }
  const cover = reveal + input.reveal.readFrames;
  const duration = Math.round(input.durationSec * FPS);
  const questions = input.questions.map((q) => Math.round(sourceToFrame(input, q.at)));
  // 240 frames of setup: the task cue is written and then left alone ~2.4 s before the flap moves.
  if (reveal < 240) errors.push(`reveal lands on frame ${reveal}; the master needs >= 240 frames of setup before it`);
  if (questions.some((q, i) => q <= cover || (i > 0 && q <= questions[i - 1]))) {
    errors.push("question onsets must come after the cover frame and in order");
  }
  // the flap lands at cover+10 and the old rule is rubbed out by cover+22
  if (questions.length && questions[0] < cover + 24) {
    errors.push(`the first question lands on frame ${questions[0]}; it needs >= ${cover + 24} (24 frames after the cover)`);
  }
  if (duration < cover + 60) errors.push("durationSec ends less than 1 s after the cover");
  const firstCaption = input.captions[0];
  const setupLine = firstCaption ? Math.round(sourceToFrame(input, firstCaption.start)) : 0;
  if (errors.length) throw new Error(`homepage-recall input "${input.id}":\n- ${errors.join("\n- ")}`);
  return {reveal, cover, questions, setupLine, duration};
};
