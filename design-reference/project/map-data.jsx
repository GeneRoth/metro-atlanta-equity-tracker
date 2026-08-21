// Stylized SVG schematic of metro Atlanta. Not geographically literal —
// abstracted to reveal corridor structure clearly. Coordinate system 0..1000 x 0..720.

// Demographic tracts — hand-placed polygons across the metro to support overlay toggles.
// Each tract has values 0..1 for: minority share, lep (limited English), poverty.
const TRACTS = [
  // Inner Atlanta (Fulton/DeKalb) — high minority, high poverty in west/south
  { id: "t1", path: "M420,360 L470,355 L478,395 L432,402 Z", minority: 0.78, lep: 0.18, poverty: 0.41 },
  { id: "t2", path: "M470,355 L518,350 L524,388 L478,395 Z", minority: 0.62, lep: 0.21, poverty: 0.32 },
  { id: "t3", path: "M518,350 L562,348 L568,385 L524,388 Z", minority: 0.41, lep: 0.14, poverty: 0.21 },
  { id: "t4", path: "M432,402 L478,395 L483,440 L437,448 Z", minority: 0.84, lep: 0.16, poverty: 0.46 },
  { id: "t5", path: "M478,395 L524,388 L528,432 L483,440 Z", minority: 0.71, lep: 0.20, poverty: 0.38 },
  { id: "t6", path: "M524,388 L568,385 L572,428 L528,432 Z", minority: 0.55, lep: 0.17, poverty: 0.26 },
  { id: "t7", path: "M437,448 L483,440 L488,488 L442,496 Z", minority: 0.88, lep: 0.14, poverty: 0.51 },
  { id: "t8", path: "M483,440 L528,432 L532,478 L488,488 Z", minority: 0.79, lep: 0.18, poverty: 0.39 },
  { id: "t9", path: "M528,432 L572,428 L576,472 L532,478 Z", minority: 0.64, lep: 0.13, poverty: 0.28 },
  // North Atlanta — Buckhead / Sandy Springs (lower minority, low poverty)
  { id: "t10", path: "M462,260 L512,256 L518,298 L468,302 Z", minority: 0.32, lep: 0.09, poverty: 0.11 },
  { id: "t11", path: "M512,256 L562,254 L568,296 L518,298 Z", minority: 0.28, lep: 0.07, poverty: 0.09 },
  { id: "t12", path: "M462,200 L512,196 L516,238 L466,242 Z", minority: 0.22, lep: 0.06, poverty: 0.07 },
  { id: "t13", path: "M512,196 L560,194 L564,236 L516,238 Z", minority: 0.19, lep: 0.05, poverty: 0.06 },
  // East — Decatur, DeKalb (mixed)
  { id: "t14", path: "M572,388 L618,385 L624,428 L578,432 Z", minority: 0.49, lep: 0.12, poverty: 0.22 },
  { id: "t15", path: "M618,385 L662,382 L668,425 L624,428 Z", minority: 0.41, lep: 0.10, poverty: 0.18 },
  { id: "t16", path: "M572,432 L618,428 L622,472 L578,476 Z", minority: 0.58, lep: 0.15, poverty: 0.27 },
  { id: "t17", path: "M618,428 L662,425 L666,468 L622,472 Z", minority: 0.52, lep: 0.13, poverty: 0.24 },
  // Far east — Stonecrest / Lithonia
  { id: "t18", path: "M708,420 L758,418 L762,462 L712,464 Z", minority: 0.81, lep: 0.09, poverty: 0.29 },
  { id: "t19", path: "M708,464 L758,462 L760,506 L710,508 Z", minority: 0.86, lep: 0.08, poverty: 0.34 },
  // Cobb (NW) — Marietta / Cumberland
  { id: "t20", path: "M286,260 L336,258 L340,300 L290,302 Z", minority: 0.36, lep: 0.13, poverty: 0.16 },
  { id: "t21", path: "M336,258 L386,256 L388,298 L340,300 Z", minority: 0.42, lep: 0.18, poverty: 0.19 },
  { id: "t22", path: "M286,302 L340,300 L344,344 L294,346 Z", minority: 0.31, lep: 0.11, poverty: 0.13 },
  { id: "t23", path: "M340,300 L388,298 L392,342 L344,344 Z", minority: 0.38, lep: 0.16, poverty: 0.17 },
  // Cobb north — Kennesaw
  { id: "t24", path: "M236,200 L286,198 L290,240 L240,242 Z", minority: 0.27, lep: 0.10, poverty: 0.12 },
  { id: "t25", path: "M286,198 L336,196 L340,238 L290,240 Z", minority: 0.33, lep: 0.14, poverty: 0.14 },
  // Gwinnett (NE) — Norcross / Duluth — high LEP
  { id: "t26", path: "M662,260 L712,258 L716,300 L666,302 Z", minority: 0.62, lep: 0.34, poverty: 0.22 },
  { id: "t27", path: "M712,258 L762,256 L766,298 L716,300 Z", minority: 0.68, lep: 0.38, poverty: 0.24 },
  { id: "t28", path: "M662,302 L716,300 L720,344 L670,346 Z", minority: 0.58, lep: 0.31, poverty: 0.20 },
  { id: "t29", path: "M716,300 L766,298 L770,342 L720,344 Z", minority: 0.64, lep: 0.36, poverty: 0.23 },
  // Gwinnett north — Lawrenceville
  { id: "t30", path: "M772,260 L822,258 L826,300 L776,302 Z", minority: 0.51, lep: 0.27, poverty: 0.18 },
  { id: "t31", path: "M772,302 L826,300 L830,344 L776,346 Z", minority: 0.55, lep: 0.29, poverty: 0.21 },
  // Clayton (south)
  { id: "t32", path: "M462,548 L512,545 L516,588 L466,592 Z", minority: 0.79, lep: 0.11, poverty: 0.36 },
  { id: "t33", path: "M512,545 L562,543 L566,586 L516,588 Z", minority: 0.74, lep: 0.10, poverty: 0.31 },
  { id: "t34", path: "M462,592 L516,588 L520,632 L466,636 Z", minority: 0.83, lep: 0.09, poverty: 0.39 },
  { id: "t35", path: "M516,588 L566,586 L570,630 L520,632 Z", minority: 0.77, lep: 0.08, poverty: 0.34 },
  // Henry / south
  { id: "t36", path: "M572,548 L622,545 L626,588 L576,592 Z", minority: 0.61, lep: 0.07, poverty: 0.24 },
  { id: "t37", path: "M572,592 L626,588 L630,632 L576,636 Z", minority: 0.66, lep: 0.06, poverty: 0.27 },
];

