# 微信平台规则与接口

本文件是 `gzh-craft` 的平台事实层。所有“must”以微信官方文档为准。

---

## 1. HTML / CSS 兼容

### 1.1 可用

- 标签：`section`、`p`、`span`、`strong`、`b`、`em`、`i`、`u`、`br`、`img`、`h1`–`h6`（建议用 `h3`）、`blockquote`、`ul/ol/li`、`table/thead/tbody/tr/td/th`、`pre/code`、`hr`、`a`（外链受限）、`svg`（谨慎）。
- 样式：`font-size`、`font-weight`、`line-height`、`color`、`background-color`、`margin`、`padding`、`border`、`border-radius`、`text-align`、`letter-spacing`、`display:flex`（有限）、`box-shadow`（少量）。
- 单位：px / em；避免 rem/vw/vh（公众号内不稳定）。

### 1.2 禁用/会被清洗

| 项 | 后果 | 替代 |
|---|---|---|
| `<style>` | 整块删除 | 全部内联 style |
| `<script>` | 删除 | 不用 JS |
| `class` / `id` | 样式失效/被剥离 | 内联 style |
| `position: fixed/absolute/sticky` | 被删除，依赖它的定位失效 | 用文档流/`flex`/`inline-block` |
| `float` | 不支持 | `inline-block`/`flex` |
| `@media` / `@keyframes` / `@import` | 不支持 | 不用 |
| `display:grid` | 不支持 | `display:flex` 或 `inline-block` |
| CSS 变量 `var(--x)` | 不支持 | 写死值 |
| 外部字体/CSS | 不加载 | 系统字体 |
| `<div>` | 可能被改写 | `<section>` |
| `<iframe>/<form>/<button>/<video>/<audio>` | 不支持/被清洗 | 用图片/GIF 或公众号组件 |
| `!important` | 破坏平台样式/暗色模式 | 不用 |

### 1.3 `span leaf` 规则

**所有文字节点必须包 `<span leaf="">文字</span>`。** 这是粘贴后样式不丢失的关键。

- 标题、正文、标签、价格、按钮文案、说明文字都要包。
- 嵌套时：外层带样式的 `<span style="...">` 内再包 `<span leaf="">文字</span>`。
- 空装饰容器内放 `<span leaf=""><br></span>`。
- 代码区/纯英文/URL 也建议包；校验器会检查中文文本是否被包。

### 1.4 表格、图表与可访问性

- `<table>` 可以注入，但复制/第三方编辑器可能打乱；手机端 **≤3 列**，4 列以上转 `section` 键值卡；不要依赖 `overflow-x:auto`、`position:sticky`。
- 图表只用 HTML/SVG/图片；不用 JS/Canvas/图表库；SVG 内不要 `<text>`，标签用 HTML 文本。
- 图表图片用 2x PNG，`alt` 写“图名 + 结论 + 时间范围”；正文重复结论，关键数据另给文字/表。
- `alt` 可能被微信剥离；内容图仍要写 `alt`，并在图注/正文重复关键信息。
- 正文 ≥16px；数据表/图注 ≥11–12px；320px 不横向滚动；文字容器不要固定高度/`overflow:hidden`。
- 动效只做增强：`begin="touchstart; click"`、`fill="freeze"`、`restart="never"`；不要无限循环。

---

## 2. 内容结构检测

微信编辑器会做“内容结构检测”，官方实现是：
`https://github.com/wechatjs/verify-article-structure-spec`

### 2.1 高频规则与修法

| 规则 key | 触发 | 修法 |
|---|---|---|
| `darkmode-no-gradient` | 文字背景使用 `linear/radial/conic-gradient` | 改成纯色 `background-color`；渐变只放在无文字装饰层 |
| `line-height` / `line-height-overlapping` | 行高过小，多行文字可能重叠 | 正文 1.8–2.0；标题 1.3–1.5；删除 `line-height:0`；`font-size:0` 的父级要给子级显式 `line-height` |
| `width` | 固定宽度导致溢出/居中不一致 | `width:100%`/`max-width:100%`；图片加 `data-w` |
| `height` / `height-nodisplay` | `height:0` 且有文字，或固定高度裁切内容 | 不设固定高度；用 `min-height`/`auto` |
| `nest-level` | 同标签/同样式/单子节点连续嵌套过深 | 拍平冗余嵌套；≤10 层 |
| `text-align` | `start/end` 与实际对齐冲突 | 用 `left/center/right` |
| `pre` | 普通段落用 `<pre>` | 代码块才用 `pre`，并加 `overflow-x:auto` |
| `opacity` | `img opacity:0` + SVG 背景图叠放 | 不用这种“假图片” |
| `darkmode-low-contrast` | 暗色下对比度太低 | 提高对比度；避免纯黑/纯白极端 |

### 2.2 官方检测 CLI

```bash
npx -y verify-article-structure check article.html --json
# 退出码：0 通过 / 1 有违规 / 2 执行异常
```

- 需要 Puppeteer/Chromium；macOS 可指定：
  `PUPPETEER_EXECUTABLE_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"`
- 输出 `{ isValid, violations:[{key,message,items}] }`。
- 官方 CLI 未实现 `font-family`、`span[leaf]`、`nodeleaf` 等规则，所以**本地 `validate_gzh_html.py` + 官方 CLI 两道都要过**。

---

## 3. 内容与字段限制

