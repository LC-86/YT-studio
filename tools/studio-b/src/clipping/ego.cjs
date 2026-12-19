// ego-browser nodejs runs outside the caller's cwd and does not inherit its env.
// Keep the screenshot off stdout (the CLI also prints notices and tab summaries).
const {spawnSync} = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {randomUUID} = require('node:crypto');
const {snapshot,publicRequest,challengeError} = require('./capture.cjs');

// Runs in the ego Node round. Page.goto serializes CDP calls until navigation
// completes, so start navigation without blocking the request policy below.
async function capturePage(page, spec, proxy) {
  await page.cdp('Network.enable');
  await page.cdp('Network.setBypassServiceWorker',{bypass:true});
  await page.cdp('Network.setBlockedURLs',{urls:['ws://*','wss://*']});
  await page.cdp('Fetch.enable',{patterns:[{urlPattern:'http*://*'}]});
  await page.events();
  let committed = false, status;
  async function pump() {
    const requests = [];
    for (const {method,params} of await page.events()) {
      if (method === 'Page.frameNavigated' && !params.frame.parentId) {
        if (params.frame.unreachableUrl) throw Error('E_CLIP_NETWORK');
        committed = true;
      }
      if (method === 'Network.responseReceived' && params.type === 'Document') {
        const response = params.response;
        if (Object.entries(response.headers).some(([k,v])=>k.toLowerCase()==='cf-mitigated' && v==='challenge'))
          throw challengeError(spec.url,response.status);
        if (!committed) status = response.status;
      }
      if (method === 'Fetch.requestPaused') requests.push(params);
    }
    await Promise.all(requests.map(async ({requestId,request}) => {
      const ok = ['GET','HEAD'].includes(request.method) && await publicRequest(request.url,proxy);
      if (ok) await page.cdp('Fetch.continueRequest',{requestId});
      else await page.cdp('Fetch.failRequest',{requestId,errorReason:'BlockedByClient'});
    }));
  }
  await page.evaluate(url=>{location.assign(url)},spec.url);
  const deadline = Date.now()+20000;
  while (!committed) {
    await pump();
    if (Date.now()>=deadline) throw Error('E_CLIP_TIMEOUT');
    if (!committed) await new Promise(resolve=>setTimeout(resolve,50));
  }
  const {clip,dpr,...data} = await snapshot(page,spec,status,pump);
  const shot = await page.cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,
    clip:{...clip,scale:spec.scale/dpr}});
  const png = Buffer.from(shot.data,'base64');
  if (png.readUInt32BE(16) !== clip.width*spec.scale || png.readUInt32BE(20) !== clip.height*spec.scale)
    throw Error('E_CLIP_EGO_DIMENSIONS'); // Never apply masks at a different scale.
  return {...data,png:shot.data,capture_method:'ego_browser_public'};
}

function round(input,timeout) {
  return spawnSync('ego-browser',['nodejs'],{input,encoding:'utf8',timeout,killSignal:'SIGKILL'});
}

function egoCapture(spec,proxy) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(),'clip-'));
  const name = JSON.stringify('studio-b-'+randomUUID());
  const result = path.join(dir,'result.json');
  const started = path.join(dir,'space');
  try {
    const run = round(`
      const {default:backend} = await import(${JSON.stringify(pathToFileURL(__filename).href)});
      const fs = await import('node:fs');
      const task = await createTaskSpace(${name});
      fs.writeFileSync(${JSON.stringify(started)},${name});
      try {
        const data = await backend.capturePage(task.page('p1'),${JSON.stringify(spec)},${proxy});
        fs.writeFileSync(${JSON.stringify(result)},JSON.stringify(data));
      } catch (e) {
        fs.writeFileSync(${JSON.stringify(result)},JSON.stringify({error:e.message}));
      }`,40000);
    // Only absence *before navigation* permits auto to select Playwright.
    if (run.error?.code === 'ENOENT') return null;
    if (!fs.existsSync(started) && !run.error && run.status !== 0) return null;
    const close = round(`const task = await useTaskSpace(${name}); await task.finish({keep:[]});`,8000);
    if (!fs.existsSync(result)) throw Error(run.error?.code==='ETIMEDOUT' ? 'E_CLIP_TIMEOUT' : 'E_CLIP_EGO_FAILED');
    const data = JSON.parse(fs.readFileSync(result,'utf8'));
    if (close.status !== 0) throw Error(`${data.error || ''} E_CLIP_EGO_CLEANUP: ${name}`.trim());
    if (data.error) throw Error(data.error);
    return data;
  } finally { fs.rmSync(dir,{recursive:true,force:true}); }
}

module.exports = {capturePage,egoCapture};