// Rail stations (MARTA) — abstracted positions along the corridors
const RAIL_STATIONS = [
  // Red line (north–south)
  { id: "rs1", x: 500, y: 138, label: "North Springs", line: "red" },
  { id: "rs2", x: 500, y: 178, label: "Sandy Springs", line: "red" },
  { id: "rs3", x: 500, y: 216, label: "Dunwoody", line: "red" },
  { id: "rs4", x: 500, y: 252, label: "Med. Center", line: "red" },
  { id: "rs5", x: 500, y: 286, label: "Buckhead", line: "red" },
  // Gold line (north)
  { id: "gs1", x: 612, y: 152, label: "Doraville", line: "gold" },
  { id: "gs2", x: 600, y: 196, label: "Chamblee", line: "gold" },
  { id: "gs3", x: 580, y: 232, label: "Brookhaven", line: "gold" },
  { id: "gs4", x: 558, y: 270, label: "Lenox", line: "gold" },
  // Core (shared red+gold from Lindbergh down)
  { id: "cs1", x: 528, y: 314, label: "Lindbergh", line: "core" },
  { id: "cs2", x: 510, y: 344, label: "Arts Center", line: "core" },
  { id: "cs3", x: 502, y: 372, label: "Midtown", line: "core" },
  { id: "cs4", x: 498, y: 398, label: "North Avenue", line: "core" },
  { id: "cs5", x: 496, y: 422, label: "Civic Center", line: "core" },
  { id: "cs6", x: 494, y: 446, label: "Peachtree Center", line: "core" },
  { id: "cs7", x: 492, y: 472, label: "Five Points", line: "core" },
  { id: "cs8", x: 488, y: 498, label: "Garnett", line: "core" },
  { id: "cs9", x: 484, y: 522, label: "West End", line: "core" },
  { id: "cs10", x: 482, y: 546, label: "Oakland City", line: "core" },
  { id: "cs11", x: 480, y: 568, label: "Lakewood", line: "core" },
  { id: "cs12", x: 478, y: 590, label: "East Point", line: "core" },
  { id: "cs13", x: 476, y: 612, label: "College Park", line: "core" },
  { id: "cs14", x: 474, y: 638, label: "Airport", line: "core" },
  // Blue line (east–west through Five Points)
  { id: "bs1", x: 348, y: 472, label: "H.E. Holmes", line: "blue" },
  { id: "bs2", x: 386, y: 472, label: "West Lake", line: "blue" },
  { id: "bs3", x: 422, y: 472, label: "Ashby", line: "blue" },
  { id: "bs4", x: 456, y: 472, label: "Vine City", line: "blue" },
  { id: "bs5", x: 478, y: 472, label: "GWCC", line: "blue" },
  // Five Points (shared)
  { id: "bs6", x: 510, y: 472, label: "Georgia State", line: "blue" },
  { id: "bs7", x: 542, y: 472, label: "King Memorial", line: "blue" },
  { id: "bs8", x: 576, y: 472, label: "Inman Park", line: "blue" },
  { id: "bs9", x: 612, y: 472, label: "Edgewood", line: "blue" },
  { id: "bs10", x: 648, y: 472, label: "East Lake", line: "blue" },
  { id: "bs11", x: 684, y: 472, label: "Decatur", line: "blue" },
  { id: "bs12", x: 716, y: 472, label: "Avondale", line: "blue" },
  { id: "bs13", x: 748, y: 472, label: "Kensington", line: "blue" },
  { id: "bs14", x: 780, y: 472, label: "Indian Creek", line: "blue" },
  // Green spur
  { id: "grs1", x: 444, y: 442, label: "Bankhead", line: "green" },
];

