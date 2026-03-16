"""StockSense FastAPI application."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Optional, List, Dict

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from . import database as db
from . import vision

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="StockSense", version="0.1.0")

BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}


@app.on_event("startup")
def startup():
    db.init_db()
    logger.info("Database initialized")


# ── Pages ──

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    inventory = db.get_inventory()
    for item in inventory:
        item["essential"] = db.is_necessary(item["name"])
    grocery_list = db.get_grocery_list()
    return templates.TemplateResponse("index.html", {
        "request": request,
        "inventory": inventory,
        "grocery_list": grocery_list,
        "threshold": db.STOCK_THRESHOLD,
    })


# ── API: Scan ──

@app.post("/api/scan")
async def scan_image(file: UploadFile = File(...)):
    """Upload a fridge/pantry image, analyze with VLM, update inventory."""
    
    # Validate file
    if not file:
        raise HTTPException(400, "Please upload an image file")
        
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(400, f"Unsupported file type: {file.content_type}. Use JPEG, PNG, or WebP.")

    # Save uploaded file
    ext = file.filename.split(".")[-1] if file.filename else "jpg"
    filename = f"{uuid.uuid4().hex}.{ext}"
    save_path = UPLOAD_DIR / filename

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:  # 10MB limit
        raise HTTPException(400, "Image too large. Max 10MB.")

    with open(save_path, "wb") as f:
        f.write(content)

    # Clear previous scan results and old uploads
    db.clear_inventory()
    db.clear_grocery_list()
    for old_file in UPLOAD_DIR.glob("*"):
        if old_file != save_path:
            try:
                old_file.unlink()
            except OSError:
                pass

    # Analyze with VLM
    try:
        logger.info("Calling VLM for image: %s (%d bytes)", save_path, len(content))
        items = vision.analyze_image(str(save_path))
        logger.info("VLM returned %d items: %s", len(items), items)
    except ValueError as e:
        logger.error("VLM ValueError: %s", e)
        raise HTTPException(500, str(e))
    except Exception as e:
        logger.exception("VLM analysis failed")
        raise HTTPException(500, f"Vision analysis failed: {e}")

    image_url = f"/uploads/{filename}"

    if not items:
        return JSONResponse({
            "status": "warning",
            "message": "No items detected in the image. Try a clearer photo.",
            "image_url": image_url,
            "items": [],
            "inventory_updated": [],
            "added_to_grocery": [],
        })

    # Update database
    result = db.process_scan_results(items)

    # Remember detected items as personal essentials
    for item in items:
        db.remember_essential(item["item"])

    return JSONResponse({
        "status": "success",
        "message": f"Detected {len(items)} items.",
        "image_url": image_url,
        "items": items,
        "inventory_updated": result["inventory_updated"],
        "added_to_grocery": result["added_to_grocery"],
    })


# ── API: Inventory ──

@app.get("/api/inventory")
async def get_inventory(location: Optional[str] = None):
    items = db.get_inventory(location)
    for item in items:
        item["essential"] = db.is_necessary(item["name"])
    return JSONResponse({
        "items": items,
        "total": len(items),
        "low_stock": sum(1 for i in items if i["quantity"] < db.STOCK_THRESHOLD),
    })


# ── API: Grocery List (10 Essentials) ──

ESSENTIALS_10 = [
    "milk", "eggs", "bread", "butter", "cheese",
    "yogurt", "greens", "lettuce", "pepper", "banana",
]

@app.get("/api/grocery-list")
async def get_grocery_list(include_purchased: bool = False):
    inventory = db.get_inventory()

    # Build set of detected item names (lowercase)
    detected = set()
    for item in inventory:
        detected.add(item["name"].lower().strip())

    essentials = []
    need_count = 0
    for name in ESSENTIALS_10:
        have = any(name in d or d in name for d in detected)
        essentials.append({"name": name, "have": have})
        if not have:
            need_count += 1

    return JSONResponse({"items": essentials, "total": need_count})


@app.patch("/api/grocery-list/{item_id}")
async def update_grocery_item(item_id: int):
    row = db.mark_purchased(item_id)
    if not row:
        raise HTTPException(404, "Grocery list item not found")
    return JSONResponse({"status": "updated", "item": row})


# ── API: Telegram Webhook (for Person 2 / OpenClaw) ──

@app.post("/api/telegram/webhook")
async def telegram_webhook(request: Request):
    """
    Webhook endpoint for OpenClaw to forward Telegram messages.

    Expected payload from OpenClaw:
    {
        "message": "text or command",
        "image": "base64 encoded image (optional)",
        "user_id": "telegram user id"
    }
    """
    body = await request.json()
    message = body.get("message", "").strip().lower()
    image_b64 = body.get("image")

    # Image analysis flow
    if image_b64:
        try:
            import base64
            image_bytes = base64.b64decode(image_b64)
            items = vision.analyze_image_bytes(image_bytes)
            result = db.process_scan_results(items)

            item_lines = [f"  {i['item']}: {i['quantity']} units" for i in items]
            grocery_lines = [f"  {g['item_name']}: need {g['needed_quantity']} more" for g in result["added_to_grocery"]]

            reply = f"Found {len(items)} items:\n" + "\n".join(item_lines)
            if grocery_lines:
                reply += f"\n\n{len(grocery_lines)} items low/out of stock:\n" + "\n".join(grocery_lines)

            return JSONResponse({"reply": reply})

        except Exception as e:
            logger.exception("Telegram image analysis failed")
            return JSONResponse({"reply": f"Error analyzing image: {e}"})

    # Text command flow
    if "what" in message and ("fridge" in message or "inventory" in message or "have" in message):
        items = db.get_inventory()
        if not items:
            return JSONResponse({"reply": "No inventory data yet. Send me a fridge photo!"})
        lines = [f"  {i['name']}: {i['quantity']} units" for i in items]
        return JSONResponse({"reply": "Current inventory:\n" + "\n".join(lines)})

    if "buy" in message or "need" in message or "grocery" in message or "list" in message:
        items = db.get_grocery_list()
        if not items:
            return JSONResponse({"reply": "Grocery list is empty! Everything is well-stocked."})
        lines = [f"  {i['item_name']}: need {i['needed_quantity']}" for i in items]
        return JSONResponse({"reply": "Grocery list:\n" + "\n".join(lines)})

    if "mark" in message and "purchased" in message:
        # Try to extract item name: "mark milk as purchased"
        words = message.replace("mark", "").replace("as purchased", "").replace("purchased", "").strip()
        if words:
            grocery_items = db.get_grocery_list()
            for gi in grocery_items:
                if words in gi["item_name"].lower():
                    db.mark_purchased(gi["id"])
                    return JSONResponse({"reply": f"Marked '{gi['item_name']}' as purchased!"})
            return JSONResponse({"reply": f"Couldn't find '{words}' in your grocery list."})

    return JSONResponse({
        "reply": "I can help! Try:\n"
                 "  - Send a fridge photo for scanning\n"
                 "  - 'What's in my fridge?'\n"
                 "  - 'What do I need to buy?'\n"
                 "  - 'Mark milk as purchased'"
    })
