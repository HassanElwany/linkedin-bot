"""Telegram conversation that collects a job title and country, then prints matches."""

from __future__ import annotations

import logging

import httpx
from telegram import ReplyKeyboardMarkup, Update
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from app.config import configure_logging, settings
from app.formatting import chunk_jobs, escape_markdown, format_job_chunk
from app.parsing import MAX_QUERY_LENGTH

logger = logging.getLogger(__name__)

JOB, COUNTRY = range(2)

NO_JOBS_TEXT = "😔 I found no jobs. Try a different title or country."
API_ERROR_TEXT = "⚠️ The search API returned an error."
LINKEDIN_ERROR_TEXT = "⚠️ I could not reach LinkedIn just now. Please try again in a little while."
CONNECTION_ERROR_TEXT = (
    "❌ I could not reach the search API. Start it, then send /start to try again."
)
TIMEOUT_TEXT = "❌ The search timed out. Please try again in a moment."


def _again_keyboard() -> ReplyKeyboardMarkup:
    """Keyboard whose button sends /start so the person can search again."""
    return ReplyKeyboardMarkup(
        [["/start 🔄 Search Again"]],
        one_time_keyboard=True,
        resize_keyboard=True,
    )


async def _reply(
    message,
    text: str,
    *,
    markup: ReplyKeyboardMarkup | None = None,
    markdown: bool = False,
) -> None:
    """Send a reply. If Telegram rejects the Markdown, send the text plain."""
    extra: dict[str, object] = {}
    if markup is not None:
        extra["reply_markup"] = markup
    if markdown:
        try:
            await message.reply_text(
                text,
                parse_mode="Markdown",
                disable_web_page_preview=True,
                **extra,
            )
            return
        except TelegramError:
            logger.exception("Telegram rejected Markdown; sending plain text")
    await message.reply_text(text, **extra)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Ask for the job title and begin the conversation."""
    message = update.message
    if message is None:
        return JOB
    await _reply(
        message,
        "👋 Hello! I am your Job Hunt Assistant.\n\n"
        "Let's find your next job. First, tell me: \n"
        "**What job title are you looking for?** (e.g., Python Developer)",
        markdown=True,
    )
    return JOB


async def receive_job(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Store the job title and ask which country to search."""
    message = update.message
    if message is None or not message.text:
        return JOB
    user_job = message.text.strip()
    if not user_job:
        await _reply(message, "Please send a job title, for example Python Developer.")
        return JOB
    if len(user_job) > MAX_QUERY_LENGTH:
        await _reply(message, "That job title is too long. Please send a shorter one.")
        return JOB

    if context.user_data is None:
        await _reply(message, "I could not store that. Please send /start to try again.")
        return ConversationHandler.END
    context.user_data["job"] = user_job

    safe_job = escape_markdown(user_job)
    await _reply(
        message,
        f"Great! Searching for **{safe_job}**.\n"
        "Now, **which country** should I search in? (e.g., Egypt, USA, Remote)",
        markdown=True,
    )
    return COUNTRY


async def receive_country(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Call the search API and send matching jobs back to the chat."""
    message = update.message
    if message is None or message.text is None:
        return COUNTRY
    user_country = message.text.strip()
    if not user_country:
        await _reply(message, "Please send a country, for example Egypt.")
        return COUNTRY
    if len(user_country) > MAX_QUERY_LENGTH:
        await _reply(message, "That country name is too long. Please send a shorter one.")
        return COUNTRY

    user_data = context.user_data or {}
    user_job = user_data.get("job")
    if not isinstance(user_job, str) or not user_job.strip():
        await _reply(message, "I lost the job title. Send /start to begin again.")
        return ConversationHandler.END

    markup = _again_keyboard()
    safe_job = escape_markdown(user_job)
    safe_country = escape_markdown(user_country)
    await _reply(
        message,
        f"🔎 Searching LinkedIn for **{safe_job}** in **{safe_country}**...\n"
        "This might take 10-20 seconds. Please wait.",
        markdown=True,
    )

    url = f"{settings.API_BASE_URL.rstrip('/')}/search"
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                url,
                params={"job": user_job, "country": user_country},
                timeout=settings.API_TIMEOUT_SECONDS,
            )
    except httpx.TimeoutException:
        logger.exception("Search API timed out")
        await _reply(message, TIMEOUT_TEXT, markup=markup)
        return ConversationHandler.END
    except httpx.HTTPError:
        logger.exception("Search API request failed")
        await _reply(message, CONNECTION_ERROR_TEXT, markup=markup)
        return ConversationHandler.END

    if response.status_code == 502:
        logger.error("Search API could not reach LinkedIn (HTTP 502)")
        await _reply(message, LINKEDIN_ERROR_TEXT, markup=markup)
        return ConversationHandler.END
    if response.status_code != 200:
        logger.error("Search API returned HTTP %s", response.status_code)
        await _reply(message, API_ERROR_TEXT, markup=markup)
        return ConversationHandler.END

    try:
        data = response.json()
    except ValueError:
        logger.exception("Search API returned invalid JSON")
        await _reply(message, API_ERROR_TEXT, markup=markup)
        return ConversationHandler.END

    raw_jobs = data.get("data", []) if isinstance(data, dict) else []
    jobs = [job for job in raw_jobs if isinstance(job, dict)] if isinstance(raw_jobs, list) else []
    if not jobs:
        await _reply(message, NO_JOBS_TEXT, markup=markup)
        return ConversationHandler.END

    await _reply(
        message,
        f"🎉 **Found {len(jobs)} fresh jobs!** Sending them now...",
        markdown=True,
    )
    for chunk in chunk_jobs(jobs):
        await _reply(message, format_job_chunk(chunk), markdown=True)
    await _reply(message, "✅ Search Complete.", markup=markup)
    logger.info("Sent %s jobs to chat", len(jobs))
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Stop the current search conversation."""
    message = update.message
    if message is not None:
        await _reply(message, "❌ Search canceled. Type /start to try again.")
    return ConversationHandler.END


def build_application() -> Application:
    """Build the Telegram application. Raises if ``TELEGRAM_BOT_TOKEN`` is missing."""
    application = ApplicationBuilder().token(settings.require_telegram_token()).build()
    conversation = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            JOB: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_job)],
            COUNTRY: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_country)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )
    application.add_handler(conversation)
    return application


def main() -> None:
    """Start long-polling. This process has to stay up while the bot is in use."""
    configure_logging()
    application = build_application()
    logger.info("Bot is running")
    application.run_polling()


if __name__ == "__main__":
    main()
