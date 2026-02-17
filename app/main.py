from fastapi import FastAPI, HTTPException
from app.scraper import scrape_linkedin_jobs


app = FastAPI()

@app.get("/")
async def root():
    return {"status": "online", "message": "Hassan's Job Scraper is Ready"}


@app.get("/search")
async def search(job: str, country: str):
    """
    Endpoint to search for jobs.
    Usage: /search?job={job}&country={country}
    """
    print(f"API Request received: {job} in {country}")

    try:
        results = await scrape_linkedin_jobs(job, country)

        if not results:
            return {"status": "error", "message": "No jobs found or LinkedIn blocked the request."}
        
        return {
            "status": "success",
            "count": len(results),
            "data": results
        }
    
    except Exception as e:
        print(f"SERVER ERROR: {e}")
        raise HTTPException(status_code=500, detail=str(e))