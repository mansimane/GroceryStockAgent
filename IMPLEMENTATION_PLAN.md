# StockSense — AI-Powered Kitchen Inventory Assistant

## Overview

An AI system that analyzes fridge and pantry photos using Vision-Language Models, maintains a smart inventory database that learns over time, auto-generates a grocery list when items drop below 3 units, and notifies you via Telegram. Viewable on a real-time web dashboard and accessible through a Telegram bot powered by OpenClaw.

---

## Architecture

### System Overview

```mermaid
graph TB
    subgraph Inputs["Input Sources"]
        direction TB
        WEB["Web Dashboard<br/>Photo Upload"]
        TG["Telegram Bot<br/>Photo + Commands"]
        ROBOT["Robot + Camera<br/>Autonomous Scan"]
    end

    subgraph Cloud["Nebius Cloud (GPU)"]
        VLM["Qwen2.5-VL-72B-Instruct<br/>Vision Language Model"]
    end

    subgraph Core["FastAPI Backend"]
        API["REST API"]
        VISION["Vision Pipeline<br/>Image → Base64 → Prompt → Parse"]
        LOGIC["Business Logic<br/>Inventory + Grocery Engine"]
    end

    subgraph DB["SQLite Database"]
        INV["inventory"]
        ESS["my_essentials"]
    end

    subgraph Outputs["User Interfaces"]
        DASH["Web Dashboard<br/>Detected Items + Grocery List"]
        TGOUT["Telegram Notifications<br/>Stock Alerts + Commands"]
        ROBOT3D["3D Robot Visualization<br/>Three.js Demo"]
    end

    WEB -->|"Upload Photo"| API
    TG -->|"OpenClaw Webhook"| API
    ROBOT -->|"Camera Capture"| API

    API --> VISION
    VISION <-->|"Base64 + Prompt / JSON Response"| VLM
    VISION --> LOGIC
    LOGIC --> INV
    LOGIC --> ESS

    INV --> DASH
    ESS --> DASH
    INV --> TGOUT
    ESS --> TGOUT
    INV --> ROBOT3D

    style ROBOT fill:#ff9800,color:#000
    style ROBOT3D fill:#ff9800,color:#000
    style VLM fill:#7c3aed,color:#fff
    style DASH fill:#10b981,color:#000
    style TGOUT fill:#3b82f6,color:#fff
```

### Robot Integration

```mermaid
graph TB
    subgraph Robot["Robot System (Future Hardware)"]
        ARM["SoloTech Robot Arm"]
        CAM["Mounted Camera"]
        CTRL["Robot Controller"]
    end

    subgraph Current["Current Demo"]
        JS3D["Three.js 3D Scene"]
        ANIM["Robot Animation<br/>Approach → Open → Scan → Detect"]
        DEMO["Interactive Demo Button"]
    end

    subgraph Pipeline["Shared Backend Pipeline"]
        SCAN["/api/scan Endpoint"]
        VLM["Nebius VLM Analysis"]
        INVDB["Inventory Database"]
    end

    ARM --> CAM
    CAM -->|"Capture Image"| CTRL
    CTRL -->|"POST /api/scan"| SCAN

    DEMO --> ANIM
    ANIM -->|"Trigger Scan"| SCAN

    SCAN --> VLM
    VLM --> INVDB

    INVDB -->|"Update Display"| JS3D
    INVDB -->|"Notify"| TGALERT["Telegram Alert<br/>Low Stock Warning"]

    style ARM fill:#ff9800,color:#000
    style CAM fill:#ff9800,color:#000
    style CTRL fill:#ff9800,color:#000
    style JS3D fill:#f59e0b,color:#000
    style ANIM fill:#f59e0b,color:#000
```

### Scan Flow