| 项 | 限制 |
|---|---|
| 正文 `content` | <20,000 字符、<1MB；去 JS；外链图片会被过滤 |
| 标题 | ≤32 字（建议 ≤24） |
| 作者 | ≤16 字 |
| 摘要 `digest` | ≤120 字；不填默认抓正文前 54 字 |
| 阅读原文 `content_source_url` | ≤1KB；每条图文一个 |
| 封面 `thumb_media_id` | 必须是永久素材 `media_id` |
| 正文图 | jpg/png，单张 <1MB，`media/uploadimg` 返回 `mmbiz.qpic.cn` URL |
| 素材库 | 永久图片上限 10 万张；`uploadimg` 不占额度 |

---

## 4. 图片接口

### 4.1 正文图

```http
POST https://api.weixin.qq.com/cgi-bin/media/uploadimg?access_token=ACCESS_TOKEN
Content-Type: multipart/form-data
字段：media=@image.jpg
```

返回：

```json
{"url":"http://mmbiz.qpic.cn/...","errcode":0,"errmsg":"ok"}
```

- 仅 jpg/png，<1MB；错误码 40005（格式）、40009（尺寸）。
- 不占永久素材额度。
- 拿到 URL 后替换 HTML 里所有 `<img src>`。

### 4.2 封面

```http
POST https://api.weixin.qq.com/cgi-bin/material/add_material?access_token=ACCESS_TOKEN&type=image
Content-Type: multipart/form-data
字段：media=@cover.jpg
```

返回 `{"media_id":"...","url":"..."}`；`media_id` 作为 `thumb_media_id`。

- 图片 ≤10MB，支持 bmp/png/jpeg/jpg/gif。
- 封面必须是永久素材。

---

## 5. 草稿与发布

### 5.1 新增草稿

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

返回 `{"media_id":"..."}`。**不返回链接。**

### 5.2 发布（仅认证）

```http
POST /cgi-bin/freepublish/submit   {"media_id":"..."}   → {"publish_id":"..."}
POST /cgi-bin/freepublish/get      {"publish_id":"..."} → publish_status=0 + article_url
```

- `publish_status`：0 成功、1 发布中、2 原创失败、3 常规失败、4 审核不通过、5 用户删除、6 系统封禁。
- `errcode=0` 只代表任务提交成功，不代表发布成功；必须轮询 `freepublish/get` 或等 `PUBLISHJOBFINISH`。
- 个人主体/未认证账号：2025-07 起被回收 `freepublish` 权限；只能草稿 + 人工发布。
- 认证服务号：可发布并取 `article_url`。

### 5.3 预览

- `mass/preview` 把图文消息发给指定微信号，不返回 URL；仅认证号可用。
- 草稿临时链接：`draft/get` 返回的 `url`，官方称“草稿的临时链接”，有效期以平台为准。

---

## 6. 官方编辑器 JSAPI（无 AppID/Secret 的交付路径）

浏览器已登录公众号后台、打开图文编辑器时，页面存在：

```js
window.__MP_Editor_JSAPI__
```

调用：

```js
window.__MP_Editor_JSAPI__.invoke({
  apiName: 'mp_editor_set_content',
  apiParam: { content: '<section>...</section>' },
  sucCb: r => console.log(r.msg),
  errCb: e => console.error(e)
});
```

- 成功返回“文章内容设置成功”。
- 然后点后台“保存为草稿”。
- 图片不会自动上传：正文里必须已经是 `mmbiz.qpic.cn` URL，否则会出现“内容插入失败”。
- 这是页面级官方接口，不是 CLI；仍受账号登录态和页面改版影响。

---

## 7. 账号权限速查

| 能力 | 个人订阅号 | 企业未认证 | 企业认证订阅号 | 认证服务号 |
|---|---|---|---|---|
| 后台草稿/手动发表 | ✔ | ✔ | ✔ | ✔ |
| `draft/add` | ✔ | ✔ | ✔ | ✔ |
| `media/uploadimg` | ✔ | ✔ | ✔ | ✔ |
| `material/add_material` | ✔ | ✔ | ✔ | ✔ |
| `freepublish/submit` | ✘ | ✘ | 仅认证 | ✔ |
| `freepublish/get` | ✘ | ✘ | 仅认证 | ✔ |
| `mass/preview` | ✘ | ✘ | 仅认证 | 仅认证 |
| `mass/sendall` | ✘ | ✘ | 仅认证 | 仅认证 |

**不要把“草稿能建”当成“能发布”。**

---

## 8. 链接类交付的边界

- 135/秀米链接是**预览页**，不是公众号文章链接；**不能直接导入公众号**。
- 公众号后台原生没有“贴 URL 抓正文”；看到的“导入文章链接”通常是 135/秀米/壹伴插件加的。
- 能进公众号的只有三条：复制粘贴、插件注入、授权同步（第三方平台 → 草稿箱）。
- 公众号文章永久链接只有发布后才有：`freepublish/get` 的 `article_url`。
- 交付时把“审阅链接”和“公众号文章链接”分开说，避免客户误解。

---

## 9. 错误码

| 错误 | 原因 | 处理 |
|---|---|---|
| 40164 | 出口 IP 不在白名单 | 加固定出口 IP |
| 48001 | 账号无接口权限 | 查接口权限；个人号发布类必然无 |
| 40007 | 封面 media_id 无效/不是永久素材 | 用 `add_material` 的 `media_id` |
| 45009 | 日额度用尽 | 缓存 token；分批 |
| 45166 | content 为空/超限/格式异常 | <2 万字符、<1MB；先过校验 |
| 53503/53504/53505 | 发布检查/需官网保存 | 回后台按提示修 |
