# The 9Router family design language (port, don't reimagine)

When this router's dashboard should look like the 9Router family (decolua/9router, 9router-go, 9router-rust), port their actual code — all three share the design system. **Port component grammar, not just the token file:** their tokens alone produce a generic-looking page; the character lives in the component class strings.

## Sources (fetch raw, not web_search)

- `decolua/9router` `src/app/globals.css` — the origin of the tokens.
- `luqman-v1/9router-go` `web/src/index.css` — the ported tokens + font-faces, same Svelte stack as this project.
- `luqman-v1/9router-go` `web/src/components/analytics/SummaryKpiCards.svelte` — KPI card grammar.
- `luqman-v1/9router-go` `web/src/components/analytics/AnalyticsView.svelte` — section container + table grammar.
- `luqman-v1/9router-go` `web/src/components/TopBar.svelte`, `Sidebar.svelte`, `web/src/lib/nav.ts`, `web/src/lib/compactNumber.ts` — chrome and formatting.

## Tokens (Tailwind v4, `@theme inline` over `--app-*` vars)

- **Brand:** terracotta `#E56A4A` (scale 50–900: `#fdf1ed`, `#fadccf`, `#f4b59c`, `#ee8d6a`, `#ea7855`, `#e56a4a`, `#cc5236`, `#a64027`, `#7a2f1d`, `#4d1e12`); `--color-primary: #e56a4a`. Brand color appears on ACTIVE states only (nav item `bg-primary/10 text-primary`, filled icon, focus rings, value colors) — not as decorative fills.
- **Themes:** light "warm paper" (`--app-bg: #fdfaf6`, surfaces `#ffffff`/`#f4f4f5`/`#e7e7e9`, borders `#e5e7eb`/`#f1f1f3`, text `#0a0a0a`/`#6b7280`/`#9ca3af`, frosted sidebar `rgba(244,241,236,.85)`); dark charcoal (`#1a1a1a`, `#262626`/`#303030`/`#3a3a3a`, borders `#333333`/`#2a2a2a`, text `#ededed`/`#9ca3af`/`#6b7280`, sidebar `rgba(30,30,30,.85)`). `dark` class on `<html>`, persisted, defaults light.
- **Radii:** `--radius-brand: 10px` (tiles/controls), `--radius-brand-lg: 14px` (KPI cards).
- **Shadows:** `--shadow-soft: 0 1px 2px rgba(0,0,0,.04)` (KPI cards ONLY — see mixed-container rule), `--shadow-warm: 0 2px 12px -2px rgba(229,106,74,.18)`, `--shadow-elevated: 0 12px 28px -4px rgba(60,50,45,.06)`, focus `0 0 0 3px rgba(229,106,74,.18)`. Dark theme overrides the alphas.
- **Status tones:** success `#10b981`, warning `#f59e0b`, danger `#cf222e`, info `#3b82f6`; pills `bg-tone/10 text-tone border border-tone/20 text-[10px] font-bold`.

## Mixed container treatment (the part tokens don't tell you)

Their app mixes two container styles deliberately:

1. **KPI cards** (`SummaryKpiCards`) — soft: `bg-surface border border-border-subtle rounded-[14px] shadow-[var(--shadow-soft)] flex min-w-0 flex-col gap-1 px-4 py-3`, in a `grid min-w-0 grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-6 sm:gap-4`. Label: `text-text-muted text-sm uppercase font-semibold`. Value: `truncate text-2xl font-bold` colored by metric (input/primary, cached/info, output/success, cost/warning, failing/red-500). Sub: `text-[10px] text-text-muted truncate`.
2. **Section containers** (`AnalyticsView`) — flat and sharp: `bg-surface border border-border` with NO radius and NO shadow, header row `px-4 py-2.5 border-b border-border-subtle` + `font-headline text-sm font-bold text-text-main`.

Do not give everything radius + shadow (reads as generic SaaS) and do not flatten everything (loses their card softness).

## Table grammar

`text-xs` tables; `py-1.5` dense rows; `divide-y divide-border/50`; headers `text-xs font-semibold text-text-muted uppercase tracking-wide`; ids/paths/counts `font-mono text-[11px]`; row hover `hover:bg-surface-2 transition-colors`; `table-fixed` + `min-w-[...]` + `overflow-x-auto` wrappers. Empty states are quiet: `text-text-muted text-xs` centered, no oversized icon.

## TopBar chrome

`h-16 bg-vibrancy backdrop-blur-xl border-b border-border-subtle px-4 lg:px-8`; two-row title stack (`font-headline text-sm font-bold` + `text-xs text-text-muted`); search as a bordered button `rounded-lg border border-border bg-surface-2 px-2.5 py-1.5 text-xs` with icon 16px + kbd hint `rounded border border-border bg-bg px-1 font-code text-[10px] text-text-subtle` "Ctrl K".

## Sidebar

- `w-72` — match it exactly; a narrower sidebar wraps labels like "Endpoint & Key" to two lines. `bg-sidebar backdrop-blur-xl border-r border-border-subtle`.
- Brand: 9×9 **neutral** tile (`bg-surface-2 border border-border-subtle`) holding the glyph/favicon; if a letter, `text-primary`. Not a solid brand-colored block.
- Nav: grouped main / "Advanced Features" / "System"; group labels `text-xs font-semibold text-text-muted/60 uppercase tracking-wider`; items `px-3 py-1.5 rounded-lg text-[13px]`; active `bg-primary/10 text-primary font-medium` + `.fill-1` icon; count badges `rounded-full px-1.5 py-0.5 text-[10px] font-semibold tabular-nums bg-surface-2 text-text-subtle` (warn `bg-warning/15 text-warning`).

## Fonts (self-hosted, never a CDN)

Inter (body/headline), JetBrains Mono (`--font-code`), Material Symbols Outlined for every icon (`.material-symbols-outlined`, liga on, `.fill-1` for active). Ship latin + latin-ext subsets as woff2 in `web/src/assets/fonts/`; the font files can be copied from 9router-go's `web/src/assets/`.

## Numbers

Compact formatting everywhere large counts appear: `fmtCount` → 331.5M / 12.3K / 1.2B; `fmtBytes` → 126.9 MB. Their KPI cards and tables never show raw digit strings.

## Backdrop

Terracotta landing grid behind the main area (in `index.css`, not a component `<style>`): two 1px line-gradients at 40px, opacity .08 light / .04 dark.
