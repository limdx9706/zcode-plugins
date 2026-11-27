---
name: gzh-craft
description: 微信公众号排版纪律（无主题）。按每篇文章一次性推导设计系统，负责微信安全 HTML、结构门禁、图片转存与草稿交付；不提供模板库、主题库或固定风格。
---

# gzh-craft：公众号排版纪律

## 0. 这个 skill 是什么

**不是模板库，不是主题库。**

它只保留可迁移的“纪律”：

1. 微信平台红线（什么会被过滤、什么会丢样式）；
2. 设计规范（颜色、字阶、间距、图片、图标、层级）；
3. 结构门禁（本地校验 + 微信官方检测）；
4. 视觉验收（手机宽度、连续色块、对比度、图片裁切）；
5. 交付流程（图片转存、草稿、发布边界）；
6. 通用能力（手机端数据/图表/表格、图片版权、可访问性、中英混排）。

**每次排版，先为这篇文章写一份一次性的 `Design Brief`，再生成 HTML。** 禁止复用上一套配色/版式；主题化会让所有文章千篇一律。

---

## 1. 什么时候用

- 把 Markdown / HTML / Word 稿做成公众号可粘贴 HTML 或草稿箱内容；
- 复制粘贴后样式丢失、图片不显示、结构检测报错；
- 需要一套可重复、但不套模板的生产流程；
- 有数据表/图表/指标卡，需要手机端降级；
- 需要判断图片能不能用、去哪找、怎么避免侵权；
- 需要 alt、缩放、读屏等可访问性检查；
- 需要中英混排/数字/标点规范；
- 需要判断“这篇稿子能不能进草稿箱、发布效果是否合格”。

---

## 2. 工作流（必须按顺序）

### Step 0 · 输入归一化

- Markdown：直接解析。
- HTML：先确认是否内联样式；`<style>`/class/id 必须在 Step 3 展开或删除。
- Word/PDF/纯文本：先转成 Markdown 草稿，确认标题层级、段落、图片位置、列表。
- 图片：收集本地文件路径或 URL；记录每张图的来源/许可/作者、alt、裁切需求、是否含海报文字/二维码/价格、是否含可识别人物/品牌。
- 数据：收集表格/图表/指标卡；记录口径、时间范围、单位、来源；先判断能否用一句话/指标卡/小表，不直接搬表格。
- 可访问性：每张内容图先写 alt 和图注；关键信息不能只存在于图片/颜色/动效里。
- 中英混排：英文/数字/单位/标点按 `references/mixed-typesetting.md` 统一。

### Step 0.5 · 参考调研（每篇必做）

- 找 **2–3 篇同领域头部文章 + 1 篇跨领域文章**。
- 用 `webReader`/`WebFetch` 读正文；需要量 DOM 时才用 Playwright，复用已有后台标签，**不新开标签、不 `bringToFront`**。
- 拆：第一屏、字体、开头三段、分节、段落长度、图片节奏、数据/图表载体、叙事、动效、视觉。
- 如果样本含数据/图表，记录它用什么载体、在手机上怎么降级；如果含图片，记录来源/版权页，不直接搬图。
- 写 `Reference Brief`；只提取结构，不抄文字/画面。
- 按 `references/reference-research.md` 的链接、脚本和 Reference Brief 操作。

### Step 1 · 写一次性 Design Brief

**先写 brief，再写 HTML。** 模板见 `references/design-spec.md` 第 1 节。必须确定：

- 文章意图、读者、语气（3 个形容词）；
- 2–3 个参考（链接或截图），只提取结构/比例/节奏，不复制文字和 Logo；
- 主色 1 个、强调色 1 个、中性色 2 个；
- 字体 1–2 个（公众号优先系统字体）；
- 数据呈现：读者要回答的问题、载体（一句话/指标卡/条形图/小表）、数据点数量、口径/时间/单位/来源；
- 图片来源：客户自有/付费图库/CC0/CC BY；人物/品牌授权；每张图的 alt 与图注；
- 可访问性：320px 不横向滚动、200% 放大、对比度、颜色不唯一；
- 中英混排：空格/标点/数字/单位规则，全篇统一；
- 间距基准（8pt）与段落/分节节奏；
- 版式模型（连续容器、分节方式、图片是否全宽）；
- 图标母题（线性/面性、线宽、尺寸档位）；
- 本篇明确要避免的反模式（至少 3 条）。

