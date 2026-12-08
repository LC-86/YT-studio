// 渲染 Shorts 封面方案静帧：node render.mjs [id ...]（不写 id 就渲 covers.js 里全部）
// 需要审片工作台装好的 Playwright（tools/review-desk 里 npm ci），浏览器无头运行。
// 环境变量：RAYCHUI_MEDIA_ROOT（小炸贴纸和 Permanent Marker 字体），PLAYWRIGHT_BROWSERS_PATH。
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import vm from 'node:vm';

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '../../../../..');
const media = process.env.RAYCHUI_MEDIA_ROOT;
if (!media || !fs.existsSync(media)) { console.error('RAYCHUI_MEDIA_ROOT 没设或不存在'); process.exit(2); }
process.env.PLAYWRIGHT_BROWSERS_PATH ||= '/Volumes/MySSD/80-Runtime/dev-cache/playwright';
const pwDir = [path.join(repo, 'tools/review-desk/node_modules/playwright'), process.env.PLAYWRIGHT_MODULE].find(p => p && fs.existsSync(p));
if (!pwDir) { console.error('找不到 Playwright：先在 tools/review-desk 里 npm ci，或设 PLAYWRIGHT_MODULE 指向 playwright 包目录'); process.exit(2); }
const { chromium } = createRequire(import.meta.url)(pwDir);

// 先核对大文件库里的小炸贴纸（清单 ../media.sha256），不符就停
import crypto from 'node:crypto';
const manifest = fs.readFileSync(path.resolve(here, '../media.sha256'), 'utf8').split('\n').filter(l => l.includes('/zig/'));
for (const line of manifest) {
  const [sum, rel] = line.split(/\s+/);
  const f = path.join(media, rel);
  if (!fs.existsSync(f) || crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex') !== sum) { console.error('大文件库里的贴纸和清单不符：' + rel); process.exit(2); }
}

const sandbox = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(here, 'covers.js'), 'utf8'), sandbox);
const ids = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(sandbox.window.COVERS);
const outDir = path.resolve(here, '../covers');
fs.mkdirSync(outDir, { recursive: true });

const browser = await chromium.launch({ headless: true, args: ['--allow-file-access-from-files'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
let bad = 0;
for (const id of ids) {
  const url = pathToFileURL(path.join(here, 'cover.html')).href + `?id=${encodeURIComponent(id)}&media=${encodeURIComponent(media)}`;
  await page.goto(url);
  await page.waitForFunction(() => window.DONE, null, { timeout: 30000 });
  const done = await page.evaluate(() => window.DONE);
  if (!done.ok) { console.error(id, '失败：', done.error); bad++; continue; }
  const out = path.join(outDir, `${id}.png`);
  await page.locator('#c').screenshot({ path: out });
  const r = done.report;
  console.log(`${id} -> ${path.relative(repo, out)}  ${r.lines.map(l => l.kicker ? `「${l.kicker}」${l.size}px` : `${l.text} 字高${l.cap} 右界${l.right}`).join(' | ')}  小炸 ${JSON.stringify(r.zig)}`);
  for (const w of r.warnings) { console.log('  警告：' + w); bad++; }
}
await browser.close();
process.exit(bad ? 1 : 0);
