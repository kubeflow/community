#!/usr/bin/env python3
"""One-off: build data/cohort.json = login -> date of first merged PR before --before.

Run once (and again each January for the new year's edition). It pages merged PRs with
date-windowed search and keeps only author + merge date. The yearly collector never does this.
Bots and opted-out logins are left out.
"""
import argparse, json, sys, time
from datetime import datetime, timezone
from pathlib import Path
from aggregate import is_bot, load_optout
from ghapi import GitHub, search_nodes

ROOT = Path(__file__).resolve().parents[1]
SELECTION = "... on PullRequest { mergedAt author { login __typename } }"
EARLIEST = "2017-01-01T00:00:00Z"


def build(api, config, before, optout):
    end = datetime.strptime(before, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() - 1
    end = datetime.fromtimestamp(end, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    first, bots, out = {}, config.get("bots", []), {x.lower() for x in optout}
    for repo in config["repositories"]:
        t0, n = time.time(), 0
        for pr in search_nodes(api, f"repo:{repo} is:pr is:merged", "merged", EARLIEST, end, SELECTION, size=100):
            n += 1
            a = pr["author"]
            if not a or a["__typename"] != "User" or is_bot(a["login"], bots) or a["login"].lower() in out:
                continue
            login, d = a["login"].lower(), pr["mergedAt"][:10]
            if login not in first or d < first[login]:
                first[login] = d
        print(f"{repo}: {n} merged PRs, {time.time()-t0:.0f}s", flush=True)
    return {"schema": 1, "before": before, "repositories": config["repositories"],
            "logins": dict(sorted(first.items()))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--before", default=f"{datetime.now(timezone.utc).year}-01-01", help="YYYY-MM-DD, exclusive")
    p.add_argument("--out", type=Path, default=ROOT / "data/cohort.json")
    p.add_argument("--optout", type=Path, default=ROOT / "data/optout.txt")
    p.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    a = p.parse_args()
    cohort = build(GitHub(), json.loads(a.config.read_text()), a.before, load_optout(a.optout))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(cohort, indent=0, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(cohort['logins'])} logins with a merged PR before {a.before} -> {a.out}")


if __name__ == "__main__":
    main()
