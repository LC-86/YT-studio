#!/usr/bin/env node
// YouTube 关键词调研和搜索结果页对比：只读公开页面，不登录、不用 API 密钥。用法见同目录 README.md。
//
//   node tools/youtube-research/research.mjs suggest "<种子词>" [--out 文件.json]
//   node tools/youtube-research/research.mjs search  "<关键词>" --out-dir 目录 [--top 10] [--no-tags]
//   node tools/youtube-research/research.mjs mock    "<关键词>" --thumb a.png --title "标题" [--thumb b.png --title "标题 B" …]
//                                                     (--out 文件.png | --out-dir 目录) [--slot 1] [--channel 频道名]
//                                                     [--desc 描述开头 …] [--duration 10:37] [--dark | --both]
//
// 浏览器用审片工作台已装的 Playwright（tools/review-desk 的依赖），一律无头运行。

import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, dirname, join, resolve } from 'node:path';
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
    if (['dark', 'both', 'no-tags'].includes(name)) opts[name] = true;
    else if (['thumb', 'title', 'desc'].includes(name)) (opts[name] ||= []).push(rest[++i]);
    else opts[name] = rest[++i];
  }
  if (!cmd || !query) fail('用法见 tools/youtube-research/README.md');
  return { cmd, query, opts };
}

// 文件名主干：英文数字照旧；含中文等非 ASCII 字符时附上原词的 6 位短哈希，避免纯中文词都变成空串、互相覆盖
const slug = (s) => {
  const base = s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60);
  if (!/[^\x00-\x7f]/.test(s)) return base;
  const h = createHash('sha1').update(s.normalize('NFC')).digest('hex').slice(0, 6);
  return base ? `${base}-${h}` : h;
};
// 离线子命令：打印这个搜索词对应的文件名主干（serp-<主干>.json / .png）
function printSlug(q) { console.log(slug(q)); }
// YT_RESEARCH_SEARCH_URL：测试用，把搜索结果页指到本地的假页面，不联网
const searchUrl = (q) => process.env.YT_RESEARCH_SEARCH_URL || 'https://www.youtube.com/results?hl=en&gl=US&search_query=' + encodeURIComponent(q);

async function openSearch(q, { dark = false } = {}) {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ headless: true, args: ['--use-mock-keychain'], channel: process.env.YT_STUDIO_PLAYWRIGHT_CHANNEL });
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

