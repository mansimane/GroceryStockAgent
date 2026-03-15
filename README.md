# StockSense

AI-powered kitchen inventory assistant. Snap a photo of your fridge, get an instant inventory and auto-generated grocery list.

Built with Qwen2-VL-72B-Instruct on Nebius Cloud + FastAPI + SQLite.

## Quick Start

```bash
pip install -r stocksense/requirements.txt
cp stocksense/.env.example stocksense/.env   # Add your NEBIUS_API_KEY
python3 -m uvicorn stocksense.app:app --reload
```

Run from the repo root (`nebius-hackathon/`), not from inside `stocksense/`.

Open http://localhost:8000

## How It Works

1. Upload a fridge/pantry photo on the dashboard
2. Qwen2-VL-72B analyzes the image and detects all food items with quantities
3. Items are stored in inventory; anything below 3 units goes to the grocery list
4. Mark items as purchased when you buy them

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/scan` | Upload image for VLM analysis |
| GET | `/api/inventory` | Current inventory |
| GET | `/api/grocery-list` | Auto-generated grocery list |
| PATCH | `/api/grocery-list/:id` | Mark item purchased |
| POST | `/api/telegram/webhook` | OpenClaw/Telegram webhook |

## Telegram Bot (via OpenClaw)

The `/api/telegram/webhook` endpoint accepts messages from OpenClaw. Supports:
- Send a fridge photo for analysis
- "What's in my fridge?"
- "What do I need to buy?"
- "Mark milk as purchased"
