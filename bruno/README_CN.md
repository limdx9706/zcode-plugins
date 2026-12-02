# Bruno CLI 插件

[English](./README.md)

本插件是官方 Bruno CLI（`bru`，npm 包 `@usebruno/cli`）的轻量 Skill 封装。只调用用户本机已安装的 CLI 与集合目录，不内置 CLI 二进制、凭证、MCP 或云端服务。

封装维护者：lidongxin；本插件不是 Bruno（usebruno）官方发布。Bruno 为 MIT 开源项目——上游 CLI、文档与商标归各自所有方。

## 快速开始

运行 `/bruno:setup`。优先复用已装好的 CLI：`command -v bru && bru --version` 验证（未装则 `npm install -g @usebruno/cli`；无 GUI 的服务器/CI 用官方 Docker 镜像 `usebruno/cli`）。CLI 没有登录态、服务端口、守护进程这三层前置——集合就是硬盘上的纯文本目录（经典格式 `bruno.json` + `*.bru`，或 OpenCollection 格式 `opencollection.yml` + `*.yml`，CLI 两种都能跑）。用一次无副作用的只读请求做验收——`bru run "<请求>" --env <环境> --reporter-json /tmp/bru-check.json`——且只有报告里 `response.status` 是 2xx 才算通过：请求没有断言时，连接失败也会显示 PASS、退出码 0。

## Skills

| Skill | 入口 | 用途 |
| --- | --- | --- |
| `setup` | `/bruno:setup` | 检查或安装 CLI、定位集合与环境、跑一次只读验证 |
| `cli` | 上下文触发 | 运行请求/文件夹、选择环境、产出报告、导入 OpenAPI/WSDL、生成集合文档 |

## 安全边界

- 默认输出只有 stdout 上的执行摘要表（错误行走 stderr），不含响应体；要状态码与响应体须解析 `--reporter-json`。
- 请求没有 test/assert 块时，`PASS / 退出码 0` 不代表接口调用成功；以报告里的 `response.status` 为准。
- 必须在集合根目录运行；把用户说的环境名（如 测试01 / 测试02）映射到真实存在的 `environments/<名>.yml` 再跑。
- 改共享测试环境的请求（造数、支付回调类）先确认目标环境与请求清单再执行；只读查询直接跑。改参数优先用 `--env-var` 运行时覆盖，不动集合文件。
- 报告 JSON 含完整请求头与响应体；只摘取用户需要的字段，密钥与内网域名不进日志和报告。

## 上游文档

- [Bruno CLI](https://docs.usebruno.com/bru-cli/overview)
- [Bruno](https://github.com/usebruno/bruno)
- [官方 MCP（很早期，0.1.0）](https://github.com/usebruno/mcp)

启用或更新插件后，新建一个 ZCode 会话以刷新 Skill 目录。
