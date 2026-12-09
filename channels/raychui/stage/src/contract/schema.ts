// 本期数据的格式：画布布局（layout.json）、路线（route.json）、逐词时间表（words.json）。
// 书面说明见 docs/data-format.md。改这里时同步改说明。
import {z} from "zod";
import {PART_FACTORIES} from "../../../parts/src/index";

export const FORMAT_VERSION = 1;

// ---------- 基本量 ----------

const num = () => z.number().refine(Number.isFinite, "必须是有限数字");
/** 秒，相对成片开头 */
const time = () => num().refine((v) => v >= 0, "时间不能为负");
const ease = z.enum(["linear", "cubic"]);
/** 调色板名或 #RRGGBB / #RRGGBBAA / rgba(...) / transparent */
const color = z
  .string()
  .regex(/^(#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?|rgba?\([^)]*\)|transparent|[a-zA-Z]+)$/, "颜色写法应为调色板名、#RRGGBB 或 rgba(...)");
const percent = z.string().regex(/^-?\d+(\.\d+)?%$/, "百分比写法应为如 \"12.5%\"");
/** 素材相对路径（相对本期素材根），不允许跳出素材根 */
const assetPath = z
  .string()
  .min(1)
  .refine((p) => !p.startsWith("/") && !p.split("/").includes(".."), "素材路径必须是素材根下的相对路径");

// ---------- 动画轨道 ----------

const key = z.strictObject({t: num(), v: num(), ease: ease.optional()});

const keysTrack = z.strictObject({keys: z.array(key).min(1)});

const wave = z.strictObject({
  fn: z.enum(["sin", "cos"]),
  freq: num(),
  phase: num().optional(),
  amp: z.union([num(), keysTrack]),
  from: time(),
  to: time(),
});

/** 随时间变化的数。写法见说明「动画轨道」。 */
export const animated = z
  .strictObject({
    value: num().optional(),
    keys: z.array(key).min(1).optional(),
    over: z.strictObject({start: time(), end: time(), ease: ease.optional()}).optional(),
    spring: z
      .strictObject({start: time(), damping: num(), stiffness: num(), mass: num()})
      .optional(),
    from: num().optional(),
    to: num().optional(),
    steps: z.array(z.strictObject({t: time(), v: num()})).min(1).optional(),
    wave: wave.optional(),
  })
  .superRefine((a, ctx) => {
    const kinds = (["value", "keys", "spring", "steps"] as const).filter((k) => a[k] !== undefined);
    if (kinds.length !== 1) {
      ctx.addIssue({
        code: "custom",
        message: `动画轨道必须且只能有 value、keys、spring、steps 之一（现在是：${kinds.join("、") || "都没有"}）`,
      });
    }
    if (a.over && !a.keys) ctx.addIssue({code: "custom", path: ["over"], message: "over 只能和 keys 一起用"});
    if (a.spring && (a.from === undefined || a.to === undefined)) {
      ctx.addIssue({code: "custom", path: ["spring"], message: "spring 需要同时写 from 和 to"});
    }
    if (!a.spring && (a.from !== undefined || a.to !== undefined)) {
      ctx.addIssue({code: "custom", path: ["from"], message: "from/to 只能和 spring 一起用"});
    }
  });

export const track = z.union([num(), animated]);
const strTrack = z.union([z.string(), z.strictObject({steps: z.array(z.strictObject({t: time(), v: z.string()})).min(1)})]);
const imageSrc = z.union([assetPath, z.strictObject({steps: z.array(z.strictObject({t: time(), v: assetPath})).min(1)})]);

const pos = z.union([track, percent]);
const len = z.union([num(), percent]);
const size = z.union([num(), percent, z.enum(["auto", "fit-content"])]);

// ---------- 元素 ----------

const style = z.strictObject({
  display: z.enum(["block", "flex", "inline-block"]).optional(),
  flexDirection: z.enum(["row", "column"]).optional(),
  alignItems: z.enum(["flex-start", "flex-end", "center", "stretch", "baseline"]).optional(),
  justifyContent: z.enum(["flex-start", "flex-end", "center", "space-between"]).optional(),
  gap: num().optional(),
  marginTop: num().optional(),
  marginRight: num().optional(),
  marginBottom: num().optional(),
  marginLeft: num().optional(),
  paddingTop: num().optional(),
  paddingRight: num().optional(),
  paddingBottom: num().optional(),
  paddingLeft: num().optional(),
  lineHeight: num().optional(),
  textAlign: z.enum(["left", "center", "right"]).optional(),
  whiteSpace: z.enum(["normal", "nowrap", "pre-line"]).optional(),
  overflow: z.enum(["visible", "hidden"]).optional(),
  objectFit: z.enum(["fill", "contain", "cover"]).optional(),
  transformOrigin: z.string().optional(),
});

const window = z.strictObject({from: time().optional(), to: time().optional()});

const base = {
  id: z.string().optional(),
  position: z.enum(["absolute", "relative", "static"]).optional(),
  x: pos.optional(),
  y: pos.optional(),
  right: len.optional(),
  bottom: len.optional(),
  width: size.optional(),
  height: size.optional(),
  opacity: track.optional(),
  rotate: track.optional(),
  scale: track.optional(),
  translateX: track.optional(),
  translateY: track.optional(),
  wipe: track.optional(),
  background: strTrack.optional(),
  z: z.number().int().optional(),
  show: z.array(window).min(1).optional(),
  style: style.optional(),
};

const font = z.strictObject({
  family: z.enum(["marker", "hand", "caption"]),
  size: num(),
  weight: z.number().int().optional(),
  color: color.optional(),
  lineHeight: num().optional(),
  /** 单位 em */
  letterSpacing: num().optional(),
  stroke: z.strictObject({width: num(), color}).optional(),
});

const framesSrc = assetPath.refine((p) => /%0\d+d/.test(p), "序列帧路径要含帧号占位，如 clips/tv/f-%03d.png");

const run = z.union([z.string(), z.strictObject({text: z.string(), strike: num().optional()})]);

const strokePath = z.strictObject({
  d: z.string().min(1),
  stroke: color,
  strokeWidth: num(),
  fill: color.optional(),
  linecap: z.enum(["round", "butt", "square"]).optional(),
  linejoin: z.enum(["round", "miter", "bevel"]).optional(),
  opacity: track.optional(),
  /** 0–1：描线进度 */
  draw: track.optional(),
});

export type Element =
  | ({type: "image"; src: z.infer<typeof imageSrc>} & Base)
  | ({type: "text"; text: z.infer<typeof run> | Array<z.infer<typeof run>>; font: z.infer<typeof font>} & Base)
  | ({type: "group"; children?: Element[]} & Base)
  | ({type: "inkCard"; seed: number; jag?: number; strokeWidth?: number; heavy?: boolean; fill?: string; children?: Element[]} & Base)
  | ({type: "path"; viewBox?: string; paths: Array<z.infer<typeof strokePath>>} & Base)
  | ({type: "frames"; src: string; fps: number; count: number; clock: {start: number; end: number}} & Base)
  | ({type: "placeholder"; label: string; note?: string; color?: string; width: number; height: number} & Omit<Base, "width" | "height">)
  | ({type: "part"; part: string; params: Record<string, unknown>} & Base);

type Base = {
  [K in keyof typeof base]?: z.infer<(typeof base)[K]>;
};
/** 元素共用字段（id、位置、大小、动画、show、style） */
export type BaseFields = Base;

export const element: z.ZodType<Element> = z.lazy(() =>
  z.discriminatedUnion("type", [
    z.strictObject({type: z.literal("image"), src: imageSrc, ...base}),
    z.strictObject({type: z.literal("text"), text: z.union([run, z.array(run)]), font, ...base}),
    z.strictObject({type: z.literal("group"), children: z.array(element).optional(), ...base}),
    z.strictObject({
      type: z.literal("inkCard"),
      seed: z.number().int(),
      jag: num().optional(),
      strokeWidth: num().optional(),
      heavy: z.boolean().optional(),
      fill: color.optional(),
      children: z.array(element).optional(),
      ...base,
    }),
    z.strictObject({type: z.literal("path"), viewBox: z.string().optional(), paths: z.array(strokePath).min(1), ...base}),
    z.strictObject({
      type: z.literal("frames"),
      src: framesSrc,
      fps: num().refine((v) => v > 0, "fps 必须大于 0"),
      count: z.number().int().positive(),
      clock: z.strictObject({start: time(), end: time()}),
      ...base,
    }),
    z.strictObject({
      /** 占位块（预演用）：代替还没做的内容，写明这里将放什么 */
      type: z.literal("placeholder"),
      label: z.string().min(1),
      note: z.string().optional(),
      color: color.optional(),
      ...base,
      width: num(),
      height: num(),
    }),
    partElement,
  ]),
) as z.ZodType<Element>;

// ---------- 纸面部件（定义在 channels/raychui/parts/src/） ----------
// 部件元素 {"type": "part", "part": 部件名, "params": 可替换项, ...共用字段}。params 按该部件自己的格式校验；
// 校验通过后展开成上面这些基本元素（见 validate.ts 的 expandLayout），底座只画基本元素。

/** 写部件定义时可用的格式零件。部件文件只 import type，运行时由这里注入，避免部件库自带依赖。 */
export type PartKit = {
  z: typeof z;
  /** 元素共用字段的格式（可展开进参数对象，例如胶带的位置和角度） */
  base: typeof base;
  num: typeof num;
  time: typeof time;
  track: typeof track;
  color: typeof color;
  assetPath: typeof assetPath;
  /** 图片路径，或按时间切换的 {steps} */
  imageSrc: typeof imageSrc;
  /** 带帧号占位的序列帧路径 */
  framesSrc: typeof framesSrc;
  element: z.ZodType<Element>;
};

export type PartDef = {
  name: string;
  params: z.ZodType;
  /** 由校验过的参数和部件元素上的共用字段，展开成基本元素（可以含别的部件，会继续展开） */
  expand: (params: any, base: BaseFields) => Element;
};

export type PartFactory = (k: PartKit) => PartDef;

const kit: PartKit = {z, base, num, time, track, color, assetPath, imageSrc, framesSrc, element};

export const PARTS: Record<string, PartDef> = Object.fromEntries(
  PART_FACTORIES.map((f) => f(kit)).map((p) => [p.name, p]),
);

const partElement = z.discriminatedUnion(
  "part",
  Object.values(PARTS).map((p) => z.strictObject({type: z.literal("part"), part: z.literal(p.name), params: p.params, ...base})) as unknown as [
    z.ZodObject<{type: z.ZodLiteral<"part">; part: z.ZodLiteral<string>}>,
  ],
);

// ---------- 画布布局 layout.json ----------

const rect = z.strictObject({x: num(), y: num(), width: num(), height: num()});

export const layoutSchema = z.strictObject({
  version: z.literal(FORMAT_VERSION),
  canvas: z.strictObject({
    width: z.number().int().positive(),
    height: z.number().int().positive(),
    /** 画布外露出的底色 */
    color,
    /** 整张纸的贴图，铺在画布 (0,0) 处，大小同画布 */
    paper: z.strictObject({
      src: assetPath,
      /** 可省：按贴图原始像素平铺，每 width×height 重复一次（取贴图左上角这一块）；不写时整张拉伸铺满画布 */
      tile: z.strictObject({width: z.number().int().positive(), height: z.number().int().positive()}).optional(),
    }),
  }),
  decor: z
    .array(z.strictObject({id: z.string().min(1), z: z.number().int().optional(), elements: z.array(element)}))
    .default([]),
  stations: z
    .array(
      z.strictObject({
        id: z.string().min(1),
        title: z.string().optional(),
        region: rect,
        z: z.number().int().optional(),
        elements: z.array(element),
      }),
    )
    .min(1),
});

// ---------- 路线 route.json ----------

const posKey = z.strictObject({t: time(), x: num(), y: num(), ease: ease.optional()});

const zigSource = z.discriminatedUnion("kind", [
  z.strictObject({
    /** 整段序列帧（v11 的做法）：帧号 = round(t × fps)，actions 只作记录 */
    kind: z.literal("sequence"),
    src: assetPath.refine((p) => /%0\d+d/.test(p), "序列帧路径要含帧号占位，如 zig/frames/%05d.png"),
    fps: num().refine((v) => v > 0, "fps 必须大于 0"),
    count: z.number().int().positive(),
    sprite: z.strictObject({width: num(), height: num(), feetX: num(), feetY: num()}),
    items: z
      .record(
        z.string(),
        z.strictObject({
          src: assetPath,
          /** 手在精灵图里的位置（精灵像素） */
          anchor: z.strictObject({x: num(), y: num()}),
          /** 相对手的偏移（画布像素） */
          dx: num(),
          dy: num(),
          width: num(),
          rotate: num().optional(),
          transformOrigin: z.string().optional(),
        }),
      )
      .default({}),
  }),
  z.strictObject({
    /** 按 actions 从小炸动作库取用（channels/raychui/zig/）；行走速度由 path 决定 */
    kind: z.literal("library"),
    items: z
      .record(
        z.string(),
        z.strictObject({
          src: assetPath,
          /** 挂在哪只手上；省略时挂在做动作的手上（朝右 R，朝左 L） */
          hand: z.enum(["L", "R"]).optional(),
          /** 可省：写 "feet" 时不挂在手上，挂在他画出来的脚下那一点（站在里面的纸飞机）；dx dy 相对这一点 */
          anchor: z.literal("feet").optional(),
          /** 可省：画在小炸身后（默认画在身前） */
          behind: z.boolean().optional(),
          /** 相对手的偏移（画布像素，朝右时；朝左时左右镜像） */
          dx: num(),
          dy: num(),
          width: num(),
          rotate: num().optional(),
          transformOrigin: z.string().optional(),
        }),
      )
      .default({}),
  }),
]);

// ---------- 前景小炸 route.json 的 front ----------
// 画在画面坐标里（不随镜头动），压在画布之上、字幕之下；画面从动作库按 resolution 倍重画取用。

const frontKey = z.union([
  z.strictObject({
    t: time(),
    /** 脚底在画面上的位置（画面像素，按 front.frame 写） */
    x: num(),
    y: num(),
    /** 精灵的显示高度（画面像素，同 zig.height 的含义：整张精灵的高，不是人的身高） */
    height: num().refine((v) => v > 0, "height 必须大于 0"),
    ease: ease.optional(),
    /** 可省：从上一个关键帧到这一个的路上向上拱起的高度（画面像素），跳起来的弧线 */
    hop: num().optional(),
  }),
  z.strictObject({
    t: time(),
    /** 这一刻画布上的小炸在画面上的位置和大小（由镜头和 zig.path 算出），用来从全景里接过他 */
    from: z.literal("canvas"),
    ease: ease.optional(),
    hop: num().optional(),
  }),
]);

export const front = z.strictObject({
  /** 可省：关键帧按这个画面尺寸写；实际画面尺寸不同时按高度等比缩放、水平居中。不写时就是实际画面像素 */
  frame: z.strictObject({width: num().refine((v) => v > 0, "宽必须大于 0"), height: num().refine((v) => v > 0, "高必须大于 0")}).optional(),
  /** 可省：动作库按几倍重画（1–4，默认 2；动作库 README「画得更大」） */
  resolution: num().refine((v) => v >= 1 && v <= 4, "resolution 要在 1 到 4 之间").optional(),
  /** 表演：同 zig.actions，首尾相接。第一个动作开始时前景小炸出现、画布上的小炸同时消失，之后一直在 */
  actions: z
    .array(z.strictObject({action: z.string().min(1), facing: z.enum(["right", "left"]), start: time(), end: time()}))
    .min(1),
  keys: z.array(frontKey).min(1),
  /** 可省：结束语里身后的画布（全景）逐渐虚化。from–to 之间模糊半径从 0 升到 blur（画面像素，按 front.frame 写，即高斯标准差），之后保持 */
  backdrop: z
    .strictObject({blur: num().refine((v) => v > 0, "blur 必须大于 0"), from: time(), to: time()})
    .optional(),
  /** 可省：结束语按钮（Like / Share / Save / Subscribe）。画在画面坐标里，压在画布之上、前景小炸之下（手指盖住按钮）。
   *  from–to 之间淡入；每个按钮在 at 时刻“被点”：换成 on 图，缩一下再弹回（0.45 秒），burst（点击线）0.5 秒淡出。坐标按 front.frame 写 */
  buttons: z
    .strictObject({
      from: time(),
      to: time(),
      items: z
        .array(
          z.strictObject({
            id: z.string().min(1),
            off: assetPath,
            on: assetPath,
            x: num(),
            y: num(),
            width: num().refine((v) => v > 0, "width 必须大于 0"),
            height: num().refine((v) => v > 0, "height 必须大于 0"),
            at: time(),
            burst: z
              .strictObject({src: assetPath, x: num(), y: num(), width: num().refine((v) => v > 0), height: num().refine((v) => v > 0)})
              .optional(),
          }),
        )
        .min(1),
    })
    .optional(),
});

export const routeSchema = z.strictObject({
  version: z.literal(FORMAT_VERSION),
  /** 成片总长（秒） */
  duration: num().refine((v) => v > 0, "duration 必须大于 0"),
  /** 画面尺寸（像素），可省：不写时为频道默认 1280×720（theme.ts 的 VIDEO）。镜头 scale 1 = 画布 1 像素对画面 1 像素 */
  frame: z
    .strictObject({
      width: z.number().int("画面宽必须是整数").refine((v) => v > 0 && v % 2 === 0, "画面宽必须是正偶数"),
      height: z.number().int("画面高必须是整数").refine((v) => v > 0 && v % 2 === 0, "画面高必须是正偶数"),
    })
    .optional(),
  /** 字幕的大小和位置，可省（竖版 Shorts 用）：scale 是字幕像素量相对 720 高画面的倍数，不写时为 画面高 / 720；
   *  bottom 是胶带下沿离画面底边的距离（画面像素），不写时为 16 × scale；seamless 见下 */
  captions: z
    .strictObject({
      scale: num().refine((v) => v > 0, "scale 必须大于 0").optional(),
      bottom: num().refine((v) => v >= 0, "bottom 不能为负").optional(),
      /** 前一条的结束正好是后一条的开始时直接换，不淡出淡入（Shorts 把一句话分成几条短胶带时用） */
      seamless: z.boolean().optional(),
    })
    .optional(),
  camera: z.strictObject({
    keys: z.array(z.strictObject({t: time(), x: num(), y: num(), scale: num().refine((v) => v > 0, "scale 必须大于 0"), ease: ease.optional()})).min(1),
  }),
  zig: z.strictObject({
    /** 小炸在画布上的显示高度（画布像素） */
    height: num().refine((v) => v > 0, "height 必须大于 0"),
    /** 脚底在画布上的位置 */
    path: z.array(posKey).min(1),
    actions: z
      .array(
        z.strictObject({
          action: z.string().min(1),
          facing: z.enum(["right", "left"]),
          start: time(),
          end: time(),
        }),
      )
      .min(1),
    holds: z
      .array(
        z.strictObject({
          item: z.string().min(1),
          start: time(),
          end: time(),
          /** 可省（按动作库取用时）：在道具自己的 rotate 上再转这么多度，可为动画轨道（纸飞机随航线俯仰） */
          rotate: track.optional(),
          /** 可省（按动作库取用时）：拿起之前道具就放在纸上拿起时的位置，放下之后留在放下时的位置。
           *  只要一头时写 "before"（只在拿起之前留在纸上，放下后随之消失）或 "after"（只在放下之后留在纸上） */
          onPage: z.union([z.boolean(), z.enum(["before", "after"])]).optional(),
          /** 可省（和 onPage: true / "after" 一起用）：放下后留在纸上到这一刻（秒）为止，之后不再画（例如被别的东西换掉） */
          until: time().optional(),
          /** 可省（和 until 一起用）：留在纸上的最后这么多秒淡出（不透明度 1 → 0，到 until 正好看不见），不一帧消失 */
          fade: num().refine((v) => v > 0, "fade 必须大于 0").optional(),
          /** 可省（和 onPage: true / "before" 一起用）：拿起之前只从这一刻（秒）起留在纸上，之前不画（例如每程纸飞机起飞前才铺到脚下） */
          from: time().optional(),
          /** 可省（和 from 一起用）：从 from 起这么多秒淡入（不透明度 0 → 1），不一帧冒出来 */
          fadeIn: num().refine((v) => v > 0, "fadeIn 必须大于 0").optional(),
        }),
      )
      .default([]),
    source: zigSource,
  }),
  /** front 可省：前景小炸（片尾结束语）。见说明「前景小炸」 */
  front: front.optional(),
  /** end 可省：播到这一时刻收住（末尾 3 帧淡出），交“开头部分”时让旁白停在句末。at 可省：从这一时刻开始播（默认 0）。
   *  from 可省：从录音的第几秒开始取（要和 at 一起写；快轨剪短口播长停顿时把一条录音分几段接上） */
  audio: z
    .array(
      z
        .strictObject({src: assetPath, volume: num().optional(), end: time().optional(), at: time().optional(), from: time().optional()})
        .refine((a) => a.from === undefined || a.at !== undefined, {message: "写了 from（从录音第几秒取）也要写 at（成片里从几秒开始播）", path: ["from"]}),
    )
    .default([]),
  sfx: z.array(z.strictObject({src: assetPath, at: time(), volume: num()})).default([]),
});

// ---------- 逐词时间表 words.json ----------

const word = z.strictObject({text: z.string().min(1), start: time(), end: time()});

export const wordsSchema = z.strictObject({
  version: z.literal(FORMAT_VERSION),
  sentences: z.array(
    z.strictObject({
      /** 胶带出现与消失的时间 */
      start: time(),
      end: time(),
      /** 每行一个词数组；行即胶带上的换行 */
      lines: z.array(z.array(word).min(1)).min(1),
    }),
  ),
});

export type Track = z.infer<typeof track>;
export type Animated = z.infer<typeof animated>;
export type Layout = z.output<typeof layoutSchema>;
export type Route = z.output<typeof routeSchema>;
export type Words = z.output<typeof wordsSchema>;
export type EpisodeData = {layout: Layout; route: Route; words: Words};
export type Front = z.output<typeof front>;
export type FrontKey = z.output<typeof frontKey>;
