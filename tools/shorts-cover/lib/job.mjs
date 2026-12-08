// 读一条 Shorts 的封面参数文件（<名字>.cover.json）和它指向的频道模板（template.json），
// 核对贴纸的校验值，拼出渲染页要的全部输入。出错一律抛 InputError（命令行按退出码 2 处理）。
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

export class InputError extends Error {}

const readJson = (p, what) => {
  if (!fs.existsSync(p)) throw new InputError(`${what}不存在：${p}`);
  try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch (e) { throw new InputError(`${what}不是合法 JSON：${p}（${e.message}）`); }
};

export const sha256 = (file) => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');

// 名字 = 参数文件名去掉 .cover.json，例如 s1-boss-asks-why
export function coverName(specPath) {
  const base = path.basename(specPath);
  if (!base.endsWith('.cover.json')) throw new InputError(`参数文件要以 .cover.json 结尾：${specPath}`);
  return base.slice(0, -'.cover.json'.length);
}

export function loadSpec(specPath) {
  const abs = path.resolve(specPath);
  const name = coverName(abs);
  const spec = readJson(abs, '参数文件');
  if (!spec.template) throw new InputError('参数文件缺 template（频道模板 template.json 的相对路径）');
  const tplPath = path.resolve(path.dirname(abs), spec.template);
  const tpl = readJson(tplPath, '频道模板');
  return { spec, specPath: abs, specDir: path.dirname(abs), name, tpl, tplPath, tplDir: path.dirname(tplPath) };
}

// 大字：1–2 行，整张只有一个 [红框]
export function checkLines(spec, tpl) {
  const lines = spec.lines;
  const max = tpl.headline.maxLines ?? 2;
  if (!Array.isArray(lines) || !lines.length || lines.length > max || !lines.every(l => typeof l === 'string' && l.trim()))
    throw new InputError(`lines 要写 1–${max} 行大字`);
  const badges = lines.join('\n').match(/\[[^\]]+\]/g) || [];
  if (badges.length !== 1) throw new InputError(`整张只能有一个 [红框]，现在有 ${badges.length} 个`);
  if (/[a-z]/.test(lines.join('').replace(/\[[^\]]*\]/g, m => m.toUpperCase()))) throw new InputError('大字要全大写');
}

// 校验清单：shasum -a 256 格式，路径相对大文件库
export function readManifest(file) {
  if (!fs.existsSync(file)) throw new InputError(`清单不存在：${file}`);
  const map = new Map();
  for (const line of fs.readFileSync(file, 'utf8').split('\n')) {
    const m = line.match(/^([0-9a-f]{64})\s+\*?(.+)$/);
    if (m) map.set(m[2].trim(), m[1]);
  }
  return map;
}

export function upsertManifest(file, rel, sum) {
  const lines = fs.existsSync(file) ? fs.readFileSync(file, 'utf8').split('\n').filter(l => l.trim()) : [];
  const out = []; let done = false;
  for (const l of lines) {
    const m = l.match(/^([0-9a-f]{64})\s+\*?(.+)$/);
    if (m && m[2].trim() === rel) { if (!done) out.push(`${sum}  ${rel}`); done = true; } else out.push(l);
  }
  if (!done) out.push(`${sum}  ${rel}`);
  fs.writeFileSync(file, out.join('\n') + '\n');
}

// 找贴纸：默认在大文件库 <zig.src>，先按参数文件旁的清单核对；--zig 给草稿图时跳过核对
export function resolveSticker(job, { mediaRoot, zigOverride }) {
  const z = job.spec.zig;
  if (!z || typeof z !== 'object') throw new InputError('参数文件缺 zig（小炸贴纸和摆放）');
  if (zigOverride) {
    const p = path.resolve(zigOverride);
    if (!fs.existsSync(p)) throw new InputError(`草稿贴纸不存在：${p}`);
    return { path: p, checked: false };
  }
  if (!z.src) throw new InputError('zig.src 没写（贴纸在大文件库里的相对路径）');
  if (!mediaRoot) throw new InputError('没设 RAYCHUI_MEDIA_ROOT（或 --media），找不到大文件库里的贴纸；画草稿时用 --zig 直接给图');
  const p = path.join(mediaRoot, z.src);
  if (!fs.existsSync(p)) throw new InputError(`贴纸不在大文件库：${p}`);
  if (!z.manifest) throw new InputError('zig.manifest 没写（登记贴纸的清单，相对参数文件）');
  const man = readManifest(path.resolve(job.specDir, z.manifest));
  const want = man.get(z.src);
  if (!want) throw new InputError(`清单里没有登记贴纸 ${z.src}`);
  if (sha256(p) !== want) throw new InputError(`贴纸和清单的校验值不符：${z.src}`);
  return { path: p, checked: true };
}

// 默认输出：大文件库里贴纸旁边的 <名字>.cover.png
export function defaultOut(job, mediaRoot) {
  if (!mediaRoot || !job.spec.zig?.src) return null;
  return path.join(mediaRoot, path.dirname(job.spec.zig.src), `${job.name}.cover.png`);
}

const dataUrl = (file, type) => `data:${type};base64,${fs.readFileSync(file).toString('base64')}`;

// 交给渲染页的输入：模板、参数、字体和贴纸都转成 data URL，渲染页不读本机文件
export function pageInput(job, stickerPath) {
  const font = path.resolve(job.tplDir, job.tpl.fonts.headline);
  if (!fs.existsSync(font)) throw new InputError(`字体不存在：${font}`);
  return { tpl: job.tpl, spec: job.spec, name: job.name, font: dataUrl(font, 'font/ttf'), sticker: dataUrl(stickerPath, 'image/png') };
}
