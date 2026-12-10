---
name: guardrails
description: Use when installing, adapting, or debugging prompt-injection hooks in ZCode — reminders that fire before Markdown edits (no-negative-echo), before browser work (playwright-best-practices), and before code edits (read-before-write), registered at user scope with per-session throttling where needed.
---

# Guardrails

Small PreToolUse hooks that put a rule in front of the model at the moment it matters, instead of
hoping it remembers a long AGENTS.md.

## What is in this plugin

| File | Fires before | Message | Cadence |
| --- | --- | --- | --- |
| `hooks/pre-write-reminder.sh.example` | `Write` / `Edit` / `ApplyPatch` under one project path | read the surrounding code, reuse before rewriting, verify for real | 30 min / session |
| `hooks/md-skill-reminder.sh.example` | editing `*.md` | follow `no-negative-echo`: accepted final state only | every edit |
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

2. Register all three in `~/.zcode/cli/config.json` (user scope, one install for every workspace):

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

   User-scope entries fire for the built-in `Write`/`Edit` tools as well as MCP tools, so a matcher
   like `Write|Edit|ApplyPatch` needs no workspace registration. A matcher only sees the tool name:
   to limit a hook to one project, filter `tool_input.file_path` inside the script.

3. Restart ZCode. Hook configuration is read at startup; editing the config mid-session does nothing.
   Editing a hook **script** takes effect immediately — scripts are read per call.

4. Optional, for a single repository: the same entries work in `<repo>/.zcode/config.json`, but
   workspace hooks need a one-time trust grant:

   ```bash
   Z=/Applications/ZCode.app/Contents/Resources/glm/zcode.cjs
   node $Z hooks trust review --workspace <repo> --json     # bundleDigest + hookDeclarationDigest
   node $Z hooks trust grant  --workspace <repo> --hook-digest <full-64-char-digest>
   node $Z hooks trust status --workspace <repo> --json
   ```

   Until then they are `pending_trust` and silently never run (`config.project_hooks.pending_trust`
   in the app log). Grant one digest per invocation.

## Writing the message

What made the difference in practice:

- **Name the skill and the file to read**, not the abstraction: "load `playwright-best-practices`,
  read `testing-patterns/black-box-gui-testing.md`".
- **Say "read and use the skill" and name the consequence.** "Load first" alone invites loading the
  skill as the whole task and skipping what it says.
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
| Reminder only fires in one workspace | the entry lives in that workspace's `.zcode/config.json` | register at user scope in `~/.zcode/cli/config.json` |
| Hook registered but silent | workspace hooks are `pending_trust` | register at user scope, or `hooks trust grant` with the full 64-char digest |
| `workspace_hooks_snapshot_mismatch` on grant | truncated digest | pass the complete digest from `trust review` |
| Hook still not running after a config edit | config is snapshotted at startup | restart ZCode |
| Throttle leaks across conversations | `${CLAUDE_SESSION_ID}` missing | parse `sessionId` from the stdin payload |

## Verify a hook works

```bash
echo '{"sessionId":"test","tool_name":"Write","tool_input":{"file_path":"/tmp/a.md"}}' \
  | bash ~/.zcode/hooks/md-skill-reminder.sh
# one JSON line — this hook has no throttle, so a second call prints it again

grep '"hook.run.allowed"' ~/.zcode/cli/log/zcode-$(date +%F).jsonl | tail -3
```

`hook.run.allowed` records carry `matcher`, `toolName`, `source` (`config.PreToolUse.0.0` for user
level, `project.workspace-hook-…` for workspace level) and `durationMs`. A `sourceKind: "user"`
record with `toolName: "Write"` proves user-scope hooks reach the built-in file tools.