// Rail line paths
const RAIL_PATHS = {
  red:    "M500,138 L500,286 L528,314",
  gold:   "M612,152 L600,196 L580,232 L558,270 L528,314",
  core:   "M528,314 L510,344 L502,372 L498,398 L496,422 L494,446 L492,472 L488,498 L484,522 L482,546 L480,568 L478,590 L476,612 L474,638",
  blue:   "M348,472 L780,472",
  green:  "M444,442 L478,472",
};

// Bus / commuter corridors — abstracted
const BUS_CORRIDORS = {
  cobb: [
    "M286,260 L336,302 L388,344 L444,400 L494,446",   // CobbLinc 10 -> Arts Center area
    "M236,200 L286,260 L336,302",                      // KSU corridor
    "M286,302 L344,344 L388,344",                      // Marietta loop
  ],
  gwinnett: [
    "M716,300 L692,344 L666,388 L624,428 L588,460 L548,472", // Norcross / Duluth into core
    "M826,300 L782,326 L740,344 L692,344",                    // Lawrenceville feeder
    "M770,342 L740,388 L716,420",                             // Snellville-ish
  ],
  xpress: [
    "M286,302 L388,344 L444,400 L488,446 L494,472",  // 480 Cumberland
    "M826,300 L740,344 L666,388 L588,440 L520,472",  // Mall of GA -> downtown
    "M462,548 L494,498 L494,472",                    // Clayton -> downtown
    "M572,592 L572,548 L566,498 L520,472",           // Henry -> downtown
  ],
};

window.MAP_DATA = { TRACTS, RAIL_STATIONS, RAIL_PATHS, BUS_CORRIDORS };
