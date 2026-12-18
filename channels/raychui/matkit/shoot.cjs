// node shoot.cjs jobs.json [素材根]；一批次写一份完整的 assets.provenance.json。
const {createHash} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL, fileURLToPath} = require('node:url');
const {audit} = require('./audit.cjs');
const sha = (bytes) => createHash('sha256').update(bytes).digest('hex');

async function main() {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  if (!Array.isArray(jobs) || !jobs.length) throw Error('需要非空 jobs 数组');
  const root = path.resolve(process.argv[3] || path.dirname(jobs[0].out));
  const manifest = {schema: 'raychui.assets.provenance.v1', assets: []};
  const outputs = new Set();
  process.env.TMPDIR = process.env.RAYCHUI_TMP || '/Volumes/MySSD/80-Runtime/tmp';
  process.env.PLAYWRIGHT_BROWSERS_PATH ||= '/Volumes/MySSD/80-Runtime/dev-cache/playwright';
  const {chromium} = require(require.resolve('playwright', {paths: [__dirname, path.resolve(__dirname, '../../../tools/review-desk')]}));
  const browser = await chromium.launch({headless: true, args: ['--use-mock-keychain', '--allow-file-access-from-files']});
  try {
    const page = await browser.newPage({deviceScaleFactor: 2, reducedMotion: 'reduce'});
    await page.route(/^https?:/, (route) => route.abort());
    const cdp = await page.context().newCDPSession(page);
    await cdp.send('DOM.enable');
    await cdp.send('CSS.enable');
    for (const {html, out, w, h, frames = 1, kind = 'ui', brand_id} of jobs) {
      if (!['ui', 'terminal', 'clip', 'brand', 'paper', 'hand'].includes(kind) ||
          !Number.isInteger(frames) || frames < 1 || (frames > 1 && !out.includes('%03d'))) throw Error(`任务无效：${out}`);
      const html_sha256 = sha(fs.readFileSync(html));
      await page.setViewportSize({width: w, height: h});
      await page.goto(pathToFileURL(html).href);
      for (let i = 0; i < frames; i++) {
        const file = path.resolve(out.replace('%03d', String(i).padStart(3, '0')));
        const asset_path = path.relative(root, file).split(path.sep).join('/');
        if (outputs.has(file) || asset_path.startsWith('../') || !file.endsWith('.png')) throw Error(`重复或越界输出：${file}`);
        outputs.add(file);
        await page.evaluate(async (u) => {
          if (u !== null) await window.setU(u);
          await Promise.all([...document.images].map((img) => img.decode()));
          await document.fonts.ready;
          for (const animation of document.getAnimations()) {
            animation.pause();
            animation.currentTime = 0;
          }
        }, frames === 1 ? null : i / (frames - 1));
        const dom_audit = await audit(page, cdp);
        for (const img of dom_audit.brand_imgs) {
          const url = new URL(img.src);
          if (url.protocol === 'file:') img.sha256 = sha(fs.readFileSync(fileURLToPath(url)));
          else if (url.protocol === 'data:') img.sha256 = sha(Buffer.from(await (await fetch(url)).arrayBuffer()));
          else throw Error('品牌图仅支持本地文件和 data URL');
          delete img.src;
        }
        const png = await page.screenshot({omitBackground: true, caret: 'hide'});
        fs.mkdirSync(path.dirname(file), {recursive: true});
        fs.writeFileSync(file, png);
        manifest.assets.push({asset_path, sha256: sha(png), kind, maker: 'html-playwright',
          ...(brand_id ? {brand_id} : {}), html_sha256, width: w, height: h, dom_audit});
      }
    }
    fs.writeFileSync(path.join(root, 'assets.provenance.json'), JSON.stringify(manifest, null, 2) + '\n');
  } finally {
    await browser.close();
  }
}
main().catch((error) => { console.error(error); process.exitCode = 1; });
