// Shorts 封面工具的命令行测试：node --test tools/shorts-cover/test/
// 不用频道大文件库：贴纸在测试里现画（绿幕上一个白边珊瑚色“头”，被底边平切），临时文件按 tools/workdir 的约定放。
// 渲染要无头 Chromium（tools/review-desk 的 Playwright）。
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { useWorkTmp } from '../../workdir/work-root.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const CLI = path.resolve(here, '../cover.mjs');
const TEMPLATE = path.resolve(here, '../../../channels/raychui/shorts-cover/template.json');
let tmp, done, media;

// 最小的 PNG 编码（RGB，8 位）
function png(w, h, pixel) {
  const raw = Buffer.alloc((w * 3 + 1) * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const [r, g, b] = pixel(x, y); raw.set([r, g, b], y * (w * 3 + 1) + 1 + x * 3); }
  const chunk = (type, data) => { const len = Buffer.alloc(4); len.writeUInt32BE(data.length); const td = Buffer.concat([Buffer.from(type), data]); const crc = Buffer.alloc(4); crc.writeUInt32BE(zlib.crc32(td)); return Buffer.concat([len, td, crc]); };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr.set([8, 2, 0, 0, 0], 8);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}
const pngSize = (file) => { const b = fs.readFileSync(file); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; };
const sha = (file) => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');

function writeSpec(name, over = {}) {
  const spec = {
    template: path.relative(tmp, TEMPLATE),
    lines: ['WHY DID IT', 'DROP [−19%]?'],
    zig: { src: 'ep/shorts/fake.cover-zig.png', manifest: 'media.sha256', w: 900, cx: 540, bottom: 1900 },
    title: 'A test title', keyword: 'test',
    prompt: { headSide: 'left', action: 'Both hands on cheeks.', expression: 'SHOCKED', symbol: 'a red arrow.' },
    ...over,
  };
  const file = path.join(tmp, `${name}.cover.json`);
  fs.writeFileSync(file, JSON.stringify(spec, null, 2));
  return file;
}
const run = (...args) => spawnSync(process.execPath, [CLI, ...args], { encoding: 'utf8', env: { ...process.env, RAYCHUI_MEDIA_ROOT: media } });

before(() => {
  ({ dir: tmp, done } = useWorkTmp('shorts-cover-test.'));
  media = path.join(tmp, 'media');
  fs.mkdirSync(path.join(media, 'ep/shorts'), { recursive: true });
  // 600×600 绿幕，中间一个白边珊瑚色的圆，下半截被底边平切
  const zig = path.join(media, 'ep/shorts/fake.cover-zig.png');
  fs.writeFileSync(zig, png(600, 600, (x, y) => {
    const d = Math.hypot(x - 300, y - 420);
    return d < 220 ? [254, 128, 89] : d < 240 ? [255, 255, 255] : [0, 255, 0];
  }));
  fs.writeFileSync(path.join(tmp, 'media.sha256'), `${sha(zig)}  ep/shorts/fake.cover-zig.png\n`);
});
after(() => done && done());

