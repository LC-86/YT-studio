// 场景模板（A04 快轨制作卡第 1 节）：每种模板把一份数据摆成一站的纸面。
// 版式、尺寸、动效方式都写死在这里；数据只给文字、图片、数字和时刻。
// 坐标是停住时的画面像素（内容区 x 30–1500、y 30–735，小炸在右边）。每个顶层元素都写明宽高，检查用。
//
// 统计口径（和 check look --pacing 一致）：每个元素的第一次动画算一个画面事件。
// 所以“已有元素的变化”（长大、缩小变淡）都套一层只管这件事的外框，子元素不另起动画。
import type {HookData, Mockup, ScoreboardData, StepsData} from "./spec";
import {SIZE, CONTENT, textWidth} from "./sizes";
import {
  type El,
  type Kit,
  draw,
  grow,
  highlight,
  ink,
  keys,
  paper,
  pop,
  roughBox,
  roughEllipse,
  roughLoop,
  show,
  slide,
  text,
  wipe,
} from "./kit";

export type Ctx = {kit: Kit; t: (field: string, v: string | number) => number; mockups: Record<string, Mockup>; images: Record<string, Record<string, unknown>>; first: boolean};

/** 本期道具图：按要摆的宽高裁好（居中裁成同样的宽高比） */
const image = (c: Ctx, field: string, name: string, w: number, h: number, extra: Record<string, unknown> = {}): string => {
  const im = c.images[name] ?? c.kit.fail(field, `没有叫 "${name}" 的图（写在 images 里）`);
  return c.kit.prop(`img-${name}-${Math.round(w)}x${Math.round(h)}`, {kind: "image", ...im, width: Math.round(w), height: Math.round(h), ...extra});
};
export type Built = {elements: El[]; entrance?: {start: number; end: number; fromX: number}};

// ---------------------------------------------------------------- 示意界面（模板 5）的版面
// 出图工序按同一份格子画网页（channels/raychui/fasttrack/tools/make_props.py 的 MOCKUP），这里只需要各块的位置来画批注框。
export const MOCKUP = {
  content: {width: 780, height: 456},
  bar: 34,
  edge: 36, // 撕边印纸四周多出的像素
  blocks: {
    headline: {x: 18, y: 58, width: 470, height: 128},
    phone: {x: 512, y: 50, width: 228, height: 196},
    cards: {x: 18, y: 258, width: 744, height: 82},
    pricing: {x: 18, y: 346, width: 744, height: 96},
    brand: {x: 18, y: 6, width: 190, height: 34},
  },
} as const;

const heroBox = () => {
  const printW = MOCKUP.content.width + MOCKUP.edge * 2;
  const printH = MOCKUP.content.height + MOCKUP.bar + MOCKUP.edge * 2;
  const kraftW = Math.round(printW * (1 + SIZE.kraftPad));
  const kraftH = Math.round(printH * (1 + SIZE.kraftPad));
  return {printW, printH, kraftW, kraftH};
};

// ---------------------------------------------------------------- 模板 1 冷开场钩子卡
/** 开头 3 秒固定顺序（T1，照第二期样片认可的做法）：大标题 → 牛皮垫纸和主角 → 需求纸 → 荧光笔 → 小炸走进来 */
// 第 0 帧：空白示意网页（连牛皮垫纸）居中当主焦点，大标题（字高 108）压在它上沿、和它左边对齐（A03 V01「主图居中、标题压在主图左上角」）；
// 0.30 秒标题移到左上缩到 84，1.10 需求纸滑入，1.55 荧光笔，1.68 小炸从右边走进来。
export const HOOK_OPEN = {title: 0.3, slip: 1.1, highlight: 1.55, zigWalk: 1.68, zigStand: 2.64, zigFromX: 2150} as const;

/** 主角位（牛皮垫纸左上角，画面像素）：停住时主角中心约在 (1000, 434)，落在画面中间一圈 */
const HERO_SLOT = {x: 548, y: 136} as const;

