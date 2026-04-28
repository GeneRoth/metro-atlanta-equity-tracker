---
title: Accessibility — Metro Atlanta Transit Equity Tracker
---

<link rel="stylesheet" href="assets/tracker.css" />

```js
const kpisData = await FileAttachment("./data/marta_kpis.json").json();
```

```js
function fmtMonth(ym) {
  if (!ym) return "unknown month";
  const [yr, mo] = ym.split("-");
  const names = ["January","February","March","April","May","June",
                 "July","August","September","October","November","December"];
  return `${names[parseInt(mo) - 1]} ${yr}`;
}

function fmtValue(k) {
  if (k.unit === "seconds") {
    const s = k.current_value;
    if (s >= 60) {
      const m = Math.floor(s / 60);
      const sec = Math.round(s % 60);
      return `${m}m ${sec}s`;
    }
    return `${Math.round(s)} sec`;
  }
  if (k.unit === "percent")      return `${k.current_value.toFixed(2)}%`;
  if (k.unit === "per_1k_trips") return k.current_value.toFixed(2);
  return String(k.current_value);
}

function targetSuffix(k) {
  if (k.unit === "percent")      return "%";
  if (k.unit === "seconds")      return " sec";
  if (k.unit === "per_1k_trips") return " per 1K";
  return "";
}

function meetsBadge(k) {
  if (k.target == null || k.target_polarity == null) return "";
  const meets = k.target_polarity === "above"
    ? k.current_value >= k.target
    : k.current_value <= k.target;
  return meets
    ? html`<span class="trend trend--up">▲ Meets target</span>`
    : html`<span class="trend trend--down">▼ Below target</span>`;
}

function kpiCard(id, eyebrow, headline) {
  const k = kpisData.kpis.find(kpi => kpi.id === id);
  if (!k) return html`<article class="status-card"><div class="status-card__eyebrow">KPI not found: ${id}</div></article>`;
  const targetNote = k.target != null
    ? `Target: ${k.target}${targetSuffix(k)}.`
    : "Target: not extracted.";
  return html`<article class="status-card">
    <div class="status-card__eyebrow">${eyebrow}</div>
    <div class="status-card__headline"><span class="status-card__num">${fmtValue(k)}</span></div>
    <p class="status-card__lede">${headline}</p>
    <p class="status-card__detail">Reading from ${fmtMonth(k.current_month)}. ${targetNote}</p>
    <div class="status-card__foot">${meetsBadge(k)}</div>
  </article>`;
}
```

# Accessibility

Accessibility encompasses two distinct regulatory regimes — fixed-route accessibility (elevators, escalators at rail stations) under ADA Title II, and complementary paratransit (Mobility) under ADA Section 223. This tab surfaces MARTA's published performance against both.

## Mobility paratransit (ADA Section 223)

ADA Section 223 requires transit agencies to provide paratransit service comparable in area, hours, and fares to fixed-route service for riders who cannot use fixed-route transit due to disability. MARTA Mobility is a shared-ride, door-to-door service operating throughout the fixed-route service area. The cards below reflect MARTA's performance against its own published targets for the most recent reporting month.

```js
{
  return html`<div class="status-row status-row--4col">
    ${kpiCard("bsc_mobility_otp",              "On-Time Performance", "of Mobility trips arrived within the on-time service window")}
    ${kpiCard("bsc_mob_res_call_wait_time",     "Reservation Wait",    "average wait time in the Mobility reservation call queue")}
    ${kpiCard("bsc_mob_res_call_aban_rate",     "Call Abandonment",    "of reservation calls abandoned before reaching an agent")}
    ${kpiCard("bsc_mob_cust_complaints_per_1k", "Complaints / 1K",    "complaints per 1,000 Mobility boardings")}
  </div>`;
}
```

## Station accessibility (ADA Title II)

ADA Title II requires rail stations to maintain accessible routes. The metrics below show the share of scheduled service hours during which elevators and escalators were available system-wide across MARTA's 38 rail stations. A 98.5% target leaves roughly 11 minutes of downtime per unit per day at perfect performance — in practice, any single extended outage pulls the system average materially below the headline figure.

```js
{
  return html`<div class="status-row status-row--2col">
    ${kpiCard("bsc_elevator_avail",  "Elevators",  "of scheduled service hours with elevator availability across all rail stations")}
    ${kpiCard("bsc_escalator_avail", "Escalators", "of scheduled service hours with escalator availability across all rail stations")}
  </div>`;
}
```

---

<div class="placeholder-notice">
  <p>
    <strong>Historical trend data is not currently available from MARTA in machine-readable form.</strong>
    This tab shows the most recent monthly snapshot. MARTA publishes KPI trends exclusively as embedded chart images,
    not as downloadable data. Twelve-month trend sparklines — which would allow assessing whether availability is
    improving, declining, or volatile — would require MARTA to publish historical values as structured data.
    This is a gap in MARTA's public data transparency, not a limitation of this tracker.
  </p>
  <p>
    <strong>Station-level elevator and escalator status is not surfaced here.</strong>
    MARTA's KPI page publishes only system-wide availability percentages, not per-station status.
    A station-level accessibility grid — showing which of the 38 rail stations have functioning elevators
    at any given time — would require either a real-time data feed or manual collection not currently
    available from MARTA. That gap, too, is a transparency issue, not a dashboard limitation.
  </p>
</div>
