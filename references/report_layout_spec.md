# Editorial A4 Report Layout Specification

Combine consulting decision-backward structure (`mbb-page-maker`), Chinese serif typography (`data-analysis-html-report`), and visual QA gating (`visual-review-skill`).

## 1. Typography & Punctuation Contract
Use exact `@font-face` `unicode-range` separation in CSS (and apply the exact same font stack to inline `<svg>` text and Playwright PDF header/footer templates):
- **SimSun (`宋体`)**: `U+2018-2019, U+201C-201D, U+2014, U+2026, U+3000-303F, U+4E00-9FFF, U+FF00-FFEF` (guarantees Chinese text AND curly double quotes `“”` render in SimSun).
- **Times New Roman**: `U+0000-00FF, U+0100-024F, U+2013, U+2200-22FF` (English, digits, percentages, units).
- **Zero middle dots**: Never use `·`, `•`, `・`, or `●` anywhere (titles, venue names, bullet markers, charts, headers/footers). Use clean CSS square markers, colons, spaces, commas, or parentheses.

## 2. Spacious A4 Pacing & Anti-Text-Wall Rules
- **Margins & font floors**: `@page { size: A4 portrait; margin: 18mm; }`; body `10.5pt` with `line-height: 1.72`; tables `9.2pt` with `8px 9px` padding.
- **Micro-blocks**: Keep every bullet/paragraph ≤ 2 lines (~90–120 Chinese chars) with a bold lead-in label. Never inline `① ... ② ... ③ ...` inside one paragraph; use vertical `<ol>` lists.
- **Pure inline vector SVG charts**: Render bar charts and commute-vs-budget quadrant plots as inline `<svg>` so every chart inherits the exact SimSun + Times New Roman typography and stays infinitely sharp at print zoom.

## 3. Standard Multi-Page Information Architecture
1. **Page 1 (Cover + Executive Summary + TOC)**: Full-width banner (single-line title), 2×2 constraint KPI cards, 3–4 executive conclusion bullets, 2-column page directory.
2. **Page 2 (Master Comparison Table)**: Single wide comparison table covering ONLY user-requested occupancy scenarios (e.g., `10 人 5 间` and `10 人 6 间`), plus concise evidence-tag definitions.
3. **Page 3 (Visual Decision Charts)**: Two spacious inline SVG exhibits (per-person budget comparison vs. red line + commute time vs. budget quadrant) with 2-sentence reading takeaways.
4. **Page 4 (Seasonal Constraints & Activity Architecture)**: 2 cards for climate/transport/safety boundaries + 4 structured activity beats that include non-participating members fairly.
5. **Tier-1 Deep-Dive Plans (2 Dedicated Pages Each)**:
   - *Page A*: Header bar with key per-person price, dual HD photos (or photo + 4-bullet split card), 3 concise pros/cons micro-blocks, side-by-side Day 1 / Day 2 itinerary cards (time pill inline before bold heading).
   - *Page B*: Clean 4-column itemized budget table + vertical numbered pre-deposit verification checklist with quick-dial phone tags.
6. **Tier-2 Backup Plans (1 Dedicated Page Each)**: Photo + objective highlights/tradeoffs + compact 2-row budget table + preconditions.
7. **Over-Budget Warnings & Downgraded Options (1 Page)**: Transparent explanation of why high-profile venues were excluded/demoted (builds trust without hype).
8. **Closing Action Page (1 Page)**: Room-allocation-first 6-item merchant inquiry checklist + dated execution timeline + safety reminders & phone directory. Zero internal audit logs or local file paths.
