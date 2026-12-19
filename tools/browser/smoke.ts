// 仅使用离线页面；同时验证共享 tsx、Playwright 和当前渠道的 Chromium。
import assert from 'node:assert/strict';

process.env.PLAYWRIGHT_BROWSERS_PATH ||= '/Volumes/MySSD/80-Runtime/dev-cache/playwright';
const { chromium } = await import('playwright');
const browser = await chromium.launch({
  headless: true,
  args: ['--use-mock-keychain'],
  channel: process.env.YT_STUDIO_PLAYWRIGHT_CHANNEL,
});
try {
  const page = await browser.newPage({ offline: true });
  const title: string = 'YT-studio';
  await page.setContent(`<title>${title}</title>`);
  assert.equal(await page.title(), title);
  console.log(`Chromium ${browser.version()}：离线无头页面通过`);
} finally {
  await browser.close();
}
