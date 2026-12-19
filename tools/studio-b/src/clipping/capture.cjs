const challenge = 'E_CLIP_ANTIBOT_CHALLENGE';
const blocked = 'E_CLIP_TRUNCATED_OR_BLOCKED';
const missing = 'E_CLIP_BOX_NOT_FOUND';

const {BlockList, isIP} = require('node:net');
const {lookup} = require('node:dns').promises;
const denied = new BlockList();
for (const [ip,bits] of [['0.0.0.0',8],['10.0.0.0',8],['100.64.0.0',10],['127.0.0.0',8],
  ['169.254.0.0',16],['172.16.0.0',12],['192.168.0.0',16],['198.18.0.0',15],['224.0.0.0',3],
  ['::',128],['::1',128],['fc00::',7],['fe80::',10],['ff00::',8]])
  denied.addSubnet(ip,bits,isIP(ip) === 6 ? 'ipv6' : 'ipv4');

function privateIP(ip) {
  return denied.check(ip,isIP(ip) === 6 ? 'ipv6' : 'ipv4');
}

function allowed(raw) {
  let url;
  try { url = new URL(raw); } catch { return false; }
  if (!['http:','https:'].includes(url.protocol) || url.username || url.password) return false;
  const host = url.hostname.replace(/\.$/,'').replace(/^\[|\]$/g,'');
  return !/(^|\.)(localhost|local|internal)$/.test(host) && !(isIP(host) && privateIP(host));
}

const fakeIP = new BlockList();
fakeIP.addSubnet('198.18.0.0',15);

function allowedResolution(raw, ips, proxy = proxyEnabled()) {
  if (!allowed(raw) || !ips.length) return false;
  const host = new URL(raw).hostname.replace(/\.$/,'');
  const publicName = /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/.test(host) &&
    !/\.(localdomain|lan|home\.arpa)$/.test(host);
  return ips.every(({address}) => isIP(address) && (!privateIP(address) ||
    (proxy && publicName && isIP(address) === 4 && fakeIP.check(address))));
}

function proxyEnabled() {
  return process.env.STUDIO_B_ALLOW_PROXY_FAKE_IP === '1' ||
    ['HTTP_PROXY','HTTPS_PROXY','ALL_PROXY'].some(key => process.env[key]);
}

async function publicRequest(raw, proxy) {
  if (!allowed(raw)) return false;
  const host = new URL(raw).hostname.replace(/^\[|\]$/g,'');
  return !!isIP(host) || allowedResolution(raw, await lookup(host,{all:true}).catch(()=>[]), proxy);
}

function challengeError(url, status) {
  const {origin, pathname} = new URL(url);
  return Error(`${challenge}: ${origin}${pathname} HTTP ${status || 'unknown'} — 停止抓取，请人工打开页面截图，用 local_capture 接入并审批`);
}

function tweet(spec) {
  const id = new URL(spec.url).pathname.match(/\/status\/(\d+)/)?.[1];
  if (!id) throw Error('Invalid X status URL');
  return `https://platform.twitter.com/embed/Tweet.html?id=${id}&lang=en&theme=light&dnt=true`;
}

