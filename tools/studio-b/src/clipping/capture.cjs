const { chromium } = require('../../../review-desk/node_modules/playwright');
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
  if (!['http:','https:'].includes(url.protocol)) return false;
  const host = url.hostname.replace(/\.$/,'').replace(/^\[|\]$/g,'');
  return !/(^|\.)(localhost|local|internal)$/.test(host) && !(isIP(host) && privateIP(host));
}

const fakeIP = new BlockList();
fakeIP.addSubnet('198.18.0.0',15);

function allowedResolution(raw, ips) {
  if (!allowed(raw) || !ips.length) return false;
  const host = new URL(raw).hostname.replace(/\.$/,'');
  const proxy = process.env.STUDIO_B_ALLOW_PROXY_FAKE_IP === '1' ||
    ['HTTP_PROXY','HTTPS_PROXY','ALL_PROXY'].some(key => process.env[key]);
  const publicName = /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/.test(host) &&
    !/\.(localdomain|lan|home\.arpa)$/.test(host);
  return ips.every(({address}) => isIP(address) && (!privateIP(address) ||
    (proxy && publicName && isIP(address) === 4 && fakeIP.check(address))));
}

async function tweet(page, spec) {
  const id = new URL(spec.url).pathname.match(/\/status\/(\d+)/)?.[1];
  if (!id) throw Error('Invalid X status URL');
  const response = await page.request.get(
    'https://cdn.syndication.twimg.com/tweet-result?id=' + id + '&token=a',
    {timeout: 15000, maxRedirects: 0}).catch(() => null);
  const post = response?.status() === 200 ? await response.json().catch(() => null) : null;
  if (!post?.text?.trim() || post.tombstone || /tombstone/i.test(post.__typename)) throw Error(blocked);
  let ancestor = post;
  for (let i=0; spec.thread_depth > 1 && i<spec.thread_depth; i++) {
    ancestor = ancestor.parent;
    if (!ancestor) throw Error(blocked);
  }
  await page.setContent(`<style>
    body{margin:0;font:20px/1.42 -apple-system,sans-serif;color:#102031}
    article{width:580px;padding:24px}
    header{display:flex;align-items:center;gap:12px;font-size:17px}
    header img{border-radius:50%;width:48px;height:48px}
    small{color:#526470;font-size:15px;display:block}
    section{white-space:pre-wrap;overflow-wrap:anywhere;margin:16px 0}
    figure{margin:14px 0;padding:16px;border:1px solid #ccd7df;border-radius:16px}
    section img{display:block;max-width:100%;max-height:540px;margin:14px auto;border-radius:12px}
  </style><article></article>`);
  await page.evaluate(({post, depth, publicAccounts}) => {
    function add(parent, tag, text = '') {
      const el = document.createElement(tag);
      el.textContent = text;
      parent.append(el);
      return el;
    }
    function render(t, root) {
      const header = add(root, 'header');
      header.className = publicAccounts.includes(t.user?.screen_name) ? 'public-author' : 'account';
      if (t.user?.profile_image_url_https) add(header,'img').src = t.user.profile_image_url_https;
      const name = add(header,'strong',t.user?.name);
      add(name,'small','@' + t.user?.screen_name + ' · ' + t.created_at);
      const body = add(root,'section',t.text.replace(/\s*https:\/\/t\.co\/\w+$/, m =>
        t.mediaDetails?.length || t.quoted_tweet || t.note_tweet ? '' : m) + (t.note_tweet ? '…' : ''));
      for (const media of t.mediaDetails || t.photos || [])
        add(body,'img').src = media.media_url_https || media.url;
      if (t.quoted_tweet) render(t.quoted_tweet, add(root,'figure'));
    }
    const root = document.querySelector('article');
    const parents = [];
    for (let t = post.parent; t && parents.length < depth; t = t.parent) parents.unshift(t);
    for (const t of parents) render(t, add(root,'figure'));
    render(post, root);
  }, {post, depth: spec.thread_depth || 0, publicAccounts: spec.public_accounts || []});
  return [post, post.quoted_tweet].some(t => t?.note_tweet != null || /Show more\s*$/i.test(t?.text));
}

// Runs in the document. Keep offsets in UTF-16 so Range handles emoji and inline markup.
function measure(root, {claims, publicSelector, publicHandles = []}) {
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
    for (const r of rects) boxes.push({...relative(r),claim_id,quote_text});
  }
  const identity = ':is(blockquote,aside,.reply,.comment,.retweet,.quote) :is(img,header,.user,.name,cite,a[rel="author"]),.avatar,[class*="avatar" i],.author,.username,.account,.handle,.user-mention,[data-testid="User-Name"],[data-testid*="avatar" i],img[src*="profile_images"],img[src*="avatars.githubusercontent"],.reply header,.comment header,.reply .user,.comment .user,.reply a[rel="author"],.comment a[rel="author"],[data-testid="comment-author"],.reply img,.comment img,.timeline-comment-header';
  for (const el of [root,...root.querySelectorAll(identity)]) {
    if (!el.matches(identity)) continue;
    if (publicSelector && el.closest(publicSelector)) continue;
    if (el.checkVisibility({visibilityProperty:true}) || getComputedStyle(el).display === 'contents')
      mask(el.getClientRects(),'account');
  }
  return {boxes,masks,unmasked_suspects};
}

