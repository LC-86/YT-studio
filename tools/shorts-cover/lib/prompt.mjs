// 从频道的封面生图提示词模板拼出一条的完整提示词：模板「## 提示词」下的 text 代码块原样照抄，只填 4 个空。
import fs from 'node:fs';
import path from 'node:path';
import { InputError } from './job.mjs';

const FIELDS = { HEAD_SIDE: 'headSide', ACTION: 'action', EXPRESSION: 'expression', SYMBOL: 'symbol' };

function codeBlock(md, file) {
  const at = md.indexOf('## 提示词');
  const m = at >= 0 && md.slice(at).match(/```text\n([\s\S]*?)\n```/);
  if (!m) throw new InputError(`模板里找不到「## 提示词」下的 text 代码块：${file}`);
  return m[1];
}

// 表情写一个大写词（SHOCKED、SMUG…）时，从长视频缩略图模板的「表情」表里取整行英文
function expression(value, file) {
  if (!/^[A-Z]+$/.test(value)) return value;
  const md = fs.readFileSync(file, 'utf8');
  const row = md.split('\n').find(l => l.includes(`| ${value}:`));
  if (!row) throw new InputError(`表情表里没有 ${value}：${file}`);
  return row.split('|').map(s => s.trim()).find(s => s.startsWith(`${value}:`));
}

export function buildPrompt(job) {
  const p = job.spec.prompt;
  if (!p) throw new InputError('参数文件缺 prompt（生图的 4 个空）');
  const tplFile = path.resolve(job.tplDir, job.tpl.prompt.template);
  const exprFile = path.resolve(job.tplDir, job.tpl.prompt.expressions);
  let text = codeBlock(fs.readFileSync(tplFile, 'utf8'), tplFile);
  for (const [slot, key] of Object.entries(FIELDS)) {
    let v = p[key];
    if (typeof v !== 'string' || !v.trim()) throw new InputError(`prompt.${key} 没写（填 {{${slot}}}）`);
    if (key === 'headSide' && !['left', 'right'].includes(v)) throw new InputError('prompt.headSide 只能是 left 或 right');
    if (key === 'expression') v = expression(v.trim(), exprFile);
    text = text.split(`{{${slot}}}`).join(v.trim());
  }
  const left = text.match(/\{\{[A-Z_]+\}\}/);
  if (left) throw new InputError(`模板里还有没填的空：${left[0]}`);
  return text + '\n';
}

export function referenceImage(job) {
  return path.resolve(job.tplDir, job.tpl.prompt.reference);
}