// Runs inside either browser. Check the unmodified document before any DOM cleanup,
// including while a JS-rendered article or an embed is still arriving.
function inspect({status, selector, first, x, terminal}) {
  status ||= performance.getEntriesByType('navigation')[0]?.responseStatus;
  const body = document.body?.innerText || '';
  const gate = /just a moment\b|verify (?:that )?(?:you are|you're) (?:a )?human|checking your browser|attention required!.*cloudflare|security verification|^captcha\b/i;
  if (gate.test(document.title) || gate.test(body.trim().slice(0,250)) ||
      document.querySelector('#challenge-running,#challenge-form,.cf-turnstile,iframe[src*="challenges.cloudflare.com"],iframe[src*="recaptcha"],iframe[src*="hcaptcha"]') ||
      (status >= 400 && /cloudflare|captcha|turnstile|cf-chl-|challenge-platform/i.test(document.documentElement?.innerHTML)))
    return {challenge:true,status};
  if (status >= 400) return document.readyState === 'loading' && !body ? {} : {blocked:true,status};
  if (x && !document.querySelector('[data-testid="tweetText"]') && /(?:tweet|post) (?:is |was |has been )?(?:unavailable|deleted|not found)|nothing to see here|page doesn.t exist/i.test(body))
    return {blocked:true,reason:'X post unavailable'};
  const norm = s => s.replace(/\s+/g,' ').toLowerCase();
  const el = [...document.querySelectorAll(selector)].find(e => e.checkVisibility({visibilityProperty:true}) &&
    (!first || norm(e.innerText).includes(norm(first))));
  if (!el) return {};
  let post;
  if (x) {
    const text = el.querySelector('[data-testid="tweetText"]')?.innerText.trim();
    const author = [...el.querySelectorAll('a,[data-testid="User-Name"]')]
      .map(e=>e.innerText.match(/(?:^|\s)@(\w+)\b/)?.[1]).find(Boolean);
    const time = el.querySelector('time');
    if (!author || !text || !(time?.dateTime || time?.innerText.trim())) return {};
    post = {author,text,created_at:time.dateTime || time.innerText,
      truncated:!!el.querySelector('[data-testid="tweet-text-show-more-link"]') || /Show more\b/i.test(el.innerText)};
    for (const media of el.querySelectorAll('[data-testid="videoComponent"],[data-testid="tweetPhoto"],[data-testid^="UserAvatar-"]'))
      if (!media.querySelector('img')) return {loading:true};
  }
  if (!terminal && !x && !document.getElementById('studio-b-clip-style')) {
    const style = document.createElement('style');
    style.id = 'studio-b-clip-style';
    style.textContent = '[id*="cookie" i],[class*="cookie-banner" i],.floating-ad,iframe[src*="ads"]{display:none!important} *{animation:none!important;transition:none!important;caret-color:transparent!important}';
    document.head.append(style);
    for (const e of document.querySelectorAll('body *'))
      if (['fixed','sticky'].includes(getComputedStyle(e).position)) e.style.setProperty('display','none','important');
  }
  el.scrollIntoView({block:'center',behavior:'instant'});
  for (const img of el.querySelectorAll('img')) {
    if (!img.checkVisibility()) continue;
    if (img.loading === 'lazy') img.loading = 'eager';
    if (!img.complete) return {loading:true};
    if (!img.naturalWidth) return {blocked:true,reason:'image failed'};
  }
  if (document.fonts.status === 'loading') return {loading:true};
  const r = el.getBoundingClientRect();
  if (!r.width || !r.height) return {};
  document.querySelectorAll('[data-studio-b-target]').forEach(e=>e.removeAttribute('data-studio-b-target'));
  el.setAttribute('data-studio-b-target','');
  return {ready:true,post,width:r.width,height:r.height};
}

// Runs in the document. Keep offsets in UTF-16 so Range handles emoji and inline markup.
function measure({claims, publicSelector, publicHandles = [], x}) {
  const root = document.querySelector('[data-studio-b-target]');
  if (!root) return null;
  const origin = root.getBoundingClientRect();
  const left = Math.floor(origin.left), top = Math.floor(origin.top);
  const relative = r => ({x:r.left-left, y:r.top-top, w:r.width, h:r.height});
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const masks = [], unmasked_suspects = [];
  const accounts = new Set(publicHandles.map(h => h.replace(/^@/,'').toLowerCase()));
  function mask(rects, reason) {
    const valid = [...rects].filter(r => r.width > 0 && r.height > 0 &&
      r.right > origin.left && r.bottom > origin.top && r.left < origin.right && r.top < origin.bottom);
    if (!valid.length) unmasked_suspects.push(reason);
    for (const r of valid) masks.push({...relative(r),reason});
  }
  let text = '';
  const offsets = [];
  for (let n; (n = walker.nextNode());) {
    const el = n.parentElement;
    if (el.closest('script,style') || getComputedStyle(el).visibility !== 'visible' ||
        (!el.checkVisibility() && getComputedStyle(el).display !== 'contents')) continue;
    if (!publicSelector || !el.closest(publicSelector)) {
      for (const match of n.data.matchAll(/@([A-Za-z0-9_]{1,30})/g)) {
        if (accounts.has(match[1].toLowerCase())) continue;
        const range = new Range();
        range.setStart(n,match.index);
        range.setEnd(n,match.index+match[0].length);
        mask(range.getClientRects(),'text_handle');
      }
    }
    for (let i=0; i<n.length; i++) {
      const ch = /\s/.test(n.data[i]) ? ' ' : n.data[i];
      if (ch === ' ' && text.endsWith(' ')) continue;
      offsets.push([n,i]);
      text += ch;
    }
  }
  const boxes = [];
  for (const [claim_id, quote_text] of Object.entries(claims)) {
    const q = quote_text.trim().replace(/\s+/g,' ');
    const start = text.indexOf(q);
    if (!q || start < 0) return null;
    const range = new Range();
    range.setStart(...offsets[start]);
    const [node, end] = offsets[start+q.length-1];
    range.setEnd(node,end+1);
    const rects = Array.from(range.getClientRects()).filter(r => r.width && r.height);
    if (!rects.length) return null;
    // A heading's font box can exceed its CSS line-height. Keep only the
    // intersection with the screenshot; never claim text wholly outside it.
    for (const r of rects) {
      const x = Math.max(origin.left,r.left), y = Math.max(origin.top,r.top);
      const w = Math.min(origin.right,r.right)-x, h = Math.min(origin.bottom,r.bottom)-y;
      if (w <= 0 || h <= 0) return null;
      boxes.push({x:x-left,y:y-top,w,h,claim_id,quote_text});
    }
  }
  const identity = ':is(blockquote,aside,.reply,.comment,.retweet,.quote) :is(img,header,.user,.name,cite,a[rel="author"]),.avatar,[class*="avatar" i],.author,.username,.account,.handle,.hnuser,.user-mention,[data-testid="User-Name"],[data-testid*="avatar" i],img[src*="profile_images"],img[src*="avatars.githubusercontent"],.reply header,.comment header,.reply .user,.comment .user,.reply a[rel="author"],.comment a[rel="author"],[data-testid="comment-author"],.reply img,.comment img,.timeline-comment-header';
  if (x) {
    // The embed renders the avatar, display name and handle as separate profile links.
    for (const link of root.querySelectorAll('a[href]')) {
      const handle = link.href.match(/^https:\/\/(?:www\.)?(?:twitter|x)\.com\/(\w+)\/?(?:[?#]|$)/i)?.[1];
      if (handle && !accounts.has(handle.toLowerCase()) && link.checkVisibility())
        mask(link.getClientRects(),'account');
    }
  }
  for (const el of [root,...root.querySelectorAll(identity)]) {
    if (!el.matches(identity)) continue;
    if (x) {
      const avatar = el.closest('[data-testid^="UserAvatar-Container-"]');
      const handle = avatar?.dataset.testid.slice('UserAvatar-Container-'.length);
      if (handle && accounts.has(handle.toLowerCase())) continue;
    }
    if (publicSelector && el.closest(publicSelector)) continue;
    if (el.checkVisibility({visibilityProperty:true}) || getComputedStyle(el).display === 'contents')
      mask(el.getClientRects(),'account');
  }
  const clip = {x:left+scrollX, y:top+scrollY, width:Math.ceil(origin.right)-left,
    height:Math.ceil(origin.bottom)-top};
  return {boxes,masks,unmasked_suspects,clip,dpr:devicePixelRatio,text:root.innerText};
}

async function capture(page, spec) {
  await page.route('**/*', route => allowed(route.request().url()) ?
    route.fallback() : route.abort('blockedbyclient'));
  let status;
  if (spec.kind === 'terminal_illustration') {
    await page.setContent('<style>body{margin:0}pre{margin:0;width:740px;padding:26px;background:#17191f;color:#f0f3f7;font:20px/1.6 Menlo;white-space:pre-wrap;overflow-wrap:anywhere}</style><pre></pre>');
    await page.locator('pre').evaluate((el,s) => el.textContent=s, spec.text);
  } else {
    if (!allowed(spec.url)) throw Error('Invalid URL');
    const url = spec.kind === 'x_post' ? tweet(spec) : spec.url;
    const response = await page.goto(url,{waitUntil:'commit'});
    status = response.status();
    if (response.headers()['cf-mitigated'] === 'challenge') throw challengeError(spec.url,status);
  }
  const {clip,dpr,...data} = await snapshot(page,spec,status);
  const png = await page.locator('[data-studio-b-target]').screenshot({animations:'disabled',scale:'device'});
  return {...data,png:png.toString('base64')};
}

async function snapshot(page, spec, status, pump) {
  const x = spec.kind === 'x_post', terminal = spec.kind === 'terminal_illustration';
  const selector = x ? 'article' : spec.selector || (terminal ? 'pre' :
    'article p,main p,.markdown-body p,main h1,article li,.markdown-body li,main [data-testid="issue-title"],main [itemprop="about"],tr.athing,.commtext');
  const first = !spec.selector && !x && !terminal && Object.values(spec.claims || {})[0];
  const deadline = Date.now() + (x ? 15000 : 10000);
  let last, state;
  while (true) {
    if (pump) await pump();
    state = await page.evaluate(inspect,{status,selector,first,x,terminal});
    if (state.challenge) throw challengeError(spec.url,state.status);
    if (state.blocked) throw Error(x ? `${blocked}: ${state.reason || 'X HTTP '+state.status}` : blocked);
    if (state.ready && last?.ready && state.width === last.width && state.height === last.height) break;
    if (Date.now() >= deadline) {
      if (x) throw Error(`${blocked}: X author, text, time or media not ready`);
      throw Error(state.loading ? blocked : missing);
    }
    last = state;
    await new Promise(r=>setTimeout(r,100));
  }
  if (x && spec.thread_depth > 1) throw Error(blocked);
  const data = await page.evaluate(measure,{claims:spec.claims || {},x,
    publicHandles:spec.public_accounts || spec.public_handles,publicSelector:x ? null : spec.public_selector});
  if (!data) throw Error(state.post?.truncated ? blocked : missing);
  return {truncated:false,...data,...state.post};
}

async function run(spec) {
  spec.scale ??= 2;
  if (spec.kind === 'article' || spec.kind === 'github') {
    const backend = spec.web_backend || 'auto';
    if (!['auto','ego-browser','playwright'].includes(backend)) throw Error('Invalid web_backend');
    if (!allowed(spec.url)) throw Error('Invalid URL');
    if (backend !== 'playwright' && !process.env.CI) {
      const {egoCapture} = require('./ego.cjs');
      const data = await egoCapture(spec,proxyEnabled());
      if (data) return data;
    }
    if (backend === 'ego-browser') throw Error('E_CLIP_EGO_UNAVAILABLE');
  }
  const {chromium} = require('../../../review-desk/node_modules/playwright');
  const browser = await chromium.launch({headless:true,args:['--use-mock-keychain']});
  try {
    const page = await browser.newPage({serviceWorkers:'block',deviceScaleFactor:spec.scale,viewport:{width:1280,height:960}});
    // Only live requests reach this layer. Offline page.route fixtures never resolve DNS.
    await page.context().route('**/*', async route => {
      return await publicRequest(route.request().url()) ? route.continue() : route.abort('blockedbyclient');
    });
    await page.context().routeWebSocket('**/*', socket => socket.close());
    page.setDefaultTimeout(25000);
    return await capture(page,spec);
  } finally { await browser.close(); }
}
module.exports = {run,capture,tweet,allowed,allowedResolution,publicRequest,snapshot,challengeError};
if (require.main === module)
  run(JSON.parse(require('fs').readFileSync(0,'utf8'))).then(v=>console.log(JSON.stringify(v)))
    .catch(e=>{
      // Browser errors may echo signed URLs (and verbose navigation logs).
      const message = e.message.split('\n')[0].replace(/https?:\/\/[^\s"']+/g, raw=>{
        try { const url = new URL(raw); return url.origin+url.pathname; }
        catch { return '[URL]'; }
      });
      console.error(message);
      process.exitCode=12;
    });
