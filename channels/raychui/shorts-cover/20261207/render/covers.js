// Shorts 封面方案：三个版式（LAYOUTS）和 9 张样张（COVERS）。坐标按 1080×1920。
// 大字里 [..] 是红框，→ 画成箭头。小炸贴纸在大文件库 shorts-cover/20261207/zig/<src>.png（生图员的绿幕原图抠出来的）。
// 安全区（调研笔记）：所有卡片位置都按 2:3 居中裁切，只露出 y 150–1770；
// 手机搜索货架在下面 27%（约 y 1330 起）盖标题渐变，右上角（x 880 起、y 380 以上）有 ⋮ 菜单。
// 所以大字和小炸的脸都放在 y 190–1330，右上角不放字。

window.LAYOUTS = {
  // A 竖版举牌：上面两行黑色大字，下面小炸大胸像举着标志物
  A: {
    text: { x: 64, y: 206, cap: 160, minCap: 140, pitch: 1.36, maxW: [800, 952], color: '#141414', align: 'left' },
    sheets: [{ x: 330, y: 640, w: 830, h: 1380, rot: 4, tapes: [[190, 6, -8], [660, 14, 6]] }],
  },
  // B 大物件：一个巨大的标志物占上半张，小炸缩小从撕边纸条后面探头，只有一个红框（位置每张自己定）
  B: {
    text: { x: 60, y: 226, cap: 176, minCap: 150, pitch: 1.4, maxW: [960], color: '#141414', align: 'center' },
    sheets: [],
    front: [{ x: -60, y: 1350, w: 1200, h: 700, rot: -2, tapes: [[240, 8, -6], [930, 4, 5]] }],
  },
  // C 视频呼应：上区近黑方格纸 + 小字引子 + 两行米白大字（和竖版视频开头同一套），下面小炸大头特写，头发被撕边压住（over: true 时冲出撕边）
  C: {
    band: 745,
    kicker: { x: 66, y: 258, size: 64, color: '#E9875F', maxW: 790, rot: -1.5 },
    text: { x: 62, y: 300, cap: 150, minCap: 140, pitch: 1.36, maxW: [956], color: '#FAF6EC', align: 'left' },
    sheets: [],
  },
};

window.COVERS = {
  // ---------- A 竖版举牌 ----------
  'A-s1': {
    layout: 'A', short: 's1',
    lines: ['YOUR BOSS:', 'WHY [−19%]?'],
    zig: { src: 'A-s1', h: 1150, cx: 540, top: 650, extend: true },
    blobs: [{ cx: 720, cy: 980, rx: 380, ry: 340, seed: 7, rot: -10 }],
  },
  'A-s2': {
    layout: 'A', short: 's2',
    lines: ["DON'T ASK", 'FOR A [NOUN]'],
    zig: { src: 'A-s2', h: 1150, cx: 540, top: 650, extend: true, extendFrom: 107 },
    blobs: [{ cx: 720, cy: 980, rx: 380, ry: 340, seed: 3, rot: 12 }],
  },
  'A-s3': {
    layout: 'A', short: 's3',
    lines: ['5 SECONDS?', 'ASK [200MS]'],
    zig: { src: 'A-s3', h: 1150, cx: 540, top: 650, extend: true, extendFrom: 83 },
    blobs: [{ cx: 720, cy: 980, rx: 380, ry: 340, seed: 9, rot: -4 }],
  },

  // ---------- B 大物件 ----------
  // 一个红框关键词贴在物件上；小炸从下面一条撕边方格纸后面探头
  'B-s1': {
    layout: 'B', short: 's1',
    lines: ['[−19%]'],
    text: { x: 560, y: 1130, cap: 150, maxW: [470], align: 'center' },
    zig: { src: 'B-s1', h: 1300, cx: 540, top: 140 },
    blobs: [{ cx: 560, cy: 640, rx: 470, ry: 430, seed: 21, rot: 8 }],
  },
  'B-s2': {
    layout: 'B', short: 's2',
    lines: ['[VERB]'],
    text: { x: 600, y: 1130, cap: 150, maxW: [440], align: 'center' },
    zig: { src: 'B-s2', h: 1300, cx: 540, top: 140 },
    blobs: [{ cx: 560, cy: 620, rx: 480, ry: 420, seed: 22, rot: -6 }],
  },
  'B-s3': {
    layout: 'B', short: 's3',
    lines: ['[200 MS]'],
    text: { x: 300, y: 600, cap: 170, maxW: [640], align: 'center' },
    zig: { src: 'B-s3', h: 1300, cx: 540, top: 140 },
    blobs: [{ cx: 600, cy: 600, rx: 470, ry: 440, seed: 23, rot: 4 }],
  },

  // ---------- C 视频呼应 ----------
  'C-s1': {
    layout: 'C', short: 's1',
    kicker: 'YOUR BOSS ASKS:',
    lines: ['WHY DID IT', 'DROP [−19%]?'],
    zig: { src: 'C-s1', h: 1180, cx: 560, top: 420, extend: true, extendFrom: 69 },
    blobs: [{ cx: 540, cy: 1180, rx: 520, ry: 380, seed: 31, rot: -6 }],
  },
  'C-s2': {
    layout: 'C', short: 's2',
    kicker: 'ASK AI FOR A HOME PAGE,',
    lines: ['YOU GET THE', 'SAME [LAYOUT]'],
    zig: { src: 'C-s2', h: 1150, cx: 560, top: 640, extend: true, extendFrom: 42, over: true },
    blobs: [{ cx: 560, cy: 1180, rx: 520, ry: 380, seed: 32, rot: 6 }],
  },
  'C-s3': {
    layout: 'C', short: 's3',
    kicker: 'YOUR PAGE: 10 SECONDS.',
    lines: ['WANT 5?', 'ASK [200 MS]'],
    zig: { src: 'C-s3', h: 1200, cx: 540, top: 600, extend: true, extendFrom: 68 },
    blobs: [{ cx: 540, cy: 1180, rx: 520, ry: 380, seed: 33, rot: -3 }],
  },
};
