// 把封面样张换进真实的 YouTube 手机网页里截图（方案对比用，只读公开页面、不登录）。
//   node mock-shelf.mjs --out-dir <目录> [--dark]
// 1. 搜索结果的 Shorts 货架：每条 Shorts 用它的关键词搜一次，货架第 1 张换成样张（A、B、C 三个版式轮流换进同一次打开的页面）。
// 2. 频道 Shorts 标签页：@raychuiai 的前 3 张换成同一版式的 s1–s3。
// iPhone 13 模拟（390 pt 宽，3 倍屏），浏览器无头运行。截图里有别的频道的缩略图，只放大文件库，不进 Git。
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import vm from 'node:vm';

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '../../../../..');
const args = process.argv.slice(2);
const outDir = args[args.indexOf('--out-dir') + 1];
const dark = args.includes('--dark');
if (!args.includes('--out-dir') || !outDir) { console.error('用法：node mock-shelf.mjs --out-dir <目录> [--dark]'); process.exit(2); }
fs.mkdirSync(outDir, { recursive: true });
process.env.PLAYWRIGHT_BROWSERS_PATH ||= '/Volumes/MySSD/80-Runtime/dev-cache/playwright';
const pwDir = [path.join(repo, 'tools/review-desk/node_modules/playwright'), process.env.PLAYWRIGHT_MODULE].find(p => p && fs.existsSync(p));
const { chromium, devices } = createRequire(import.meta.url)(pwDir);

const sandbox = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(here, 'covers.js'), 'utf8'), sandbox);
const COVERS = sandbox.window.COVERS;
// 第一期 3 条 Shorts 的标题和关键词（episodes/01-page-three/shorts/Shorts.md 第 6 节）
const SHORTS = {
  s1: { q: 'how to use ai at work', title: 'Your Boss Asks Why the Number Dropped: How to Use AI at Work' },
  s2: { q: 'ai prompting techniques', title: 'Turn the Noun Into a Verb: AI Prompting Techniques' },
  s3: { q: 'ai prompting tips', title: 'Want 5 Seconds? Ask for 200 ms: AI Prompting Tips' },
};
const dataUrl = (id) => 'data:image/png;base64,' + fs.readFileSync(path.join(here, '../covers', `${id}.png`)).toString('base64');
const theme = dark ? 'dark' : 'light';

const browser = await chromium.launch({ headless: true });
async function open(url) {
  const ctx = await browser.newContext({ ...devices['iPhone 13'], locale: 'en-US', colorScheme: theme });
  if (dark) await ctx.addCookies([{ name: 'PREF', value: 'f6=400&hl=en&gl=US', domain: '.youtube.com', path: '/' }]);
  const page = await ctx.newPage();
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await page.waitForTimeout(4500);
  // 底部导航条是固定定位，会压住截图，藏掉
  await page.addStyleTag({ content: 'ytm-pivot-bar-renderer, .pivot-bar, ytm-mobile-topbar-renderer { display:none !important }' });
  return { ctx, page };
}

// 把第 n 张卡换成样张：图、标题、播放数、频道名、时间
async function swap(page, n, img, texts) {
  return page.evaluate(({ n, img, texts }) => {
    const L = [...document.querySelectorAll('ytm-shorts-lockup-view-model, ytm-shorts-lockup-view-model-v2')];
    const card = L[n]; if (!card) return false;
    const im = card.querySelector('img'); im.removeAttribute('srcset'); im.src = img;
    const nodes = []; const w = document.createTreeWalker(card, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) if (w.currentNode.nodeValue.trim()) nodes.push(w.currentNode);
    nodes.forEach((t, i) => { if (texts[i] != null) t.nodeValue = texts[i]; });
    for (const a of card.querySelectorAll('img')) if (a !== im) a.style.visibility = 'hidden';
    return true;
  }, { n, img, texts });
}

