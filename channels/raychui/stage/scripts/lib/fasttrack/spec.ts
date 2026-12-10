// 快轨模板数据（spec.json）的格式。只开放文字、图片、数字和时刻；宽高、字号、位置不开放（多写就报错）。
// 时刻写法同锚点编译器：`段号:词±秒`、`@事件名`、`@事件名.end`、`=秒`，或直接写秒数（docs/source-format.md）。
import {z} from "zod";

const T = z.union([z.string(), z.number()]);
const text = z.string().min(1);

/** 示意界面（模板 5）的内容块：交给出图工序画成网页示意，再装浏览器框、印成双色印 */
export const mockupSchema = z.strictObject({
  brand: text,
  kicker: text,
  headline: z.array(text).min(1).max(2),
  /** 地址栏写什么；不写是 example.com（带锁）。写了就照写、不带锁（比如 localhost:3000） */
  url: text.optional(),
  /** 手机小屏：label 换掉 INCOMING CALL，buttons: false 去掉接听按钮 */
  phone: z.strictObject({time: text, line: text, label: text.optional(), buttons: z.boolean().optional()}),
  features: z.array(text).length(3),
  pricing: z.literal(3),
  /** 换名的版本：只换品牌名，其余照抄 */
  renames: z.array(text).max(4).optional(),
});

/** 本期道具图：从现成的图里裁一块（不真实复测，都是示意） */
export const imageSchema = z.union([
  z.strictObject({src: text, crop: z.tuple([z.number(), z.number(), z.number(), z.number()])}),
  /** 设计风格小样（示意）：出图工序按预设画一张小网页 */
  z.strictObject({swatch: z.enum(["neon-gradient", "cream-italic", "brutalist", "studio"]), text}),
]);

const note = z.strictObject({target: z.enum(["headline", "phone", "cards", "pricing"]), at: T});

export const hookSchema = z.strictObject({
  title: text,
  highlight: text.optional(),
  hero: z.strictObject({mockup: text, revealAt: T}),
  slip: z.strictObject({title: text, lines: z.array(text).min(1).max(3), linesAt: z.array(T).min(1).max(2), phoneIcon: z.boolean().optional()}),
  key: z.strictObject({text, at: T}),
  notes: z.array(note).max(4).optional(),
  grow: T.optional(),
  swap: z
    .strictObject({
      names: z.array(text).length(3),
      at: T,
      strikes: z.array(z.strictObject({index: z.number().int().min(0).max(2), at: T})).max(2),
      flip: z.strictObject({to: text, at: T}),
    })
    .optional(),
  mark: z.strictObject({at: T}).optional(),
  twist: z.strictObject({text, at: T, shrinkAt: T}).optional(),
  question: z.strictObject({text, highlight: text.optional(), at: T, highlightAt: T.optional()}).optional(),
  tabs: z.strictObject({labels: z.array(text).min(3).max(5), at: T}).optional(),
});

export const scoreboardSchema = z.strictObject({
  title: text,
  evidence: z.enum(["REPORTED", "ILLUSTRATION"]),
  at: T,
  /** 每张选手卡都要有画，不许空卡：mockup 贴上一站主角的小样（V15：沿用上一站的东西），或 image 贴 images 里的一张图；二选一 */
  contestants: z
    .array(
      z
        .strictObject({name: text, value: text, at: T, mockup: text.optional(), image: text.optional()})
        .refine((p) => Boolean(p.mockup) !== Boolean(p.image), {
          message: "记分板选手卡不许空卡：mockup（示意网页）和 image（images 里的图）写且只写一个",
        }),
    )
    .length(2),
  vsAt: T,
  bar: z
    .strictObject({
      unit: text,
      max: z.number().positive(),
      ticks: z.array(z.number()).min(2).max(8),
      values: z.array(z.strictObject({who: z.number().int().min(0).max(1), value: z.number().nonnegative(), at: T})).min(1).max(2),
    })
    .optional(),
});

export const quoteSchema = z.strictObject({
  variant: z.literal("number"),
  /** 出处类型：个人渠道（X、博客、播客、采访）要配头像（A03 V16）；书、新闻、文档、历史不用 */
  source_kind: z.enum(["personal", "book", "news", "doc", "history"]),
  avatar: text.optional(),
  title: text,
  number: text,
  attribution: text,
  at: T,
  attributionAt: T,
  numberAt: T,
  /** 数字下的波浪线，可不写 */
  waveAt: T.optional(),
}).refine((q) => q.source_kind !== "personal" || q.avatar, {
  message: "出处是个人渠道（source_kind personal）要配头像：写 avatar（images 里的图名）",
  path: ["avatar"],
});

