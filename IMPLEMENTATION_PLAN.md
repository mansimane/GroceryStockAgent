# StockSense — AI-Powered Kitchen Inventory Assistant

## Overview

An AI system that analyzes fridge and pantry photos using a Vision-Language Model (Qwen2.5-VL-72B on Nebius Cloud), maintains a real-time inventory, identifies out-of-stock essential pantry items, and notifies you via Telegram. Viewable on a dark-themed web dashboard with tabbed navigation (Inventory / Essential Items) and accessible through a Telegram bot powered by OpenClaw.

---

## Architecture

```text
┌──────────────┐     ┌──────────────────┐     ┌──────────────────────┐
│  Image Input │────▶│  Nebius Cloud    │────▶│   FastAPI Backend    │
│  - Dashboard │     │  Token Factory   │     │  - REST API          │
│    upload    │     │  (Qwen2.5-VL-   │     │  -
 Scan → clear old  │
│  - Telegram  │     │   72B-Instruct)  │     │    inventory → save  │
│    photo     │     │                  │     │    new results       │
└──────────────┘     └──────────────────┘     └──────────┬───────────┘
                                                         │
                      ┌──────────────────────────────────┼──────────────┐
                      │                                  │              │
                      ▼                                  ▼              ▼
              ┌──────────────┐              ┌───────────────┐  ┌──────────────┐
              │   SQLite     │              │  Tailwind CSS │  │  OpenClaw    │
              │   Database   │              │  Dashboard    │  │  + Telegram  │
              │  - inventory │              │  - In Stock   │  │  - Commands  │
              │  (reset per  │              │  - Out of     │  │  - Photos    │
              │   scan)      │              │    Stock      │  │  - Alerts    │
              └──────────────┘              │    Pantry     │  └──────────────┘
                                            │    Items      │
                                            │  - Essentials │
                                            │    tab        │
                                            └───────────────┘
```

### Data Flow (per scan)

```text
1. User uploads image (dashboard or Telegram)
2. Previous inventory is CLEARED (each scan = fresh snapshot)
3. Image sent to Qwen2.5-VL-72B via Nebius Token Factory API
4. VLM returns JSON array: [{"item": "...", "quantity": N, "location": "..."}]
5. Items saved to SQLite inventory table
6. Dashboard splits items into:
   - "In Stock": all detected items with qty > 0
   - "Out of Stock Pantry Items": essential items NOT detected in scan
7. Essential items list is a fixed set checked against scan results
```

---

## Tech Stack

| Component         | Technology                                     | Why                                      |
|-------------------|-------------------------------------------------|------------------------------------------|
| Vision Model      | Qwen2.5-VL-72B-Instruct on Nebius Cloud        | Item detection + quantity estimation     |
| API Client        | OpenAI SDK (compatible with Nebius endpoint)    | Standard VLM API interface               |
| Backend           | Python + FastAPI + Uvicorn                      | Fast to build, async support             |
| Database          | SQLite (WAL mode)                               | Simple, no setup, file-based             |
| Dashboard         | Jinja2 templates + Tailwind CSS (CDN)           | Server-rendered, dark theme, responsive  |
| Telegram Bot      | OpenClaw gateway                                | Multi-channel chat → AI agent bridge     |
| Deployment        | Nebius Cloud                                    | Free GPU compute for hackathon           |

---

## Essential Items System

A flat set of ~25 common pantry/fridge staples. If an essential item is **not detected** in a scan, it appears in the "Out of Stock Pantry Items" panel.

```python
NECESSARY_ITEMS = {
    # Dairy
    "milk", "eggs", "butter", "cheese", "yogurt", "cream",
    # Bread & grains
    "bread", "rice", "oats", "cereal",
    # Fruits & vegetables
    "onion", "garlic", "tomato", "potato", "lemon",
    # Pantry staples
    "oil", "olive oil", "salt", "pepper", "sugar",
    "soy sauce", "mustard",
    # Beverages
    "juice", "coffee", "tea",
}
```

**Out-of-stock logic**: An item is out of stock if `quantity == 0` or it was never detected. No threshold tiers — if even one unit is present, it's in stock.

---

## Dashboard UI

### Tab: Inventory (default)

Two-panel layout (2/3 + 1/3):

| Panel                       | Content                                              |
|-----------------------------|------------------------------------------------------|
| **In Stock** (left, 2/3)    | Table: Item name, Qty (green), Location              |
| **Out of Stock Pantry Items** (right, 1/3) | List of missing essential items with OUT badge |

- Each new scan **resets** the inventory (no accumulation across scans)
- Out of Stock includes both: essential items detected with qty 0 AND essential items not detected at all
- Image preview shown below the upload zone after each scan

### Tab: Essential Items

Single panel showing all tracked essential items as blue badges. Read-only reference view.

---

## Database Schema

```sql
CREATE TABLE IF NOT EXISTS inventory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL COLLATE NOCASE,
    quantity INTEGER DEFAULT 0,
    location TEXT DEFAULT 'fridge',
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS grocery_list (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name TEXT NOT NULL COLLATE NOCASE,
    needed_quantity INTEGER DEFAULT 1,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    purchased INTEGER DEFAULT 0
);
```