async function capture(page, spec) {
  await page.route('**/*', route => allowed(route.request().url()) ?
    route.fallback() : route.abort('blockedbyclient'));
  let truncated = false;
  const x = spec.kind === 'x_post';
  if (x) truncated = await tweet(page,spec);
  else if (spec.kind === 'terminal_illustration') {
    await page.setContent('<style>body{margin:0}pre{margin:0;width:740px;padding:26px;background:#17191f;color:#f0f3f7;font:20px/1.6 Menlo;white-space:pre-wrap;overflow-wrap:anywhere}</style><pre></pre>');
    await page.locator('pre').evaluate((el,s) => el.textContent=s, spec.text);
  } else {
    if (!allowed(spec.url)) throw Error('Invalid URL');
    const response = await page.goto(spec.url,{waitUntil:'domcontentloaded'});
    if (!response.ok()) throw Error(blocked);
  }
  await page.addStyleTag({content:`
    [role=dialog],[aria-modal=true],dialog,[id*="cookie" i],[class*="cookie-banner" i],
    .login-overlay,.modal-backdrop,.floating-ad,iframe[src*="ads"]{display:none!important}
    *{animation:none!important;transition:none!important;caret-color:transparent!important}
  `});
  await page.evaluate(() => {
    for (const e of document.querySelectorAll('body *'))
      if (['fixed','sticky'].includes(getComputedStyle(e).position)) e.style.setProperty('display','none','important');
  });
  const first = Object.values(spec.claims)[0];
  let target = page.locator(spec.selector || (x ? 'article' : spec.kind === 'terminal_illustration' ?
    'pre' : 'article p,main p,.markdown-body p,main h1,article li,.markdown-body li,main [data-testid="issue-title"],main [itemprop="about"]'));
  if (!spec.selector && first && !x && spec.kind !== 'terminal_illustration')
    target = target.filter({hasText:first});
  target = target.first();
  await target.waitFor({state:'visible',timeout:10000}).catch(()=>{throw Error(missing)});
  await target.evaluate(el => {
    for (const img of el.querySelectorAll('img')) img.loading='eager';
    el.scrollIntoView({block:'center'});
  });
  await page.evaluate(()=>Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,5000))]));
  const loaded = await target.evaluate(async el => {
    const imgs = [...el.querySelectorAll('img')].filter(i=>i.checkVisibility());
    await Promise.race([Promise.allSettled(imgs.map(i=>i.decode())),new Promise(r=>setTimeout(r,8000))]);
    return imgs.every(i=>i.complete && i.naturalWidth);
  });
  if (!loaded) throw Error(blocked);
  const data = await target.evaluate(measure,{claims:spec.claims, publicHandles:spec.public_accounts || spec.public_handles, publicSelector:x ? '.public-author' : spec.public_selector});
  if (!data) throw Error(truncated ? blocked : missing);
  const png = await target.screenshot({animations:'disabled',scale:'device'});
  return {...data,truncated,png:png.toString('base64')};
}

async function run(spec) {
  const browser = await chromium.launch({headless:true,args:['--use-mock-keychain']});
  try {
    const page = await browser.newPage({serviceWorkers:'block',deviceScaleFactor:spec.scale,viewport:{width:1280,height:960}});
    // Only live requests reach this layer. Offline page.route fixtures never resolve DNS.
    await page.context().route('**/*', async route => {
      const raw = route.request().url();
      const host = new URL(raw).hostname.replace(/^\[|\]$/g,'');
      if (!allowed(raw)) return route.abort('blockedbyclient');
      if (!isIP(host)) {
        const ips = await lookup(host,{all:true}).catch(()=>[]);
        if (!allowedResolution(raw,ips)) return route.abort('blockedbyclient');
      }
      return route.continue();
    });
    await page.context().routeWebSocket('**/*', socket => socket.close());
    page.setDefaultTimeout(25000);
    return await capture(page,spec);
  } finally { await browser.close(); }
}
module.exports = {run,capture,tweet,allowed,allowedResolution};
if (require.main === module)
  run(JSON.parse(require('fs').readFileSync(0,'utf8'))).then(v=>console.log(JSON.stringify(v)))
    .catch(e=>{console.error(e.message);process.exitCode=12});
