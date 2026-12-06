#!/usr/bin/env node
// YouTube 关键词调研和搜索结果页对比：只读公开页面，不登录、不用 API 密钥。用法见同目录 README.md。
//
//   node tools/youtube-research/research.mjs suggest "<种子词>" [--out 文件.json]
//   node tools/youtube-research/research.mjs search  "<关键词>" --out-dir 目录 [--top 10] [--no-tags]
//   node tools/youtube-research/research.mjs mock    "<关键词>" --thumb a.png --title "标题" --out 文件.png
//                                                     [--slot 1] [--channel 频道名] [--desc 描述开头] [--duration 10:37] [--dark]
//
// 浏览器用审片工作台已装的 Playwright（tools/review-desk 的依赖），一律无头运行。

import { createRequire } from 'node:module';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const repo = resolve(here, '..', '..');
process.env.PLAYWRIGHT_BROWSERS_PATH ||= '/Volumes/MySSD/80-Runtime/dev-cache/playwright';

function loadPlaywright() {
  try {
    return createRequire(join(repo, 'tools/review-desk/package.json'))('@playwright/test');
  } catch {
    fail('找不到 Playwright：先在 tools/review-desk 下运行 npm ci，再运行 npx playwright install --only-shell chromium');
  }
}

function fail(msg) {
  console.error(`错误：${msg}`);
  process.exit(1);
}

function parseArgs(argv) {
  const [cmd, query, ...rest] = argv;
  const opts = {};
  for (let i = 0; i < rest.length; i++) {
    const k = rest[i];
    if (!k.startsWith('--')) fail(`多余的参数：${k}`);
    const name = k.slice(2);
    if (['dark', 'no-tags'].includes(name)) opts[name] = true;
    else opts[name] = rest[++i];
  }
  if (!cmd || !query) fail('用法见 tools/youtube-research/README.md');
  return { cmd, query, opts };
}

const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60);
const searchUrl = (q) => 'https://www.youtube.com/results?hl=en&gl=US&search_query=' + encodeURIComponent(q);

async function openSearch(q, { dark = false } = {}) {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({
    viewport: { width: 1280, height: 1000 }, deviceScaleFactor: 1, locale: 'en-US',
    colorScheme: dark ? 'dark' : 'light',
  });
  // 深色：YouTube 的外观偏好写在 PREF Cookie 里（f6=400 为深色），只影响页面配色
  if (dark) await ctx.addCookies([{ name: 'PREF', value: 'f6=400&hl=en&gl=US', domain: '.youtube.com', path: '/' }]);
  const page = await ctx.newPage();
  await page.goto(searchUrl(q), { waitUntil: 'domcontentloaded', timeout: 45000 });
  try {
    await page.waitForSelector('ytd-video-renderer', { timeout: 20000 });
  } catch {
    await browser.close();
    fail(`搜索结果页没有出现视频列表（可能被要求同意 Cookie 或人机验证）：${page.url()}`);
  }
  await page.waitForTimeout(2500);
  return { browser, ctx, page };
}

async function suggest(q, opts) {
  const url = 'https://suggestqueries-clients6.youtube.com/complete/search?client=youtube&ds=yt&hl=en&gl=us&q=' + encodeURIComponent(q);
  const res = await fetch(url);
  if (!res.ok) fail(`联想词接口返回 ${res.status}`);
  const text = await res.text();
  const m = text.match(/\((.*)\)\s*$/s);
  if (!m) fail('联想词接口的返回格式变了');
  const list = JSON.parse(m[1])[1].map((x) => x[0]);
  const out = { query: q, fetchedAt: new Date().toISOString(), source: 'YouTube 搜索框联想（suggestqueries，ds=yt，en/US）', suggestions: list };
  if (opts.out) writeFileSync(opts.out, JSON.stringify(out, null, 1));
  console.log(`联想词 ${list.length} 条（${q}）：`);
  for (const s of list) console.log(`  ${s}`);
}

