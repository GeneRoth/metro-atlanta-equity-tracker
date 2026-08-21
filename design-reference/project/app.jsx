// Main app: header, status row, tabs, footer
const { useState: useStateA, useEffect: useEffectA } = React;

const TWEAK_DEFAULTS = /*EDITMODE-BEGIN*/{
  "accent": "teal",
  "density": "comfortable",
  "mapScheme": "auto",
  "dark": false
}/*EDITMODE-END*/;

const ACCENTS = {
  teal:    { name: "Deep teal",   value: "oklch(38% 0.06 210)", soft: "oklch(38% 0.06 210 / 0.10)" },
  blue:    { name: "Civic blue",  value: "oklch(38% 0.08 250)", soft: "oklch(38% 0.08 250 / 0.10)" },
  rust:    { name: "Brick",       value: "oklch(45% 0.10 35)",  soft: "oklch(45% 0.10 35 / 0.10)" },
  forest:  { name: "Forest",      value: "oklch(38% 0.06 150)", soft: "oklch(38% 0.06 150 / 0.10)" },
};

function App() {
  const [tweaks, setTweak] = window.useTweaks(TWEAK_DEFAULTS);
  const [tab, setTab] = useStateA("equity");

  useEffectA(() => {
    const root = document.documentElement;
    const accent = ACCENTS[tweaks.accent] || ACCENTS.teal;
    root.style.setProperty("--accent", accent.value);
    root.style.setProperty("--accent-12", accent.soft);
    root.dataset.density = tweaks.density;
    root.dataset.theme = tweaks.dark ? "dark" : "light";
  }, [tweaks]);

  return (
    <>
      <Header />
      <main className="page">
        <StatusRow onView={(t) => {
          setTab(t);
          // Wait a frame for the new tab to mount, then smooth-scroll.
          requestAnimationFrame(() => {
            requestAnimationFrame(() => {
              const target = t === "equity"
                ? document.querySelector(".equity-map") || document.getElementById("tab-panel")
                : document.getElementById("tab-panel");
              if (target) {
                const top = target.getBoundingClientRect().top + window.scrollY - 24;
                window.scrollTo({ top, behavior: "smooth" });
              }
            });
          });
        }} />
        <Tabs current={tab} onChange={setTab} />
        <div className="tab-panel" id="tab-panel">
          {tab === "equity" && <window.ServiceEquityTab density={tweaks.density} />}
          {tab === "access" && <window.AccessibilityTab />}
          {tab === "coverage" && <window.CoverageTab />}
        </div>
      </main>
      <Footer />
      <TopBar tweaks={tweaks} setTweak={setTweak} />
      <window.TweaksPanel title="Tweaks">
        <window.TweakSection title="Accent">
          <window.TweakRadio
            value={tweaks.accent}
            options={[
              { label: "Teal", value: "teal" },
              { label: "Blue", value: "blue" },
              { label: "Brick", value: "rust" },
              { label: "Forest", value: "forest" },
            ]}
            onChange={(v) => setTweak("accent", v)}
          />
        </window.TweakSection>
        <window.TweakSection title="Density">
          <window.TweakRadio
            value={tweaks.density}
            options={[
              { label: "Compact", value: "compact" },
              { label: "Comfortable", value: "comfortable" },
            ]}
            onChange={(v) => setTweak("density", v)}
          />
        </window.TweakSection>
        <window.TweakSection title="Map color scheme">
          <window.TweakRadio
            value={tweaks.mapScheme}
            options={[
              { label: "Auto by overlay", value: "auto" },
              { label: "Teal", value: "teal" },
              { label: "Ochre", value: "ochre" },
              { label: "Aubergine", value: "aubergine" },
            ]}
            onChange={(v) => setTweak("mapScheme", v)}
          />
        </window.TweakSection>
        <window.TweakSection title="Theme">
          <window.TweakToggle
            label="Dark mode"
            checked={tweaks.dark}
            onChange={(v) => setTweak("dark", v)}
          />
        </window.TweakSection>
      </window.TweaksPanel>
    </>
  );
}

