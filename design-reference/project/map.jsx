// Stylized map of metro Atlanta.
const { useState, useMemo, useRef, useEffect } = React;

const COUNTY_OUTLINES = [
  // Very abstracted county shapes — gives spatial structure without pretending to geography
  { id: "fulton", name: "Fulton", path: "M396,180 L396,640 L520,640 L520,540 L560,540 L560,180 Z" },
  { id: "dekalb", name: "DeKalb", path: "M560,300 L560,540 L780,540 L780,400 L820,400 L820,300 Z" },
  { id: "clayton", name: "Clayton", path: "M396,540 L520,540 L580,540 L580,660 L420,660 Z" },
  { id: "cobb", name: "Cobb", path: "M180,160 L396,160 L396,340 L180,340 Z" },
  { id: "gwinnett", name: "Gwinnett", path: "M620,180 L860,180 L860,360 L620,360 Z" },
  { id: "henry", name: "Henry", path: "M540,540 L700,540 L700,660 L540,660 Z" },
];

function colorForOverlay(value, overlay, scheme) {
  // value 0..1 -> rgba string
  if (overlay === "none") return "transparent";
  const v = Math.max(0, Math.min(1, value));
  const palettes = {
    teal: [
      [240, 244, 245],
      [201, 219, 222],
      [149, 184, 188],
      [86, 138, 144],
      [29, 80, 88],
    ],
    ochre: [
      [248, 244, 235],
      [231, 213, 175],
      [206, 173, 110],
      [161, 122, 58],
      [102, 72, 22],
    ],
    aubergine: [
      [246, 240, 245],
      [221, 200, 218],
      [184, 145, 178],
      [134, 86, 128],
      [80, 38, 76],
    ],
  };
  const pal = palettes[scheme] || palettes.teal;
  const i = Math.min(pal.length - 1, Math.floor(v * pal.length));
  const [r, g, b] = pal[i];
  return `rgb(${r}, ${g}, ${b})`;
}

