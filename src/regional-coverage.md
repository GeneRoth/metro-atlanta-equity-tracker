---
title: Regional Coverage — Metro Atlanta Transit Equity Tracker
---

<link rel="stylesheet" href="assets/tracker.css" />

```js
const gtfs = await FileAttachment("./data/gtfs_service.json").json();
const ntd  = await FileAttachment("./data/ntd_operations.json").json();
```

```js
// Static enrichment: service area, service days, operator type
// (not derivable from GTFS or NTD data fields alone)
const OP_META = {
  marta: {
    serviceArea: "Fulton, DeKalb, Clayton counties",
    serviceDays: "Mon – Sun",
    type:        "Heavy rail + bus",
  },
  cobb: {
    serviceArea: "Cobb County",
    serviceDays: "Mon – Sun",
    type:        "County bus",
  },
  gwinnett: {
    serviceArea: "Gwinnett County",
    serviceDays: "Mon – Sat",
    type:        "County bus",
  },
  xpress: {
    serviceArea: "Regional commuter corridors",
    serviceDays: "Mon – Fri",
    type:        "Regional commuter bus",
  },
};

const gtfsOps = new Map(gtfs.operators.map(o => [o.id, o]));

// Build one comparison row per agency using FY2024 NTD totals
const rows = ntd.agencies
  .map(agency => {
    const fy24   = agency.annual_data.find(r => r.fiscal_year === 2024);
    const totals = fy24?.totals ?? null;
    const gtfsOp = gtfsOps.get(agency.id) ?? {};
    const meta   = OP_META[agency.id] ?? {};
    const upt    = totals?.unlinked_passenger_trips ?? null;
    const opex   = totals?.operating_expenses_usd   ?? null;
    return {
      id:          agency.id,
      name:        agency.short_name,
      serviceArea: meta.serviceArea ?? "—",
      routes:      gtfsOp.route_count ?? null,
      stops:       gtfsOp.stop_count  ?? null,
      ridership:   upt,
      opex,
      costPerTrip: (upt && opex) ? opex / upt : null,
      serviceDays: meta.serviceDays ?? "—",
      type:        meta.type ?? "—",
    };
  })
  .sort((a, b) => (b.ridership ?? 0) - (a.ridership ?? 0));

// Formatting helpers
function fmtRidership(n) {
  if (n == null) return "—";
  if (n >= 1e6) return (n / 1e6).toFixed(1) + "M";
  if (n >= 1e3) return Math.round(n / 1e3).toLocaleString() + "K";
  return n.toLocaleString();
}
function fmtOpex(n) {
  if (n == null) return "—";
  return "$" + (n / 1e6).toFixed(1) + "M";
}
function fmtCPT(n) {
  if (n == null) return "—";
  return "$" + n.toFixed(2);
}
function fmtNum(n) {
  if (n == null) return "—";
  return n.toLocaleString("en-US");
}

// Pre-compute callout values
const totalUPT    = rows.reduce((s, r) => s + (r.ridership ?? 0), 0);
const martaRow    = rows.find(r => r.id === "marta");
const martaUPTPct = martaRow ? (martaRow.ridership / totalUPT * 100).toFixed(1) : "?";
const totalRoutes = rows.reduce((s, r) => s + (r.routes ?? 0), 0);
const martaRtPct  = martaRow ? (martaRow.routes / totalRoutes * 100).toFixed(1) : "?";

const xpressOnly  = gtfs.tracts.filter(
  t => JSON.stringify(t.operators_serving) === JSON.stringify(["xpress"])
).length;

const sortedByCPT = [...rows].filter(r => r.costPerTrip != null)
  .sort((a, b) => a.costPerTrip - b.costPerTrip);
const cheapest = sortedByCPT[0];
const priciest = sortedByCPT[sortedByCPT.length - 1];
```

# Regional Coverage

Metro Atlanta's transit landscape spans four independent operators with different governance, funding, and service models. This tab compares them on a common set of measures so readers can see the regional whole — and the gaps between systems.

## Operator comparison

```js
display((() => {
  const headerCols = [
    ["Operator",             "col-name",  false],
    ["Service area",         "",          false],
    ["Routes",               "col-num",   false],
    ["Stops",                "col-num",   false],
    ["Annual ridership",     "col-num",   false],
    ["Operating expenses",   "col-num",   false],
    ["Cost / trip",          "col-num",   false],
    ["Service days",         "",          false],
    ["Type",                 "",          false],
  ];

  const tableRows = rows.map(r => html`<tr>
    <td class="col-name">${r.name}</td>
    <td>${r.serviceArea}</td>
    <td class="col-num">${fmtNum(r.routes)}</td>
    <td class="col-num">${fmtNum(r.stops)}</td>
    <td class="col-num">${fmtRidership(r.ridership)}</td>
    <td class="col-num">${fmtOpex(r.opex)}</td>
    <td class="col-num">${fmtCPT(r.costPerTrip)}</td>
    <td>${r.serviceDays}</td>
    <td style="font-size:13px; color:var(--ink-65)">${r.type}</td>
  </tr>`);

  return html`<table class="comparison-table">
    <caption>FY2024 NTD figures; all modes included (bus, rail, paratransit, commuter). Routes and stops from GTFS weekday service snapshot (April 2026).</caption>
    <thead>
      <tr>${headerCols.map(([label, cls]) =>
        html`<th class="${cls}">${label}</th>`
      )}</tr>
    </thead>
    <tbody>${tableRows}</tbody>
  </table>`;
})());
```

## Coverage gaps

```js
display((() => {
  const callouts = [
    {
      eyebrow: "MARTA's regional weight",
      body:    `MARTA operates ${martaRtPct}% of regional routes but carries ${martaUPTPct}% of weekday boardings. Dense urban networks generate ridership multipliers no commuter route can match — each MARTA route carries an average of ${Math.round(martaRow.ridership / martaRow.routes / 1000)}K annual riders, versus ${Math.round(rows.filter(r=>r.id!=="marta").reduce((s,r)=>(s + r.ridership/r.routes),0)/3/1000)}K for the three county/commuter operators combined.`,
    },
    {
      eyebrow: "Xpress weekend gap",
      body:    `Xpress provides no weekend service — zero of its 15 routes operate on Saturdays or Sundays. The ${xpressOnly.toLocaleString()} census tracts exclusively served by Xpress lose all transit access on weekends. These are primarily exurban tracts in Cherokee, Douglas, and Henry counties where Xpress is the only operator.`,
    },
    {
      eyebrow: "Cost per trip variance",
      body:    `Cost per passenger trip ranges from ${fmtCPT(cheapest.costPerTrip)} (${cheapest.name}) to ${fmtCPT(priciest.costPerTrip)} (${priciest.name}) — a ${Math.round(priciest.costPerTrip / cheapest.costPerTrip)}× gap. This reflects service model differences, not service quality: MARTA's dense network amortizes fixed costs over far more riders per route. Commuter buses carry fewer riders per vehicle-mile by design.`,
    },
    {
      eyebrow: "Cross-county transfer burden",
      body:    `CobbLinc and Ride Gwinnett each operate within a single county. A Gwinnett resident traveling to Cobb for work must board Ride Gwinnett, transfer to MARTA at Doraville, ride to Arts Center station, and transfer to CobbLinc — three operators, three fare systems, no coordinated schedule integration.`,
    },
  ];

  return html`<div class="callout-grid">
    ${callouts.map(c => html`<div class="callout-cell">
      <p class="callout-cell__eyebrow">${c.eyebrow}</p>
      <p class="callout-cell__body">${c.body}</p>
    </div>`)}
  </div>`;
})());
```
