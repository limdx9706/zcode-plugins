# guardrails（护栏钩子）

把行为规则放到"动手那一刻"，而不是指望模型记住一整份 AGENTS.md。

| 钩子 | 触发时机 | 提醒内容 | 节流 |
| --- | --- | --- | --- |
| `pre-write-reminder` | `Write` / `Edit` / `ApplyPatch` | 先读周围代码、能复用不重写、改完要真验证 | 每会话 30 分钟 |
| `md-skill-reminder` | 编辑 `*.md` | 先加载 `no-negative-echo` | 每会话 30 分钟 |
| `browser-skill-reminder` | 任何 `*browser_*` 工具 | 先加载 `playwright-best-practices` | 每次调用 |

## 安装

```bash
mkdir -p ~/.zcode/hooks
cp hooks/*.sh.example ~/.zcode/hooks/
cd ~/.zcode/hooks && for f in *.sh.example; do mv "$f" "${f%.example}"; done
```

在 `<repo>/.zcode/config.json`（项目级）注册前两条，浏览器那条注册到 `~/.zcode/cli/config.json`（用户级，
matcher `.*browser_.*`）。项目级钩子需要一次性授权：

```bash
Z=/Applications/ZCode.app/Contents/Resources/glm/zcode.cjs
node $Z hooks trust review --workspace <repo> --json
node $Z hooks trust grant  --workspace <repo> --hook-digest <完整 64 位 digest>
```

改钩子配置要重启 ZCode；改脚本内容立即生效。

## 配套实践

- [currents-dev/playwright-best-practices-skill](https://github.com/currents-dev/playwright-best-practices-skill)（MIT）：
  Playwright 测试知识库。`practices/` 下两个文件是对它的本地补充，复制进该 skill 的 `testing-patterns/` 即可。
- [LB623/no-negative-echo](https://github.com/LB623/no-negative-echo)（MIT）：
  只写最终正确状态，被否掉的方案留在会话里，不进交付物。

## 看 skill

`skills/guardrails/SKILL.md` 里有钩子协议、实测踩过的坑（description 超 1024 字符技能被静默丢弃、
同名注册两份会让 UI 生成 `名:名` 导致调用失败、用户级钩子对内置文件工具不触发）以及验证命令。

## License

MIT
