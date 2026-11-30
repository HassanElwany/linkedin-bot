# LinkedIn Job Hunter Bot

[![Tests](https://github.com/HassanElwany/linkedin-bot/actions/workflows/tests.yml/badge.svg)](https://github.com/HassanElwany/linkedin-bot/actions/workflows/tests.yml)

Async Telegram bot that asks for a job title and a country, reads LinkedIn's public job search for posts from the past week, and sends the matches to the chat.

Two Python processes do the work. A [FastAPI](https://fastapi.tiangolo.com/) service opens the search in headless Chromium with [Playwright](https://playwright.dev/python/). A [python-telegram-bot](https://python-telegram-bot.org/) process runs the conversation and calls that API over HTTP. Each search lives only for that request.

Built by [Hassan Elwany](https://github.com/HassanElwany), a Python automation and API developer in Riyadh.

## Features

- Telegram conversation: `/start`, then a job title, then a country. `/cancel` stops the conversation, and `/start` begins it again.
- Every search uses LinkedIn's past-week filter (`f_TPR=r604800`), so the results page is limited to posts from the last seven days.
- Location check: a card is kept when the country you typed appears in that card's location text. A search for Saudi Arabia drops a card located in Qatar.
- The results page is scrolled before it is read, so cards LinkedIn loads while the page moves are included.
- At most 25 cards are read. The bot sends them in messages of up to 10 jobs, then offers a button that sends `/start`.
- When LinkedIn redirects to a login or auth wall, the scrape stops and the search comes back empty.
- The bot token, API address, request timeout, log level, and headless mode come from environment variables.

## How a search runs

1. You send `/start` and reply with a job title and a country.
2. The bot calls `GET /search?job=...&country=...`.
3. The API opens `https://www.linkedin.com/jobs/search` in Chromium with your keywords, your location, and the past-week filter.
4. It scrolls the page, reads up to 25 cards (title, company, location, posted date, and link), and drops cards that fail the location check.
5. The bot formats the remaining jobs as Telegram Markdown and sends them.

The location check compares text. It lowercases both strings and collapses whitespace, then looks for the country inside the location line. Type the country the way LinkedIn writes it: `Saudi Arabia` matches `Riyadh, Saudi Arabia`. `USA` matches a location only when that location contains `USA`. `Remote` keeps cards whose location text contains `remote`.

## Quick start

Requirements: Python 3.10 or newer, and a Telegram account.

1. Open [@BotFather](https://t.me/BotFather), send `/newbot`, and copy the token it gives you.
2. Clone the repo and install it:

```bash
git clone https://github.com/HassanElwany/linkedin-bot.git
cd linkedin-bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
```

On Windows, activate the virtualenv with `.venv\Scripts\activate`.

3. Create a local env file and set the token:

```bash
cp .env.example .env
```

```bash
TELEGRAM_BOT_TOKEN=123456:replace-me
```

`.env` stays on your machine. It is listed in `.gitignore`.

4. Start the API and the bot in two terminals, with the virtualenv active in both:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

```bash
python -m app.bot
```

5. Open the bot in Telegram and send `/start`.

A search launches Chromium and often takes 10–20 seconds. You can call the API on its own:

```bash
curl -sS --get "http://127.0.0.1:8000/search" \
  --data-urlencode "job=Python Developer" \
  --data-urlencode "country=Saudi Arabia"
```

If LinkedIn shows a login wall, that call returns an empty `data` list.

## Configuration

Values are read from the environment and from a `.env` file in the project root. Copy `.env.example` to start.

| Variable | Default | Used by | Purpose |
| --- | --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | empty | Bot | Token from BotFather. The bot refuses to start without it. |
| `API_BASE_URL` | `http://127.0.0.1:8000` | Bot | Search API the bot calls. |
| `API_TIMEOUT_SECONDS` | `60` | Bot | How long the bot waits for one search. |
| `LOG_LEVEL` | `INFO` | API and bot | `DEBUG`, `INFO`, `WARNING`, or `ERROR`. |
| `HEADLESS` | `true` | API | Set to `false` to show the Chromium window on your machine. |

Only the bot process reads `TELEGRAM_BOT_TOKEN`. Job titles and country names are limited to 200 characters.

`GET /` returns a short status payload:

```json
{"status": "online", "message": "Job search API is ready"}
```

`GET /search` requires `job` and `country`. A completed search looks like this:

```json
{
  "status": "success",
  "count": 1,
  "data": [
    {
      "title": "Python Developer",
      "company": "Example Co",
      "location": "Riyadh, Saudi Arabia",
      "date": "2026-11-01",
      "link": "https://www.linkedin.com/jobs/view/..."
    }
  ]
}
```

`date` is the `datetime` attribute LinkedIn puts on the card, or `Recently` when that attribute is missing. An empty result adds a `message`. A missing query parameter is HTTP 422. A blank or oversized query is HTTP 400. A browser or network failure is HTTP 502, with a short message in place of the underlying exception text.

## Project structure

```
app/
  bot.py          Telegram conversation
  config.py       Environment settings
  formatting.py   Telegram Markdown for job messages
  main.py         FastAPI app: GET / and GET /search
  parsing.py      Search URL, location check, and card text cleanup
  scraper.py      Playwright scrape of LinkedIn's public job search
tests/            Offline pytest suite
```

`parsing.py` and `formatting.py` are pure Python. The scraper and the bot are the only places that talk to the network.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The suite covers URL building, the location check, card cleanup, message formatting, settings, and the API with the scraper replaced by a fake. Pytest stays offline.

## Troubleshooting

- The bot says it cannot reach the search API. Start `uvicorn` and point `API_BASE_URL` at that process. The bot waits `API_TIMEOUT_SECONDS` (60 by default) for a reply.
- The search comes back with no jobs. LinkedIn may have shown a login page, or the country text may not appear in the location lines. On a login wall the API writes `debug_blocked.png`. When the job-card markup never appears it writes `debug_timeout.png`. Both files are gitignored.
- Chromium fails to launch. Run `python -m playwright install chromium` inside the same virtualenv.
- The bot stops immediately and names `TELEGRAM_BOT_TOKEN`. Copy `.env.example` to `.env` and set the token from BotFather.

## Responsible use

Use this for a personal search you start yourself from Telegram, and keep the number of searches small. LinkedIn's terms of use restrict automated collection of its pages. The scraper stops when LinkedIn redirects to a login wall; leave it stopped rather than retrying in a loop. Do not use the project to bypass access controls, collect listings in bulk, or republish what it returns. You are responsible for following LinkedIn's terms and the laws that apply where you run it.

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, tests, and how configuration changes should be made.

## License

Released under the [MIT License](LICENSE). Copyright 2026 Hassan Elwany.
