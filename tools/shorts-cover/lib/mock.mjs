// 把封面换进真实的 YouTube 手机网页里截图（只读公开页面，不登录）：
// 1. 搜索结果的 Shorts 货架：每条用参数文件里的 keyword 搜一次，货架第 1 张换成这条的封面和标题。
// 2. 频道 Shorts 标签页：前几张依次换成给的几条封面。
// iPhone 13 模拟（390 pt 宽，3 倍屏），浏览器无头运行。截图里有别的频道的封面，只放工作目录，不进 Git。
import fs from 'node:fs';
import path from 'node:path';
import { InputError, loadSpec, defaultOut } from './job.mjs';

const LOCKUP = 'ytm-shorts-lockup-view-model, ytm-shorts-lockup-view-model-v2';

export async function cmdMock(pos, opt, { loadChromium }) {
  if (!pos.length || !opt['out-dir']) throw new InputError('用法：cover.mjs mock <a.cover.json> [<b.cover.json> …] --out-dir <目录> [--dark | --both] [--channel <@频道>] [--png-dir <目录>]');
  const mediaRoot = opt.media || process.env.RAYCHUI_MEDIA_ROOT || null;
  const items = pos.map(p => {
    const job = loadSpec(p);
    const png = opt['png-dir'] ? path.resolve(opt['png-dir'], `${job.name}.cover.png`) : defaultOut(job, mediaRoot);
    if (!png || !fs.existsSync(png)) throw new InputError(`找不到 ${job.name} 的封面：${png || '（没设大文件库，用 --png-dir 指定）'}`);
    if (!job.spec.title || !job.spec.keyword) throw new InputError(`${job.name} 的参数文件缺 title 或 keyword`);
    return { name: job.name, title: job.spec.title, keyword: job.spec.keyword, img: 'data:image/png;base64,' + fs.readFileSync(png).toString('base64') };
  });
  const outDir = path.resolve(opt['out-dir']);
  fs.mkdirSync(outDir, { recursive: true });
  const themes = opt.both ? ['light', 'dark'] : [opt.dark ? 'dark' : 'light'];
  const channel = opt.channel || '@raychuiai';

  const { chromium, devices } = await loadChromium();
  const browser = await chromium.launch({ headless: true, args: ['--use-mock-keychain'] });
  try {
    for (const theme of themes) {
      const open = async (url) => {
        const ctx = await browser.newContext({ ...devices['iPhone 13'], locale: 'en-US', colorScheme: theme });
        if (theme === 'dark') await ctx.addCookies([{ name: 'PREF', value: 'f6=400&hl=en&gl=US', domain: '.youtube.com', path: '/' }]);
        const page = await ctx.newPage();
        await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
        await page.waitForTimeout(4500);
        // 底部导航和顶栏是固定定位，会压住截图，藏掉
        await page.addStyleTag({ content: 'ytm-pivot-bar-renderer, .pivot-bar, ytm-mobile-topbar-renderer { display:none !important }' });
        return { ctx, page };
      };
      // 第 n 张卡换成封面：图、标题和下面几行字（texts 里是 null 的不换）
      const swap = (page, n, img, texts) => page.evaluate(({ n, img, texts, LOCKUP }) => {
        const card = [...document.querySelectorAll(LOCKUP)][n]; if (!card) return false;
        const im = card.querySelector('img'); im.removeAttribute('srcset'); im.src = img;
        const nodes = [], w = document.createTreeWalker(card, NodeFilter.SHOW_TEXT);
        while (w.nextNode()) if (w.currentNode.nodeValue.trim()) nodes.push(w.currentNode);
        nodes.forEach((t, i) => { if (texts[i] != null) t.nodeValue = texts[i]; });
        for (const a of card.querySelectorAll('img')) if (a !== im) a.style.visibility = 'hidden';
        return true;
      }, { n, img, texts, LOCKUP });
      const settle = async (page) => {
        await page.evaluate(() => Promise.all([...document.images].filter(i => !i.complete).map(i => new Promise(r => { i.onload = i.onerror = r; }))));
        await page.waitForTimeout(400);
      };

      for (const it of items) {
        const { ctx, page } = await open(`https://m.youtube.com/results?search_query=${encodeURIComponent(it.keyword)}`);
        for (let i = 0; i < 8; i++) { await page.mouse.wheel(0, 600); await page.waitForTimeout(500); }
        const box = await page.evaluate((LOCKUP) => {
          const L = [...document.querySelectorAll(LOCKUP)]; if (L.length < 2) return null;
          const y0 = L[0].getBoundingClientRect().top + scrollY;
          const row = L.filter(l => Math.abs(l.getBoundingClientRect().top + scrollY - y0) < 4);
          const last = (L[row.length * 2 - 1] || row[row.length - 1]).getBoundingClientRect();
          return { y: y0, h: last.bottom + scrollY - y0, titles: L.slice(1, 4).map(l => l.innerText.split('\n')[0]) };
        }, LOCKUP);
        if (!box) { console.log(`「${it.keyword}」（${theme}）没有 Shorts 货架，跳过`); await ctx.close(); continue; }
        await page.evaluate(y => scrollTo(0, y - 60), box.y); await page.waitForTimeout(1200);
        await swap(page, 0, it.img, [it.title, 'New', 'Ray Chui', 'Just now']);
        await settle(page);
        const top = await page.evaluate((LOCKUP) => document.querySelector(LOCKUP).getBoundingClientRect().top, LOCKUP);
        const y = Math.max(0, top - 24), out = path.join(outDir, `search-${it.name}-${theme}.png`);
        await page.screenshot({ path: out, clip: { x: 0, y, width: 390, height: Math.min(box.h + 48, 844 - y) } });
        console.log(`已写出 ${out}（「${it.keyword}」货架第 1 张换成 ${it.name}；同排其他：${box.titles.join(' ｜ ')}）`);
        await ctx.close();
      }

      const { ctx, page } = await open(`https://m.youtube.com/${channel}/shorts`);
      await page.mouse.wheel(0, 400); await page.waitForTimeout(1500);
      const y0 = await page.evaluate((LOCKUP) => { const c = document.querySelector(LOCKUP); return c ? c.getBoundingClientRect().top + scrollY : null; }, LOCKUP);
      if (y0 == null) console.log(`${channel} 的 Shorts 页没有卡片（${theme}），跳过`);
      else {
        await page.evaluate(y => scrollTo(0, y - 70), y0); await page.waitForTimeout(1000);
        let k = 0; for (const it of items) if (await swap(page, k, it.img, [null])) k++;
        await settle(page);
        const top = await page.evaluate((LOCKUP) => document.querySelector(LOCKUP).getBoundingClientRect().top, LOCKUP);
        const out = path.join(outDir, `channel-${theme}.png`);
        await page.screenshot({ path: out, clip: { x: 0, y: Math.max(0, top - 60), width: 390, height: 680 } });
        console.log(`已写出 ${out}（${channel} 频道 Shorts 页，前 ${k} 张换成封面）`);
      }
      await ctx.close();
    }
  } finally { await browser.close(); }
  return 0;
}
