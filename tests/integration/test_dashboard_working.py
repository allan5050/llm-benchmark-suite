"""
Simple test to verify the dashboard is working and dropdowns are properly configured.
"""

import pytest
import sys
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.dashboard.layouts.main_layout import create_layout


class TestDashboardWorking:
    """Simple tests to verify dashboard functionality."""
    
    def test_dashboard_layout_creates_successfully(self):
        """Test that the dashboard layout can be created without errors."""
        try:
            layout = create_layout()
            assert layout is not None
            print("✅ Dashboard layout created successfully")
        except Exception as e:
            pytest.fail(f"Dashboard layout creation failed: {e}")
    
    def test_dropdown_ids_exist_in_layout(self):
        """Test that all required dropdown IDs exist in the layout."""
        layout = create_layout()
        layout_str = str(layout)
        
        required_dropdowns = [
            "model-selector",
            "image-selector",
            "experiment-tags-selector"
        ]
        
        missing_dropdowns = []
        for dropdown_id in required_dropdowns:
            if dropdown_id not in layout_str:
                missing_dropdowns.append(dropdown_id)
        
        if missing_dropdowns:
            pytest.fail(f"Missing dropdown IDs: {missing_dropdowns}")
        
        print("✅ All required dropdown IDs found in layout")
    
    def test_interval_component_exists(self):
        """Test that the progress interval component exists."""
        layout = create_layout()
        layout_str = str(layout)
        
        if "progress-interval" not in layout_str:
            pytest.fail("progress-interval component not found in layout")
        
        print("✅ Progress interval component found in layout")
    
    def test_experiment_configuration_exists(self):
        """Test that experiment configuration section exists."""
        layout = create_layout()
        layout_str = str(layout)
        
        if "Experiment Configuration" not in layout_str:
            pytest.fail("Experiment Configuration section not found in layout")
        
        print("✅ Experiment Configuration section found in layout")
    
    def test_processed_images_tab_exists(self):
        """Test that the processed images tab exists."""
        layout = create_layout()
        layout_str = str(layout)
        
        if "Processed Images" not in layout_str:
            pytest.fail("Processed Images tab not found in layout")
        
        print("✅ Processed Images tab found in layout")


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