```mermaid
sequenceDiagram
    actor User
    participant Input as Web / Telegram / Robot
    participant API as FastAPI Backend
    participant VLM as Nebius Cloud<br/>Qwen2.5-VL-72B
    participant DB as SQLite

    User->>Input: Provide fridge image
    Input->>API: POST /api/scan (image)
    API->>API: Validate & save image
    API->>DB: Clear previous inventory
    API->>VLM: Base64 image + system prompt
    Note over VLM: Detect food items<br/>Estimate quantities<br/>Identify locations
    VLM-->>API: JSON array of items
    API->>API: Parse, filter, validate
    API->>DB: Upsert inventory items
    API->>DB: Update essentials (learning)
    API-->>Input: Detected items + image URL
    Input->>API: GET /api/grocery-list
    API->>DB: Compare 10 essentials vs inventory
    API-->>Input: Essentials with have/need status
    Input->>User: Detected Items + Grocery Checklist
```

---

## Tech Stack

| Component         | Technology                                    | Why                                      |
|-------------------|-----------------------------------------------|------------------------------------------|
| Vision Model      | Qwen2.5-VL-72B-Instruct on Nebius Cloud GPU  | Item detection + quantity estimation     |
| Backend           | Python 3.7 + FastAPI + Uvicorn               | Fast to build, async support             |
| Database          | SQLite                                        | Lightweight, zero-config, portable       |
| Dashboard         | HTML + Tailwind CSS + Vanilla JS             | Fast UI, no build step needed            |
| Telegram Bot      | OpenClaw gateway                              | Multi-channel chat → AI agent bridge     |
| 3D Visualization  | Three.js                                      | Animated robot/fridge concept demo       |
| AI Client         | OpenAI Python 0.27 → Nebius Token Factory    | Compatible multimodal API calls          |
| Templates         | Jinja2                                        | Server-side HTML rendering               |
| Deployment        | Nebius Cloud                                  | Free GPU compute for hackathon           |

---

## Team Allocation (3 people)

### Person 1 (You) — Path B: Vision Pipeline + Backend + Dashboard

- VLM integration on Nebius Cloud GPU (prompt engineering, structured output)
- FastAPI backend + PostgreSQL database
- REST API endpoints
- React dashboard (inventory table, grocery list, scan history)
- Learning system (item frequency tracking, baselines)

### Person 2 — Path C: 3D Visualization + OpenClaw/Telegram

- Three.js 3D scene: animated fridge with robot arm concept
- Interactive visualization showing the "future hardware" vision
- OpenClaw setup + Telegram bot integration
- Telegram commands: check inventory, get grocery list, send fridge photo
- Alert system: auto-notify when items go out of stock

### Person 3 — Presentations & Demo

- Pitch deck + technical architecture deck
- Demo video / screen recording
- Documentation and README
- Help with testing, integration, and demo day prep

---

## OpenClaw + Telegram Integration

### Setup

OpenClaw is a self-hosted gateway connecting Telegram to AI agents. It handles message routing, image support, and session management.

```text
User (Telegram) ──▶ OpenClaw Gateway ──▶ StockSense Agent ──▶ FastAPI Backend
                                                                    │
                                                              ┌─────┴─────┐
                                                              │ VLM       │
                                                              │ Database  │
                                                              └───────────┘
```

### Telegram Bot Commands

| Command / Action              | What Happens                                          |
|-------------------------------|-------------------------------------------------------|
| Send a fridge photo           | VLM analyzes image → updates inventory → replies with results |
| "What's in my fridge?"        | Returns current inventory list with quantities        |
| "What do I need to buy?"      | Returns auto-generated grocery list                   |
| "Mark milk as purchased"      | Updates grocery list, removes item                    |
| "Add eggs to grocery list"    | Manually adds item to grocery list                    |
| Auto-alert (push)             | Bot sends message when items drop below 3             |

### OpenClaw Agent Config

```yaml
agent:
  name: stocksense-bot
  description: Kitchen inventory assistant
  channels:
    - telegram
  capabilities:
    - image_analysis
    - text_commands
  backend_url: http://localhost:8000/api
```

---

## Implementation Timeline (Hackathon)

### Phase 1: Foundation (First 4 hours)

**Person 1 (Path B):**

- [ ] Set up Nebius Cloud GPU instance
- [ ] Test VLM model inference (LLaVA or Qwen-VL via Nebius)
- [ ] Build `vision_pipeline.py` — take image → send to VLM → get structured JSON
- [ ] Prompt engineering: "Identify all food items and their quantities in this image"
- [ ] Output format: `[{"item": "milk", "quantity": 2, "confidence": 0.95}, ...]`
- [ ] Set up FastAPI project structure + PostgreSQL (Docker)

