"""Unit tests to prevent duplicate callback outputs in the dashboard."""

import pytest
from unittest.mock import Mock, patch
import importlib.util
import sys
from pathlib import Path


class TestCallbackDuplicates:
    """Test suite to prevent duplicate callback outputs."""
    
    def test_no_duplicate_callback_outputs(self):
        """Test that no callback outputs are duplicated across callback files."""
        # Import all callback modules
        base_path = Path(__file__).parent.parent.parent.parent / "src" / "dashboard" / "callbacks"
        
        callback_files = [
            base_path / "chart_callbacks.py",
            base_path / "general_callbacks.py", 
            base_path / "tab_callbacks.py"
        ]
        
        all_outputs = {}
        for file_path in callback_files:
            if file_path.exists():
                outputs = self._extract_callback_outputs(file_path)
                for output in outputs:
                    if output in all_outputs:
                        assert False, f"Duplicate callback output '{output}' found in both {all_outputs[output]} and {file_path.name}"
                    all_outputs[output] = file_path.name
        
        # No duplicates found if we reach here
        assert True
    
    def test_chart_callbacks_are_functions_not_decorators(self):
        """Test that chart_callbacks.py contains functions, not @app.callback decorators."""
        chart_callbacks_path = Path(__file__).parent.parent.parent.parent / "src" / "dashboard" / "callbacks" / "chart_callbacks.py"
        
        with open(chart_callbacks_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Should not contain @app.callback decorators
        assert "@app.callback" not in content, "chart_callbacks.py should not contain @app.callback decorators"
        
        # Should contain function definitions for chart creation
        expected_functions = [
            "def create_rankings_chart",
            "def create_metrics_radar", 
            "def create_speed_accuracy_scatter",
            "def create_heatmap_chart",
            "def create_experiment_comparison_chart",
            "def create_ocr_experiment_chart"
        ]
        
        for func in expected_functions:
            assert func in content, f"Missing expected function: {func}"
    
    def test_general_callbacks_has_centralized_chart_callback(self):
        """Test that general_callbacks.py has the centralized chart update callback."""
        general_callbacks_path = Path(__file__).parent.parent.parent.parent / "src" / "dashboard" / "callbacks" / "general_callbacks.py"
        
        with open(general_callbacks_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Should have the centralized callback for all charts
        expected_outputs = [
            'Output("rankings-chart", "figure")',
            'Output("heatmap-chart", "figure")',
            'Output("metrics-radar", "figure")',
            'Output("speed-accuracy-scatter", "figure")',
            'Output("ocr-experiment-chart", "figure")',
            'Output("experiment-comparison-chart", "figure")'
        ]
        
        # Should NOT have tab-content callback (that should be in tab_callbacks.py only)
        assert 'Output("tab-content", "children")' not in content, "general_callbacks.py should not contain tab-content callback"
        
        for output in expected_outputs:
            assert output in content, f"Missing centralized callback output: {output}"
    
    def test_tab_content_callback_location(self):
        """Test that tab-content callback is only in tab_callbacks.py."""
        base_path = Path(__file__).parent.parent.parent.parent / "src" / "dashboard" / "callbacks"
        
        # Check that tab-content callback is in tab_callbacks.py
        tab_callbacks_path = base_path / "tab_callbacks.py"
        with open(tab_callbacks_path, 'r', encoding='utf-8') as f:
            tab_content = f.read()
        
        assert 'Output("tab-content", "children")' in tab_content, "tab-content callback should be in tab_callbacks.py"
        
        # Check that tab-content callback is NOT in general_callbacks.py
        general_callbacks_path = base_path / "general_callbacks.py"
        with open(general_callbacks_path, 'r', encoding='utf-8') as f:
            general_content = f.read()
        
        assert 'Output("tab-content", "children")' not in general_content, "tab-content callback should NOT be in general_callbacks.py"
    
    def _extract_callback_outputs(self, file_path: Path) -> list:
        """Extract Output components from callback decorators."""
        if not file_path.exists():
            return []
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        outputs = []
        lines = content.split('\n')
        
        for line in lines:
            line = line.strip()
            if 'Output(' in line and '"figure"' in line:
                # Check if this output has allow_duplicate=True
                if 'allow_duplicate=True' in line:
                    continue  # Skip outputs that allow duplicates
                
                # Extract the component ID from Output("component-id", "figure")
                start = line.find('Output("') + 8
                end = line.find('"', start)
                if start > 7 and end > start:
                    component_id = line[start:end]
                    outputs.append(f"{component_id}.figure")
        
        return outputs


class TestCallbackStructure:
    """Test the overall callback structure for maintainability."""
    
    @patch('dash.Dash')
    def test_callback_registration_does_not_fail(self, mock_dash):
        """Test that callback registration doesn't fail due to import issues."""
        from unittest.mock import Mock
        mock_app = Mock()
        mock_dash.return_value = mock_app
        
        # Import and test callback registration
        try:
            from src.dashboard.callbacks.general_callbacks import register_general_callbacks
            from src.dashboard.callbacks.chart_callbacks import register_chart_callbacks
            from config.models import DashboardData
            from unittest.mock import Mock
            
            benchmark_data = DashboardData()
            orchestrator = Mock()
            
            # Should not raise any exceptions
            register_general_callbacks(mock_app, benchmark_data, orchestrator)
            register_chart_callbacks(mock_app, benchmark_data)
            
        except Exception as e:
            pytest.fail(f"Callback registration failed: {e}")
    
    def test_chart_function_imports_work(self):
        """Test that chart creation functions can be imported successfully."""
        try:
            from src.dashboard.callbacks.chart_callbacks import (
                create_rankings_chart,
                create_heatmap_chart,
                create_metrics_radar,
                create_speed_accuracy_scatter,
                create_ocr_experiment_chart,
                create_experiment_comparison_chart
            )
            
            # All functions should be callable
            functions = [
                create_rankings_chart,
                create_heatmap_chart, 
                create_metrics_radar,
                create_speed_accuracy_scatter,
                create_ocr_experiment_chart,
                create_experiment_comparison_chart
            ]
            
            for func in functions:
                assert callable(func), f"Function {func.__name__} is not callable"
                
        except ImportError as e:
            pytest.fail(f"Failed to import chart functions: {e}")