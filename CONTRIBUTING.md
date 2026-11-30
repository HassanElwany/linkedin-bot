# Contributing

Thanks for helping improve LinkedIn Job Hunter Bot.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m playwright install chromium
cp .env.example .env
```

`python -m playwright install chromium` downloads a browser. You need it for a live search. The test suite does not need it.

Put a token from [@BotFather](https://t.me/BotFather) in `.env` when you want to run the bot. `.env` is gitignored. Do not commit a real token, and do not put tokens in issues or pull requests.

## Tests

```bash
pytest
```

Add or update tests when you change URL building, the location check, card cleanup, or message formatting. Keep tests offline. A test that calls LinkedIn, Telegram, or any other network service does not belong in this suite.

`requirements.txt` and the `dependencies` list in `pyproject.toml` name the same runtime packages. Update both when you add or remove one.

## Pull requests

Open a pull request against `main` and describe the behavior you changed.

- This project searches LinkedIn jobs from Telegram. Please discuss a change that would give it a different job before opening a large pull request.
- Add type hints and a short docstring on new public functions.
- Log failures around network and browser calls. Keep tokens and `.env` contents out of logs and error responses.
- Put new configuration in an environment variable. Give it a default in `app/config.py`, a line in `.env.example`, and a row in the README configuration table.

## Reports

When something fails, include the command you ran, the Python version, and the relevant log lines. A screenshot the scraper saved (`debug_blocked.png` or `debug_timeout.png`) is useful when LinkedIn shows a login page or an unexpected layout. Do not include your bot token.