**Person 2 (Path C):**

- [ ] Set up Three.js project with basic 3D scene (fridge model)
- [ ] Install and configure OpenClaw gateway
- [ ] Create Telegram bot via BotFather, connect to OpenClaw
- [ ] Test basic message routing: Telegram → OpenClaw → console

**Person 3:**

- [ ] Start pitch deck (slides 1-5)
- [ ] Gather visuals, create architecture diagrams
- [ ] Draft the "problem" and "solution" slides

### Database Schema

```sql
-- Items master table (learns over time)
CREATE TABLE items (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE,
    category VARCHAR(50),
    typical_quantity INT DEFAULT 3,
    first_seen TIMESTAMP,
    times_seen INT DEFAULT 1
);

-- Scan results (each scan session)
CREATE TABLE scans (
    id SERIAL PRIMARY KEY,
    scanned_at TIMESTAMP DEFAULT NOW(),
    scan_type VARCHAR(20), -- 'fridge' or 'pantry'
    raw_image_path TEXT,
    results JSONB
);

-- Current inventory (latest state)
CREATE TABLE inventory (
    id SERIAL PRIMARY KEY,
    item_id INT REFERENCES items(id),
    quantity INT,
    location VARCHAR(20), -- 'fridge' or 'pantry'
    last_updated TIMESTAMP DEFAULT NOW()
);

-- Grocery list (auto-generated)
CREATE TABLE grocery_list (
    id SERIAL PRIMARY KEY,
    item_id INT REFERENCES items(id),
    needed_quantity INT,
    added_at TIMESTAMP DEFAULT NOW(),
    purchased BOOLEAN DEFAULT FALSE
);
```

---

### Phase 2: Core Integration (Next 4 hours)

**Person 1 (Path B):**

- [ ] Build REST API endpoints:
  - `POST /api/scan` — accept image upload, run VLM, update inventory
  - `GET /api/inventory` — current inventory state
  - `GET /api/grocery-list` — items with quantity < 3
  - `PATCH /api/grocery-list/{id}` — mark as purchased
  - `GET /api/scan-history` — past scans with trends
- [ ] Build learning module:
  - Track which items appear across scans
  - Build item frequency/baseline over multiple scans
  - Quantity < 3 → flag as "out of stock"
- [ ] Structured output parsing (LangChain for reliable JSON extraction)
- [ ] Start React dashboard:
  - Inventory table with quantities and status indicators
  - Grocery list with checkboxes
  - "Upload & Scan" button (file upload → VLM → results)

**Person 2 (Path C):**

- [ ] Build OpenClaw agent that connects to FastAPI backend
- [ ] Implement Telegram commands: photo analysis, inventory query, grocery list
- [ ] Add push notifications: auto-alert when items go out of stock
- [ ] Animate 3D fridge scene: door opens, camera pans, items highlighted
- [ ] Add interactive elements: click items to see details

**Person 3:**

- [ ] Complete pitch deck
- [ ] Start technical architecture deck
- [ ] Take screenshots of working components for slides

---

### Phase 3: Polish & Demo (Final 4 hours)

**Person 1 (Path B):**

- [ ] End-to-end testing: upload image → VLM → database → dashboard
- [ ] Tune VLM prompts for accuracy with diverse fridge photos
- [ ] Dashboard polish: colors, animations, real-time updates
- [ ] Add scan history visualization (charts showing item trends)

**Person 2 (Path C):**

- [ ] Polish Telegram bot responses (formatted messages, emojis, item images)
- [ ] Polish 3D visualization (lighting, textures, smooth animations)
- [ ] Integration testing: Telegram photo → full pipeline → response
- [ ] Deploy OpenClaw + bot to Nebius Cloud

**Person 3:**

- [ ] Finalize both presentations with live screenshots
- [ ] Record demo video showing all three interfaces (dashboard, Telegram, 3D)
- [ ] Prepare live demo script
- [ ] Practice pitch (aim for 3-5 minutes)

