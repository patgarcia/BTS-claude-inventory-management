---
name: vue-optimize
description: Analyze this app's Vue 3 component structure and produce a prioritized report of performance optimizations and code-reuse opportunities (reactivity waste, re-render triggers, duplicated template/logic/CSS worth extracting). Use when asked to audit, analyze, optimize, or find duplication in Vue components; analysis-only by default, applies fixes only on request.
---

# Vue Component Optimization Audit

Analyzes the components under `client/src/` and produces a **prioritized findings report** covering performance and code reuse. This skill is **read-only by default** — it never edits files unless the user explicitly asks for fixes to be applied after seeing the report.

The audit must be grounded in this app's actual conventions (see `client/CLAUDE.md` and the patterns in `App.vue`): Options-wrapped Composition API with `setup()` (no `<script setup>`), raw data in refs with derived data in computed properties, global non-scoped utility classes in `App.vue`, custom SVG charts, and i18n via `client/src/locales/`. Do not recommend patterns this codebase deliberately avoids (e.g. migrating to `<script setup>`, adding Pinia, or pulling in a chart library) unless the user asks about them.

## Scope

Default scope is every `.vue` file in `client/src/views/` and `client/src/components/`, plus `client/src/App.vue` and `client/src/api.js` for cross-cutting patterns. If the user names specific files or a feature area, restrict to that plus anything it directly imports.

## Workflow

### 1. Survey (read-only)

Read every in-scope file. For a full-app audit, delegate the reading to one or more **Explore** agents to keep the main context lean; have them return, per file:

- Line counts for template / script / style blocks, and total.
- All `v-for` usages with their `:key` expressions.
- All computed properties, methods, and watchers, noting which methods are called from template interpolations.
- All refs and what kind of data they hold (primitives vs large arrays/objects).
- Any `console.log`/debug statements, commented-out code, or dead exports.
- Scoped CSS rules and their approximate duplication with other files' scoped CSS or `App.vue` globals.
- Formatting helpers (currency, date, number, percent) defined locally in the component.

### 2. Analyze

Evaluate the survey against these checklists. Every finding must cite `file:line` and be verifiable by reading the cited code — no speculative findings.

**Performance:**

- `v-for` keyed by `index` or unkeyed — project rule is unique domain keys (`sku`, `month`, order id). Flag every violation.
- Methods called in template interpolations that recompute on every render (e.g. `formatCurrency(row.total)` is fine per-row, but a method that filters/sorts/reduces an array inside the template must become a computed).
- Filtering/sorting/aggregation done in `methods` or inline in the template instead of computed properties (loses caching).
- Watchers that only derive state reproducible as a computed property.
- Large static datasets or lookup tables held in deep-reactive refs — candidates for `shallowRef`, `markRaw`, or plain module constants when nothing mutates them.
- Expensive work in lifecycle hooks that re-runs on every filter change when it could be computed once and derived.
- Components rendering large tables (this app renders 250-order and 32-SKU tables) — flag only if there's measurable jank risk (nested loops per row, per-cell method calls doing non-trivial work); do not reflexively recommend virtualization for lists this size.
- `v-show` vs `v-if` misuse on expensive subtrees (modals in this app mount per-open with `v-if` — keep that pattern).
- Leftover debug logging in render paths (e.g. a formatter that logs on every call runs hundreds of times per render).
- Missing route-level code splitting in `client/src/main.js` (static imports of every view) — one finding, not per-view.

**Code reuse:**

- Duplicated formatting helpers across components (currency/date/number formatters redefined per file) — candidate for a shared `client/src/utils/format.js`.
- Repeated template structures across views (stat/KPI cards, table+header+search shells, modal scaffolding, badge/status pills, empty states) — candidate shared components. Name the concrete files and line ranges that would collapse into each proposed component, and only propose extraction when there are 3+ instances or the duplication is complex; two similar-but-diverging blocks are often fine left alone.
- Duplicated `setup()` logic across views (fetch-on-mount + loading/error state + refetch-on-filter-change) — candidate composable (e.g. `useFilteredFetch`), consistent with the existing raw-refs + computed convention.
- Scoped styles that re-declare what `App.vue` globals or design tokens already provide, or hardcode hex values that duplicate the `--gray-*` / `--accent` / semantic tokens.
- Near-identical modal components (this app has several `*DetailModal.vue` files) — assess whether a generic base modal plus slots would genuinely reduce code, and say so honestly if the divergence makes extraction not worth it.

**Structure:**

- Components over ~400 lines or mixing several responsibilities (data fetching + three unrelated chart sections) — suggest splits along template section boundaries.
- Prop drilling more than two levels deep, or events re-emitted through intermediaries.
- Anything imported but unused, or exported but never imported.

### 3. Report

Produce a single report as the final message. Format:

1. **Summary table** — one row per finding: severity (High = measurable render cost or correctness-adjacent, Medium = real but minor cost or clear reuse win, Low = polish), category (`performance` / `reuse` / `structure`), file:line, one-line description.
2. **Detail sections** ordered by severity. Each finding gets: the cited code (short excerpt), why it costs something (be specific — "recomputes the 250-row filter on every keystroke", not "is inefficient"), and the concrete fix with a short before/after snippet in this codebase's style (Options-wrapped Composition API, no `<script setup>`).
3. **Suggested order of work** — group findings into a few batches that can each be applied and verified independently.

Do not pad the report. If a category has no findings, say so in one line. If the codebase already does something well (e.g. consistent computed-property usage), note it briefly so the user knows it was checked rather than skipped.

### 4. Apply fixes (only on explicit request)

If — and only if — the user asks to apply some or all findings after reviewing the report:

- Per this project's `CLAUDE.md`, **all `.vue` file modifications must be delegated to the `vue-expert` subagent**, handing it the exact findings (file, lines, before/after) rather than the whole report.
- Non-`.vue` extractions (`utils/format.js`, composables) may be edited directly, but their adoption inside components still goes through `vue-expert`.
- Batch by the "suggested order of work" groups; after each batch, verify with Playwright MCP against `http://localhost:3000` that every affected view still renders and its data loads, and run the project's tests (`/test` skill) if backend-adjacent files changed.
- Comment the WHY on any non-obvious change, per project code style.
