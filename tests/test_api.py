import unittest

from repo_scout.api import (
    GitHubAPIError,
    popularity_score,
    score_user,
    validate_repository,
)


class ScoringTests(unittest.TestCase):
    def test_exact_username_match_scores_highest(self):
        exact = score_user("chrono", {"login": "chrono", "followers": 2})
        partial = score_user("chrono", {"login": "chronoscout", "followers": 2})
        self.assertGreater(exact, partial)

    def test_popularity_score_uses_stars_forks_and_watchers(self):
        self.assertEqual(
            popularity_score({
                "stargazers_count": 10,
                "forks_count": 2,
                "watchers_count": 3,
            }),
            109,
        )


class ValidationTests(unittest.TestCase):
    def test_valid_repository_name(self):
        self.assertEqual(validate_repository("octocat/Hello-World"), ("octocat", "Hello-World"))

    def test_rejects_malformed_repository(self):
        for value in ("octocat", "octocat/repo/extra", "../repo", "owner/../secret"):
            with self.subTest(value=value):
                with self.assertRaises(GitHubAPIError):
                    validate_repository(value)


if __name__ == "__main__":
    unittest.main()
