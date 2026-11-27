// gzh-craft · 字体自检（浏览器 Console）
// 用法：打开文章预览页，DevTools Console 整段粘贴回车。
// 输出：字体族/字号/字重数量、加粗字符占比、每行约多少字。

(() => {
  const els = [...document.querySelectorAll('p,span,h1,h2,h3,h4,li,a,strong,em')]
    .filter(e => (e.innerText || '').trim() && (e.offsetWidth || e.offsetHeight));

  const familyOf = (ff) =>
    String(ff || '').split(',')[0].replace(/["']/g, '').trim();

  const families = {};
  const sizes = {};
  const weights = {};
  let totalChars = 0;
  let boldChars = 0;

  for (const el of els) {
    const cs = getComputedStyle(el);
    const text = el.innerText.trim();
    const fam = familyOf(cs.fontFamily);
    const size = cs.fontSize;
    const weight = cs.fontWeight;
    const inHeading = !!el.closest('h1,h2,h3,h4');

    families[fam] = (families[fam] || 0) + 1;
    sizes[size] = (sizes[size] || 0) + 1;
    weights[weight] = (weights[weight] || 0) + 1;

    if (!inHeading) {
      totalChars += text.length;
      if (parseInt(weight, 10) >= 600) boldChars += text.length;
    }
  }

  const bodyP = [...document.querySelectorAll('p')]
    .find(p => (p.innerText || '').trim().length > 20);
  let charsPerLine = null;
  if (bodyP) {
    const cs = getComputedStyle(bodyP);
    const w = bodyP.getBoundingClientRect().width;
    const fs = parseFloat(cs.fontSize) || 16;
    charsPerLine = +(w / fs).toFixed(1);
  }

  const report = {
    textNodes: els.length,
    familyCount: Object.keys(families).length,
    families: Object.keys(families),
    sizeCount: Object.keys(sizes).length,
    sizes: Object.keys(sizes).sort((a, b) => parseFloat(a) - parseFloat(b)),
    weightCount: Object.keys(weights).length,
    weights: Object.keys(weights).sort((a, b) => parseInt(a, 10) - parseInt(b, 10)),
    boldCharRatio: totalChars ? +(boldChars / totalChars).toFixed(2) : 0,
    approxCharsPerLine: charsPerLine
  };

  console.log('字体自检:', report);
  console.table(Object.entries(sizes).map(([size, count]) => ({ size, count })));
  console.table(Object.entries(weights).map(([weight, count]) => ({ weight, count })));
  console.log('判读：familyCount>2、sizeCount>4、weightCount>3、boldCharRatio>0.30 要警惕；approxCharsPerLine 应在 18–21（17px/350px）。');
})();
