"""Format job records as Telegram legacy-Markdown messages."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

# Telegram legacy Markdown treats these as formatting unless they are escaped.
MARKDOWN_SPECIALS = ("\\", "*", "_", "`", "[")
CHUNK_SIZE = 10


def escape_markdown(text: str) -> str:
    """Escape Telegram legacy Markdown characters in untrusted text."""
    escaped = text
    for char in MARKDOWN_SPECIALS:
        escaped = escaped.replace(char, f"\\{char}")
    return escaped


def _markdown_link_target(url: str) -> str:
    """Encode characters that would break a Markdown link destination."""
    return url.replace("\\", "%5C").replace(" ", "%20").replace(")", "%29")


def format_job(job: Mapping[str, str]) -> str:
    """Format one job as a short Markdown block.

    Links are included only when they are ``http`` or ``https`` URLs.
    """
    title = escape_markdown(str(job.get("title") or "Unknown"))
    company = escape_markdown(str(job.get("company") or "Unknown"))
    location = escape_markdown(str(job.get("location") or "Unknown"))
    posted = escape_markdown(str(job.get("date") or "Recently"))
    lines = [
        f"📌 **{title}**",
        f"🏢 {company} ({location})",
        f"📅 Posted: {posted}",
    ]
    link = str(job.get("link") or "").strip()
    if link.startswith(("http://", "https://")):
        lines.append(f"🔗 [Apply Now]({_markdown_link_target(link)})")
    return "\n".join(lines)


def format_job_chunk(jobs: Sequence[Mapping[str, str]]) -> str:
    """Join several jobs into one Telegram message."""
    return "\n\n".join(format_job(job) for job in jobs)


def chunk_jobs(
    jobs: Sequence[Mapping[str, str]],
    size: int = CHUNK_SIZE,
) -> list[list[Mapping[str, str]]]:
    """Split jobs into batches of ``size`` so each chat message stays readable."""
    if size < 1:
        raise ValueError("size must be at least 1")
    return [list(jobs[index : index + size]) for index in range(0, len(jobs), size)]
