---
name: sidebar-redesign
description: Redesign this Vue 3 app's UI from a top nav bar into a modern SaaS-style interface with a left vertical sidebar, a fixed design system (dark sidebar, light content, indigo accent), and consistent spacing. Use when asked to redesign, restyle, or modernize the app's layout/navigation, or to add a sidebar nav.
---

# Sidebar Redesign

Converts this app's top nav bar (`App.vue`'s `.nav-tabs`) into a left vertical sidebar and applies a fixed, opinionated modern-SaaS design system across every view. This is a **visual/structural** redesign only — no route, data-fetching, or business-logic changes. Every existing route, filter, and API call must keep working exactly as before.

This skill always **plans before it touches code**. Do not skip straight to editing files.

## Design system (fixed — do not improvise different values)

Apply these tokens everywhere. Define them once as CSS custom properties in `App.vue`'s global (non-scoped) `<style>` block, then use `var(--token)` in every component instead of hardcoded hex values.

```css
:root {
  /* Neutrals */
  --gray-50: #f8fafc;
  --gray-100: #f1f5f9;
  --gray-200: #e2e8f0;
  --gray-300: #cbd5e1;
  --gray-400: #94a3b8;
  --gray-500: #64748b;
  --gray-600: #475569;
  --gray-700: #334155;
  --gray-800: #1e293b;
  --gray-900: #0f172a;

  /* Accent (indigo) */
  --accent: #4f46e5;
  --accent-hover: #4338ca;
  --accent-subtle: #eef2ff;
  --accent-ring: #6366f1;

  /* Semantic */
  --success: #16a34a;   --success-bg: #dcfce7;   --success-text: #166534;
  --warning: #d97706;   --warning-bg: #fef3c7;   --warning-text: #92400e;
  --danger:  #dc2626;   --danger-bg:  #fee2e2;   --danger-text:  #991b1b;
  --info:    #4f46e5;   --info-bg:    #eef2ff;   --info-text:    #3730a3;

  /* Spacing scale (4px base) */
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px; --space-4: 16px;
  --space-6: 24px; --space-8: 32px; --space-12: 48px; --space-16: 64px;

  /* Radius */
  --radius-sm: 6px; --radius-md: 10px; --radius-lg: 16px; --radius-full: 999px;

  /* Shadow */
  --shadow-sm: 0 1px 2px rgba(15,23,42,0.06), 0 1px 3px rgba(15,23,42,0.08);
  --shadow-md: 0 4px 6px rgba(15,23,42,0.07), 0 2px 4px rgba(15,23,42,0.06);
  --shadow-lg: 0 10px 15px rgba(15,23,42,0.08), 0 4px 6px rgba(15,23,42,0.05);

  --sidebar-width: 264px;
}
```

**Sidebar** — dark, fixed, full-height:
- `position: fixed; top: 0; left: 0; width: var(--sidebar-width); height: 100vh; background: var(--gray-900); overflow-y: auto;`
- Brand/logo block at top (`padding: var(--space-6) var(--space-4)`), nav item list below.
- Each nav item: icon (inline SVG, 18-20px, matching the app's existing no-emoji icon convention — see `Inventory.vue`'s search icon for the pattern) + label, `padding: var(--space-3) var(--space-4)`, `border-radius: var(--radius-md)`, `color: var(--gray-300)`.
- Active item: `background: var(--accent); color: white;` (filled pill), inactive hover: `background: rgba(255,255,255,0.06)`.
- Bottom of sidebar (optional, only if the app already has an equivalent, e.g. a profile menu): keep it, restyle to match.

**Main content area:**
- `margin-left: var(--sidebar-width); background: var(--gray-50); min-height: 100vh;`
- Page container padding: `var(--space-8)`.
- Existing filter bar (if present) becomes a horizontal bar at the top of the content area, not inside the sidebar.

