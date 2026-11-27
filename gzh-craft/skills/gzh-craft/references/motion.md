# 动效：SVG / SMIL 在公众号里的用法

动效是**可选项**，不是“高级感”的替代品。先保证静态可读，再考虑动效。

---

## 1. 什么时候用

适合：

- 产品发布/上新：逐步揭示外观、细节、价格；
- 对比/前后：滑动切换、点击翻页；
- 互动叙事：点击展开一段故事/一个答案；
- 长图节奏：用展开/位移控制阅读顺序。

不适合：

- 纯促销文：信息简单，动效只会增加加载和干扰；
- 内容本身不成立：动效救不了空文案；
- 需要复杂 JS/接口的交互：公众号不支持。

---

## 2. 公众号的动效边界

- 只能用 **SVG + SMIL**（`<animate>`、`<animateTransform>`、`<animateMotion>`、`<set>`），不能用 JS。
- 交互触发：`begin="click"`；需要兼容桌面/手机时用 `begin="touchstart; click"`。
- 动画结束保持：`fill="freeze"`；只播一次：`restart="never"`。
- 禁止：`<script>`、`<style>`、`<defs>`、`id`、`class`、`url(#…)`、`filter`、`clipPath`、`mask`、`marker`、`foreignObject`。
- 每个形状的 `fill`/`stroke`/`stroke-width` 写在自己身上，不依赖 `<g>` 继承。
- 动效文件尽量 <100KB；正文总大小 <1MB。
- 必须做**静态兜底**：不点击/不支持动效时，内容仍完整可读。

---

## 3. 动效语法（可复制）

### 3.1 点击淡入

```svg
<g opacity="0">
  <animate attributeName="opacity" from="0" to="1"
           dur="0.8s" begin="click" fill="freeze" restart="never"/>
  <text x="40" y="80" font-size="24" fill="#2C4F7C">点击后出现</text>
</g>
```

### 3.2 点击上移

```svg
<g transform="translate(0 24)" opacity="0">
  <animateTransform attributeName="transform" type="translate"
                    from="0 24" to="0 0"
                    dur="0.6s" begin="click" fill="freeze" restart="never"/>
  <animate attributeName="opacity" from="0" to="1"
           dur="0.6s" begin="click" fill="freeze" restart="never"/>
  <rect x="40" y="40" width="200" height="80" rx="12" fill="#EAF4FD"/>
</g>
```

### 3.3 自动逐层展开

- 用多个 `<g>`，每个 `<g>` 的 `begin` 依次延迟：`0.2s`、`0.8s`、`1.4s`…
- 每个 `<g>` 只做 `opacity` 或 `translate`，不要同时做太多属性。
- 节奏：每层 0.4–0.8s，层间 0.2–0.4s；总时长控制在 3–6s。

```svg
<g opacity="0">
  <animate attributeName="opacity" from="0" to="1" dur="0.8s" begin="0.2s" fill="freeze"/>
  <text x="40" y="80" font-size="24" fill="#2C4F7C">第一层</text>
</g>
<g opacity="0">
  <animate attributeName="opacity" from="0" to="1" dur="0.8s" begin="1.0s" fill="freeze"/>
  <text x="40" y="130" font-size="24" fill="#2C4F7C">第二层</text>
</g>
```

### 3.4 图片切换（前后对比）

- 两张图叠放，上层的 `opacity` 从 1 到 0，`begin="click"`。
- 不要用 `clipPath`；用 `opacity` 或 `width` 动画。
- 静态兜底：默认显示“后”图，或两张并排。

---

## 4. 动效叙事规则

1. **一个 section 一个主运动**：不要同时淡入、位移、旋转、缩放。
2. **运动方向 = 阅读方向**：从上到下、从左到右；不要逆阅读方向。
3. **时长 0.4–1.2s**：太慢像卡顿，太快看不清。
4. **不要无限循环**：`repeatCount="indefinite"` 会干扰阅读；除非是背景装饰。
5. **动效揭示信息，不是装饰**：每次动效都应该回答“接下来看到什么”。
6. **静态兜底**：不点击也能读完；动效不能藏关键信息。
7. **少即是多**：一篇 1–2 个动效点足够；不要每屏都动。

---

## 5. 验收

- [ ] 不点击/不支持 SMIL 时，内容完整可读。
- [ ] `begin` 同时包含 `touchstart` 和 `click`（如需要跨端）。
- [ ] `fill="freeze"`、`restart="never"` 已设置。
- [ ] 没有 `defs/id/class/url(#)/filter/clipPath/mask/marker`。
- [ ] 动效文件 <100KB；正文 <1MB。
- [ ] 在公众号编辑器里实际点击/触摸测试通过。
- [ ] 动效服务叙事，不是每屏都动。

---

## 6. 一句话

**动效是“让读者按你的顺序看到信息”，不是“让页面看起来会动”。**
