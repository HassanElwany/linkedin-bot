"""Scrape LinkedIn's public job-search results with Playwright."""

from __future__ import annotations

import asyncio
import logging

from playwright.async_api import (
    Browser,
    ElementHandle,
    Error as PlaywrightError,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    async_playwright,
)

from app.config import configure_logging, settings
from app.parsing import MAX_JOBS, Job, build_job_record, build_search_url, is_login_wall

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
)
NAVIGATION_TIMEOUT_MS = 45_000
SELECTOR_TIMEOUT_MS = 10_000
SCROLL_PASSES = 3
SCROLL_PAUSE_SECONDS = 2
JOB_LIST_SELECTOR = ".jobs-search__results-list, .job-search-card"
CARD_SELECTOR = ".job-search-card"


class ScrapeError(Exception):
    """Raised when the browser cannot finish a LinkedIn search."""


async def scrape_linkedin_jobs(job_title: str, country: str) -> list[Job]:
    """Open LinkedIn's public job search and return matching jobs.

    At most 25 cards are read. A job is kept only when ``country`` appears in
    its location text. A login wall, or a page with no job cards, returns an
    empty list. Network and browser failures raise :class:`ScrapeError`.
    """
    url = build_search_url(job_title, country)
    logger.info("Searching LinkedIn for %r in %r", job_title, country)
    logger.debug("Search URL: %s", url)

    try:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=settings.HEADLESS)
            try:
                return await _collect_jobs(browser, url, country)
            finally:
                await _close_browser(browser)
    except ScrapeError:
        raise
    except (PlaywrightError, OSError) as exc:
        logger.exception("LinkedIn scrape failed")
        raise ScrapeError("Failed to scrape LinkedIn jobs") from exc


async def _collect_jobs(browser: Browser, url: str, country: str) -> list[Job]:
    context = await browser.new_context(user_agent=USER_AGENT)
    page = await context.new_page()
    try:
        await page.goto(url, timeout=NAVIGATION_TIMEOUT_MS)
    except PlaywrightTimeoutError as exc:
        logger.exception("Timed out opening LinkedIn")
        raise ScrapeError("Timed out opening LinkedIn") from exc

    if is_login_wall(page.url):
        logger.warning("LinkedIn redirected to a login wall: %s", page.url)
        await _screenshot(page, "debug_blocked.png")
        return []

    try:
        for _ in range(SCROLL_PASSES):
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(SCROLL_PAUSE_SECONDS)
        await page.wait_for_selector(JOB_LIST_SELECTOR, timeout=SELECTOR_TIMEOUT_MS)
    except PlaywrightTimeoutError:
        logger.warning("Job list did not appear")
        await _screenshot(page, "debug_timeout.png")
        return []

    cards = await page.query_selector_all(CARD_SELECTOR)
    logger.info("Found %s job cards", len(cards))
    results: list[Job] = []
    for card in cards[:MAX_JOBS]:
        record = await _read_card(card, country)
        if record is not None:
            results.append(record)
    logger.info("Kept %s jobs after the location check", len(results))
    return results


async def _read_card(card: ElementHandle, country: str) -> Job | None:
    """Read one card. A card that cannot be parsed is skipped."""
    try:
        title_el = await card.query_selector(".base-search-card__title")
        company_el = await card.query_selector(".base-search-card__subtitle")
        location_el = await card.query_selector(".job-search-card__location")
        link_el = await card.query_selector("a.base-card__full-link")
        date_el = await card.query_selector("time")
        link = await link_el.get_attribute("href") if link_el else None
        date = await date_el.get_attribute("datetime") if date_el else None
        return build_job_record(
            title=await _text(title_el),
            company=await _text(company_el),
            location=await _text(location_el),
            link=link,
            date=date,
            country=country,
        )
    except PlaywrightError:
        logger.exception("Skipping a job card that could not be read")
        return None


async def _text(element: ElementHandle | None) -> str | None:
    if element is None:
        return None
    return await element.inner_text()


async def _screenshot(page: Page, path: str) -> None:
    try:
        await page.screenshot(path=path)
    except PlaywrightError:
        logger.warning("Could not save screenshot %s", path, exc_info=True)


async def _close_browser(browser: Browser) -> None:
    try:
        await browser.close()
    except PlaywrightError:
        logger.warning("Failed to close the browser", exc_info=True)


def _manual_run() -> None:
    """Run one live search. This is a manual check and it contacts LinkedIn."""
    configure_logging()
    try:
        found = asyncio.run(scrape_linkedin_jobs("Python", "Egypt"))
    except ScrapeError:
        logger.exception("Manual scrape failed")
        raise SystemExit(1) from None
    logger.info("Manual run returned %s jobs", len(found))
    for job in found:
        logger.info("%s — %s (%s)", job["title"], job["company"], job["location"])


if __name__ == "__main__":
    _manual_run()
