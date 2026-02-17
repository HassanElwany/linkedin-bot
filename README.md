Project: LinkedIn Job Hunter Bot
Short Description: An asynchronous Telegram bot that scrapes fresh LinkedIn job postings based on user preferences, built with FastAPI and Playwright.

1. The Problem
Checking LinkedIn every day for specific roles is tedious. I wanted a way to get the latest jobs delivered directly to my chat app (Telegram) without logging into a browser. I also wanted to solidify my understanding of Python Microservices and Asynchronous Programming.

2. How It Works (Architecture)
The project is split into two independent services (Microservices pattern):

The Brain (API): A FastAPI backend that accepts search requests, launches a headless browser (Playwright), and scrapes data from LinkedIn.

The Interface (Bot): A Telegram bot that handles the user conversation and "talks" to the API to fetch results.

3. Tech Stack
Language: Python 3.10+

Backend Framework: FastAPI (chosen for async capabilities)

Scraping: Playwright (headless Chromium browser)

Interface: python-telegram-bot

HTTP Client: httpx (Async requests)

Deployment: Linux Systemd Services (running on Fedora Server)

4. Key Features
Real-time Scraping: Fetches live data, not cached.

Strict Filtering: Validates job location to ensure "Saudi Arabia" searches don't return jobs from "Qatar" (a common LinkedIn search issue).

Freshness Guarantee: Automatically applies LinkedIn's "Past Week" filter to ignore old listings.

Anti-Blocking: Uses browser context rotation and headers to mimic human behavior and avoid immediate IP bans.

User Experience: Pagination logic to deliver 25 jobs in clean, readable chunks.

5. Challenges & Solutions (The "Engineering" Part)
During development, I encountered several "real world" hurdles:

Challenge 1: The "Lazy Load" Issue

Problem: LinkedIn only loads the first 8-10 jobs initially. My scraper was missing the rest.

Solution: I implemented a scrolling logic in Playwright that mimics a mouse wheel to trigger the JavaScript lazy-loader before extracting data.

Challenge 2: Location Mismatches

Problem: Searching for "Tea Boy" in "Saudi Arabia" returned jobs in neighboring countries like Qatar.

Solution: I added a Python-side validation layer. The scraper now checks if the user's requested country string exists inside the job's location text. If not, the job is discarded.

Challenge 3: Blocking the Event Loop

Problem: Initially, the bot would freeze for everyone while one person was searching.

Solution: I rebuilt the scraping engine using asyncio and httpx. Now, the bot can handle new messages while the heavy scraping task runs in the background.

6. Installation & Setup
Prerequisites: Python 3.9+, Telegram Bot Token.

Bash
# 1. Clone the repo
git clone https://github.com/HassanElwany/linkedin-bot.git
cd linkedin-bot

# 2. Create Virtual Env
python3 -m venv venv
source venv/bin/activate

# 3. Install Dependencies
pip install -r requirements.txt
playwright install chromium

# 4. Setup Secrets
# Create a .env file and add:
# TELEGRAM_BOT_TOKEN=your_token_here

# 5. Run the Services 
uvicorn app.main:app --reload  # Terminal 1 (API)
python -m app.bot              # Terminal 2 (Bot)
7. Future Improvements
Database Integration: Save user preferences (e.g., "Software Engineer" + "Egypt") in PostgreSQL so users don't have to type them every time.

Daily Alerts: A background cron job that runs every morning and proactively sends new jobs to subscribed users.

Dockerization: Containerize the application for easier deployment on cloud platforms like AWS or DigitalOcean.