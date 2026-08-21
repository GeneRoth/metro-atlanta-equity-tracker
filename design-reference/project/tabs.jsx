// Tab content components: Service Equity, Accessibility, Regional Coverage
const { useState: useStateT, useMemo: useMemoT } = React;

function ServiceEquityTab({ density }) {
  const [overlay, setOverlay] = useStateT("poverty");
  const [scheme, setScheme] = useStateT("teal");
  const [systems, setSystems] = useStateT({ marta: true, cobb: true, gwinnett: true, xpress: true });
  const [dimension, setDimension] = useStateT("income");

  const overlayMeta = {
    none: { label: "No overlay", legend: null },
    minority: { label: "% minority population", legend: ["0%", "25%", "50%", "75%", "100%"] },
    lep: { label: "% limited English proficiency", legend: ["0%", "10%", "20%", "30%", "40%+"] },
    poverty: { label: "% below poverty line", legend: ["0%", "15%", "30%", "45%", "60%+"] },
  };

  const schemeFor = overlay === "lep" ? "ochre" : overlay === "minority" ? "aubergine" : "teal";

  const data = dimension === "income" ? window.FREQUENCY_BY_DEMO : window.FREQUENCY_BY_MINORITY;

  return (
    <div className="equity-tab">
      <div className="equity-grid">
        {/* Left rail */}
        <aside className="equity-controls">
          <div className="control-group">
            <div className="control-group__title">Demographic overlay</div>
            <div className="control-group__sub">Census tract estimates, ACS 2018–22</div>
            <div className="radio-stack">
              {Object.entries(overlayMeta).map(([k, v]) => (
                <label key={k} className={`radio-row ${overlay === k ? "is-active" : ""}`}>
                  <input
                    type="radio"
                    name="overlay"
                    checked={overlay === k}
                    onChange={() => setOverlay(k)}
                  />
                  <span>{v.label}</span>
                </label>
              ))}
            </div>
          </div>

          {overlay !== "none" && (
            <div className="legend">
              <div className="legend__title">Legend</div>
              <div className="legend__bar">
                {[0, 0.25, 0.5, 0.75, 1].map((v, i) => (
                  <span
                    key={i}
                    className="legend__swatch"
                    style={{ background: legendColor(v, schemeFor) }}
                  />
                ))}
              </div>
              <div className="legend__ticks">
                {overlayMeta[overlay].legend.map((t) => (
                  <span key={t}>{t}</span>
                ))}
              </div>
            </div>
          )}

          <div className="control-group">
            <div className="control-group__title">Transit systems</div>
            <div className="control-group__sub">Toggle to isolate corridors</div>
            <div className="check-stack">
              {[
                { key: "marta", name: "MARTA", swatch: "var(--accent)" },
                { key: "cobb", name: "CobbLinc", swatch: "var(--cat-2)" },
                { key: "gwinnett", name: "Ride Gwinnett", swatch: "var(--cat-3)" },
                { key: "xpress", name: "Xpress (commuter)", swatch: "var(--cat-4)" },
              ].map((s) => (
                <label key={s.key} className={`check-row ${systems[s.key] ? "is-on" : ""}`}>
                  <input
                    type="checkbox"
                    checked={systems[s.key]}
                    onChange={(e) => setSystems({ ...systems, [s.key]: e.target.checked })}
                  />
                  <span className="check-row__swatch" style={{ background: s.swatch }} />
                  <span>{s.name}</span>
                </label>
              ))}
            </div>
          </div>

          <div className="control-group control-group--note">
            <div className="control-group__title">Reading the map</div>
            <p>
              Solid lines are MARTA heavy rail. Coloured corridors trace fixed bus
              trunks; dashed lines are commuter coach routes. Tract shading
              reflects the selected overlay.
            </p>
          </div>
        </aside>

        {/* Map */}
        <div className="equity-map">
          <window.MetroMap overlay={overlay} scheme={schemeFor} showSystems={systems} density={density} />
          <div className="equity-map__caption">
            Figure 1 — Transit network of metro Atlanta with selected demographic overlay.
            Tract boundaries simplified for clarity; positions are schematic, not geographically literal.
          </div>
        </div>
      </div>

      {/* Bar chart below */}
      <section className="equity-chart">
        <header className="equity-chart__header">
          <div>
            <h3>Service frequency by demographic profile</h3>
            <p>
              Average headway across {data.reduce((a, b) => a + b.n, 0).toLocaleString()} fixed-route segments.
              Quartiles assigned by tract characteristic; segments weighted by population served.
            </p>
          </div>
          <div className="seg">
            <button
              className={dimension === "income" ? "seg__btn is-active" : "seg__btn"}
              onClick={() => setDimension("income")}
            >
              By household income
            </button>
            <button
              className={dimension === "minority" ? "seg__btn is-active" : "seg__btn"}
              onClick={() => setDimension("minority")}
            >
              By minority share
            </button>
          </div>
        </header>
        <window.FrequencyBars data={data} dimension={dimension} />
      </section>
    </div>
  );
}

