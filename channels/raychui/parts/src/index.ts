// 纸面部件库：部件名 → 部件定义。底座（channels/raychui/stage）在校验数据时按这里展开部件元素。
// 部件文件不 import 任何运行时依赖，格式零件由底座注入（见 stage/src/contract/schema.ts 的 PartKit）。
import type {PartFactory} from "../../stage/src/contract/schema";
import liveSticker from "./live-sticker";
import patch from "./patch";
import stamp from "./stamp";
import stickyNote from "./sticky-note";
import tape from "./tape";

export const PART_FACTORIES: PartFactory[] = [tape, stamp, stickyNote, patch, liveSticker];
