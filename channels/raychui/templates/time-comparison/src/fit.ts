// Text measuring and wrapping with the real (loaded) fonts, so long copy
// from another producer is laid out without touching the master code.

let ctx: CanvasRenderingContext2D | null = null;

const getCtx = (): CanvasRenderingContext2D => {
  if (!ctx) {
    const c = document.createElement("canvas");
    const c2d = c.getContext("2d");
    if (!c2d) throw new Error("2D canvas unavailable for text measuring");
    ctx = c2d;
  }
  return ctx;
};

export const measure = (text: string, font: string): number => {
  const c = getCtx();
  c.font = font;
  return c.measureText(text).width;
};

/** Greedy wrap. Lines may overflow maxW only when a single word is wider. */
export const wrap = (text: string, font: string, maxW: number): string[] => {
  const words = text.trim().split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let cur = "";
  for (const w of words) {
    const next = cur ? `${cur} ${w}` : w;
    if (cur && measure(next, font) > maxW) {
      lines.push(cur);
      cur = w;
    } else {
      cur = next;
    }
  }
  if (cur) lines.push(cur);
  return lines;
};

/** Same line count as the greedy wrap, but with the narrowest width that keeps it (even rag). */
export const balancedWrap = (text: string, font: string, maxW: number): string[] => {
  const base = wrap(text, font, maxW);
  if (base.length <= 1) return base;
  let lo = maxW * 0.4;
  let hi = maxW;
  for (let i = 0; i < 14; i++) {
    const mid = (lo + hi) / 2;
    if (wrap(text, font, mid).length <= base.length) hi = mid;
    else lo = mid;
  }
  return wrap(text, font, hi);
};

export const widest = (lines: string[], font: string): number =>
  lines.reduce((m, l) => Math.max(m, measure(l, font)), 0);