function TopBar({ tweaks, setTweak }) {
  return (
    <div className="topbar">
      <button
        className="topbar__btn"
        onClick={() => setTweak("dark", !tweaks.dark)}
        title="Toggle theme"
      >
        <span className="topbar__icon">{tweaks.dark ? "○" : "●"}</span>
        {tweaks.dark ? "Light mode" : "Dark mode"}
      </button>
    </div>
  );
}

function Header() {
  return (
    <header className="masthead" data-screen-label="Header">
      <div className="masthead__top">
        <div className="masthead__brand">
          <span className="masthead__rule" />
          <span className="masthead__kicker">
            A <a href="https://generoth.com" className="masthead__kicker-link">generoth.com</a> project <span className="masthead__kicker-dot">·</span> Transit Equity Series
          </span>
        </div>
        <nav className="masthead__nav">
          <a href="#about">About</a>
          <a href="#methodology">Methodology</a>
          <a href="#download">Download data</a>
        </nav>
      </div>
      <div className="masthead__title-row">
        <h1 className="masthead__title">
          Metro Atlanta Transit Equity<span className="masthead__amp"> &amp; </span>Access Tracker
        </h1>
      </div>
      <p className="masthead__sub">
        An independent analysis of service equity and accessibility across Metro Atlanta&rsquo;s transit
        systems &mdash; MARTA, CobbLinc, Ride Gwinnett, and Xpress.
      </p>
      <div className="masthead__meta">
        <span className="masthead__byline">
          By <a href="https://generoth.com">Gene Roth</a>
        </span>
        <span className="masthead__dot">·</span>
        <span>Last updated <strong>Apr 24, 2026 · 06:00 EDT</strong></span>
        <span className="masthead__dot">·</span>
        <span>Data through Q1 2026</span>
      </div>
    </header>
  );
}

function StatusRow({ onView }) {
  const cards = [
    {
      eyebrow: "Service equity",
      headline: "73%",
      lede: "of low-income tracts have rail or BRT access within ½ mile.",
      detail: "Down from 76% in 2019 as fixed-route service contracted in south Fulton and Clayton.",
      trend: "down",
      trendLabel: "−3 pp vs. 2019",
      tab: "equity",
    },
    {
      eyebrow: "Accessibility",
      headline: "94.2%",
      lede: "MARTA elevator availability — below 96% target.",
      detail: "Three stations reported primary-path outages exceeding 72 hours in March.",
      trend: "down",
      trendLabel: "−1.4 pp vs. 12-mo avg",
      tab: "access",
    },
    {
      eyebrow: "Regional coverage",
      headline: "2,468",
      lede: "route miles and 9,140 stops across the four systems.",
      detail: "MARTA accounts for 54% of route miles but 87% of weekday boardings.",
      trend: "flat",
      trendLabel: "+0.6% YoY",
      tab: "coverage",
    },
  ];

  return (
    <section className="status-row" data-screen-label="Status">
      {cards.map((c, i) => (
        <article key={i} className="status-card">
          <div className="status-card__eyebrow">{c.eyebrow}</div>
          <div className="status-card__headline">
            <span className="status-card__num">{c.headline}</span>
          </div>
          <p className="status-card__lede">{c.lede}</p>
          <p className="status-card__detail">{c.detail}</p>
          <div className="status-card__foot">
            <span className={`trend trend--${c.trend}`}>
              <Arrow dir={c.trend} />
              {c.trendLabel}
            </span>
            <button className="link" onClick={() => onView(c.tab)}>
              View detail →
            </button>
          </div>
        </article>
      ))}
    </section>
  );
}

