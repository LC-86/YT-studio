// 频道大文件库清单：格式同 `shasum -a 256` 的输出（校验值、两个空格、相对 RAYCHUI_MEDIA_ROOT 的路径），
// 见频道章程“存储与目录”。读大文件前先核对，不符就报错停下。
import {createHash} from "node:crypto";
import {createReadStream, existsSync} from "node:fs";
import {readFile} from "node:fs/promises";
import path from "node:path";

export type ManifestLine = {sha256: string; path: string};

export const STAGE_MANIFEST = path.resolve(import.meta.dirname, "../../media.sha256");
/** 纸面部件库的贴图清单（paper/ 下） */
export const PARTS_MANIFEST = path.resolve(import.meta.dirname, "../../../parts/media.sha256");
/** 音效库的清单（sfx/ 下） */
export const SFX_MANIFEST = path.resolve(import.meta.dirname, "../../../sfx/media.sha256");

export const mediaRoot = (): string => {
  const root = process.env.RAYCHUI_MEDIA_ROOT;
  if (!root) {
    throw new Error("缺少环境变量 RAYCHUI_MEDIA_ROOT（频道大文件库位置，见 channels/raychui/stage/README.md）");
  }
  return root;
};

export const sha256File = (file: string): Promise<string> =>
  new Promise((resolve, reject) => {
    const h = createHash("sha256");
    createReadStream(file)
      .on("data", (d) => h.update(d))
      .on("end", () => resolve(h.digest("hex")))
      .on("error", reject);
  });

export const readManifest = async (file: string): Promise<ManifestLine[]> =>
  (await readFile(file, "utf8"))
    .split("\n")
    .filter((l) => l.trim())
    .map((l) => {
      const m = /^([0-9a-f]{64}) [ *](.+)$/.exec(l);
      if (!m) throw new Error(`${file}：清单行格式不对：${l}`);
      return {sha256: m[1], path: m[2]};
    });

/**
 * 核对清单里路径以 prefixes 之一开头的文件（不给 prefixes 则全部）。
 * 返回问题列表；空列表表示一致。
 */
export const verifyManifest = async (file: string, prefixes?: string[], root = mediaRoot()): Promise<string[]> => {
  const lines = (await readManifest(file)).filter((l) => !prefixes || prefixes.some((p) => l.path.startsWith(p)));
  if (lines.length === 0) return [`${file} 里没有 ${prefixes?.join("、")} 下的文件`];
  const problems: string[] = [];
  const queue = [...lines];
  const worker = async () => {
    for (let l = queue.shift(); l; l = queue.shift()) {
      const abs = path.join(root, l.path);
      if (!existsSync(abs)) problems.push(`缺文件：${abs}`);
      else if ((await sha256File(abs)) !== l.sha256) problems.push(`校验值不符：${abs}`);
    }
  };
  await Promise.all(Array.from({length: 8}, worker));
  return problems.sort();
};

/** 渲染前核对：素材根若在大文件库里，就按清单核对其中引用到的那批；底座自带素材、部件库贴图和音效库总是核对。 */
export const verifyForRender = async (assetsDir: string, extraManifest?: string): Promise<string[]> => {
  const root = mediaRoot();
  const prefixes = ["stage/"];
  const rel = path.relative(root, assetsDir);
  const inLibrary = !rel.startsWith("..") && !path.isAbsolute(rel);
  const stageLines = await readManifest(STAGE_MANIFEST);
  if (inLibrary && stageLines.some((l) => l.path.startsWith(`${rel}/`))) prefixes.push(`${rel}/`);
  const problems = await verifyManifest(STAGE_MANIFEST, prefixes, root);
  problems.push(...(await verifyManifest(PARTS_MANIFEST, ["paper/"], root)));
  problems.push(...(await verifyManifest(SFX_MANIFEST, ["sfx/"], root)));
  if (extraManifest) problems.push(...(await verifyManifest(extraManifest, undefined, root)));
  return problems;
};