> 如果 brief 和上一篇文章“几乎一样”，说明你在套主题。重新从内容和参考推导。

### Step 1.5 · 元数据（标题 / 作者 / 摘要 / 封面）

正文之前先把四项定好，详见 `references/article-anatomy.md`：

- **标题**：`draft/add` 限制 ≤32 字；建议 15–24 字；核心信息放前 7–10 字。
- **作者**：≤16 字；品牌名或作者名，全篇统一。
- **摘要**：≤120 字；建议 60–90 字；不填默认抓正文前 54 字；不是标题复读。
- **封面**：900×383（2.35:1）+ 383×383（1:1）；核心文字/视觉放中央 383×383 安全区；文字 ≤10 字；不放二维码/电话/网址。
- **封面主体**：先定主视觉（产品实拍/场景照/定制字标）；用“实拍 + 底部标题带”或“照片 + 定制字标”；遮住文字仍能认出主体。详见 `references/cover-and-hero.md`。
- **首屏**：350×120 SVG 场景 + 标题块；hero ≤240px；第一段正文进首屏。
- **封面入口**：后台右下“文章设置 → 拖拽或选择封面”；左侧卡片只是预览。
- **API 封面**：`material/add_material` 拿 `media_id` → `draft/add` 的 `thumb_media_id`；需要时传 `cover_info.crop_percent_list`（`2.35_1` / `1_1`）。

### Step 2 · 定版式模型

先画结构，不写 CSS：

```text
紧凑 Hero（350×120 SVG 场景 + 品牌/标题/活动信息）
  ↓
开头三段（场景 → 卡点 → 收获）
  ↓
品牌动机（为什么做这次活动，2–3 句）
  ↓
分节头（胶囊/细线/图标，选一种）
  ↓
产品/内容区块 × N（标题行 → 图 → 说明）
  ↓
规则/信息块（与正文同容器，不用浮动卡片）
  ↓
收尾（金句/品牌）
  ↓
CTA（一个，不重复）
```

硬规则：

- **第一屏**：390×844 下 banner/hero ≤ 约 200–240px；第一段顶部 ≤ 约 450px；430×932 下 Hero ≤ 480px；**第一段正文必须出现在首屏**；首屏主视觉用 350×120 SVG 场景 + 标题块；封面用实拍 + 底部标题带。
- **开头三段**：场景 → 卡点 → 收获；品牌动机后置；不在第一段讲“我们第一次做活动/深耕行业多年”。
- **一个连续背景容器**：外层背景 + 内层内容面板；内部分节用 `padding`，不用 `margin` 制造上下缝隙。
- **不允许浮动卡片**：白卡片浮在另一种底色上、卡片之间露出页面背景 = 断色。
- **产品图全宽**：图直接顶到内容面板两边，不放在带内边距的卡片里。
- **最多两层容器**：页面容器 → 内容面板；不要“卡片里再套卡片”。
- **一个 Hero、一个主 CTA**；分节 2–4 个。
- **节奏**：每段 ≤3 行；每 300 字一个钩子；每 3 屏文字 1 张图；产品图前至少 2–3 行说明。
- **数据块**：一屏最多 1 个图表；表格 ≤3 列；4 列以上转键值卡；图表 ≤4 系列；直接标注，不靠图例/颜色。

详见 `references/article-structure.md`。

### Step 3 · 生成 HTML

