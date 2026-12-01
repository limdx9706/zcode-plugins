# guardrails（护栏钩子）

把行为规则放到"动手那一刻"，而不是指望模型记住一整份 AGENTS.md。

| 钩子 | 触发时机 | 行为 |
| --- | --- | --- |
| `pre-write-reminder` | `Write` / `Edit` / `ApplyPatch` | 提醒：先读代码、能复用不重写、改完真验证（每会话 30 分钟） |
| `skill-loaded-marker` | `Skill` | 记录某个 skill 已被加载（写标记文件） |
| `md-skill-gate` | 编辑 `*.md` | 未加载 `no-negative-echo` 就**拒绝**（标记 30 分钟内有效） |
| `browser-skill-gate` | 任何 `*browser_*` 工具 | 未加载 `playwright-best-practices` 就**拒绝**（标记 30 分钟内有效） |
| `residue-guard` | 写 Markdown | 写入内容带删除线/词表短语就**拒绝** |
| `residue-postcheck` | 写完 Markdown | 把漏过的残留行注入到会话 |

## 安装

```bash
mkdir -p ~/.zcode/hooks
cp hooks/*.sh.example ~/.zcode/hooks/
cd ~/.zcode/hooks && for f in *.sh.example; do mv "$f" "${f%.example}"; done
```

四条都注册在 `<repo>/.zcode/config.json`（项目级）：两条 gate 必须和 `Skill` 标记钩子在同一作用域，
因为用户级钩子对内置工具不触发。项目级钩子需要一次性授权：

```bash
Z=/Applications/ZCode.app/Contents/Resources/glm/zcode.cjs
node $Z hooks trust review --workspace <repo> --json
node $Z hooks trust grant  --workspace <repo> --hook-digest <完整 64 位 digest>
```

改钩子配置要重启 ZCode；改脚本内容立即生效。

## 为什么 gate 要查标记

实测一个 110 分钟的会话：纯提醒版本向模型注入了 20 次，技能加载 0 次。单靠定时拒绝也不够——
重试会在没加载的情况下通过。所以由 `Skill` 钩子写"已加载"标记，gate 只在标记新鲜（30 分钟）时放行。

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
