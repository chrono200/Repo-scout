import unittest

from repo_scout.api import (
    GitHubAPIError,
    GitHubClient,
    popularity_score,
    score_user,
    validate_repository,
)


class FakeGitHubClient(GitHubClient):
    def __init__(self):
        super().__init__(token="")
        self.calls = []

    def get(self, path, params=None):
        self.calls.append((path, params))
        return {
            "items": [
                {"login": "chrono-helper", "type": "User"},
                {"login": "chrono", "type": "User"},
                {"login": "other", "type": "User"},
            ]
        }


class ScoringTests(unittest.TestCase):
    def test_exact_username_match_scores_highest(self):
        exact = score_user("chrono", {"login": "chrono"})
        partial = score_user("chrono", {"login": "chronoscout"})
        unrelated = score_user("chrono", {"login": "someone"})
        self.assertGreater(exact, partial)
        self.assertGreater(partial, unrelated)

    def test_popularity_score_uses_stars_forks_and_watchers(self):
        self.assertEqual(
            popularity_score({
                "stargazers_count": 10,
                "forks_count": 2,
                "watchers_count": 3,
            }),
            109,
        )

    def test_user_search_uses_one_api_request_and_ranks_locally(self):
        client = FakeGitHubClient()
        results = client.search_users("chrono")
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(results[0]["login"], "chrono")


class ValidationTests(unittest.TestCase):
    def test_valid_repository_name(self):
        self.assertEqual(
            validate_repository("octocat/Hello-World"),
            ("octocat", "Hello-World"),
        )

    def test_rejects_malformed_repository(self):
        for value in ("octocat", "octocat/repo/extra", "../repo", "owner/../secret"):
            with self.subTest(value=value):
                with self.assertRaises(GitHubAPIError):
                    validate_repository(value)

    def test_rejects_invalid_result_limits(self):
        client = FakeGitHubClient()
        for limit in (0, 101, "invalid"):
            with self.subTest(limit=limit):
                with self.assertRaises(GitHubAPIError):
                    client.search_users("chrono", limit)


if __name__ == "__main__":
    unittest.main()
