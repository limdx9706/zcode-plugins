// gzh-craft · 可访问性自检（浏览器 Console）
// 用法：打开文章预览页，先调到 390px 宽，再整段粘贴回车；再调 320px 跑一次。
// 输出：图片 alt、表格列数、小字、固定高度裁字、横向溢出、SVG 标签、无限动画。

(() => {
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.display !== 'none' &&
      cs.visibility !== 'hidden' && cs.opacity !== '0';
  };

  const directText = (el) =>
    [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());

  const textEls = [...document.querySelectorAll(
    'p,span,h1,h2,h3,h4,li,a,strong,em,td,th,blockquote'
  )].filter(el => visible(el) && directText(el));

  const genericAlt = /^(image|photo|picture|graphic|banner|icon|图片|照片|图像|图示|配图|截图|装饰|图标)$/i;

  const imgs = [...document.querySelectorAll('img')];
  const missingAlt = imgs.filter(i => !i.hasAttribute('alt'));
  const emptyAlt = imgs.filter(i => i.hasAttribute('alt') && !i.alt.trim());
  const generic = imgs.filter(i => i.alt && genericAlt.test(i.alt.trim()));
  const longAlt = imgs.filter(i => i.alt && i.alt.length > 125);
  const linkedNoName = imgs.filter(i => {
    const a = i.closest('a');
    return a && !i.alt.trim() && !(a.innerText || '').trim();
  });

  const svgs = [...document.querySelectorAll('svg')];
  const svgWidth = (s) => {
    const vb = (s.getAttribute('viewBox') || '').trim().split(/[\s,]+/).map(Number);
    if (vb.length === 4 && Number.isFinite(vb[2])) return vb[2];
    return parseFloat(s.getAttribute('width')) || 0;
  };
  const svgWithoutLabel = svgs.filter(s => {
    if (s.getAttribute('aria-hidden') === 'true' || s.getAttribute('role') === 'presentation') return false;
    if (svgWidth(s) < 200) return false; // 小图标默认装饰，不要求可访问名称
    const hasTitle = !!s.querySelector('title');
    return !(s.getAttribute('role') === 'img' || s.getAttribute('aria-label') || hasTitle);
  });
  const svgWithText = svgs.filter(s => s.querySelector('text'));

  const tables = [...document.querySelectorAll('table')];
  const tableInfo = tables.map((t, i) => {
    const rows = [...t.querySelectorAll('tr')];
    const maxCols = rows.reduce((m, r) =>
      Math.max(m, r.querySelectorAll(':scope > td, :scope > th').length), 0);
    return {
      index: i + 1,
      rows: rows.length,
      maxCols,
      hasTh: !!t.querySelector('th'),
      text: (t.innerText || '').trim().slice(0, 30)
    };
  });
  const tablesOver3Cols = tableInfo.filter(t => t.maxCols > 3);
  const tablesNoTh = tableInfo.filter(t => !t.hasTh);

  const tinyText = [];
  const smallText = [];
  const fixedText = [];
  for (const el of textEls) {
    const cs = getComputedStyle(el);
    const fs = parseFloat(cs.fontSize) || 16;
    const text = (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 30);
    if (fs < 11) tinyText.push({ text, fontSize: cs.fontSize });
    else if (fs < 12) smallText.push({ text, fontSize: cs.fontSize });
    const h = cs.height;
    const overflow = cs.overflow + cs.overflowY;
    if (h !== 'auto' && /hidden|clip|scroll/.test(overflow) &&
        el.scrollHeight > el.clientHeight + 2) {
      fixedText.push({ text, height: h, overflow });
    }
  }

  const overflowEls = [...document.querySelectorAll('section,p,table,img,svg,pre')]
    .filter(visible)
    .filter(el => el.getBoundingClientRect().right > window.innerWidth + 1)
    .slice(0, 10)
    .map(el => ({
      tag: el.tagName.toLowerCase(),
      right: Math.round(el.getBoundingClientRect().right),
      text: (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 24)
    }));

  const links = [...document.querySelectorAll('a')].filter(visible);
  const badLinks = links.filter(a => {
    const name = (a.innerText || '').trim() ||
      (a.querySelector('img') ? a.querySelector('img').alt.trim() : '');
    return !name || /^(点击这里|点击|here|read more|more)$/i.test(name);
  }).map(a => ({ text: (a.innerText || '').trim().slice(0, 24), href: a.getAttribute('href') || '' }));

  const animations = [...document.querySelectorAll('svg animate, svg animateTransform')];
  const autoMotion = animations.filter(a => {
    const begin = (a.getAttribute('begin') || '').toLowerCase();
    return !begin.includes('touchstart') && !begin.includes('click');
  });
  const infiniteMotion = animations.filter(a =>
    (a.getAttribute('repeatCount') || '').toLowerCase() === 'indefinite');

  const headings = document.querySelectorAll('h1,h2,h3').length;

  const report = {
    viewport: `${window.innerWidth}×${window.innerHeight}`,
    lang: document.documentElement.lang || document.body.getAttribute('lang') || '(none)',
    textNodes: textEls.length,
    headings,
    images: imgs.length,
    missingAlt: missingAlt.length,
    emptyAlt: emptyAlt.length,
    genericAlt: generic.length,
    longAlt: longAlt.length,
    linkedImageNoName: linkedNoName.length,
    svgs: svgs.length,
    svgWithoutLabel: svgWithoutLabel.length,
    svgWithText: svgWithText.length,
    tables: tables.length,
    tablesOver3Cols: tablesOver3Cols.length,
    tablesNoTh: tablesNoTh.length,
    textUnder11px: tinyText.length,
    textUnder12px: smallText.length,
    fixedText: fixedText.length,
    horizontalOverflow: document.documentElement.scrollWidth > window.innerWidth + 1,
    overflowEls: overflowEls.length,
    badLinks: badLinks.length,
    animations: animations.length,
    autoMotion: autoMotion.length,
    infiniteMotion: infiniteMotion.length
  };

  console.log('可访问性自检:', report);
  if (tableInfo.length) console.table(tableInfo);
  if (tinyText.length) console.table(tinyText.slice(0, 20));
  if (smallText.length) console.table(smallText.slice(0, 20));
  if (fixedText.length) console.table(fixedText.slice(0, 20));
  if (overflowEls.length) console.table(overflowEls);
  if (badLinks.length) console.table(badLinks.slice(0, 20));
  if (generic.length) console.table(generic.map(i => ({ alt: i.alt, src: i.src.slice(-40) })));
  if (svgWithoutLabel.length) console.table(svgWithoutLabel.slice(0, 10).map((s, i) => ({ index: i + 1, html: s.outerHTML.slice(0, 80) })));

  console.log('判读：missingAlt/genericAlt/tablesOver3Cols/textUnder11px/fixedText/horizontalOverflow 应为 0；');
  console.log('      textUnder12px 逐项看：图表轴/图注 11px 可接受，正文 11px 不行。');
  console.log('      emptyAlt 只允许装饰图；内容图空 alt 要补。');
  console.log('      svgWithoutLabel 逐项看：数据图表要有名称，装饰 SVG 用 aria-hidden；svgWithText 应为 0；');
  console.log('      autoMotion/infiniteMotion 应为 0（动效必须用户触发且不无限循环）。');
  console.log('      再在 320px 宽跑一次，并做灰度/色盲/读屏检查。');
})();
