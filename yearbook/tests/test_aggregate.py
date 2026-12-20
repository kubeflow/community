import unittest
from helpers import CONFIG, START, END, user, pr, review
from aggregate import aggregate, components, load_optout


def run(prs, issues=(), cohort=None, optout=()):
    return aggregate(prs, list(issues), CONFIG, START, END, cohort or {}, optout)


class TestAggregate(unittest.TestCase):
    def test_cross_year_dedup_and_newcomers(self):
        a, b, c, bot = map(user, ["alice", "bob", "carol", "helper[bot]"])
        n = pr("new", a, "2025-12-01T00:00:00Z", "2026-01-05T00:00:00Z", reviews=[
            review(b, "2025-12-02T00:00:00Z"), review(c, "2026-01-02T00:00:00Z"), review(c, "2026-01-03T00:00:00Z"),
            review(a, "2026-01-03T00:00:00Z"), review(bot, "2026-01-03T00:00:00Z")],
            comments=[{"actor": c, "date": "2026-01-04T00:00:00Z", "body": "/lgtm"}], additions=10, deletions=2)
        outside = pr("outside", b, "2026-12-20T00:00:00Z", "2026-12-22T00:00:00Z")
        r = run([n, outside], cohort={"bob": "2020-01-01", "carol": "2021-05-05"})
        people = {p["login"]: p for p in r["people"]}
        self.assertEqual(set(people), {"alice", "carol"})  # bob only reviewed before the year; bots/self excluded
        self.assertEqual(people["carol"]["stats"]["reviewed"], 1)
        self.assertEqual(people["carol"]["stats"]["newcomers"], 1)  # carol reviewed alice's first PR
        self.assertTrue(people["alice"]["newcomer"])
        self.assertFalse(people["carol"]["newcomer"])
        self.assertEqual(people["alice"]["first_reviewer"], "bob")
        self.assertEqual(people["alice"]["first"]["repo"], "kubeflow/trainer")
        self.assertEqual(r["community"]["merged"], 1)
        self.assertEqual(r["community"]["newcomers"], 1)
        self.assertEqual(people["alice"]["stats"]["additions"], 10)

    def test_cohort_decides_newcomer(self):
        a, b = user("alice"), user("bob")
        prs = [pr("1", a, "2026-02-01T00:00:00Z", "2026-02-02T00:00:00Z"), pr("2", b, "2026-02-01T00:00:00Z", "2026-02-02T00:00:00Z")]
        r = run(prs, cohort={"alice": "2024-06-01"})
        people = {p["login"]: p for p in r["people"]}
        self.assertFalse(people["alice"]["newcomer"])
        self.assertIsNone(people["alice"]["first"])
        self.assertTrue(people["bob"]["newcomer"])
        # Case-insensitive, and a cohort date inside the year does not count as "before".
        r = run(prs, cohort={"ALICE".lower(): "2026-01-15"})
        self.assertTrue({p["login"]: p for p in r["people"]}["alice"]["newcomer"])

    def test_optout_and_bots_excluded_everywhere(self):
        a, b, c, bot = user("alice"), user("bob"), user("carol"), user("google-oss-prow")
        p = pr("1", a, START, "2026-02-01T00:00:00Z", reviews=[review(b, "2026-02-02T00:00:00Z"), review(c, "2026-02-03T00:00:00Z"),
                                                              review(bot, "2026-02-03T00:00:00Z")])
        r = run([p], optout={"Bob"})
        self.assertEqual({x["login"] for x in r["people"]}, {"alice", "carol"})
        alice = next(x for x in r["people"] if x["login"] == "alice")
        self.assertEqual([x["login"] for x in alice["collaborators"]], ["carol"])
        self.assertFalse(any(x["login"] == "bob" for board in r["boards"].values() for x in board))
        self.assertEqual(r["community"]["reviewed"], 1)
        # An opted-out author disappears too, and earns reviewers no newcomer credit.
        r = run([p], optout={"alice"})
        self.assertEqual({x["login"] for x in r["people"]}, {"bob", "carol"})
        self.assertEqual(r["people"][0]["stats"]["newcomers"], 0)

    def test_bot_patterns(self):
        from aggregate import is_bot
        for b in ("dependabot[bot]", "google-oss-prow", "Kubeflow-Bot", "github-actions"):
            self.assertTrue(is_bot(b, CONFIG["bots"]), b)
        for h in ("bob", "robot", "carol", "abbot"):  # ends in b/o/t: must not match a "[bot]" character class
            self.assertFalse(is_bot(h, CONFIG["bots"]), h)

    def test_cancel_and_pending_not_counted(self):
        a, b = user("alice"), user("bob")
        p = pr("x", a, "2026-01-01T00:00:00Z", None, reviews=[review(b, "2026-01-02T00:00:00Z", "PENDING")],
               comments=[{"actor": b, "date": "2026-01-03T00:00:00Z", "body": "/approve cancel"}])
        r = run([p])
        self.assertEqual(len(r["people"]), 1)
        self.assertEqual(r["community"]["reviewed"], 0)

    def test_ties_and_top20(self):
        r = run([pr(str(i), user("user" + str(i)), START, "2026-02-01T00:00:00Z") for i in range(30)])
        self.assertEqual(len(r["boards"]["merged"]), 20)
        self.assertTrue(all(x["rank"] == 1 for x in r["boards"]["merged"]))
        self.assertEqual(r["people"][0]["ranks"]["merged"]["top_percent"], 100)

    def test_issue_only(self):
        r = run([], [{"key": "i", "author": user("reporter"), "created": START, "labels": ["kind/bug"]}])
        self.assertEqual(r["people"][0]["stats"]["issues"], 1)
        self.assertEqual(r["people"][0]["stats"]["bug_reports"], 1)
        self.assertFalse(r["people"][0]["newcomer"])


