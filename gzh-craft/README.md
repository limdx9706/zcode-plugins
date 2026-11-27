# gzh-craft

微信公众号推文排版纪律。**不是模板库，不是主题库**——每篇文章先写一次性 Design Brief，再生成微信安全 HTML。

## 它做什么

| 环节 | 产出 |
|---|---|
| 参考调研 | 2–3 篇同领域 + 1 篇跨领域；记录封面、第一屏、字号、段长、图片节奏 |
| Design Brief | 一次性的颜色/字体/版式/图标/数据/图片授权/可访问性/混排规则 |
| 结构 | 紧凑 Hero、开头三段、2–4 个分节、一个 CTA；第一段进首屏 |
| 封面/首屏 | 封面有主体（实拍+标题带/照片+字标）；首屏有 350×120 SVG 场景 |
| HTML | 纯 `<section>` + 内联样式 + `<span leaf>`；避开微信会清洗的标签/属性 |
| 门禁 | 本地合规 + 中英混排 + 去 AI 味 + 官方 `verify-article-structure` |
| 视觉验收 | 320/390/430px、对比度、灰度、色盲、alt、表格/图表降级 |
| 交付 | 正文图 `mmbiz`、封面永久素材、草稿箱/JSAPI、预览分享链接 |

## 安装

把本仓库作为插件市场添加一次，然后安装 `gzh-craft`：

```text
limdx9706/zcode-plugins
```

## 用法

对 agent 说：

```text
用 gzh-craft 把这篇文章做成公众号草稿：
标题/作者/摘要在这里，正文和产品图在这里。
```

它会先调研、写 Design Brief，再生成 HTML、跑门禁、做视觉验收，最后进草稿箱。

## 目录

```text
skills/gzh-craft/
  SKILL.md
  references/        # 结构、配色、字体、数据、版权、可访问性、混排、去 AI 味、交付
  scripts/           # 合规/结构/字体/配色/可访问性/混排/去 AI 味/草稿脚本
  assets/            # 预览外壳
```

## 依赖

- Node/npx（官方 `verify-article-structure` 检测）
- Python 3（本地校验、草稿脚本）
- 微信公众号后台登录态（JSAPI 草稿交付）或 AppID/Secret（服务端 API）

不包含任何凭证；草稿交付使用本机登录态。

## License

MIT