function Arrow({ dir }) {
  if (dir === "up") return <svg width="12" height="12" viewBox="0 0 12 12"><path d="M6 2 L10 8 L2 8 Z" fill="currentColor" /></svg>;
  if (dir === "down") return <svg width="12" height="12" viewBox="0 0 12 12"><path d="M6 10 L2 4 L10 4 Z" fill="currentColor" /></svg>;
  return <svg width="12" height="12" viewBox="0 0 12 12"><rect x="2" y="5" width="8" height="2" fill="currentColor" /></svg>;
}

function Tabs({ current, onChange }) {
  const tabs = [
    { id: "equity", label: "Service Equity", count: "Phase 1" },
    { id: "access", label: "Accessibility", count: "MARTA-deep" },
    { id: "coverage", label: "Regional Coverage", count: "4 systems" },
  ];
  return (
    <nav className="tabs" role="tablist">
      {tabs.map((t) => (
        <button
          key={t.id}
          role="tab"
          aria-selected={current === t.id}
          className={`tab ${current === t.id ? "tab--active" : ""}`}
          onClick={() => onChange(t.id)}
        >
          <span className="tab__label">{t.label}</span>
          <span className="tab__count">{t.count}</span>
        </button>
      ))}
    </nav>
  );
}

function Footer() {
  return (
    <footer className="footer" data-screen-label="Footer">
      <div className="footer__rule" />
      <div className="footer__cols">
        <div className="footer__col">
          <div className="footer__title">About this project</div>
          <p>
            The Metro Atlanta Transit Equity &amp; Access Tracker is a public-interest
            analytical project by Gene Roth. The Tracker draws on FTA Title VI and ADA
            paratransit standards as analytical benchmarks. Phase 1 focuses on MARTA with
            regional coverage shown at a comparative level; full coverage of all four
            systems is a future phase.
          </p>
          <p className="footer__byline">
            Maintained by <a href="https://generoth.com/">Gene Roth</a> ·{" "}
            <a href="mailto:gene@generoth.com">gene@generoth.com</a>
          </p>
        </div>
        <div className="footer__col">
          <div className="footer__title">Data sources</div>
          <ul>
            <li>MARTA monthly Key Performance Indicators (Jan 2024 – Q1 2026)</li>
            <li>U.S. Census ACS 5-year estimates, 2019–2023 (tract-level)</li>
            <li>NTD operating reports — MARTA, CobbLinc, Ride Gwinnett, Xpress (the ATL)</li>
            <li>GTFS feeds from each operator (April 2026 snapshot)</li>
            <li>Operator-published Title VI programs and service standards (where available)</li>
          </ul>
        </div>
        <div className="footer__col">
          <div className="footer__title">Methodology, briefly</div>
          <p>
            Service frequency is measured as average peak-hour headway weighted by population
            served within ½ mile. Accessibility is calculated against MARTA's published service
            standards and FTA's ADA paratransit benchmarks. Demographic profiles are derived
            from ACS tract-level estimates; quartiles assigned region-wide.
          </p>
          <p className="footer__framework">Analytical framework draws on FTA Title VI Circular 4702.1B and FTA ADA paratransit standards.</p>
          <p className="footer__placeholder">Full methodology &mdash; coming with v1 data release</p>
        </div>
        <div className="footer__col footer__col--note">
          <div className="footer__title">Disclaimer</div>
          <p>
            This is an independent analysis prepared for educational and public-interest
            purposes. It is <em>not</em> affiliated with, endorsed by, or representative of
            any transit agency or government entity. Figures presented here are analytical
            estimates, not official agency data, and should not be cited as such.
          </p>
        </div>
      </div>
      <div className="footer__legal">
        <span>© 2026 Gene Roth</span>
        <span>·</span>
        <span>Code & analysis released under <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC-BY-NC 4.0</a></span>
        <span>·</span>
        <a href="#feedback">Send feedback or corrections</a>
      </div>
    </footer>
  );
}

window.App = App;
