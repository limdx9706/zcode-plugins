---
name: cli
description: Use the Bruno CLI (bru) to run API collections from the terminal — run requests or folders, select environments, capture JSON/JUnit/HTML reports, import OpenAPI or WSDL specs, and generate collection docs. Use when the task involves Bruno collections, .bru files, or OpenCollection YAML APIs.
---

# 使用 Bruno CLI

所有集合操作通过本机 `bru` 完成。Bruno 集合是硬盘上的纯文本目录（桌面 app 只是它的图形界面），CLI 不依赖桌面 app、无登录态、无服务端口。若本回合没有可信的 setup 结果，先读并执行 `../setup/SKILL.md` 的检查。

## 调用契约（先记住这四条，均在本机 4.3.0 实测）

1. **默认输出只有执行摘要表（stdout），不打印响应体；错误行走 stderr。** 要拿请求/响应内容必须加 `--reporter-json <路径>`，从报告里读 `response.status` 与 `response.data`。
2. **「PASS / 1 Passed」≠ HTTP 成功。** 请求没有 test/assert 块时，连接失败（如 ECONNREFUSED）也算 Passed、退出码 0——报告里表现为 `status: "pass"`、`response.status: 503`、`error: null`。判定业务成败只看报告里的 `response.status` 与响应体（如业务码字段），不看摘要表。
3. **必须在集合根目录运行。** 不在集合根（`bruno.json` 或 `opencollection.yml` 所在层）会报 `You can run only at the root of a collection`（退出码 4）。先 `cd <集合根>` 再 `bru run`。
4. **退出码语义**：`0` 运行完成（含无断言时的连接失败）、`1` 断言/测试失败（整体 FAIL）、`4` 不在集合根、`5` 路径不存在、`6` 环境文件不存在。帮助齐全：`bru --help`、`bru run --help`（40+ 参数）、`bru import --help`、`bru docs generate --help`；`bru` 不带参数打印用法并以 0 退出，不要据此判定成功。

## 范围

- 集合有两种格式，CLI 都支持（均实测跑通）：经典 `.bru`（根有 `bruno.json` + `collection.bru`，请求为 `*.bru`）与 OpenCollection `.yml`（根有 `opencollection.yml`，请求为 `<名>.yml`）。
- 本 skill 只管 CLI 跑集合。桌面 app 的 AI 助手（Preferences → AI 配模型 key）是 GUI 功能，与本 CLI 无关；官方 MCP（`@usebruno/mcp`，2026-11-20 首发 0.1.0）尚早期，本插件不接。用户提到 MCP 时说明现状，不要拿 CLI 冒充 MCP。
- 集合脚本默认跑在 safe 沙箱（v3.0 起）；脚本要访问文件系统或 npm 包而报错时，用 `--sandbox=developer`（官方文档口径，先跟用户确认再放宽）。

## 确认上下文

跑之前先定位集合与环境：

```bash
ls <集合根>               # opencollection.yml 或 bruno.json
ls <集合根>/environments  # 可用环境：environments/<名>.yml
```

- `--env <名>` 对应 `environments/<名>.yml`，名字对不上报退出码 6（错误行在 stderr）。
- 用户说的环境（如「测试01 / 测试02」）必须映射到集合里真实的环境文件名再跑，不要就近猜。
- 变量在请求里写作 `{{baseUrl}}`、`{{plate}}` 这样的占位符，取值来自环境文件；单次覆盖用 `--env-var 名=值`（可多次）。

## 命令速查

| 目的 | 命令 | 性质 |
|---|---|---|
| 查版本 | `bru --version` | 只读 |
| 跑单个请求 | `bru run "文件夹/请求.yml" --env <env>` | 看请求本身 |
| 跑一个文件夹 | `bru run "文件夹" --env <env>`（递归加 `-r`） | 看文件夹内容 |
| 拿响应体/留证据 | `--reporter-json <路径>`（另有 junit/html） | 只读 |
| 只跑带断言的 | `--tests-only` | 同上 |
| 失败即停 | `--bail` | 同上 |
| 单变量覆盖 | `--env-var plate=粤B12345` | 同上 |
| 数据驱动 | `--csv-file-path data.csv`（配 `--parallel` 并行迭代） | 同上 |
| 导入 OpenAPI/WSDL | `bru import openapi -s <spec> -o <目录> -n <名称>` | 本地写 |
| 生成集合文档 | `bru docs generate --envs <e1,e2> -o docs.html` | 本地写 |

默认 `bru import` 产出 OpenCollection 格式，要经典格式加 `--collection-format bru`。传路径含中文/括号时整体加引号。

## 写操作边界

这里的「写」分两类，界限是**请求打到哪**：

1. **对远端环境的写**（POST/PUT/DELETE、造数、支付回调类）：运行前先列出将执行的请求——直接读文件夹里每个文件的 method + URL 摘要给用户看，并确认 `--env` 指向的环境就是用户说的那个；共享测试环境上的写操作先确认再跑。只读查询（GET/查询类，如查费）可直接执行。
2. **本地写**：`bru import`（新目录）、`bru docs generate`（html）、`--reporter-*` 落盘。低风险，但报告文件写进集合目录会被 git 跟踪——默认写到 /tmp 或用户指定路径，不塞进集合。

请求文件与环境文件是用户的源码：**不主动改 `.bru`/`.yml` 集合内容**；要变参数优先 `--env-var` 运行时覆盖，改文件必须用户明确要求。

## 报告与证据

```bash
cd <集合根>
bru run "02_查费" --env test02 --reporter-json /tmp/bru-report.json
```

报告结构：顶层数组 → `[*].results[*]` 是每个请求的 `{request, response, error, status, assertionResults, testResults, name, path, runDuration}`，`response.data` 即响应体。给用户读结果从这里取。报告里会带完整请求头与响应体，要脱敏时用 `--reporter-skip-headers` / `--reporter-skip-body` 系列。

## 凭证与隐私

- 环境文件里常有内网域名、车牌、密钥类变量；报告 JSON 里含完整请求头与响应体。展示时只摘用户需要的字段，不整文件外发。
- 外部密钥供给走 `--secrets-env-file`（.env，`BRUNO_*` 键）；密钥值不进对话、不进报告、不回显。

## 完成报告

说明实际执行的命令、`--env` 环境、通过数与关键响应事实（状态码 + 响应体要点，引用报告字段）。集合无断言时必须明确「这是 HTTP 层结果，非业务断言」；失败时贴 stderr 原始错误行与退出码。写操作未获确认时只给待执行命令清单，不代跑。
