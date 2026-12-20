import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "collector"))
CONFIG = json.loads((ROOT / "collector" / "config.json").read_text())
START, END = "2026-01-01T00:00:00Z", "2026-12-17T00:00:00Z"


def user(n, kind="User"):
    return {"id": n, "login": n, "name": n.title(), "kind": kind, "avatar": None}


def pr(key, a, created, merged, repo="kubeflow/trainer", files=("pkg/controller/trainjob.go",), **kw):
    return dict(key=key, repo=repo, title="Feature " + key, url="https://github.com/" + repo + "/pull/1",
                author=a, created=created, merged=merged, files=list(files), **kw)


def review(a, date, state="APPROVED"):
    return {"actor": a, "date": date, "state": state}
