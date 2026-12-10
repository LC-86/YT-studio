// 只测对外表现：命令行 `research.mjs mock` 截出的图里，我们那张缩略图的像素必须是传入的图。
// 用本地假搜索页（YT_RESEARCH_SEARCH_URL），页面脚本模仿 YouTube 懒加载：封面被换掉约 0.4 秒后把原图写回一次。不联网。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { deflateSync, inflateSync } from 'node:zlib';
import { tmpdir } from 'node:os';

const script = fileURLToPath(new URL('../research.mjs', import.meta.url));
const base = process.env.RAYCHUI_TMP || '/Volumes/MySSD/80-Runtime/tmp';

function crc32(buf) {
  let c, crc = ~0;
  for (const b of buf) { c = (crc ^ b) & 0xff; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; crc = (crc >>> 8) ^ c; }
  return ~crc >>> 0;
}
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const body = Buffer.concat([Buffer.from(type), data]);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(body));
  return Buffer.concat([len, body, crc]);
}
function solidPng(w, h, [r, g, b]) {
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 2;
  const row = Buffer.concat([Buffer.from([0]), Buffer.from(Array.from({ length: w }, () => [r, g, b]).flat())]);
  const raw = Buffer.concat(Array.from({ length: h }, () => row));
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}
// 读 8 位 RGB/RGBA 的 PNG 里某个像素
function pixelAt(png, x, y) {
  let off = 8, w, h, ch, idat = [];
  while (off < png.length) {
    const len = png.readUInt32BE(off), type = png.toString('latin1', off + 4, off + 8), d = png.subarray(off + 8, off + 8 + len);
    if (type === 'IHDR') { w = d.readUInt32BE(0); h = d.readUInt32BE(4); ch = d[9] === 6 ? 4 : 3; }
    if (type === 'IDAT') idat.push(d);
    off += 12 + len;
  }
  const raw = inflateSync(Buffer.concat(idat)), stride = w * ch, out = Buffer.alloc(stride * h);
  for (let r = 0; r < h; r++) {
    const f = raw[r * (stride + 1)];
    for (let i = 0; i < stride; i++) {
      const v = raw[r * (stride + 1) + 1 + i];
      const a = i >= ch ? out[r * stride + i - ch] : 0, b = r ? out[(r - 1) * stride + i] : 0, c = i >= ch && r ? out[(r - 1) * stride + i - ch] : 0;
      let p = 0;
      if (f === 1) p = a; else if (f === 2) p = b; else if (f === 3) p = (a + b) >> 1;
      else if (f === 4) { const q = a + b - c, pa = Math.abs(q - a), pb = Math.abs(q - b), pc = Math.abs(q - c); p = pa <= pb && pa <= pc ? a : pb <= pc ? b : c; }
      out[r * stride + i] = (v + p) & 255;
    }
  }
  const o = y * stride + x * ch;
  return [out[o], out[o + 1], out[o + 2]];
}

const fakePage = `<!doctype html><meta charset=utf-8><body style="margin:0">
<script>
const RED = '${'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="360" height="202"><rect width="360" height="202" fill="#ff0000"/></svg>')}';
addEventListener('DOMContentLoaded', () => {
  for (let i = 0; i < 3; i++) {
    const e = document.createElement('ytd-video-renderer');
    e.style.cssText = 'display:block;height:230px;padding:20px';
    e.innerHTML = '<ytd-thumbnail><img style="width:360px;height:202px;display:block"></ytd-thumbnail><a id="video-title">别人的标题</a><div id="metadata-line"><span>1M views</span></div>';
    const img = e.querySelector('img'); img.src = RED;
    let wrote = false;
    new MutationObserver(() => {
      if (img.src !== RED && !wrote) { wrote = true; setTimeout(() => { img.src = RED; }, 400); }
    }).observe(img, { attributes: true, attributeFilter: ['src'] });
    document.body.append(e);
  }
});
</script>`;

test('截图里我们这张的封面是传入的图，页面把原图写回也一样（连跑 4 次）', () => {
  const dir = mkdtempSync(join(base, 'mock-test-'));
  try {
    writeFileSync(join(dir, 'page.html'), fakePage);
    writeFileSync(join(dir, 'mine.png'), solidPng(64, 36, [0, 0, 255]));
    const env = { ...process.env, YT_RESEARCH_SEARCH_URL: pathToFileURL(join(dir, 'page.html')).href };
    for (let n = 0; n < 4; n++) {
      const out = join(dir, `shot-${n}.png`);
      const r = spawnSync('node', [script, 'mock', '测试', '--thumb', join(dir, 'mine.png'), '--title', '我们的标题', '--out', out], { env, encoding: 'utf8', timeout: 60000 });
      if (r.error) throw r.error;
      assert.equal(r.status, 0, r.stderr || r.stdout);
      const [pr, pg, pb] = pixelAt(readFileSync(out), 200, 121);
      assert.ok(pb > 200 && pr < 60 && pg < 60, `第 ${n + 1} 次：封面不是传入的蓝图，像素 rgb(${pr},${pg},${pb})`);
    }
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
