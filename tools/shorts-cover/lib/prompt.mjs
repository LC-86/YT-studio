
import fs from 'node:fs';
import path from 'node:path';
import { InputError } from './job.mjs';

const FIELDS = { HEAD_SIDE: 'headSide', ACTION: 'action', EXPRESSION: 'expression', SYMBOL: 'symbol' };

function expression(value, file) {
  if (!/^[A-Z]+$/.test(value)) return value;
  const row = JSON.parse(fs.readFileSync(file, 'utf8'))[value];
  if (!row) throw new InputError(`表情表里没有 ${value}：${file}`);
  return row;
}

export function buildPrompt(job) {
  const p = job.spec.prompt;
  if (!p) throw new InputError('参数文件缺 prompt（生图的 4 个空）');
  const tplFile = path.resolve(job.tplDir, job.tpl.prompt.template);
  const exprFile = path.resolve(job.tplDir, job.tpl.prompt.expressions);
  let text = fs.readFileSync(tplFile, 'utf8').replace(/\n$/, '');
  for (const [slot, key] of Object.entries(FIELDS)) {
    if (!text.includes(`{{${slot}}}`)) throw new InputError(`模板缺 ${slot}`);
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