async function waitImages(page) {
  await page.evaluate(() => Promise.all([...document.images].filter(i => !i.complete).map(i => new Promise(r => { i.onload = i.onerror = r; }))));
  await page.waitForTimeout(400);
}

// 1. 搜索货架
for (const [s, info] of Object.entries(SHORTS)) {
  const ids = Object.keys(COVERS).filter(id => COVERS[id].short === s && fs.existsSync(path.join(here, '../covers', `${id}.png`)));
  if (!ids.length) continue;
  const { ctx, page } = await open(`https://m.youtube.com/results?search_query=${encodeURIComponent(info.q)}`);
  for (let i = 0; i < 8; i++) { await page.mouse.wheel(0, 600); await page.waitForTimeout(500); }
  const box = await page.evaluate(() => {
    const L = [...document.querySelectorAll('ytm-shorts-lockup-view-model, ytm-shorts-lockup-view-model-v2')];
    if (L.length < 2) return null;
    const b0 = L[0].getBoundingClientRect(), y0 = b0.top + scrollY;
    const row = L.filter(l => Math.abs(l.getBoundingClientRect().top + scrollY - y0) < 4);
    const last = (L[row.length * 2 - 1] || row[row.length - 1]).getBoundingClientRect();
    return { y: y0, h: last.bottom + scrollY - y0, titles: L.slice(0, 4).map(l => l.innerText.split('\n')[0]) };
  });
  if (!box) { console.log(`「${info.q}」没有 Shorts 货架，跳过`); await ctx.close(); continue; }
  await page.evaluate(y => scrollTo(0, y - 60), box.y); await page.waitForTimeout(1200);
  for (const id of ids) {
    await swap(page, 0, dataUrl(id), [info.title, 'New', 'Ray Chui', 'Just now']);
    await waitImages(page);
    const top = await page.evaluate(() => document.querySelector('ytm-shorts-lockup-view-model, ytm-shorts-lockup-view-model-v2').getBoundingClientRect().top);
    const out = path.join(outDir, `search-${id}-${theme}.png`);
    await page.screenshot({ path: out, clip: { x: 0, y: Math.max(0, top - 24), width: 390, height: Math.min(box.h + 48, 844 - Math.max(0, top - 24)) } });
    console.log(`已写出 ${out}（「${info.q}」货架，第 1 张换成 ${id}；同页其他：${box.titles.slice(1).join(' ｜ ')}）`);
  }
  await ctx.close();
}

// 2. 频道 Shorts 标签页：每个版式一张
const layouts = [...new Set(Object.values(COVERS).map(c => c.layout))];
const { ctx, page } = await open('https://m.youtube.com/@raychuiai/shorts');
await page.mouse.wheel(0, 400); await page.waitForTimeout(1500);
const y0 = await page.evaluate(() => { const c = document.querySelector('ytm-shorts-lockup-view-model, ytm-shorts-lockup-view-model-v2'); return c ? c.getBoundingClientRect().top + scrollY : null; });
if (y0 == null) console.log('频道 Shorts 页没有卡片，跳过');
else {
  await page.evaluate(y => scrollTo(0, y - 70), y0); await page.waitForTimeout(1000);
  for (const L of layouts) {
    let k = 0;
    for (const s of ['s1', 's2', 's3']) {
      const id = `${L}-${s}`;
      if (fs.existsSync(path.join(here, '../covers', `${id}.png`))) await swap(page, k++, dataUrl(id), [null]);
    }
    await waitImages(page);
    const top = await page.evaluate(() => document.querySelector('ytm-shorts-lockup-view-model, ytm-shorts-lockup-view-model-v2').getBoundingClientRect().top);
    const out = path.join(outDir, `channel-${L}-${theme}.png`);
    await page.screenshot({ path: out, clip: { x: 0, y: Math.max(0, top - 60), width: 390, height: 680 } });
    console.log(`已写出 ${out}（@raychuiai 频道 Shorts 页，前 ${k} 张换成 ${L} 版式）`);
  }
}
await ctx.close();
await browser.close();
