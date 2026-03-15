"""SQLite database for StockSense inventory and grocery list."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "stocksense.db"

STOCK_THRESHOLD = 3

# Essential pantry & fridge items — only these trigger the grocery list.
# Keys are lowercase canonical names, used for fuzzy matching against VLM output.
NECESSARY_ITEMS = {
    # Dairy
    "milk", "eggs", "butter", "cheese", "yogurt", "cream",
    # Proteins
    "chicken", "beef", "fish", "tofu",
    # Bread & grains
    "bread", "rice", "pasta", "flour", "oats", "cereal",
    # Fruits & vegetables
    "onion", "garlic", "tomato", "potato", "carrot", "lettuce",
    "banana", "apple", "lemon",
    # Pantry staples
    "oil", "olive oil", "salt", "pepper", "sugar",
    "soy sauce", "ketchup", "mustard",
    # Beverages
    "water", "juice", "coffee", "tea",
}


def is_necessary(item_name: str) -> bool:
    """Check if a detected item matches any necessary item (substring match)."""
    name = item_name.lower().strip()
    for essential in NECESSARY_ITEMS:
        if essential in name or name in essential:
            return True
    return False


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

        CREATE TABLE IF NOT EXISTS my_essentials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL COLLATE NOCASE,
            times_seen INTEGER DEFAULT 1,
            first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    conn.close()


# ── Inventory ──

def upsert_inventory_item(name: str, quantity: int, location: str = "fridge") -> dict:
    """Insert or update an inventory item. Returns the row."""
    conn = get_db()
    now = datetime.now().isoformat()
    existing = conn.execute(
        "SELECT id FROM inventory WHERE name = ? COLLATE NOCASE", (name.strip(),)
    ).fetchone()
    if existing:
        conn.execute(
            "UPDATE inventory SET quantity = ?, location = ?, last_updated = ? WHERE id = ?",
            (quantity, location, now, existing["id"]),
        )
    else:
        conn.execute(
            "INSERT INTO inventory (name, quantity, location, last_updated) VALUES (?, ?, ?, ?)",
            (name.strip(), quantity, location, now),
        )
    conn.commit()
    row = conn.execute("SELECT * FROM inventory WHERE name = ? COLLATE NOCASE", (name.strip(),)).fetchone()
    conn.close()
    return dict(row)


def get_inventory(location=None):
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


# ── My Essentials ──

def remember_essential(name):
    """Add item to personal essentials or increment times_seen."""
    conn = get_db()
    existing = conn.execute(
        "SELECT id, times_seen FROM my_essentials WHERE name = ? COLLATE NOCASE",
        (name.strip(),)
    ).fetchone()
    if existing:
        conn.execute(
            "UPDATE my_essentials SET times_seen = times_seen + 1 WHERE id = ?",
            (existing["id"],)
        )
    else:
        conn.execute(
            "INSERT INTO my_essentials (name) VALUES (?)",
            (name.strip(),)
        )
    conn.commit()
    conn.close()


def get_my_essentials(limit=10):
    """Get personal essentials, ordered by most frequently seen."""
    conn = get_db()
    rows = conn.execute(
        "SELECT name, times_seen FROM my_essentials ORDER BY times_seen DESC, first_seen ASC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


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


def get_grocery_list(include_purchased=False):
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

def process_scan_results(items):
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

        # Normalize quantity
        if not isinstance(quantity, int):
            try:
                quantity = int(quantity)
            except (ValueError, TypeError):
                quantity = 0

        row = upsert_inventory_item(name, quantity, location)
        inventory_updated.append(row)

        # Only track necessary items for the grocery list
        if not is_necessary(name):
            continue

        if quantity < STOCK_THRESHOLD:
            needed = STOCK_THRESHOLD - quantity
            grocery_row = add_to_grocery_list(name, needed)
            added_to_grocery.append(grocery_row)
        else:
            # Item is well-stocked — remove from grocery list if present
            remove_from_grocery_list(name)

    return {
        "inventory_updated": inventory_updated,
        "added_to_grocery": added_to_grocery,
    }
