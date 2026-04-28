"""
MARTA current-month KPI scraper.
Observable Framework data loader — writes JSON to stdout.

Discovers all KPI pages dynamically from kpihome.aspx (h3 category headings +
ul/li/a links), then extracts the current-month value, target, and polarity
from the narrative prose inside div#ctl00_ContentPlaceHolder1_kpinarrativeContent
on each individual page.

Required packages: requests, beautifulsoup4
Cache: src/data/cache/marta-kpi-raw/<slug>.html (gitignored)
"""

import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

# ── Configuration ──────────────────────────────────────────────────────────────

BASE_URL      = "https://www.itsmarta.com"
INDEX_URL     = BASE_URL + "/kpihome.aspx"
CACHE_DIR     = Path(__file__).parent / "cache" / "marta-kpi-raw"
REQUEST_DELAY = 1.0  # seconds between live HTTP requests

USER_AGENT = (
    "metro-atlanta-equity-tracker/1.0 "
    "(transit equity research; public data loader)"
)

# ── Unit lookup (keyed by URL stem, lowercased) ────────────────────────────────
# Primary source for units. Keys are derived from href filename minus .aspx,
# all lowercase. Slugs not in this dict fall back to prose-based heuristic
# and are flagged with unit_source: "prose_fallback".

KNOWN_UNITS = {
    # Bus Service
    "bsc_bus_otp":                          "percent",
    "bsc_bus_ntd_mdbf":                     "miles",
    "bsc_bus_cust_complaints_per_100k":     "per_100k_boardings",
    "bsc_bus_missed_trips":                 "percent",
    # Rail Service
    "bsc_rail_otp":                         "percent",
    "bsc_rail_ntd_mdbf":                    "miles",
    "bsc_rail_mdbsi":                       "miles",
    "bsc_rail_cust_complaints_per_100k":    "per_100k_boardings",
    "bsc_rail_missed_trips":                "percent",
    # Mobility Service
    "bsc_mobility_otp":                     "percent",
    "bsc_mob_ntd_mdbf":                     "miles",
    "bsc_mob_missed_trips":                 "percent",
    "bsc_mob_res_call_wait_time":           "seconds",
    "bsc_mob_res_call_aban_rate":           "percent",
    "bsc_mob_cust_complaints_per_1k":       "per_1k_trips",
    # Streetcar Service
    "bsc_streetcar_otp":                    "percent",
    "bsc_streetcar_ntd_mdbf":              "miles",
    "bsc_streetcar_cust_complaints_per_1k": "per_1k_trips",
    "bsc_streetcar_missed_trips":           "percent",
    # Safety & Security
    "bsc_crime_month":                      "per_million_boardings",
    "bsc_bus_collision_per_millionmiles":   "per_million_vrm",
    "bsc_mob_collision_per_100kmiles":      "per_100k_miles",
    "bsc_losttime_incident_rate":           "per_100_employees",
    # Facilities
    "bsc_escalator_avail":                  "percent",
    "bsc_elevator_avail":                   "percent",
    # Customer Service
    "bsc_sys_call_aban_rate":              "percent",
    "bsc_sys_call_wait_time":              "seconds",
    # Finance
    "kpibudgetvariance":                    "percent",
    "kpiridership":                         "unlinked_trips",
    "bsc_cost_per_bus_pass":               "usd",
    "bsc_cost_per_rail_pass":              "usd",
    "bsc_cost_per_mobility_pass":           "usd",
    "bsc_cost_per_streetcar_pass":          "usd",
}

# ── Regex patterns ─────────────────────────────────────────────────────────────

