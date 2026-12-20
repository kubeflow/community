# Kubeflow Community Yearbook

Every contribution counts. A static site where contributors look up their GitHub handle and get a personal poster (PNG, generated in the browser) with achievements and collaborators, plus community totals and top-20 boards.

Inspired by the [KServe Yearbook](https://github.com/kserve/yearbook), and adapted from its Apache-2.0 code (see [NOTICE](NOTICE)). Thank you to the KServe community for building it and sharing it. Independent community project; not an official CNCF or Kubeflow publication.

## Try it locally

Needs Python 3.10+ and Node.js. No dependencies.

```sh
make -C yearbook test
make -C yearbook demo      # fictional data, labelled DEMO
make -C yearbook preview   # http://localhost:8080
```

Open <http://localhost:8080/?user=new-contributor> (newcomer) or <http://localhost:8080/?user=demo-maintainer> (maintainer).

## Layout

| Path | What |
|---|---|
| `collector/config.json` | **Edit here**: repo list (every active org repo), area regexes, bot list |
| `collector/collect.py` | Yearly collector (current-year activity only) |
| `collector/backfill_cohort.py` | One-off: builds `data/cohort.json` |
| `data/cohort.json` | (git-ignored, generated) login → first merged-PR date before the year (newcomer detection) |
| `data/optout.txt` | Opt-out list |
| `data/history/YYYY.json` | Minimal per-year archive (cohort, top-20 boards, totals) |
| `site/` | Static site, no frontend deps |

## Collecting real data

Needs a GitHub token (`GH_TOKEN`) with public read access.

```sh
GH_TOKEN=... make -C yearbook backfill YEAR=2026   # writes data/cohort.json, which is git-ignored and never committed (CI rebuilds it)
GH_TOKEN=... make -C yearbook collect YEAR=2026    # writes site/data/ (gitignored) and build/history/2026.json
```

`collect` only queries activity inside the year; newcomers come from the cohort file. It refuses to run if the cohort is empty or older than the year.

## Publishing

`.github/workflows/yearbook.yml`: tests on changes under `yearbook/**`; collects and deploys **weekly (Mondays) in December**, or via manual **workflow_dispatch with an explicit `year`** for a one-off edition. Nothing is pushed back to the repo: the run uploads `history-YYYY` as an artifact, and a maintainer commits it to `data/history/`. Pages must be enabled by a repo admin (Settings → Pages → Source: GitHub Actions); it is not enabled by this change.

## Opting out

Add your GitHub login on its own line to `data/optout.txt` and open a PR (or ask a maintainer). Opted-out people are excluded from profiles, boards, cards, collaborator lists and newcomer credit, and are filtered out of archived history when the site is built. Bots are excluded via `bots` in `collector/config.json`.

## Logo and trademarks

The site, poster and link-preview image use the official Kubeflow logo from [CNCF artwork](https://github.com/cncf/artwork/tree/main/projects/kubeflow) (`site/assets/kubeflow-*.svg`), added for local review at the maintainers' request. **Before publishing, get Linux Foundation trademark approval** (or swap in a text wordmark: `poster.js` already falls back to one if the logo fails to load).

## Achievements

Public, deterministic rules live in `collector/achievements.py` and are shown on the site.

## Acknowledgements

Thank you to the **KServe community** and the authors of the [KServe Yearbook](https://github.com/kserve/yearbook). This project is inspired by their yearbook and started from their open-source code (Apache-2.0): the collector, the static site, the in-browser poster renderer, the sharing helpers, the deterministic achievement rules and the test setup. We are grateful they built it and shared it. See [NOTICE](NOTICE) for the license attribution and [docs/implementation.md](docs/implementation.md) for what we changed.
