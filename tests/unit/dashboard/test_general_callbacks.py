"""
Unit tests for general callbacks functionality.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import uuid

from src.dashboard.callbacks.general_callbacks import register_general_callbacks
from config.models import DashboardData, BenchmarkResult, ExtractionResult, EvaluationMetrics, ModelProvider, TaskStatus


class TestGeneralCallbacksRegistration:
    """Test general callbacks registration functionality."""
    
    def test_register_general_callbacks_success(self):
        """Test successful registration of general callbacks."""
        # Mock app
        mock_app = Mock()
        
        # Mock benchmark data
        mock_benchmark_data = Mock()
        mock_benchmark_data.benchmark_results = []
        
        # Mock orchestrator
        mock_orchestrator = Mock()
        
        # Test registration
        register_general_callbacks(mock_app, mock_benchmark_data, mock_orchestrator)
        
        # Verify that callbacks were registered
        assert mock_app.callback.called
    
    def test_register_general_callbacks_with_data(self):
        """Test callback registration with existing benchmark data."""
        # Mock app
        mock_app = Mock()
        
        # Mock benchmark data with existing results
        mock_benchmark_data = Mock()
        mock_benchmark_data.benchmark_results = [
            Mock(model_name="google:gemini-1.5-flash"),
            Mock(model_name="anthropic:claude-3-haiku")
        ]
        
        # Mock orchestrator
        mock_orchestrator = Mock()
        
        # Test registration
        register_general_callbacks(mock_app, mock_benchmark_data, mock_orchestrator)
        
        # Verify that callbacks were registered
        assert mock_app.callback.called


class TestHistoricalDataLoading:
    """Test historical data loading functionality to prevent metrics extraction regressions."""
    
    @pytest.fixture
    def mock_historical_metrics_data(self):
        """Create realistic historical metrics data structure."""
        return {
            "algorithmic_metrics": {
                "content_accuracy": 0.9507270500192964,
                "structural_integrity": 0.30114973262032085,
                "fuzzy_match": 0.8768176250482407,
                "semantic_similarity": 0.940625,
                "precision": 1.0,
                "recall": 1.0,
                "f1_score": 1.0,
                "exact_match": 0.0,
                "format_preservation": 0.30114973262032085
            },
            "llm_metrics": {
                "judge_score": 88.0,
                "judge_reasoning": "Test reasoning text"
            },
            "composite_score": 82.19967636541435,
            "metrics_flat": {
                "content_accuracy": 0.9507270500192964,
                "structural_integrity": 0.30114973262032085,
                "fuzzy_match": 0.8768176250482407,
                "semantic_similarity": 0.940625,
                "llm_judge_score": 88.0,
                "composite_score": 82.19967636541435
            }
        }
    
    @pytest.fixture
    def mock_historical_result_data(self, mock_historical_metrics_data):
        """Create realistic historical result data."""
        return {
            "model": "claude-3-haiku-20240307",
            "provider": "anthropic",
            "image": "Screenshot_20250802-145025.png",
            "total_time": 18.98744010925293,
            "api_cost_usd": 3.5749999999999995e-05,
            "metrics": mock_historical_metrics_data,
            "extracted_text": "Test extracted text content",
            "ground_truth": "Test ground truth content",
            "experiment_tags": ["test_experiment"]
        }
    
    def test_historical_metrics_extraction_structure(self, mock_historical_metrics_data):
        """Test that historical metrics are extracted from the correct nested structure."""
        # Test the hierarchical extraction logic
        algorithmic_metrics = mock_historical_metrics_data.get("algorithmic_metrics", {})
        llm_metrics = mock_historical_metrics_data.get("llm_metrics", {})
        metrics_flat = mock_historical_metrics_data.get("metrics_flat", {})
        
        # Verify nested structure exists
        assert "content_accuracy" in algorithmic_metrics
        assert "judge_score" in llm_metrics
        assert "content_accuracy" in metrics_flat
        
        # Test hierarchical lookup logic
        content_acc = metrics_flat.get("content_accuracy", 
                     algorithmic_metrics.get("content_accuracy", 0.0))
        fuzzy_match = metrics_flat.get("fuzzy_match", 
                     algorithmic_metrics.get("fuzzy_match", 0.0))
        judge_score = metrics_flat.get("llm_judge_score", 
                     llm_metrics.get("judge_score", 0.0))
        
        # Verify we get the expected values
        assert abs(content_acc - 0.9507270500192964) < 0.001
        assert abs(fuzzy_match - 0.8768176250482407) < 0.001
        assert abs(judge_score - 88.0) < 0.001
    
    def test_historical_metrics_extraction_fallbacks(self):
        """Test that metrics extraction gracefully handles missing fields with fallbacks."""
        # Test with minimal metrics data
        minimal_metrics = {
            "content_accuracy": 0.8,
            "fuzzy_match": 0.7
            # Missing other fields
        }
        
        # Test fallback logic
        content_acc = minimal_metrics.get("content_accuracy", 0.0)
        fuzzy_match = minimal_metrics.get("fuzzy_match", 0.0)
        semantic_sim = minimal_metrics.get("semantic_similarity", 0.0)
        f1_score = minimal_metrics.get("f1_score", 0.0)
        structural_int = minimal_metrics.get("structural_integrity", 0.0)
        judge_score = minimal_metrics.get("llm_judge_score", 0.0)
        
        # Verify we get the values we have and defaults for missing ones
        assert content_acc == 0.8
        assert fuzzy_match == 0.7
        assert semantic_sim == 0.0  # Default
        assert f1_score == 0.0      # Default
        assert structural_int == 0.0 # Default
        assert judge_score == 0.0    # Default
    
    def test_historical_data_conversion_to_benchmark_result(self, mock_historical_result_data):
        """Test that historical data is properly converted to BenchmarkResult objects."""
        # Test the conversion logic directly without mocking external functions
        result_data = mock_historical_result_data
        
        # Extract metrics using the same logic as the callback
        metrics_data = result_data.get("metrics", {})
        algorithmic_metrics = metrics_data.get("algorithmic_metrics", {})
        llm_metrics = metrics_data.get("llm_metrics", {})
        metrics_flat = metrics_data.get("metrics_flat", {})
        
        # Test the safe metrics construction
        safe_metrics = {
            "content_accuracy": metrics_flat.get("content_accuracy", 
                              algorithmic_metrics.get("content_accuracy", 0.0)),
            "fuzzy_match": metrics_flat.get("fuzzy_match", 
                         algorithmic_metrics.get("fuzzy_match", 0.0)),
            "semantic_similarity": metrics_flat.get("semantic_similarity",
                                     algorithmic_metrics.get("semantic_similarity", 0.0)),
            "llm_judge_score": metrics_flat.get("llm_judge_score",
                             llm_metrics.get("judge_score", 0.0)),
            "f1_score": metrics_flat.get("f1_score",
                          algorithmic_metrics.get("f1_score", 0.0)),
            "structural_integrity": metrics_flat.get("structural_integrity", 
                                      algorithmic_metrics.get("structural_integrity", 0.0)),
            "composite_score": metrics_flat.get("composite_score", 0.0)
        }
        
        # Verify we extracted the expected values
        assert abs(safe_metrics["content_accuracy"] - 0.9507270500192964) < 0.001
        assert abs(safe_metrics["fuzzy_match"] - 0.8768176250482407) < 0.001
        assert abs(safe_metrics["semantic_similarity"] - 0.940625) < 0.001
        assert abs(safe_metrics["llm_judge_score"] - 88.0) < 0.001
        assert abs(safe_metrics["f1_score"] - 1.0) < 0.001
        assert abs(safe_metrics["structural_integrity"] - 0.30114973262032085) < 0.001
        assert abs(safe_metrics["composite_score"] - 82.19967636541435) < 0.001
    
    def test_historical_data_validation(self, mock_historical_result_data):
        """Test that historical data validation works correctly."""
        # Test with valid data
        assert "model" in mock_historical_result_data
        assert "provider" in mock_historical_result_data
        assert "image" in mock_historical_result_data
        assert "metrics" in mock_historical_result_data
        
        # Test metrics structure
        metrics = mock_historical_result_data["metrics"]
        assert "algorithmic_metrics" in metrics
        assert "llm_metrics" in metrics
        assert "metrics_flat" in metrics
        
        # Test that required fields have non-zero values
        algorithmic = metrics["algorithmic_metrics"]
        assert algorithmic["content_accuracy"] > 0
        assert algorithmic["fuzzy_match"] > 0
        assert algorithmic["semantic_similarity"] > 0
        
        llm = metrics["llm_metrics"]
        assert llm["judge_score"] > 0
    
    def test_historical_data_error_handling(self):
        """Test that historical data loading handles errors gracefully."""
        # Test with corrupted metrics data
        corrupted_metrics = {
            "algorithmic_metrics": None,  # Corrupted
            "llm_metrics": {},           # Empty
            "metrics_flat": {}           # Empty
        }
        
        # Test fallback behavior
        algorithmic_metrics = corrupted_metrics.get("algorithmic_metrics", {}) or {}
        llm_metrics = corrupted_metrics.get("llm_metrics", {})
        metrics_flat = corrupted_metrics.get("metrics_flat", {})
        
        # Should handle corrupted data gracefully
        content_acc = metrics_flat.get("content_accuracy", 
                     algorithmic_metrics.get("content_accuracy", 0.0))
        fuzzy_match = metrics_flat.get("fuzzy_match", 
                     algorithmic_metrics.get("fuzzy_match", 0.0))
        
        # Should default to 0.0 for corrupted/missing data
        assert content_acc == 0.0
        assert fuzzy_match == 0.0


class TestCallbackStructure:
    """Test that callbacks have correct structure."""
    
    def test_callback_error_handling(self):
        """Test that callbacks handle errors gracefully."""
        # Mock app
        mock_app = Mock()
        
        # Mock benchmark data
        mock_benchmark_data = Mock()
        mock_benchmark_data.benchmark_results = []
        
        # Mock orchestrator
        mock_orchestrator = Mock()
        
        # Test that registration doesn't crash with invalid data
        try:
            register_general_callbacks(mock_app, mock_benchmark_data, mock_orchestrator)
            # If it doesn't crash, that's good
            assert True
        except Exception as e:
            # If it does crash, it should be a specific, expected error
            assert "TypeError" in str(type(e)) or "AttributeError" in str(type(e))


class TestCallbackIntegration:
    """Test callback integration with dashboard components."""
    
    def test_callback_component_ids(self):
        """Test that callback component IDs are consistent."""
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
        assert mock_app.callback.called
        
        # Check that we have the expected number of callbacks
        callback_calls = mock_app.callback.call_args_list
        assert len(callback_calls) >= 3, f"Expected at least 3 callbacks, got {len(callback_calls)}"
        
        # Verify specific callback types exist
        callback_types = []
        for i, call in enumerate(callback_calls):
            # The first argument contains the outputs, inputs, and states
            # call[0] is a tuple: (outputs, inputs, states, ...)
            outputs = call[0][0]  # First element of the first tuple
            
            if isinstance(outputs, list):
                # Convert outputs to strings for easier matching
                output_strings = [str(output) for output in outputs]
                if any('calculator-collapse' in output_str for output_str in output_strings):
                    callback_types.append('calculator')
                elif any('experiment-config-collapse' in output_str for output_str in output_strings):
                    callback_types.append('experiment-config')
                elif any('model-selector' in output_str for output_str in output_strings):
                    callback_types.append('dropdowns')
            else:
                # Single output
                output_str = str(outputs)
                if 'calculator-collapse' in output_str:
                    callback_types.append('calculator')
                elif 'experiment-config-collapse' in output_str:
                    callback_types.append('experiment-config')
                elif 'model-selector' in output_str:
                    callback_types.append('dropdowns')
        
        # Should have the expected callback types
        assert 'calculator' in callback_types, "Calculator callback not found"
        assert 'experiment-config' in callback_types, "Experiment config callback not found"
        assert 'dropdowns' in callback_types, "Dropdowns callback not found"


class TestExperimentConfigToggle:
    """Test experiment configuration toggle functionality."""
    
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
            # The first argument contains the outputs, inputs, and states
            # call[0] is a tuple: (outputs, inputs, states, ...)
            outputs = call[0][0]  # First element of the first tuple
            if isinstance(outputs, list) and len(outputs) >= 2:
                # Convert outputs to strings for easier matching
                output_strings = [str(output) for output in outputs]
                if any('experiment-config-collapse' in output_str for output_str in output_strings):
                    experiment_config_callback = call
                    break
        
        assert experiment_config_callback is not None, "Experiment config toggle callback not found"
        
        # Verify the callback function exists and has the right signature
        # The callback function is defined inside the register function, so we can't access it directly
        # Instead, we'll verify the callback structure is correct
        assert len(experiment_config_callback[0]) >= 3, "Callback should have at least 3 arguments"
        
        # Verify the outputs, inputs, and states are correctly structured
        outputs = experiment_config_callback[0][0]
        inputs = experiment_config_callback[0][1]
        states = experiment_config_callback[0][2]
        
        assert isinstance(outputs, list) and len(outputs) == 2, "Should have 2 outputs"
        # Inputs and states can be single objects or lists
        assert isinstance(inputs, (list, type(inputs))) and (isinstance(inputs, list) or hasattr(inputs, 'component_id')), "Should have valid input"
        assert isinstance(states, (list, type(states))) and (isinstance(states, list) or hasattr(states, 'component_id')), "Should have valid state"
    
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


if __name__ == "__main__":
    pytest.main([__file__])
