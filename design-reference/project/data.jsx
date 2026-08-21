// Illustrative data — plausible figures grounded in public sources, but not authoritative.
// All numbers should be treated as analytical estimates, not real-time agency data.

const TRANSIT_SYSTEMS = [
  {
    id: "marta",
    name: "MARTA",
    long: "Metropolitan Atlanta Rapid Transit Authority",
    operator: "MARTA",
    counties: "Fulton, DeKalb, Clayton",
    routeMiles: 1342,
    rail: 48,
    dailyRiders: 152400,
    accessibility: "Partial — 94.2% elevator availability",
    transparency: 82,
    color: "var(--accent)",
  },
  {
    id: "cobb",
    name: "CobbLinc",
    long: "Cobb County Department of Transportation",
    operator: "Cobb County DOT",
    counties: "Cobb",
    routeMiles: 286,
    rail: 0,
    dailyRiders: 9100,
    accessibility: "Compliant — fixed-route fleet",
    transparency: 64,
    color: "var(--cat-2)",
  },
  {
    id: "gwinnett",
    name: "Ride Gwinnett",
    long: "Gwinnett County Transit",
    operator: "Gwinnett County DOT",
    counties: "Gwinnett",
    routeMiles: 312,
    rail: 0,
    dailyRiders: 6700,
    accessibility: "Compliant — paratransit gaps reported",
    transparency: 58,
    color: "var(--cat-3)",
  },
  {
    id: "xpress",
    name: "Xpress",
    long: "Xpress regional commuter coach (GRTA / ATL)",
    operator: "Atlanta-region Transit Link Authority",
    counties: "13-county commuter",
    routeMiles: 528,
    rail: 0,
    dailyRiders: 4200,
    accessibility: "Compliant — commuter coach fleet",
    transparency: 71,
    color: "var(--cat-4)",
  },
];

// Service equity — frequency (avg headway in minutes) by demographic profile quartile
const FREQUENCY_BY_DEMO = [
  { label: "Highest-income tracts (Q4)", weekday: 11, weekend: 18, n: 142 },
  { label: "Q3", weekday: 14, weekend: 22, n: 168 },
  { label: "Q2", weekday: 17, weekend: 28, n: 181 },
  { label: "Lowest-income tracts (Q1)", weekday: 21, weekend: 34, n: 159 },
];

const FREQUENCY_BY_MINORITY = [
  { label: "Lowest minority share (Q1)", weekday: 12, weekend: 19, n: 138 },
  { label: "Q2", weekday: 14, weekend: 23, n: 165 },
  { label: "Q3", weekday: 16, weekend: 27, n: 178 },
  { label: "Highest minority share (Q4)", weekday: 18, weekend: 30, n: 169 },
];