- 输出**纯 `<section>` 正文片段**，不要 `<!DOCTYPE>`/`<html>`/`<head>`/`<body>`。
- 所有样式内联；每个可见元素都要有完整 `style`。
- 所有文字节点包 `<span leaf="">文字</span>`（含标题、正文、标签、价格、按钮文案）。
- 禁止：`<style>`、`<script>`、`<div>`、`class`、`id`、`position:fixed/absolute/sticky`、`float`、`@media`、`@keyframes`、`@import`、`display:grid`、CSS 变量、外部字体/CSS。
- 配色按 `references/color.md`：先定角色（canvas/surface/text/primary/accent/border），再定 60-30-10；最多 3 个色相 + 中性；正文对比度 ≥4.5:1；不用纯黑/纯白做正文大底。
- 字体按 `references/typography.md`：1 个字体族 + 3 个字重起步，最多 2 个族；正文 16–17px / 行高 1.8–2.0；一屏 ≤3 个字号、≤3 个字重；强调加粗/颜色/下划线三选一，不叠加。
- 数据按 `references/data-visual.md`：先选载体再画；手机端表格 ≤3 列，4 列以上转键值卡；条形图从 0 开始、排序、直接标数；折线图 ≤4 条、直接标线尾；指标卡 2×2；不用 JS/Canvas/图表库。
- 图片版权按 `references/image-rights.md`：只用客户自有、付费授权、CC0/CC BY；不用搜索图/公众号图/影视截图/竞品图；每张图记录来源/许可/作者；需要署名时写图注。
- 可访问性按 `references/accessibility.md`：每张内容图有 alt，装饰图 `alt=""`；关键结论在正文重复；正文 ≥16px；320px 不横向滚动；颜色不作为唯一信息。
- 中英混排按 `references/mixed-typesetting.md`：汉字与英文之间加空格；中文全角标点、英文短语内半角标点；数字/单位/货币统一；正文不全局加字距。
- 文风按 `references/voice-and-anti-ai.md`：具体、不对称、敢删；不用“不是…而是…”“从…到…”、三元排比和大词；每段至少一个具体名词/数字/动作。
- 图片：`<img src="..." alt="..." style="width:100%;height:auto;display:block;">`（产品/海报全宽）或 `max-width:100%;height:auto;display:block;margin:0 auto`（小图/截图）；补 `data-w` 原始宽度。
- SVG 按 `references/svg-illustration.md` 画：根元素带 `xmlns`/`viewBox`/`width`/`height`/`preserveAspectRatio`；禁止 `id`、`class`、`<defs>`、`url(#…)`、渐变、`filter`、`clipPath`、`mask`、`pattern`、`symbol`、`<use>`、`marker`；`fill`/`stroke`/`stroke-width` 落在每个形状上；墨线用 `currentColor`；静态；细节只给焦点。
- 动效（可选）：先保证静态可读；只用 SVG/SMIL，`begin="touchstart; click"`、`fill="freeze"`、`restart="never"`；禁止 JS/`defs`/`id`/`url(#)`；一个 section 一个主运动。详见 `references/motion.md`。
- 符号/装饰：只保留一个母题（例如星点/细线/圆点），同一篇不要混用多种装饰语言。

### Step 4 · 硬门禁（必须全部通过）

```bash
# 1) 本地合规：禁用项 + span leaf + 半角标点 + 渐变
python3 scripts/validate_gzh_html.py article.html

# 2) 中英混排：汉字-英文缺空格、中文后半角标点、直引号、标点两侧空格
#    默认警告；要硬门禁时加 --strict
python3 scripts/mixed_text_check.py article.html

# 3) 官方结构检测（微信官方实现，Puppeteer）
npx -y verify-article-structure check article.html --json
# 期望：isValid: true；退出码 0

# 4) 字符/大小限制
python3 - <<'PY'
import sys
s=open(sys.argv[1],encoding='utf-8').read()
print('chars',len(s))
assert len(s)<20000, 'content must be < 20000 chars'
PY article.html
```

一键脚本：`scripts/check_all.sh article.html`。

- `validate_gzh_html.py` 有 ERROR 或 WARNING（半角标点、渐变）→ 回去改 HTML，不要绕过。
- `mixed_text_check.py` 有高置信问题 → 逐条改或人工确认；需要硬门禁时加 `--strict`。
- 官方检测 `isValid: false` → 按 `violations[].key` 修：`darkmode-no-gradient`、`line-height`、`width`、`height`、`nest-level` 等。
- 正文超过 2 万字符：先删注释/空白，再删冗余文案；不要靠拆成多篇蒙混。

### Step 5 · 视觉验收

在 320px（最小屏）、390px（公众号常见宽度）、430px（大屏手机）各看一遍：

