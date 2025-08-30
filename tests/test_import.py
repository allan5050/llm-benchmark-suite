#!/usr/bin/env python3
"""Test import of chart interaction callbacks."""

import sys
import importlib
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

# Clear any cached imports
if 'src.dashboard.callbacks.chart_interaction_callbacks' in sys.modules:
    del sys.modules['src.dashboard.callbacks.chart_interaction_callbacks']

try:
    from src.dashboard.callbacks import chart_interaction_callbacks
    print("✅ Module import successful!")
    
    # Test the function exists
    func = chart_interaction_callbacks.register_chart_interaction_callbacks
    print("✅ Function found!")
    
    print("✅ All imports working correctly!")
except Exception as e:
    print(f"❌ Import failed: {e}")
    import traceback
    traceback.print_exc()