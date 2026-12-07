// 字幕排版检查：按 Captions.tsx 的排法（每块的行由 words.json 定好、行内不换行），逐块算出胶带在画面里的位置。
// 三条，任一不过都报：
//   lines  一块超过 3 行（频道的字幕安全区按三行定，见 theme.ts 的 CAPTION）
//   frame  胶带出了画面：比胶带最大宽还宽，或倾斜后四角越过画面左、右、下边
//   tail   一句话拆成几块时，各块行数相差超过 1 行（例如 3 行 + 1 行：最后一行单独闪一下，读起来像被截掉）
// 行宽按 src/caption-glyphs.json 的字宽估算（不含字距微调），不打开浏览器，也不读频道大文件库。
import glyphs from "../../src/caption-glyphs.json";
import {CAPTION, captionMetrics, frameOf, VIDEO} from "../../src/theme";

type Word = {text: string; start: number; end: number};
type Block = {start: number; end: number; lines: Word[][]};
export type CaptionFitInput = {
  words: {sentences: Block[]};
  route: {frame?: {width: number; height: number}; captions?: {scale?: number; bottom?: number}};
};
export type CaptionProblem = {rule: "lines" | "frame" | "tail"; block: number; start: number; end: number; text: string; message: string};

const widths = glyphs.widths as Record<string, number>;
/** 一个词在字幕字号下的宽度（像素）：字宽 + 每个字符后 0.01em 字距 + 词两边各 0.11em 外边距（同 Captions.tsx） */
const wordWidth = (text: string, fontSize: number) => {
  let units = 0;
  for (const ch of text) units += widths[ch] ?? glyphs.fallback;
  return (units / glyphs.unitsPerEm) * fontSize + [...text].length * 0.01 * fontSize + 0.22 * fontSize;
};
export const lineWidth = (line: Word[], fontSize: number) => line.reduce((n, w) => n + wordWidth(w.text, fontSize), 0);

const textOf = (b: Block) => b.lines.map((l) => l.map((w) => w.text).join(" ")).join(" / ");
const clock = (t: number) => `${Math.floor(t / 60)}:${(t % 60).toFixed(2).padStart(5, "0")}`;
const endsSentence = (b: Block) => /[.!?…]["'”’)]*$/.test(b.lines.at(-1)?.at(-1)?.text ?? "");

/** 胶带四角（画面像素），已按 CAPTION.rotateDeg 绕中心旋转 */
export const tapeBox = (b: Block, input: CaptionFitInput) => {
  const {width: W, height: H} = frameOf(input.route);
  const k = input.route.captions?.scale ?? H / VIDEO.height;
  const m = captionMetrics(k, W, input.route.captions?.bottom);
  const content = Math.max(0, ...b.lines.map((l) => lineWidth(l, m.fontSize)));
  const w = content + 2 * 28 * k;
  const h = b.lines.length * m.fontSize * CAPTION.lineHeight + (8 + 10) * k;
  const cx = W / 2;
  const cy = H - m.bottom - h / 2;
  const a = (CAPTION.rotateDeg * Math.PI) / 180;
  const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sy]) => {
    const dx = (sx * w) / 2;
    const dy = (sy * h) / 2;
    return {x: cx + dx * Math.cos(a) - dy * Math.sin(a), y: cy + dx * Math.sin(a) + dy * Math.cos(a)};
  });
  return {w, h, maxWidth: m.maxWidth, corners, frame: {width: W, height: H}};
};

export const checkCaptions = (input: CaptionFitInput): CaptionProblem[] => {
  const blocks = input.words.sentences;
  const problems: CaptionProblem[] = [];
  const add = (rule: CaptionProblem["rule"], i: number, message: string, span = {start: blocks[i].start, end: blocks[i].end}) =>
    problems.push({rule, block: i, ...span, text: textOf(blocks[i]), message});

  blocks.forEach((b, i) => {
    if (b.lines.length > 3) add("lines", i, `一块 ${b.lines.length} 行，超过 3 行：${textOf(b)}`);
    const box = tapeBox(b, input);
    const over: string[] = [];
    if (box.w > box.maxWidth + 0.5) over.push(`宽 ${box.w.toFixed(0)} 超过胶带最大宽 ${box.maxWidth.toFixed(0)}`);
    const xs = box.corners.map((c) => c.x);
    const ys = box.corners.map((c) => c.y);
    if (Math.min(...xs) < 0) over.push(`左边出画 ${(-Math.min(...xs)).toFixed(0)} 像素`);
    if (Math.max(...xs) > box.frame.width) over.push(`右边出画 ${(Math.max(...xs) - box.frame.width).toFixed(0)} 像素`);
    if (Math.max(...ys) > box.frame.height) over.push(`底边出画 ${(Math.max(...ys) - box.frame.height).toFixed(0)} 像素`);
    if (over.length) add("frame", i, `${over.join("，")}：${textOf(b)}`);
  });

  // 一句话 = 连续几块，直到某块以句末标点结尾
  for (let i = 0; i < blocks.length; ) {
    let j = i;
    while (j < blocks.length - 1 && !endsSentence(blocks[j])) j++;
    if (j > i) {
      const counts = blocks.slice(i, j + 1).map((b) => b.lines.length);
      if (Math.max(...counts) - Math.min(...counts) > 1) {
        const total = counts.reduce((a, b) => a + b, 0);
        const tail = counts.indexOf(Math.min(...counts)) + i;
        add(
          "tail",
          tail,
          `整句「${blocks.slice(i, j + 1).map(textOf).join(" / ")}」排成 ${total} 行，拆成 ${counts.join(" + ")} 行 ${counts.length} 块；` +
            `「${textOf(blocks[tail])}」单独成块 ${(blocks[tail].end - blocks[tail].start).toFixed(2)} 秒，像被截掉`,
          {start: blocks[i].start, end: blocks[j].end},
        );
      }
    }
    i = j + 1;
  }
  return problems.sort((a, b) => a.start - b.start);
};

export const formatCaptionProblems = (problems: CaptionProblem[]) =>
  problems.map((p) => `- ${clock(p.start)}–${clock(p.end)} [${p.rule}] ${p.message}`).join("\n");