- **连续性**：从上到下是不是一个容器？有没有白缝/断色？
- **层级**：Hero → 分节 → 产品 → 规则 → 收尾 → CTA，是否一眼能看懂？
- **字阶**：正文 16–17px、行高 1.8–2.0；标题 20–32px；同屏不超过 3 个字号。
- **对比度**：正文文字与背景 ≥ 4.5:1；浅灰小字不要低于 3:1。
- **配色自检**：跑 `scripts/color_audit.js`，`contrastFailures` 必须为 0；灰度截图层级仍在；暗色/色盲模拟通过。
- **字体自检**：跑 `scripts/typography_audit.js`；`familyCount` ≤2、`sizeCount` ≤4、`weightCount` ≤3、`boldCharRatio` ≤0.30；390px 下一行 18–21 字。
- **数据**：320px 下表格/图表不横向溢出；表格 ≤3 列；图表 ≤4 系列；条形图 0 基线；指标卡 2×2；3 秒能说出结论。
- **可访问性**：跑 `scripts/accessibility_audit.js`；`missingAlt`、`genericAlt`、`tablesOver3Cols`、`textUnder11px`、`fixedText`、`horizontalOverflow` 为 0；`textUnder12px` 逐项确认（图表轴/图注 11px 可接受）；`svgWithText` 为 0；数据图表有名称，装饰 SVG 有 `aria-hidden`；灰度/色盲下信息还在。
- **中英混排**：跑 `scripts/mixed_text_check.py`；汉字-英文缺空格、中文后半角标点、直引号、中文标点两侧空格为 0（或已人工确认）。
- **文风**：跑 `scripts/ai_style_check.py`；否定式对仗、虚假范围、空泛总结、大词为 0 或逐条改；朗读一遍，像品牌宣言就重写。
- **图片**：全宽图是否顶边？裁切有没有切到产品/文字？有没有把海报价格/二维码重复进正文？
- **图标**：线宽、尺寸、颜色是否统一？有没有和 emoji 混用？
- **SVG 缩略图**：96px 下仍能读出轮廓和焦点；430px 下细节不吵。
- **主视觉**：至少 1 个自定义 SVG 场景/插画；封面有可识别主体；封面与正文同一套颜色/字体/母题。
- **装饰**：是否只保留一个母题？有没有“每个元素都在说话”？
- **深色模式**：文字背景不要渐变；纯色块在暗色下是否还能读？

不合格就回 Step 2/3 改结构或 token，不要用“再加一个卡片/再加一个图标”掩盖问题。

### Step 6 · 交付

#### 6.1 图片转存（必须）

- 正文图：`POST /cgi-bin/media/uploadimg`（jpg/png，单张 <1MB）→ 返回 `mmbiz.qpic.cn` URL → 替换 HTML 里的 `src`。
- 封面：`POST /cgi-bin/material/add_material?type=image` → `media_id` → 作为 `thumb_media_id`。
- 不允许外链图、base64、本地路径进入最终草稿；微信会过滤外链图。
- 每张内容图 `alt` 已写；公众号后台图片“替代文本/图片描述”已填；交付附 `image-credits.md`（来源/许可/作者/授权）。
- 封面走“封面区 → 换一张 → 从图片库选择 → 上传/选择 → 下一步 → 确认”；通用 `input[type=file]` 只用于正文图；也可用 API `material/add_material`。

#### 6.2 草稿（非复制粘贴的两条主路）

完整步骤、前置条件、成功路径见 `references/delivery.md`。

**路线 A：官方编辑器 JSAPI（无 AppID/Secret）**

1. 正文图必须已是 `mmbiz.qpic.cn` URL；HTML 里不放外链/本地路径。
2. 后台打开图文编辑器，先填标题/作者/摘要。
3. 起本地 CORS 静态服务，或用 `scripts/inject_jsapi.js` 里的方式取 HTML。
4. 在编辑器页面 Console 调：
   ```js
   window.__MP_Editor_JSAPI__.invoke({
     apiName: 'mp_editor_set_content',
     apiParam: { content: html },
     sucCb: r => console.log(r.msg),
     errCb: e => console.error(e)
   });
   ```
5. 校验：`svg` 数量与源文件一致；`img[src*="mmbiz"]` 数量等于正文图片数；`insertFailed` 为 `false`。
6. 点后台“保存为草稿”。
7. 浏览器只在当前 tab 用 `page.goto`；封面/正文/标题/摘要同版后保存；历史版本出现“手动保存”即完成。

