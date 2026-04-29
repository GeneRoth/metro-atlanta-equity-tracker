---
title: Metro Atlanta Transit Equity & Access Tracker
---

<link rel="stylesheet" href="assets/tracker.css" />

<header class="masthead">
  <div class="masthead__top">
    <div class="masthead__brand">
      <span class="masthead__rule"></span>
      <span class="masthead__kicker">
        A <a href="https://generoth.com" class="masthead__kicker-link">generoth.com</a> project
        <span class="masthead__kicker-dot">·</span> Transit Equity Series
      </span>
    </div>
  </div>
  <div class="masthead__title-row">
    <h1 class="masthead__title">
      Metro Atlanta Transit Equity<span class="masthead__amp"> &amp; </span>Access Tracker
    </h1>
  </div>
  <p class="masthead__sub">
    An independent analysis of service equity and accessibility across Metro Atlanta's transit
    systems — MARTA, CobbLinc, Ride Gwinnett, and Xpress.
  </p>
  <div class="masthead__meta">
    <span class="masthead__byline">By <a href="https://generoth.com">Gene Roth</a></span>
    <span class="masthead__dot">·</span>
    <span>Last updated <strong>Q1 2026</strong></span>
    <span class="masthead__dot">·</span>
    <span>Data through Q1 2026</span>
  </div>
</header>

```js
{
  const acs  = await FileAttachment("./data/acs_demographics.json").json();
  const gtfs = await FileAttachment("./data/gtfs_service.json").json();
  const kpis = await FileAttachment("./data/marta_kpis.json").json();

  // Card 1 — Service Equity
  // Rank all tracts with non-null income, take bottom 25% as Q1 and top 25% as Q4.
  const withIncome = acs.tracts.filter(t => t.median_household_income_usd != null);
  withIncome.sort((a, b) => a.median_household_income_usd - b.median_household_income_usd);
  const q1Count   = Math.floor(withIncome.length * 0.25);
  const q1Tracts  = withIncome.slice(0, q1Count);
  const q4Tracts  = withIncome.slice(withIncome.length - q1Count);
  const q1Ceiling = withIncome[q1Count - 1].median_household_income_usd;
  const fgMap     = new Map(gtfs.tracts.map(t => [t.geoid, t]));
  const q1FGCount  = q1Tracts.filter(t => fgMap.get(t.geoid)?.has_fixed_guideway_access_25pct).length;
  const q1BusCount = q1Tracts.filter(t => fgMap.get(t.geoid)?.has_frequent_bus_access).length;
  const q4BusCount = q4Tracts.filter(t => fgMap.get(t.geoid)?.has_frequent_bus_access).length;
  const equityPct  = (q1FGCount  / q1Tracts.length * 100).toFixed(1);
  const busPct     = (q1BusCount / q1Tracts.length * 100).toFixed(1);
  const q4BusPct   = (q4BusCount / q4Tracts.length * 100).toFixed(1);
  const q1Fmt      = q1Ceiling.toLocaleString("en-US", {
    style: "currency", currency: "USD", maximumFractionDigits: 0
  });

  // Card 2 — Accessibility (MARTA elevator availability)
  const elev      = kpis.kpis.find(k => k.id === "bsc_elevator_avail");
  const elevVal   = elev?.current_value != null ? elev.current_value.toFixed(2) : "N/A";
  const elevMeets = elev?.current_value != null && elev?.target != null
    && elev.current_value >= elev.target;
  const elevLede  = elevMeets
    ? `MARTA elevator availability — meets ${elev.target}% target.`
    : `MARTA elevator availability — below ${elev.target}% target.`;
  const elevMonth = (() => {
    if (!elev?.current_month) return "unknown month";
    const [yr, mo] = elev.current_month.split("-");
    const names = ["January","February","March","April","May","June",
                   "July","August","September","October","November","December"];
    return `${names[parseInt(mo) - 1]} ${yr}`;
  })();

  // Card 3 — Regional Coverage
  const stopsFmt  = gtfs.load_summary.total_stops.toLocaleString("en-US");
  const routesCnt = gtfs.load_summary.total_routes;

  return html`<div class="status-row">
    <article class="status-card">
      <div class="status-card__eyebrow">Service equity</div>
      <div class="status-card__headline"><span class="status-card__num">${equityPct}%</span></div>
      <p class="status-card__lede">of lowest-quartile income tracts have rail or streetcar access within ½ mile.</p>
      <p class="status-card__detail">Q1 income tracts: median household income below ${q1Fmt}</p>
      <hr class="status-card__rule" />
      <div class="status-card__headline"><span class="status-card__num status-card__num--sm">${busPct}%</span></div>
      <p class="status-card__lede">of those same tracts have frequent bus access (peak headway ≤ 15 min, ½ mile walkshed)</p>
      <p class="status-card__detail">vs. ${q4BusPct}% in highest-quartile tracts — urban bus density exceeds suburban</p>
      <div class="status-card__foot">
        <a href="#service-equity" class="link">View detail →</a>
      </div>
    </article>
    <article class="status-card">
      <div class="status-card__eyebrow">Accessibility</div>
      <div class="status-card__headline"><span class="status-card__num">${elevVal}%</span></div>
      <p class="status-card__lede">${elevLede}</p>
      <p class="status-card__detail">Reading from ${elevMonth}</p>
      <div class="status-card__foot">
        <a href="#accessibility" class="link">View detail →</a>
      </div>
    </article>
    <article class="status-card">
      <div class="status-card__eyebrow">Regional coverage</div>
      <div class="status-card__headline"><span class="status-card__num">${stopsFmt}</span></div>
      <p class="status-card__lede">stops across ${routesCnt} routes serving four metro Atlanta operators</p>
      <p class="status-card__detail">MARTA · CobbLinc · Ride Gwinnett · Xpress (the ATL)</p>
      <div class="status-card__foot">
        <a href="#regional-coverage" class="link">View detail →</a>
      </div>
    </article>
  </div>`;
}
```

<div class="placeholder-notice">
  <p>
    <strong>Phase 1 scaffolding.</strong> Dashboard pages are under construction.
    Data loaders and chart components will populate in Phase 2.
  </p>
</div>
