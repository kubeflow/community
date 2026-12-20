import io, json, unittest
from email.message import Message
from urllib.error import HTTPError
from helpers import CONFIG
from collect import remaining, to_pr, load_cohort
from ghapi import GitHub, actor, search_nodes
import backfill_cohort
import history
from pathlib import Path
import tempfile


class Fake:
    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def query(self, q, variables=None):
        self.calls.append(variables)
        return self.answers(variables) if callable(self.answers) else self.answers.pop(0)


def conn(nodes, nxt=None):
    return {"nodes": nodes, "pageInfo": {"hasNextPage": nxt is not None, "endCursor": nxt}}


def hit(i):
    return {"id": f"id{i}", "n": i}


class TestSearchWindows(unittest.TestCase):
    def test_splits_until_each_window_fits(self):
        # Fake server: 1500 hits in the first half of the range, 10 in the second.
        def answer(v):
            q = v["q"]
            a, b = q.split("updated:")[1].split("..")
            if a < "2026-07-01":
                return {"search": {"issueCount": 1500 if b >= "2026-12-31" else 20, "nodes": [hit(a + b)], "pageInfo": {"hasNextPage": False, "endCursor": None}}}
            return {"search": {"issueCount": 5, "nodes": [hit(a + b)], "pageInfo": {"hasNextPage": False, "endCursor": None}}}
        api = Fake(answer)
        out = list(search_nodes(api, "repo:x/y is:pr", "updated", "2026-01-01T00:00:00Z", "2026-12-31T23:59:59Z", "id"))
        self.assertGreaterEqual(len(out), 2)
        windows = sorted(c["q"].split("updated:")[1] for c in api.calls)
        self.assertTrue(all(c["n"] == 50 for c in api.calls))
        self.assertEqual(windows[0].split("..")[0], "2026-01-01T00:00:00Z")

    def test_paginates_within_a_window(self):
        api = Fake([{"search": {"issueCount": 3, "nodes": [hit(1), hit(2)], "pageInfo": {"hasNextPage": True, "endCursor": "c1"}}},
                    {"search": {"issueCount": 3, "nodes": [hit(3)], "pageInfo": {"hasNextPage": False, "endCursor": None}}}])
        out = list(search_nodes(api, "repo:x/y", "created", "2026-01-01T00:00:00Z", "2026-02-01T00:00:00Z", "id"))
        self.assertEqual([h["n"] for h in out], [1, 2, 3])
        self.assertEqual(api.calls[1]["cursor"], "c1")


class TestRetry(unittest.TestCase):
    def test_backoff_on_rate_limit_then_success(self):
        sleeps, attempts = [], []

        class Resp(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *a): pass

        def opener(req, timeout):
            attempts.append(1)
            if len(attempts) == 1:
                h = Message(); h["Retry-After"] = "7"
                raise HTTPError(req.full_url, 403, "secondary rate limit", h, None)
            if len(attempts) == 2:
                return Resp(json.dumps({"errors": [{"type": "RATE_LIMITED", "message": "x"}]}).encode())
            return Resp(json.dumps({"data": {"ok": True}}).encode())
        api = GitHub("t", opener=opener, sleep=sleeps.append)
        self.assertEqual(api.query("query{}"), {"ok": True})
        self.assertEqual(sleeps, [7, 120])

    def test_non_retryable_raises(self):
        def opener(req, timeout):
            raise HTTPError(req.full_url, 401, "bad", Message(), None)
        with self.assertRaises(HTTPError):
            GitHub("t", opener=opener, sleep=lambda s: None).query("query{}")

    def test_token_required(self):
        import os
        old = {k: os.environ.pop(k, None) for k in ("GH_TOKEN", "GITHUB_TOKEN")}
        try:
            with self.assertRaises(RuntimeError):
                GitHub()
        finally:
            for k, v in old.items():
                if v: os.environ[k] = v


