# Repo Scout

**A lightweight GitHub discovery and repository intelligence CLI for Python, Linux and Android Termux.**

Repo Scout uses the official GitHub REST API to search public developer profiles and repositories, inspect project metadata, compare repositories, analyse maintenance and project-profile signals, and check API rate limits. It uses Python's standard library and does not require a third-party package.

- **Maintainer:** [@chrono200](https://github.com/chrono200)
- **Version:** 2.1.0
- **Runtime:** Python 3.10+
- **API:** GitHub REST API
- **Platforms:** Android Termux, Linux, macOS and Windows

## Features

- Search GitHub users and organisations, with a local username-match score.
- Search public repositories and rank results using stars, forks and watchers.
- Inspect profile information and a user's most-starred public repositories.
- Inspect repository metadata, including language, license, activity and clone URL.
- Compare two repositories using the same public metadata fields.
- Generate a transparent repository health report from public metadata, with maintenance, project-profile and adoption signals.
- Check GitHub core and search API rate limits.
- Use an optional personal access token for authenticated API access.
- Run commands directly or use the interactive menu.

Repo Scout only reports information returned by GitHub's API. Its ranking and health scores are discovery aids, not measures of software quality, trustworthiness or security.

## Requirements

- Python 3.10 or newer
- Internet access
- A GitHub account is not required for public, unauthenticated searches.

No external Python dependencies are required.

## Installation

Clone the repository:

```bash
git clone https://github.com/chrono200/Repo-scout.git
cd Repo-scout
```

Run the interactive menu:

```bash
python repo_scout.py
```

You can also run the package:

```bash
python -m repo_scout
```

## Command-line usage

Search users:

```bash
python repo_scout.py users octocat
```

Search repositories:

```bash
python repo_scout.py search "terminal file manager" --limit 15
```

Inspect a profile:

```bash
python repo_scout.py profile octocat
```

Inspect a repository:

```bash
python repo_scout.py repo octocat/Hello-World
```

Compare repositories:

```bash
python repo_scout.py compare psf/requests httpie/httpie
```

Generate a repository health report:

```bash
python repo_scout.py health psf/requests
```

Print the same report as JSON for scripting or archiving:

```bash
python repo_scout.py health psf/requests --json
```

The report highlights public metadata signals such as recent push activity, description, topics, license, homepage, stars and forks. Scores are heuristic summaries, not code-quality or security assessments.

Check API limits:

```bash
python repo_scout.py rate-limit
```

Open a GitHub profile or repository in your browser:

```bash
python repo_scout.py open profile octocat
python repo_scout.py open repo psf/requests
```

Clone a public repository (Git must be installed):

```bash
python repo_scout.py clone psf/requests
python repo_scout.py clone psf/requests --directory ./requests
```

Show the installed version:

```bash
python repo_scout.py --version
```

## Optional authentication

Unauthenticated requests use GitHub's public API limits. To increase the available rate limit, create a fine-grained personal access token with no repository permissions for public-data searches, then set it in your environment.

Termux / Linux:

```bash
export GITHUB_TOKEN="YOUR_TOKEN"
python repo_scout.py rate-limit
```

Do not paste tokens into source files, commit them, or share them in screenshots. Keep your token private and use only the permissions the task requires.

## Tests

Run the test suite with Python:

```bash
python -m unittest discover -s tests -v
```

The tests cover local ranking, input validation, request efficiency and repository health scoring. API-backed commands require an internet connection.

## GitHub API and attribution

Repo Scout is an independent community project and is not affiliated with, sponsored by, or endorsed by GitHub. GitHub and the Octocat are trademarks of GitHub, Inc. This project uses the GitHub REST API and follows GitHub's published API documentation and rate limits.

- [GitHub REST API documentation](https://docs.github.com/en/rest)
- [GitHub REST API rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)

## Scope and responsible use

Repo Scout reads public GitHub profile and repository data. It does not attempt to access private resources, bypass authentication, or modify GitHub accounts or repositories. Respect GitHub's terms, API limits and the privacy of other users.

## Support

For bug reports and feature requests, use the repository's [GitHub Issues](https://github.com/chrono200/Repo-scout/issues). A dedicated support email will be added once the maintainer selects the public contact address.

## License

No open-source license has been declared yet. Until a license is added, the repository's code remains subject to the default copyright rules.
