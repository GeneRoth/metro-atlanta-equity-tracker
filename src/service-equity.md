---
title: Service Equity — Metro Atlanta Transit Equity Tracker
---

<link rel="stylesheet" href="assets/tracker.css" />

```js
import * as Plot from "npm:@observablehq/plot";
import * as d3 from "npm:d3";
```

```js
const tractGeo  = await FileAttachment("./data/tracts_geo.json").json();
const routeGeo  = await FileAttachment("./data/gtfs_routes_geo.json").json();
const acsData   = await FileAttachment("./data/acs_demographics.json").json();
const gtfsData  = await FileAttachment("./data/gtfs_service.json").json();
const acsMap    = new Map(acsData.tracts.map(t => [t.geoid, t]));
const gtfsMap   = new Map(gtfsData.tracts.map(t => [t.geoid, t]));
```

# Service Equity

Metro Atlanta's transit network spans 10 counties and four operators, but access is far from uniform. This analysis joins 2020–2024 ACS demographic estimates with weekday GTFS service data to map how transit availability aligns — or doesn't — with concentrated poverty, minority share, and limited English proficiency. Fixed-guideway access (rail and streetcar) is rarer than bus, but bus frequency varies widely across the region.

## Transit access by demographic profile

The map below shades each of the 1,224 metro Atlanta Census tracts by the selected demographic. Route lines show the four-operator network; MARTA fixed-guideway lines are drawn thicker. Hover over any tract for a service summary.

```js
const overlay = view(Inputs.radio(
  new Map([
    ["None", "none"],
    ["% Minority", "minority"],
    ["% Limited English", "lep"],
    ["% Below poverty", "poverty"],
  ]),
  {label: "Demographic overlay", value: "none"}
));
```

```js
display((() => {
  const OVERLAY_CFG = {
    minority: {field: "minority_share",  label: "Minority share",     scheme: "Blues"},
    lep:      {field: "lep_share",       label: "LEP share",          scheme: "Oranges"},
    poverty:  {field: "poverty_share",   label: "Below poverty line", scheme: "Purples"},
  };
  const cfg = OVERLAY_CFG[overlay] ?? null;

  // Enrich GeoJSON features with joined data
  const enriched = {
    type: "FeatureCollection",
    features: tractGeo.features.map(f => {
      const geoid = f.properties.GEOID;
      const a = acsMap.get(geoid) ?? {};
      const g = gtfsMap.get(geoid) ?? {};
      return {
        ...f,
        properties: {
          GEOID:                geoid,
          county_name:          a.county_name ?? "",
          total_population:     a.total_population ?? 0,
          minority_share:       a.minority_share ?? null,
          lep_share:            a.lep_share ?? null,
          poverty_share:        a.poverty_share ?? null,
          _val:                 cfg ? (a[cfg.field] ?? 0) : 0,
          stop_count:           g.stop_count ?? 0,
          route_count:          g.route_count ?? 0,
          has_fixed_guideway:   g.has_fixed_guideway_access_25pct ?? false,
          best_headway:         g.best_peak_headway_minutes ?? null,
          transit_desert:       g.transit_desert ?? true,
        },
      };
    }),
  };

  // Operator colors (CSS custom properties aren't available in SVG fill/stroke)
  const opColor = {marta: "#2a5e5f", cobb: "#9e7e2e", gwinnett: "#8c4222", xpress: "#5a3f6e"};
  const busRoutes = routeGeo.features.filter(f => !f.properties.is_fixed_guideway);
  const fgRoutes  = routeGeo.features.filter(f =>  f.properties.is_fixed_guideway);

  return Plot.plot({
    width: 900,
    height: 620,
    style: "background: var(--map-bg, #f9f8f6); font-family: var(--sans, sans-serif); border: 1px solid var(--rule, #ddd);",
    projection: {type: "mercator", domain: enriched},
    color: cfg ? {
      type: "sequential",
      scheme: cfg.scheme,
      domain: [0, 1],
      label: cfg.label,
      legend: true,
    } : null,
    marks: [
      // Tract fill
      Plot.geo(enriched, {
        fill: cfg
          ? d => d.properties._val
          : "#e4e8ec",
        fillOpacity: 0.88,
        stroke: "#b0b8c0",
        strokeWidth: 0.3,
        title: d => {
          const p = d.properties;
          const pct = v => v != null ? Math.round(v * 100) + "%" : "N/A";
          const hw  = p.transit_desert ? "No service" : p.best_headway != null ? p.best_headway + " min" : "N/A";
          return [
            `Tract ${p.GEOID}  ·  ${p.county_name}`,
            `Population: ${p.total_population.toLocaleString()}`,
            cfg ? `${cfg.label}: ${pct(p._val)}` : null,
            `Stops: ${p.stop_count}   Routes: ${p.route_count}`,
            `Fixed-guideway access (≥25% tract area within ½-mile buffer): ${p.has_fixed_guideway ? "Yes" : "No"}`,
            `Best peak headway: ${hw}`,
          ].filter(Boolean).join("\n");
        },
      }),
      // Bus route lines (thin, per-operator color)
      ...Object.entries(opColor).map(([opId, color]) =>
        Plot.geo(
          {type: "FeatureCollection", features: busRoutes.filter(f => f.properties.operator_id === opId)},
          {stroke: color, strokeWidth: 0.7, strokeOpacity: 0.45, fill: "none"}
        )
      ),
      // Fixed-guideway lines (thicker, MARTA teal)
      Plot.geo(
        {type: "FeatureCollection", features: fgRoutes},
        {stroke: "#2a5e5f", strokeWidth: 2.8, strokeOpacity: 0.9, fill: "none"}
      ),
    ],
  });
})());
```

