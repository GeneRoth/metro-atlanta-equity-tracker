# Metro Atlanta Transit Equity & Access Tracker

An independent civic analysis dashboard examining service equity and accessibility across Metro Atlanta's four transit systems — MARTA, CobbLinc, Ride Gwinnett, and Xpress (the ATL).

**Live dashboard:** [metro-atlanta-equity-tracker.netlify.app](https://metro-atlanta-equity-tracker.netlify.app) *(coming with v1 data release)*

---

## About this project

The Tracker is a public-interest analytical project by [Gene Roth](https://generoth.com), a retired civil rights compliance executive with fifteen years overseeing airport regulatory programs. The analytical framework draws on FTA Title VI Circular 4702.1B and FTA ADA paratransit standards as benchmarks — but this is independent analysis, not an official compliance product and not affiliated with any transit agency or government entity.

Positioning: Brookings Institution / NYT Upshot / Urban Institute style — serious, transparent, evidence-led. No advocacy framing.

**Phase 1** focuses on MARTA at depth, with the other three systems covered at a comparison level. Full multi-system parity is a future phase.

### Three analytical lenses

| Tab | Status | What it shows |
|-----|--------|---------------|
| Service Equity | Phase 1 — fully built | Demographic overlays on an SVG schematic map of metro Atlanta; service frequency (headway) by income and minority-share quartile |
| Accessibility | Phase 1 — solid mockup | MARTA station-level elevator/escalator status; four paratransit KPI sparklines vs. published targets |
| Regional Coverage | Phase 1 — solid mockup | Sortable four-system comparison table; coverage gaps where adjacent systems should connect but don't |

---

## Tech stack

| Layer | Technology |
|-------|-----------|
| Framework | [Observable Framework](https://observablehq.com/framework) 1.13.x |
| Pages | Markdown with embedded JavaScript code blocks |
| Charts | Observable Plot |
| Map | SVG schematic (stylized, not geographically literal) |
| Data | Python 3 loaders — run at build time, bake static JSON |
| Fonts | Source Serif 4 + Source Sans 3 (Google Fonts) |
| Deploy | Netlify (static site, `dist/` folder) |

**Architecture principle:** snapshot dashboard. Python loaders fetch and process real data at build time. The published site serves pre-computed JSON — no runtime API calls, instant page loads. Data refreshed manually each quarter.

---

## Data sources

- **MARTA monthly KPIs** — itsmarta.com public KPI report pages (27 KPIs across 8 categories, Jan 2024 – Q1 2026)
- **U.S. Census ACS 5-year estimates** — 2019–2023, tract-level (Census API)
- **NTD operating reports** — MARTA, CobbLinc, Ride Gwinnett, Xpress (the ATL), most recent full year
- **GTFS feeds** — one feed per operator, April 2026 snapshot
- **Operator Title VI programs** — publicly available PDFs where operators have published service standards per FTA Circular 4702.1B

All figures are analytical estimates. See the Methodology section of the dashboard for confidence intervals, data gaps, and limitations.

---

## Running locally

**Prerequisites:** Node.js 18+, Python 3.11 or 3.12, npm.

```bash
# Clone the repo
git clone https://github.com/GeneRoth/metro-atlanta-equity-tracker.git
cd metro-atlanta-equity-tracker

# Install Node dependencies
npm install

# Set up Python virtual environment for data loaders
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Configure environment variables (Census API key)
cp .env.example .env
# Edit .env and add your Census API key — see "Data loader credentials" below

# Start dev server — runs loaders on demand, live reload
npm run dev
# → http://localhost:3000
```

### Data loader credentials

The Census ACS demographic loader (`src/data/acs_demographics.json.py`) uses the [Census Bureau Data API](https://api.census.gov). No key is strictly required for low-volume access, but a free key is recommended for reliable rate limits.

**To obtain a Census API key:**
1. Register at [api.census.gov/data/key_signup.html](https://api.census.gov/data/key_signup.html)
2. Activation link arrives by email (usually within a few minutes)
3. Add the key to your `.env` file:
   ```
   CENSUS_API_KEY=your_key_here
   ```

**Build the static site:**

```bash
npm run build
# Output in dist/
```

---

## Deployment

Target: `metro-atlanta-equity-tracker.netlify.app` (Netlify, static deploy from `dist/`).

Deploy is manual in this phase — run after confirming the build is clean:

```bash
npm run build
netlify deploy --prod --dir dist
```

Do not deploy in this session. Deployment comes after v1 data loaders are functional.

---

## Project structure

```
metro-atlanta-equity-tracker/
├── src/
│   ├── index.md             # Home page — masthead, status cards
│   ├── service-equity.md    # Tab 1 — map + frequency chart
│   ├── accessibility.md     # Tab 2 — station grid + KPI cards
│   ├── regional-coverage.md # Tab 3 — comparison table + gaps
│   ├── assets/
│   │   └── tracker.css      # Design system — tokens, typography, components
│   ├── data/
│   │   ├── marta_kpis.json.py         # MARTA monthly KPI scraper
│   │   ├── acs_demographics.json.py   # Census ACS tract-level demographics
│   │   ├── gtfs_service.json.py       # GTFS frequency + stop analysis
│   │   ├── ntd_operations.json.py     # NTD operating statistics
│   │   └── title_vi_programs.json.py  # Title VI program document parser
│   └── components/          # Reusable Observable JS components (Phase 3)
├── design-reference/        # Visual reference — Claude Design export, NOT part of build
├── observablehq.config.js   # Framework config: title, nav, footer
├── package.json
├── requirements.txt         # Python dependencies (Phase 2)
├── LICENSE                  # MIT (code)
└── README.md
```

---

## License

**Code:** MIT License — see [LICENSE](./LICENSE).

**Analysis content** (methodology, findings, editorial text, data visualizations): [CC-BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). You may share and adapt with attribution for non-commercial purposes.

**Disclaimer:** This is independent analysis for educational and public-interest purposes. Not affiliated with, endorsed by, or representative of any transit agency or government entity. Figures are analytical estimates, not official agency data.

---

## Author

[Gene Roth](https://generoth.com) · [gene@generoth.com](mailto:gene@generoth.com)
