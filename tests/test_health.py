import unittest
from datetime import datetime, timezone

from repo_scout.health import build_health_report


class RepositoryHealthTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 3, tzinfo=timezone.utc)

    def test_complete_recent_repository_scores_well(self):
        report = build_health_report({
            "full_name": "chrono200/example",
            "pushed_at": "2026-11-20T12:00:00Z",
            "description": "A useful project",
            "topics": ["python", "github"],
            "license": {"key": "mit"},
            "homepage": "https://example.com",
            "stargazers_count": 100,
            "forks_count": 20,
            "default_branch": "main",
        }, self.now)
        self.assertGreaterEqual(report["overall_score"], 75)
        self.assertEqual(report["scores"]["maintenance_activity"], 100)
        self.assertTrue(report["signals"]["has_license"])

    def test_archived_repository_has_zero_activity_score(self):
        report = build_health_report({
            "full_name": "owner/archived",
            "pushed_at": "2026-11-20T00:00:00Z",
            "archived": True,
        }, self.now)
        self.assertEqual(report["scores"]["maintenance_activity"], 0)
        self.assertTrue(report["signals"]["archived"])
        self.assertTrue(any("archived" in item["message"].lower() for item in report["findings"]))

    def test_missing_metadata_is_reported_without_crashing(self):
        report = build_health_report({"full_name": "owner/minimal"}, self.now)
        self.assertEqual(report["scores"]["project_profile"], 0)
        self.assertIsNone(report["signals"]["days_since_last_push"])
        self.assertGreaterEqual(len(report["findings"]), 3)

    def test_old_push_lowers_activity_score(self):
        report = build_health_report({
            "pushed_at": "2025-01-01T00:00:00Z",
            "stargazers_count": 0,
            "forks_count": 0,
        }, self.now)
        self.assertEqual(report["scores"]["maintenance_activity"], 20)

    def test_methodology_disclaims_security_or_quality_assessment(self):
        report = build_health_report({}, self.now)
        self.assertIn("not a code review", report["methodology"])


if __name__ == "__main__":
    unittest.main()
