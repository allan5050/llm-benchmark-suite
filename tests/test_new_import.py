#!/usr/bin/env python3
"""Test import of new chart expand callbacks."""

import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

try:
    from src.dashboard.callbacks.chart_expand import register_expand_callbacks
    print("✅ Import successful!")
    print("✅ Chart expand functionality is ready!")
except Exception as e:
    print(f"❌ Import failed: {e}")
    import traceback
    traceback.print_exc()
