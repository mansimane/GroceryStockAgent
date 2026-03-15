"""SQLite database for StockSense inventory and grocery list."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "stocksense.db"

# ── Item categories with per-category stock thresholds ──
# Small produce: individual pieces, need several on hand
SMALL_ITEMS = {
    "tomato", "pepper", "bell pepper", "onion", "garlic", "carrot",
    "potato", "apple", "banana", "lemon", "eggs", "egg",
}
SMALL_THRESHOLD = 3

# Large produce / bulk items: just 1 is enough
LARGE_ITEMS = {
    "lettuce", "cabbage", "watermelon", "melon", "pumpkin",
    "bread", "chicken", "beef", "fish", "tofu",
}
LARGE_THRESHOLD = 1

# Container items: out of stock if less than 0.25 (quarter full)
CONTAINER_ITEMS = {
    "milk", "cream", "yogurt", "butter", "cheese",
    "rice", "pasta", "flour", "oats", "cereal",
    "oil", "olive oil", "salt", "sugar",
    "soy sauce", "ketchup", "mustard",
    "water", "juice", "coffee", "tea",
}
CONTAINER_THRESHOLD = 0.25

# Combined set for quick lookup
NECESSARY_ITEMS = SMALL_ITEMS | LARGE_ITEMS | CONTAINER_ITEMS


def _match_category(item_name: str) -> str | None:
    """Return the category ('small', 'large', 'container') or None."""
    name = item_name.lower().strip()
    for cat_name, cat_set in [("small", SMALL_ITEMS), ("large", LARGE_ITEMS), ("container", CONTAINER_ITEMS)]:
        for essential in cat_set:
            if essential in name or name in essential:
                return cat_name
    return None


def get_threshold(item_name: str) -> float:
    """Return the stock threshold for an item based on its category."""
    cat = _match_category(item_name)
    if cat == "small":
        return SMALL_THRESHOLD
    elif cat == "large":
        return LARGE_THRESHOLD
    elif cat == "container":
        return CONTAINER_THRESHOLD
    return SMALL_THRESHOLD  # fallback


def is_necessary(item_name: str) -> bool:
    """Check if a detected item matches any necessary item (substring match)."""
    return _match_category(item_name) is not None


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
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
    """)
    conn.commit()
    conn.close()


# ── Inventory ──

def upsert_inventory_item(name: str, quantity: float, location: str = "fridge") -> dict:
    """Insert or update an inventory item. Returns the row."""
    conn = get_db()
    now = datetime.now().isoformat()
    conn.execute(
        """INSERT INTO inventory (name, quantity, location, last_updated)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(name) DO UPDATE SET
               quantity = excluded.quantity,
               location = excluded.location,
               last_updated = excluded.last_updated""",
        (name.strip(), quantity, location, now),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM inventory WHERE name = ? COLLATE NOCASE", (name.strip(),)).fetchone()
    conn.close()
    return dict(row)


def get_inventory(location: str | None = None) -> list[dict]:
    conn = get_db()
    if location:
        rows = conn.execute(
            "SELECT * FROM inventory ORDER BY quantity ASC, name ASC"
        ).fetchall()
        rows = [r for r in rows if r["location"] == location]
    else:
        rows = conn.execute(
            "SELECT * FROM inventory ORDER BY quantity ASC, name ASC"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def clear_inventory():
    conn = get_db()
    conn.execute("DELETE FROM inventory")
    conn.commit()
    conn.close()


def clear_grocery_list():
    conn = get_db()
    conn.execute("DELETE FROM grocery_list")
    conn.commit()
    conn.close()


# ── Grocery List ──

def add_to_grocery_list(item_name: str, needed_quantity: int) -> dict:
    """Add item to grocery list if not already present (unpurchased)."""
    conn = get_db()
    existing = conn.execute(
        "SELECT * FROM grocery_list WHERE item_name = ? COLLATE NOCASE AND purchased = 0",
        (item_name.strip(),),
    ).fetchone()

    if existing:
        conn.execute(
            "UPDATE grocery_list SET needed_quantity = ? WHERE id = ?",
            (needed_quantity, existing["id"]),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM grocery_list WHERE id = ?", (existing["id"],)).fetchone()
    else:
        cursor = conn.execute(
            "INSERT INTO grocery_list (item_name, needed_quantity) VALUES (?, ?)",
            (item_name.strip(), needed_quantity),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM grocery_list WHERE id = ?", (cursor.lastrowid,)).fetchone()

    conn.close()
    return dict(row)


def get_grocery_list(include_purchased: bool = False) -> list[dict]:
    conn = get_db()
    if include_purchased:
        rows = conn.execute("SELECT * FROM grocery_list ORDER BY purchased ASC, added_at DESC").fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM grocery_list WHERE purchased = 0 ORDER BY added_at DESC"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_purchased(grocery_id: int) -> dict | None:
    conn = get_db()
    conn.execute("UPDATE grocery_list SET purchased = 1 WHERE id = ?", (grocery_id,))
    conn.commit()
    row = conn.execute("SELECT * FROM grocery_list WHERE id = ?", (grocery_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def remove_from_grocery_list(item_name: str):
    """Remove unpurchased entries for an item (e.g., when restocked)."""
    conn = get_db()
    conn.execute(
        "DELETE FROM grocery_list WHERE item_name = ? COLLATE NOCASE AND purchased = 0",
        (item_name.strip(),),
    )
    conn.commit()
    conn.close()


# ── Scan Logic ──

def process_scan_results(items: list[dict]) -> dict:
    """
    Take VLM results, update inventory, and auto-populate grocery list.

    items: [{"item": "milk", "quantity": 2, "location": "shelf"}, ...]

    Returns: {"inventory_updated": [...], "added_to_grocery": [...]}
    """
    inventory_updated = []
    added_to_grocery = []

    for item in items:
        name = item.get("item", "").strip()
        quantity = item.get("quantity", 0)
        location = item.get("location", "fridge")

        if not name:
            continue

        # Normalize quantity (support floats for container fill levels)
        if not isinstance(quantity, (int, float)):
            try:
                quantity = float(quantity)
            except (ValueError, TypeError):
                quantity = 0

        row = upsert_inventory_item(name, quantity, location)
        inventory_updated.append(row)

        # Only track necessary items for the grocery list
        if not is_necessary(name):
            continue

        threshold = get_threshold(name)
        if quantity < threshold:
            needed = max(1, int(threshold - quantity))
            grocery_row = add_to_grocery_list(name, needed)
            added_to_grocery.append(grocery_row)
        else:
            # Item is well-stocked — remove from grocery list if present
            remove_from_grocery_list(name)

    return {
        "inventory_updated": inventory_updated,
        "added_to_grocery": added_to_grocery,
    }