export const verdictSchema = z.strictObject({question: text, highlight: text.optional(), at: T, highlightAt: T.optional()});

export const stepsSchema = z.strictObject({
  variant: z.literal("timeline"),
  chapter: z.strictObject({no: z.number().int().positive(), title: text, at: T, titleAt: T}).optional(),
  label: z.strictObject({text, at: T}),
  rulerAt: T,
  steps: z
    .array(
      z.strictObject({
        tick: text,
        label: text,
        image: text,
        at: T,
        labelAt: T,
        enter: z.enum(["pop", "slide", "flip"]),
      }),
    )
    .length(3),
  ring: z.strictObject({at: T}).optional(),
  revisit: z.strictObject({index: z.number().int().min(0).max(2), growAt: T, strikeAt: T, shrinkAt: T}).optional(),
  next: z
    .strictObject({
      arrowAt: T,
      stack: z.strictObject({text, at: T}),
      /** focusAt：问到这组新卡时，新卡移到内容区中间放大，前面的旧内容缩小退到右边（A03 V13：问到什么就看什么） */
      fan: z.strictObject({images: z.array(text).length(5), at: T, focusAt: T.optional()}),
    })
    .optional(),
  quote: quoteSchema.optional(),
  ask: verdictSchema.optional(),
});

// links：站点表「接上一站的什么」（结构 9、A03 V15）；第一站和章节页签站可以不写，其余必写
const station = z.discriminatedUnion("template", [
  z.strictObject({id: z.string().regex(/^[A-Za-z][\w-]*$/), template: z.literal("hook"), links: text.optional(), data: hookSchema}),
  z.strictObject({id: z.string().regex(/^[A-Za-z][\w-]*$/), template: z.literal("scoreboard"), links: text.optional(), data: scoreboardSchema}),
  z.strictObject({id: z.string().regex(/^[A-Za-z][\w-]*$/), template: z.literal("steps"), links: text.optional(), data: stepsSchema}),
]);

export const specSchema = z.strictObject({
  version: z.literal(1),
  name: z.string().regex(/^[a-z0-9-]+$/),
  /** 配音稿和逐词时间表（相对本文件） */
  script: text,
  words: text,
  /** 截取全片时间轴上的这一段（样片用）；整期写 0 到片长 */
  window: z.strictObject({from: z.literal(0), to: z.number().positive()}),
  /** 旁白整轨，相对素材根 */
  audio: z.strictObject({src: text}).optional(),
  /** 口播停顿：超过 max 秒的压到 keep 秒（剪掉中间，两头各留一半），逐词时间和录音一起前移。默认 NARRATION_PAUSE；只有停顿里专门排了换站之类时才放宽 */
  pauses: z.strictObject({max: z.number().min(0.3).max(10), keep: z.number().min(0.2).max(2)}).refine((p) => p.keep < p.max, {message: "keep 要小于 max"}).optional(),
  /** 本期道具和纸张贴图放在素材根下的哪个目录 */
  props: z.string().regex(/^[\w./-]+$/),
  mockups: z.record(z.string(), mockupSchema).optional(),
  images: z.record(z.string(), imageSchema).optional(),
  stations: z.array(station).min(1),
  /** 换站：镜头横移到哪一站、何时起步。时长由生成器按限速算，小炸同时同向走 */
  moves: z.array(z.strictObject({id: z.string().regex(/^[A-Za-z][\w-]*$/), to: text, start: T})),
  /** 小炸的表演（不写 walk：换站和开场入画的 walk 由生成器排） */
  zig: z.array(z.strictObject({action: text, facing: z.enum(["left", "right"]), at: T})).min(1),
  sfx: z.array(z.strictObject({at: T, src: text, db: z.number().min(-30).max(-10)})),
  /** 片中订阅句的角落贴纸（结构 5）：贴纸弹出到收起；≤ 8 秒，要在停住时，小炸先 point 一下引出 */
  subscribe: z.strictObject({at: T, until: T}).optional(),
});

export type Spec = z.infer<typeof specSchema>;
export type HookData = z.infer<typeof hookSchema>;
export type ScoreboardData = z.infer<typeof scoreboardSchema>;
export type StepsData = z.infer<typeof stepsSchema>;
export type Mockup = z.infer<typeof mockupSchema>;
