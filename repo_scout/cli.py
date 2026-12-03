"""Command-line interface for Repo Scout."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

from . import __version__
from .api import GitHubAPIError, GitHubClient
from .health import build_health_report
from .formatting import (
    heading,
    print_profile,
    print_repository,
    print_repository_details,
    print_user,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="repo-scout",
        description="Discover GitHub profiles and repositories from your terminal.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command")

    users = commands.add_parser("users", help="Search GitHub users and organisations")
    users.add_argument("query")
    users.add_argument("-n", "--limit", type=int, default=20)

    repos = commands.add_parser("search", help="Search public GitHub repositories")
    repos.add_argument("query")
    repos.add_argument("-n", "--limit", type=int, default=20)

    profile = commands.add_parser("profile", help="Inspect a GitHub profile")
    profile.add_argument("username")

    repository = commands.add_parser("repo", help="Inspect a repository")
    repository.add_argument("repository", help="Repository in owner/name format")

    health = commands.add_parser("health", help="Analyse public repository health signals")
    health.add_argument("repository", help="Repository in owner/name format")
    health.add_argument("--json", action="store_true", help="Print the report as JSON")

    compare = commands.add_parser("compare", help="Compare two repositories")
    compare.add_argument("first", help="First repository (owner/name)")
    compare.add_argument("second", help="Second repository (owner/name)")

    clone = commands.add_parser("clone", help="Clone a public GitHub repository")
    clone.add_argument("repository", help="Repository in owner/name format")
    clone.add_argument("--directory", help="Destination directory")

    open_command = commands.add_parser("open", help="Open a GitHub profile or repository in a browser")
    open_command.add_argument("kind", choices=("profile", "repo"))
    open_command.add_argument("target", help="Username or repository in owner/name format")

    commands.add_parser("rate-limit", help="Show GitHub API rate-limit status")
    return parser


def _open(url: str | None) -> None:
    if not url:
        print("No browser URL is available.")
        return
    try:
        if not webbrowser.open(url):
            print(f"Open this URL manually: {url}")
    except Exception:
        print(f"Open this URL manually: {url}")


def _run(args: argparse.Namespace, client: GitHubClient) -> int:
    if args.command == "users":
        heading(f"GitHub users matching: {args.query}")
        results = client.search_users(args.query, args.limit)
        if not results:
            print("No matching users found.")
        for index, user in enumerate(results, 1):
            print_user(index, user)
        return 0

    if args.command == "search":
        heading(f"Repositories matching: {args.query}")
        results = client.search_repositories(args.query, args.limit)
        if not results:
            print("No matching repositories found.")
        for index, repository in enumerate(results, 1):
            print_repository(index, repository)
        return 0

    if args.command == "profile":
        profile = client.get_user(args.username)
        print_profile(profile)
        heading("Top public repositories")
        repositories = client.get_user_repositories(args.username)
        if not repositories:
            print("No public repositories found.")
        for index, repository in enumerate(repositories, 1):
            print_repository(index, repository)
        return 0

    if args.command == "repo":
        print_repository_details(client.get_repository(args.repository))
        return 0

    if args.command == "health":
        report = build_health_report(client.get_repository(args.repository))
        if args.json:
            print(json.dumps(report, indent=2, sort_keys=True))
            return 0
        heading(f"Repository health: {report['repository']}")
        print(f"Overall signal score: {report['overall_score']}/100")
        print("\nScore breakdown")
        for label, score in report["scores"].items():
            print(f"  {label.replace('_', ' ').title():<24} {score:>3}/100")
        print("\nFindings")
        for item in report["findings"]:
            print(f"  [{item['level'].upper()}] {item['message']}")
        print("\nNote: This is a metadata heuristic, not a code-quality or security audit.")
        return 0

    if args.command == "compare":
        first, second = client.compare_repositories(args.first, args.second)
        heading("Repository comparison")
        print(f"{'Metric':<18} {first.get('full_name', args.first):<30} {second.get('full_name', args.second)}")
        metrics = (
            ("Stars", "stargazers_count"),
            ("Forks", "forks_count"),
            ("Open issues", "open_issues_count"),
            ("Language", "language"),
            ("Archived", "archived"),
            ("Last updated", "updated_at"),
        )
        for label, key in metrics:
            left = first.get(key)
            right = second.get(key)
            print(f"{label:<18} {str(left if left is not None else '—'):<30} {right if right is not None else '—'}")
        return 0

    if args.command == "clone":
        repository = client.get_repository(args.repository)
        if not shutil.which("git"):
            raise GitHubAPIError("Git is not installed or is not on PATH.")
        command = ["git", "clone", repository["clone_url"]]
        if args.directory:
            command.append(str(Path(args.directory).expanduser()))
        print(f"Cloning {repository.get('full_name', args.repository)}...")
        return subprocess.run(command, check=False).returncode

    if args.command == "open":
        if args.kind == "profile":
            target = client.get_user(args.target)
        else:
            target = client.get_repository(args.target)
        _open(target.get("html_url"))
        return 0

    if args.command == "rate-limit":
        data = client.rate_limit()
        core = data.get("resources", {}).get("core", {})
        search = data.get("resources", {}).get("search", {})
        heading("GitHub API rate limits")
        print(f"Core requests   {core.get('remaining', '—')} / {core.get('limit', '—')} remaining")
        print(f"Search requests {search.get('remaining', '—')} / {search.get('limit', '—')} remaining")
        if core.get("reset"):
            from datetime import datetime, timezone
            reset = datetime.fromtimestamp(core["reset"], tz=timezone.utc)
            print(f"Core reset      {reset.isoformat()}")
        print(f"Authentication  {'token configured' if client.token else 'public access'}")
        return 0

    return interactive_menu(client)


def interactive_menu(client: GitHubClient) -> int:
    while True:
        heading(f"REPO SCOUT v{__version__}")
        print("1. Search GitHub users")
        print("2. Search repositories")
        print("3. Inspect a profile")
        print("4. Inspect a repository")
        print("5. Compare repositories")
        print("6. API rate-limit status")
        print("7. Repository health report")
        print("0. Exit")
        try:
            choice = input("\nSelect an option: ").strip()
            if choice == "0":
                print("Repo Scout closed.")
                return 0
            if choice == "1":
                query = input("Search query: ").strip()
                for i, item in enumerate(client.search_users(query), 1):
                    print_user(i, item)
            elif choice == "2":
                query = input("Repository search: ").strip()
                for i, item in enumerate(client.search_repositories(query), 1):
                    print_repository(i, item)
            elif choice == "3":
                username = input("GitHub username: ").strip()
                print_profile(client.get_user(username))
                for i, item in enumerate(client.get_user_repositories(username), 1):
                    print_repository(i, item)
            elif choice == "4":
                print_repository_details(client.get_repository(input("owner/name: ").strip()))
            elif choice == "5":
                first = input("First owner/name: ").strip()
                second = input("Second owner/name: ").strip()
                _run(argparse.Namespace(command="compare", first=first, second=second), client)
            elif choice == "6":
                _run(argparse.Namespace(command="rate-limit"), client)
            elif choice == "7":
                target = input("Repository owner/name: ").strip()
                _run(argparse.Namespace(command="health", repository=target, json=False), client)
            else:
                print("Choose one of the listed options.")
        except (EOFError, KeyboardInterrupt):
            print("\nRepo Scout closed.")
            return 0
        except GitHubAPIError as exc:
            print(f"Error: {exc}", file=sys.stderr)
        input("\nPress ENTER to continue...")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    client = GitHubClient()
    try:
        return _run(args, client)
    except GitHubAPIError as exc:
        print(f"Repo Scout: {exc}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nRepo Scout closed.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
