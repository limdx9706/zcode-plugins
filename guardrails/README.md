# guardrails

PreToolUse hooks that put a rule in front of the agent at the moment it matters, plus the two
practice documents those hooks point at.

| Hook | Fires before | What it does |
| --- | --- | --- |
| `pre-write-reminder` | `Write` / `Edit` / `ApplyPatch` | read the code, reuse, verify for real (30 min / session) |
| `md-skill-reminder` | editing `*.md` | follow `no-negative-echo`: accepted final state only (30 min / session) |
| `browser-skill-reminder` | any `*browser_*` tool | follow `playwright-best-practices`; drive the real UI (every call) |

## Install

```bash
mkdir -p ~/.zcode/hooks
cp hooks/*.sh.example ~/.zcode/hooks/
cd ~/.zcode/hooks && for f in *.sh.example; do mv "$f" "${f%.example}"; done
```

Register in `<repo>/.zcode/config.json` (project scope):

```json
{
  "hooks": {
    "enabled": true,
    "events": {
      "PreToolUse": [
        { "matcher": "Write|Edit|ApplyPatch",
          "hooks": [{ "type": "command", "command": "bash \"$HOME/.zcode/hooks/pre-write-reminder.sh\"" }] },
        { "matcher": "Write|Edit|ApplyPatch",
          "hooks": [{ "type": "command", "command": "bash \"$HOME/.zcode/hooks/md-skill-reminder.sh\"" }] }
      ]
    }
  }
}
```

The browser reminder goes in `~/.zcode/cli/config.json` (user scope, matcher `.*browser_.*`).
Workspace hooks then need a one-time trust grant:

```bash
Z=/Applications/ZCode.app/Contents/Resources/glm/zcode.cjs
node $Z hooks trust review --workspace <repo> --json
node $Z hooks trust grant  --workspace <repo> --hook-digest <full 64-char digest>
```

Restart ZCode after changing hook configuration. Script edits apply immediately.

## Practices

- [currents-dev/playwright-best-practices-skill](https://github.com/currents-dev/playwright-best-practices-skill) — Playwright testing knowledge (MIT).
  `practices/black-box-gui-testing.md` and `practices/component-library-widgets.md` are local additions:
  copy them into `testing-patterns/` of a local copy of that skill.
- [LB623/no-negative-echo](https://github.com/LB623/no-negative-echo) — describe only the accepted
  final state; keep rejected alternatives in the session, not in the artifact (MIT).

## Read the skill

`skills/guardrails/SKILL.md` carries the hook contract, the pitfalls (1024-character skill
descriptions are dropped silently, duplicate registrations break invocation, user-level hooks miss
built-in file tools) and the commands to verify a hook is actually running.

## License

MIT
