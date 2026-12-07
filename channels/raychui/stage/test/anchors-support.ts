// anchors 测试共用的小配音稿和时间表。
export const script = "Pay me now, — then pay later.\n\nDon’t pay twice.\n";

const sentence = (texts: string[], from: number) => {
  const words = texts.map((text, i) => ({text, start: from + i * 0.5, end: from + i * 0.5 + 0.4}));
  return {start: from, end: words[words.length - 1].end, lines: [words]};
};

export const timedWords = () => ({
  version: 1 as const,
  sentences: [
    sentence(["Pay", "me", "now, —", "then", "pay", "later."], 1),
    sentence(["Don’t", "pay", "twice."], 5),
    sentence(["Bye", "now"], 8),
  ],
});

export const routeWith = (extra: Record<string, unknown> = {}) => ({
  version: 1,
  duration: "=20",
  camera: {keys: [{t: "=0", x: 100, y: 100, scale: 1}]},
  zig: {height: 100, path: [{t: "=0", x: 100, y: 100}], actions: [{action: "idle", facing: "right", start: "=0", end: "=1"}], source: {kind: "library"}},
  ...extra,
});

export const layoutWith = (elements: unknown[] = []) => ({
  version: 1,
  canvas: {width: 1000, height: 1000, color: "paper", paper: {src: "paper.png"}},
  stations: [{id: "s", region: {x: 0, y: 0, width: 1000, height: 1000}, elements}],
});

export const source = (over: {layout?: unknown; route?: unknown; script?: string} = {}) => ({
  layout: over.layout ?? layoutWith(),
  route: over.route ?? routeWith(),
  script: over.script ?? script,
});
