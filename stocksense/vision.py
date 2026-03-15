"""Qwen2-VL-72B-Instruct integration via Nebius Token Factory."""

import base64
import json
import logging
import os
from pathlib import Path

from openai import OpenAI

logger = logging.getLogger(__name__)

NEBIUS_BASE_URL = "https://api.tokenfactory.nebius.com/v1/"
MODEL = "Qwen/Qwen2.5-VL-72B-Instruct"

SYSTEM_PROMPT = """You are a kitchen inventory assistant. Analyze the provided image of a fridge or pantry.

Identify ALL visible food and beverage items. For each item:
- Use a specific, common name (e.g., "whole milk" not just "milk", "cheddar cheese" not just "cheese")
- Estimate the quantity as a whole number (count individual pieces, bottles, cartons, bags, containers, etc.)
- Note the approximate location (shelf, door, drawer, counter)

Return ONLY a JSON array with no additional text:
[{"item": "item name", "quantity": 1, "location": "shelf"}]

Rules:
- For loose produce (fruits, vegetables like bell peppers, apples, tomatoes, etc.), count EACH INDIVIDUAL piece separately. For example, if you see 4 bell peppers, the quantity is 4.
- For packaged items (bottles, cartons, bags, cans), count each distinct container as 1 unit.
- If you can partially see an item, still count it
- If quantity is unclear, estimate conservatively
- Include condiments, sauces, and drinks
- Do NOT include non-food items (e.g., glass bottles, plastic containers, utensils, plates, bowls, storage containers, wrapping, foil)
- Only include items that are actual food or beverages, not their containers
- Be precise with quantities — count carefully before responding"""


def _get_client() -> OpenAI:
    api_key = os.environ.get("NEBIUS_API_KEY", "")
    if not api_key:
        raise ValueError("NEBIUS_API_KEY environment variable is not set")
    return OpenAI(base_url=NEBIUS_BASE_URL, api_key=api_key)


def _encode_image(image_path: str) -> str:
    """Read image file and return base64-encoded data URI."""
    path = Path(image_path)
    suffix = path.suffix.lower()
    mime_types = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp"}
    mime = mime_types.get(suffix, "jpeg")
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    return f"data:image/{mime};base64,{b64}"


def _encode_image_bytes(image_bytes: bytes, content_type: str = "image/jpeg") -> str:
    """Encode raw image bytes to base64 data URI."""
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:{content_type};base64,{b64}"


def _parse_vlm_response(content: str) -> list[dict]:
    """
    Parse VLM response text into a list of item dicts.
    Handles cases where the model wraps JSON in markdown code blocks.
    """
    text = content.strip()

    # Strip markdown code block if present
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first line (```json or ```) and last line (```)
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines).strip()

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON array in the response
        start = text.find("[")
        end = text.rfind("]")
        if start != -1 and end != -1:
            try:
                parsed = json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                logger.error("Failed to parse VLM response: %s", text[:500])
                return []
        else:
            logger.error("No JSON array found in VLM response: %s", text[:500])
            return []

    if not isinstance(parsed, list):
        logger.error("VLM response is not a list: %s", type(parsed))
        return []

    # Validate and normalize each item
    results = []
    for entry in parsed:
        if not isinstance(entry, dict):
            continue
        name = entry.get("item", "").strip()
        if not name:
            continue

        quantity = entry.get("quantity", 0)
        if not isinstance(quantity, int):
            try:
                quantity = int(quantity)
            except (ValueError, TypeError):
                quantity = 1

        results.append({
            "item": name,
            "quantity": max(0, quantity),
            "location": str(entry.get("location", "shelf")).strip(),
        })

    return results


def analyze_image(image_path: str) -> list[dict]:
    """
    Analyze a fridge/pantry image using Qwen2-VL-72B-Instruct.

    Args:
        image_path: Path to the image file.

    Returns:
        List of dicts: [{"item": "milk", "quantity": 2, "location": "shelf"}, ...]
    """
    client = _get_client()
    image_uri = _encode_image(image_path)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": SYSTEM_PROMPT},
                    {"type": "image_url", "image_url": {"url": image_uri}},
                ],
            }
        ],
        max_tokens=2000,
        temperature=0.1,
    )

    content = response.choices[0].message.content or ""
    logger.info("VLM raw response: %s", content[:500])

    return _parse_vlm_response(content)


def analyze_image_bytes(image_bytes: bytes, content_type: str = "image/jpeg") -> list[dict]:
    """Analyze image from raw bytes (for Telegram/upload without saving to disk first)."""
    client = _get_client()
    image_uri = _encode_image_bytes(image_bytes, content_type)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": SYSTEM_PROMPT},
                    {"type": "image_url", "image_url": {"url": image_uri}},
                ],
            }
        ],
        max_tokens=2000,
        temperature=0.1,
    )

    content = response.choices[0].message.content or ""
    logger.info("VLM raw response: %s", content[:500])

    return _parse_vlm_response(content)