// 逐张滚到前 N 条卡片，让懒加载的缩略图都载进来；返回第 N 条卡片底边在页面里的位置
async function scrollThrough(page, n) {
  const count = await page.$$eval('ytd-video-renderer', (els) => els.length);
  for (let i = 0; i < Math.min(n, count); i++) {
    await page.evaluate((i) => document.querySelectorAll('ytd-video-renderer')[i].scrollIntoView({ block: 'center' }), i);
    await page.waitForTimeout(250);
  }
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(800);
  return page.evaluate((n) => {
    const els = document.querySelectorAll('ytd-video-renderer');
    const e = els[Math.min(n, els.length) - 1];
    return e ? e.getBoundingClientRect().bottom + window.scrollY : 1000;
  }, n);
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
  // 截图从页顶截到第 N 条卡片的底边，中间夹着的 Shorts 架子等照样截进去，和观众往下翻看到的一样
  const shot = join(dir, `serp-${slug(q)}.png`);
  const bottom = await scrollThrough(page, top);
  await page.screenshot({ timeout: 30000, path: shot, fullPage: true, clip: { x: 0, y: 0, width: 1280, height: Math.max(1000, Math.ceil(bottom) + 16) } });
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

// 第 slot 条卡片里所有缩略图都已是 data、解码完成，且连续 stableMs 没被改动才算数；被改就重换，最多 6 轮
async function waitThumbStable(page, slot, data, stableMs = 2000) {
  const state = () => page.evaluate(({ slot, data }) => {
    const e = document.querySelectorAll('ytd-video-renderer')[slot - 1];
    const imgs = e ? [...e.querySelectorAll('ytd-thumbnail img, a#thumbnail img, yt-image img')] : [];
    return imgs.length > 0 && imgs.every((i) => i.src === data && i.complete && i.naturalWidth > 0);
  }, { slot, data });
  for (let round = 0; round < 6; round++) {
    let okSince = null;
    const t0 = Date.now();
    while (Date.now() - t0 < stableMs + 3000) {
      if (await state()) {
        okSince ??= Date.now();
        if (Date.now() - okSince >= stableMs) return true;
      } else {
        okSince = null;
        await page.evaluate(({ slot, data }) => {
          const e = document.querySelectorAll('ytd-video-renderer')[slot - 1];
          for (const img of e?.querySelectorAll('ytd-thumbnail img, a#thumbnail img, yt-image img') ?? []) {
            if (img.src !== data) { img.removeAttribute('srcset'); img.src = data; }
          }
        }, { slot, data });
      }
      await page.waitForTimeout(100);
    }
  }
  return false;
}

// 一个主题（浅色或深色）只打开一次搜索结果页，所有缩略图轮流换进同一条卡片、各截一张，前后的竞品完全相同
async function mock(q, opts) {
  const thumbs = opts.thumb || [];
  const titles = opts.title || [];
  const descs = opts.desc || [];
  if (!thumbs.length) fail('mock 要给 --thumb');
  if (titles.length !== thumbs.length) fail(`--thumb 和 --title 要一一对应：现在 ${thumbs.length} 张图、${titles.length} 个标题`);
  if (descs.length > 1 && descs.length !== thumbs.length) fail('--desc 要么只给一个（几张图共用），要么每张图各给一个');
  if (opts.dark && opts.both) fail('--dark 和 --both 只能选一个');
  const themes = opts.both ? ['light', 'dark'] : [opts.dark ? 'dark' : 'light'];
  if (opts.out && (thumbs.length > 1 || themes.length > 1)) fail('多张图或 --both 时用 --out-dir，文件名是“图名-light.png”“图名-dark.png”');
  if (!opts.out && !opts['out-dir']) fail('mock 要给 --out（一张图、一个主题）或 --out-dir');
  const slot = Number(opts.slot || 1);
  const items = thumbs.map((f, i) => ({
    file: resolve(f),
    name: basename(f).replace(/\.[^.]+$/, ''),
    data: 'data:image/png;base64,' + readFileSync(resolve(f)).toString('base64'),
    title: titles[i],
    desc: descs.length > 1 ? descs[i] : descs[0],
  }));
  const names = new Set(items.map((it) => it.name));
  if (names.size !== items.length) fail('几张图的文件名（去掉扩展名）重复了，输出会互相覆盖');
  if (opts['out-dir']) mkdirSync(resolve(opts['out-dir']), { recursive: true });
  for (const theme of themes) {
    const { browser, page } = await openSearch(q, { dark: theme === 'dark' });
    // 悬停预览播放器会盖在换进去的缩略图上（出现 0:00 和进度条），藏掉，鼠标也挪到页面外侧
    await page.addStyleTag({ content: 'ytd-video-preview, #video-preview, #mouseover-overlay, ytd-thumbnail-overlay-loading-preview-renderer { display: none !important; }' });
    await page.mouse.move(1279, 999);
    const neighbours = await page.$$eval('ytd-video-renderer', (els, slot) => els.slice(0, slot + 2).map((e, i) => ({
      n: i + 1, title: e.querySelector('#video-title')?.textContent.trim(),
    })).filter((x) => x.n !== slot), slot);
    for (const it of items) {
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
        // 描述摘录：标题、频道名以外的长文字串。第一次找到后做记号，后面几张图换同一处
        const titleEl = e.querySelector('#video-title');
        let marked = [...e.querySelectorAll('[data-mock-desc]')];
        if (!marked.length) {
          marked = [...e.querySelectorAll('yt-formatted-string')].filter((n) =>
            n !== titleEl && !n.closest('#video-title, ytd-channel-name') && n.textContent.trim().length >= 30);
          for (const n of marked) n.setAttribute('data-mock-desc', '');
        }
        for (const n of marked) n.textContent = desc || '';
        if (duration) for (const n of e.querySelectorAll('ytd-thumbnail .ytBadgeShapeText, ytd-thumbnail-overlay-time-status-renderer #text')) n.textContent = duration;
        e.scrollIntoView({ block: 'center' });
        e.style.outline = '0';
        return true;
      }, { slot, data: it.data, title: it.title, channel: opts.channel, desc: it.desc, duration: opts.duration });
      if (!ok) { await browser.close(); fail(`搜索结果里没有第 ${slot} 条`); }
      // YouTube 的懒加载偶尔会把原缩略图写回来：等图真正解码完、连续稳定一段时间都还是我们的才截图，被写回就再换，换不上就报错退出
      const good = await waitThumbStable(page, slot, it.data);
      if (!good) { await browser.close(); fail(`第 ${slot} 条的封面换不上「${it.name}」（被页面反复写回），没有写出截图`); }
      const out = opts.out ? resolve(opts.out) : join(resolve(opts['out-dir']), `${it.name}-${theme}.png`);
      mkdirSync(dirname(out), { recursive: true });
      await page.screenshot({ timeout: 30000, path: out, fullPage: false });
      console.log(`已写出 ${out}：「${q}」的真实搜索结果页（${theme === 'dark' ? '深色' : '浅色'}），第 ${slot} 条换成 ${it.name}`);
    }
    await browser.close();
    if (items.length > 1) console.log(`  ${theme === 'dark' ? '深色' : '浅色'}的 ${items.length} 张截自同一次打开的结果页，前后竞品相同：${neighbours.map((x) => `${x.n}. ${x.title}`).join(' ｜ ')}`);
  }
}

const { cmd, query, opts } = parseArgs(process.argv.slice(2));
const run = { suggest, search, mock, slug: printSlug }[cmd];
if (!run) fail(`没有子命令 ${cmd}，可用：suggest、search、mock、slug`);
await run(query, opts);
