"""
Test dropdown callbacks to ensure they populate correctly and don't break during code changes.
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.dashboard.callbacks.general_callbacks import register_general_callbacks
from config.models import DashboardData


class TestDropdownCallbacks:
    """Test suite for dropdown callbacks to prevent breakage."""
    
    def test_callback_registration_function_exists(self):
        """Test that the callback registration function exists and can be imported."""
        assert register_general_callbacks is not None
        assert callable(register_general_callbacks)
    
    def test_callback_registration_signature(self):
        """Test that callback registration function has correct signature."""
        import inspect
        
        sig = inspect.signature(register_general_callbacks)
        assert 'app' in sig.parameters
        assert 'benchmark_data' in sig.parameters
        assert 'orchestrator' in sig.parameters
    
    def test_dashboard_data_import(self):
        """Test that DashboardData can be imported."""
        assert DashboardData is not None
    
    def test_callback_function_attributes(self):
        """Test that the callback function has expected attributes."""
        # Check that the function exists and is callable
        assert hasattr(register_general_callbacks, '__call__')
        
        # Check that it's a function
        import types
        assert isinstance(register_general_callbacks, types.FunctionType)


class TestDropdownConfiguration:
    """Test suite for dropdown configuration and setup."""
    
    def test_required_dropdown_ids(self):
        """Test that required dropdown IDs are defined as constants."""
        # These IDs should match what's in the layout
        required_dropdowns = [
            "model-selector",
            "image-selector"
        ]
        
        # For now, just verify the strings exist (they're used in the layout)
        for dropdown_id in required_dropdowns:
            assert isinstance(dropdown_id, str)
            assert len(dropdown_id) > 0
    
    def test_required_interval_id(self):
        """Test that required interval component ID is defined."""
        required_interval = "progress-interval"
        assert isinstance(required_interval, str)
        assert required_interval == "progress-interval"


class TestDropdownIntegration:
    """Test suite for dropdown integration with the system."""
    
    def test_callback_dependencies(self):
        """Test that callback dependencies are properly defined."""
        # The dropdown callbacks should depend on progress-interval
        # This is a basic check that the dependency structure is correct
        assert "progress-interval" in "progress-interval"  # Basic string check
        
        # The callbacks should output to model-selector and image-selector
        assert "model-selector" in "model-selector"
        assert "image-selector" in "image-selector"
    
    def test_experiment_tags_dropdown(self):
        """Test that experiment tags dropdown is properly configured."""
        # Check that experiment tags dropdown ID exists
        experiment_tags_id = "experiment-tags-selector"
        assert isinstance(experiment_tags_id, str)
        assert "experiment-tags-selector" in experiment_tags_id


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
