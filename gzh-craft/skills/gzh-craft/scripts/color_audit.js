// gzh-craft · 配色自检（浏览器 Console）
// 用法：打开文章预览页，DevTools Console 整段粘贴回车。
// 输出：文本节点数、唯一颜色数、色相桶数、纯黑/纯白文字数、对比度失败项。

(() => {
  const parseColor = (str) => {
    const m = String(str || '').match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(',').map(s => parseFloat(s.trim()));
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  };

  const blend = (fg, bg) => {
    const a = fg.a == null ? 1 : fg.a;
    return {
      r: fg.r * a + bg.r * (1 - a),
      g: fg.g * a + bg.g * (1 - a),
      b: fg.b * a + bg.b * (1 - a)
    };
  };

  const lum = ({ r, g, b }) => {
    const f = v => {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };

  const contrast = (a, b) => {
    const l1 = lum(a), l2 = lum(b);
    const hi = Math.max(l1, l2), lo = Math.min(l1, l2);
    return (hi + 0.05) / (lo + 0.05);
  };

  const bgOf = (el) => {
    let p = el;
    while (p) {
      const bg = parseColor(getComputedStyle(p).backgroundColor);
      if (bg && bg.a > 0) return bg;
      p = p.parentElement;
    }
    return { r: 255, g: 255, b: 255, a: 1 };
  };

  const hueOf = ({ r, g, b }) => {
    const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min;
    if (d < 12) return null;
    let h;
    if (max === r) h = ((g - b) / d) % 6;
    else if (max === g) h = (b - r) / d + 2;
    else h = (r - g) / d + 4;
    h *= 60;
    if (h < 0) h += 360;
    return h;
  };

  const els = [...document.querySelectorAll('p,span,h1,h2,h3,h4,li,a,strong')]
    .filter(e => (e.innerText || '').trim() && (e.offsetWidth || e.offsetHeight));

  const colors = new Set();
  const hues = new Set();
  const failures = [];
  let pureBlack = 0, pureWhite = 0;

  for (const el of els) {
    const cs = getComputedStyle(el);
    const fg0 = parseColor(cs.color);
    if (!fg0) continue;

    const bg = bgOf(el);
    const fg = blend(fg0, bg);
    const ratio = contrast(fg, bg);
    const fs = parseFloat(cs.fontSize) || 16;
    const fw = parseInt(cs.fontWeight, 10) || 400;
    const large = fs >= 24 || (fs >= 18.66 && fw >= 700);
    const min = large ? 3 : 4.5;

    colors.add(`${Math.round(fg.r)},${Math.round(fg.g)},${Math.round(fg.b)}`);
    colors.add(`${Math.round(bg.r)},${Math.round(bg.g)},${Math.round(bg.b)}`);

    const h = hueOf(fg);
    if (h !== null) hues.add(Math.round(h / 30) % 12);

    if (fg0.r === 0 && fg0.g === 0 && fg0.b === 0) pureBlack++;
    if (fg0.r === 255 && fg0.g === 255 && fg0.b === 255) pureWhite++;

    if (ratio < min) {
      failures.push({
        text: el.innerText.trim().slice(0, 30),
        ratio: +ratio.toFixed(2),
        min,
        color: cs.color,
        bg: `rgb(${Math.round(bg.r)},${Math.round(bg.g)},${Math.round(bg.b)})`
      });
    }
  }

  const report = {
    textNodes: els.length,
    uniqueColors: colors.size,
    hueBuckets: hues.size,
    pureBlackText: pureBlack,
    pureWhiteText: pureWhite,
    contrastFailures: failures.length
  };

  console.log('配色自检:', report);
  if (failures.length) console.table(failures.slice(0, 20));
  console.log('判读：hueBuckets > 3 要警惕；contrastFailures 必须为 0；再配合灰度/暗色/色盲检查。');
})();
