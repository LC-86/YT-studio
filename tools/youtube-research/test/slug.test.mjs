// 只测对外表现：命令行 `research.mjs slug "<搜索词>"` 打印的文件名主干。不联网、不开浏览器。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const script = fileURLToPath(new URL('../research.mjs', import.meta.url));
const slugOf = (q) => execFileSync('node', [script, 'slug', q], { encoding: 'utf8' }).trim();

test('两个不同的纯中文搜索词得到不同、非空的文件名', () => {
  const a = slugOf('提示词工程');
  const b = slugOf('智能体入门');
  assert.ok(a && b, '文件名不能为空');
  assert.notEqual(a, b);
  assert.notEqual(a, 'serp-');
});

test('英文搜索词的文件名保持原样', () => {
  assert.equal(slugOf('Claude Code tutorial'), 'claude-code-tutorial');
});

test('同一个中文词每次得到同一个文件名', () => {
  assert.equal(slugOf('提示词工程'), slugOf('提示词工程'));
});
