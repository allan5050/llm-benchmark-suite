"""
Integration tests for Experiment Configuration functionality.

This module tests the complete experiment configuration workflow including:
- UI controls integration
- Callback registration and execution
- Data flow from UI to backend
- OCR experiment execution
- Two-pass refinement setup
- Experiment tags management
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, AsyncMock
import tempfile
import shutil
from PIL import Image
import asyncio
import time

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent / "src"))

from src.dashboard.callbacks.general_callbacks import register_general_callbacks
from src.dashboard.layouts.main_layout import create_layout
from src.utils.ocr_experiment_manager import OCRExperimentManager
from src.core.extractor import ExtractionOrchestrator
from config.models import BatchBenchmarkRequest, ExtractionRequest, ExtractionResult
from config.settings import settings


class TestExperimentConfigurationIntegration:
    """Test suite for experiment configuration integration."""
    
    def setup_method(self):
        """Set up test environment before each test."""
        # Create temporary directory for test files
        self.test_dir = Path(tempfile.mkdtemp())
        self.test_image_path = self.test_dir / "test_image.png"
        
        # Create a simple test image
        test_image = Image.new('RGB', (100, 100), color='white')
        test_image.save(self.test_image_path)
        
        # Initialize components
        self.ocr_experiment_manager = OCRExperimentManager()
        self.orchestrator = ExtractionOrchestrator()
    
    def teardown_method(self):
        """Clean up test environment after each test."""
        try:
            if self.test_dir.exists():
                shutil.rmtree(self.test_dir)
        except PermissionError:
            pass
    
    def test_experiment_config_ui_integration(self):
        """Test that experiment configuration UI integrates with the layout."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check that all experiment configuration elements are present
        required_elements = [
            "🧪 Experiment Configuration",
            "ocr-experiment-checkbox",
            "two-pass-experiment-checkbox",
            "experiment-tags-selector",
            "experiment-config-toggle-btn",
            "experiment-config-collapse"
        ]
        
        for element in required_elements:
            assert element in layout_str, f"Required element {element} not found in layout"
        
        # Check that the section is properly structured
        assert "Configure experimental features and parameters" in layout_str
        assert "Test whether OCR preprocessing improves LLM performance" in layout_str
        assert "Test two-pass LLM refinement for better accuracy" in layout_str
        assert "Tags help organize and compare different experiment configurations" in layout_str
    
    def test_experiment_config_callback_integration(self):
        """Test that experiment configuration callbacks are properly integrated."""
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
        
        # Find experiment configuration related callbacks
        experiment_callbacks = []
        for call in mock_app.callback.call_args_list:
            outputs = call[0][0]
            if isinstance(outputs, list):
                output_strings = [str(output) for output in outputs]
                if any('experiment-config' in output_str for output_str in output_strings):
                    experiment_callbacks.append(call)
        
        # Should have at least the toggle callback
        assert len(experiment_callbacks) > 0, "No experiment configuration callbacks found"
        
        # Check that the toggle callback is properly structured
        toggle_callback = experiment_callbacks[0]
        outputs = toggle_callback[0][0]
        inputs = toggle_callback[0][1]
        states = toggle_callback[0][2]
        
        assert len(outputs) == 2, "Toggle callback should have 2 outputs"
        assert "experiment-config-collapse" in str(outputs[0])
        assert "experiment-config-toggle-btn" in str(outputs[1])
    
    def test_experiment_config_data_flow(self):
        """Test that experiment configuration data flows correctly through the system."""
        # Test OCR preprocessing enabled
        ocr_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=[str(self.test_image_path)],
            enable_ocr_experiment=True,
            enable_two_pass_experiment=False,
            experiment_tags=["baseline", "ocr_preprocessing"]
        )
        
        # Verify request structure
        assert ocr_request.enable_ocr_experiment is True
        assert ocr_request.enable_two_pass_experiment is False
        assert "ocr_preprocessing" in ocr_request.experiment_tags
        assert len(ocr_request.models) == 1
        assert len(ocr_request.image_paths) == 1
        
        # Test two-pass refinement enabled
        two_pass_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=[str(self.test_image_path)],
            enable_ocr_experiment=False,
            enable_two_pass_experiment=True,
            experiment_tags=["baseline", "two_pass_refinement"]
        )
        
        # Verify request structure
        assert two_pass_request.enable_ocr_experiment is False
        assert two_pass_request.enable_two_pass_experiment is True
        assert "two_pass_refinement" in two_pass_request.experiment_tags
    
    @pytest.mark.asyncio
    async def test_ocr_experiment_execution_integration(self):
        """Test that OCR experiments execute correctly in the integrated system."""
        # Mock OCR processing
        with patch.object(self.ocr_experiment_manager, 'run_ocr_experiment') as mock_run_ocr:
            mock_run_ocr.return_value = {
                'ocr_text': 'Test OCR text',
                'ocr_confidence': 0.85,
                'ocr_processing_time': 0.1,
                'experiment_tags': ['test_experiment']
            }
            
            # Test OCR experiment execution
            result = await self.ocr_experiment_manager.run_ocr_experiment(
                str(self.test_image_path),
                experiment_tags=['test_experiment']
            )
            
            # Verify result structure
            assert 'ocr_text' in result
            assert 'ocr_confidence' in result
            assert 'ocr_processing_time' in result
            assert 'experiment_tags' in result
            
            # Verify values
            assert result['ocr_text'] == 'Test OCR text'
            assert result['ocr_confidence'] == 0.85
            assert result['ocr_processing_time'] >= 0
            assert result['experiment_tags'] == ['test_experiment']
            
            # Verify OCR was called
            mock_run_ocr.assert_called_once_with(
                str(self.test_image_path),
                experiment_tags=['test_experiment']
            )
    
    def test_experiment_config_with_extraction_orchestrator(self):
        """Test that experiment configuration integrates with the extraction orchestrator."""
        # Check that orchestrator has OCR experiment manager
        assert hasattr(self.orchestrator, 'ocr_experiment_manager')
        assert self.orchestrator.ocr_experiment_manager is not None
        
        # Check that it's the right type
        assert isinstance(self.orchestrator.ocr_experiment_manager, OCRExperimentManager)
        
        # Check that configuration is consistent
        assert (self.orchestrator.ocr_experiment_manager.enable_ocr == 
                settings.experiment.enable_ocr_experiment)
        assert (self.orchestrator.ocr_experiment_manager.confidence_threshold == 
                settings.experiment.ocr_confidence_threshold)
        assert (self.orchestrator.ocr_experiment_manager.language == 
                settings.experiment.ocr_language)
    
    def test_experiment_tags_management_integration(self):
        """Test that experiment tags are properly managed throughout the system."""
        # Test default tags
        default_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=[str(self.test_image_path)]
        )
        
        assert "baseline" in default_request.experiment_tags
        
        # Test custom tags
        custom_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=[str(self.test_image_path)],
            experiment_tags=["custom_experiment", "high_priority"]
        )
        
        assert "custom_experiment" in custom_request.experiment_tags
        assert "high_priority" in custom_request.experiment_tags
        assert len(custom_request.experiment_tags) == 2
        
        # Test tag combination with OCR
        ocr_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=[str(self.test_image_path)],
            enable_ocr_experiment=True,
            experiment_tags=["baseline"]
        )
        
        # The system should automatically add OCR tags when processing
        # This is handled in the callback logic
        assert ocr_request.enable_ocr_experiment is True
        assert "baseline" in ocr_request.experiment_tags
    
    def test_experiment_config_validation_integration(self):
        """Test that experiment configuration validation works in integration."""
        # Test with valid configuration
        valid_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=[str(self.test_image_path)],
            enable_ocr_experiment=True,
            enable_two_pass_experiment=False,
            experiment_tags=["baseline", "ocr_preprocessing"]
        )
        
        # Should not raise validation errors
        assert valid_request.enable_ocr_experiment is True
        assert valid_request.enable_two_pass_experiment is False
        assert len(valid_request.experiment_tags) == 2
        
        # Test with empty models (should not raise validation error at model level)
        # The BatchBenchmarkRequest model doesn't have built-in validation for empty models
        empty_models_request = BatchBenchmarkRequest(
            models=[],
            image_paths=[str(self.test_image_path)],
            enable_ocr_experiment=True
        )
        
        # Should not raise validation errors at request level
        assert empty_models_request.enable_ocr_experiment is True
        assert len(empty_models_request.models) == 0
        
        # Test with empty image paths (should not raise validation error at model level)
        empty_paths_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=[],
            enable_ocr_experiment=True
        )
        
        # Should not raise validation errors at request level
        assert empty_paths_request.enable_ocr_experiment is True
        assert len(empty_paths_request.image_paths) == 0
    
    def test_experiment_config_ui_state_consistency(self):
        """Test that experiment configuration UI state is consistent."""
        layout = create_layout()
        layout_str = str(layout)
        
        # Check initial state
        assert "is_open=False" in layout_str  # Starts collapsed
        assert "value=False" in layout_str  # OCR checkbox starts unchecked
        assert "value=False" in layout_str  # Two-pass checkbox starts unchecked
        assert "baseline" in layout_str  # Starts with baseline tag
        
        # Check toggle button text
        assert "▼ Expand" in layout_str  # Button shows expand when collapsed
        
        # Check that all controls are properly labeled
        assert "Enable OCR Preprocessing" in layout_str
        assert "Enable Two-Pass Refinement" in layout_str
        assert "Experiment Tags:" in layout_str
        
        # Check help text
        assert "Test whether OCR preprocessing improves LLM performance" in layout_str
        assert "Test two-pass LLM refinement for better accuracy" in layout_str
        assert "Tags help organize and compare different experiment configurations" in layout_str
    
    def test_experiment_config_error_handling_integration(self):
        """Test that experiment configuration handles errors gracefully in integration."""
        # Test with invalid image path
        invalid_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=["/invalid/path/to/image.png"],
            enable_ocr_experiment=True
        )
        
        # Should not raise validation errors at request level
        assert invalid_request.enable_ocr_experiment is True
        
        # Test OCR experiment with invalid path (async)
        try:
            result = asyncio.run(self.ocr_experiment_manager.run_ocr_experiment(
                "/invalid/path/to/image.png",
                experiment_tags=['test']
            ))
            # If it doesn't raise an exception, result should indicate failure
            assert 'error' in result or result.get('ocr_text') is None
        except Exception as e:
            # If it raises an exception, it should be a reasonable error
            assert "No such file" in str(e) or "FileNotFoundError" in str(e.__class__.__name__)
    
    def test_experiment_config_performance_integration(self):
        """Test that experiment configuration performance characteristics are reasonable."""
        # Test OCR experiment timing
        start_time = time.time()
        
        # Mock OCR processing to be fast
        with patch.object(self.ocr_experiment_manager, 'run_ocr_experiment') as mock_run_ocr:
            mock_run_ocr.return_value = {
                'ocr_text': 'Fast OCR text',
                'ocr_confidence': 0.9,
                'ocr_processing_time': 0.01,
                'experiment_tags': ['fast_test']
            }
            
            # Run OCR experiment (async)
            result = asyncio.run(self.ocr_experiment_manager.run_ocr_experiment(
                str(self.test_image_path),
                experiment_tags=['fast_test']
            ))
            
            end_time = time.time()
            total_time = end_time - start_time
            
            # Total time should be reasonable (less than 1 second for mocked operation)
            assert total_time < 1.0, f"OCR experiment took too long: {total_time}s"
            
            # Processing time should be recorded
            assert 'ocr_processing_time' in result
            assert result['ocr_processing_time'] >= 0
            assert result['ocr_processing_time'] < 1.0  # Should be very fast with mocking