export const hook = (d: HookData, c: Ctx): Built => {
  const {kit} = c;
  const els: El[] = [];
  const mock = c.mockups[d.hero.mockup] ?? kit.fail("hero.mockup", `没有叫 "${d.hero.mockup}" 的示意界面（写在 mockups 里）`);
  const words = d.title.trim().split(/\s+/);
  if (words.length > SIZE.title.maxWords) kit.fail("title", `大标题最多 ${SIZE.title.maxWords} 个词，现在 ${words.length} 个`);
  const titleW = 960;
  kit.fit("title", d.title, "marker", SIZE.title.font, titleW);
  kit.size("H-title", "title", textWidth(d.title, "marker", SIZE.title.font), SIZE.title.font * 1.1, SIZE.title.font);

  // 大标题：第 0 帧只摆它（居中、字高 108、完整可读，A03 V01 不堆也不空）；0.30 秒起移到左上、缩到 84，给主角让位
  const k0 = SIZE.title.openFont / SIZE.title.font;
  kit.fit("title", d.title, "marker", SIZE.title.openFont, CONTENT.right - CONTENT.left - 40);
  const tx = 50;
  const ty = 40;
  // 第 0 帧标题压在主角网页上沿：左边和牛皮垫纸左边对齐往外 40，字的下半截压住网页顶栏
  const cx = HERO_SLOT.x - 40 - tx;
  const cy = HERO_SLOT.y - 86 - ty;
  const o = HOOK_OPEN;
  const titleKids: El[] = [];
  if (d.highlight) {
    const i = d.title.indexOf(d.highlight);
    if (i < 0) kit.fail("highlight", `"${d.highlight}" 不在大标题里`);
    const before = textWidth(d.title.slice(0, i), "marker", SIZE.title.font);
    const hw = textWidth(d.highlight, "marker", SIZE.title.font);
    titleKids.push({...highlight({x: before - 8, y: 30, w: hw + 16, h: 62, at: o.highlight}), ...show(o.highlight)});
  }
  titleKids.push(text(kit, "title", d.title, {x: 0, y: 0, family: "marker", size: SIZE.title.font}));
  const mv = o.title;
  // 标题排在主角后面画：第 0 帧压在网页上沿（后面的问题纸条再盖住它）
  const titleEl: El = {
    type: "group",
    id: "H-title",
    x: tx,
    y: ty,
    width: titleW,
    height: 100,
    style: {transformOrigin: "0% 0%"},
    translateX: keys([mv, cx], [mv + 0.45, 0, "cubic"]),
    translateY: keys([mv, cy], [mv + 0.36, -5, "cubic"], [mv + 0.45, 0, "cubic"]),
    scale: keys([mv, k0], [mv + 0.45, 1, "cubic"]),
    children: titleKids,
  };

  // 主角：牛皮垫纸 + 撕边印纸上的示意网页（浏览器框、地址 example.com、Illustration 角标）
  const hb = heroBox();
  const kx = HERO_SLOT.x;
  const ky = HERO_SLOT.y;
  const px = (hb.kraftW - hb.printW) / 2;
  const py = (hb.kraftH - hb.printH) / 2;
  const page = {x: px + MOCKUP.edge, y: py + MOCKUP.edge + MOCKUP.bar}; // 网页内容左上角（相对牛皮纸）
  kit.size("H-hero", "hero", MOCKUP.content.width, MOCKUP.content.height + MOCKUP.bar);
  const reveal = c.t("hero.revealAt", d.hero.revealAt);
  const blank = kit.prop(`mockup-${d.hero.mockup}-blank`, {kind: "mockup", mockup: mock, brand: mock.brand, blank: true, print: "ink"});
  const full = kit.prop(`mockup-${d.hero.mockup}`, {kind: "mockup", mockup: mock, brand: mock.brand, print: "ink"});
  const kraft: El = {...paper(kit, {id: "H-kraft", paper: "kraft", x: 0, y: 0, w: hb.kraftW, h: hb.kraftH, seed: 11, tapes: 0, label: "Illustration"})};
  const heroKids: El[] = [
    {type: "image", id: "H-page", x: px, y: py, width: hb.printW, height: hb.printH, src: {steps: [{t: 0, v: blank}, {t: reveal, v: full}]}},
    // 两条胶带随标题移位一起拍上（0.30 秒）；第 0 帧只有垫纸、印纸和标题（A03 V01 不堆：≤ 4 件）
    {type: "group", id: "H-hero-tapes", x: 0, y: 0, width: hb.kraftW, height: hb.kraftH, z: 4, ...show(o.title), ...pop(o.title, 1.15), children: [
      {type: "part", part: "tape", x: px + 40, y: py - 12, width: 130, rotate: -18, params: {color: kit.tapeColor()}},
      {type: "part", part: "tape", x: px + hb.printW - 170, y: py - 10, width: 130, rotate: 15, params: {color: kit.tapeColor()}},
    ]},
  ];
  const flipAt = d.swap ? c.t("swap.flip.at", d.swap.flip.at) : undefined;
  if (d.swap) {
    const b = MOCKUP.blocks.brand;
    const frames = `mockup-${d.hero.mockup}-flip`;
    kit.prop(frames, {kind: "flip", mockup: mock, from: mock.brand, to: d.swap.flip.to, frames: 8});
    heroKids.push({
      type: "frames",
      id: "H-nameplate",
      x: page.x + b.x,
      y: page.y + b.y,
      width: b.width,
      height: b.height,
      src: `${kit.propsDir}/${frames}/f-%02d.png`,
      fps: 20,
      count: 8,
      clock: {start: flipAt, end: flipAt! + 0.4},
      ...show(flipAt!),
    });
  }
  (d.notes ?? []).forEach((n, i) => {
    const b = MOCKUP.blocks[n.target];
    const at = c.t(`notes[${i}].at`, n.at);
    heroKids.push(ink({id: `H-note-${n.target}`, x: page.x + b.x - 6, y: page.y + b.y - 6, w: b.width + 12, h: b.height + 12, d: [roughBox(b.width + 12, b.height + 12, i + 3)], draw: draw(at, 0.4), ...{}}));
    (heroKids[heroKids.length - 1] as El).show = [{from: at}];
  });
  if (d.mark) {
    const at = c.t("mark.at", d.mark.at);
    heroKids.push({...ink({id: "H-check", x: hb.kraftW - 210, y: 70, w: 150, h: 130, d: ["M14 70 L58 112 L138 14"], stroke: 9, draw: draw(at, 0.5)}), ...show(at)});
  }
  const heroCore: El = {
    type: "group",
    id: "H-hero",
    x: 0,
    y: 0,
    width: hb.kraftW,
    height: hb.kraftH,
    children: heroKids,
  };
  let hero: El = {type: "group", id: "H-hero-stack", x: 0, y: 0, width: hb.kraftW, height: hb.kraftH, children: [kraft, heroCore]};
  if (d.twist) {
    const s = c.t("twist.shrinkAt", d.twist.shrinkAt);
    hero = {type: "group", id: "H-hero-fade", x: 0, y: 0, width: hb.kraftW, height: hb.kraftH, scale: keys([s, 1], [s + 0.6, 0.9, "cubic"]), opacity: keys([s, 1], [s + 0.6, 0.6, "cubic"]), children: [hero]};
  }
  if (d.grow !== undefined) {
    const g = c.t("grow", d.grow);
    hero = {type: "group", id: "H-hero-grow", x: 0, y: 0, width: hb.kraftW, height: hb.kraftH, ...grow(g, 1.04), children: [hero]};
  }
  els.push({type: "group", id: "H-hero-slot", x: kx, y: ky, width: hb.kraftW, height: hb.kraftH, children: [hero]});
  els.push(titleEl);

  // 需求纸（辅助纸条）：新闻纸，抬头 + 1–3 行手写，可在最后一行尾巴上画个小电话
  const sw = SIZE.slip.width;
  const sh = 70 + d.slip.lines.length * 44 + 16;
  const lineEls = d.slip.lines.map((s, i) => {
    const room = sw - 56 - (d.slip.phoneIcon && i === d.slip.lines.length - 1 ? 44 : 0);
    return text(kit, `slip.lines[${i}]`, s, {x: 0, y: i * 44, family: "hand", size: SIZE.slip.lineFont, width: room});
  });
  const groups: El[][] = d.slip.linesAt.length === 1 ? [lineEls] : [lineEls.slice(0, -1), lineEls.slice(-1)];
  const slipKids: El[] = [text(kit, "slip.title", d.slip.title, {x: 28, y: 18, family: "marker", size: SIZE.slip.titleFont, width: sw - 56})];
  let row = 0;
  groups.forEach((g, gi) => {
    const at = c.t(`slip.linesAt[${gi}]`, d.slip.linesAt[gi]);
    const kids: El[] = g.map((e, k) => ({...e, y: (row + k) * 44}));
    if (gi === groups.length - 1 && d.slip.phoneIcon) {
      const last = d.slip.lines[d.slip.lines.length - 1];
      const lw = textWidth(last, "hand", SIZE.slip.lineFont);
      kids.push(ink({x: lw + 8, y: (row + g.length - 1) * 44 + 2, w: 34, h: 34, d: ["M8 4 C4 10 6 20 14 26 C20 31 27 32 30 28 L26 22 L20 24 C16 21 13 17 12 13 L15 8 Z"], stroke: 3.5}));
    }
    row += g.length;
    slipKids.push({type: "group", x: 28, y: 76, width: sw - 56, height: row * 44, ...wipe(at, 1.2), ...show(at), children: kids});
  });
  kit.size("H-slip", "slip", sw, sh);
  els.push({...paper(kit, {id: "H-slip", paper: "news", x: 50, y: 165, w: sw, h: sh, seed: 21, rotate: -2, children: slipKids}), ...show(o.slip), ...slide(o.slip, -80, 0, 0.4)});

  // 关键数字：秒表线稿画出 + 手写一句
  const kat = c.t("key.at", d.key.at);
  const ky2 = 165 + sh + 22;
  kit.size("H-stopwatch", "stopwatch", 110, 110);
  els.push({
    ...ink({
      id: "H-stopwatch",
      x: 64,
      y: ky2,
      w: 110,
      h: 110,
      d: ["M55 30 A40 40 0 1 1 54.9 30", "M55 30 L55 16", "M44 14 L66 14", "M55 70 L55 44", "M55 70 L74 58", "M86 30 L94 22"],
      stroke: 5,
      color: SIZE.ink,
      draw: draw(kat + 0.1, 0.5),
    }),
    ...show(kat + 0.1),
  });
  const keyFont = 38;
  els.push({type: "group", id: "H-key", x: 190, y: ky2 + 30, width: 330, height: 50, ...show(kat + 0.54), ...wipe(kat + 0.54, 0.6), children: [text(kit, "key.text", d.key.text, {x: 0, y: 0, family: "marker", size: keyFont, width: 330, color: SIZE.coral})]});

  // 换名条：三张新闻纸条叠放在左下，划掉的用珊瑚线
  if (d.swap) {
    const at = c.t("swap.at", d.swap.at);
    const {width: nw, height: nh, gap, tilt} = SIZE.nameStrip;
    const top = ky2 + 118;
    // 相邻两条的间距：条高 + gap + 两条倾斜各自多出来的半宽 × sin（按倾斜算上下沿，互不压字）
    const lean = (r: number) => (nw / 2) * Math.abs(Math.sin((r * Math.PI) / 180)) + (nh / 2) * (1 - Math.cos((r * Math.PI) / 180));
    const ys = [0];
    for (let i = 1; i < 3; i++) ys.push(Math.ceil(ys[i - 1] + nh + gap + lean(tilt[i - 1]) + lean(tilt[i])));
    const strips = d.swap.names.map((n, i) =>
      paper(kit, {
        id: `H-name-${i}`,
        paper: "news",
        x: 0 + i * 18,
        y: ys[i],
        w: nw,
        h: nh,
        seed: 31 + i,
        rotate: tilt[i],
        tapes: 1,
        children: [text(kit, `swap.names[${i}]`, n, {x: 24, y: Math.round((nh - SIZE.nameStrip.font * 1.15) / 2), family: "marker", size: SIZE.nameStrip.font, width: nw - 48})],
      }),
    );
    const sh2 = ys[2] + nh;
    if (top + sh2 > CONTENT.bottom) kit.fail("swap", `换名条放不下（底边 ${top + sh2} 超过内容区 ${CONTENT.bottom}）；需求纸写短一点`);
    els.push({type: "group", id: "H-names", x: 50, y: top, width: nw + 36, height: sh2, ...show(at), ...slide(at, -60, 0, 0.5), children: strips});
    d.swap.strikes.forEach((s, i) => {
      const st = c.t(`swap.strikes[${i}].at`, s.at);
      const name = d.swap!.names[s.index];
      const w = Math.min(nw - 30, textWidth(name, "marker", SIZE.nameStrip.font) + 30);
      els.push({...ink({id: `H-strike-${s.index}`, x: 50 + 12 + s.index * 18, y: top + ys[s.index] + nh / 2 - 12, w, h: 24, d: [`M4 16 L${w - 4} 8`], stroke: 5, draw: draw(st, 0.3)}), ...show(st)});
    });
  }

  // 反转纸条：拍在主角上
  if (d.twist) {
    const at = c.t("twist.at", d.twist.at);
    const {width: w, height: h, font} = SIZE.twist;
    els.push({
      ...paper(kit, {id: "H-twist", paper: "news", x: 790, y: 360, w, h, seed: 41, rotate: -3, children: [text(kit, "twist.text", d.twist.text, {x: 28, y: 22, family: "marker", size: font, width: w - 56})]}),
      ...show(at),
      ...pop(at),
    });
    kit.size("H-twist", "slip", w, h);
  }

  // 问题纸条：盖住大标题
  if (d.question) {
    const at = c.t("question.at", d.question.at);
    const {width: w, height: h, font} = SIZE.question;
    const kids: El[] = [];
    if (d.question.highlight) {
      const i = d.question.text.indexOf(d.question.highlight);
      if (i < 0) kit.fail("question.highlight", `"${d.question.highlight}" 不在问题里`);
      const hat = c.t("question.highlightAt", d.question.highlightAt ?? at + 0.66);
      kids.push({...highlight({x: 30 + textWidth(d.question.text.slice(0, i), "marker", font) - 6, y: 36, w: textWidth(d.question.highlight, "marker", font) + 12, h: 50, at: hat}), ...show(hat)});
    }
    kids.push(text(kit, "question.text", d.question.text, {x: 30, y: 26, family: "marker", size: font, width: w - 60}));
    els.push({...paper(kit, {id: "H-question", paper: "news", x: 40, y: 30, w, h, seed: 51, rotate: -1, children: kids}), ...show(at), ...wipe(at, 0.8)});
  }

  // 预告小签：几个牛皮纸索引签从右边滑进来
  if (d.tabs) {
    const at = c.t("tabs.at", d.tabs.at);
    const {width: w, height: h, font} = SIZE.tab;
    const n = d.tabs.labels.length;
    const gap = 5;
    const total = n * w + (n - 1) * gap;
    const tabs = d.tabs.labels.map((l, i) =>
      paper(kit, {id: `H-tab-${i}`, paper: "kraft", x: i * (w + gap), y: i % 2 ? 6 : 0, w, h, seed: 61 + i, rotate: [-3, 2, -1.5, 3, -2][i], tapes: 1, children: [text(kit, `tabs.labels[${i}]`, l, {x: 0, y: 6, family: "marker", size: font, width: w, align: "center"})]}),
    );
    els.push({type: "group", id: "H-tabs", x: CONTENT.right - 15 - total, y: 46, width: total, height: h + 6, ...show(at), ...slide(at, 70, 0, 0.6), children: tabs});
  }

  return {elements: els, ...(c.first ? {entrance: {start: HOOK_OPEN.zigWalk, end: HOOK_OPEN.zigStand, fromX: HOOK_OPEN.zigFromX}} : {})};
};

