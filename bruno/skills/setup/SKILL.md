---
name: setup
description: Check or install the Bruno CLI (bru, npm @usebruno/cli), locate the collection and its environment files, and verify with one harmless read-only run judged by the JSON report.
---

# 设置 Bruno CLI

只做本机依赖准备和只读验证。已有环境直接复用；不因为再次运行 setup 就重装 CLI 或改用户的集合文件。

## 0. 三层状态，逐层判断

**插件已安装 ≠ CLI 可用 ≠ 有可跑的集合。** 按顺序确认，缺哪层就停在哪层并明确报告，不要把上层的成功当成本层通过。

## 1. CLI 是否安装

```bash
command -v bru
bru --version
```

- **已安装** → 进第 2 步。
- **未安装** → 它是官方 npm 包 `@usebruno/cli`（2023-02 起维护），依赖 Node.js：

  ```bash
  npm install -g @usebruno/cli
  bru --version
  ```

  无 GUI 的服务器/CI 可用官方 Docker 镜像 `usebruno/cli`。包管理器（npm 全局 / pnpm / bun）按用户机器的习惯定，装完以 `bru --version` 输出为准。

CLI 没有 IDE、服务端口或登录态这类前置——这三层检查是微信/飞书那类插件的事，这里不存在。

## 2. 集合定位

CLI 不自带任何集合，集合是用户硬盘上的纯文本目录，两种格式认根文件：

| 格式 | 根文件 | 请求文件 |
|---|---|---|
| 经典 `.bru` | `bruno.json`（另有 `collection.bru`） | `*.bru` |
| OpenCollection | `opencollection.yml` | `<名>.yml` |

让用户给出集合目录或按约定目录查找；确认根文件存在、`environments/` 里有目标环境文件。没有集合时不要凭空造——可以从 OpenAPI/WSDL 导入（`bru import`），但先问用户要 spec。

## 3. 只读验证

在集合根目录跑一个无副作用请求：

```bash
cd <集合根>
bru run "<请求或文件夹>" --env <env> --reporter-json /tmp/bru-setup-check.json
```

成功标准：**退出码 0 且报告里 `response.status` 是 2xx**。只看摘要表的 PASS 不算数——无断言时连接失败也 PASS（见 cli skill 调用契约第 2 条）。找不到无副作用请求时，只验证 `bru --version` 与帮助可用，并如实说明「未做真实请求验证」。

## 完成报告

报告：CLI 是否就位（含版本）、集合根路径与格式（经典 `.bru` / OpenCollection `.yml`）、可用环境列表、只读验证结果（HTTP 状态码）。缺失项明确列出并给下一步。不要把「插件已安装」当成「CLI 已可用」或「集合已就绪」。