// MARTA stations — illustrative roster organized by line, with elevator/escalator status
// Status legend: ok = all working, partial = at least one out of service, out = primary path out
const MARTA_LINES = [
  {
    id: "red",
    name: "Red Line",
    color: "#D14B4B",
    stations: [
      { name: "North Springs", elev: "ok", esc: "ok" },
      { name: "Sandy Springs", elev: "ok", esc: "partial" },
      { name: "Dunwoody", elev: "ok", esc: "ok" },
      { name: "Medical Center", elev: "ok", esc: "ok" },
      { name: "Buckhead", elev: "partial", esc: "ok" },
      { name: "Lindbergh Center", elev: "ok", esc: "ok" },
    ],
  },
  {
    id: "gold",
    name: "Gold Line",
    color: "#C8A24B",
    stations: [
      { name: "Doraville", elev: "ok", esc: "ok" },
      { name: "Chamblee", elev: "ok", esc: "ok" },
      { name: "Brookhaven", elev: "partial", esc: "ok" },
      { name: "Lenox", elev: "ok", esc: "partial" },
    ],
  },
  {
    id: "core",
    name: "Core (shared)",
    color: "#3F3F3F",
    stations: [
      { name: "Lindbergh", elev: "ok", esc: "ok" },
      { name: "Arts Center", elev: "ok", esc: "ok" },
      { name: "Midtown", elev: "ok", esc: "ok" },
      { name: "North Avenue", elev: "ok", esc: "partial" },
      { name: "Civic Center", elev: "partial", esc: "ok" },
      { name: "Peachtree Center", elev: "ok", esc: "out" },
      { name: "Five Points", elev: "ok", esc: "ok" },
      { name: "Garnett", elev: "ok", esc: "ok" },
      { name: "West End", elev: "ok", esc: "ok" },
      { name: "Oakland City", elev: "out", esc: "ok" },
      { name: "Lakewood / Ft. McPherson", elev: "ok", esc: "ok" },
      { name: "East Point", elev: "ok", esc: "ok" },
      { name: "College Park", elev: "ok", esc: "ok" },
      { name: "Airport", elev: "ok", esc: "ok" },
    ],
  },
  {
    id: "blue",
    name: "Blue Line",
    color: "#2D6CB3",
    stations: [
      { name: "Hamilton E. Holmes", elev: "ok", esc: "ok" },
      { name: "West Lake", elev: "ok", esc: "ok" },
      { name: "Ashby", elev: "partial", esc: "ok" },
      { name: "Vine City", elev: "ok", esc: "ok" },
      { name: "GWCC / CNN Center", elev: "ok", esc: "ok" },
      { name: "Five Points", elev: "ok", esc: "ok" },
      { name: "Georgia State", elev: "ok", esc: "partial" },
      { name: "King Memorial", elev: "ok", esc: "ok" },
      { name: "Inman Park / Reynoldstown", elev: "partial", esc: "ok" },
      { name: "Edgewood / Candler Park", elev: "ok", esc: "ok" },
      { name: "East Lake", elev: "ok", esc: "ok" },
      { name: "Decatur", elev: "ok", esc: "ok" },
      { name: "Avondale", elev: "ok", esc: "ok" },
      { name: "Kensington", elev: "ok", esc: "ok" },
      { name: "Indian Creek", elev: "ok", esc: "ok" },
    ],
  },
  {
    id: "green",
    name: "Green Line",
    color: "#3E8E5A",
    stations: [
      { name: "Bankhead", elev: "ok", esc: "ok" },
      { name: "GWCC / CNN", elev: "ok", esc: "ok" },
    ],
  },
];

// Paratransit KPIs — 12-month series, [target, value]
const KPI_SERIES = [
  {
    id: "otp",
    label: "Paratransit on-time performance",
    target: 92,
    unit: "%",
    direction: "higher",
    data: [88.1, 87.6, 88.4, 89.0, 89.3, 88.9, 88.2, 87.8, 88.5, 89.1, 89.6, 89.4],
  },
  {
    id: "missed",
    label: "Missed-trip rate",
    target: 0.5,
    unit: "%",
    direction: "lower",
    data: [0.71, 0.74, 0.69, 0.66, 0.62, 0.65, 0.68, 0.71, 0.69, 0.66, 0.61, 0.58],
  },
  {
    id: "wait",
    label: "Reservation call wait time",
    target: 2.0,
    unit: "min",
    direction: "lower",
    data: [3.9, 4.1, 3.7, 3.3, 3.0, 2.8, 2.9, 3.1, 2.8, 2.6, 2.4, 2.3],
  },
  {
    id: "complaints",
    label: "Complaints per 1,000 boardings",
    target: 1.5,
    unit: "",
    direction: "lower",
    data: [2.4, 2.3, 2.2, 2.1, 2.0, 2.1, 2.2, 2.0, 1.9, 1.8, 1.7, 1.7],
  },
];

const COVERAGE_GAPS = [
  {
    title: "Cumberland ↔ Arts Center",
    detail:
      "CobbLinc 10 terminates near Cumberland; no scheduled connection to MARTA's Arts Center beyond peak-hour Xpress 480. Off-peak transfer adds 28+ minutes.",
    severity: "high",
  },
  {
    title: "Doraville ↔ Gwinnett Place",
    detail:
      "MARTA Gold terminus is 4.6 miles from the nearest Ride Gwinnett trunk; planned BRT corridor remains unfunded.",
    severity: "high",
  },
  {
    title: "Indian Creek ↔ Stonecrest",
    detail:
      "End-of-line transfer to local DeKalb routes; no fixed-route service to Stonecrest mall employment cluster on Sundays.",
    severity: "medium",
  },
  {
    title: "Airport ↔ Clayton south",
    detail:
      "MARTA C-Tran replacement routes do not reach Lovejoy or Hampton; ~38,000 residents outside ½-mile fixed-route buffer.",
    severity: "medium",
  },
];

Object.assign(window, {
  TRANSIT_SYSTEMS,
  FREQUENCY_BY_DEMO,
  FREQUENCY_BY_MINORITY,
  MARTA_LINES,
  KPI_SERIES,
  COVERAGE_GAPS,
});
