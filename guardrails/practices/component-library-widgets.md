<!-- Local addition, not part of upstream currents-dev/playwright-best-practices-skill (MIT).
     Drop this file into testing-patterns/ of a local copy of that skill. -->

# Component Library Widgets

## Table of Contents

1. [Trigger Semantics (Hover vs Click)](#trigger-semantics-hover-vs-click)
2. [Hover-Triggered Dropdown Menus](#hover-triggered-dropdown-menus)
3. [Click-Triggered Dropdowns](#click-triggered-dropdowns)
4. [Controlled Inputs (Vue/React)](#controlled-inputs-vue-react)
5. [Synthetic Events vs Trusted Input](#synthetic-events-vs-trusted-input)
6. [Common Issues & Solutions](#common-issues--solutions)
7. [Anti-Patterns to Avoid](#anti-patterns-to-avoid)

> **When to use**: Testing UIs built with component libraries (TDesign, Ant Design, Element Plus, Arco, Vuetify) — dropdown menus, date pickers, cascaders, select inputs — where each library defines its own open/trigger semantics and controlled-input behavior.

---

## Trigger Semantics (Hover vs Click)

Component libraries wrap native widgets in custom popups whose **open trigger varies per component and per prop**. Before interacting, check the library's default:

```bash
# TDesign Vue Next: dropdown trigger default
grep -A 8 "trigger" node_modules/tdesign-vue-next/es/dropdown/props.mjs
```

| Library           | Widget             | Default trigger              | Valid values                                  |
| ----------------- | ------------------ | ---------------------------- | --------------------------------------------- |
| TDesign Vue Next  | Dropdown           | `hover`                      | `hover`, `click`, `focus`, `context-menu`     |
| Ant Design (React)| Dropdown           | `hover` (array supported)    | `hover`, `click`, `contextMenu`               |
| Element Plus      | Dropdown/Tooltip   | `hover`                      | `hover`, `click`, `focus`, `contextmenu`      |

If the app sets `trigger="click"`, treat it as a Click-Triggered Dropdown. If unspecified, assume `hover`.

## Hover-Triggered Dropdown Menus

A hover-triggered menu **ignores clicks on the trigger** — `click()` dispatches `pointerdown`/`click` but no `mouseenter`, so the popup never opens. Hover the trigger first, then act on the menu content:

```typescript
import { test, expect } from '@playwright/test';

test('opens a hover-triggered dropdown and clicks an item', async ({ page }) => {
  await page.goto('/admin/list');

  const trigger = page.locator('.t-dropdown').filter({ hasText: 'More' });
  await trigger.hover();                                   // fires mouseenter → popup opens
  const menu = page.locator('.t-dropdown__menu');          // TDesign menu container
  await expect(menu).toBeVisible();

  await menu.getByRole('link', { name: 'Publish' }).click();
  await expect(page.getByText('Confirm publishing?')).toBeVisible();
});
```

Notes:

- Prefer `hover()` over `page.mouse.move(x, y)`: the locator form auto-scrolls and resolves the target first.
- While the pointer stays over the trigger/menu, the popup stays open; moving the pointer away closes it. Keep subsequent clicks inside the popup.
- A failing `hover()` that reports "waiting for element to be visible and stable" usually means the element is occluded by a leftover overlay — dismiss stale masks/dialogs before retrying.

## Click-Triggered Dropdowns

With `trigger="click"`, click the trigger, wait for the popup, then click the option:

```typescript
await trigger.click();
const option = page.getByRole('option', { name: 'United States' });
await option.click();
```

Some libraries keep custom options as plain list items rather than ARIA options — fall back to `menu.getByText('United States')` scoped to the popup container.

## Controlled Inputs (Vue/React)

Frameworks re-render inputs from component state. Assigning `input.value` directly **does not** update that state, so the change silently reverts on the next render:

```typescript
// ✗ Reverts when Vue/React re-renders (no input event fired)
await input.evaluate((el) => { (el as HTMLInputElement).value = 'Hello'; });

// ✓ Fires the input event the framework listens for
await input.fill('Hello');

// ✓ Per-key events when a component listens on keydown/keyup
await input.pressSequentially('Hello');
```

Additional rules for controlled widgets:

- Use `check()` / `uncheck()` on checkboxes and radios instead of clicking labels programmatically — they wait for the state change.
- Validation bound to `blur` requires focus to leave the field: `fill()` ends focused, so follow with `page.keyboard.press('Tab')` or click elsewhere.
- Never dispatch synthetic events (`el.dispatchEvent(new MouseEvent('click'))`) to drive framework handlers — synthetic events are untrusted, skip framework event semantics, and leave the DOM in a state the framework did not author.

## Synthetic Events vs Trusted Input

| Aspect                | Trusted input (`click()`, `hover()`, `fill()`) | Synthetic (`el.click()`, `dispatchEvent`)            |
| --------------------- | ---------------------------------------------- | ---------------------------------------------------- |
| `isTrusted`           | `true`                                         | `false` — some libraries ignore untrusted events     |
| Full event sequence   | `pointermove` → `pointerdown` → `mouseup` …    | Only the single event you dispatch                   |
| Native behaviors      | Focus change, hover popups, text caret         | None                                                 |
| Framework state write | Goes through the framework's own listeners     | Bypasses or half-triggers them                       |

Playwright's input API drives the browser's real input pipeline; synthetic DOM events do not. When a widget ignores synthetic events, switch to the trusted API instead of adding more dispatch workarounds.

## Common Issues & Solutions

| Issue                                              | Solution                                                                                     |
| -------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Dropdown menu never opens on click                 | Trigger is `hover` — use `locator.hover()` on the trigger, then interact with the popup       |
| Menu closes before the item click lands            | Pointer left the popup area — hover the item inside the popup, or click directly via locator  |
| Wrong row's menu opened                            | Mouse path crossed another trigger — scroll target into view first, then hover it directly    |
| Input value resets after setting it                | Controlled component — use `fill()` instead of assigning `value`                              |
| Validation error stays after filling the field     | Validation listens on `blur` — move focus away after `fill()`                                 |
| Save/submit button never found inside the form     | Action bars often live **outside** the `<form>` element (e.g. a `.submit-box` sibling) | Scope the locator to the page/section, not the form tag |
| Overlay/mask from a previous step blocks clicks    | Dismiss it (`Escape`, close button) before acting; do not force-click through overlays        |

## Anti-Patterns to Avoid

| Anti-Pattern                                             | Problem                                              | Solution                                              |
| -------------------------------------------------------- | ---------------------------------------------------- | ----------------------------------------------------- |
| `el.click()` / `dispatchEvent` to open menus             | Untrusted event, no hover semantics, popup may not open | `locator.hover()` then click the menu item          |
| `input.value = 'x'` via `evaluate`                       | Controlled input reverts; no input event             | `locator.fill('x')`                                   |
| Hard-coded pixel coordinates over widget popups          | Breaks on scroll, viewport, or popup reposition      | Locator-based click scoped to the popup               |
| Retrying the same failed interaction                     | Root cause is semantic (wrong trigger), retrying hides it | Check the widget's trigger prop, then pick hover/click |
| Leaving a dropdown/menu open between steps               | Stale overlays block subsequent interactions         | Press `Escape` or click elsewhere after finishing     |
| Continuing a form after script-injected state            | Injected values are indistinguishable from user input — the run is invalid | Discard the form (`reload` clears SPA state), redo the flow with trusted input only |

## Related References

- **Locator strategies**: See [locators.md](../core/locators.md) for role/text/test-id priority
- **Auto-waiting**: See [assertions-waiting.md](../core/assertions-waiting.md) for actionability rules
- **Forms and validation**: See [forms-validation.md](forms-validation.md) for native form controls and blur-based validation
- **Debugging failed interactions**: See [debugging.md](../debugging/debugging.md) for troubleshooting workflows
