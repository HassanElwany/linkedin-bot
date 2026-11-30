"""Pure helpers for LinkedIn search URLs and job-card text.

These functions do not open a browser or make network calls.
"""

from __future__ import annotations

from typing import TypedDict
from urllib.parse import urlencode, urlsplit

LINKEDIN_JOBS_SEARCH = "https://www.linkedin.com/jobs/search"
# LinkedIn's f_TPR value r604800 is the past-week window (604800 seconds).
PAST_WEEK = "r604800"
MAX_JOBS = 25
MAX_QUERY_LENGTH = 200


class Job(TypedDict):
    """One job card after text cleanup and the location check."""

    title: str
    company: str
    location: str
    date: str
    link: str


def clean_text(value: str | None, *, default: str) -> str:
    """Collapse whitespace. Blank or missing values become ``default``."""
    if value is None:
        return default
    collapsed = " ".join(value.split())
    return collapsed or default


def job_matches_country(location: str, country: str) -> bool:
    """Return True when ``country`` appears in ``location``.

    The comparison is case-insensitive and collapses whitespace. It is a
    substring check against the location line LinkedIn shows, so the country
    has to be written the way that line writes it. A blank country matches
    nothing.
    """
    normalized_location = " ".join(location.lower().split())
    normalized_country = " ".join(country.lower().split())
    if not normalized_country:
        return False
    return normalized_country in normalized_location


def is_login_wall(url: str) -> bool:
    """Return True when the browser landed on a LinkedIn login or auth wall.

    The check uses the URL path, so a search whose keywords contain "login"
    is still treated as a job search.
    """
    path = urlsplit(url).path.lower()
    return "authwall" in path or "/login" in path


def build_search_url(job_title: str, country: str) -> str:
    """Build the public LinkedIn jobs URL for a title, country, and the past week."""
    query = urlencode(
        {
            "keywords": job_title,
            "location": country,
            "f_TPR": PAST_WEEK,
        }
    )
    return f"{LINKEDIN_JOBS_SEARCH}?{query}"


def build_job_record(
    *,
    title: str | None,
    company: str | None,
    location: str | None,
    link: str | None,
    date: str | None,
    country: str,
) -> Job | None:
    """Map raw card strings to a job, or return None when the location does not match.

    A missing link becomes ``#``. A missing date becomes ``Recently``.
    """
    cleaned_location = clean_text(location, default="Unknown")
    if not job_matches_country(cleaned_location, country):
        return None
    cleaned_link = (link or "").strip() or "#"
    return {
        "title": clean_text(title, default="Unknown"),
        "company": clean_text(company, default="Unknown"),
        "location": cleaned_location,
        "date": clean_text(date, default="Recently"),
        "link": cleaned_link,
    }
