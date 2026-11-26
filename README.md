# travel-retreat-planner

An evidence-grounded Agent Skill for planning China travel itineraries, lab retreats, and team-building (团建 / 出游 / 旅行) proposals — from Amap route probing and rate-limited first-hand platform verification to multi-scenario budget stress-testing and publication-grade Chinese A4 PDF delivery.

面向国内旅行、课题组团建与团队出游的循证规划 Agent Skill：打通高德地图路程与周边探测、严格限速的 OpenCLI 一手核价与口碑采集、多情景预算压测、宽松排版中文 A4 PDF（宋体 + Times New Roman + 内联矢量 SVG 图表）及逐页视觉质检闭环。

## Workflow Overview

1. **Intake & Historical Context** — Extract group habits from past plans and lock hard constraints (dates, origin, headcount/room scenarios, budget cap, invoice needs, exclusions).
2. **Broad Screening & Amap Ground-Truthing** — Measure exact driving distance, travel time, tolls, transit routes, phone numbers, and nearby dining POIs via `scripts/amap_probe.py` before touching any logged-in site.
3. **Account-Safe First-Hand Verification (OpenCLI)** — Strictly serial, human-paced queries on `12306`, `ctrip`, `dianping`, and `xiaohongshu` for **target-date** prices, real remaining room counts, free-cancellation cutoffs, honest pros/cons, and clean CDN architectural photos.
4. **Programmatic Budget Stress-Testing** — Compute all line items, margins, and occupancy scenarios (e.g., full twin-sharing vs. PI/leader single occupancy) deterministically in Python rather than mental arithmetic.
5. **Spacious Editorial HTML + Inline SVG → A4 PDF** — Enforce `SimSun` (`宋体`) for CJK & curly double quotes (`“”`), `Times New Roman` for English/digits, zero middle-dot connectors (`·`/`•`), inline vector SVG charts, and breathable 18 mm A4 margins.
6. **Automated Gates & Visual Page-by-Page QA** — Validate content/typography gates and rasterize every PDF page into stitched contact sheets via `scripts/audit_and_rasterize_pdf.py` to eliminate overflow, orphan wraps, or chart label collisions.

## Repository Structure

```text
travel-retreat-planner/
├── SKILL.md                             # Main Agent Skill instructions (6-stage workflow)
├── scripts/
│   ├── amap_probe.py                    # Rate-limited Amap Web Service API CLI (probe & transfer)
│   └── audit_and_rasterize_pdf.py       # HTML content/typography gate + PyMuPDF visual QA rasterizer
├── references/
│   ├── opencli_safe_collection.md       # Anti-ban throttling, circuit breaker & photo curation rules
│   └── report_layout_spec.md            # A4 typography, SVG chart & multi-page editorial spec
├── .gitignore
├── LICENSE
└── README.md
```

## Prerequisites & Safe Setup

### 1. Python Dependencies
```bash
pip install playwright pymupdf pillow
```
Playwright uses your locally installed Microsoft Edge or Google Chrome (`headless=True`) for A4 PDF printing.

### 2. Amap Web Service API Key (Stored Safely in `~/.env`)
Apply for a free Web Service (`Web服务`) key on [Amap Open Platform](https://lbs.amap.com/) and save it locally in `~/.env` (never paste keys into chat or commit `.env`):

```env
AMAP_WEB_API_KEY=your_amap_web_service_key_here
```

`scripts/amap_probe.py` reads `AMAP_WEB_API_KEY` from the environment or `~/.env` (UTF-8 BOM safe) with built-in ~1.9 QPS rate limiting and exponential retry:

```bash
python scripts/amap_probe.py probe --origin "出发地点" --city "北京" --out data/amap_venues.json "场地A" "场地B"
python scripts/amap_probe.py transfer --city "北京" --out data/amap_transfers.json "站点A->场地B"
```

### 3. OpenCLI (Optional, Recommended for First-Hand Pricing & Reviews)
```bash
npm install -g @jackwener/opencli
opencli doctor
```
Connect the OpenCLI Browser Bridge extension in Chrome/Edge and log in only to platforms you plan to verify (`ctrip`, `dianping`, `xiaohongshu`; `12306` works anonymously). Follow [references/opencli_safe_collection.md](references/opencli_safe_collection.md) strictly to protect your accounts.

## Installation as an Agent Skill

Clone directly into your global skills directory:

- **Antigravity**:
  ```bash
  git clone https://github.com/ReoNa0216/travel-retreat-planner.git ~/.gemini/config/skills/travel-retreat-planner
  ```
- **Codex / Claude Code** (if using `~/.codex/skills` or `~/.claude/skills`):
  ```bash
  git clone https://github.com/ReoNa0216/travel-retreat-planner.git ~/.claude/skills/travel-retreat-planner
  ```

## Visual QA Utility

```bash
python scripts/audit_and_rasterize_pdf.py \
  --html path/to/report.html \
  --pdf path/to/report.pdf \
  --qa-dir scratch/pdf_qa \
  --ban "不想出现的旧地名"
```

## License

MIT License — see [LICENSE](LICENSE).
