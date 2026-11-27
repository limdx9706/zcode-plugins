# 参考调研：操作手册

目标：每篇写稿前，用 30–60 分钟拆 2–3 篇同领域头部文章 + 1 篇跨领域文章，得到**可执行参数**，不是写观后感。

---

## 1. 找文章：打开哪些链接

### 1.1 百度站内搜索（首选）

```text
https://www.baidu.com/s?wd=site%3Amp.weixin.qq.com%20<关键词>
```

操作：

1. 关键词 = 品类词 + 场景词，例如：
   - `牙膏 测评`
   - `口腔护理 好物`
   - `漱口水 推荐`
   - `产品发布 公众号`
2. 看结果里的标题、日期、账号；优先近 6 个月、头部账号。
3. 点开 2–3 篇；文章被删就换下一篇。
4. 只以 `mp.weixin.qq.com` 原文为准，不用百度快照/二手截图。

### 1.2 搜狗微信搜索（找账号）

```text
https://weixin.sogou.com/weixin?type=2&query=<账号名或关键词>
```

操作：

1. 搜账号名，找该账号最近文章；搜品类词，找同领域。
2. 结果是跳转链接；点开后确认域名是 `mp.weixin.qq.com`。
3. 搜狗索引可能偏旧；找不到近 6 个月的，换百度或行业榜单。

### 1.3 行业榜单/账号

- 新榜、西瓜数据（如可访问）：找同品类阅读榜。
- 直接搜「账号名 + 文章/推文/拆解」。
- 跨领域样本：视觉创意、健康科普、产品发布、情感观点、商业幽默，各选 1 个头部账号。

---

## 2. 读文章：怎么打开、怎么不抢焦点

### 2.1 只读正文（首选）

- 用 `webReader` / `WebFetch` 打开 `mp.weixin.qq.com` 原文 URL。
- 不在浏览器里开新标签，不 `bringToFront`。
- 记录：标题、账号、日期、正文、图片 URL。

### 2.2 必须量 DOM 时

- 用 Playwright 复用**已有后台标签**；不要 `browser_tabs new`，不要 `bringToFront`。
- 设置视口 **390×844**（手机宽度）。
- 打开文章 URL，等待 2–3 秒。
- 执行第 3 节脚本。

---

## 3. 测量脚本（复制即用）

在文章页 Console 执行：

```js
// 视口先设为 390×844
const content = document.querySelector('#js_content');
if (!content) throw new Error('不是文章页/文章已删除');

const ps = [...content.querySelectorAll('p')]
  .map(p => (p.innerText || '').trim())
  .filter(Boolean);
const firstP = [...content.querySelectorAll('p')]
  .find(p => (p.innerText || '').trim());
const firstImg = content.querySelector('img');
const cs = firstP ? getComputedStyle(firstP) : null;
const pr = firstP ? firstP.getBoundingClientRect() : null;
const ir = firstImg ? firstImg.getBoundingClientRect() : null;

console.log({
  title: (document.querySelector('#activity-name')?.innerText || '').trim(),
  author: (document.querySelector('#js_name')?.innerText || '').trim(),
  textLen: (content.innerText || '').replace(/\s+/g, ' ').trim().length,
  paraCount: ps.length,
  avgParaLen: ps.length
    ? Math.round(ps.reduce((a, b) => a + b.length, 0) / ps.length)
    : 0,
  firstPTop: pr ? Math.round(pr.top) : null,
  firstPHeight: pr ? Math.round(pr.height) : null,
  firstImg: ir ? {
    top: Math.round(ir.top),
    width: Math.round(ir.width),
    height: Math.round(ir.height)
  } : null,
  fontSize: cs?.fontSize,
  lineHeight: cs?.lineHeight,
  contentWidth: cs?.width,
  imgCount: content.querySelectorAll('img').length,
  first5: ps.slice(0, 5)
});
```

### 3.1 怎么读这些数

| 指标 | 合格参考 | 不合格信号 |
|---|---|---|
| `firstPTop` | ≤450 | >600：首屏全是图/海报 |
| `firstImg.height` | 180–240 | >400：banner 太大 |
| `fontSize` | 16–17px | <15px：手机偏小 |
| `lineHeight` | ≥1.8×字号 | <1.6×字号：挤 |
| `avgParaLen` | 35–60 字 | >80 字：大段文字 |
| `imgCount` / `textLen` | 2000 字 2–4 图 | 连续 3 张图无文字 |

---

## 4. 记录什么：Reference Brief

```markdown
# Reference Brief

## 样本
1. 账号 / 标题 / 日期 / 链接：
2. 账号 / 标题 / 日期 / 链接：
3. 账号 / 标题 / 日期 / 链接：
4. 跨领域：账号 / 标题 / 链接：

## 封面
- 主体（实拍/场景/定制字标）：
- 标题位置（顶部/底部标题带/中央/无文字）：
- 2.35:1 与 1:1 裁剪后主体/标题是否完整：
- 颜色/字体/母题：

## 第一屏
- banner/hero 高度：
- 第一段顶部：
- 首屏能看到：

## 字体
- 正文：__px / 行高 __
- 标题：__px
- 内容宽度 / 左右边距：

## 开头
- 第 1 段：
- 第 2 段：
- 第 3 段：
- 钩子类型：场景 / 问题 / 数据 / 故事 / 判断

## 结构
- 分节数：
- 段落数 / 平均段长：
- 图片数 / 位置 / 来源/版权页：
- 小标题形式：行内加粗 / 胶囊 / 细线

## 数据 / 图表
- 载体（指标卡 / 条形图 / 折线图 / 小表 / 图）：
- 手机端降级：
- 单位 / 口径 / 来源：

## 叙事
- 冲突：
- 证据：
- 情绪转折：
- CTA：

## 动效
- 类型：
- 触发：
- 时长：
- 静态兜底：

## 视觉
- 配色：
- 插画/图标语言：
- 分割线/装饰：
- 留白密度：
```

---

## 5. 怎么把观察变成规则

- **至少 2 个样本一致**，才写进本篇结构。
- 样本第一屏看不到正文 → 不学。
- 样本正文 <16px 或行高 <1.8 → 不学。
- 样本平均段长 >80 字 → 不学。
- 样本连续堆 3 张图、图前无文字 → 不学。
- 样本有动效但静态不可读 → 不学。
- 只提取**参数/手法**：字号、行高、段长、图宽、分节、动效触发；不抄文字、画面、品牌资产。
- 调研结论写进 `Design Brief` / `Structure Brief`，不单独写“案例赏析”。

---

## 6. 操作顺序（照着做）

1. 用 1.1/1.2 的链接搜 3 个关键词，选 3 篇同领域 + 1 篇跨领域。
2. 用 `webReader` 读正文，记录封面 `og:image`、标题、开头三段、分节、段落、图片。
3. 需要 DOM 时，复用后台标签，390×844，跑第 3 节脚本。
4. 填 Reference Brief。
5. 把“至少 2 个样本一致”的参数写进 Design Brief / Structure Brief。
6. 删掉样本原文摘录，只留规则和参数。

---

## 7. 一句话

**调研的产出不是“别人写得好”，是一组能直接写进 Brief 的数字和结构。**
