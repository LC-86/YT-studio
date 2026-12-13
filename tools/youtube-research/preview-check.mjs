import { createRequire } from 'node:module';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

process.env.PLAYWRIGHT_BROWSERS_PATH ||= '/Volumes/MySSD/80-Runtime/dev-cache/playwright';
const { chromium } = createRequire(new URL('../review-desk/package.json', import.meta.url))('@playwright/test');
const [file, shots] = process.argv.slice(2);
if (!file || process.argv.length > 4) {
  console.error('用法：node tools/youtube-research/preview-check.mjs <preview.html> [截图目录]');
  process.exit(2);
}

const browser = await chromium.launch({
  headless: true,
  args: ['--allow-file-access-from-files', '--use-mock-keychain', '--disable-gpu', '--disable-gpu-vsync',
    '--disable-features=UseCVDisplayLink,UseDisplayLinkBeginFrameSource'],
  channel: process.env.YT_STUDIO_PLAYWRIGHT_CHANNEL,
});
try {
  const errors = new Set();
  for (const [name, width] of [['desktop', 1440], ['mobile', 390]]) {
    const page = await browser.newPage({ viewport: { width, height: 900 }, offline: true });
    const fail = message => errors.add(name + ' ' + message);
    await page.context().route(/^https?:/i, route => {
      fail('外部请求 ' + route.request().url());
      return route.abort();
    });
    page.on('console', msg => { if (msg.type() === 'error') fail(msg.text()); });
    page.on('pageerror', err => fail(err.message));
    await page.goto(pathToFileURL(file).href);
    await page.evaluate(() => {
      for (const img of document.images) img.loading = 'eager';
    });
    await page.waitForFunction(() => [...document.images].every(img => img.complete), null, { timeout: 10000 });
    await page.evaluate(() => document.fonts.ready);
    const { count, broken, scroll } = await page.evaluate(() => ({
      count: document.images.length,
      broken: [...document.images].flatMap((img, i) => img.naturalWidth ? [] : [i + 1]),
      scroll: document.scrollingElement.scrollWidth,
    }));
    if (!count) fail('页面无图片');
    if (broken.length) fail('图片加载失败 #' + broken.join(','));
    if (name === 'mobile' && scroll > width) fail('横向溢出');
    console.log(name, '图片', count, '页面宽度', scroll);
    if (shots) await page.screenshot({ path: join(shots, name + '.png'), fullPage: true });
    await page.close();
  }
  if (errors.size) {
    console.error([...errors].join('\n'));
    process.exitCode = 1;
  } else console.log('PASS：无报错、无外部请求、移动端无横向溢出');
} finally {
  await browser.close();
}