/** 上一站主角的小样：同一张示意网页印成淡复印件，缩小贴在这里（V15 接上一站） */
const thumb = (c: Ctx, field: string, mockup: string, x: number, y: number, w: number): El => {
  const mock = c.mockups[mockup] ?? c.kit.fail(field, `没有叫 "${mockup}" 的示意界面`);
  const src = c.kit.prop(`mockup-${mockup}-faded`, {kind: "mockup", mockup: mock, brand: mock.brand, print: "faded"});
  const full = (MOCKUP.content.height + MOCKUP.bar + MOCKUP.edge * 2) / (MOCKUP.content.width + MOCKUP.edge * 2);
  return {type: "image", src, x, y, width: w, height: Math.round(w * full)};
};

/** 选手卡上的图要和示意网页小样一样醒目（主编 v6：右卡小样偏淡）：出图后亮度标准差至少这么多（0–255；小样实测约 65），不够出图报错 */
const THUMB_MIN_CONTRAST = 55;

/** 选手卡上缩略图的高（和示意网页小样一样高，两张卡对齐） */
const THUMB_H = Math.round((260 * (MOCKUP.content.height + MOCKUP.bar + MOCKUP.edge * 2)) / (MOCKUP.content.width + MOCKUP.edge * 2));

/** 圈住年份卡时圈线离卡边的最小距离（画面像素），卡片倾斜 ±1.6° 的角也在里面 */
const RING_MARGIN = 22;

