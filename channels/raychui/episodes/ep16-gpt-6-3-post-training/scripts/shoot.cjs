// 把一批 HTML 页面用无头 Chromium 以 2 倍清晰度截成透明 PNG；frames>1 时页面提供 window.setU(u) 逐帧截。
// 用法：node shoot.cjs jobs.json   jobs = [{html, out, w, h, frames}]
const { chromium } = require('/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/tools/review-desk/node_modules/playwright');
const fs = require('node:fs');
(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const browser = await chromium.launch({ headless: true, args: ['--use-mock-keychain', '--allow-file-access-from-files'] });
  try {
    const worker = async () => {
      const page = await browser.newPage({ deviceScaleFactor: 2 });
      for (let j; (j = jobs.shift());) {
        await page.setViewportSize({ width: j.w, height: j.h });
        await page.goto('file://' + j.html);
        await page.evaluate(() => document.fonts.ready);
        const n = j.frames || 1;
        for (let i = 0; i < n; i++) {
          if (n > 1) await page.evaluate((u) => window.setU(u), i / (n - 1));
          const out = n > 1 ? j.out.replace('%03d', String(i).padStart(3, '0')) : j.out;
          await page.screenshot({ path: out, omitBackground: true });
        }
      }
      await page.close();
    };
    await Promise.all(Array.from({ length: 6 }, worker));
  } finally { await browser.close(); }
})().catch((e) => { console.error(e); process.exit(1); });
