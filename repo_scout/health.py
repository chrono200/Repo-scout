"""Transparent, heuristic repository health signals from GitHub metadata."""

from __future__ import annotations

from datetime import datetime, timezone
from math import log1p
from typing import Any


def _age_days(value: str | None, now: datetime | None = None) -> int | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        current = now or datetime.now(timezone.utc)
        return max((current - parsed.astimezone(timezone.utc)).days, 0)
    except (TypeError, ValueError):
        return None


def _activity_score(days: int | None) -> int:
    if days is None:
        return 50
    if days <= 30:
        return 100
    if days <= 90:
        return 85
    if days <= 180:
        return 70
    if days <= 365:
        return 45
    return 20


def _adoption_score(stars: Any, forks: Any) -> int:
    """A bounded popularity signal, deliberately not a quality judgement."""
    try:
        star_count = max(int(stars or 0), 0)
        fork_count = max(int(forks or 0), 0)
    except (TypeError, ValueError):
        return 0
    # Saturates gradually; a few popular projects cannot dominate the report.
    stars_score = min(log1p(star_count) / log1p(1000), 1.0) * 75
    forks_score = min(log1p(fork_count) / log1p(100), 1.0) * 25
    return round(stars_score + forks_score)


def build_health_report(repository: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Build an explainable report; scores are signals, not quality/security ratings."""
    pushed_days = _age_days(repository.get("pushed_at"), now)
    activity = _activity_score(pushed_days)

    description = bool(str(repository.get("description") or "").strip())
    topics = bool(repository.get("topics"))
    license_info = bool(repository.get("license"))
    homepage = bool(str(repository.get("homepage") or "").strip())
    profile = round(
        (40 if description else 0)
        + (25 if topics else 0)
        + (25 if license_info else 0)
        + (10 if homepage else 0)
    )
    adoption = _adoption_score(
        repository.get("stargazers_count"), repository.get("forks_count")
    )

    archived = bool(repository.get("archived"))
    disabled = bool(repository.get("disabled"))
    if archived or disabled:
        activity = 0

    overall = round(activity * 0.45 + profile * 0.35 + adoption * 0.20)
    findings: list[dict[str, str]] = []
    if archived:
        findings.append({"level": "warning", "message": "Repository is archived; new development may have stopped."})
    elif pushed_days is None:
        findings.append({"level": "info", "message": "Recent push activity could not be determined from the available metadata."})
    elif pushed_days > 180:
        findings.append({"level": "warning", "message": f"No push recorded in approximately {pushed_days} days."})
    elif pushed_days <= 30:
        findings.append({"level": "positive", "message": "A push was recorded within the last 30 days."})
    if not description:
        findings.append({"level": "improvement", "message": "Add a concise repository description."})
    if not topics:
        findings.append({"level": "improvement", "message": "Add relevant repository topics to improve discoverability."})
    if not license_info:
        findings.append({"level": "improvement", "message": "Declare a license if you intend others to reuse the project."})
    if not homepage:
        findings.append({"level": "info", "message": "No project homepage is listed."})
    if not repository.get("default_branch"):
        findings.append({"level": "info", "message": "Default branch metadata is unavailable."})
    if not findings:
        findings.append({"level": "positive", "message": "No obvious metadata gaps were detected by these checks."})

    return {
        "repository": repository.get("full_name") or repository.get("name") or "unknown",
        "url": repository.get("html_url"),
        "overall_score": overall,
        "scores": {
            "maintenance_activity": activity,
            "project_profile": profile,
            "adoption_signals": adoption,
        },
        "signals": {
            "days_since_last_push": pushed_days,
            "stars": max(int(repository.get("stargazers_count") or 0), 0),
            "forks": max(int(repository.get("forks_count") or 0), 0),
            "archived": archived,
            "disabled": disabled,
            "has_description": description,
            "has_topics": topics,
            "has_license": license_info,
            "has_homepage": homepage,
        },
        "findings": findings,
        "methodology": (
            "Heuristic summary of public GitHub repository metadata. "
            "It is not a code review, security audit, maintainer-trust assessment, "
            "or guarantee of project quality. Popularity signals reflect adoption only."
        ),
    }
