#!/usr/bin/env python3
"""Collect current-year public GitHub activity and write the edition + a minimal history file.

Only activity inside the year is fetched (date-windowed search). Who counts as a newcomer comes
from data/cohort.json, produced once by backfill_cohort.py, so no historical PR paging happens here.
"""
import argparse, json, sys, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from aggregate import aggregate, load_optout
from ghapi import GitHub, actor, ACTOR, PAGE, search_nodes

ROOT = Path(__file__).resolve().parents[1]
REVIEW = f"author {{ {ACTOR} }} submittedAt state"
COMMENT = f"author {{ {ACTOR} }} createdAt body"
FIELDS = {"reviews": REVIEW, "comments": COMMENT, "files": "path", "labels": "name"}
PR_SELECTION = f"""... on PullRequest {{ id number title url createdAt mergedAt additions deletions
  author {{ {ACTOR} }}
  labels(first:20) {{ nodes {{ name }} {PAGE} }}
  files(first:100) {{ nodes {{ path }} {PAGE} }}
  reviews(first:50) {{ nodes {{ {REVIEW} }} {PAGE} }}
  comments(first:50) {{ nodes {{ {COMMENT} }} {PAGE} }} }}"""
ISSUE_SELECTION = f"""... on Issue {{ id number createdAt author {{ {ACTOR} }}
  labels(first:20) {{ nodes {{ name }} {PAGE} }} }}"""


def remaining(api, node_id, field, conn, node_type="PullRequest"):
    """Follow a nested connection past its first page."""
    nodes = list(conn["nodes"])
    while conn["pageInfo"]["hasNextPage"]:
        q = f"""query($id:ID!,$cursor:String) {{ node(id:$id) {{ ... on {node_type} {{
          {field}(first:100,after:$cursor) {{ nodes {{ {FIELDS[field]} }} {PAGE} }} }} }} }}"""
        conn = api.query(q, {"id": node_id, "cursor": conn["pageInfo"]["endCursor"]})["node"][field]
        nodes.extend(conn["nodes"])
    return nodes


def to_pr(api, repo, n):
    r = lambda f: remaining(api, n["id"], f, n[f])
    return dict(key=f"{repo}#{n['number']}", repo=repo, title=n["title"], url=n["url"], author=actor(n["author"]),
                created=n["createdAt"], merged=n["mergedAt"], additions=n["additions"], deletions=n["deletions"],
                files=[x["path"] for x in r("files")], labels=[x["name"] for x in r("labels")],
                reviews=[{"actor": actor(e["author"]), "date": e["submittedAt"], "state": e["state"]} for e in r("reviews")],
                comments=[{"actor": actor(e["author"]), "date": e["createdAt"], "body": e["body"]} for e in r("comments")])


def fetch_repo(api, repo, start, end, is_current):
    """PRs with any in-year activity, plus in-year issues."""
    # `updated` covers created/merged/reviewed/commented this year. For a finished year, PRs that were
    # touched again afterwards fall out of `updated`, so also match on created and merged.
    qualifiers = ["updated"] if is_current else ["updated", "created", "merged"]
    prs, seen = [], set()
    for qualifier in qualifiers:
        for n in search_nodes(api, f"repo:{repo} is:pr", qualifier, start, end, PR_SELECTION, size=25):
            if n["id"] in seen or n["createdAt"] > end:
                continue
            seen.add(n["id"])
            prs.append(to_pr(api, repo, n))
    issues = [dict(key=f"{repo}#{n['number']}", created=n["createdAt"], author=actor(n["author"]),
                   labels=[x["name"] for x in remaining(api, n["id"], "labels", n["labels"], "Issue")])
              for n in search_nodes(api, f"repo:{repo} is:issue", "created", start, end, ISSUE_SELECTION)]
    return prs, issues


def load_cohort(path, start):
    if not Path(path).exists():
        raise SystemExit(f"{path} not found; run `make backfill` first (it is git-ignored, never committed).")
    c = json.loads(Path(path).read_text(encoding="utf-8"))
    if not c["logins"]:
        raise SystemExit(f"{path} is empty; run `make backfill`.")
    if c["before"] < start[:10]:
        raise SystemExit(f"{path} only covers merges before {c['before']}; rerun collector/backfill_cohort.py "
                         f"--before {start[:10]} or newcomers would be wrong.")
    return c


def collect(api, config, start, end, cohort, optout, is_current=True):
    prs, issues, report = [], [], []
    for repo in config["repositories"]:
        t0 = time.time()
        repo_prs, repo_issues = fetch_repo(api, repo, start, end, is_current)
        prs += repo_prs; issues += repo_issues
        report.append((repo, len(repo_prs), len(repo_issues), time.time() - t0))
        print(f"{repo}: {len(repo_prs)} PRs, {len(repo_issues)} issues, {report[-1][3]:.0f}s", flush=True)
    return aggregate(prs, issues, config, start, end, cohort["logins"], optout), report


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--year", type=int, default=datetime.now(timezone.utc).year)
    p.add_argument("--out", type=Path, default=ROOT / "site/data", help="edition.json goes here (gitignored by default)")
    p.add_argument("--history-dir", type=Path, default=ROOT / "build/history", help="YYYY.json goes here; use data/history to publish")
    p.add_argument("--cohort", type=Path, default=ROOT / "data/cohort.json")
    p.add_argument("--optout", type=Path, default=ROOT / "data/optout.txt")
    p.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    args = p.parse_args()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    if not 2017 <= args.year <= now.year:
        p.error(f"Year must be between 2017 and {now.year}")
    start = f"{args.year}-01-01T00:00:00Z"
    year_end = datetime(args.year + 1, 1, 1, tzinfo=timezone.utc) - timedelta(seconds=1)
    end = min(now, year_end).strftime("%Y-%m-%dT%H:%M:%SZ")
    config = json.loads(args.config.read_text())
    cohort = load_cohort(args.cohort, start)
    t0 = time.time()
    edition, report = collect(GitHub(), config, start, end, cohort, load_optout(args.optout), is_current=now <= year_end)
    if not edition["people"]:
        raise RuntimeError("No contributors collected; refusing to publish an empty edition")
    meta = {"schema": 1, "year": args.year, "from": start, "as_of": end, "repositories": config["repositories"], "demo": False}
    edition["meta"] = meta
    write_json(args.out / "edition.json", edition)
    history = {"meta": meta, "community": edition["community"], "boards": edition["boards"],
               "newcomers": [{k: r[k] for k in ("id", "login", "name", "avatar", "first")} for r in edition["people"] if r["newcomer"]]}
    write_json(args.history_dir / f"{args.year}.json", history)
    print(f"\n{len(edition['people'])} contributors, {edition['community']['newcomers']} newcomers; "
          f"{sum(r[1] for r in report)} PRs, {sum(r[2] for r in report)} issues; {time.time()-t0:.0f}s total")


if __name__ == "__main__":
    main()
