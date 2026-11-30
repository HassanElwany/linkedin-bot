"""Offline tests for search URLs, the location check, and card cleanup."""

from urllib.parse import parse_qs, urlsplit

from app.parsing import (
    build_job_record,
    build_search_url,
    clean_text,
    is_login_wall,
    job_matches_country,
)


def test_clean_text_collapses_whitespace_and_uses_default() -> None:
    assert clean_text("  Python\nDeveloper  ", default="Unknown") == "Python Developer"
    assert clean_text("   ", default="Unknown") == "Unknown"
    assert clean_text(None, default="Unknown") == "Unknown"


def test_job_matches_country_is_a_case_insensitive_substring() -> None:
    assert job_matches_country("Riyadh, Saudi Arabia", "Saudi Arabia")
    assert job_matches_country("Riyadh,  Saudi Arabia", "saudi arabia")
    assert job_matches_country("Remote", "remote")
    assert not job_matches_country("Doha, Qatar", "Saudi Arabia")
    assert not job_matches_country("United States", "USA")
    assert not job_matches_country("Riyadh, Saudi Arabia", "   ")


def test_build_search_url_sets_keywords_location_and_past_week() -> None:
    url = build_search_url("Python Developer", "Saudi Arabia")
    parsed = urlsplit(url)
    assert parsed.scheme == "https"
    assert parsed.netloc == "www.linkedin.com"
    assert parsed.path == "/jobs/search"
    params = parse_qs(parsed.query)
    assert params["keywords"] == ["Python Developer"]
    assert params["location"] == ["Saudi Arabia"]
    assert params["f_TPR"] == ["r604800"]


def test_is_login_wall_checks_the_path_only() -> None:
    assert is_login_wall("https://www.linkedin.com/authwall?trk=bf")
    assert is_login_wall("https://www.linkedin.com/login")
    assert is_login_wall("https://www.linkedin.com/uas/login?session_redirect=%2Fjobs")
    search = build_search_url("login", "Egypt")
    assert not is_login_wall(search)


def test_build_search_url_encodes_reserved_characters() -> None:
    url = build_search_url("C++ & R&D", "São Paulo")
    params = parse_qs(urlsplit(url).query)
    assert params["keywords"] == ["C++ & R&D"]
    assert params["location"] == ["São Paulo"]


def test_build_job_record_strips_fields_and_drops_other_countries() -> None:
    kept = build_job_record(
        title="  Python\nDeveloper ",
        company=" Example   Co ",
        location=" Riyadh, Saudi Arabia ",
        link=" https://www.linkedin.com/jobs/view/1 ",
        date=" 2026-11-01 ",
        country="Saudi Arabia",
    )
    assert kept == {
        "title": "Python Developer",
        "company": "Example Co",
        "location": "Riyadh, Saudi Arabia",
        "date": "2026-11-01",
        "link": "https://www.linkedin.com/jobs/view/1",
    }
    dropped = build_job_record(
        title="Tea Boy",
        company="Cafe",
        location="Doha, Qatar",
        link="https://example.com/job",
        date="2026-11-01",
        country="Saudi Arabia",
    )
    assert dropped is None


def test_build_job_record_fills_missing_link_and_date() -> None:
    record = build_job_record(
        title=None,
        company=None,
        location="Cairo, Egypt",
        link="  ",
        date=None,
        country="Egypt",
    )
    assert record is not None
    assert record["title"] == "Unknown"
    assert record["company"] == "Unknown"
    assert record["link"] == "#"
    assert record["date"] == "Recently"
