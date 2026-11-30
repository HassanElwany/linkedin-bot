"""API tests. The scraper is replaced so LinkedIn is never contacted."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.scraper import ScrapeError


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def test_search_requires_both_query_parameters(client: TestClient) -> None:
    response = client.get("/search", params={"job": "Python Developer"})
    assert response.status_code == 422


def test_root_reports_online(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_search_rejects_blank_values_without_scraping(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fail_if_called(job: str, country: str) -> list[dict[str, str]]:
        raise AssertionError(f"scraper should not run for {job!r} / {country!r}")

    monkeypatch.setattr("app.main.scrape_linkedin_jobs", fail_if_called)
    response = client.get("/search", params={"job": "  ", "country": "Egypt"})
    assert response.status_code == 400


def test_search_rejects_overlong_values(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fail_if_called(job: str, country: str) -> list[dict[str, str]]:
        raise AssertionError("scraper should not run")

    monkeypatch.setattr("app.main.scrape_linkedin_jobs", fail_if_called)
    response = client.get("/search", params={"job": "x" * 201, "country": "Egypt"})
    assert response.status_code == 400


def test_search_returns_scraper_results(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_scrape(job: str, country: str) -> list[dict[str, str]]:
        assert job == "Python Developer"
        assert country == "Saudi Arabia"
        return [
            {
                "title": "Python Developer",
                "company": "Acme",
                "location": "Riyadh, Saudi Arabia",
                "date": "2026-11-01",
                "link": "https://example.com/jobs/1",
            }
        ]

    monkeypatch.setattr("app.main.scrape_linkedin_jobs", fake_scrape)
    response = client.get(
        "/search",
        params={"job": " Python Developer ", "country": " Saudi Arabia "},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["count"] == 1
    assert body["data"][0]["location"] == "Riyadh, Saudi Arabia"


def test_search_explains_an_empty_result(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_scrape(job: str, country: str) -> list[dict[str, str]]:
        return []

    monkeypatch.setattr("app.main.scrape_linkedin_jobs", fake_scrape)
    response = client.get("/search", params={"job": "Tea Boy", "country": "Saudi Arabia"})
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 0
    assert body["data"] == []
    assert "message" in body


def test_search_turns_scrape_errors_into_502(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_scrape(job: str, country: str) -> list[dict[str, str]]:
        raise ScrapeError("browser failed")

    monkeypatch.setattr("app.main.scrape_linkedin_jobs", fake_scrape)
    response = client.get("/search", params={"job": "Python", "country": "Egypt"})
    assert response.status_code == 502
    assert "browser failed" not in response.text


def test_search_hides_unexpected_errors(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_scrape(job: str, country: str) -> list[dict[str, str]]:
        raise RuntimeError("secret internals")

    monkeypatch.setattr("app.main.scrape_linkedin_jobs", fake_scrape)
    response = client.get("/search", params={"job": "Python", "country": "Egypt"})
    assert response.status_code == 500
    assert "secret internals" not in response.text
