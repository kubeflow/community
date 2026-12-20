import unittest
from pathlib import Path
from collector.social_meta import public_base_url, stamp_social_meta

SITE = Path(__file__).resolve().parents[1] / "site"


class SocialMetaTests(unittest.TestCase):
    def test_pages_urls(self):
        self.assertEqual(public_base_url("Kubeflow/community"), "https://kubeflow.github.io/community/")
        self.assertEqual(public_base_url("kubeflow/kubeflow.github.io"), "https://kubeflow.github.io/")
        self.assertEqual(public_base_url("kubeflow/community", "https://yearbook.example.com"), "https://yearbook.example.com/")

    def test_deployed_metadata(self):
        result = stamp_social_meta((SITE / "index.html").read_text(encoding="utf-8"), "kubeflow/community")
        image = "https://kubeflow.github.io/community/assets/yearbook-social.png"
        self.assertIn(f'property="og:image" content="{image}"', result)
        self.assertIn(f'name="twitter:image" content="{image}"', result)
        self.assertNotIn("__YEARBOOK_BASE_URL__", result)
        self.assertTrue((SITE / "assets/yearbook-social.png").is_file())


if __name__ == "__main__":
    unittest.main()
