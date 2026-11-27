# 交付：把 HTML 送进公众号草稿箱

## 0. 路径选择

| 条件 | 使用路径 |
|---|---|
| 有 AppID/AppSecret，且运行机器出口 IP 在公众号后台白名单 | **官方 API**（首选） |
| 只有公众号后台浏览器登录态 | **官方编辑器 JSAPI** |

两条路径都只负责“建草稿”。发布是独立能力：个人主体/未认证账号只能草稿 + 人工发布；企业认证服务号才可 `freepublish`。

---

## 1. 共同前置

- HTML 已通过 `scripts/validate_gzh_html.py` 和 `verify-article-structure`；
- 正文 <20,000 字符、<1MB；
- 正文图全部是 `mmbiz.qpic.cn` URL；
- 标题 ≤32 字、作者 ≤16 字、摘要 ≤120 字；
- 封面已按 2.35:1（900×383）和 1:1（383×383）准备好。

---

## 2. 官方 API（首选）

### 2.1 取 access_token

```http
GET https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid=APPID&secret=SECRET
```

返回 `access_token`、`expires_in`。缓存复用，过期前刷新。

### 2.2 上传正文图

```http
POST https://api.weixin.qq.com/cgi-bin/media/uploadimg?access_token=ACCESS_TOKEN
Content-Type: multipart/form-data
字段：media=@body.jpg
```

返回：

```json
{"url":"http://mmbiz.qpic.cn/...","errcode":0,"errmsg":"ok"}
```

图片要求：jpg/png，单张 <1MB。用返回 URL 替换 HTML 里所有 `<img src>`。

### 2.3 上传封面

```http
POST https://api.weixin.qq.com/cgi-bin/material/add_material?access_token=ACCESS_TOKEN&type=image
Content-Type: multipart/form-data
字段：media=@cover.jpg
```

返回：

```json
{"media_id":"...","url":"..."}
```

`media_id` 作为 `draft/add` 的 `thumb_media_id`。

### 2.4 建草稿

```http
POST https://api.weixin.qq.com/cgi-bin/draft/add?access_token=ACCESS_TOKEN
{
  "articles": [{
    "title": "标题",
    "author": "作者",
    "digest": "摘要",
    "content": "<section>...</section>",
    "content_source_url": "https://...",
    "thumb_media_id": "永久素材 media_id",
    "need_open_comment": 0,
    "only_fans_can_comment": 0
  }]
}
```

返回 `{"media_id":"..."}`。

### 2.5 发布（仅认证）

```http
POST /cgi-bin/freepublish/submit   {"media_id":"草稿 media_id"}
→ {"publish_id":"..."}

POST /cgi-bin/freepublish/get      {"publish_id":"..."}
→ publish_status=0 时 article_detail.item[].article_url
```

`errcode=0` 只代表任务提交成功；必须轮询 `publish_status` 到 0。

### 2.6 回读验证

```http
POST /cgi-bin/draft/get   {"media_id":"..."}
```

确认标题、作者、摘要、封面、正文、图片 URL 均正确。

### 2.7 一键脚本

```bash
export WECHAT_APPID=wx...
export WECHAT_SECRET=...

python3 scripts/wechat_draft.py \
  --html article.html \
  --title "标题" \
  --author "作者" \
  --digest "摘要" \
  --cover cover.jpg
```

认证号发布：

```bash
python3 scripts/wechat_draft.py ... --publish
```

脚本会完成：正文图上传并替换 → 封面上传 → `draft/add` →（可选）`freepublish`。

---

## 3. 官方编辑器 JSAPI（无凭证）

### 3.1 准备正文图

正文图必须先上传为 `mmbiz.qpic.cn` URL。

在公众号后台编辑器：
1. 工具栏“图片 → 本地上传”；
2. 选图；
3. 从 `filetransfer?action=upload_material` 响应里取 `cdn_url`；
4. 用 `cdn_url` 替换 HTML 的 `src`。

### 3.2 填标题/作者/摘要

在编辑器中填：
- 标题；
- 作者；
- 摘要（文章设置 → 摘要）。

### 3.3 注入正文

在编辑器页面 Console 执行：

