# Deployment

**This project does not deploy from git. Do not connect this repository to
Netlify continuous deployment.**

## The one thing to remember

A green build on this project means nothing. `observable build` succeeds whether
or not the data loaders returned data. **Always check payload sizes before
publishing** — see the check at the end of "How to deploy".

## Why CI does not work here

`npm run build` runs `observable build`, which executes seven Python data
loaders in `src/data/`. Those loaders need things a clean CI environment does
not have:

| Requirement | Detail |
|---|---|
| Python packages | `requirements.txt` — pandas, geopandas, shapely, pygris, requests, beautifulsoup4. `npm run build` does not install these. |
| `CENSUS_API_KEY` | Read from the environment by `acs_demographics.json.py` and `tracts_geo.json.py`. |
| `src/data/cache/` | 46 MB of cached Census, GTFS, NTD and MARTA responses. **Gitignored**, so CI starts cold. |
| Upstream availability | The build scrapes **33 live external KPI endpoints**. A 2026-08-21 log showed `[marta_kpis] scraping 19/33` against itsmarta.com. Every build hammers sites that can rate-limit, change their markup, or simply be down. |

## What happened on 2026-08-21

The repository was linked to Netlify and deployed. **The build went green and
published.** The pages rendered, the layout was correct, and byte sizes were
within a few percent of a good build — but `acs_demographics.json` came out at
**702 bytes instead of 456,639**, containing:

    "tract_count": 0,
    "tracts": []

The Census loader ran without an API key, caught its own failure, and emitted a
well-formed stub with correct metadata and zero data. Every Title VI and LEP
figure on this dashboard derives from those tracts, so the site published an
equity analysis computed over an empty population — while displaying a
methodology section describing 24 Census variables it did not have.

The other loaders mostly survived (`gtfs_service` 852K vs 965K, `marta_kpis`
19.4K vs 20K) because they hit public endpoints needing no key. It was not a
uniform failure, which is part of why it looked fine.

**The empty dashboard was live for roughly six minutes** before being rolled
back to the previous deploy.

To be accurate about how it was caught: it was not caught by staging or by
review before publishing. It was published, and then found by re-examining a
build that had already been approved. The lesson is not "check carefully before
clicking" — it is that on this project a successful build carries no information
about whether the data is real.

## How to deploy

    npm install
    pip install -r requirements.txt      # first time only
    npm run build                        # loaders use the warm src/data/cache/
    # CHECK BEFORE PUBLISHING:
    ls -l dist/_file/data/acs_demographics.*.json     # must be ~450 KB
    netlify deploy --prod --dir=dist

If `acs_demographics` is under a kilobyte, the Census loader failed. Do not
deploy. Known-good reference: `acs_demographics.00f7d211.json`, 456,639 bytes.

## Rolling back

Netlify **Deploys** → pick the last good deploy → **Publish deploy**.

Note that the deploys list files a deploy under its **start** time while the
project overview shows its **publish** time — the same deploy appeared as 10:51
in one place and 10:52 in the other. Under time pressure that ambiguity is
exactly how the wrong deploy gets published. Identify the target by whether it
cites a git commit, not by timestamp: CLI deploys show no commit reference.

Verify a rollback by both directions at once — the good hash must serve and the
bad hash must 404:

    curl -sI .../_file/data/acs_demographics.00f7d211.json   # expect 200
    curl -sI .../_file/data/<bad-hash>.json                  # expect 404

## If CI is ever wanted

All five, together:

1. Build command `pip install -r requirements.txt && npm run build`
2. `CENSUS_API_KEY` in the site's environment variables
3. A decision on the 46 MB cache — commit it, or accept every build
   re-downloading from five sources
4. A tolerance strategy for the 33 scraped upstream endpoints, at least one of
   which parses HTML that will change
5. **A post-build gate that fails the deploy when any loader emits an empty
   dataset** — without this, items 1 through 4 still produce silent bad data

Until all five exist, CLI deploys are the correct choice.
