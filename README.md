# StockSense

StockSense is a multimodal kitchen inventory assistant that combines vision-language models, a web dashboard, Telegram messaging, and robot policy learning. Snap a photo of your fridge or pantry, get an instant inventory, and see which essential items are missing.

Built with Qwen2.5-VL-72B-Instruct on Nebius Cloud + FastAPI + SQLite, with a robotics roadmap for a SoloTech arm that learns policies to open pantry/fridge doors and position the camera for repeatable scans.

## Demo Screenshots

### Fridge Scan with Missing Essentials

![StockSense fridge scan showing detected items and missing pantry essentials](<stocksense/demo_images/Screenshot 2026-05-14 at 8.45.47 PM.png>)

### Full Fridge Inventory Scan

![StockSense full fridge scan showing detected inventory and out-of-stock essentials](<stocksense/demo_images/Screenshot 2026-05-14 at 8.48.53 PM.png>)

## Architecture

![Image Upload and Inventory](Image_Upload_and_Inventory-2026-03-15-234059.png)

## Vision Pipeline

![Grocery Item Vision Pipeline](Grocery_Item_Vision_Pipeline-2026-03-15-234018.png)

## Demo Video

[![StockSense Demo](https://img.youtube.com/vi/DYS_DqLoucU/maxresdefault.jpg)](https://youtu.be/DYS_DqLoucU)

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
2. Qwen2.5-VL-72B analyzes the image and detects all food items with quantities
3. Items split into **In Stock** and **Out of Stock Pantry Items**
4. Out of stock shows essential items not detected in the scan
5. Robot policy learning enables a SoloTech arm to learn repeatable door-opening and camera-positioning behaviors for automated scans
6. Each new scan resets the inventory (fresh snapshot every time)

## Dashboard

- **Inventory tab**: In Stock table (left) + Out of Stock Pantry Items (right)
- **Essential Items tab**: View all tracked essential pantry staples

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/scan` | Upload image → clear inventory → VLM analysis → save |
| GET | `/api/inventory` | Current inventory + missing essentials |
| GET | `/api/essentials` | List of all essential item names |
| GET | `/api/grocery-list` | Auto-generated grocery list (for Telegram) |
| PATCH | `/api/grocery-list/:id` | Mark item purchased |
| POST | `/api/telegram/webhook` | OpenClaw/Telegram webhook |

## Telegram Bot (via OpenClaw)

The `/api/telegram/webhook` endpoint accepts messages from OpenClaw. Supports:
- Send a fridge photo for analysis
- "What's in my fridge?"
- "What do I need to buy?"
- "Mark milk as purchased".