async function search(q, opts) {
  if (!opts['out-dir']) fail('search 要给 --out-dir');
  const dir = resolve(opts['out-dir']);
  mkdirSync(dir, { recursive: true });
  const top = Number(opts.top || 10);
  const { browser, ctx, page } = await openSearch(q);
  const items = await page.$$eval('ytd-video-renderer', (els, top) => els.slice(0, top).map((e) => {
    const t = e.querySelector('#video-title');
    const meta = [...e.querySelectorAll('#metadata-line span')].map((s) => s.textContent.trim()).filter(Boolean);
    const ch = e.querySelector('ytd-channel-name a, #channel-name a');
    const dur = e.querySelector('ytd-thumbnail .ytBadgeShapeText, ytd-thumbnail-overlay-time-status-renderer #text');
    return {
      title: t?.textContent.trim(), url: t?.href?.split('&pp=')[0], channel: ch?.textContent.trim(),
      meta, duration: dur?.textContent.trim(),
    };
  }), top);
  const shot = join(dir, `serp-${slug(q)}.png`);
  await page.screenshot({ path: shot, fullPage: false });
  if (!opts['no-tags']) {
    for (const it of items) {
      if (!it.url) continue;
      try {
        const p = await ctx.newPage();
        await p.goto(it.url + '&hl=en', { waitUntil: 'domcontentloaded', timeout: 30000 });
        const d = await p.evaluate(() => {
          const r = window.ytInitialPlayerResponse;
          if (!r) return { tags: null, tagsNote: '页面里没有播放器数据' };
          if (!r.videoDetails) return { tags: null, tagsNote: `YouTube 不给数据：${r.playabilityStatus?.status} ${r.playabilityStatus?.reason ?? ''}`.trim() };
          return { tags: r.videoDetails.keywords || [], views: r.videoDetails.viewCount,
            published: r.microformat?.playerMicroformatRenderer?.publishDate };
        });
        Object.assign(it, d || {});
        await p.close();
      } catch (e) {
        it.tagsError = String(e).slice(0, 120);
      }
    }
  }
  await browser.close();
  const out = { query: q, fetchedAt: new Date().toISOString(), url: searchUrl(q), screenshot: shot, results: items };
  const file = join(dir, `serp-${slug(q)}.json`);
  writeFileSync(file, JSON.stringify(out, null, 1));
  console.log(`搜索结果前 ${items.length} 条（${q}），写入 ${file}，截图 ${shot}`);
  items.forEach((it, i) => console.log(`  ${i + 1}. ${it.title} ｜ ${it.channel ?? '?'} ｜ ${it.meta.join(' · ')}${it.tags ? ` ｜ 标签 ${it.tags.length} 个` : it.tagsNote ? ` ｜ 标签取不到（${it.tagsNote}）` : ''}`));
  const blocked = items.filter((it) => it.tagsNote).length;
  if (blocked) console.log(`  注意：${blocked} 条视频的标签取不到。不要绕过人机验证；标签方向改用联想词和前排标题。`);
}

async function mock(q, opts) {
  for (const k of ['thumb', 'title', 'out']) if (!opts[k]) fail(`mock 要给 --${k}`);
  const slot = Number(opts.slot || 1);
  const data = 'data:image/png;base64,' + readFileSync(resolve(opts.thumb)).toString('base64');
  const { browser, page } = await openSearch(q, { dark: !!opts.dark });
  const ok = await page.evaluate(({ slot, data, title, channel, desc, duration }) => {
    const e = document.querySelectorAll('ytd-video-renderer')[slot - 1];
    if (!e) return false;
    for (const img of e.querySelectorAll('ytd-thumbnail img, a#thumbnail img, yt-image img')) {
      img.removeAttribute('srcset');
      img.src = data;
      img.style.objectFit = 'cover';
    }
    const t = e.querySelector('#video-title');
    if (t) { t.textContent = title; t.setAttribute('title', title); }
    if (channel) for (const n of e.querySelectorAll('ytd-channel-name #text, ytd-channel-name a')) n.textContent = channel;
    for (const n of e.querySelectorAll('#metadata-line span')) n.textContent = '';
    const first = e.querySelector('#metadata-line span');
    if (first) first.textContent = 'New';
    // 别人视频的章节、摘要、徽标和频道头像去掉，免得混进对比
    for (const n of e.querySelectorAll('#expandable-metadata, ytd-expandable-metadata-renderer, ytd-badge-supported-renderer, #channel-thumbnail, #avatar')) n.remove();
    // 描述摘录：标题、频道名以外的长文字串
    const titleEl = e.querySelector('#video-title');
    for (const n of e.querySelectorAll('yt-formatted-string')) {
      if (n === titleEl || n.closest('#video-title, ytd-channel-name') || n.textContent.trim().length < 30) continue;
      n.textContent = desc || '';
    }
    if (duration) for (const n of e.querySelectorAll('ytd-thumbnail .ytBadgeShapeText, ytd-thumbnail-overlay-time-status-renderer #text')) n.textContent = duration;
    e.scrollIntoView({ block: 'center' });
    e.style.outline = '0';
    return true;
  }, { slot, data, title: opts.title, channel: opts.channel, desc: opts.desc, duration: opts.duration });
  if (!ok) { await browser.close(); fail(`搜索结果里没有第 ${slot} 条`); }
  await page.waitForTimeout(800);
  mkdirSync(dirname(resolve(opts.out)), { recursive: true });
  await page.screenshot({ path: resolve(opts.out), fullPage: false });
  await browser.close();
  console.log(`已写出 ${resolve(opts.out)}：「${q}」的真实搜索结果页（${opts.dark ? '深色' : '浅色'}），第 ${slot} 条换成本期缩略图和标题`);
}

const { cmd, query, opts } = parseArgs(process.argv.slice(2));
const run = { suggest, search, mock }[cmd];
if (!run) fail(`没有子命令 ${cmd}，可用：suggest、search、mock`);
await run(query, opts);
