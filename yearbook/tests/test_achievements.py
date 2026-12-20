import unittest
from helpers import CONFIG
from achievements import award, catalog
from aggregate import bug_labelled


class AchievementTests(unittest.TestCase):
    def row(self, **updates):
        s = dict(merged=0, reviewed=0, weeks=1, newcomers=0, bug_reports=0, bug_fixes=0, architecture_prs=0, architecture_areas=0)
        s.update(updates)
        return dict(newcomer=False, stats=s, ranks={}, components=[])

    def test_all_rules(self):
        r = self.row(merged=6, reviewed=15, weeks=31, newcomers=3, bug_reports=1, architecture_prs=5, architecture_areas=2)
        r.update(newcomer=True, ranks={"merged": {"population": 30, "top_percent": 4}, "reviewed": {"population": 15, "top_percent": 8}},
                 components=[{"name": n, "count": 2} for n in ["Docs", "Trainer", "Pipelines"]])
        self.assertEqual(set(award(r)), {x["name"] for x in catalog()} - {"Silent Hero", "Open Source Explorer"})

    def test_silent_and_fallback(self):
        self.assertEqual(award(self.row(reviewed=5, merged=2)), ["Silent Hero"])
        self.assertEqual(award(self.row()), ["Open Source Explorer"])

    def test_ranks_require_population(self):
        r = self.row(reviewed=10, weeks=20)
        r["ranks"] = {"reviewed": {"population": 9, "top_percent": 1}}
        self.assertNotIn("Review Champion", award(r))
        self.assertNotIn("Pillar of Kubeflow", award(r))

    def test_bug_label_matching(self):
        self.assertTrue(bug_labelled({"labels": ["kind/bug"]}))
        self.assertFalse(bug_labelled({"labels": ["debug", "buggy", "kind/feature"]}))

    def test_bridge_excludes_other(self):
        r = self.row()
        r["components"] = [{"name": k, "count": 2} for k in ["Other contributions", "Trainer", "Docs"]]
        self.assertNotIn("Bridge Builder", award(r))

    def test_core_areas_are_real_areas(self):
        known = set(CONFIG["components"]) | set(CONFIG["repo_areas"].values())
        self.assertLessEqual(set(CONFIG["core_areas"]), known)


if __name__ == "__main__":
    unittest.main()
