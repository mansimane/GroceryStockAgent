#!/usr/bin/env python3
"""Test script to verify robot demo integration."""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

# Test imports
try:
    from stocksense.app import app
    print("✅ FastAPI app imports successfully")
except Exception as e:
    print(f"❌ FastAPI app import failed: {e}")
    sys.exit(1)

try:
    from stocksense.database import init_db, get_db
    print("✅ Database module imports successfully")
except Exception as e:
    print(f"❌ Database module import failed: {e}")
    sys.exit(1)

try:
    from stocksense.vision import _get_client, SYSTEM_PROMPT
    print("✅ Vision module imports successfully")
except Exception as e:
    print(f"❌ Vision module import failed: {e}")
    sys.exit(1)

# Test database initialization
try:
    init_db()
    print("✅ Database initializes successfully")
except Exception as e:
    print(f"❌ Database initialization failed: {e}")
    sys.exit(1)

print("\n🎉 All modules working! Robot demo should be functional.")
print("\nTo run the full app:")
print("1. Set NEBIUS_API_KEY environment variable")
print("2. Run: cd stocksense && python3 -m uvicorn stocksense.app:app --reload")
print("3. Open: http://localhost:8000")
print("4. Look for the '🤖 Future Vision: Robot Assistant' panel")
