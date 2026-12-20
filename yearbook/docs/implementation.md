# Implementation notes: differences from the KServe Yearbook

| Area | KServe | Here | Why |
|---|---|---|---|
| Brand | KServe copy, logo, teal palette, serif/paper hero | Kubeflow copy from kubeflow.org (tagline, mission, four principles, CNCF graduated), CNCF-artwork logo top-left, Kubeflow blues, sans headlines, project-stack hero, "Pillar of Kubeflow", `#KubeflowWrapped` | Logo still needs LF trademark approval before publishing |
| Scope | 3 repos | 26 repos in `collector/config.json`: every non-archived, non-fork repo in the kubeflow org on 2026-12-20 | Verified non-archived 2026-12-20 |
| Areas | KServe-specific regexes | 14 Kubeflow areas (incl. Dashboard and Agents & Integrations). Per file: regex hits, else the repo's default area (`repo_areas`); purely peripheral hits (Docs/Tests/Infra/Community) don't add it. `repo_exclusive` maps website→Docs, community→Community | Component repos have generic paths (`pkg/controller`) |
| Scale | Paged every historical PR per repo to find first merges | Date-windowed GraphQL search (`updated:` in the year; plus `created:`/`merged:` for past years). Windows halve until under GitHub's 1000-hit search cap. PR details come in the same query. Retry/backoff on rate limits, secondary limits and 5xx (`collector/ghapi.py`) | Kubeflow repos have tens of thousands of PRs |
| Newcomers | Derived from all historical PRs | `data/cohort.json` (login → first merged date before the year), built by `backfill_cohort.py`; git-ignored so real logins are never committed (CI rebuilds it before collecting). The collector fails if it is empty or older than the year | Avoids history paging every run |
| Opt-out/bots | Bot suffix check | `data/optout.txt` + configurable `bots` globs, applied to every actor (people, boards, cards, collaborators, newcomer credit, history) | Privacy; Prow bots (`google-oss-prow`) |
| Releases | Release credits via bare clones per repo; "Release Champion" | Removed | 11 clones in CI is heavy; not needed for the core story |
| Master Architect | KServe core areas | `core_areas` in config | Configurable |
| Schedule | Daily in December, daily cache, heartbeat branch | Weekly in December; manual dispatch needs explicit `year` (any year 2017..now); no cache, no heartbeat branch | Less noise, no write token |
| History | GitHub Releases archive | `yearbook/data/history/YYYY.json`, committed by a maintainer from the run's artifact | No `contents: write` anywhere |
| Workflow | tag-pinned SHAs, write perms in archive/heartbeat | `permissions: {}` at top; `contents: read` for test/build; `pages: write` + `id-token: write` only on deploy; SHAs verified with `git ls-remote` | Least privilege |

## Known limitations

- Past-year editions (dispatch with an older year) miss reviews on PRs last touched after year end.
- Newcomer = first merged PR in the configured repos (login match; renamed accounts look new).
- Search `updated:` windows are queried at slightly different times; a PR updated mid-run can be missed or seen twice (deduped by id).
- Only the first 100 files / 50 reviews / 50 comments come in the search query; more are fetched by `remaining()` follow-up queries.
- Release credits were dropped (see above).
- Real-data collection has not been run yet (no token was available when this was built).