可直接用 `scripts/inject_jsapi.js`（含 fetch、注入、校验）。

**路线 B：官方服务端 API（推荐长期/批量化）**

1. `media/uploadimg` 上传正文图 → 替换 `src`；
2. `material/add_material?type=image` 上传封面 → `thumb_media_id`；
3. `draft/add` 建草稿；
4. 认证号可 `freepublish/submit` → `freepublish/get` 取 `article_url`。

可直接用 `scripts/wechat_draft.py`：
```bash
export WECHAT_APPID=wx...
export WECHAT_SECRET=...
python3 scripts/wechat_draft.py \
  --html article.html --title "标题" --author "作者" \
  --digest "摘要" --cover cover.jpg
# 认证号发布会：加 --publish
```

交付只使用上面两条路径；不在交付环节使用复制粘贴。

#### 6.3 发布边界

- 个人主体/未认证账号：只能草稿 + 人工发布，**没有 `freepublish`**（2025-07 起官方回收）。
- 预览：保存后点“预览”，二维码对应 `previewdraft` 链接；短期有效，只用于看封面/排版，不是发布链接。
- 企业认证服务号：可 `freepublish/submit` → `freepublish/get` 取 `article_url`。
- 不要承诺个人号“自动发布/永久链接”；不要用测试号做正式交付。

---

## 3. 平台红线（must）

| 项 | 规则 |
|---|---|
| 标签 | 只用 `<section>`/`<p>`/`<span>`/`<strong>`/`<em>`/`<u>`/`<br>`/`<img>`/`<h3>` 等基础标签；不用 `<div>`、`<style>`、`<script>`、`<iframe>`、`<form>`、`<button>` |
| 样式 | 全部内联；不依赖 `<style>`/class/id；不用 `!important` |
| 布局 | 不用 `position`、`float`、`grid`；`flex` 谨慎，准备 inline-block 降级 |
| 尺寸 | 不写大于容器的固定宽度；不给文字容器 `height:0` 或小于内容的固定高度 |
| 行高 | 不小于字号；正文 1.8–2.0；禁止 `line-height:0` |
| 背景 | 文字背景禁用渐变；纯装饰渐变可以，但容器内不能有文字 |
| 字体 | 优先系统字体；不加载外部字体；`font-family` 最多 2 个 |
| 图片 | 最终稿必须是 `mmbiz.qpic.cn`；正文图 jpg/png <1MB；封面用永久素材 |
| 字符 | 正文 <2 万字符、<1MB；标题 ≤32 字、作者 ≤16 字、摘要 ≤120 字 |
| 标点 | 正文中文用全角；代码/URL/英文专名例外 |
| 表格 | 原生 `table` 可注入但样式可能被清洗；手机端 ≤3 列，4 列以上转卡片；不用 sticky/横向滚动 |
| 图表 | 只用 HTML/SVG/图片；不用 JS/Canvas/图表库；SVG 内不放 `<text>`，标签用 HTML |
| 可访问性 | 内容图必须有 alt；关键信息在正文重复；正文 ≥16px；320px 不横向滚动 |
| 中英混排 | 汉字与英文之间一个半角空格；中文全角标点；数字/单位/货币统一 |

---

## 4. 设计纪律（must / should）

### 4.1 颜色

- **must**：1 个主色 + 1 个强调色 + 2 个中性色；同屏不超过 3 个色相。
- **must**：正文对比度 ≥ 4.5:1；强调色只用于价格/CTA/关键数字。
- **should**：60-30-10（中性底 60、主色 30、强调 10）。
- **must not**：文字背景渐变；彩虹色；每个区块换一种底色。

### 4.2 字体

- **must**：1–2 个字体族；公众号优先 `-apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif`。
- **must**：字阶从 `12/14/16/20/24/32/40` 里选；正文 16–17px；行高 1.8–2.0；标题 1.3–1.5。
- **must not**：正文 <14px；行高 <1.2；一屏超过 3 个字号；全部大写长句。

### 4.3 间距与版式

- **must**：8pt 基准；分节 padding 20/24/32/40；段落间距 12–20。
- **must**：一个连续容器；内部分节用 padding，不用 margin 露底。
- **must**：产品图全宽；小图/截图居中、`max-width:100%`。
- **must not**：浮动卡片、嵌套卡片、卡片之间露白、每段都加边框/阴影。

