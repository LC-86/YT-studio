// Seeded paper geometry: torn rims and wobbly ink lines. Deterministic per seed.

export const mulberry32 = (seed: number) => {
  let a = seed | 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

/**
 * Closed outline of a torn sheet, w x h. Low-frequency wander + fine fibre jitter,
 * kept inside the box by `inset` so a CSS clip-path never cuts it.
 */
export const tornRectPath = (
  w: number,
  h: number,
  seed: number,
  {step = 5, fibre = 1.3, wander = 2.4, inset = 4}: {step?: number; fibre?: number; wander?: number; inset?: number} = {},
): string => {
  const rand = mulberry32(seed);
  const knots = Array.from({length: 64}, () => rand() * 2 - 1);
  const low = (s: number) => {
    const i = Math.floor(s / 46);
    const f = s / 46 - i;
    const k0 = knots[i % knots.length];
    const k1 = knots[(i + 1) % knots.length];
    const u = (1 - Math.cos(f * Math.PI)) / 2;
    return k0 * (1 - u) + k1 * u;
  };
  const pts: string[] = [];
  let s = 0;
  const push = (x: number, y: number) => pts.push(`${x.toFixed(1)},${y.toFixed(1)}`);
  const x0 = inset;
  const y0 = inset;
  const x1 = w - inset;
  const y1 = h - inset;
  const off = () => wander * low(s) + fibre * (rand() * 2 - 1);
  for (let x = x0; x < x1; x += step, s += step) push(x, y0 + off());
  for (let y = y0; y < y1; y += step, s += step) push(x1 + off(), y);
  for (let x = x1; x > x0; x -= step, s += step) push(x, y1 + off());
  for (let y = y1; y > y0; y -= step, s += step) push(x0 + off(), y);
  return `M${pts.join("L")}Z`;
};

/** A hand-drawn line from (x0,y) to (x1,y) with a slight wobble. */
export const wobblyLine = (x0: number, x1: number, y: number, seed: number, amp = 1.4): string => {
  const rand = mulberry32(seed);
  const n = Math.max(2, Math.round((x1 - x0) / 40));
  const pts: string[] = [];
  for (let i = 0; i <= n; i++) {
    const x = x0 + ((x1 - x0) * i) / n;
    pts.push(`${x.toFixed(1)},${(y + (rand() * 2 - 1) * amp).toFixed(1)}`);
  }
  return `M${pts.join("L")}`;
};

/** Wobbly circle, used for the stopwatch dial. */
export const wobblyCircle = (cx: number, cy: number, r: number, seed: number, amp = 1.2): string => {
  const rand = mulberry32(seed);
  const n = 28;
  const pts: string[] = [];
  for (let i = 0; i <= n; i++) {
    const a = (i / n) * Math.PI * 2 + 0.2;
    const rr = r + (rand() * 2 - 1) * amp;
    pts.push(`${(cx + Math.cos(a) * rr).toFixed(1)},${(cy + Math.sin(a) * rr).toFixed(1)}`);
  }
  return `M${pts.join("L")}`;
};
