import unittest
from datetime import datetime, timedelta, timezone
from collector.publish_window import publication_window as w

UTC = timezone.utc


class PublicationWindowTests(unittest.TestCase):
    def test_schedule_only_in_december(self):
        self.assertEqual(w(datetime(2026, 12, 7, 12, tzinfo=UTC), "schedule"), {"publish": "true", "year": "2026"})
        d = datetime(2028, 1, 1, tzinfo=UTC)
        while d.month != 12:
            self.assertEqual(w(d, "schedule"), {"publish": "false"})
            d += timedelta(days=1)

    def test_schedule_uses_utc(self):
        est = timezone(timedelta(hours=-5))
        self.assertEqual(w(datetime(2026, 12, 31, 18, 59, tzinfo=est), "schedule")["year"], "2026")
        self.assertEqual(w(datetime(2026, 11, 30, 19, 0, tzinfo=est), "schedule")["year"], "2026")  # already Dec 1 UTC
        self.assertEqual(w(datetime(2026, 12, 31, 19, 0, tzinfo=est), "schedule"), {"publish": "false"})  # already Jan 1 UTC

    def test_dispatch_needs_explicit_year_any_month(self):
        now = datetime(2026, 5, 3, tzinfo=UTC)
        self.assertEqual(w(now, "workflow_dispatch", "2025"), {"publish": "true", "year": "2025"})
        self.assertEqual(w(now, "workflow_dispatch", "2026"), {"publish": "true", "year": "2026"})
        for bad in ("", " ", "abc", "2027", "2010"):
            with self.assertRaises(ValueError):
                w(now, "workflow_dispatch", bad)

    def test_other_events_never_publish(self):
        for ev in ("push", "pull_request"):
            self.assertEqual(w(datetime(2026, 12, 7, tzinfo=UTC), ev, "2026"), {"publish": "false"})


if __name__ == "__main__":
    unittest.main()
