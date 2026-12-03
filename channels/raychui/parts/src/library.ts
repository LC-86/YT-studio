// 部件库自带的贴图：在频道大文件库 paper/ 下，数据里写成 "@paper/<库内路径>"。
// 清单在 ../library.json（Python 的 `parts media sync` 也读它）：首批全部取自 v11，与 v11 原图逐字节相同。
import library from "../library.json";

/** 库内路径（相对 $RAYCHUI_MEDIA_ROOT/paper）→ v11 素材里的原路径（相对 reference/v11/assets） */
export const LIBRARY: Record<string, string> = library.files;

/** 数据里指向部件库贴图的前缀 */
export const LIBRARY_PREFIX = library.prefix;

export const TAPE_COLORS = ["sage", "sage-flat", "sage-steep", "kraft", "kraft-steep", "cream", "cream-long"] as const;
export const STICKY_PAPERS = ["yellow", "kraft", "mint", "lined", "wide"] as const;

/** "@paper/tape/sage.png" → "paper/tape-sage.png"（v11 原路径），用于核对重渲 v11 */
export const LIBRARY_FROM_V11: Record<string, string> = Object.fromEntries(
  Object.entries(LIBRARY).map(([lib, v11]) => [`${LIBRARY_PREFIX}${lib}`, v11]),
);
