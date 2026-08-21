// Charts — frequency bar chart + KPI sparklines
const { useState: useStateC, useMemo: useMemoC } = React;

function FrequencyBars({ data, dimension }) {
  // data is array of {label, weekday, weekend}
  // x-axis: minutes (lower = better service)
  const [hover, setHover] = useStateC(null);
  const max = 40;
  const labelWidth = 240;
  const barH = 14;
  const gap = 30;
  const rowH = barH + gap;
  const innerW = 720;

  return (
    <div className="freq-chart">
      <div className="chart-axis">
        {[0, 10, 20, 30, 40].map((t) => (
          <div key={t} className="chart-axis__tick" style={{ left: `${labelWidth + (t / max) * innerW}px` }}>
            <span className="chart-axis__label">{t}</span>
          </div>
        ))}
        <span className="chart-axis__caption" style={{ left: labelWidth + innerW / 2 }}>
          Average headway, minutes (lower = better)
        </span>
      </div>
      <div className="freq-rows">
        {data.map((row, i) => (
          <div key={row.label} className="freq-row" style={{ height: rowH }}>
            <div className="freq-row__label" style={{ width: labelWidth }}>
              <span>{row.label}</span>
              <span className="freq-row__n">n={row.n} routes</span>
            </div>
            <div className="freq-row__bars" style={{ width: innerW }}>
              {/* gridlines */}
              {[10, 20, 30].map((t) => (
                <span key={t} className="freq-grid" style={{ left: `${(t / max) * innerW}px` }} />
              ))}
              <div
                className="freq-bar freq-bar--weekday"
                style={{ width: `${(row.weekday / max) * innerW}px` }}
                onMouseEnter={() => setHover({ row: i, kind: "weekday" })}
                onMouseLeave={() => setHover(null)}
              >
                <span className="freq-bar__value">{row.weekday}</span>
              </div>
              <div
                className="freq-bar freq-bar--weekend"
                style={{ width: `${(row.weekend / max) * innerW}px` }}
                onMouseEnter={() => setHover({ row: i, kind: "weekend" })}
                onMouseLeave={() => setHover(null)}
              >
                <span className="freq-bar__value">{row.weekend}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
      <div className="freq-legend">
        <span className="legend-swatch legend-swatch--weekday" /> Weekday peak
        <span className="legend-swatch legend-swatch--weekend" /> Weekend
        <span className="freq-legend__note">
          <span className="freq-legend__flag">Preliminary</span>
          {dimension === "income"
            ? "In this sample, lowest-quartile income tracts show roughly twice the average weekend headway of highest-quartile tracts. Causal claims await peer review \u2014 see methodology."
            : "In this sample, highest-quartile minority-share tracts show ~6 min longer average headways than lowest-quartile. See methodology for confidence intervals."}
        </span>
      </div>
    </div>
  );
}

function Sparkline({ values, target, direction, height = 64, width = 280 }) {
  const min = Math.min(...values, target) * 0.94;
  const max = Math.max(...values, target) * 1.06;
  const padX = 8;
  const padY = 8;
  const innerW = width - padX * 2;
  const innerH = height - padY * 2;
  const x = (i) => padX + (i / (values.length - 1)) * innerW;
  const y = (v) => padY + innerH - ((v - min) / (max - min)) * innerH;
  const targetY = y(target);

  const linePath = values.map((v, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  const areaPath = `${linePath} L${x(values.length - 1).toFixed(1)},${(padY + innerH).toFixed(1)} L${padX},${(padY + innerH).toFixed(1)} Z`;

  const last = values[values.length - 1];
  const meetsTarget = direction === "higher" ? last >= target : last <= target;

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="sparkline" preserveAspectRatio="none">
      <path d={areaPath} fill="var(--accent-12)" />
      <line
        x1={padX}
        x2={width - padX}
        y1={targetY}
        y2={targetY}
        stroke="var(--ink-50)"
        strokeWidth="1"
        strokeDasharray="3 3"
      />
      <text x={width - padX} y={targetY - 4} className="sparkline-target" textAnchor="end">
        target
      </text>
      <path d={linePath} fill="none" stroke="var(--accent)" strokeWidth="1.6" strokeLinejoin="round" />
      {values.map((v, i) => (
        <circle
          key={i}
          cx={x(i)}
          cy={y(v)}
          r={i === values.length - 1 ? 3 : 0}
          fill={meetsTarget ? "var(--ok)" : "var(--warn)"}
        />
      ))}
    </svg>
  );
}

function KpiCard({ kpi }) {
  const last = kpi.data[kpi.data.length - 1];
  const first = kpi.data[0];
  const delta = last - first;
  const meetsTarget = kpi.direction === "higher" ? last >= kpi.target : last <= kpi.target;
  const improving = kpi.direction === "higher" ? delta > 0 : delta < 0;

  return (
    <div className="kpi-card">
      <div className="kpi-card__label">{kpi.label}</div>
      <div className="kpi-card__row">
        <div className="kpi-card__value">
          <span className="num">{last.toFixed(kpi.unit === "%" ? 1 : kpi.unit === "min" ? 1 : 2)}</span>
          <span className="kpi-card__unit">{kpi.unit}</span>
        </div>
        <div className={`kpi-card__chip ${meetsTarget ? "ok" : "warn"}`}>
          {meetsTarget ? "Meets target" : "Below target"}
        </div>
      </div>
      <div className="kpi-card__sub">
        Target {kpi.direction === "higher" ? "≥" : "≤"} {kpi.target}{kpi.unit} ·{" "}
        <span className={improving ? "trend-up" : "trend-down"}>
          {improving ? "↘ improving" : "↗ worsening"}
        </span>{" "}
        12 mo
      </div>
      <Sparkline values={kpi.data} target={kpi.target} direction={kpi.direction} />
      <div className="kpi-card__axis">
        <span>May ’25</span>
        <span>Apr ’26</span>
      </div>
    </div>
  );
}

window.FrequencyBars = FrequencyBars;
window.KpiCard = KpiCard;
window.Sparkline = Sparkline;
