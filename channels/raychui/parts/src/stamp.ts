// 印章：橡皮章盖出来的字（方章、椭圆章），墨色不匀、有缺口。字是烤进贴图的：
// 用贴图工序 `parts make stamp` 按新文字做一张，这里只管摆放。
import type {BaseFields, Element, PartKit} from "../../stage/src/contract/schema";

export default (k: PartKit) => ({
  name: "stamp",
  params: k.z.strictObject({src: k.assetPath}),
  expand: (p: {src: string}, base: BaseFields): Element => ({type: "image", src: p.src, ...base}),
});
