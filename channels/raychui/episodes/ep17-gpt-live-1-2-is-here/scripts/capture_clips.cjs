// 第 17 期真实剪报截图：只读打开公开网页，按段落元素截 2x 图，并记下“正在念的那句”的像素框（供红笔圈注）。
// 用法：PLAYWRIGHT_BROWSERS_PATH=… node capture_clips.cjs <playwright 模块目录> <输出目录>
// X 帖走官方嵌入页 platform.twitter.com/embed；作者头像与名字区域记为 mask，由素材脚本打码。
const [,, PW, OUT] = process.argv;
const {chromium} = require(PW);
const fs = require('fs');
const UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36';
const OA = 'https://openai.com/en-US/index/introducing-gpt-live-1-2/';
const JOBS = [
  {id: 'oa-title', url: OA, sel: 'h1', has: 'with full-duplex video', marks: ['full-duplex video']},
  {id: 'oa-intro', url: OA, sel: 'p', has: 'listen, speak, and see all at once', marks: ['listen, speak, and see all at once', 'point your camera at furniture you’re assembling']},
  {id: 'oa-hood', url: OA, sel: 'p', has: 'continuously processes speech and video frames', marks: ['continuously processes speech and video frames', 'when to speak or when to delegate more complex reasoning tasks']},
  {id: 'oa-limits', url: OA, sel: 'p', has: 'claiming you completed a step', marks: ['missing quick movements', 'misreading small text', 'claiming you completed a step you actually skipped']},
  {id: 'oa-evals', url: OA, sel: 'p', has: 'scored higher than or tied every other model', marks: ['4 out of 5 video benchmarks']},
  {id: 'oa-danielle', url: OA, sel: 'p', has: 'walked me through a lighter smoky eye', marks: ['live video walked me through a lighter smoky eye']},
  {id: 'oa-share', url: OA, sel: 'p', has: 'open the + menu', marks: ['open the + menu during a voice conversation and select “Share screen.”']},
  {id: 'oa-plans', url: OA, sel: 'p', has: 'Plus, Pro, Business, and Enterprise users in ChatGPT, and includes', marks: ['Plus, Pro, Business, and Enterprise', 'Free and Go users']},
  {id: 'oa-video-icon', url: OA, sel: 'p', has: 'click the video icon in the top right corner', marks: ['click the video icon in the top right corner']},
  {id: 'x-squats', url: 'https://platform.twitter.com/embed/Tweet.html?id=2134016640677274017&lang=en&theme=light&dnt=true', sel: 'article', x: true, marks: ['coach my squats, then threw in a lunge to see if it would catch me']},
  {id: 'x-mhm', url: 'https://platform.twitter.com/embed/Tweet.html?id=2133193982884606442&lang=en&theme=light&dnt=true', sel: 'article', x: true, marks: ['All i got as a responces was']},
  {id: 'hn-gaming', url: 'https://news.ycombinator.com/item?id=50955382', sel: '.commtext', marks: ['it’s a proper gaming companion', "it's a proper gaming companion"]},
];
(async () => {
  const b = await chromium.launch({headless: true, args: ['--disable-blink-features=AutomationControlled']});
  const ctx = await b.newContext({userAgent: UA, locale: 'en-US', viewport: {width: 1180, height: 1000}, deviceScaleFactor: 2});
  const meta = {};
  const pages = {};  // 同一网址只访问一次（openai.com 的 Cloudflare 会拦第二次访问）
  for (const j of JOBS) {
    let p = pages[j.url];
    try {
      if (!p) {
        p = pages[j.url] = await ctx.newPage();
        await p.goto(j.url, {waitUntil: j.x ? 'networkidle' : 'load', timeout: 45000});
      }
      await p.addStyleTag({content: '*{animation:none!important;transition:none!important}'});
      await p.evaluate(() => { for (const e of document.querySelectorAll('body *')) if (['fixed','sticky'].includes(getComputedStyle(e).position)) e.style.setProperty('display','none','important'); });
      let loc = p.locator(j.sel).first();
      if (j.has) {
        // 网页正文段落多为 div：取含该句的最小可见块元素。
        await p.waitForFunction(h => document.body.innerText.includes(h), j.has, {timeout: 20000});
        await p.evaluate(({h, id}) => {
          const els = [...document.querySelectorAll('h1,p,div,blockquote,span')].filter(e => e.checkVisibility() && e.innerText && e.innerText.includes(h) && getComputedStyle(e).display !== 'inline');
          els.sort((a, b) => a.innerText.length - b.innerText.length);
          els[0].setAttribute('data-ep17', id);
        }, {h: j.has, id: j.id});
        loc = p.locator(`[data-ep17="${j.id}"]`);
      }
      await loc.waitFor({state: 'visible', timeout: 20000});
      await loc.scrollIntoViewIfNeeded();
      await p.evaluate(() => document.fonts.ready);
      await p.waitForTimeout(800);
      const info = await loc.evaluate((el, {marks, x}) => {
        const o = el.getBoundingClientRect();
        const rel = r => ({x: r.left - o.left, y: r.top - o.top, w: r.width, h: r.height});
        const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        let text = ''; const offs = [];
        for (let n; (n = walker.nextNode());) for (let i = 0; i < n.length; i++) { offs.push([n, i]); text += n.data[i]; }
        const boxes = [];
        for (const m of marks) {
          const s = text.indexOf(m); if (s < 0) continue;
          const r = new Range(); r.setStart(...offs[s]); const [nn, e] = offs[s + m.length - 1]; r.setEnd(nn, e + 1);
          boxes.push({mark: m, rects: [...r.getClientRects()].filter(q => q.width && q.height).map(rel)});
        }
        const masks = [];
        if (x) for (const q of el.querySelectorAll('img[src*="profile_images"], a[href*="/"] [dir="ltr"], [data-testid="User-Name"]')) {
          const r = q.getBoundingClientRect(); if (r.width && r.height) masks.push(rel(r));
        }
        return {w: o.width, h: o.height, text: el.innerText, boxes, masks};
      }, {marks: j.marks, x: !!j.x});
      await loc.screenshot({path: `${OUT}/${j.id}.png`});
      meta[j.id] = {url: j.url, ...info};
      console.log(j.id, Math.round(info.w), Math.round(info.h), info.boxes.map(q => q.rects.length).join(','), 'masks', info.masks.length);
    } catch (e) { console.log(j.id, 'ERR', e.message.slice(0, 160)); }
  }
  fs.writeFileSync(`${OUT}/meta.json`, JSON.stringify(meta, null, 1));
  await b.close();
})();
