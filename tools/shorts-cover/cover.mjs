#!/usr/bin/env node
// Shorts 封面工具。用法见同目录 README.md。
//   node tools/shorts-cover/cover.mjs prompt <名字>.cover.json [--out <提示词.txt>]
//   node tools/shorts-cover/cover.mjs adopt <名字>.cover.json <绿幕原图.png> [--media <大文件库>]
//   node tools/shorts-cover/cover.mjs render <名字>.cover.json [--out <封面.png>] [--check-dir <目录>] [--zig <草稿贴纸.png>] [--register <清单>] [--media <大文件库>]
//   node tools/shorts-cover/cover.mjs mock <a.cover.json> [<b.cover.json> …] --out-dir <目录> [--dark | --both] [--channel <@频道>]
// 退出码：0 通过；1 出了图但有警告（字太小、压到菜单、超出上区）；2 输入有错，没出图。
import fs from 'node:fs';
import { loadChannel } from '../channel/channel_config.mjs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { InputError, loadSpec, checkLines, resolveSticker, defaultOut, pageInput, sha256, upsertManifest } from './lib/job.mjs';
import { buildPrompt, referenceImage } from './lib/prompt.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '../..');

function parseArgs(argv) {
  const pos = [], opt = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const k = a.slice(2);
      if (['dark', 'both'].includes(k)) opt[k] = true;
      else { if (i + 1 >= argv.length) throw new InputError(`${a} 后面要跟一个值`); opt[k] = argv[++i]; }
    } else pos.push(a);
  }
  return { pos, opt };
}

// 用审片工作台装好的 Playwright（tools/review-desk 里 npm ci），浏览器无头运行
export async function loadChromium() {
  const { createRequire } = await import('node:module');
  process.env.PLAYWRIGHT_BROWSERS_PATH ||= '/Volumes/MySSD/80-Runtime/dev-cache/playwright';
  const dir = [process.env.PLAYWRIGHT_MODULE, path.join(repo, 'tools/review-desk/node_modules/playwright')].find(p => p && fs.existsSync(p));
  if (!dir) throw new InputError('找不到 Playwright：先在 tools/review-desk 里 npm ci，或设 PLAYWRIGHT_MODULE 指向 playwright 包目录');
  return createRequire(import.meta.url)(dir);
}

const writeDataUrl = (file, url) => { fs.mkdirSync(path.dirname(file), { recursive: true }); fs.writeFileSync(file, Buffer.from(url.split(',')[1], 'base64')); };

async function cmdPrompt(pos, opt) {
  if (pos.length !== 1) throw new InputError('用法：cover.mjs prompt <名字>.cover.json [--out <提示词.txt>]');
  const job = loadSpec(pos[0]);
  const text = buildPrompt(job);
  if (opt.out) { fs.mkdirSync(path.dirname(path.resolve(opt.out)), { recursive: true }); fs.writeFileSync(opt.out, text); console.log(`已写出提示词 ${opt.out}（参照图 ${referenceImage(job)}）`); }
  else process.stdout.write(text);
  return 0;
}

// 收贴纸：把生图员交回的绿幕原图复制到大文件库的 zig.src，校验值登记进 zig.manifest（已有这一行就换掉）
async function cmdAdopt(pos, opt) {
  if (pos.length !== 2) throw new InputError('用法：cover.mjs adopt <名字>.cover.json <绿幕原图.png>');
  const mediaRoot = opt.media || process.env.RAYCHUI_MEDIA_ROOT || null;
  if (!mediaRoot || !fs.existsSync(mediaRoot)) throw new InputError('没设 RAYCHUI_MEDIA_ROOT（或 --media），或大文件库不存在');
  const job = loadSpec(pos[0]);
  const z = job.spec.zig || {};
  if (!z.src || !z.manifest) throw new InputError('参数文件的 zig.src、zig.manifest 要先写好');
  const src = path.resolve(pos[1]);
  if (!fs.existsSync(src)) throw new InputError(`绿幕原图不存在：${src}`);
  const dst = path.join(mediaRoot, z.src);
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  if (fs.existsSync(dst) && sha256(dst) !== sha256(src)) console.log(`  换掉大文件库里已有的贴纸 ${z.src}（旧校验值 ${sha256(dst)}，修改时间 ${fs.statSync(dst).mtime.toISOString()}）`);
  fs.copyFileSync(src, dst);
  const man = path.resolve(job.specDir, z.manifest);
  upsertManifest(man, z.src, sha256(dst));
  console.log(`${job.name}：贴纸 -> ${dst}，已登记进 ${man}`);
  return 0;
}

