// 读取并检查一份本期数据目录（layout.json、route.json、words.json）。
import {existsSync, readFileSync} from "node:fs";
import path from "node:path";
import type {EpisodeData} from "../../src/contract/schema";
import {type DataFile, type Problem, framePath, listAssets, validateEpisode} from "../../src/contract/validate";
import {PAPER_PREFIX} from "../../src/theme";

/** 素材在磁盘上的位置："@paper/…" 在频道大文件库 paper/ 下（没设 RAYCHUI_MEDIA_ROOT 时为 null），其余相对本期素材根 */
export const assetFile = (asset: string, assetsDir: string): string | null => {
  if (!asset.startsWith(PAPER_PREFIX)) return path.join(assetsDir, asset);
  const root = process.env.RAYCHUI_MEDIA_ROOT;
  return root ? path.join(root, "paper", asset.slice(PAPER_PREFIX.length)) : null;
};

export const DATA_FILES: DataFile[] = ["layout.json", "route.json", "words.json"];

export type Loaded = {ok: true; raw: Record<string, unknown>; data: EpisodeData} | {ok: false; problems: Problem[]};

/** 读文件 → 结构与语义校验 →（给了素材根时）检查素材是否存在。 */
export const loadEpisode = (dataDir: string, assetsDir?: string): Loaded => {
  const problems: Problem[] = [];
  const raw: Record<string, unknown> = {};
  for (const name of DATA_FILES) {
    const file = path.join(dataDir, name);
    if (!existsSync(file)) {
      problems.push({file: name, path: "", message: `缺少文件 ${file}`});
      continue;
    }
    try {
      raw[name] = JSON.parse(readFileSync(file, "utf8"));
    } catch (err) {
      problems.push({file: name, path: "", message: `JSON 语法错误：${(err as Error).message}`});
    }
  }
  if (problems.length) return {ok: false, problems};

  const r = validateEpisode({layout: raw["layout.json"], route: raw["route.json"], words: raw["words.json"]});
  if (!r.ok) return r;

  if (assetsDir) {
    const seen = new Set<string>();
    for (const ref of listAssets(r.data)) {
      const key = `${ref.file}|${ref.path}|${ref.asset}`;
      if (seen.has(key)) continue;
      seen.add(key);
      const abs = assetFile(ref.asset, assetsDir);
      if (abs === null) problems.push({file: ref.file, path: ref.path, message: `部件库贴图 ${ref.asset} 要从频道大文件库读，需要环境变量 RAYCHUI_MEDIA_ROOT`});
      else if (!existsSync(abs)) problems.push({file: ref.file, path: ref.path, message: `素材不存在：${abs}`});
    }
    if (problems.length) return {ok: false, problems};
  }
  return {ok: true, raw: {layout: raw["layout.json"], route: raw["route.json"], words: raw["words.json"]}, data: r.data};
};

export {framePath};