- **inventory**: Cleared on each new scan, then repopulated with VLM results
- **grocery_list**: Retained for Telegram bot queries (not shown on dashboard)
- Both tables cleared on app startup

---

## API Endpoints

| Method | Endpoint                | Description                                        |
|--------|-------------------------|----------------------------------------------------|
| GET    | `/`                     | Dashboard HTML page                                |
| POST   | `/api/scan`             | Upload image → clear inventory → VLM → save items  |
| GET    | `/api/inventory`        | Current inventory + missing essential items         |
| GET    | `/api/essentials`       | List of all essential item names                   |
| GET    | `/api/grocery-list`     | Auto-generated grocery list (for Telegram)         |
| PATCH  | `/api/grocery-list/:id` | Mark item as purchased                             |
| POST   | `/api/telegram/webhook` | OpenClaw webhook for Telegram bot                  |

---

## VLM Prompt

```text
System: You are a kitchen inventory assistant. Analyze the provided image
of a fridge or pantry.

Identify ALL visible food and beverage items. For each item:
- Use a specific, common name
- Estimate the quantity as a whole number
- Note the approximate location (shelf, door, drawer, counter)

Return ONLY a JSON array:
[{"item": "item name", "quantity": 1, "location": "shelf"}]

Rules:
- Count EACH INDIVIDUAL piece of loose produce separately
- For packaged items, count each distinct container as 1 unit
- Do NOT include non-food items (glass bottles, containers, utensils, etc.)
- Only include items that are actual food or beverages, not their containers
```

---

## OpenClaw + Telegram Integration

```text
User (Telegram) ──▶ OpenClaw Gateway ──▶ StockSense Agent ──▶ FastAPI Backend
                                                                    │
                                                              ┌─────┴─────┐
                                                              │ VLM       │
                                                              │ Database  │
                                                              └───────────┘
```

| Command / Action              | What Happens                                          |
|-------------------------------|-------------------------------------------------------|
| Send a fridge photo           | VLM analyzes image → updates inventory → replies      |
| "What's in my fridge?"        | Returns current inventory list with quantities        |
| "What do I need to buy?"      | Returns out-of-stock essential items                  |
| "Mark milk as purchased"      | Updates grocery list, removes item                    |

---

## Key Design Decisions

1. **Scan = snapshot**: Each image upload clears old inventory. No accumulation — the dashboard always reflects the latest scan only.
2. **Essential items are a fixed set**: Not learned over time. A curated list of ~25 common pantry staples.
3. **Out of stock = missing from scan**: If an essential item isn't detected by the VLM, it's considered out of stock. No quantity thresholds.
4. **SQLite over PostgreSQL**: Simpler for hackathon, no Docker/setup needed, WAL mode for concurrent reads.
5. **Server-rendered dashboard**: Jinja2 + Tailwind CSS instead of React. Faster to build, no build step.
6. **Non-food filtering**: VLM prompt explicitly excludes glass bottles, containers, utensils to avoid false positives.

---

## Project Structure

```
stocksense/
├── app.py              # FastAPI app, routes, startup logic
├── database.py         # SQLite operations, essential items set
├── vision.py           # Qwen2.5-VL integration via Nebius API
├── .env                # NEBIUS_API_KEY
├── templates/
│   └── index.html      # Dashboard (Tailwind CSS, dark theme)
├── static/
│   └── app.js          # Upload, tab switching, render functions
├── uploads/            # Saved scan images
└── stocksense.db       # SQLite database (auto-created)
```

---

## Risks & Mitigations

| Risk                          | Mitigation                                               |
|-------------------------------|----------------------------------------------------------|
| VLM detects non-food items    | Explicit prompt rules + "only food/beverages" instruction|
| VLM inaccurate item detection | High-quality photos, prompt tuning                       |
| Slow inference on large images| Resize images, Nebius GPU, async processing              |
| Items hidden behind others    | Encourage multiple photos                                |
| Network latency to Nebius GPU | Loading spinner with "3-8 seconds" message               |

---

## Demo Script (3-5 minutes)

1. **Problem** (30s): "Every household wastes time checking what's missing from the fridge"
2. **Live Demo — Dashboard** (90s):
   - Open dashboard, upload a fridge photo
   - VLM detects items → "In Stock" table populates
   - Missing essentials appear in "Out of Stock Pantry Items"
   - Upload a second image → previous results reset, new results shown
   - Switch to "Essential Items" tab to show tracked items
3. **Live Demo — Telegram** (60s):
   - Send a fridge photo to the Telegram bot
   - Bot replies with detected items and missing essentials
   - Ask "What do I need to buy?" → bot responds
4. **Impact** (30s): Reduce food waste, save time, never forget groceries

---

## Future Roadmap (Post-Hackathon)

- **Multi-scan accumulation**: Option to merge scans instead of replacing
- **Custom essential items**: Let users add/remove items from the essentials list via UI
- **Hardware integration**: Robot arm + mounted camera for autonomous scanning
- **Delivery integration**: One-tap ordering via Instacart / Amazon Fresh
- **Meal planning**: Suggest recipes based on current inventory
- **Multi-household**: Cloud-hosted, multi-user support