RE_KPI_HREF = re.compile(r"^(bsc_|kpi)", re.I)
RE_MONTH    = re.compile(r"Performance\s*\((.+?)\)", re.I)
RE_VALUE    = re.compile(r"\bwas\s+([\d,]+(?:\.\d+)?)", re.I)
RE_VAL_FALL = re.compile(r"(?<!\d)([\d,]+\.\d+)(?!\d)")
RE_TARGET   = re.compile(r"target\s+of\s*([\d,]+(?:\.\d+)?)", re.I)
RE_ABOVE    = re.compile(r"\bor\s+(higher|more)\b", re.I)
RE_BELOW    = re.compile(r"\bor\s*(fewer|less|below)\b", re.I)  # \s* handles "orless"/"orfewer" typos
RE_NOTE     = re.compile(r"^note\b", re.I)


def log(msg):
    print(f"[marta_kpis] {msg}", file=sys.stderr)


# ── HTTP session ───────────────────────────────────────────────────────────────

def make_session():
    s = requests.Session()
    s.headers.update({
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,*/*",
    })
    return s


# ── Caching ────────────────────────────────────────────────────────────────────

def get_html(session, slug, url):
    cached = CACHE_DIR / f"{slug}.html"
    if cached.exists():
        return cached.read_text(encoding="utf-8")
    time.sleep(REQUEST_DELAY)
    resp = session.get(url, timeout=30)
    resp.raise_for_status()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached.write_text(resp.text, encoding="utf-8")
    return resp.text


# ── Discovery ──────────────────────────────────────────────────────────────────

def discover_kpis(session):
    """
    Fetch kpihome.aspx and return [{id, name, category, page_url}, ...].
    Category is derived from the nearest preceding h3 tag.
    Only links whose href matches bsc_* or kpi* and ends in .aspx are collected.
    """
    log(f"discovery: fetching {INDEX_URL}")
    resp = session.get(INDEX_URL, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    kpis = []
    current_category = "Unknown"

    for tag in soup.find_all(["h3", "a"]):
        if tag.name == "h3":
            text = tag.get_text(strip=True)
            if text:
                current_category = text
        elif tag.name == "a":
            href = tag.get("href", "")
            if href and RE_KPI_HREF.match(href) and href.lower().endswith(".aspx"):
                slug = Path(href).stem.lower()
                if slug == "kpihome":  # skip self-referential nav link
                    continue
                kpis.append({
                    "id": slug,
                    "name": " ".join(tag.get_text().split()),  # normalize embedded whitespace
                    "category": current_category,
                    "page_url": urljoin(BASE_URL + "/", href),
                })

    n_cats = len({k["category"] for k in kpis})
    log(f"discovery: found {len(kpis)} KPIs across {n_cats} categories")
    if len(kpis) < 20:
        log(f"WARNING: only {len(kpis)} KPIs — index page structure may have changed")
    return kpis


# ── Parsing helpers ────────────────────────────────────────────────────────────

def parse_month(strong_text):
    """'Performance (January 2026):' → '2026-01'"""
    m = RE_MONTH.search(strong_text)
    if not m:
        return None
    try:
        dt = datetime.strptime(m.group(1).strip(), "%B %Y")
        return dt.strftime("%Y-%m")
    except ValueError:
        return m.group(1).strip()


def get_data_para(content_div):
    """
    Return plain text of the first real data paragraph inside the content div.
    Skips: the Performance heading paragraph (has <strong> + month pattern),
    empty/whitespace-only paragraphs, and Note paragraphs.
    """
    found_heading = False
    for p in content_div.find_all("p"):
        text = p.get_text(strip=True)
        if p.find("strong") and RE_MONTH.search(p.get_text()):
            found_heading = True
            continue
        if not found_heading:
            continue
        if not text or not text.strip("\xa0 \t\n"):
            continue
        if RE_NOTE.match(text):
            continue
        return text
    return None


def parse_value(text):
    """Extract current-month numeric value from prose. Tries 'was X' first."""
    m = RE_VALUE.search(text)
    if m:
        return float(m.group(1).replace(",", ""))
    m = RE_VAL_FALL.search(text)
    if m:
        return float(m.group(1).replace(",", ""))
    return None


def parse_target(text):
    m = RE_TARGET.search(text)
    if not m:
        return None
    return float(m.group(1).replace(",", ""))


def parse_polarity(text):
    if RE_ABOVE.search(text):
        return "above"
    if RE_BELOW.search(text):
        return "below"
    return None


def parse_unit_from_prose(text):
    """Fallback unit heuristic when slug is not in KNOWN_UNITS."""
    if "%" in text:
        return "percent"
    if re.search(r"\bmiles?\b", text, re.I):
        return "miles"
    if re.search(r"\bminutes?\b", text, re.I):
        return "minutes"
    if re.search(r"per\s+million", text, re.I):
        return "per_million"
    if re.search(r"per\s+100,?000", text, re.I):
        return "per_100k"
    if re.search(r"per\s+1,?000\b", text, re.I):
        return "per_1k"
    if re.search(r"\$", text):
        return "usd"
    return None


# ── Per-page scraper ───────────────────────────────────────────────────────────

def scrape_kpi(session, kpi):
    slug = kpi["id"]
    url  = kpi["page_url"]

    try:
        html = get_html(session, slug, url)
    except Exception as exc:
        log(f"  ERROR {slug}: {exc}")
        return dict(kpi, scrape_status="error", scrape_error=str(exc)[:200])

    soup = BeautifulSoup(html, "html.parser")
    content_div = soup.find("div", id="ctl00_ContentPlaceHolder1_kpinarrativeContent")
    if content_div is None:
        log(f"  WARN {slug}: content div not found")
        return dict(kpi, scrape_status="no_content")

    strong = content_div.find("strong")
    current_month = parse_month(strong.get_text()) if strong else None

    data_text = get_data_para(content_div)
    if data_text is None:
        log(f"  WARN {slug}: no data paragraph found")
        return dict(kpi, current_month=current_month, scrape_status="no_value")

    current_value = parse_value(data_text)
    target        = parse_target(data_text)
    polarity      = parse_polarity(data_text)

    if slug in KNOWN_UNITS:
        unit        = KNOWN_UNITS[slug]
        unit_source = "known_units"
    else:
        unit        = parse_unit_from_prose(data_text)
        unit_source = "prose_fallback"
        log(f"  WARN {slug}: not in KNOWN_UNITS — prose_fallback unit={unit}")

    if current_value is None:
        log(f"  WARN {slug}: no value extracted — prose: {data_text[:80]}")

    return {
        "id":             slug,
        "name":           kpi["name"],
        "category":       kpi["category"],
        "page_url":       kpi["page_url"],
        "current_month":  current_month,
        "current_value":  current_value,
        "unit":           unit,
        "unit_source":    unit_source,
        "target":         target,
        "target_polarity": polarity,
        "prose_excerpt":  data_text[:200],
        "scrape_status":  "ok" if current_value is not None else "no_value",
    }


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    session = make_session()

    try:
        kpis = discover_kpis(session)
    except Exception as exc:
        log(f"FATAL: discovery failed: {exc}")
        sys.exit(1)

    results  = []
    failures = []

    for i, kpi in enumerate(kpis):
        log(f"scraping {i + 1}/{len(kpis)}: {kpi['id']}")
        record = scrape_kpi(session, kpi)
        results.append(record)
        if record.get("scrape_status") != "ok":
            failures.append({
                "id":     kpi["id"],
                "status": record.get("scrape_status"),
                "error":  record.get("scrape_error", ""),
            })

    successful = sum(1 for r in results if r.get("scrape_status") == "ok")
    log(f"validation: {successful}/{len(kpis)} successful, {len(failures)} failures")
    for f in failures:
        log(f"  FAIL {f['id']}: {f['status']} {f['error']}")

    output = {
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "source":     "MARTA Key Performance Indicators",
        "source_url": INDEX_URL,
        "kpis":       results,
        "scrape_summary": {
            "total_pages_attempted": len(kpis),
            "successful":            successful,
            "failed":                len(failures),
            "failures":              failures,
        },
    }

    json.dump(output, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
