"""Offline tests for Telegram message formatting."""

import pytest

from app.formatting import chunk_jobs, escape_markdown, format_job, format_job_chunk


def test_escape_markdown_specials() -> None:
    assert escape_markdown(r"a_b*c`d[e\f") == r"a\_b\*c\`d\[e\\f"


def test_format_job_escapes_title_and_includes_apply_link() -> None:
    text = format_job(
        {
            "title": "Senior_Python",
            "company": "Acme",
            "location": "Riyadh, Saudi Arabia",
            "date": "2026-11-01",
            "link": "https://www.linkedin.com/jobs/view/1",
        }
    )
    assert r"**Senior\_Python**" in text
    assert "🏢 Acme (Riyadh, Saudi Arabia)" in text
    assert "📅 Posted: 2026-11-01" in text
    assert "[Apply Now](https://www.linkedin.com/jobs/view/1)" in text


def test_format_job_encodes_characters_that_break_markdown_links() -> None:
    text = format_job(
        {
            "title": "Role",
            "company": "Acme",
            "location": "Cairo, Egypt",
            "date": "Recently",
            "link": "https://example.com/a_(b)",
        }
    )
    assert "[Apply Now](https://example.com/a_(b%29)" in text


def test_format_job_skips_non_http_links_and_fills_missing_fields() -> None:
    text = format_job({"link": "#"})
    assert "📌 **Unknown**" in text
    assert "🏢 Unknown (Unknown)" in text
    assert "📅 Posted: Recently" in text
    assert "Apply Now" not in text


def test_chunk_jobs_splits_twenty_five_cards_into_tens() -> None:
    jobs = [{"title": str(index)} for index in range(25)]
    chunks = chunk_jobs(jobs)
    assert [len(chunk) for chunk in chunks] == [10, 10, 5]
    assert chunk_jobs([]) == []


def test_chunk_jobs_rejects_non_positive_size() -> None:
    with pytest.raises(ValueError):
        chunk_jobs([], size=0)


def test_format_job_chunk_separates_jobs() -> None:
    text = format_job_chunk(
        [
            {"title": "A", "company": "B", "location": "C", "date": "D", "link": "#"},
            {"title": "E", "company": "F", "location": "G", "date": "H", "link": "#"},
        ]
    )
    assert text.count("📌") == 2
    assert "\n\n📌" in text
