---
name: guardrails
description: Use when installing, adapting, or debugging agent behavior guardrails in ZCode — hooks that remind the model to read the codebase before writing, to load no-negative-echo before editing Markdown, and to load playwright-best-practices before browser work, including per-session throttling and workspace hook trust.
---

# Guardrails

Small PreToolUse hooks that put a rule in front of the model at the moment it matters, instead of
hoping it remembers a long AGENTS.md.

## What is in this plugin

| File | Role |
| --- | --- |
| `hooks/pre-write-reminder.sh.example` | Before `Write`/`Edit`: read the surrounding code, reuse before rewriting, verify for real. Advisory, 30 min / session |
| `hooks/skill-loaded-marker.sh.example` | On `Skill` calls: writes the marker a gate hook reads (`no-negative-echo` → md marker, `playwright-best-practices` → browser marker) |
| `hooks/md-skill-gate.sh.example` | Before editing `*.md`: **refuses** until `no-negative-echo` is loaded (marker fresh) |
| `hooks/browser-skill-gate.sh.example` | Before any `*browser_*` tool: **refuses** until `playwright-best-practices` is loaded |
| `hooks/residue-guard.py.example` | Before a Markdown write: **refuses** text that still carries echo residue (strikethrough, configurable phrases) |
| `hooks/residue-postcheck.sh.example` | After a Markdown write: injects the offending lines of whatever slipped through |
| `practices/black-box-gui-testing.md` | Manual GUI testing method: four phases, observation rules, anti-patterns, checklist |
| `practices/component-library-widgets.md` | TDesign / AntD / Element Plus widget semantics: hover vs click, controlled inputs, synthetic events |

Nothing here is auto-registered: a plugin's own `hooks/hooks.json` would run on install, so these
are shipped as `.example` files you register deliberately.

## Install

1. Copy the scripts you want somewhere stable and drop `.example`:

   ```bash
   mkdir -p ~/.zcode/hooks
   cp hooks/*.sh.example ~/.zcode/hooks/            # then rename each: mv x.sh.example x.sh
   ```

2. Register them. Put project-scoped rules in `<repo>/.zcode/config.json`:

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

   Keep all four in the workspace config: the browser gate needs the `Skill` marker hook next to it,
   and user-level entries do not fire for built-in tools.

3. Restart ZCode. Hook configuration is read at startup; editing the config mid-session has no effect.
   Editing a hook **script** does take effect immediately — scripts are read per call.

4. If the hooks live in a **workspace** config, grant trust once:

   ```bash
   Z=/Applications/ZCode.app/Contents/Resources/glm/zcode.cjs
   node $Z hooks trust review --workspace <repo> --json     # read bundleDigest + hookDeclarationDigest
   node $Z hooks trust grant  --workspace <repo> --hook-digest <full-64-char-digest>
   node $Z hooks trust status --workspace <repo> --json
   ```

   Until then the hooks are `pending_trust` and silently never run (the app log shows
   `config.project_hooks.pending_trust`).

## Gates: refuse until the skill is actually loaded

A reminder is easy to read and skip. Measured on a real 110-minute session: the advisory version
injected its text **20 times** (confirmed in the model I/O trace) and the agent called the skill
**0 times**.

A plain timer-based deny is not much better: it refuses the first call of a window, but the retry
passes whether or not the skill was loaded. That is a gate in name only.

The real check is a pair of hooks:

1. `skill-loaded-marker.sh` — `PreToolUse` with matcher `Skill`. When the Skill tool loads one of the
   gate skills, it touches `/tmp/zcode-<gate>-loaded.<sessionId>`.
2. `md-skill-gate.sh` / `browser-skill-gate.sh` — read that marker. Missing or older than `LOAD_TTL`
   (default 1800s) → `permissionDecision: "deny"` with the reason; the agent loads the skill, retries,
   and the call passes. `LOAD_TTL=0` keeps the marker valid for the whole session.

The marker hook must live in the same scope as the gates: user-level hooks do not fire for built-in
tools such as `Write`/`Edit`/`Skill`, so gates and marker belong in `<repo>/.zcode/config.json`.

## Loading the skill is not the same as following it