### 4.4 图片

- **must**：最终稿全部 `mmbiz.qpic.cn`；上传前 jpg/png、<1MB；封面永久素材。
- **must**：产品图优先裁掉海报自带的标题/价格/二维码，避免和正文重复。
- **must**：全宽图顶到容器两边；小图不强行拉伸。
- **should**：统一比例/圆角/说明文字；`data-w` 记录原始宽度。
- **must not**：外链图、base64、本地路径、带二维码的图直接进正文（除非业务必须）。

### 4.5 图标 / SVG

- **must**：一套图标统一 `stroke-width`（建议 1.8）、统一尺寸档（16/20/24）、统一颜色（主色或白色）。
- **must**：简单路径；无渐变、滤镜、`<text>`、外部引用；注入后必须在公众号编辑器里确认 SVG 没被剥离。
- **should**：一个分节头最多 1 个图标；图标承担语义，不做纯装饰堆砌。
- **must not**：SVG/emoji/图片图标混用；不同线宽/颜色混用；每段都放图标。

### 4.6 层级与节奏

- **must**：一个 Hero；2–4 个分节；一个主 CTA。
- **must**：锚点层（最强强调）全文 ≤5 处；标记层（下划线/加粗）每段 1–3 处。
- **should**：密-疏交替；分节头之间留白 ≥24px；收尾前留一口气。
- **must not**：每个元素都强调；每个区块都同样密度；CTA 重复三次以上。

### 4.7 数据

- **must**：一屏最多 1 个图表；表格 ≤3 列、≤7 行；图表 ≤4 系列；条形图 0 基线；直接标注；单位/口径/时间/来源齐全。
- **must**：标题写结论；图表前/后有一句文字结论；关键数据不是只存在于图片里。
- **must not**：4 列以上硬塞；饼图 >4 块；3D；双 Y 轴；颜色唯一区分；截图表格。

### 4.8 可访问性

- **must**：内容图 `alt`；装饰图 `alt=""`；装饰 SVG `aria-hidden="true"`；正文 ≥16px；对比度 ≥4.5:1；320px 不横向滚动；颜色不唯一。
- **must**：关键结论在图注/正文重复；表格有 `<th>`；200% 放大不裁字。
- **must not**：关键信息只在图片/颜色/动效里；固定高度裁字；无限动画。

### 4.9 中英混排

- **must**：汉字与英文之间一个半角空格；中文全角标点；英文短语内半角标点；数字/单位/货币统一。
- **must**：正文不全局加字距；英文标签字距单独设置；品牌名按官方写法。
- **must not**：半角逗号/句号代替中文标点；直引号；全篇 `letter-spacing` >1px；全角英文/数字。

### 4.10 主视觉

- **must**：封面有主体（产品实拍/场景照/定制字标）；正文至少 1 个自定义 SVG 场景；封面与正文同一套颜色/字体/母题。
- **must**：封面先做 2.35:1 + 1:1；核心文字在中央 383×383 安全区；封面文字 ≤10 字。
- **should**：产品文用“实拍 + 底部标题带”；首屏 SVG 350×120；96px 缩略图仍能认出主体。

---

## 5. 反模式（出现即打回）

1. 复用上一套配色/版式（主题化）。
2. 白卡片浮在米色/浅蓝底上，卡片间露出页面背景。
3. 卡片里再套卡片（产品图放卡片、外面再一圈边框）。
4. 文字背景渐变（`darkmode-no-gradient`）。
5. `line-height:0` 或 `font-size:0` 没给子级显式行高。
6. 正文图用外链/base64/本地路径。
7. 海报价格/二维码/活动文案和正文重复。
8. 图标线宽/尺寸/颜色不统一，或 SVG 和 emoji 混用。
9. 一屏 4 种以上字号/颜色。
10. 正文超过 2 万字符还硬塞。
11. 4 列以上表格硬塞进 350px；图表用颜色当唯一区分。
12. 图片没有 alt/来源/授权，或关键信息只在图里。
13. 中英混排缺空格、中文句子里半角标点、直引号。
14. 指标卡超过 4 个/一屏多个图表，读者不知道看哪里。

