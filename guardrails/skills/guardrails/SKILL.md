---
name: guardrails
description: Use when installing, adapting, or debugging prompt-injection hooks in ZCode — reminders that fire before Markdown edits (no-negative-echo), before browser work (playwright-best-practices), and before code edits (read-before-write), with per-session throttling and workspace hook trust.
---

# Guardrails

Small PreToolUse hooks that put a rule in front of the model at the moment it matters, instead of
hoping it remembers a long AGENTS.md.

## What is in this plugin

| File | Fires before | Message | Throttle |
| --- | --- | --- | --- |
| `hooks/pre-write-reminder.sh.example` | `Write` / `Edit` / `ApplyPatch` | read the surrounding code, reuse before rewriting, verify for real | 30 min / session |
| `hooks/md-skill-reminder.sh.example` | editing `*.md` | follow `no-negative-echo`: accepted final state only | 30 min / session |
| `hooks/browser-skill-reminder.sh.example` | any `*browser_*` tool | follow `playwright-best-practices`; drive the real UI | every call |

Hooks only inject `additionalContext`; nothing is blocked. Nothing is auto-registered either: a
plugin's own `hooks/hooks.json` would run on install, so these ship as `.example` files you register
deliberately.

## Install

1. Copy the scripts somewhere stable and drop `.example`:

   ```bash
   mkdir -p ~/.zcode/hooks
   cp hooks/*.sh.example ~/.zcode/hooks/
   cd ~/.zcode/hooks && for f in *.sh.example; do mv "$f" "${f%.example}"; done
   ```

2. Register. Project-scoped reminders go in `<repo>/.zcode/config.json`:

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

   The browser reminder goes in `~/.zcode/cli/config.json` (user scope, matcher `.*browser_.*`) —
   user-level entries do not fire for built-in file tools, but they do fire for MCP/browser tools.

3. Restart ZCode. Hook configuration is read at startup; editing the config mid-session does nothing.
   Editing a hook **script** takes effect immediately — scripts are read per call.

4. Workspace hooks need a one-time trust grant:

   ```bash
   Z=/Applications/ZCode.app/Contents/Resources/glm/zcode.cjs
   node $Z hooks trust review --workspace <repo> --json     # bundleDigest + hookDeclarationDigest
   node $Z hooks trust grant  --workspace <repo> --hook-digest <full-64-char-digest>
   node $Z hooks trust status --workspace <repo> --json
   ```

   Until then they are `pending_trust` and silently never run (`config.project_hooks.pending_trust`
   in the app log).

## Writing the message

What made the difference in practice:

- **Name the skill and the file to read**, not the abstraction: "load `playwright-best-practices`,
  read `testing-patterns/black-box-gui-testing.md`".
- **State the positive rule, then the one check to run**: "write only the accepted final state …
  then read the file as someone who never saw the session".
- **Keep it under ~120 words.** Longer text gets skimmed.
- **One rule per hook.** A hook that carries five rules is remembered as none.
- **Throttle by `sessionId`**, not globally: conversation A's reminder must not silence B's.

## Hook contract

- Event: `PreToolUse`. Supported events: `SessionStart`, `UserPromptSubmit`, `PreToolUse`,
  `PermissionRequest`, `PostToolUse`, `PostToolUseFailure`, `Stop`.
- Input: one JSON line on stdin — `tool_name`, `tool_input`, `sessionId`, `cwd`, `mode`, `riskLevel`,
  `sideEffectScope`.
- Output: one JSON line —
  `{"hookSpecificOutput":{"hookEventName":"PreToolUse","additionalContext":"…"}}`.
  `exit 0` passes; `exit 2` (or `"permissionDecision":"deny"`) blocks.
- `matcher` is a case-sensitive regex over the **tool name** only (`Write|Edit|ApplyPatch`,
  `.*browser_.*`). File paths must be filtered inside the script from `tool_input.file_path`.

## Practices these hooks point at

- Playwright: [currents-dev/playwright-best-practices-skill](https://github.com/currents-dev/playwright-best-practices-skill) (MIT).
  The two files in `practices/` are additions to that skill; copy them into `testing-patterns/`.
- Markdown delivery: [LB623/no-negative-echo](https://github.com/LB623/no-negative-echo) (MIT).
  Describe the accepted state only; keep rejected alternatives in the session.

## Pitfalls (verified)

| Symptom | Cause | Fix |
| --- | --- | --- |
| `Skill not found: <name>` although the folder exists | `description` in SKILL.md exceeds **1024 characters** → the skill is dropped silently | keep it under 1024 |
| Skill listed twice / UI shows `name:name`, invocation fails | same skill registered from two roots (e.g. a symlink under `~/.zcode/skills` pointing at `~/.agents/skills`) | keep one registration |
| Hook never fires for `Write`/`Edit` | registered at **user** level; user-level entries skip built-in file tools | put it in `<repo>/.zcode/config.json` + grant trust |
| Hook registered but silent | workspace hooks are `pending_trust` | `hooks trust grant` with the full 64-char digest |
| `workspace_hooks_snapshot_mismatch` on grant | truncated digest | pass the complete digest from `trust review` |
| Hook still not running after a config edit | config is snapshotted at startup | restart ZCode |
| Throttle leaks across conversations | `${CLAUDE_SESSION_ID}` missing | parse `sessionId` from the stdin payload |

## Verify a hook works

```bash
echo '{"sessionId":"test","tool_name":"Write","tool_input":{"file_path":"/tmp/a.md"}}' \
  | bash ~/.zcode/hooks/md-skill-reminder.sh
# first call: one JSON line; second call within 30 min: empty output

grep '"hook.run.allowed"' ~/.zcode/cli/log/zcode-$(date +%F).jsonl | tail -3
```

`hook.run.allowed` records carry `matcher`, `toolName`, `source` (`config.PreToolUse.0.0` for user
level, `project.workspace-hook-…` for workspace level) and `durationMs`.