function MetroMap({ overlay, scheme, showSystems, density }) {
  const { TRACTS, RAIL_STATIONS, RAIL_PATHS, BUS_CORRIDORS } = window.MAP_DATA;
  const [hover, setHover] = useState(null);
  const [stationHover, setStationHover] = useState(null);
  const svgRef = useRef(null);

  const lineColors = {
    red: "#C8474B",
    gold: "#B5933C",
    core: "var(--ink)",
    blue: "#2F6AAA",
    green: "#3F8458",
  };

  return (
    <div className="map-wrap">
      <svg
        ref={svgRef}
        viewBox="0 0 1000 720"
        className="map-svg"
        preserveAspectRatio="xMidYMid meet"
      >
        {/* page background */}
        <rect x="0" y="0" width="1000" height="720" fill="var(--map-bg)" />

        {/* faint hatched water suggestion (Chattahoochee) */}
        <path
          d="M180,180 C220,260 260,300 300,360 C340,420 360,500 396,560"
          stroke="var(--map-river)"
          strokeWidth="3"
          fill="none"
          strokeDasharray="2 4"
          opacity="0.6"
        />

        {/* counties */}
        {COUNTY_OUTLINES.map((c) => (
          <path
            key={c.id}
            d={c.path}
            fill="var(--map-county-fill)"
            stroke="var(--map-county-stroke)"
            strokeWidth="1"
          />
        ))}

        {/* tracts (overlay) */}
        <g>
          {TRACTS.map((t) => {
            const v = t[overlay] ?? 0;
            const fill =
              overlay === "none" ? "transparent" : colorForOverlay(v, overlay === "minority" ? "minority" : overlay === "lep" ? "lep" : "poverty", scheme);
            return (
              <path
                key={t.id}
                d={t.path}
                fill={fill}
                stroke={overlay === "none" ? "transparent" : "rgba(0,0,0,0.06)"}
                strokeWidth="0.5"
                onMouseEnter={(e) => {
                  const rect = svgRef.current.getBoundingClientRect();
                  setHover({
                    id: t.id,
                    minority: t.minority,
                    lep: t.lep,
                    poverty: t.poverty,
                    x: e.clientX - rect.left,
                    y: e.clientY - rect.top,
                  });
                }}
                onMouseMove={(e) => {
                  const rect = svgRef.current.getBoundingClientRect();
                  setHover((h) => h && { ...h, x: e.clientX - rect.left, y: e.clientY - rect.top });
                }}
                onMouseLeave={() => setHover(null)}
                style={{ cursor: overlay === "none" ? "default" : "crosshair", transition: "fill 240ms ease" }}
              />
            );
          })}
        </g>

        {/* county labels */}
        {COUNTY_OUTLINES.map((c) => {
          const cx = (c.path.match(/M(\d+),(\d+)/) || [])[1];
          // approximate label positions
          const positions = {
            fulton: [430, 220],
            dekalb: [740, 340],
            clayton: [470, 620],
            cobb: [220, 200],
            gwinnett: [780, 220],
            henry: [620, 620],
          };
          const [lx, ly] = positions[c.id] || [0, 0];
          return (
            <text
              key={c.id + "-label"}
              x={lx}
              y={ly}
              className="map-county-label"
              textAnchor="middle"
            >
              {c.name.toUpperCase()}
            </text>
          );
        })}

        {/* bus / commuter corridors (under rail) */}
        {showSystems.cobb &&
          BUS_CORRIDORS.cobb.map((d, i) => (
            <path key={"cobb" + i} d={d} stroke="var(--cat-2)" strokeWidth="2.2" fill="none" strokeLinecap="round" opacity="0.85" />
          ))}
        {showSystems.gwinnett &&
          BUS_CORRIDORS.gwinnett.map((d, i) => (
            <path key={"gw" + i} d={d} stroke="var(--cat-3)" strokeWidth="2.2" fill="none" strokeLinecap="round" opacity="0.85" />
          ))}
        {showSystems.xpress &&
          BUS_CORRIDORS.xpress.map((d, i) => (
            <path
              key={"xp" + i}
              d={d}
              stroke="var(--cat-4)"
              strokeWidth="1.6"
              strokeDasharray="6 4"
              fill="none"
              strokeLinecap="round"
              opacity="0.9"
            />
          ))}

        {/* rail */}
        {showSystems.marta && (
          <g>
            <path d={RAIL_PATHS.red} stroke={lineColors.red} strokeWidth="3.4" fill="none" strokeLinecap="round" />
            <path d={RAIL_PATHS.gold} stroke={lineColors.gold} strokeWidth="3.4" fill="none" strokeLinecap="round" />
            <path d={RAIL_PATHS.core} stroke={lineColors.core} strokeWidth="4.2" fill="none" strokeLinecap="round" />
            <path d={RAIL_PATHS.blue} stroke={lineColors.blue} strokeWidth="3.4" fill="none" strokeLinecap="round" />
            <path d={RAIL_PATHS.green} stroke={lineColors.green} strokeWidth="3.4" fill="none" strokeLinecap="round" />
            {/* stations */}
            {RAIL_STATIONS.map((s) => (
              <g key={s.id}>
                <circle
                  cx={s.x}
                  cy={s.y}
                  r="4.2"
                  fill="var(--page-bg)"
                  stroke="var(--ink)"
                  strokeWidth="1.4"
                  onMouseEnter={() => setStationHover(s)}
                  onMouseLeave={() => setStationHover(null)}
                  style={{ cursor: "pointer" }}
                />
              </g>
            ))}
            {/* key transfer label: Five Points */}
            <text x={492} y={462} className="map-station-label" textAnchor="middle">
              Five Points
            </text>
            <text x={474} y={656} className="map-station-label" textAnchor="middle">
              Airport
            </text>
            <text x={500} y={130} className="map-station-label" textAnchor="middle">
              North Springs
            </text>
            <text x={780} y={490} className="map-station-label" textAnchor="middle">
              Indian Creek
            </text>
            <text x={348} y={490} className="map-station-label" textAnchor="middle">
              H.E. Holmes
            </text>
          </g>
        )}

        {/* compass + scale */}
        <g transform="translate(60, 600)">
          <line x1="0" y1="0" x2="60" y2="0" stroke="var(--ink)" strokeWidth="1" />
          <line x1="0" y1="-3" x2="0" y2="3" stroke="var(--ink)" strokeWidth="1" />
          <line x1="60" y1="-3" x2="60" y2="3" stroke="var(--ink)" strokeWidth="1" />
          <text x="30" y="-8" className="map-scale-label" textAnchor="middle">
            ~5 mi
          </text>
        </g>
        <g transform="translate(940, 80)">
          <line x1="0" y1="-22" x2="0" y2="22" stroke="var(--ink)" strokeWidth="1" />
          <text x="0" y="-28" className="map-scale-label" textAnchor="middle">N</text>
        </g>
      </svg>

      {hover && overlay !== "none" && (
        <div
          className="map-tooltip"
          style={{
            left: hover.x + 12,
            top: hover.y + 12,
          }}
        >
          <div className="map-tooltip__row">
            <span>Minority share</span>
            <span className="num">{Math.round(hover.minority * 100)}%</span>
          </div>
          <div className="map-tooltip__row">
            <span>Limited Eng. proficiency</span>
            <span className="num">{Math.round(hover.lep * 100)}%</span>
          </div>
          <div className="map-tooltip__row">
            <span>Below poverty line</span>
            <span className="num">{Math.round(hover.poverty * 100)}%</span>
          </div>
          <div className="map-tooltip__hint">Census tract · ACS 2018–22 estimates</div>
        </div>
      )}

      {stationHover && (
        <div className="map-station-tooltip">
          <span className="map-station-tooltip__line" style={{ background: lineColors[stationHover.line] }} />
          <span>{stationHover.label}</span>
        </div>
      )}
    </div>
  );
}

window.MetroMap = MetroMap;