```js
const html = await fetch('http://127.0.0.1:8766/article.html', {cache:'no-store'}).then(r => r.text());

await new Promise((resolve) => {
  window.__MP_Editor_JSAPI__.invoke({
    apiName: 'mp_editor_set_content',
    apiParam: { content: html },
    sucCb: r => { console.log('OK', r.msg); resolve(); },
    errCb: e => { console.error('ERR', e); resolve(); }
  });
});
```

或使用 `scripts/inject_jsapi.js`。

### 3.4 校验

```js
const body = [...document.querySelectorAll('.ProseMirror')].pop();
console.log({
  textLen: body.innerText.length,
  svg: body.querySelectorAll('svg').length,
  mmbizImgs: [...body.querySelectorAll('img')].filter(i => i.src.includes('mmbiz.qpic.cn')).length,
  insertFailed: [...document.querySelectorAll('*')].some(e => (e.innerText||'').includes('内容插入失败'))
});
```

要求：
- `svg` 数量与源文件一致；
- `mmbizImgs` 数量等于正文图片数；
- `insertFailed` 为 `false`。

### 3.5 保存草稿

点后台“保存为草稿”。左侧“历史版本”出现“手动保存”即完成。

---

## 4. 封面

### 4.1 UI

1. 文章设置 → 拖拽或选择封面；
2. 从图片库选择；
3. 选本地封面图；
4. 编辑封面：2.35:1（消息列表）+ 1:1（转发卡片和公众号主页）；
5. 确认；
6. 保存为草稿。

### 4.2 API

- 封面先 `material/add_material?type=image` 拿 `media_id`；
- `draft/add` 的 `thumb_media_id` 使用该 `media_id`；
- 需要指定裁剪时传 `cover_info.crop_percent_list`，`ratio` 仅支持 `2.35_1`、`1_1`。

---

## 5. 验证清单

- [ ] 正文 <20,000 字符、<1MB；
- [ ] 所有正文图是 `mmbiz.qpic.cn`；
- [ ] 封面 `thumb_media_id` 已设置；
- [ ] 标题/作者/摘要已写入；
- [ ] 每张内容图 alt 已写；公众号后台“替代文本/图片描述”已填；
- [ ] 图片来源/许可/作者清单（`image-credits.md`）已随交付给客户；
- [ ] 草稿回读内容正确；
- [ ] 后台预览通过。

---

## 6. 浏览器操作顺序（当前 tab）

封面与首屏的具体配方见 `references/cover-and-hero.md`。

### 6.1 进入编辑器

1. 当前 tab 直接 `page.goto(editorUrl)`；整个流程只保留一个后台 tab。
2. 所有导航都用当前 tab 的 `page.goto`；不点会开新窗口的链接。
3. 编辑器加载后，先填标题/作者/摘要，再注入正文。

### 6.2 注入正文

1. 本地静态服务提供正文 HTML。
2. 调 `mp_editor_set_content`。
3. 校验 `svg` 数、`mmbiz` 图数、`insertFailed=false`。

### 6.3 换封面

1. hover 封面区 → 点“换一张”（`.js_chooseCover`）。
2. 点“从图片库选择”（`.js_imagedialog`）；弹层被设置面板压住时，对 `<a>` 和父 `<li>` 派发 `MouseEvent('click', {bubbles:true})`。
3. 图片库内点“上传文件”，或对隐藏的 `input[type=file][accept*="bmp"]` 用 `setInputFiles`；等“上传成功”。
4. 选中新图 → “下一步” → “确认”。
5. 校验 `.js_cover_preview_new` 的 `background-image` 是新图；正文 `mmbiz` 图数不变。

### 6.4 保存与回读

1. 确认标题/作者/摘要/正文/封面来自同一版。
2. 点可见的“保存为草稿”按钮。
3. 等历史版本出现“手动保存”或页面出现“已保存”。
4. 回读：标题、摘要、正文 `svg`/`mmbiz` 数、封面 URL。

### 6.5 预览分享链接

1. 保存草稿后点“预览”。
2. 弹窗显示“使用微信扫码预览”；二维码对应 `previewdraft` 链接。
3. 导出链接：截二维码 → `cv2.QRCodeDetector().detectAndDecode()` 得到 URL；或微信扫码后转发预览消息。
4. 预览链接短期有效，只用于查看封面和排版，不是发布后的永久链接。
5. 个人号发布后才有永久文章链接；认证号才走 `freepublish` 取 `article_url`。
