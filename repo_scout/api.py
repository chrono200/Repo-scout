"""Small standard-library client for the GitHub REST API."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_ROOT = "https://api.github.com"
USER_AGENT = "Repo-Scout/2.0"


class GitHubAPIError(RuntimeError):
    """An API, validation, or network error suitable for CLI display."""


class GitHubClient:
    """GitHub REST API client with optional token authentication."""

    def __init__(self, token: str | None = None, timeout: float = 15.0) -> None:
        self.token = (token if token is not None else os.getenv("GITHUB_TOKEN", "")).strip()
        self.timeout = timeout

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any] | list[Any]:
        if not path.startswith("/") or path.startswith("//"):
            raise GitHubAPIError("Invalid API path.")
        url = API_ROOT + path
        if params:
            url += "?" + urllib.parse.urlencode(params)

        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            try:
                body = json.loads(exc.read().decode("utf-8"))
                message = body.get("message", str(exc))
            except (ValueError, UnicodeDecodeError):
                message = str(exc)

            if exc.code in (403, 429):
                if "rate limit" in str(message).lower() or exc.code == 429:
                    raise GitHubAPIError(
                        "GitHub API rate limit reached. Try again later or configure GITHUB_TOKEN."
                    ) from exc
                raise GitHubAPIError(f"GitHub denied the request: {message}") from exc
            if exc.code == 404:
                raise GitHubAPIError("GitHub resource not found.") from exc
            if exc.code == 422:
                raise GitHubAPIError(f"GitHub rejected the request: {message}") from exc
            raise GitHubAPIError(f"GitHub API error ({exc.code}): {message}") from exc
        except urllib.error.URLError as exc:
            raise GitHubAPIError(f"Network error: {exc.reason}") from exc
        except (TimeoutError, OSError) as exc:
            raise GitHubAPIError(f"Connection failed: {exc}") from exc
        except (ValueError, UnicodeDecodeError) as exc:
            raise GitHubAPIError("GitHub returned an invalid response.") from exc

        if not isinstance(payload, (dict, list)):
            raise GitHubAPIError("GitHub returned an unexpected response.")
        return payload

    def search_users(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        data = self.get("/search/users", {"q": query, "per_page": _limit(limit)})
        items = data.get("items", []) if isinstance(data, dict) else []
        results = []
        for item in items:
            user = dict(item)
            try:
                profile = self.get("/users/" + urllib.parse.quote(user["login"], safe=""))
                if isinstance(profile, dict):
                    user.update({
                        "followers": profile.get("followers", 0),
                        "public_repos": profile.get("public_repos", 0),
                    })
            except (GitHubAPIError, KeyError):
                user.setdefault("followers", 0)
                user.setdefault("public_repos", 0)
            user["_chrono_score"] = score_user(query, user)
            results.append(user)
        return sorted(
            results,
            key=lambda item: (
                item["_chrono_score"],
                item.get("followers", 0),
                item.get("public_repos", 0),
            ),
            reverse=True,
        )

    def search_repositories(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        data = self.get(
            "/search/repositories",
            {
                "q": query + " in:name,description,readme",
                "sort": "stars",
                "order": "desc",
                "per_page": _limit(limit),
            },
        )
        items = data.get("items", []) if isinstance(data, dict) else []
        repositories = [dict(item) for item in items if not item.get("archived", False)]
        for repository in repositories:
            repository["_chrono_score"] = popularity_score(repository)
        return sorted(
            repositories,
            key=lambda item: (
                item["_chrono_score"],
                item.get("stargazers_count", 0),
                item.get("updated_at", ""),
            ),
            reverse=True,
        )

    def get_user(self, username: str) -> dict[str, Any]:
        _validate_username(username)
        data = self.get("/users/" + urllib.parse.quote(username, safe=""))
        if not isinstance(data, dict):
            raise GitHubAPIError("Unexpected profile response.")
        return data

    def get_user_repositories(self, username: str, limit: int = 10) -> list[dict[str, Any]]:
        _validate_username(username)
        data = self.get(
            "/users/" + urllib.parse.quote(username, safe="") + "/repos",
            {"per_page": _limit(limit), "sort": "stars", "direction": "desc"},
        )
        return data if isinstance(data, list) else []

    def get_repository(self, full_name: str) -> dict[str, Any]:
        owner, name = validate_repository(full_name)
        data = self.get(
            "/repos/" + urllib.parse.quote(owner, safe="") + "/" +
            urllib.parse.quote(name, safe="")
        )
        if not isinstance(data, dict):
            raise GitHubAPIError("Unexpected repository response.")
        return data

    def compare_repositories(self, first: str, second: str) -> tuple[dict[str, Any], dict[str, Any]]:
        return self.get_repository(first), self.get_repository(second)

    def rate_limit(self) -> dict[str, Any]:
        data = self.get("/rate_limit")
        if not isinstance(data, dict):
            raise GitHubAPIError("Unexpected rate-limit response.")
        return data


def _limit(value: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise GitHubAPIError("Result limit must be a number.") from exc
    if not 1 <= number <= 100:
        raise GitHubAPIError("Result limit must be between 1 and 100.")
    return number


def _validate_username(username: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", username):
        raise GitHubAPIError("Enter a valid GitHub username.")


def validate_repository(full_name: str) -> tuple[str, str]:
    parts = full_name.strip().split("/")
    if len(parts) != 2:
        raise GitHubAPIError("Repository must use owner/name format.")
    owner, name = parts
    _validate_username(owner)
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", name) or name in (".", ".."):
        raise GitHubAPIError("Enter a valid repository name.")
    return owner, name


def score_user(query: str, user: dict[str, Any]) -> int:
    """Return a transparent local match score; GitHub still supplies search results."""
    query = query.casefold().strip()
    login = str(user.get("login", "")).casefold()
    score = 0
    if login == query:
        score += 1000
    elif login.startswith(query):
        score += 300
    elif query and query in login:
        score += 100
    score += min(max(int(user.get("followers", 0) or 0), 0), 500)
    return score


def popularity_score(repository: dict[str, Any]) -> int:
    """A simple, documented popularity signal, not a measure of quality."""
    return (
        max(int(repository.get("stargazers_count", 0) or 0), 0) * 10
        + max(int(repository.get("forks_count", 0) or 0), 0) * 3
        + max(int(repository.get("watchers_count", 0) or 0), 0)
    )
