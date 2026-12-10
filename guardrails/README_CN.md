# guardrails（护栏钩子）

把行为规则放到"动手那一刻"，而不是指望模型记住一整份 AGENTS.md。

| 钩子 | 触发时机 | 行为 |
| --- | --- | --- |
| `pre-write-reminder` | `Write` / `Edit` / `ApplyPatch` | 提醒：先读代码、能复用不重写、改完真验证（每会话 30 分钟，按路径限定项目） |
| `md-skill-reminder` | 编辑 `*.md` | 提醒按 `no-negative-echo` 写：只写最终状态（每次编辑） |
| `browser-skill-reminder` | 任何 `*browser_*` 工具 | 提醒按 `playwright-best-practices` 执行、走真实 UI（每次调用） |

三条全部注册在**用户级**，装一次对所有工作区生效。matcher 只能看到工具名，所以两条文件类钩子在
脚本里自己按 `tool_input.file_path` 过滤。

## 安装

```bash
mkdir -p ~/.zcode/hooks
cp hooks/*.sh.example ~/.zcode/hooks/
cd ~/.zcode/hooks && for f in *.sh.example; do mv "$f" "${f%.example}"; done
```

注册到 `~/.zcode/cli/config.json`：

```json
{
  "hooks": {
    "enabled": true,
    "events": {
      "PreToolUse": [
        { "matcher": ".*browser_.*",
          "hooks": [{ "type": "command", "command": "bash \"$HOME/.zcode/hooks/browser-skill-reminder.sh\"" }] },
        { "matcher": "Write|Edit|ApplyPatch",
          "hooks": [{ "type": "command", "command": "bash \"$HOME/.zcode/hooks/pre-write-reminder.sh\"" }] },
        { "matcher": "Write|Edit|ApplyPatch",
          "hooks": [{ "type": "command", "command": "bash \"$HOME/.zcode/hooks/md-skill-reminder.sh\"" }] }
      ]
    }
  }
}
```

改钩子配置要重启 ZCode；改脚本内容立即生效。

也可以只装在某个仓库里（`<repo>/.zcode/config.json`），但项目级钩子必须先一次性授权，否则静默不跑：

```bash
Z=/Applications/ZCode.app/Contents/Resources/glm/zcode.cjs
node $Z hooks trust review --workspace <repo> --json
node $Z hooks trust grant  --workspace <repo> --hook-digest <完整 64 位 digest>
```

## 配套实践

- [currents-dev/playwright-best-practices-skill](https://github.com/currents-dev/playwright-best-practices-skill)（MIT）：
  Playwright 测试知识库。`practices/` 下两个文件是对它的本地补充，复制进该 skill 的 `testing-patterns/` 即可。
- [LB623/no-negative-echo](https://github.com/LB623/no-negative-echo)（MIT）：
  只写最终正确状态，被否掉的方案留在会话里，不进交付物。

## 看 skill

`skills/guardrails/SKILL.md` 里有钩子协议、实测踩过的坑（description 超 1024 字符技能被静默丢弃、
同名注册两份会让 UI 生成 `名:名` 导致调用失败、项目级钩子未授权时静默不跑）以及验证命令。

## License

MIT
