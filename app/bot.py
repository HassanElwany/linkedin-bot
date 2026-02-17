import logging
import httpx
from telegram import Update,ReplyKeyboardMarkup,ReplyKeyboardRemove, KeyboardButton
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters, ConversationHandler
from app.config import settings


# setup logging for display errors in terminal
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO)

# define steps in the converstion

JOB, COUNTRY = range(2)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Hello! I am your Job Hunt Assistant.\n\n"
        "Let's find your next job. First, tell me: \n"
        "**What job title are you looking for?** (e.g., Python Developer)"
    )
    return JOB

async def receive_job(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_job = update.message.text
    context.user_data['job'] = user_job

    await update.message.reply_text(
        f"Great! Searching for **{user_job}**.\n"
        "Now, **which country** should I search in? (e.g., Egypt, USA, Remote)"
    )

    return COUNTRY

async def receive_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_country = update.message.text
    user_job = context.user_data['job']

    await update.message.reply_text(
        f"🔎 Searching LinkedIn for **{user_job}** in **{user_country}**...\n"
        "This might take 10-20 seconds. Please wait."
    )

    async with httpx.AsyncClient() as client:
        try:
            # assuming fastAPI is runing localy on 8000 port
            response = await client.get(
                "http://127.0.0.1:8000/search",
                params={"job": user_job, "country": user_country},
                timeout=60.0
            )

            # Create a restart button layout
            reply_keyboard = [["/start 🔄 Search Again"]]
            markup = ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=True, resize_keyboard=True)

            if response.status_code == 200:
                data = response.json()
                jobs = data.get("data", [])

                if not jobs:
                    await update.message.reply_text("😔 I found no jobs. Try a different title or country.",
                                                    reply_markup=markup # Show button even if failed
                    )

                else:
                    await update.message.reply_text(f"🎉 **Found {len(jobs)} fresh jobs!** Sending them now...", parse_mode='Markdown')

                    # CHUNK LOGIC: Send in batches of 10
                    # Python slicing: [0:10], [10:20], [20:30]
                    chunk_size = 10
                    for i in range(0, len(jobs), chunk_size):
                        chunk = jobs[i:i + chunk_size]
                        
                        message = ""
                        for job in chunk:
                            message += (
                                f"📌 **{job['title']}**\n"
                                f"🏢 {job['company']} ({job['location']})\n"
                                f"📅 Posted: {job['date']}\n"
                                f"🔗 [Apply Now]({job['link']})\n\n"
                            )
                        
                        # Send this batch
                        await update.message.reply_text(
                            message, 
                            parse_mode='Markdown', 
                            disable_web_page_preview=True
                        )
                    
                    # Send the restart button at the very end
                    await update.message.reply_text("✅ Search Complete.", reply_markup=markup)
            else:
                await update.message.reply_text("⚠️ My Brain (The API) returned an error.",
                                                reply_markup=markup
                                                )        

        except Exception as e:
            await update.message.reply_text(f"❌ Error connecting to backend: {e}", reply_markup=markup)

    return ConversationHandler.END # End the conversation

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Search canceled. Type /start to try again.")
    return ConversationHandler.END

# --- Main Execution ---
if __name__ == '__main__':
    # Build the Bot
    application = ApplicationBuilder().token(settings.TELEGRAM_BOT_TOKEN).build()

    # Define the Conversation Flow
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            JOB: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_job)],
            COUNTRY: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_country)],
        },
        fallbacks=[CommandHandler('cancel', cancel)]
    )

    application.add_handler(conv_handler)

    print("🤖 Bot is running...")
    application.run_polling()