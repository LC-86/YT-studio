// 底座用到的大文件：清单 media.sha256（格式同 `shasum -a 256`，路径相对 RAYCHUI_MEDIA_ROOT）。
//
//   npm run media -- verify          核对大文件库与清单
//   npm run media -- sync            从 v11 工程（只读）重新生成清单里的全部文件，再核对
//
// 来源目录默认是主检出里的 v11 参考案例，可用环境变量 V11_SAMPLE_DIR 覆盖。
// 生成规则（库内路径 ← 来源路径）：
//   reference/v11/ray-artifacts-oneshot-opening-v11.mp4 ← <来源>/ray-artifacts-oneshot-opening-v11.mp4
//   reference/v11/assets/<x>                            ← <来源>/ray-remotion-oneshot/public/<x>（v11 public 的完整副本）
//   reference/v11/code/<x>                              ← <来源>/ray-remotion-oneshot/<x>（v11 源码：src/、package.json 等）
//   stage/fonts/<x>                                     ← <来源>/ray-remotion-oneshot/public/fonts/<x>
//   stage/caption/cream-tape-fill.png                   ← <来源>/ray-remotion-oneshot/public/paper/caption-cream-tape-fill.png
import {copyFileSync, existsSync, mkdirSync} from "node:fs";
import path from "node:path";
import {STAGE_MANIFEST, mediaRoot, readManifest, sha256File, verifyManifest} from "./lib/media";

const V11 = process.env.V11_SAMPLE_DIR ?? "/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/lab-notes-oneshot";
const PUB = path.join(V11, "ray-remotion-oneshot/public");

const sourceOf = (rel: string): string => {
  if (rel === "reference/v11/ray-artifacts-oneshot-opening-v11.mp4") return path.join(V11, "ray-artifacts-oneshot-opening-v11.mp4");
  if (rel.startsWith("reference/v11/assets/")) return path.join(PUB, rel.slice("reference/v11/assets/".length));
  if (rel.startsWith("reference/v11/code/")) return path.join(V11, "ray-remotion-oneshot", rel.slice("reference/v11/code/".length));
  if (rel.startsWith("stage/fonts/")) return path.join(PUB, "fonts", rel.slice("stage/fonts/".length));
  if (rel === "stage/caption/cream-tape-fill.png") return path.join(PUB, "paper/caption-cream-tape-fill.png");
  throw new Error(`不知道 ${rel} 从哪里生成`);
};

const sync = async () => {
  const root = mediaRoot();
  const lines = await readManifest(STAGE_MANIFEST);
  for (const l of lines) {
    const from = sourceOf(l.path);
    if (!existsSync(from)) throw new Error(`来源不存在：${from}`);
    if ((await sha256File(from)) !== l.sha256) throw new Error(`来源与清单不符（来源被改过？）：${from}`);
    const to = path.join(root, l.path);
    if (existsSync(to) && (await sha256File(to)) === l.sha256) continue;
    mkdirSync(path.dirname(to), {recursive: true});
    copyFileSync(from, to);
  }
};

const main = async () => {
  const cmd = process.argv[2];
  if (cmd === "sync") await sync();
  else if (cmd !== "verify") {
    console.error("用法：npm run media -- verify|sync");
    process.exit(2);
  }
  const problems = await verifyManifest(STAGE_MANIFEST);
  if (problems.length) {
    console.error(`大文件库与清单不符：\n${problems.join("\n")}`);
    process.exit(1);
  }
  console.log(`${path.relative(process.cwd(), STAGE_MANIFEST)}：${(await readManifest(STAGE_MANIFEST)).length} 个文件与大文件库一致`);
};

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
