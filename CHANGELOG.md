# Changelog

All notable methodological and data changes to the Metro Atlanta Transit Equity & Access Tracker.

## [v1.0.0] — 2026-04-29

Initial public release.

### Methodology refinements (April 2026 review)

- Upgraded U.S. Census ACS vintage from 2019-2023 to 2020-2024.
- Revised LEP definition to the FTA Title VI standard ("speaks English less than very well") — 24 source variables from B16005 across native + foreign-born populations, replacing the prior 16-variable narrower definition.
- Replaced sliver-based spatial access with a 25% polygon area-overlap threshold for fixed-guideway and bus access. Sensitivity fields at 10% and 50% retained in source data.
- Aligned tract-level headway eligibility with the same route-footprint overlap rule, ensuring spatial consistency between access definitions and headway aggregation.
- Documented the direction_id=0 caveat on headway computation; direction-specific computation deferred to v2.

### Data sources

- U.S. Census Bureau, ACS 5-year estimates 2020-2024
- FTA National Transit Database, FY2015-FY2024
- MARTA monthly KPIs, current-month snapshots (33 indicators)
- GTFS feeds (April 2026 snapshots) — MARTA, CobbLinc, Ride Gwinnett, Xpress

### Known limitations

See `src/methodology.md` "Known limitations" section.