**Cards/tables/badges** (retarget existing `.card`, `.table-container`, `.badge`, `.stat-card` classes to the new tokens, don't invent new class names unless a new pattern is genuinely needed):
- `.card`: `background: white; border: 1px solid var(--gray-200); border-radius: var(--radius-lg); box-shadow: var(--shadow-sm);` — increase from any smaller existing radius.
- Table header rows: `background: var(--gray-50); color: var(--gray-500); text-transform: uppercase; font-size: 0.75rem; letter-spacing: 0.04em;`
- Badges: keep the existing pastel-bg/dark-text pairing convention, just remap hex values to the semantic tokens above.
- Buttons: primary action buttons use `background: var(--accent)` / `background: var(--accent-hover)` on hover, `border-radius: var(--radius-md)`.
- Normalize spacing: every card/section gap becomes `var(--space-6)` or `var(--space-8)`, every internal card padding becomes `var(--space-6)`. Sweep out one-off `padding: 14px`/`18px`/etc. values in favor of the scale.

No emojis anywhere (matches existing project convention). Icons are inline SVG only.

## Workflow

### 1. Survey (read-only)
Use an Explore agent (or read directly if scope is small) to map:
- `client/src/App.vue` — current `.nav-tabs` structure, exact nav items/routes, existing global CSS classes and their current values (so you know what you're replacing).
- `client/src/main.js` — full route list (every path that needs a sidebar nav item).
- Every file under `client/src/views/` and `client/src/components/` — current spacing/padding/border-radius values, any inline styles, any scoped styles that duplicate global ones.
- `client/CLAUDE.md` for this app's Vue conventions (Options-wrapped Composition API, no `<script setup>`, global non-scoped classes in `App.vue`, scoped classes per-component) — the redesign must follow these, not introduce new patterns.

### 2. Plan
Write a concrete plan (if invoked while Plan Mode is active, use the normal plan-mode file; otherwise write the plan as a message and get explicit confirmation before proceeding — do not start editing on an implicit go-ahead). The plan must include:
- The full nav item list for the sidebar (label, icon, route), in what order.
- A file-by-file list of what changes: `App.vue` (design tokens + sidebar markup + layout shift), and for each view/component file, what specifically changes (spacing normalization, card/table restyle) — don't rewrite files that need no visual change.
- Confirmation that no route paths, API calls, props, or emitted events change — only templates/styles.
- A note on responsive behavior: if the app has no existing mobile/responsive handling, state explicitly that this redesign targets desktop widths (matching current app scope) unless the user asks for responsive collapse behavior too.

Get the plan approved before writing any code.

### 3. Execute
Per this project's `CLAUDE.md`: **any creation or significant modification of a `.vue` file must be delegated to the `vue-expert` subagent** — this applies here without exception, including `App.vue`. Sequence the work so dependent steps don't race:
1. First (blocking): `App.vue` — add the design tokens to the global stylesheet, restructure the template into `<aside class="sidebar">...</aside><main class="content">...</main>`, migrate nav links into the sidebar, update global `.card`/`.badge`/`.table-container`/etc. rules to reference the new tokens.
2. Then (can parallelize across independent view files): sweep each view/component for spacing normalization and any component-scoped color values that should now reference the shared tokens (scoped styles can't use `:root` vars from another file directly unless the vars are on `:root` globally — confirm `var(--token)` resolves correctly from scoped `<style>` blocks, since custom properties inherit through the DOM regardless of scoping).

Delegate this as one or more `vue-expert` agent calls with the approved plan's exact file list and per-file instructions — don't leave the subagent to improvise the palette or spacing scale, hand it the token table above verbatim.

### 4. Verify
Per this project's `CLAUDE.md`, use Playwright MCP (`mcp__playwright__*`) against `http://localhost:3000`:
- Screenshot every route in the new sidebar layout — confirm the active nav item highlights correctly on each page, content isn't clipped/overlapped by the sidebar, and no route lost functionality (filters, tables, buttons still work).
- Confirm `npm run build` succeeds with no errors.
- Spot-check that data still loads on each view (the redesign must not touch `setup()` logic, only templates/styles — if any script changes turn out to be necessary, that's a signal the plan scope was wrong and needs re-confirming with the user).
