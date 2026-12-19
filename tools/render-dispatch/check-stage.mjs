// 通过 node --input-type=module 的 stdin 在实际 stage 下执行，不能从调度器或上层仓库借包。
import {accessSync, constants, realpathSync, statSync} from 'node:fs';
import {resolve, sep} from 'node:path';
import {fileURLToPath} from 'node:url';

const problems = {};
for (const name of ['tsx', 'remotion', '@remotion/bundler', '@remotion/renderer', 'react', 'react-dom', 'zod']) {
  const dir = resolve('node_modules', name);
  try {
    const entry = realpathSync(fileURLToPath(import.meta.resolve(name)));
    if (!entry.startsWith(realpathSync(dir) + sep) || !statSync(entry).isFile()) throw Error('包入口不在本底座内');
    accessSync(entry, constants.R_OK);
    if (name === 'tsx') await import(name);
  } catch (error) {
    problems[dir] = error.message;
  }
}

const executable = (file) => {
  try {
    if (!statSync(file).isFile()) throw Error('不是普通文件');
    accessSync(file, constants.X_OK);
  } catch (error) {
    problems[resolve(file)] = `浏览器不可执行：${error.message}`;
  }
};
const browser = process.env.REMOTION_BROWSER_EXECUTABLE?.trim();
const raf = process.env.RAYCHUI_RAF_BROWSER;
const software = process.env.RAYCHUI_RENDER_CHROME_MODE === 'chrome-for-testing';
if (browser) executable(browser);
if (raf) executable(raf);
if (software && !process.env.VITEST) {
  problems.RAYCHUI_RENDER_CHROME_MODE = '正式渲染不传 --allow-software-chrome，请使用 headless-shell';
} else if ((software || !browser) && !raf && !Object.keys(problems).length) {
  try {
    // 与 raf-probe.ts 相同的 Remotion 本地解析器。公开 ensureBrowser 即使缓存命中也调用下载回调；
    // 这里要求只读：命中默认版本直接返回，未命中在下载前中止。
    const {RenderInternals} = await import('@remotion/renderer');
    const found = await RenderInternals.internalEnsureBrowser({
      chromeMode: software ? 'chrome-for-testing' : 'headless-shell',
      browserExecutable: null, preferRequestedVersion: false,
      onBrowserDownload: () => { throw Error('未找到 Remotion 本地浏览器缓存'); },
    });
    executable(found.path);
  } catch (error) {
    problems.REMOTION_BROWSER_EXECUTABLE = error.message;
  }
}
console.log(JSON.stringify(problems));
