// gzh-craft · 官方编辑器 JSAPI 注入脚本
// 用法：
// 1. 公众号后台打开图文编辑器（已登录）；
// 2. 正文图必须已经是 mmbiz.qpic.cn URL；
// 3. 起本地 CORS 静态服务（见 SKILL.md / references/delivery.md），把下面 URL 改成你的 HTML；
// 4. 打开 DevTools Console，整段粘贴回车；
// 5. 看到“文章内容设置成功”后，点后台“保存为草稿”。

(async () => {
  const GZH_HTML_URL = 'http://127.0.0.1:8766/article.html'; // ← 改成你的 HTML

  if (!window.__MP_Editor_JSAPI__) {
    console.error('没有找到 __MP_Editor_JSAPI__：请确认当前页是公众号图文编辑器，并已登录。');
    return;
  }

  const html = await fetch(GZH_HTML_URL, { cache: 'no-store' }).then(r => {
    if (!r.ok) throw new Error('fetch failed: ' + r.status);
    return r.text();
  });

  console.log('HTML chars:', html.length);
  if (html.length >= 20000) {
    console.warn('超过 20,000 字符，公众号可能拒绝；先压缩注释/空白。');
  }

  const result = await new Promise((resolve) => {
    let done = false;
    const finish = v => { if (!done) { done = true; resolve(v); } };

    window.__MP_Editor_JSAPI__.invoke({
      apiName: 'mp_editor_set_content',
      apiParam: { content: html },
      sucCb: r => finish({ ok: true, msg: r && r.msg }),
      errCb: e => finish({ ok: false, error: e })
    });

    setTimeout(() => finish({ ok: false, timeout: true }), 20000);
  });

  console.log('inject result:', result);

  const bodies = [...document.querySelectorAll('.ProseMirror')];
  const body = bodies[bodies.length - 1];
  if (body) {
    const imgs = [...body.querySelectorAll('img')];
    console.log('verify:', {
      textLen: body.innerText.length,
      svg: body.querySelectorAll('svg').length,
      mmbizImgs: imgs.filter(i => i.src.includes('mmbiz.qpic.cn')).length,
      emptyImgs: imgs.filter(i => !i.src).length,
      insertFailed: [...document.querySelectorAll('*')].some(e => (e.innerText || '').includes('内容插入失败'))
    });
  }

  console.log('下一步：点后台「保存为草稿」。');
})();
