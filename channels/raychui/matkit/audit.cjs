// 在浏览器里取几何、分区和计算颜色。文本按非空 Text 节点的文档顺序与 CDP 逐一核对。
function inspect() {
  const box = (r) => [r.x, r.y, r.width, r.height];
  const inView = (r) => r.width && r.height && r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight;
  const opacity = (el) => {
    let alpha = 1;
    for (; el; el = el.parentElement) alpha *= Number(getComputedStyle(el).opacity);
    return alpha;
  };
  const text = [], content = [], dashed = [], window_dots = [], brand_imgs = [];
  const walker = document.createTreeWalker(document, NodeFilter.SHOW_TEXT);
  for (let node; (node = walker.nextNode());) {
    if (!node.data.trim()) continue;
    const el = node.parentElement, style = getComputedStyle(el);
    const range = document.createRange();
    range.selectNodeContents(node);
    const rect = range.getBoundingClientRect();
    const visible = inView(rect) && style.visibility === 'visible' && opacity(el) > 0;
    if (visible) content.push(rect);
    text.push({data: node.data, visible, zone: el.closest('[data-zone]')?.dataset.zone || 'unmarked',
      weight: Number(style.fontWeight), bbox: box(rect)});
  }
  for (const el of document.querySelectorAll('body *')) {
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    if (el.matches('img[data-brand]')) {
      let hits = 0;
      for (let i = 0; i < 5; i++) for (let j = 0; j < 5; j++) {
        if (document.elementFromPoint(r.x + (i + .5) * r.width / 5, r.y + (j + .5) * r.height / 5) === el) hits++;
      }
      brand_imgs.push({brand_id: el.dataset.brand, src: el.currentSrc, bbox: box(r), opacity: opacity(el), visible_fraction: hits / 25});
    }
    if (!inView(r) || s.visibility !== 'visible' || !opacity(el)) continue;
    if (el.matches('img,video,canvas,image') || (el.localName === 'svg' && !el.querySelector('rect,path,polygon')) ||
        s.backgroundImage.startsWith('url(')) content.push(r);
    const svg = el instanceof SVGElement;
    const radius = s.borderTopLeftRadius;
    const round = el.localName === 'circle' || parseFloat(radius) >= (radius.endsWith('%') ? 45 : r.width * .45);
    if (round && r.width >= 3 && Math.abs(r.width - r.height) < r.width * .2 &&
        r.x + r.width / 2 <= innerWidth * .28 && r.y + r.height / 2 <= innerHeight * .2) {
      const rgb = (svg ? s.fill : s.backgroundColor).match(/[\d.]+/g)?.map(Number);
      if (rgb && (rgb[3] ?? 1) > .5) window_dots.push({bbox: box(r), rgb: rgb.slice(0, 3)});
    }
    if (Math.min(r.width, r.height) <= 48) continue;
    const closed = ['rect', 'polygon'].includes(el.localName) || (el.localName === 'path' && /z\s*$/i.test(el.getAttribute('d')));
    if ([s.borderTopStyle, s.borderLeftStyle, s.borderRightStyle, s.borderBottomStyle, s.outlineStyle]
        .some((v) => ['dashed', 'dotted'].includes(v)) || (svg && closed && s.stroke !== 'none' && s.strokeDasharray !== 'none')) {
      dashed.push(r);
    }
  }
  const empty_dashed_boxes = dashed.filter((r) => !content.some((c) =>
    c.left >= r.left && c.right <= r.right && c.top >= r.top && c.bottom <= r.bottom)).map(box);
  return {window_dots, text, empty_dashed_boxes, brand_imgs};
}

exports.audit = async (page, cdp) => {
  const {text, ...audit} = await page.evaluate(inspect);
  const nodes = [];
  function visit(node) {
    if (node.nodeType === 3 && node.nodeValue.trim()) nodes.push(node);
    for (const child of node.children || []) visit(child);
  }
  visit((await cdp.send('DOM.getDocument', {depth: -1})).root);
  if (nodes.length !== text.length || nodes.some((n, i) => n.nodeValue !== text[i].data)) {
    throw Error('审计时 DOM 已变动，无法与 CDP 文本节点一一对应');
  }
  audit.fonts_by_zone = {ui: [], demo: [], unmarked: []};
  for (const [i, {visible, zone, weight, bbox}] of text.entries()) {
    if (!visible) continue;
    const {fonts} = await cdp.send('CSS.getPlatformFontsForNode', {nodeId: nodes[i].nodeId});
    const families = fonts.filter((f) => f.glyphCount > 0).map((f) => f.familyName);
    audit.fonts_by_zone[['ui', 'demo'].includes(zone) ? zone : 'unmarked'].push({families, weight, bbox});
  }
  return audit;
};
