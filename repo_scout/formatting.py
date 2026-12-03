"""Plain, predictable terminal output helpers."""

from __future__ import annotations

import sys
from typing import Any


def _color(text: str, code: str) -> str:
    if not sys.stdout.isatty() or not getattr(sys.stdout, "encoding", None):
        return text
    return f"\033[{code}m{text}\033[0m"


def heading(title: str) -> None:
    print()
    print(_color(title, "1;36"))
    print("-" * min(max(len(title), 12), 72))


def compact_number(value: Any) -> str:
    try:
        number = int(value or 0)
    except (TypeError, ValueError):
        return "0"
    if number >= 1_000_000:
        return f"{number / 1_000_000:.1f}M"
    if number >= 1_000:
        return f"{number / 1_000:.1f}k"
    return str(number)


def print_user(index: int, user: dict[str, Any]) -> None:
    login = user.get("login", "unknown")
    kind = user.get("type", "User")
    followers = compact_number(user.get("followers", 0))
    print(f"{index:>2}. {login} ({kind}) · {followers} followers")


def print_repository(index: int, repository: dict[str, Any]) -> None:
    name = repository.get("full_name", "unknown/unknown")
    stars = compact_number(repository.get("stargazers_count", 0))
    forks = compact_number(repository.get("forks_count", 0))
    language = repository.get("language") or "Unknown"
    description = " ".join(str(repository.get("description") or "").split())
    print(f"{index:>2}. {name}  ★ {stars}  forks {forks}  {language}")
    if description:
        print(f"    {description[:110]}")


def print_profile(profile: dict[str, Any]) -> None:
    heading(f"GitHub profile: {profile.get('login', 'unknown')}")
    fields = (
        ("Name", profile.get("name")),
        ("Type", profile.get("type")),
        ("Bio", profile.get("bio")),
        ("Location", profile.get("location")),
        ("Company", profile.get("company")),
        ("Followers", compact_number(profile.get("followers", 0))),
        ("Following", compact_number(profile.get("following", 0))),
        ("Public repos", compact_number(profile.get("public_repos", 0))),
        ("Profile", profile.get("html_url")),
    )
    for label, value in fields:
        print(f"{label:<14} {value or '—'}")


def print_repository_details(repository: dict[str, Any]) -> None:
    heading(f"Repository: {repository.get('full_name', 'unknown')}")
    license_data = repository.get("license") or {}
    fields = (
        ("Owner", (repository.get("owner") or {}).get("login")),
        ("Description", repository.get("description")),
        ("Stars", compact_number(repository.get("stargazers_count", 0))),
        ("Forks", compact_number(repository.get("forks_count", 0))),
        ("Open issues", compact_number(repository.get("open_issues_count", 0))),
        ("Language", repository.get("language")),
        ("License", license_data.get("spdx_id")),
        ("Archived", repository.get("archived")),
        ("Updated", repository.get("updated_at")),
        ("URL", repository.get("html_url")),
        ("Clone", repository.get("clone_url")),
    )
    for label, value in fields:
        print(f"{label:<14} {value if value not in (None, '') else '—'}")