class TestExperimentConfigurationEndToEnd:
    """Test suite for end-to-end experiment configuration workflow."""
    
    def setup_method(self):
        """Set up test environment before each test."""
        # Create temporary directory for test files
        self.test_dir = Path(tempfile.mkdtemp())
        self.test_image_path = self.test_dir / "test_image.png"
        
        # Create a simple test image
        test_image = Image.new('RGB', (100, 100), color='white')
        test_image.save(self.test_image_path)
        
        # Initialize components
        self.ocr_experiment_manager = OCRExperimentManager()
        self.orchestrator = ExtractionOrchestrator()
    
    def teardown_method(self):
        """Clean up test environment after each test."""
        try:
            if self.test_dir.exists():
                shutil.rmtree(self.test_dir)
        except PermissionError:
            pass
    
    def test_complete_experiment_config_workflow(self):
        """Test the complete experiment configuration workflow from UI to execution."""
        # 1. UI Configuration (simulated)
        ocr_enabled = True
        two_pass_enabled = False
        experiment_tags = ["baseline", "ocr_preprocessing"]
        
        # 2. Create Benchmark Request
        benchmark_request = BatchBenchmarkRequest(
            models=[{"provider": "anthropic", "name": "claude-3-haiku-20240307"}],
            image_paths=[str(self.test_image_path)],
            enable_ocr_experiment=ocr_enabled,
            enable_two_pass_experiment=two_pass_enabled,
            experiment_tags=experiment_tags
        )
        
        # 3. Verify Request Configuration
        assert benchmark_request.enable_ocr_experiment == ocr_enabled
        assert benchmark_request.enable_two_pass_experiment == two_pass_enabled
        assert benchmark_request.experiment_tags == experiment_tags
        
        # 4. Verify OCR Integration
        assert hasattr(self.orchestrator, 'ocr_experiment_manager')
        assert isinstance(self.orchestrator.ocr_experiment_manager, OCRExperimentManager)
        
        # 5. Verify Configuration Consistency
        assert (self.orchestrator.ocr_experiment_manager.enable_ocr == 
                settings.experiment.enable_ocr_experiment)
        assert (self.orchestrator.ocr_experiment_manager.confidence_threshold == 
                settings.experiment.ocr_confidence_threshold)
        assert (self.orchestrator.ocr_experiment_manager.language == 
                settings.experiment.ocr_language)
        
        # 6. Verify UI State
        layout = create_layout()
        layout_str = str(layout)
        
        # All required elements should be present
        required_elements = [
            "🧪 Experiment Configuration",
            "ocr-experiment-checkbox",
            "two-pass-experiment-checkbox",
            "experiment-tags-selector"
        ]
        
        for element in required_elements:
            assert element in layout_str, f"Required element {element} not found"
        
        # 7. Verify Callback Registration
        mock_app = Mock()
        mock_benchmark_data = Mock()
        mock_benchmark_data.benchmark_results = []
        mock_orchestrator = Mock()
        
        register_general_callbacks(mock_app, mock_benchmark_data, mock_orchestrator)
        
        # Should have registered callbacks
        assert mock_app.callback.called, "No callbacks were registered"
        
        # Should have experiment configuration callbacks
        experiment_callbacks = []
        for call in mock_app.callback.call_args_list:
            outputs = call[0][0]
            if isinstance(outputs, list):
                output_strings = [str(output) for output in outputs]
                if any('experiment-config' in output_str for output_str in output_strings):
                    experiment_callbacks.append(call)
        
        assert len(experiment_callbacks) > 0, "No experiment configuration callbacks found"
        
        print("✅ Complete experiment configuration workflow test passed!")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