The gates above only guarantee the skill was loaded. A model can load it to clear the block and then
write a document that still says "previously this was wrong, now it is X". Two extra layers target
the artifact itself:

1. `residue-guard.py` (PreToolUse) inspects **the text being written** — `Write.content` /
   `Edit.new_string`, never the file on disk. A cleanup edit whose `old_string` holds the residue and
   whose `new_string` is clean therefore passes; only dirty incoming text is refused.
2. `residue-postcheck.sh` (PostToolUse) re-reads the written file and injects the matching lines.
   PostToolUse cannot block, so this is the visibility layer.

Only objective signals are checked: `~~strikethrough~~` and a phrase list. The list lives in
`~/.zcode/hooks/residue-terms.txt` (one per line) with four conservative defaults. Broad words such
as "corrected" / "originally" were rejected as defaults: a scan of one memory directory produced 117
hits, almost all legitimate ("a colleague said the old layout could be deleted").

## Hook contract

- Event: `PreToolUse`. Seven events exist: `SessionStart`, `UserPromptSubmit`, `PreToolUse`,
  `PermissionRequest`, `PostToolUse`, `PostToolUseFailure`, `Stop`.
- Input arrives on stdin as one JSON line: `tool_name`, `tool_input`, `sessionId`, `cwd`, `mode`,
  `riskLevel`, `sideEffectScope`.
- Output one JSON line: `{"hookSpecificOutput":{"hookEventName":"PreToolUse","additionalContext":"…"}}`.
  That text is injected into the conversation. `exit 0` passes, `exit 2` (or
  `"permissionDecision":"deny"`) blocks.
- `matcher` is a case-sensitive regex over the **tool name** (`Write|Edit|ApplyPatch`,
  `.*browser_.*`). It cannot see file paths — filter `file_path` inside the script.
- Throttling pattern used here: a marker file keyed by `sessionId`, compared against `mtime`.
  Keying by session means conversation A's reminder never suppresses conversation B's.

## Practices these hooks point at

- Playwright: [currents-dev/playwright-best-practices-skill](https://github.com/currents-dev/playwright-best-practices-skill) (MIT).
  The two files in `practices/` are additions to that skill; copy them into
  `testing-patterns/` of your local copy.
- Markdown delivery: [LB623/no-negative-echo](https://github.com/LB623/no-negative-echo) (MIT).
  Write the accepted state only; keep rejected alternatives in the session, not in the artifact.

## Pitfalls worth knowing (all verified)

| Symptom | Cause | Fix |
| --- | --- | --- |
| `Skill not found: <name>` although the folder exists | `description` in SKILL.md exceeds **1024 characters** → the skill is dropped silently | keep it under 1024 |
| Skill listed twice / UI shows `name:name` and invocation fails | the same skill is registered from two roots (e.g. `~/.zcode/skills/x` symlinked to `~/.agents/skills/x`) | keep exactly one registration |
| Hook never fires for `Write`/`Edit` | it is registered at **user** level; user-level entries do not fire for built-in file tools | register in `<repo>/.zcode/config.json` + grant trust |
| Hook registered but silent | workspace hooks are `pending_trust` | `hooks trust grant` with the full 64-char digest |
| `workspace_hooks_snapshot_mismatch` on grant | short/truncated digest | pass the complete digest from `trust review` |
| Hook still not running after config edit | config is snapshotted at startup | restart ZCode |
| Throttle misbehaves | `${CLAUDE_SESSION_ID}` missing | parse `sessionId` from the stdin payload instead |

## Verify a hook works

```bash
# feed a sample payload by hand
echo '{"sessionId":"test","tool_name":"Write","tool_input":{"file_path":"/tmp/a.md"}}' \
  | bash ~/.zcode/hooks/md-skill-reminder.sh
# expect one JSON line the first time, empty output the second time within 30 min

# and check the runner actually invoked it
grep '"hook.run.allowed"' ~/.zcode/cli/log/zcode-$(date +%F).jsonl | tail -3
```

`hook.run.allowed` records carry `matcher`, `toolName`, `source` (`config.PreToolUse.0.0` for user
level, `project.workspace-hook-…` for workspace level) and `durationMs`.