test('prompt：模板固定段原样照抄，4 个空填上，表情按大写词从表情表取整行', () => {
  const out = execFileSync(process.execPath, [CLI, 'prompt', writeSpec('p1')], { encoding: 'utf8' });
  assert.equal(crypto.createHash('sha256').update(out).digest('hex'), '399a297351641206e20effe9bc9d2f275a40dac9ecba81851b7361fc269ebf09');
  for (const expression of ['', 'UNKNOWN']) {
    const bad = run('prompt', writeSpec('bad', {prompt: {headSide:'left', action:'a', expression, symbol:'s'}}));
    assert.notEqual(bad.status, 0);
    assert.match(bad.stderr, /prompt.expression|UNKNOWN/);
  }
  assert.match(out, /^Create ONE die-cut STICKER illustration/);
  assert.match(out, /sits toward the left side of the image/);
  assert.match(out, /ACTION: Both hands on cheeks\./);
  assert.match(out, /EXPRESSION: SHOCKED: short thick eyebrows arched high/);
  assert.doesNotMatch(out, /\{\{/);
});

test('render：出 1080×1920 封面和小图自检图，按清单核对贴纸，--register 登记封面', () => {
  const man = path.join(tmp, 'media.sha256');
  const r = run('render', writeSpec('ok'), '--register', man);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const out = path.join(media, 'ep/shorts/ok.cover.png');
  assert.deepEqual(pngSize(out), { w: 1080, h: 1920 });
  assert.ok(fs.existsSync(path.join(tmp, 'cover-work/check/ok.check.png')));
  const report = JSON.parse(fs.readFileSync(path.join(tmp, 'cover-work/check/ok.report.json'), 'utf8'));
  assert.equal(report.lines.length, 2);
  assert.ok(report.lines.every(l => l.cap >= 140), JSON.stringify(report.lines));
  assert.equal(report.stickerChecked, true);
  assert.match(fs.readFileSync(man, 'utf8'), new RegExp(`${sha(out)}  ep/shorts/ok\\.cover\\.png`));
});

test('adopt：原图复制进大文件库，清单里同一路径只留一行新校验值', () => {
  const raw = path.join(tmp, 'raw.png');
  fs.writeFileSync(raw, png(64, 64, (x, y) => (x < 32 ? [255, 255, 255] : [0, 255, 0])));
  const man = path.join(tmp, 'adopt.sha256');
  fs.writeFileSync(man, `${'1'.repeat(64)}  ep/shorts/adopted.cover-zig.png\n${'2'.repeat(64)}  other.png\n`);
  const spec = writeSpec('adopted', { zig: { src: 'ep/shorts/adopted.cover-zig.png', manifest: 'adopt.sha256', w: 900, cx: 540, bottom: 1900 } });
  const r = run('adopt', spec, raw);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(sha(path.join(media, 'ep/shorts/adopted.cover-zig.png')), sha(raw));
  assert.equal(fs.readFileSync(man, 'utf8'), `${sha(raw)}  ep/shorts/adopted.cover-zig.png\n${'2'.repeat(64)}  other.png\n`);
});

test('render：同样的输入出一样的图', () => {
  const a = path.join(tmp, 'same-a.png'), b = path.join(tmp, 'same-b.png');
  assert.equal(run('render', writeSpec('same'), '--out', a).status, 0);
  assert.equal(run('render', writeSpec('same'), '--out', b).status, 0);
  assert.equal(sha(a), sha(b));
});

test('render：大字太长时照样出图，但字高低于下限要警告、退出码 1', () => {
  const r = run('render', writeSpec('long', { lines: ['WHY DID THIS NUMBER', 'DROP SO MUCH [−19%]?'] }), '--out', path.join(tmp, 'long.png'));
  assert.equal(r.status, 1, r.stdout + r.stderr);
  assert.match(r.stdout, /低于下限 140/);
});

test('render：贴纸和清单不符、红框不是一个时不出图，退出码 2', () => {
  fs.writeFileSync(path.join(tmp, 'bad.sha256'), `${'0'.repeat(64)}  ep/shorts/fake.cover-zig.png\n`);
  const bad = writeSpec('badsum', { zig: { src: 'ep/shorts/fake.cover-zig.png', manifest: 'bad.sha256', w: 900, cx: 540, bottom: 1900 } });
  const r1 = run('render', bad, '--out', path.join(tmp, 'badsum.png'));
  assert.equal(r1.status, 2);
  assert.match(r1.stderr, /校验值不符/);
  assert.ok(!fs.existsSync(path.join(tmp, 'badsum.png')));
  const r2 = run('render', writeSpec('twobadges', { lines: ['[WHY] DID IT', 'DROP [−19%]?'] }), '--out', path.join(tmp, 'two.png'));
  assert.equal(r2.status, 2);
  assert.match(r2.stderr, /只能有一个 \[红框\]/);
});
