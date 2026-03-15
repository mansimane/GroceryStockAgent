"""StockSense Telegram Bot — send fridge photos, check inventory, manage grocery list."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from . import database as db
from . import vision

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")


# ── Helpers ──

def _fmt_inventory(items: list[dict]) -> str:
    if not items:
        return "No inventory data yet. Send me a fridge photo!"
    lines = []
    for i in items:
        marker = " ⚠️" if i["quantity"] < db.get_threshold(i["name"]) and db.is_necessary(i["name"]) else ""
        lines.append(f"  • {i['name']}: {i['quantity']} units{marker}")
    return "📦 *Current inventory:*\n" + "\n".join(lines)


def _fmt_grocery(items: list[dict]) -> str:
    if not items:
        return "✅ Grocery list is empty — everything is well-stocked!"
    lines = [f"  • {i['item_name']}: need {i['needed_quantity']}" for i in items]
    return "🛒 *Grocery list:*\n" + "\n".join(lines)


# ── Command Handlers ──

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to *StockSense*!\n\n"
        "I help you track what's in your fridge and what you need to buy.\n\n"
        "*Commands:*\n"
        "/scan — Reply with a fridge photo to scan\n"
        "/inventory — View current inventory\n"
        "/grocery — View grocery list\n"
        "/bought <item> — Mark an item as purchased\n"
        "/help — Show this message\n\n"
        "Or just send me a photo of your fridge anytime!",
        parse_mode="Markdown",
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cmd_start(update, context)


async def cmd_inventory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    items = db.get_inventory()
    for item in items:
        item["essential"] = db.is_necessary(item["name"])
    await update.message.reply_text(_fmt_inventory(items), parse_mode="Markdown")


async def cmd_grocery(update: Update, context: ContextTypes.DEFAULT_TYPE):
    items = db.get_grocery_list()
    await update.message.reply_text(_fmt_grocery(items), parse_mode="Markdown")


async def cmd_bought(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /bought <item name>\nExample: /bought milk")
        return

    search = " ".join(context.args).lower()
    grocery_items = db.get_grocery_list()

    for gi in grocery_items:
        if search in gi["item_name"].lower():
            db.mark_purchased(gi["id"])
            await update.message.reply_text(f"✅ Marked *{gi['item_name']}* as purchased!", parse_mode="Markdown")
            return

    await update.message.reply_text(f"Couldn't find '{search}' in your grocery list.")


# ── Photo Handler ──

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Analyze a photo sent by the user."""
    msg = await update.message.reply_text("🔍 Analyzing your photo...")

    photo = update.message.photo[-1]  # highest resolution
    file = await context.bot.get_file(photo.file_id)
    image_bytes = await file.download_as_bytearray()

    try:
        items = vision.analyze_image_bytes(bytes(image_bytes))
    except Exception as e:
        logger.exception("VLM analysis failed")
        await msg.edit_text(f"❌ Analysis failed: {e}")
        return

    if not items:
        await msg.edit_text("Couldn't detect any items. Try a clearer photo with better lighting.")
        return

    result = db.process_scan_results(items)

    item_lines = [f"  • {i['item']}: {i['quantity']} units" for i in items]
    reply = f"📸 *Found {len(items)} items:*\n" + "\n".join(item_lines)

    if result["added_to_grocery"]:
        grocery_lines = [f"  • {g['item_name']}: need {g['needed_quantity']} more" for g in result["added_to_grocery"]]
        reply += f"\n\n🛒 *{len(result['added_to_grocery'])} items added to grocery list:*\n" + "\n".join(grocery_lines)

    await msg.edit_text(reply, parse_mode="Markdown")


# ── Text Message Handler ──

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle free-text messages with simple keyword matching."""
    text = update.message.text.lower().strip()

    if any(kw in text for kw in ("fridge", "inventory", "what do i have", "what's in")):
        await cmd_inventory(update, context)
    elif any(kw in text for kw in ("buy", "need", "grocery", "shopping", "list")):
        await cmd_grocery(update, context)
    else:
        await update.message.reply_text(
            "Send me a photo of your fridge, or try /inventory or /grocery."
        )


# ── Main ──

def main():
    if not TELEGRAM_BOT_TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN is not set. Add it to stocksense/.env")

    db.init_db()

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("inventory", cmd_inventory))
    app.add_handler(CommandHandler("grocery", cmd_grocery))
    app.add_handler(CommandHandler("bought", cmd_bought))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    logger.info("StockSense Telegram bot starting (polling mode)...")
    app.run_polling()


if __name__ == "__main__":
    main()