---

## Key Design Decisions

### Out-of-Stock Logic

```python
def check_stock(item_name: str, quantity: int, db) -> bool:
    """Item is out of stock if quantity < 3."""
    if quantity < 3:
        add_to_grocery_list(item_name, needed=3 - quantity)
        notify_telegram(f"Low stock: {item_name} ({quantity} left)")
        return False  # out of stock
    return True  # in stock
```

### Learning Over Time

- **Item Registry**: First scan builds initial inventory; subsequent scans update it
- **Frequency Tracking**: Items seen in >50% of scans are considered "regular" items
- **Smart Restocking**: If a regular item disappears entirely, add full quantity to grocery list
- **Threshold Adjustment**: Over time, adjust the "typical quantity" based on observed patterns

### VLM Prompt Strategy

```text
System: You are a kitchen inventory assistant. Analyze the image and identify
all food/beverage items visible. For each item, estimate the quantity.

Return a JSON array: [{"item": "name", "quantity": N, "location": "shelf/door/drawer"}]

Be specific with item names (e.g., "whole milk" not just "milk").
Count individual units (bottles, cartons, bags, etc.).
```

### Image Input Methods

1. **Dashboard upload**: Drag-and-drop or file picker on the React dashboard
2. **Telegram photo**: Send a photo to the bot, VLM processes it automatically
3. **Webcam capture**: Optional "Take Photo" button on dashboard (for laptop camera)
4. **Future**: Robot arm + mounted camera (when hardware is available)

---

## API Endpoints Summary

| Method | Endpoint                | Description                      |
|--------|-------------------------|----------------------------------|
| POST   | `/api/scan`             | Upload image, trigger VLM scan   |
| GET    | `/api/inventory`        | Get current inventory            |
| GET    | `/api/grocery-list`     | Get auto-generated grocery list  |
| PATCH  | `/api/grocery-list/:id` | Mark item as purchased           |
| GET    | `/api/scan-history`     | Get scan history with trends     |
| GET    | `/api/items`            | Get all known items              |
| GET    | `/api/dashboard`        | Dashboard summary stats          |
| POST   | `/api/telegram/webhook` | OpenClaw webhook for Telegram    |

---

## Risks & Mitigations

| Risk                          | Mitigation                                               |
|-------------------------------|----------------------------------------------------------|
| VLM inaccurate item detection | High-quality photos, prompt tuning, confidence thresholds |
| Slow inference on large images| Resize images, use Nebius GPU, async processing          |
| Items hidden behind others    | Encourage multiple photos, note low-confidence areas     |
| OpenClaw setup complexity     | Start with basic text commands, add features iteratively |
| Network latency to Nebius GPU | Async processing, loading indicators in UI               |
| 3D scene performance          | Keep polygon count low, use efficient Three.js patterns  |

---

## Demo Script (3-5 minutes)

1. **Problem** (30s): "Every household wastes time checking what's missing from the fridge"
2. **Live Demo — Dashboard** (60s):
   - Open dashboard, upload a fridge photo
   - VLM detects items, inventory table populates
   - Items below 3 highlighted in red → auto-added to grocery list
3. **Live Demo — Telegram** (60s):
   - Send a fridge photo to the Telegram bot
   - Bot replies with detected items and grocery list
   - Ask "What do I need to buy?" → bot responds
   - Show push notification when items are low
4. **3D Vision** (30s): Show Three.js visualization of the future robot arm concept
5. **Learning** (30s): Show how the system learned new items over multiple scans
6. **Impact** (30s): Reduce food waste, save time, never forget groceries, future hardware integration

---

## Future Roadmap (Post-Hackathon)

- **Hardware integration**: SoloTech robot arm for autonomous fridge scanning
- **Delivery integration**: One-tap ordering via Instacart / Amazon Fresh
- **Multi-household**: Cloud-hosted, multi-user support
- **Smart home**: Alexa / Google Home voice commands
- **Meal planning**: Suggest recipes based on current inventory
- **Barcode fallback**: Scan barcodes for items VLM struggles with
