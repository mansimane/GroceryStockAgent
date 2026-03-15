# StockSense — Architecture

## High-Level System Overview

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

## End-to-End Scan Flow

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

    Input->>API: GET /api/inventory
    API-->>Input: All detected items

    Input->>API: GET /api/grocery-list
    API->>DB: Load 10 essentials
    API->>DB: Check which are in inventory
    API-->>Input: Essentials with have/need status

    Input->>User: Detected Items + Grocery Checklist
```

## Robot Integration Architecture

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

## Robot Demo Sequence

```mermaid
sequenceDiagram
    actor User
    participant Demo as 3D Visualization
    participant Robot as Robot Animation
    participant API as FastAPI
    participant VLM as Nebius VLM

    User->>Demo: Click "Start Robot Scan"
    Demo->>Robot: Robot approaches fridge
    Note over Robot: Smooth animation →
    Robot->>Robot: Open fridge door
    Note over Robot: Door slides open
    Robot->>Robot: Camera scan sweep
    Note over Robot: Scan line moves down
    Robot->>API: POST /api/scan (camera image)
    API->>VLM: Analyze fridge contents
    VLM-->>API: Detected items JSON
    API-->>Robot: Items + quantities
    Robot->>Demo: Highlight detected items
    Note over Demo: Items glow green
    Demo->>User: Show results overlay
    Note over User: Real inventory updated
```

## Data Model

```mermaid
erDiagram
    INVENTORY {
        int id PK
        text name UK
        int quantity
        text location
        timestamp last_updated
    }

    MY_ESSENTIALS {
        int id PK
        text name UK
        int times_seen
        timestamp first_seen
    }

    GROCERY_LIST {
        int id PK
        text item_name
        int needed_quantity
        timestamp added_at
        bool purchased
    }

    MY_ESSENTIALS ||--o| INVENTORY : "compared against"
    MY_ESSENTIALS ||--o| GROCERY_LIST : "generates"
```

## Grocery List Logic

```mermaid
flowchart TB
    subgraph Trigger["Scan Trigger"]
        PHOTO["Photo Upload"]
        TGSCAN["Telegram Photo"]
        ROBOTSCAN["Robot Camera"]
    end

    PHOTO --> DETECT
    TGSCAN --> DETECT
    ROBOTSCAN --> DETECT

    DETECT["VLM Detection"] --> SAVE["Save to Inventory"]
    DETECT --> LEARN["Learn Essentials"]

    subgraph Grocery["Grocery Checklist (10 Items)"]
        direction LR
        COMPARE["Compare 10 Essentials<br/>vs Current Inventory"]
        HAVE["✓ Have It"]
        NEED["✗ Need to Buy"]
    end

    SAVE --> COMPARE
    LEARN --> COMPARE
    COMPARE -->|"Found in scan"| HAVE
    COMPARE -->|"Missing from scan"| NEED

    style HAVE fill:#10b981,color:#000
    style NEED fill:#ef4444,color:#fff
    style ROBOTSCAN fill:#ff9800,color:#000
```

## Tech Stack

```mermaid
graph LR
    subgraph Frontend["Frontend"]
        HTML["HTML + Tailwind CSS"]
        JS["Vanilla JavaScript"]
        THREE["Three.js<br/>3D Robot Demo"]
    end

    subgraph Backend["Backend"]
        PY["Python 3.7 + FastAPI"]
        UVICORN["Uvicorn ASGI"]
        JINJA["Jinja2 Templates"]
    end

    subgraph AI["AI / Cloud"]
        OPENAI["OpenAI Client 0.27"]
        NEBIUS["Nebius Token Factory"]
        QWEN["Qwen2.5-VL-72B-Instruct"]
    end

    subgraph Data["Storage"]
        SQLITE["SQLite"]
    end

    subgraph Integration["Integration"]
        TELEGRAM["Telegram Bot"]
        OPENCLAW["OpenClaw Gateway"]
    end

    subgraph Hardware["Future Hardware"]
        SOLO["SoloTech Robot Arm"]
        CAMERA["Mounted Camera"]
    end

    HTML --> PY
    JS --> PY
    THREE --> PY
    PY --> OPENAI --> NEBIUS --> QWEN
    PY --> SQLITE
    PY --> JINJA
    TELEGRAM --> OPENCLAW --> PY
    CAMERA --> SOLO --> PY

    style THREE fill:#f59e0b,color:#000
    style SOLO fill:#ff9800,color:#000
    style CAMERA fill:#ff9800,color:#000
    style QWEN fill:#7c3aed,color:#fff
```

## Deployment Architecture

```mermaid
graph TB
    subgraph User["User Devices"]
        BROWSER["Web Browser"]
        PHONE["Telegram App"]
    end

    subgraph Server["Application Server"]
        UVICORN["Uvicorn :8000"]
        FASTAPI["FastAPI App"]
        STATIC["Static Files<br/>HTML/JS/CSS"]
        UPLOADS["Uploaded Images"]
        SQLITEDB["stocksense.db"]
    end

    subgraph Cloud["Nebius Cloud"]
        GPU["GPU Instance"]
        VLMAPI["Token Factory API<br/>Qwen2.5-VL-72B"]
    end

    BROWSER <-->|"HTTP"| UVICORN
    PHONE <-->|"Webhook"| UVICORN
    UVICORN --> FASTAPI
    FASTAPI --> STATIC
    FASTAPI --> UPLOADS
    FASTAPI --> SQLITEDB
    FASTAPI <-->|"HTTPS"| VLMAPI
    VLMAPI --> GPU

    style GPU fill:#7c3aed,color:#fff
    style VLMAPI fill:#7c3aed,color:#fff
```