function legendColor(v, scheme) {
  const palettes = {
    teal: ["rgb(240,244,245)", "rgb(201,219,222)", "rgb(149,184,188)", "rgb(86,138,144)", "rgb(29,80,88)"],
    ochre: ["rgb(248,244,235)", "rgb(231,213,175)", "rgb(206,173,110)", "rgb(161,122,58)", "rgb(102,72,22)"],
    aubergine: ["rgb(246,240,245)", "rgb(221,200,218)", "rgb(184,145,178)", "rgb(134,86,128)", "rgb(80,38,76)"],
  };
  const pal = palettes[scheme] || palettes.teal;
  const i = Math.min(pal.length - 1, Math.floor(v * pal.length));
  return pal[i];
}

function AccessibilityTab() {
  const [filter, setFilter] = useStateT("all");
  const lines = window.MARTA_LINES;

  const allStations = lines.flatMap((l) => l.stations.map((s) => ({ ...s, line: l })));
  const counts = {
    ok: allStations.filter((s) => s.elev === "ok" && s.esc === "ok").length,
    partial: allStations.filter((s) => (s.elev === "partial" || s.esc === "partial") && s.elev !== "out" && s.esc !== "out").length,
    out: allStations.filter((s) => s.elev === "out" || s.esc === "out").length,
  };

  const filtered = (stations) =>
    filter === "all"
      ? stations
      : stations.filter((s) => {
          if (filter === "ok") return s.elev === "ok" && s.esc === "ok";
          if (filter === "issues") return s.elev !== "ok" || s.esc !== "ok";
          return true;
        });

  return (
    <div className="access-tab">
      <section className="station-grid-section">
        <header className="section-header">
          <div>
            <h3>Station-by-station vertical access</h3>
            <p>
              Live elevator and escalator status across MARTA's 38 heavy-rail stations,
              compiled from the agency's public availability feed and rider-reported outages.
            </p>
          </div>
          <div className="seg">
            <button className={filter === "all" ? "seg__btn is-active" : "seg__btn"} onClick={() => setFilter("all")}>
              All ({allStations.length})
            </button>
            <button className={filter === "ok" ? "seg__btn is-active" : "seg__btn"} onClick={() => setFilter("ok")}>
              Fully operating ({counts.ok})
            </button>
            <button className={filter === "issues" ? "seg__btn is-active" : "seg__btn"} onClick={() => setFilter("issues")}>
              Reported issues ({allStations.length - counts.ok})
            </button>
          </div>
        </header>

        <div className="station-grid">
          {lines.map((line) => {
            const sts = filtered(line.stations);
            if (sts.length === 0) return null;
            return (
              <div key={line.id} className="station-line">
                <div className="station-line__label">
                  <span className="station-line__swatch" style={{ background: line.color }} />
                  {line.name}
                </div>
                <div className="station-line__stations">
                  {sts.map((s) => (
                    <div key={s.name + line.id} className="station-cell">
                      <div className="station-cell__name">{s.name}</div>
                      <div className="station-cell__dots">
                        <Dot status={s.elev} kind="Elev" />
                        <Dot status={s.esc} kind="Esc" />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>

        <div className="station-legend">
          <span><span className="dot dot--ok" /> Fully operating</span>
          <span><span className="dot dot--partial" /> One unit out of service</span>
          <span><span className="dot dot--out" /> Primary path unavailable</span>
          <span className="station-legend__note">Snapshot at 06:00 local · refreshes every 15 min</span>
        </div>
      </section>

      <section className="kpi-section">
        <header className="section-header">
          <div>
            <h3>Paratransit (MARTA Mobility) — 12-month performance</h3>
            <p>
              FTA ADA paratransit standards used as analytical benchmarks. Targets are MARTA's
              published service standards; values reflect the agency's monthly performance reports.
            </p>
          </div>
        </header>
        <div className="kpi-grid">
          {window.KPI_SERIES.map((kpi) => (
            <window.KpiCard key={kpi.id} kpi={kpi} />
          ))}
        </div>
      </section>
    </div>
  );
}

function Dot({ status, kind }) {
  return (
    <span className="station-dot">
      <span className={`dot dot--${status}`} title={`${kind}: ${status}`} />
      <span className="station-dot__kind">{kind}</span>
    </span>
  );
}

function CoverageTab() {
  const [sortBy, setSortBy] = useStateT("riders");
  const [dir, setDir] = useStateT("desc");
  const sortedSystems = useMemoT(() => {
    const arr = [...window.TRANSIT_SYSTEMS];
    arr.sort((a, b) => {
      const av = a[sortBy], bv = b[sortBy];
      if (typeof av === "number") return dir === "asc" ? av - bv : bv - av;
      return dir === "asc" ? String(av).localeCompare(String(bv)) : String(bv).localeCompare(String(av));
    });
    return arr;
  }, [sortBy, dir]);

  function clickSort(k) {
    if (sortBy === k) setDir(dir === "asc" ? "desc" : "asc");
    else { setSortBy(k); setDir("desc"); }
  }

  const cols = [
    { key: "name", label: "System", numeric: false },
    { key: "operator", label: "Operator", numeric: false },
    { key: "counties", label: "Service area", numeric: false },
    { key: "routeMiles", label: "Route miles", numeric: true },
    { key: "dailyRiders", label: "Avg. weekday riders", numeric: true },
    { key: "accessibility", label: "Accessibility status", numeric: false },
    { key: "transparency", label: "Data transparency", numeric: true },
  ];

  return (
    <div className="coverage-tab">
      <section className="coverage-section">
        <header className="section-header">
          <div>
            <h3>Four-system comparison</h3>
            <p>
              Headline figures for the operators serving the 13-county metro Atlanta region.
              Sortable; data transparency is scored against the analytical framework described in the
              methodology note.
            </p>
          </div>
        </header>
        <div className="coverage-table-wrap">
          <table className="coverage-table">
            <thead>
              <tr>
                {cols.map((c) => (
                  <th
                    key={c.key}
                    className={`${c.numeric ? "num-col" : ""} ${sortBy === c.key ? "is-sorted" : ""}`}
                    onClick={() => clickSort(c.key)}
                  >
                    <span>{c.label}</span>
                    <span className="sort-arrow">
                      {sortBy === c.key ? (dir === "asc" ? "▲" : "▼") : "·"}
                    </span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sortedSystems.map((s) => (
                <tr key={s.id}>
                  <td>
                    <div className="sys-cell">
                      <span className="sys-cell__swatch" style={{ background: s.color }} />
                      <div>
                        <div className="sys-cell__name">{s.name}</div>
                        <div className="sys-cell__long">{s.long}</div>
                      </div>
                    </div>
                  </td>
                  <td>{s.operator}</td>
                  <td>{s.counties}</td>
                  <td className="num-col num">{s.routeMiles.toLocaleString()}</td>
                  <td className="num-col num">{s.dailyRiders.toLocaleString()}</td>
                  <td>
                    <AccessChip text={s.accessibility} />
                  </td>
                  <td className="num-col">
                    <TransparencyBar value={s.transparency} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="gaps-section">
        <header className="section-header">
          <div>
            <h3>Coverage gaps where systems should connect</h3>
            <p>
              Corridors flagged by the analytical framework where adjacent systems'
              service areas terminate without a coordinated handoff. Severity reflects
              both ridership demand and demographic need.
            </p>
          </div>
        </header>
        <div className="gaps-grid">
          {window.COVERAGE_GAPS.map((g) => (
            <article key={g.title} className={`gap-card gap-card--${g.severity}`}>
              <div className="gap-card__sev">
                {g.severity === "high" ? "High priority" : "Medium priority"}
              </div>
              <h4>{g.title}</h4>
              <p>{g.detail}</p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}

function AccessChip({ text }) {
  const tone = text.startsWith("Compliant") ? "ok" : text.startsWith("Partial") ? "warn" : "neutral";
  return <span className={`access-chip access-chip--${tone}`}>{text}</span>;
}

function TransparencyBar({ value }) {
  return (
    <div className="trans-bar">
      <div className="trans-bar__track">
        <div className="trans-bar__fill" style={{ width: `${value}%` }} />
      </div>
      <span className="num">{value}</span>
    </div>
  );
}

window.ServiceEquityTab = ServiceEquityTab;
window.AccessibilityTab = AccessibilityTab;
window.CoverageTab = CoverageTab;
