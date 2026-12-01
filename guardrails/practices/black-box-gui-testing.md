<!-- Local addition, not part of upstream currents-dev/playwright-best-practices-skill (MIT).
     Drop this file into testing-patterns/ of a local copy of that skill. -->

# Black-Box GUI Testing (Live Page Verification)

## Table of Contents

1. [Quick Reference](#quick-reference)
2. [Core Principles](#core-principles)
3. [Phase 1: Planning from the Information You Have](#phase-1-planning-from-the-information-you-have)
4. [Phase 2: Environment Preparation](#phase-2-environment-preparation)
5. [Phase 3: Action → Observation Loop](#phase-3-action--observation-loop)
6. [Phase 4: Reporting](#phase-4-reporting)
7. [Anti-Patterns](#anti-patterns)
8. [Checklist](#checklist)

> **When to use**: Verifying a running web page the way a real user would — reproducing a frontend bug, checking form validation feedback, exploratory testing an unfamiliar page, or confirming a feature works after deploy. This is **manual/agent-driven GUI testing of a live page**, not test-code authoring. For writing automated Playwright tests, use the other references in this skill.

## Quick Reference

| Rule | Meaning |
| --- | --- |
| Black-box only | Interact through visible, operable elements. No JavaScript that mutates state or triggers handlers. |
| Screenshot = evidence | A test point without a screenshot you actually looked at is **incomplete**, pass or fail. |
| Read-only DOM reads are allowed | Structured snapshots / attribute queries corroborate the screenshot; they never replace it. |
| One action, then observe | Change one piece of state, then capture the resulting state before the next action. |
| Test ≠ fix | Record the defect and move on; do not edit the code under test mid-run. |
| No workarounds | If a GUI path fails, report it. Do not bypass via URL edits, keyboard tricks, `force`, or reload. |

## Core Principles

1. **Simulate a real user.** Only what the page exposes: click, type, scroll, hover, press keys, upload through the file chooser.
2. **Prohibited: side-effectful JavaScript.** Assignments to inputs, `dispatchEvent`, calling component methods, storage writes, fetch calls from `evaluate` are all out. So is constructing a URL to skip a flow, `force: true` to click through an overlay, or `Tab`-ing to a control that failed to click. Injection also invalidates the run: a form driven by injected values is indistinguishable from user input, so the evidence is worthless — reload and redo it with trusted input.
3. **Trust only observed facts.** Locators come from the current snapshot/accessibility tree/screenshot, never from memory, guessed text, or an assumed URL pattern.
4. **Separate setup from test.** Preparation may use any means (seeding data, logging in, starting services); once you declare "preparation complete, testing begins", the black-box constraints apply to everything after.
5. **Cross-validate visual and structural.** Every state needs both a viewed screenshot and a structural read. When they disagree, the screenshot wins for anything visual (overlap, truncation, contrast, animation timing).
6. **Verify the field you just touched.** After typing/checking/uploading, re-read that field's value *and* its error text in the same observation — validation state is where silent regressions hide.

## Phase 1: Planning from the Information You Have

| Input | Action |
| --- | --- |
| Explicit steps and expected results | Skip planning; execute. |
| A feature/bug description | Lightweight plan: objective, acceptance criteria, execute without asking. |
| Only a URL or "test it" | Explore first (screenshot the page, identify page type and controls), then plan by priority — **P0** main flow, **P1** interaction feedback (loading, toast, disabled, navigation), **P2** input boundaries (empty, long, special chars, double submit), **P3** layout and styling. Show the plan and start P0 immediately. |

Stop and ask before writing real data (orders, payments, deletions) or when credentials the user must supply are missing.

## Phase 2: Environment Preparation

Allowed: start/restart services, edit config, seed test data, pre-login via whatever mechanism the tooling supports.

- Declare the transition out loud: **"Environment preparation complete; formal testing begins."**
- Setup may only make the feature reachable — never pre-trigger the behavior under test (do not insert the order you are about to "test").
- If a defect turns out to be environmental, mark the test point invalid, return to preparation, and restart that point from the beginning. Say so in the report.
- Record every setup action so the reader can separate pre-existing state from test-produced state.

## Phase 3: Action → Observation Loop

### Acting

- Resolve the target from ground truth each time; in multi-tab sessions, list tabs and confirm the target before a batch of actions.
- Prefer the tooling's trusted input API (`click()`, `hover()`, `fill()`, `check()`, `setInputFiles()`) over coordinate pokes or synthetic events.
- Respect component semantics: hover-triggered menus ignore clicks, controlled inputs revert when their value is assigned directly, submit buttons may live outside the `<form>` element.
- When an action fails: re-observe first (fresh snapshot + screenshot), then classify — element genuinely missing (page bug → record, skip) vs stale locator (rebuild from the new facts). Do not retry the identical call.
- Unsupported operation by the runtime (file upload, gesture): mark "unsupported by runtime". Never fake success.

### Observing

Observe at: initial load, after every interaction, after every state change (dialog, toast, list refresh, echo, enable/disable), at the end of the test point, and whenever the page renders content DOM text cannot capture (canvas, SVG, charts, images, video).

| Dimension | What to check |
| --- | --- |
| Presence | Key elements exist and are visible |
| Content | Text, numbers, formatting match expectation |
| State | URL, appearance/disappearance, enable/disable, echoed values |
| Layout | Overlap, occlusion, truncation, misalignment — separate real defects from intentional overlays |
| Visual quality | Contrast, spacing, typography, consistency |

Transient states (toast, tooltip, loading, animation) must be captured **inside one tool call / one script**: before-screenshot → action → wait for the condition → after-screenshot, then view both. For stable pages a single screenshot is enough — but it still must be taken and viewed.

Persist evidence: keep a dedicated folder (e.g. `gui-test-screenshots/`) and name files by test point (`t3_after_save.png`). If the tooling returns an artifact path, copy it there; if it only returns an image, say so instead of inventing a path.

Console/network errors: register read-only listeners at the start if the tooling supports it, and list error-level entries per step in the report. If it does not, use visible error manifestations and state that console data was unavailable.

## Phase 4: Reporting

For each test point: **passed** / **failed** (reproduction steps + screenshot) / **blocked** (reason), plus console errors keyed to the step where they appeared.

- Every point references a screenshot you actually viewed; use a real path or the returned image, never a fabricated one.
- Interleave text and images (markdown image syntax) rather than dumping screenshots at the end.
- Include the environment-preparation actions so state produced by setup is distinguishable from state produced by the test.

## Anti-Patterns

| Anti-pattern | Why it invalidates the result | Do instead |
| --- | --- | --- |
| `page.evaluate(() => { el.value = 'x' })` | No input/change event; component state never updates; validation logic never runs | `locator.fill('x')`, then Tab/blur if validation is blur-bound |
| `el.click()` / `dispatchEvent(new MouseEvent('click'))` | Untrusted event; hover/pointer sequences skipped | `locator.hover()` then `locator.click()` |
| Clicking through an overlay with `force: true` | Masks a real occlusion defect | Dismiss the overlay, or report the occlusion |
| Continuing after injection "because the value looks right" | The run is contaminated; later failures are unattributable | Discard the form (reload clears SPA state), redo with trusted input |
| Reading the DOM and calling a UI check "passed" | DOM text cannot see overlap, contrast, broken images, animation | Screenshot + view it, then corroborate with the DOM |
| Batching five actions before looking | Transient feedback is gone; impossible to attribute a failure | One state change, one observation |
| Retrying a failed click unchanged | Hides a semantic cause (wrong trigger, occluded target) | Re-observe, reclassify, adjust the interaction |

## Checklist

- [ ] Plan states P0–P3 (or explicit steps were provided)
- [ ] "Preparation complete; testing begins" declared before the first test action
- [ ] No side-effectful injection anywhere in the run
- [ ] Every observation has a viewed screenshot **and** a structural read
- [ ] Transient states captured in the same call (before/after)
- [ ] Post-input re-read of the touched field: value + error text
- [ ] Failures classified (page bug vs locator) and either recorded or handled
- [ ] Evidence folder populated, file names map to test points
- [ ] Report separates passed / failed / blocked, with console errors per step
