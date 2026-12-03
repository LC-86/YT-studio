// 胶带：一条美纹纸胶带，压在贴片、便签的边角上。库里有 v11 的七种，也可以用贴图工序做的新胶带。
import type {BaseFields, Element, PartKit} from "../../stage/src/contract/schema";
import {LIBRARY_PREFIX, TAPE_COLORS} from "./library";

export type TapeParams = {color?: (typeof TAPE_COLORS)[number]; src?: string};

const oneOf = (p: TapeParams) => (p.color === undefined) !== (p.src === undefined);
const ONE_OF = "color（库里的胶带）和 src（自己做的胶带贴图）写且只写一个";

const tapeFields = (k: PartKit) => ({color: k.z.enum(TAPE_COLORS).optional(), src: k.assetPath.optional()});

/** 胶带部件的可替换项 */
export const tapeParams = (k: PartKit) => k.z.strictObject(tapeFields(k)).refine(oneOf, ONE_OF);

/** 别的部件里成串写的胶带：胶带的可替换项，加上位置、大小、角度、动画等共用字段 */
export const tapeSpec = (k: PartKit) => k.z.strictObject({...k.base, ...tapeFields(k)}).refine(oneOf, ONE_OF);

export const tapeImage = (p: TapeParams, base: BaseFields): Element => ({
  type: "image",
  src: p.src ?? `${LIBRARY_PREFIX}tape/${p.color}.png`,
  ...base,
});

/** 把成串写的胶带展开成图片 */
export const tapesFrom = (specs: Array<TapeParams & BaseFields>): Element[] =>
  specs.map(({color, src, ...base}) => tapeImage({color, src}, base));

export default (k: PartKit) => ({name: "tape", params: tapeParams(k), expand: tapeImage});