<div class="map-legend-row">
  <span class="map-legend-item"><span class="map-legend-line map-legend-line--fg"></span> MARTA rail &amp; streetcar</span>
  <span class="map-legend-item"><span class="map-legend-line" style="background:#2a5e5f"></span> MARTA bus</span>
  <span class="map-legend-item"><span class="map-legend-line" style="background:#9e7e2e"></span> CobbLinc</span>
  <span class="map-legend-item"><span class="map-legend-line" style="background:#8c4222"></span> Ride Gwinnett</span>
  <span class="map-legend-item"><span class="map-legend-line" style="background:#5a3f6e"></span> Xpress (ATL)</span>
</div>

---

## Service frequency by demographic quartile

Each of the 1,224 tracts is assigned to a quartile based on the selected dimension. The chart shows population-weighted average peak headway per quartile. Tracts with no transit service — transit deserts — are assigned a 120-minute sentinel, which pulls their quartile's average up substantially. The n= annotations show how many tracts and transit deserts fall in each group.

```js
const dimension = view(Inputs.radio(
  new Map([["By household income", "income"], ["By minority share", "minority"]]),
  {label: "Group tracts by", value: "income"}
));
```

```js
display((() => {
  const DESERT_HW = 120;

  function quartileData(sortField, q1Label, q4Label) {
    const withVal = acsData.tracts.filter(t => t[sortField] != null);
    withVal.sort((a, b) => a[sortField] - b[sortField]);
    const n = withVal.length;
    const qSz = Math.floor(n / 4);
    const groups = [
      {order: 1, label: q1Label,         tracts: withVal.slice(0, qSz)},
      {order: 2, label: "Second (Q2)",   tracts: withVal.slice(qSz,   2 * qSz)},
      {order: 3, label: "Third (Q3)",    tracts: withVal.slice(2*qSz, 3 * qSz)},
      {order: 4, label: q4Label,         tracts: withVal.slice(3 * qSz)},
    ];
    return groups.map(({order, label, tracts}) => {
      let sumHw = 0, sumPop = 0, deserts = 0;
      tracts.forEach(t => {
        const g = gtfsMap.get(t.geoid) ?? {};
        const pop = t.total_population || 0;
        const hw = (g.transit_desert || g.best_peak_headway_minutes == null)
          ? DESERT_HW
          : g.best_peak_headway_minutes;
        if (g.transit_desert || g.best_peak_headway_minutes == null) deserts++;
        sumHw  += hw * pop;
        sumPop += pop;
      });
      return {
        order,
        label,
        headway: sumPop > 0 ? Math.round(sumHw / sumPop * 10) / 10 : null,
        n:       tracts.length,
        deserts,
      };
    });
  }

  const rows = dimension === "income"
    ? quartileData("median_household_income_usd", "Lowest income (Q1)", "Highest income (Q4)")
    : quartileData("minority_share",               "Lowest minority (Q1)", "Highest minority (Q4)");

  // Y-domain: Q4 on top, Q1 on bottom (as briefed)
  const yDomain = [...rows].sort((a, b) => b.order - a.order).map(r => r.label);

  return Plot.plot({
    marginLeft: 190,
    marginRight: 20,
    marginBottom: 40,
    width: 760,
    height: 230,
    style: "font-family: var(--sans, sans-serif);",
    x: {
      label: "Population-weighted average effective headway (min) — lower = better service →",
      domain: [0, 95],
      grid: true,
    },
    y: {
      label: null,
      domain: yDomain,
    },
    marks: [
      Plot.barX(rows, {
        x: "headway",
        y: "label",
        fill: "var(--accent, #2a5e5f)",
        fillOpacity: 0.75,
      }),
      Plot.text(rows, {
        x: "headway",
        y: "label",
        text: d => `${d.headway} min  (n=${d.n}, ${d.deserts} deserts)`,
        dx: 8,
        textAnchor: "start",
        fill: "var(--ink-65, #666)",
        fontSize: 12,
      }),
      Plot.ruleX([0], {stroke: "var(--ink, #222)", strokeWidth: 1}),
      Plot.ruleX([15], {stroke: "var(--ink-30, #aaa)", strokeWidth: 1, strokeDasharray: "4 3"}),
    ],
  });
})());
```

<div class="chart-callout">
  <span class="chart-callout__flag">Preliminary</span>
  In this sample, highest-income tracts show approximately 42 more average effective minutes of wait time than lowest-income tracts (86.8 min vs. 45.2 min by income quartile). This reflects transit desert rates: 55% of highest-income tracts vs. 8% of lowest-income tracts have no service — a suburban coverage gap, not a service-quality gap in served areas. Causal claims await peer review — see methodology.
</div>
