"""Fictional demo fixture only: labelled DEMO, written to the gitignored site/data. Never used by the workflow."""
import json, sys
from pathlib import Path
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "collector"))
from achievements import award, catalog

year = datetime.now(timezone.utc).year
REPOS = ["kubeflow/pipelines", "kubeflow/trainer", "kubeflow/katib", "kubeflow/community-distribution", "kubeflow/notebooks",
         "kubeflow/hub", "kubeflow/spark-operator", "kubeflow/sdk", "kubeflow/website", "kubeflow/community", "kubeflow/kubeflow"]


def profile(login, name, new, merged, reviewed, weeks, collab, areas, ranked=False, first=None):
    p = dict(id="demo-" + login, login=login, name=name, avatar=None, newcomer=new,
             stats=dict(merged=merged, opened=merged + 1, reviewed=reviewed, approved=reviewed // 2, issues=1, weeks=weeks, collaborators=collab,
                        newcomers=4 if ranked else 0, additions=0, deletions=0, bug_reports=1 if new else 0, bug_fixes=0,
                        architecture_prs=40 if ranked else 0, architecture_areas=3 if ranked else 0),
             ranks={"merged": {"rank": 4, "population": 210, "top_percent": 2}, "reviewed": {"rank": 3, "population": 150, "top_percent": 2}} if ranked else {},
             components=[{"name": a, "count": c} for a, c in areas],
             collaborators=[{"login": v, "count": c} for v, c in [("sample-reviewer", 3), ("demo-maintainer", 2), ("new-contributor", 1)] if v != login][:2],
             first=first, first_reviewer="sample-reviewer" if new else None, earliest_activity=f"{year}-01-10T00:00:00Z")
    p["badges"] = award(p)
    return p


people = [
    profile("new-contributor", "Alex Morgan", True, 3, 1, 7, 5, [("Docs", 2), ("Tests", 1)],
            first={"date": f"{year}-04-12T00:00:00Z", "title": "docs: add a KFP v2 quickstart and a regression test for the pipeline compiler examples",
                   "url": "https://github.com/kubeflow/pipelines", "repo": "kubeflow/pipelines"}),
    profile("demo-maintainer", "Taylor Chen-Wojciechowski", False, 86, 312, 43, 65,
            [("Trainer", 128), ("Pipelines", 64), ("Model Registry", 41), ("Notebooks", 22)], ranked=True),
    profile("sample-reviewer", "Sam Rivera", False, 2, 8, 12, 9, [("Docs", 2), ("Infra/CI", 5)]),
]


def board(m):
    return [{"login": p["login"], "name": p["name"], "avatar": None, "count": p["stats"][m], "rank": i + 1}
            for i, p in enumerate(sorted(people, key=lambda p: -p["stats"][m]))]


meta = {"schema": 1, "year": year, "from": f"{year}-01-01T00:00:00Z", "as_of": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repositories": REPOS, "demo": True}
edition = {"meta": meta, "achievement_rules": catalog(),
           "community": {"contributors": len(people), "newcomers": 1, "merged": 91, "reviewed": 321, "opened": 95, "issues_opened": 3,
                         "review_definition": "Demo only.", "newcomer_definition": "Demo only."},
           "people": people, "boards": {"merged": board("merged"), "reviewed": board("reviewed")}}
past = {"meta": dict(meta, year=year - 1, as_of=f"{year-1}-12-28T12:00:00Z"), "community": dict(edition["community"], contributors=180, newcomers=42),
        "boards": edition["boards"], "newcomers": [{"id": "demo-x", "login": "last-years-newcomer", "name": "Jordan Lee", "avatar": None, "first": None}]}
out = ROOT / "site/data"
(out / "history").mkdir(parents=True, exist_ok=True)
(out / "edition.json").write_text(json.dumps(edition))
(out / "history" / f"{year-1}.json").write_text(json.dumps(past))
(out / "history" / "index.json").write_text(json.dumps([str(year - 1)]))
print("Demo edition written to", out, "- fictional data, labelled DEMO")
