"""
Test dashboard layout integrity to ensure all required components exist and are properly connected.
"""

import pytest
import sys
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.dashboard.layouts.main_layout import create_layout
from src.dashboard.callbacks.general_callbacks import register_general_callbacks
from src.dashboard.callbacks.tab_callbacks import register_tab_callbacks
from src.dashboard.callbacks.chart_callbacks import register_chart_callbacks


class TestDashboardLayout:
    """Test suite for dashboard layout integrity."""
    
    def test_layout_creation(self):
        """Test that the layout can be created without errors."""
        try:
            layout = create_layout()
            assert layout is not None
        except Exception as e:
            pytest.fail(f"Layout creation failed: {e}")
    
    def test_required_dropdowns_exist(self):
        """Test that all required dropdown components exist in the layout."""
        layout = create_layout()
        
        # Convert layout to string to search for component IDs
        layout_str = str(layout)
        
        # Check for required dropdown IDs
        required_dropdowns = [
            "model-selector",
            "image-selector", 
            "experiment-tags-selector"
        ]
        
        for dropdown_id in required_dropdowns:
            assert dropdown_id in layout_str, f"Dropdown {dropdown_id} not found in layout"
    
    def test_required_interval_components_exist(self):
        """Test that required interval components exist in the layout."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for required interval component
        assert "progress-interval" in layout_str, "progress-interval component not found in layout"
    
    def test_required_store_components_exist(self):
        """Test that required store components exist in the layout."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for required store component
        assert "benchmark-results-store" in layout_str, "benchmark-results-store component not found in layout"
    
    def test_required_button_components_exist(self):
        """Test that required button components exist in the layout."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for required button IDs (export button was removed)
        required_buttons = [
            "run-benchmark-btn",
            "refresh-viz-btn"
        ]
        
        for button_id in required_buttons:
            assert button_id in layout_str, f"Button {button_id} not found in layout"
    
    def test_required_tab_components_exist(self):
        """Test that required tab components exist in the layout."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for required tab IDs
        required_tabs = [
            "results-tabs",
            "tab-content"
        ]
        
        for tab_id in required_tabs:
            assert tab_id in layout_str, f"Tab component {tab_id} not found in layout"
    
    def test_required_graph_components_exist(self):
        """Test that required graph components exist in the layout."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for required graph IDs
        required_graphs = [
            "rankings-chart",
            "heatmap-chart",
            "metrics-radar",
            "speed-accuracy-scatter",
            "ocr-experiment-chart",
            "experiment-comparison-chart"
        ]
        
        for graph_id in required_graphs:
            assert graph_id in layout_str, f"Graph component {graph_id} not found in layout"
    
    def test_experiment_configuration_section_exists(self):
        """Test that the experiment configuration section exists."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for experiment configuration elements
        assert "Experiment Configuration" in layout_str
        assert "ocr-experiment-checkbox" in layout_str
        assert "two-pass-experiment-checkbox" in layout_str
        assert "experiment-tags-selector" in layout_str
    
    def test_processed_images_tab_exists(self):
        """Test that the processed images tab exists."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for processed images tab
        assert "Processed Images" in layout_str
        assert "processed_images" in layout_str


class TestDashboardCallbacks:
    """Test suite for dashboard callback registration."""
    
    def test_callback_registration_functions_exist(self):
        """Test that callback registration functions exist and can be imported."""
        # These should not raise ImportError
        assert register_general_callbacks is not None
        assert register_tab_callbacks is not None
        assert register_chart_callbacks is not None
    
    def test_callback_registration_signatures(self):
        """Test that callback registration functions have correct signatures."""
        import inspect
        
        # Check general callbacks
        sig = inspect.signature(register_general_callbacks)
        assert 'app' in sig.parameters
        assert 'benchmark_data' in sig.parameters
        assert 'orchestrator' in sig.parameters
        
        # Check tab callbacks
        sig = inspect.signature(register_tab_callbacks)
        assert 'app' in sig.parameters
        assert 'benchmark_data' in sig.parameters
        
        # Check chart callbacks
        sig = inspect.signature(register_chart_callbacks)
        assert 'app' in sig.parameters
        assert 'benchmark_data_instance' in sig.parameters


class TestLayoutConsistency:
    """Test suite for layout consistency and best practices."""
    
    def test_component_id_uniqueness(self):
        """Test that all component IDs are unique in the layout."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Extract all component IDs (simplified approach)
        import re
        id_pattern = r'id="([^"]+)"'
        ids = re.findall(id_pattern, layout_str)
        
        # Check for duplicates
        duplicate_ids = [id for id in set(ids) if ids.count(id) > 1]
        assert len(duplicate_ids) == 0, f"Duplicate component IDs found: {duplicate_ids}"
    
    def test_required_imports(self):
        """Test that all required imports are available."""
        try:
            from dash import dcc, html
            import dash_bootstrap_components as dbc
            assert True  # If we get here, imports succeeded
        except ImportError as e:
            pytest.fail(f"Required import failed: {e}")


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
