import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const script = fileURLToPath(new URL('../preview-check.mjs', import.meta.url));
const base = process.env.RAYCHUI_TMP || '/Volumes/MySSD/80-Runtime/tmp';

test('离线预览页能出双端截图，缺图、脚本错误、外联和溢出都会失败', t => {
  const dir = mkdtempSync(join(base, 'preview-check-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const file = join(dir, 'preview.html');
  const check = (...args) => spawnSync(process.execPath, [script, file, ...args], { encoding: 'utf8' });
  writeFileSync(join(dir, 'image.svg'), '<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12"/>');
  writeFileSync(file, '<!doctype html><img loading="lazy" src="image.svg">');
  const good = check(dir);
  assert.equal(good.status, 0, good.stderr);
  for (const name of ['desktop', 'mobile']) assert.ok(existsSync(join(dir, name + '.png')));

  writeFileSync(file, `<!doctype html><img src="missing.png"><div style="width:500px">wide</div>
    <script>console.error('console-test'); fetch('https://example.invalid/'); throw Error('page-test')</script>`);
  const bad = check();
  assert.equal(bad.status, 1);
  for (const reason of ['图片加载失败', 'console-test', 'page-test', '外部请求', '横向溢出']) {
    assert.ok(bad.stderr.includes(reason), bad.stderr);
  }
});
