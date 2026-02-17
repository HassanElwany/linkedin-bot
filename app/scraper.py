# app/scraper.py
import asyncio
from playwright.async_api import async_playwright

async def scrape_linkedin_jobs(job_title: str, country: str):
    results = []
    # Standard LinkedIn search URL
    url = f"https://www.linkedin.com/jobs/search?keywords={job_title}&location={country}&f_TPR=r604800"
    
    print(f"DEBUG: Navigating to: {url}")

    async with async_playwright() as p:
        # Launch browser (Headless=True usually works better for simple scrapes on servers)
        # We try headless=True first to see if it runs smoother in your terminal
        browser = await p.chromium.launch(headless=True)
        
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        )
        page = await context.new_page()

        try:
            await page.goto(url, timeout=45000) # Increased to 45s
            
            # Check if we hit the login wall
            if "authwall" in page.url or "login" in page.url:
                print("BLOCKED: Redirected to login page.")
                await page.screenshot(path="debug_blocked.png")
                return []

            # Wait for EITHER the job list OR the 'no jobs found' message
            # This prevents waiting forever if there are 0 results
            try:
                for _ in range(3):
                    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    await asyncio.sleep(2)
                await page.wait_for_selector(".jobs-search__results-list, .job-search-card", timeout=10000)
                # Get all job cards
                job_cards = await page.query_selector_all(".job-search-card")
            except:
                print("DEBUG: Job list selector not found. Taking screenshot...")
                await page.screenshot(path="debug_timeout.png")
                raise Exception("Selector timeout")

            
            
            print(f"DEBUG: Found {len(job_cards)} cards. Extracting data...")

            for card in job_cards[:25]:
                    title_el = await card.query_selector(".base-search-card__title")
                    company_el = await card.query_selector(".base-search-card__subtitle")
                    location_el = await card.query_selector(".job-search-card__location")
                    link_el = await card.query_selector("a.base-card__full-link")
                    date_el = await card.query_selector("time")

                    title = await title_el.inner_text() if title_el else "Unknown"
                    company = await company_el.inner_text() if company_el else "Unknown"
                    location = await location_el.inner_text() if location_el else "Unknown"
                    link = await link_el.get_attribute("href") if link_el else "#"
                    date_posted = await date_el.get_attribute("datetime") if date_el else "Recently"

                    # STRICT LOCATION FILTER (The Logic from before)
                    if country.lower().strip() not in location.lower().strip():
                        continue 

                    results.append({
                        "title": title.strip(),
                        "company": company.strip(),
                        "location": location.strip(),
                        "date": date_posted,
                        "link": link
                    })

        except Exception as e:
            print(f"ERROR: {e}")
        
        finally:
            await browser.close()
            
    return results

if __name__ == "__main__":
    # Test Run
    data = asyncio.run(scrape_linkedin_jobs("Python", "Egypt"))
    print(f"Final Data: {data}")