class TestNested(unittest.TestCase):
    def test_nested_pagination(self):
        a = Fake([{"node": {"files": conn([{"path": "b"}])}}])
        self.assertEqual(remaining(a, "pr1", "files", conn([{"path": "a"}], "next")), [{"path": "a"}, {"path": "b"}])
        self.assertEqual(a.calls[0]["id"], "pr1")

    def test_to_pr_shape(self):
        n = {"id": "p", "number": 5, "title": "t", "url": "u", "createdAt": "c", "mergedAt": None, "additions": 1, "deletions": 2,
             "author": {"login": "a", "id": "U1", "__typename": "User"}, "labels": conn([{"name": "kind/bug"}]),
             "files": conn([{"path": "x.go"}]), "reviews": conn([]), "comments": conn([])}
        p = to_pr(None, "kubeflow/trainer", n)
        self.assertEqual((p["key"], p["files"], p["labels"], p["author"]["id"]), ("kubeflow/trainer#5", ["x.go"], ["kind/bug"], "U1"))
        self.assertEqual(actor({"login": "changed", "id": "U123", "__typename": "User"})["id"], "U123")


class TestCohort(unittest.TestCase):
    def test_backfill_keeps_earliest_and_skips_bots_and_optout(self):
        def pr_(login, d, t="User"):
            return {"mergedAt": d + "T10:00:00Z", "author": {"login": login, "__typename": t}}
        nodes = [pr_("Alice", "2022-05-01"), pr_("alice", "2019-02-03"), pr_("google-oss-prow", "2019-01-01"),
                 pr_("hidden", "2020-01-01"), pr_("someapp", "2020-01-01", "Bot"), {"mergedAt": "2020-01-01T00:00:00Z", "author": None}]
        pages = lambda v: {"search": {"issueCount": 6, "nodes": nodes, "pageInfo": {"hasNextPage": False, "endCursor": None}}}
        cfg = {"repositories": ["kubeflow/katib"], "bots": CONFIG["bots"]}
        c = backfill_cohort.build(Fake(pages), cfg, "2026-01-01", {"Hidden"})
        self.assertEqual(c["logins"], {"alice": "2019-02-03"})
        self.assertEqual(c["before"], "2026-01-01")

    def test_collector_refuses_stale_or_empty_cohort(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "c.json"
            f.write_text(json.dumps({"before": "2025-01-01", "logins": {"a": "2020-01-01"}}))
            with self.assertRaises(SystemExit): load_cohort(f, "2026-01-01T00:00:00Z")
            f.write_text(json.dumps({"before": "2026-01-01", "logins": {}}))
            with self.assertRaises(SystemExit): load_cohort(f, "2026-01-01T00:00:00Z")
            f.write_text(json.dumps({"before": "2026-01-01", "logins": {"a": "2020-01-01"}}))
            self.assertEqual(load_cohort(f, "2026-01-01T00:00:00Z")["logins"], {"a": "2020-01-01"})
            # A newer cohort still works for a past edition.
            self.assertTrue(load_cohort(f, "2024-01-01T00:00:00Z"))

    def test_committed_cohort_is_wellformed(self):
        c = json.loads((Path(__file__).resolve().parents[1] / "data/cohort.json").read_text())
        self.assertTrue({"schema", "before", "repositories", "logins"} <= set(c))


class TestHistorySync(unittest.TestCase):
    def test_optout_filtered_and_index_written(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d, "src"), Path(d, "dst")
            src.mkdir()
            row = lambda l: {"login": l, "count": 1}
            (src / "2025.json").write_text(json.dumps({"meta": {"year": 2025}, "community": {}, "boards": {"merged": [row("a"), row("Gone")], "reviewed": []}, "newcomers": [row("gone")]}))
            (src / "notes.json").write_text("{}")
            self.assertEqual(history.sync(src, dst, {"gone"}), ["2025"])
            h = json.loads((dst / "2025.json").read_text())
            self.assertEqual([r["login"] for r in h["boards"]["merged"]], ["a"])
            self.assertEqual(h["newcomers"], [])
            self.assertEqual(json.loads((dst / "index.json").read_text()), ["2025"])


if __name__ == "__main__":
    unittest.main()
