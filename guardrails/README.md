# guardrails

PreToolUse hooks that put a rule in front of the agent at the moment it matters, plus the two
practice documents those hooks point at.

| Hook | Fires before | What it does |
| --- | --- | --- |
| `pre-write-reminder` | `Write` / `Edit` / `ApplyPatch` | advisory: read the code, reuse, verify for real (30 min / session) |
| `skill-loaded-marker` | `Skill` | records that a gate skill was loaded (marker file) |
| `md-skill-gate` | editing `*.md` | **refuses** until `no-negative-echo` is loaded (30 min TTL) |
| `browser-skill-gate` | any `*browser_*` tool | **refuses** until `playwright-best-practices` is loaded (30 min TTL) |
| `residue-guard` | writing Markdown | **refuses** incoming text with strikethrough or listed phrases |
| `residue-postcheck` | after writing Markdown | injects the offending lines that slipped through |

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
          "hooks": [{ "type": "command", "command": "bash \"$HOME/.zcode/hooks/md-skill-gate.sh\"" }] },
        { "matcher": ".*browser_.*",
          "hooks": [{ "type": "command", "command": "bash \"$HOME/.zcode/hooks/browser-skill-gate.sh\"" }] },
        { "matcher": "Skill",
          "hooks": [{ "type": "command", "command": "bash \"$HOME/.zcode/hooks/skill-loaded-marker.sh\"" }] }
      ]
    }
  }
}
```

Keep all four in the workspace config — the gates need the `Skill` marker hook in the same scope,
because user-level entries do not fire for built-in tools. Workspace hooks then need a one-time
trust grant:

```bash
Z=/Applications/ZCode.app/Contents/Resources/glm/zcode.cjs
node $Z hooks trust review --workspace <repo> --json
node $Z hooks trust grant  --workspace <repo> --hook-digest <full 64-char digest>
```

Restart ZCode after changing hook configuration. Script edits apply immediately.

## Why the gates check the marker

An advisory version was measured over a 110-minute session: 20 injections reached the model, 0 skill
loads. A timer-only deny is also weak — the retry passes whether or not the skill was loaded. So the
marker hook records real `Skill` loads, and the gates refuse until that marker is fresh (30 min TTL).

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
