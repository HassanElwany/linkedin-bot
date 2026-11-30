"""FastAPI service that searches LinkedIn jobs for the Telegram bot."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.config import configure_logging
from app.parsing import MAX_QUERY_LENGTH
from app.scraper import ScrapeError, scrape_linkedin_jobs

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Configure logging when the API process starts."""
    configure_logging()
    logger.info("Job search API is ready")
    yield


app = FastAPI(title="LinkedIn Job Hunter", lifespan=lifespan)


@app.get("/")
async def root() -> dict[str, str]:
    """Health check for the search API."""
    return {"status": "online", "message": "Job search API is ready"}


@app.get("/search")
async def search(job: str, country: str) -> dict[str, object]:
    """Search LinkedIn for jobs from the past week.

    Query parameters ``job`` and ``country`` are required. The country value
    is matched against each card's location text.
    """
    job_title = job.strip()
    country_name = country.strip()
    if not job_title or not country_name:
        raise HTTPException(status_code=400, detail="Both job and country are required.")
    if len(job_title) > MAX_QUERY_LENGTH or len(country_name) > MAX_QUERY_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Job title and country must be {MAX_QUERY_LENGTH} characters or fewer.",
        )

    logger.info("Search requested for %r in %r", job_title, country_name)
    try:
        results = await scrape_linkedin_jobs(job_title, country_name)
    except ScrapeError as exc:
        logger.exception("LinkedIn search failed")
        raise HTTPException(
            status_code=502,
            detail="Could not reach LinkedIn. Try again later.",
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected search failure")
        raise HTTPException(
            status_code=500,
            detail="The search failed because of an internal error.",
        ) from exc

    payload: dict[str, object] = {
        "status": "success",
        "count": len(results),
        "data": results,
    }
    if not results:
        payload["message"] = (
            "No jobs found, or LinkedIn asked for a login before showing results."
        )
    return payload