/** 结尾聚焦（steps.next.fan.focusAt）：新卡放大成主焦点、问句在它正下方，旧内容缩小退到右边；
 *  新卡和旧内容两块按总宽在内容区里横向居中（V01 结构：不偏一边、左半边不空），0.7 秒走完 */
const FOCUS = (() => {
  const area = {x: CONTENT.left, y: CONTENT.top, width: CONTENT.right - CONTENT.left, height: CONTENT.bottom - CONTENT.top}; // 旧内容那一组的框＝内容区
  const fanScale = 1.6;
  const oldScale = 0.36;
  const gap = 46;
  const fanW = 360 * fanScale;
  const oldW = area.width * oldScale;
  const left = (CONTENT.left + CONTENT.right) / 2 - (fanW + gap + oldW) / 2;
  const cy = 370;
  return {
    dur: 0.7,
    fanScale,
    fanCenter: {x: left + fanW / 2, y: cy},
    askTop: cy + (250 * fanScale) / 2 + 30, // 问句纸条顶边：新卡下沿往下 30
    area,
    oldScale,
    oldOpacity: 0.7,
    oldCenter: {x: left + fanW + gap + oldW / 2, y: cy},
  };
})();

// ---------------------------------------------------------------- 模板 2 对比记分板
export const scoreboard = (d: ScoreboardData, c: Ctx): Built => {
  const {kit} = c;
  const els: El[] = [];
  const at = c.t("at", d.at);
  const S = SIZE.contestant;
  const cardX = [70, 890];
  const cardY = 160;
  kit.fit("title", d.title, "marker", SIZE.titleBar.font, SIZE.titleBar.width - 60);
  // 印章按字宽放宽，右边不动：ILLUSTRATION 在 200 宽里放不下（第三期 S1）
  const ew = Math.max(SIZE.evidence.width, Math.ceil(textWidth(d.evidence, "marker", SIZE.evidence.font) + 40));
  const boardKids: El[] = [
    paper(kit, {id: "S-titlebar", paper: "news", x: 30, y: 10, w: SIZE.titleBar.width, h: SIZE.titleBar.height, seed: 71, rotate: -1, children: [text(kit, "title", d.title, {x: 30, y: 18, family: "marker", size: SIZE.titleBar.font, width: SIZE.titleBar.width - 60})]}),
    {
      type: "group",
      x: 1250 + SIZE.evidence.width - ew,
      y: 16,
      width: ew,
      height: 70,
      rotate: 8,
      children: [
        ink({x: 0, y: 0, w: ew, h: 70, d: [roughBox(ew, 70, 5, 4)], color: SIZE.coral, stroke: 4}),
        text(kit, "evidence", d.evidence, {x: 0, y: 14, family: "marker", size: SIZE.evidence.font, color: SIZE.coral, width: ew, align: "center"}),
      ],
    },
    ...d.contestants.map((p, i) =>
      paper(kit, {
        id: `S-card-${i}`,
        paper: "cream",
        x: cardX[i] - 40,
        y: cardY - 30,
        w: S.width,
        h: S.height,
        seed: 81 + i,
        rotate: i ? 1.2 : -1.4,
        children: [
          text(kit, `contestants[${i}].name`, p.name, {x: 20, y: 26, family: "marker", size: S.nameFont, width: S.width - 40, align: "center"}),
          p.mockup
            ? thumb(c, `contestants[${i}].mockup`, p.mockup, (S.width - 260) / 2, 86, 260)
            : {type: "image", src: image(c, `contestants[${i}].image`, p.image!, 260, THUMB_H, {minContrast: THUMB_MIN_CONTRAST}), x: (S.width - 260) / 2, y: 86, width: 260, height: THUMB_H},
        ],
      }),
    ),
  ];
  d.contestants.forEach((p, i) => kit.size(`S-card-${i}`, "card", S.width, S.height));
  kit.size("S-titlebar", "cardTitle", SIZE.titleBar.width, SIZE.titleBar.height, SIZE.titleBar.font);
  // 整块记分板很大，一帧冒出来像切镜（check rules 第 1 条）：滑入的同时 0.25 秒淡入
  els.push({type: "group", id: "S-board", x: 40, y: 30, width: 1420, height: 560, ...show(at), ...slide(at, 0, -60, 0.5), opacity: keys([at, 0], [at + 0.25, 1]), children: boardKids});

  const vs = c.t("vsAt", d.vsAt);
  els.push({
    type: "group",
    id: "S-vs",
    x: 690,
    y: 300,
    width: SIZE.vs.size,
    height: SIZE.vs.size,
    rotate: 12,
    ...show(vs),
    ...pop(vs, 1.25),
    children: [
      ink({x: 0, y: 0, w: SIZE.vs.size, h: SIZE.vs.size, d: [roughEllipse(SIZE.vs.size, SIZE.vs.size, 6)], color: SIZE.coral, stroke: 6}),
      text(kit, "vs", "VS", {x: 0, y: 30, family: "marker", size: SIZE.vs.font, color: SIZE.coral, width: SIZE.vs.size, align: "center"}),
    ],
  });
  d.contestants.forEach((p, i) => {
    const t = c.t(`contestants[${i}].at`, p.at);
    const w = S.width - 40;
    kit.fit(`contestants[${i}].value`, p.value, "marker", S.scoreFont, w);
    kit.size(`S-score-${i}`, "key", w, S.scoreFont * 1.1, S.scoreFont);
    const el = text(kit, `contestants[${i}].value`, p.value, {x: 0, y: 0, family: "marker", size: S.scoreFont, width: w, align: "center"});
    const box = {type: "group", id: `S-score-${i}`, x: cardX[i] + 20, y: cardY + 262, width: w, height: 130, ...show(t), children: [el]};
    els.push(i === 0 ? {...box, ...wipe(t, 0.5)} : {...box, ...pop(t)});
  });

  if (d.bar) {
    const L = SIZE.ruler.length;
    const x0 = 120;
    const yb = 600;
    const ticks = d.bar.ticks.map((v, i) => {
      const x = (v / d.bar!.max) * L;
      const label = i === d.bar!.ticks.length - 1 ? `${v} ${d.bar!.unit}` : String(v);
      return [`M${x} 56 L${x} 72`, text(kit, "bar.ticks", label, {x: x - 60, y: 76, family: "marker", size: SIZE.ruler.tickFont, width: 120, align: "center"})] as const;
    });
    // 尺子跟记分板一起滑进来（算在记分板这一下里，不单独占一个画面事件）
    (els.find((e) => e.id === "S-board") as {children: El[]}).children.push({
      type: "group",
      id: "S-ruler",
      x: x0 - 40,
      y: yb - 30,
      width: L + 20,
      height: 110,
      children: [ink({x: 0, y: 0, w: L + 20, h: 80, d: [`M0 60 L${L} 60`, ...ticks.map((q) => q[0])], color: SIZE.ink, stroke: 4}), ...ticks.map((q) => q[1])],
    });
    d.bar.values.forEach((v, i) => {
      const t = c.t(`bar.values[${i}].at`, v.at);
      const len = Math.max(8, (v.value / d.bar!.max) * L);
      els.push({
        type: "group",
        id: `S-bar-${v.who}`,
        x: x0,
        y: yb + (v.who ? 8 : -40),
        width: len,
        height: SIZE.ruler.barHeight,
        ...show(t),
        ...wipe(t, 1.0),
        children: [ink({x: 0, y: 0, w: len, h: SIZE.ruler.barHeight, d: [`M10 ${SIZE.ruler.barHeight / 2} L${len - 10} ${SIZE.ruler.barHeight / 2}`], color: SIZE.coral, stroke: SIZE.ruler.barHeight - 12})],
      });
    });
  }
  return {elements: els};
};

