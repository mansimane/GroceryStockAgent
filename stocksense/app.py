"""StockSense FastAPI application."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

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
    db.clear_inventory()
    db.clear_grocery_list_all()
    logger.info("Database initialized and cleared")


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

    # Analyze with VLM
    try:
        items = vision.analyze_image(str(save_path))
    except ValueError as e:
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

    # Clear previous inventory before updating with new scan
    db.clear_inventory()

    # Update database
    result = db.process_scan_results(items)

    return JSONResponse({
        "status": "success",
        "message": f"Detected {len(items)} items. {len(result['added_to_grocery'])} added to grocery list.",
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

    # Find essential items missing from inventory
    found_names = {item["name"].lower().strip() for item in items}
    missing = []
    for essential in sorted(db.NECESSARY_ITEMS):
        # Check if any inventory item matches this essential
        matched = any(essential in n or n in essential for n in found_names)
        if not matched:
            missing.append({
                "name": essential,
                "quantity": 0,
                "location": "",
                "essential": True,
                "missing": True,
            })

    return JSONResponse({
        "items": items,
        "missing_essentials": missing,
        "total": len(items),
    })


# ── API: Essential Items ──

@app.get("/api/essentials")
async def get_essentials():
    return JSONResponse({
        "items": sorted(db.NECESSARY_ITEMS),
    })


# ── API: Grocery List ──

@app.get("/api/grocery-list")
async def get_grocery_list(include_purchased: bool = False):
    items = db.get_grocery_list(include_purchased)
    return JSONResponse({"items": items, "total": len(items)})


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
