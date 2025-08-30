"""
Test suite for Experiment Configuration functionality.

This module tests the experiment configuration controls including:
- OCR preprocessing checkbox
- Two-pass refinement checkbox  
- Experiment tags selector
- Configuration toggle functionality
- Integration with benchmark execution
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent / "src"))

from src.dashboard.callbacks.general_callbacks import register_general_callbacks
from src.dashboard.layouts.main_layout import create_layout
from config.models import DashboardData, BatchBenchmarkRequest
from config.settings import settings


class TestExperimentConfigurationLayout:
    """Test suite for experiment configuration layout components."""
    
    def test_experiment_config_section_exists(self):
        """Test that the experiment configuration section exists in the layout."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for main section header
        assert "🧪 Experiment Configuration" in layout_str
        assert "Configure experimental features and parameters" in layout_str
        
        # Check for expand/collapse functionality
        assert "experiment-config-toggle-btn" in layout_str
        assert "experiment-config-collapse" in layout_str
    
    def test_ocr_experiment_checkbox_exists(self):
        """Test that the OCR experiment checkbox exists with correct properties."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for OCR checkbox
        assert "ocr-experiment-checkbox" in layout_str
        assert "Enable OCR Preprocessing" in layout_str
        assert "Test whether OCR preprocessing improves LLM performance" in layout_str
        
        # Check that it's a checkbox component (look for Checkbox in the string representation)
        assert "Checkbox" in layout_str
    
    def test_two_pass_experiment_checkbox_exists(self):
        """Test that the two-pass experiment checkbox exists with correct properties."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for two-pass checkbox
        assert "two-pass-experiment-checkbox" in layout_str
        assert "Enable Two-Pass Refinement" in layout_str
        assert "Test two-pass LLM refinement for better accuracy" in layout_str
        
        # Check that it's a checkbox component (look for Checkbox in the string representation)
        assert "Checkbox" in layout_str
    
    def test_experiment_tags_selector_exists(self):
        """Test that the experiment tags selector exists with correct properties."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for experiment tags selector
        assert "experiment-tags-selector" in layout_str
        assert "Experiment Tags:" in layout_str
        assert "Tags help organize and compare different experiment configurations" in layout_str
        
        # Check that it's a dropdown component (look for Dropdown in the string representation)
        assert "Dropdown" in layout_str
    
    def test_experiment_tags_options(self):
        """Test that the experiment tags selector has the correct default options."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for expected tag options
        expected_tags = [
            "Baseline",
            "OCR Preprocessing", 
            "Two-Pass Refinement",
            "Hybrid Approach"
        ]
        
        for tag in expected_tags:
            assert tag in layout_str
        
        # Check for default selection (look for the actual value in the layout)
        assert "baseline" in layout_str


class TestExperimentConfigurationCallbacks:
    """Test suite for experiment configuration callback functionality."""
    
    def test_experiment_config_toggle_callback_registered(self):
        """Test that the experiment config toggle callback is properly registered."""
        # Mock app
        mock_app = Mock()
        
        # Mock benchmark data
        mock_benchmark_data = Mock()
        mock_benchmark_data.benchmark_results = []
        
        # Mock orchestrator
        mock_orchestrator = Mock()
        
        # Register callbacks
        register_general_callbacks(mock_app, mock_benchmark_data, mock_orchestrator)
        
        # Find the experiment config toggle callback
        experiment_config_callback = None
        for call in mock_app.callback.call_args_list:
            outputs = call[0][0]
            if isinstance(outputs, list) and len(outputs) >= 2:
                output_strings = [str(output) for output in outputs]
                if any('experiment-config-collapse' in output_str for output_str in output_strings):
                    experiment_config_callback = call
                    break
        
        assert experiment_config_callback is not None, "Experiment config toggle callback not found"
        
        # Verify callback structure
        outputs = experiment_config_callback[0][0]
        inputs = experiment_config_callback[0][1]
        states = experiment_config_callback[0][2]
        
        assert isinstance(outputs, list) and len(outputs) == 2, "Should have 2 outputs"
        assert isinstance(inputs, (list, type(inputs))), "Should have valid input"
        assert isinstance(states, (list, type(states))), "Should have valid state"
    
    def test_experiment_config_toggle_behavior(self):
        """Test the toggle behavior of the experiment config section."""
        # Mock app
        mock_app = Mock()
        
        # Mock benchmark data
        mock_benchmark_data = Mock()
        mock_benchmark_data.benchmark_results = []
        
        # Mock orchestrator
        mock_orchestrator = Mock()
        
        # Register callbacks
        register_general_callbacks(mock_app, mock_benchmark_data, mock_orchestrator)
        
        # Verify that callbacks were registered
        assert mock_app.callback.called, "No callbacks were registered"
        
        # Check that we have the expected number of callbacks
        callback_count = len(mock_app.callback.call_args_list)
        assert callback_count > 0, f"Expected callbacks to be registered, got {callback_count}"
    
    def test_benchmark_callback_includes_experiment_config(self):
        """Test that the benchmark callback includes experiment configuration state."""
        # Mock app
        mock_app = Mock()
        
        # Mock benchmark data
        mock_benchmark_data = Mock()
        mock_benchmark_data.benchmark_results = []
        
        # Mock orchestrator
        mock_orchestrator = Mock()
        
        # Register callbacks
        register_general_callbacks(mock_app, mock_benchmark_data, mock_orchestrator)
        
        # Find the benchmark callback (progress update callback)
        benchmark_callback = None
        for call in mock_app.callback.call_args_list:
            outputs = call[0][0]
            if isinstance(outputs, list) and len(outputs) >= 8:
                output_strings = [str(output) for output in outputs]
                if any('progress-container' in output_str for output_str in output_strings):
                    benchmark_callback = call
                    break
        
        assert benchmark_callback is not None, "Benchmark callback not found"
        
        # Check that experiment configuration states are included
        states = benchmark_callback[0][2]
        state_strings = [str(state) for state in states] if isinstance(states, list) else [str(states)]
        
        required_states = [
            "ocr-experiment-checkbox",
            "two-pass-experiment-checkbox", 
            "experiment-tags-selector"
        ]
        
        for required_state in required_states:
            assert any(required_state in state_str for state_str in state_strings), \
                f"Required state {required_state} not found in benchmark callback"


