// 从字幕字体（Caveat SemiBold，字幕未读到的字用这个字重排版）读出每个字符的字宽，写成 src/caption-glyphs.json。
// 字幕排版检查（scripts/lib/caption-fit.ts）用这张表估算一行有多宽，不用打开浏览器，也不用读频道大文件库。
// 换字幕字体或字重后重跑一次：
//   npm run caption-glyphs -- "$RAYCHUI_MEDIA_ROOT/stage/fonts/Caveat-SemiBold.ttf"
import {readFileSync, writeFileSync} from "node:fs";
import path from "node:path";

const file = process.argv[2];
if (!file) {
  console.error('用法：npm run caption-glyphs -- <Caveat-SemiBold.ttf>');
  process.exit(1);
}
const buf = readFileSync(file);
const u16 = (o: number) => buf.readUInt16BE(o);
const i16 = (o: number) => buf.readInt16BE(o);
const u32 = (o: number) => buf.readUInt32BE(o);

const tables = new Map<string, number>();
for (let i = 0, n = u16(4); i < n; i++) {
  const rec = 12 + i * 16;
  tables.set(buf.toString("latin1", rec, rec + 4), u32(rec + 8));
}
const table = (tag: string) => {
  const at = tables.get(tag);
  if (at === undefined) throw new Error(`${file} 没有 ${tag} 表`);
  return at;
};

const unitsPerEm = u16(table("head") + 18);
const numberOfHMetrics = u16(table("hhea") + 34);
const hmtx = table("hmtx");
const advance = (gid: number) => u16(hmtx + 4 * Math.min(gid, numberOfHMetrics - 1));

// cmap：只读 Windows Unicode BMP（3,1）的 format 4 子表
const cmap = table("cmap");
let sub = -1;
for (let i = 0, n = u16(cmap + 2); i < n; i++) {
  const rec = cmap + 4 + i * 8;
  if (u16(rec) === 3 && u16(rec + 2) === 1) sub = cmap + u32(rec + 4);
}
if (sub < 0 || u16(sub) !== 4) throw new Error(`${file} 没有 (3,1) format 4 的 cmap`);
const segCount = u16(sub + 6) / 2;
const ends = sub + 14;
const starts = ends + segCount * 2 + 2;
const deltas = starts + segCount * 2;
const rangeOffsets = deltas + segCount * 2;
const glyph = (code: number): number => {
  for (let s = 0; s < segCount; s++) {
    if (code > u16(ends + s * 2)) continue;
    const start = u16(starts + s * 2);
    if (code < start) return 0;
    const delta = i16(deltas + s * 2);
    const ro = u16(rangeOffsets + s * 2);
    if (ro === 0) return (code + delta) & 0xffff;
    const g = u16(rangeOffsets + s * 2 + ro + 2 * (code - start));
    return g === 0 ? 0 : (g + delta) & 0xffff;
  }
  return 0;
};

// 可打印 ASCII、拉丁-1 字母和常用标点（弯引号、破折号、省略号）
const codes = [
  ...Array.from({length: 0x7f - 0x20}, (_, i) => 0x20 + i),
  ...Array.from({length: 0x100 - 0xa0}, (_, i) => 0xa0 + i),
  ...Array.from({length: 0x2027 - 0x2010}, (_, i) => 0x2010 + i),
];
const widths: Record<string, number> = {};
for (const c of codes) {
  const g = glyph(c);
  if (g) widths[String.fromCharCode(c)] = advance(g);
}
const out = path.resolve(import.meta.dirname, "../src/caption-glyphs.json");
writeFileSync(
  out,
  JSON.stringify({font: path.basename(file), unitsPerEm, fallback: Math.max(...Object.values(widths)), widths}, null, 1) + "\n",
);
console.log(`已写 ${out}：${Object.keys(widths).length} 个字符，unitsPerEm ${unitsPerEm}`);