---

## 6. 交付清单

- [ ] Design Brief 已写，且不是上一套的复制。
- [ ] 连续容器，无白缝/断色。
- [ ] 所有文字包 `<span leaf="">`。
- [ ] `validate_gzh_html.py` 0 ERROR / 0 WARNING。
- [ ] 表格 ≤3 列；图表 ≤4 系列；条形图 0 基线；指标卡 ≤4 个。
- [ ] 每张内容图有 alt；装饰图 `alt=""`；关键结论在正文重复。
- [ ] 图片来源/许可/作者已记录；需要署名已写。
- [ ] 中英混排检查通过；汉字-英文空格、全角标点、数字/单位统一。
- [ ] 320px 无横向滚动；200% 放大不裁字。
- [ ] `verify-article-structure` `isValid: true`。
- [ ] 正文 <20,000 字符、<1MB。
- [ ] 图片全部 `mmbiz.qpic.cn`，封面 `thumb_media_id` 已设置。
- [ ] 320px / 390px / 430px 手机宽度看过；深浅色都能读。
- [ ] 草稿已保存；个人号未承诺发布，认证号才走 `freepublish`。

---

## 7. 文件

- `references/design-spec.md` — 设计规范与 Design Brief 模板。
- `references/color.md` — 配色方法论：角色、60-30-10、OKLCH 明度阶、对比度/色盲/暗色自检。
- `references/typography.md` — 字体/字重/字号/强调/中文排版方法论。
- `references/data-visual.md` — 手机端数据/图表/表格：载体选择、画法、公众号实现、降级阶梯。
- `references/image-rights.md` — 图片版权/来源：授权优先级、图库许可、高风险清单、授权记录。
- `references/accessibility.md` — 可访问性：alt、对比度、缩放、读屏、图表/表格、动效。
- `references/mixed-typesetting.md` — 中英混排：空格、标点、数字/单位、字号/字距。
- `references/voice-and-anti-ai.md` — 去 AI 味：10 个特征、10 个动作、改写流程与自检。
- `references/reference-research.md` — 写稿前的参考文章调研流程与 Reference Brief。
- `references/article-structure.md` — 文章结构：第一屏、开头三段、SCQA、300 字钩子、图文节奏。
- `references/motion.md` — SVG/SMIL 动效：边界、语法、叙事规则、验收。
- `references/article-anatomy.md` — 页面解剖：标题/作者/摘要/封面/正文 + 封面上传步骤。
- `references/cover-and-hero.md` — 封面/首屏成功配方：实拍+标题带、照片+字标、SVG 场景、后台换封面顺序。
- `references/svg-illustration.md` — 公众号 SVG 标准与绘制方法：禁用项、网格、细节阶梯、线宽层级、主题适配。
- `references/platform-rules.md` — 微信平台/接口/限制细节。
- `references/delivery.md` — 非复制粘贴交付：官方 API / 官方编辑器 JSAPI。
- `references/review-checklist.md` — 逐项验收清单。
- `scripts/validate_gzh_html.py` — 本地合规校验（禁用项、span leaf、标点、渐变）。
- `scripts/check_all.sh` — 本地校验 + 中英混排 + 字符数 + 官方结构检测。
- `scripts/color_audit.js` — 浏览器配色自检：颜色数、色相桶、对比度失败项。
- `scripts/typography_audit.js` — 字体自检：字体族/字号/字重数量、加粗占比、每行字数。
- `scripts/accessibility_audit.js` — 可访问性自检：alt、表格列数、小字、固定高度裁字、横向溢出、SVG 标签、无限动画。
- `scripts/mixed_text_check.py` — 中英混排自检：汉字-英文空格、半角标点、直引号、标点两侧空格。
- `scripts/ai_style_check.py` — 去 AI 味自检：否定式对仗、虚假范围、空泛总结、大词、句长/段长节奏。
- `scripts/inject_jsapi.js` — 浏览器 Console 注入脚本（JSAPI → 草稿）。
- `scripts/wechat_draft.py` — 官方 API：图片转存 + 封面 + 草稿/发布。
- `scripts/wrap_preview.py` — 生成带“复制到公众号”按钮的预览页。
- `assets/preview-template.html` — 预览外壳。