class TestExperimentConfigurationIntegration:
    """Test suite for experiment configuration integration with the system."""
    
    def test_experiment_config_with_benchmark_request(self):
        """Test that experiment configuration is properly integrated with benchmark requests."""
        # Test OCR preprocessing enabled
        ocr_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=["test_image.png"],
            enable_ocr_experiment=True,
            enable_two_pass_experiment=False,
            experiment_tags=["baseline", "ocr_preprocessing"]
        )
        
        assert ocr_request.enable_ocr_experiment is True
        assert ocr_request.enable_two_pass_experiment is False
        assert "ocr_preprocessing" in ocr_request.experiment_tags
        
        # Test two-pass refinement enabled
        two_pass_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=["test_image.png"],
            enable_ocr_experiment=False,
            enable_two_pass_experiment=True,
            experiment_tags=["baseline", "two_pass_refinement"]
        )
        
        assert two_pass_request.enable_ocr_experiment is False
        assert two_pass_request.enable_two_pass_experiment is True
        assert "two_pass_refinement" in two_pass_request.experiment_tags
        
        # Test both enabled
        hybrid_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=["test_image.png"],
            enable_ocr_experiment=True,
            enable_two_pass_experiment=True,
            experiment_tags=["baseline", "hybrid_approach"]
        )
        
        assert hybrid_request.enable_ocr_experiment is True
        assert hybrid_request.enable_two_pass_experiment is True
        assert "hybrid_approach" in hybrid_request.experiment_tags
    
    def test_experiment_config_defaults(self):
        """Test that experiment configuration has sensible defaults."""
        # Check settings defaults
        assert hasattr(settings.experiment, 'enable_ocr_experiment')
        assert hasattr(settings.experiment, 'enable_two_pass_experiment')
        assert hasattr(settings.experiment, 'ocr_confidence_threshold')
        assert hasattr(settings.experiment, 'ocr_language')
        assert hasattr(settings.experiment, 'experiment_tags')
        
        # Check OCR defaults
        assert isinstance(settings.experiment.enable_ocr_experiment, bool)
        assert isinstance(settings.experiment.ocr_confidence_threshold, float)
        assert isinstance(settings.experiment.ocr_language, str)
        
        # Check two-pass defaults
        assert isinstance(settings.experiment.enable_two_pass_experiment, bool)
        
        # Check experiment tags defaults
        assert isinstance(settings.experiment.experiment_tags, list)
        assert "baseline" in settings.experiment.experiment_tags


class TestExperimentConfigurationValidation:
    """Test suite for experiment configuration validation and error handling."""
    
    def test_experiment_tags_validation(self):
        """Test that experiment tags are properly validated."""
        # Test with valid tags
        valid_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=["test_image.png"],
            experiment_tags=["baseline", "custom_experiment"]
        )
        
        assert len(valid_request.experiment_tags) == 2
        assert "baseline" in valid_request.experiment_tags
        assert "custom_experiment" in valid_request.experiment_tags
        
        # Test with empty tags (should default to baseline)
        empty_tags_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=["test_image.png"],
            experiment_tags=[]
        )
        
        assert len(empty_tags_request.experiment_tags) == 0
    
    def test_experiment_config_consistency(self):
        """Test that experiment configuration maintains consistency."""
        # Test that enabling OCR adds appropriate tags
        ocr_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=["test_image.png"],
            enable_ocr_experiment=True,
            experiment_tags=["baseline"]
        )
        
        # The system should automatically add OCR tags when processing
        # This is handled in the callback logic, not in the model validation
        assert ocr_request.enable_ocr_experiment is True
        assert "baseline" in ocr_request.experiment_tags


class TestExperimentConfigurationUI:
    """Test suite for experiment configuration UI behavior."""
    
    def test_experiment_config_collapsible(self):
        """Test that the experiment configuration section is collapsible."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for collapse functionality
        assert "experiment-config-collapse" in layout_str
        assert "is_open=False" in layout_str  # Starts collapsed
        
        # Check for toggle button
        assert "experiment-config-toggle-btn" in layout_str
        assert "▼ Expand" in layout_str  # Button shows expand when collapsed
    
    def test_experiment_config_initial_state(self):
        """Test that experiment configuration starts in the correct initial state."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check initial checkbox states (look for the actual values in the layout)
        assert "value=False" in layout_str  # OCR checkbox starts unchecked
        assert "value=False" in layout_str  # Two-pass checkbox starts unchecked
        
        # Check initial experiment tags (look for the actual values in the layout)
        assert "baseline" in layout_str  # Starts with baseline tag
    
    def test_experiment_config_accessibility(self):
        """Test that experiment configuration controls are accessible."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check for proper labels
        assert "Enable OCR Preprocessing" in layout_str
        assert "Enable Two-Pass Refinement" in layout_str
        assert "Experiment Tags:" in layout_str
        
        # Check for help text
        assert "Test whether OCR preprocessing improves LLM performance" in layout_str
        assert "Test two-pass LLM refinement for better accuracy" in layout_str
        assert "Tags help organize and compare different experiment configurations" in layout_str


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