/** 结尾那摞纸换成扇形新卡时的交叉淡变时长（秒） */
const FAN_XFADE = 0.3;

// ---------------------------------------------------------------- 模板 3 步骤流程（时间线变体），带模板 4 数字卡、模板 6 章中提问两个插位
export const steps = (d: StepsData, c: Ctx): Built => {
  const {kit} = c;
  const els: El[] = [];
  const id = (s: string) => `T-${s}`;
  if (d.chapter) {
    const at = c.t("chapter.at", d.chapter.at);
    const tat = c.t("chapter.titleAt", d.chapter.titleAt);
    const {width: w, height: h, font} = SIZE.tab;
    els.push({...paper(kit, {id: id("chapter-tab"), paper: "kraft", x: 40, y: 40, w, h, seed: 91, rotate: -4, tapes: 1, children: [text(kit, "chapter.no", `CH ${d.chapter.no}`, {x: 0, y: 6, family: "marker", size: font, width: w, align: "center"})]}), ...show(at), ...pop(at)});
    const cw = 760;
    els.push({...paper(kit, {id: id("chapter-title"), paper: "news", x: 168, y: 34, w: cw, h: 70, seed: 92, rotate: -0.8, children: [text(kit, "chapter.title", d.chapter.title, {x: 22, y: 12, family: "marker", size: SIZE.chapterTitle.font, width: cw - 44})]}), ...show(tat), ...wipe(tat, 0.8)});
    kit.size(id("chapter-title"), "cardTitle", cw, 70, SIZE.chapterTitle.font);
  }
  const head = els.length; // 章节页签和标题：结尾聚焦时不跟着退
  const lat = c.t("label.at", d.label.at);
  const lw = Math.min(560, textWidth(d.label.text, "marker", SIZE.label.font) + 60);
  els.push({...paper(kit, {id: id("label"), paper: "news", x: 40, y: 128, w: lw, h: 58, seed: 93, rotate: 1, tapes: 1, children: [text(kit, "label.text", d.label.text, {x: 26, y: 8, family: "marker", size: SIZE.label.font, width: lw - 52})]}), ...show(lat), ...wipe(lat, 0.6)});
  kit.size(id("label"), "label", lw, 58, SIZE.label.font);

  // 铅笔尺子 + 刻度：画出来
  // 时间线靠右、贴近小炸（A03 V13：讲到的卡在小炸手边，中间不空着）；左栏留给「下一步」那摞卡
  const cardX = [420, 770, 1120];
  const cardY = 284;
  const RX = 390; // 尺子左端
  const RW = 1060;
  const {width: cw, height: ch} = SIZE.stepCard;
  const rulerY = cardY + SIZE.stepCard.height + 40;
  const rat = c.t("rulerAt", d.rulerAt);
  const centers = cardX.map((x) => x + cw / 2);
  els.push({
    type: "group",
    id: id("ruler"),
    x: RX,
    y: rulerY - 10,
    width: RW,
    height: 60,
    // 铅笔线和三个年份一起从左往右擦出来（一个画面事件，节奏密度不超上限）
    ...wipe(rat, 1.1),
    children: [
      ink({x: 0, y: 0, w: RW, h: 60, d: [`M4 10 L${RW - 4} 10`, ...centers.map((x) => `M${x - RX} 0 L${x - RX} 22`)], color: SIZE.ink, stroke: 4}),
      {type: "group", x: 0, y: 22, width: RW, height: 40, children: d.steps.map((s, i) => text(kit, `steps[${i}].tick`, s.tick, {x: centers[i] - RX - 80, y: 0, family: "marker", size: SIZE.yearFont, width: 160, align: "center"}))},
    ],
  });
  kit.size(id("ruler"), "ruler", RW, 60);

  d.steps.forEach((s, i) => {
    const at = c.t(`steps[${i}].at`, s.at);
    const img = image(c, `steps[${i}].image`, s.image, cw - 28, ch - 28);
    const inner: El[] = [{type: "image", src: img, x: 14, y: 14, width: cw - 28, height: ch - 28}];
    let card: El = paper(kit, {id: id(`card-${i}`), paper: "cream", x: 0, y: 0, w: cw, h: ch, seed: 101 + i, rotate: [-1.6, 1.1, -0.9][i], children: inner});
    kit.size(id(`card-${i}`), "stepCard", cw, ch);
    if (s.enter === "pop") card = {...card, ...show(at), ...pop(at)};
    else if (s.enter === "slide") card = {...card, ...show(at), ...slide(at, 0, -50, 0.5)};
    else {
      const frames = `flip-${s.image}`;
      kit.prop(frames, {kind: "cardflip", face: img, back: kit.sheet("kraft", cw, ch, 101 + i).src, front: kit.sheet("cream", cw, ch, 101 + i).src, width: cw, height: ch, frames: 9});
      // 翻面序列帧播完停在最后一帧（正面），不再另叠一张正面卡
      card = {type: "frames", id: id(`card-${i}-flip`), rotate: [-1.6, 1.1, -0.9][i], x: -24, y: -20, width: cw + 60, height: ch + 60, src: `${kit.propsDir}/${frames}/f-%02d.png`, fps: 15, count: 9, clock: {start: at, end: at + 0.6}, show: [{from: at}]};
    }
    const r = d.revisit?.index === i ? d.revisit : undefined;
    if (r) {
      const s1 = c.t("revisit.shrinkAt", r.shrinkAt);
      const g = c.t("revisit.growAt", r.growAt);
      const st = c.t("revisit.strikeAt", r.strikeAt);
      card = {type: "group", id: id(`card-${i}-fade`), x: 0, y: 0, width: cw, height: ch, scale: keys([s1, 1], [s1 + 0.6, 0.9, "cubic"]), opacity: keys([s1, 1], [s1 + 0.6, 0.55, "cubic"]), children: [
        card,
        {...ink({id: id(`card-${i}-strike`), x: -10, y: -10, w: cw + 20, h: ch + 20, d: [`M14 ${ch - 4} L${cw + 6} 18`, `M18 22 L${cw + 2} ${ch}`], stroke: 6, draw: draw(st, 0.4)}), ...show(st)},
      ]};
      card = {type: "group", id: id(`card-${i}-grow`), x: 0, y: 0, width: cw, height: ch, ...grow(g, 1.1), scale: keys([g, 1], [g + 0.5, 1.1, "cubic"], [s1 - 0.01, 1.1], [s1 + 0.5, 1, "cubic"]), children: [card]};
    }
    els.push({type: "group", id: id(`slot-${i}`), x: cardX[i], y: cardY, width: cw, height: ch, children: [card]});
    const lt = c.t(`steps[${i}].labelAt`, s.labelAt);
    els.push({type: "group", id: id(`step-label-${i}`), x: centers[i] - 160, y: rulerY + 60, width: 320, height: 36, ...show(lt), ...wipe(lt, 0.6), children: [text(kit, `steps[${i}].label`, s.label, {x: 0, y: 0, family: "marker", size: SIZE.stepCard.labelFont, width: 320, align: "center", color: "#4A4238"})]});
  });

  if (d.ring) {
    const at = c.t("ring.at", d.ring.at);
    // 圈住三张卡：圆角框（椭圆会切掉卡角、压到卡上的字），留出回看放大 1.1 倍和卡片倾斜的余量
    const grow = d.revisit ? 0.1 : 0;
    const m = Math.ceil(RING_MARGIN + (Math.max(SIZE.stepCard.width, SIZE.stepCard.height) * grow) / 2);
    const rw = cardX[2] + SIZE.stepCard.width - cardX[0] + m * 2;
    const rh = SIZE.stepCard.height + m * 2;
    els.push({...ink({id: id("ring"), x: cardX[0] - m, y: cardY - m, w: rw, h: rh, d: [roughLoop(rw, rh, 4)], stroke: 6, draw: draw(at, 0.6)}), ...show(at)});
  }

  if (d.quote) {
    const q = d.quote;
    const at = c.t("quote.at", q.at);
    const {width: w, height: h, numberFont, titleFont} = SIZE.numberCard;
    const x = 935;
    const y = 30;
    kit.size(id("number-card"), "card", w, h);
    els.push({...paper(kit, {id: id("number-card"), paper: "lined", x, y, w, h, seed: 111, rotate: 1.2, children: [text(kit, "quote.title", q.title, {x: 220, y: 40, family: "marker", size: titleFont, width: w - 250})]}), ...show(at), ...slide(at, -70, 0, 0.6)});
    const nat = c.t("quote.numberAt", q.numberAt);
    kit.fit("quote.number", q.number, "marker", numberFont, 200);
    els.push({type: "group", id: id("number"), x: x + 30, y: y + 50, width: 200, height: 140, ...show(nat), ...pop(nat, 1.3), children: [text(kit, "quote.number", q.number, {x: 0, y: 0, family: "marker", size: numberFont, color: SIZE.ink})]});
    kit.size(id("number"), "key", 200, 140, numberFont);
    if (q.waveAt !== undefined) {
      const wat = c.t("quote.waveAt", q.waveAt);
      els.push({...ink({id: id("number-wave"), x: x + 30, y: y + 178, w: 180, h: 30, d: ["M4 16 C24 2 40 30 60 16 C80 2 96 30 116 16 C136 2 152 30 176 14"], stroke: 5, draw: draw(wat, 0.4)}), ...show(wat)});
    }
    const aat = c.t("quote.attributionAt", q.attributionAt);
    const aw = Math.min(420, textWidth(q.attribution, "hand", SIZE.attribution.font) + 50);
    els.push({...paper(kit, {id: id("attribution"), paper: "news", x: x + w - aw - 10, y: y + h - 26, w: aw, h: 50, seed: 112, rotate: -2, tapes: 1, children: [text(kit, "quote.attribution", q.attribution, {x: 22, y: 6, family: "hand", size: SIZE.attribution.font, width: aw - 40})]}), ...show(aat), ...wipe(aat, 0.6)});
    if (q.avatar) {
      // 个人渠道的头像（A03 V16）：小相纸贴在署名条左边，和署名一起出现
      const av = 72;
      const src = image(c, "quote.avatar", q.avatar, av, av);
      els.push({...paper(kit, {id: id("avatar"), paper: "cream", x: x + w - aw - 10 - av - 30, y: y + h - 44, w: av + 16, h: av + 16, seed: 113, rotate: 3, tapes: 0, children: [{type: "image", src, x: 8, y: 8, width: av, height: av}]}), ...show(aat), ...pop(aat)});
    }
  }

  if (d.next) {
    const n = d.next;
    const at = c.t("next.arrowAt", n.arrowAt);
    els.push({...ink({id: id("arrow"), x: 362, y: 330, w: 56, h: 130, d: ["M50 120 C30 108 14 76 12 22", "M2 38 L12 16 L26 34"], stroke: 6, draw: draw(at, 0.6)}), ...show(at)});
    const sat = c.t("next.stack.at", n.stack.at);
    const fat = c.t("next.fan.at", n.fan.at);
    const sw = SIZE.stepCard.width;
    const sh = SIZE.stepCard.height;
    els.push({
      type: "group",
      id: id("stack"),
      x: 40,
      y: cardY,
      width: sw + 20,
      height: sh + 20,
      // 和扇形新卡交叉淡变 0.3 秒：原来一帧整组换掉，check rules 第 1 条判成切镜（第三期 v2 7:16.533）
      show: [{from: sat, to: fat + FAN_XFADE}],
      ...slide(sat, -60, 0, 0.4),
      opacity: keys([fat, 1], [fat + FAN_XFADE, 0]),
      children: [
        paper(kit, {id: id("stack-2"), paper: "kraft", x: 16, y: 14, w: sw, h: sh, seed: 121, rotate: 3, tapes: 0}),
        paper(kit, {id: id("stack-1"), paper: "kraft", x: 8, y: 6, w: sw, h: sh, seed: 122, rotate: -2, tapes: 0}),
        paper(kit, {id: id("stack-0"), paper: "kraft", x: 0, y: 0, w: sw, h: sh, seed: 123, rotate: 0.8, tapes: 1, children: [text(kit, "next.stack.text", n.stack.text, {x: 0, y: 80, family: "marker", size: SIZE.label.font, width: sw, align: "center"})]}),
      ],
    });
    // 扇形新卡：写了 focusAt 就按放大后的尺寸出图（放大后不糊），出场时先缩成原来大小
    const fo = n.fan.focusAt === undefined ? undefined : c.t("next.fan.focusAt", n.fan.focusAt);
    const k = fo === undefined ? 1 : FOCUS.fanScale;
    const pw = Math.round(118 * k);
    const ph = Math.round(184 * k);
    const fanW = 360 * k;
    const fanH = 250 * k;
    const home = {cx: 26 + 180, cy: cardY + 125}; // 出场时扇形的中心
    const enter = {translateX: keys([fat, 40], [fat + 0.6, 0, "cubic"]), rotate: keys([fat, 8], [fat + 0.6, 0, "cubic"])};
    const focus =
      fo === undefined
        ? enter
        : {
            translateX: keys([fat, 40], [fat + 0.6, 0, "cubic"], ...(fo > fat + 0.6 ? [[fo, 0] as [number, number]] : []), [fo + FOCUS.dur, FOCUS.fanCenter.x - home.cx, "cubic"]),
            translateY: keys([fo, 0], [fo + FOCUS.dur, FOCUS.fanCenter.y - home.cy, "cubic"]),
            rotate: enter.rotate,
            scale: keys([fat, 1 / k], [fo, 1 / k], [fo + FOCUS.dur, 1, "cubic"]),
          };
    if (fo !== undefined) {
      if (fo < fat + 0.6) kit.fail("next.fan.focusAt", "要等新卡出场完（fan.at 之后 0.6 秒）再聚焦");
      // 旧内容（年份卡、尺子、引用卡、箭头那摞）收进一组，一起缩小、往右退、变淡
      const old = els.splice(head).map((e) => ({...e, x: (e.x as number) - FOCUS.area.x, y: (e.y as number) - FOCUS.area.y}));
      els.push({
        type: "group",
        id: id("recede"),
        ...FOCUS.area,
        scale: keys([fo, 1], [fo + FOCUS.dur, FOCUS.oldScale, "cubic"]),
        opacity: keys([fo, 1], [fo + FOCUS.dur, FOCUS.oldOpacity, "cubic"]),
        translateX: keys([fo, 0], [fo + FOCUS.dur, FOCUS.oldCenter.x - (FOCUS.area.x + FOCUS.area.width / 2), "cubic"]),
        translateY: keys([fo, 0], [fo + FOCUS.dur, FOCUS.oldCenter.y - (FOCUS.area.y + FOCUS.area.height / 2), "cubic"]),
        children: old,
      });
    }
    els.push({
      type: "group",
      id: id("fan"),
      x: home.cx - fanW / 2,
      y: home.cy - fanH / 2,
      width: fanW,
      height: fanH,
      ...show(fat),
      ...focus,
      opacity: keys([fat, 0], [fat + FAN_XFADE, 1]),
      children: n.fan.images.map((im, i) => ({
        type: "group",
        x: (10 + i * 56) * k,
        y: (20 + Math.abs(i - 2) * 14) * k,
        width: pw,
        height: ph,
        rotate: (i - 2) * 6,
        children: [
          {type: "image", src: kit.sheet("cream", pw, ph, 131 + i).shadow, x: -24, y: -20, width: pw + 60, height: ph + 60},
          {type: "image", src: image(c, `next.fan.images[${i}]`, im, pw, ph), x: 0, y: 0, width: pw, height: ph},
        ],
      })),
    });
  }

  if (d.ask) {
    const a = d.ask;
    const at = c.t("ask.at", a.at);
    const {width: w, font} = SIZE.ask;
    const h = 100;
    const kids: El[] = [];
    if (a.highlight) {
      const i = a.question.indexOf(a.highlight);
      if (i < 0) kit.fail("ask.highlight", `"${a.highlight}" 不在问题里`);
      const hat = c.t("ask.highlightAt", a.highlightAt ?? at + 0.7);
      kids.push({...highlight({x: 28 + textWidth(a.question.slice(0, i), "marker", font) - 6, y: 30, w: textWidth(a.highlight, "marker", font) + 12, h: 48, at: hat}), ...show(hat)});
    }
    kids.push(text(kit, "ask.question", a.question, {x: 28, y: 20, family: "marker", size: font, width: w - 56}));
    // 结尾聚焦时问句跟着新卡走：放在新卡正下方居中
    const focused = d.next?.fan.focusAt !== undefined;
    const ax = focused ? Math.round(FOCUS.fanCenter.x - w / 2) : 930;
    const ay = focused ? Math.round(FOCUS.askTop) : 634;
    if (ay + h > CONTENT.bottom) kit.fail("ask", `问句纸条底边 ${ay + h} 超过内容区 ${CONTENT.bottom}`);
    els.push({...paper(kit, {id: id("ask"), paper: "news", x: ax, y: ay, w, h, seed: 141, rotate: -1.5, tapes: 1, children: kids}), ...show(at), ...wipe(at, 0.7)});
    kit.size(id("ask"), "slip", w, h, font);
  }
  return {elements: els};
};