class TestComponents(unittest.TestCase):
    def areas(self, repo, *files):
        return components({"repo": repo, "files": list(files)}, CONFIG)

    def test_repo_default_and_path_areas(self):
        self.assertEqual(self.areas("kubeflow/trainer", "pkg/controller/foo.go"), ["Trainer"])
        self.assertEqual(self.areas("kubeflow/trainer", "pkg/controller/foo.go", "docs/x.md", "pkg/a_test.go"), ["Docs", "Tests", "Trainer"])
        self.assertEqual(self.areas("kubeflow/trainer", "docs/x.md"), ["Docs"])  # purely peripheral: no default area
        self.assertEqual(self.areas("kubeflow/community-distribution", "apps/pipeline/upstream/base/kustomization.yaml"),
                         ["Manifests", "Pipelines"])
        self.assertEqual(self.areas("kubeflow/arena", ".github/workflows/ci.yaml"), ["Infra/CI"])
        self.assertEqual(self.areas("kubeflow/kubeflow", "components/notebook-controller/main.go"), ["Notebooks"])
        self.assertEqual(self.areas("kubeflow/kubeflow", "README.rst"), ["Other contributions"])
        self.assertEqual(self.areas("kubeflow/hub", "clients/python/src/model_registry/x.py"), ["Model Registry"])
        self.assertEqual(self.areas("kubeflow/sdk", "kubeflow/trainer/api.py"), ["SDK", "Trainer"])
        self.assertEqual(self.areas("kubeflow/spark-operator", "charts/spark-operator-chart/values.yaml"), ["Manifests", "Spark Operator"])

    def test_new_org_repos(self):
        self.assertEqual(self.areas("kubeflow/katib", "pkg/controller/x.go"), ["Katib"])
        self.assertEqual(self.areas("kubeflow/testing", "py/x.py"), ["Tests"])
        self.assertEqual(self.areas("kubeflow/.project", "OWNERS"), ["Community"])

    def test_exclusive_repos(self):
        self.assertEqual(self.areas("kubeflow/mcp-server", "src/server.py"), ["Agents & Integrations"])
        self.assertEqual(self.areas("kubeflow/blog", "x.md"), ["Docs"])
        self.assertEqual(self.areas("kubeflow/website", "content/en/docs/x.md", "layouts/a.html"), ["Docs"])
        self.assertEqual(self.areas("kubeflow/community", "OWNERS"), ["Community"])

    def test_all_areas_defined(self):
        self.assertEqual(set(CONFIG["components"]) | set(CONFIG["repo_areas"].values()) | set(CONFIG["repo_exclusive"].values()),
                         {"Pipelines", "Trainer", "Katib", "Notebooks", "Model Registry", "Spark Operator", "Manifests",
                          "SDK", "Docs", "Infra/CI", "Community", "Tests", "Dashboard", "Agents & Integrations"})


class TestOptoutFile(unittest.TestCase):
    def test_parse(self):
        import tempfile, os
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("# comment\n\n@Alice\nbob  # trailing\n")
        self.assertEqual(load_optout(f.name), {"alice", "bob"})
        os.unlink(f.name)
        self.assertEqual(load_optout("/nonexistent/optout.txt"), set())


if __name__ == "__main__":
    unittest.main()