async function cmdRender(pos, opt) {
  if (pos.length !== 1) throw new InputError('用法：cover.mjs render <名字>.cover.json [--out <封面.png>] [--check-dir <目录>] [--zig <草稿贴纸.png>] [--register <清单>]');
  const mediaRoot = opt.media || process.env.RAYCHUI_MEDIA_ROOT || null;
  const job = loadSpec(pos[0]);
  checkLines(job.spec, job.tpl);
  const sticker = resolveSticker(job, { mediaRoot, zigOverride: opt.zig });
  if (!opt.out && !defaultOut(job, mediaRoot)) throw new InputError('没有默认输出位置（没设大文件库），用 --out 指定');
  const out = path.resolve(opt.out || defaultOut(job, mediaRoot));
  if (opt.register && !sticker.checked) throw new InputError('--register 只用于正式出图：去掉 --zig，贴纸先登记进清单');

  const { chromium } = await loadChromium();
  const channel = process.env.YT_STUDIO_PLAYWRIGHT_CHANNEL;
  const browser = await chromium.launch({
    headless: true,
    channel,
    // 本机检查切到完整版 Chromium 后，保持封面 Canvas 走软件绘制，避免 GPU 舍入造成逐字节测试偶发失败。
    args: [
      '--use-mock-keychain',
      ...(channel === 'chromium' ? ['--disable-accelerated-2d-canvas'] : []),
    ],
  });
  let result;
  try {
    const page = await browser.newPage({ viewport: { width: 400, height: 400 }, deviceScaleFactor: 1 });
    const errors = [];
    page.on('pageerror', e => errors.push(String(e)));
    await page.goto('file://' + path.join(here, 'renderer.html'));
    result = await page.evaluate(input => window.renderCover(input), pageInput(job, sticker.path));
    if (errors.length) throw new Error('渲染页出错：' + errors.join('；'));
  } finally { await browser.close(); }

  writeDataUrl(out, result.png);
  const checkDir = opt['check-dir'] ? path.resolve(opt['check-dir']) : path.join(job.specDir, 'cover-work', 'check');
  const checkPng = path.join(checkDir, `${job.name}.check.png`);
  writeDataUrl(checkPng, result.check);
  const r = result.report;
  fs.writeFileSync(path.join(checkDir, `${job.name}.report.json`), JSON.stringify({ ...r, out, sticker: sticker.path, stickerChecked: sticker.checked }, null, 2) + '\n');

  console.log(`${job.name} -> ${out}（${r.size.w}×${r.size.h}）`);
  for (const l of r.lines) console.log(`  大字「${l.text}」字高 ${l.cap} px，x ${l.x}–${l.right}，字顶 y ${l.capTop}`);
  console.log(`  小炸贴纸：抠出 ${r.sticker.w}×${r.sticker.h}，画在 x ${r.zig.x}–${r.zig.x + r.zig.w}、y ${r.zig.y}–${r.zig.y + r.zig.h}${sticker.checked ? '（已按清单核对）' : '（草稿贴纸，没核对清单）'}`);
  console.log(`  小图自检：${checkPng}`);
  if (opt.register) {
    const man = path.resolve(opt.register);
    const rel = path.relative(mediaRoot, out);
    if (rel.startsWith('..')) throw new InputError(`--register 要求封面输出在大文件库里：${out}`);
    upsertManifest(man, rel, sha256(out));
    console.log(`  已登记进清单 ${man}：${rel}`);
  }
  for (const w of r.warnings) console.log(`  警告：${w}`);
  return r.warnings.length ? 1 : 0;
}

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  const { pos, opt } = parseArgs(rest);
  const config = loadChannel(opt['channel-config']);
  opt.media ||= config.paths.media_root;
  opt.channel ||= config.youtube.handle;
  if (cmd === 'prompt') return cmdPrompt(pos, opt);
  if (cmd === 'adopt') return cmdAdopt(pos, opt);
  if (cmd === 'render') return cmdRender(pos, opt);
  if (cmd === 'mock') { const { cmdMock } = await import('./lib/mock.mjs'); return cmdMock(pos, opt, { loadChromium }); }
  throw new InputError('用法：cover.mjs prompt|adopt|render|mock …（见 tools/shorts-cover/README.md）');
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().then(code => process.exit(code), e => {
    console.error((e instanceof InputError ? '输入有错：' : '出错：') + (e instanceof InputError ? e.message : (e.stack || e)));
    process.exit(2);
  });
}
