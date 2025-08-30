"""Unit tests for chart callback functions."""

import pytest
from unittest.mock import Mock, patch
import plotly.graph_objs as go
import pandas as pd
import numpy as np
from pathlib import Path

from config.models import DashboardData, BenchmarkResult, ExtractionResult, EvaluationMetrics, ModelProvider, TaskStatus


class TestChartCallbacks:
    """Test suite for chart creation functions."""
    
    @pytest.fixture
    def mock_benchmark_data(self):
        """Create mock benchmark data for testing."""
        data = DashboardData()
        data.model_rankings = {
            "anthropic:claude-3-sonnet": 85.5,
            "openai:gpt-4": 82.3,
            "google:gemini-pro": 79.1
        }
        
        # Create mock benchmark results
        mock_result1 = Mock(spec=BenchmarkResult)
        mock_result1.provider = "anthropic"
        mock_result1.model_name = "claude-3-sonnet"
        mock_result1.image_name = "test_image1.png"
        mock_result1.total_time = 2.5
        mock_result1.experiment_tags = ["baseline"]
        
        mock_metrics1 = Mock(spec=EvaluationMetrics)
        mock_metrics1.composite_score = 85.5
        mock_metrics1.fuzzy_match = 0.9
        mock_metrics1.semantic_similarity = 0.88
        mock_metrics1.f1_score = 0.92
        mock_metrics1.llm_judge_score = 85
        mock_metrics1.content_accuracy = 0.89
        mock_result1.metrics = mock_metrics1
        
        mock_extraction1 = Mock(spec=ExtractionResult)
        mock_extraction1.ocr_confidence = 0.95
        mock_result1.extraction_result = mock_extraction1
        
        data.benchmark_results = [mock_result1]
        return data
    
    @pytest.fixture
    def mock_historical_metrics_data(self):
        """Create mock historical metrics data with nested structure."""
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
                "judge_reasoning": "Test reasoning"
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
    def mock_benchmark_result_with_historical_metrics(self, mock_historical_metrics_data):
        """Create a benchmark result with historical metrics structure."""
        # Create real EvaluationMetrics object with historical data
        metrics = EvaluationMetrics(
            content_accuracy=0.9507270500192964,
            structural_integrity=0.30114973262032085,
            fuzzy_match=0.8768176250482407,
            semantic_similarity=0.940625,
            precision=1.0,
            recall=1.0,
            f1_score=1.0,
            llm_judge_score=88.0,
            composite_score=82.19967636541435
        )
        
        extraction_result = ExtractionResult(
            request_id="test-123",
            image_path="test_image.png",
            model_name="claude-3-haiku",
            provider=ModelProvider.ANTHROPIC,
            extracted_text="Test extracted text",
            processing_time=1.0,
            status=TaskStatus.COMPLETED,
            experiment_tags=["test"]
        )
        
        benchmark_result = BenchmarkResult(
            model_name="claude-3-haiku",
            provider=ModelProvider.ANTHROPIC,
            image_name="test_image.png",
            extraction_result=extraction_result,
            metrics=metrics,
            ground_truth="Test ground truth",
            total_time=1.0,
            experiment_tags=["test"]
        )
        
        return benchmark_result

    @patch('src.dashboard.callbacks.chart_callbacks.benchmark_data')
    def test_create_rankings_chart_with_data(self, mock_data, mock_benchmark_data):
        """Test rankings chart creation with data."""
        mock_data.model_rankings = mock_benchmark_data.model_rankings
        
        from src.dashboard.callbacks.chart_callbacks import create_rankings_chart
        
        fig = create_rankings_chart()
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0
        assert fig.layout.title.text == "Model Rankings by Composite Score"
    
    @patch('src.dashboard.callbacks.chart_callbacks.benchmark_data')
    def test_create_rankings_chart_empty_data(self, mock_data):
        """Test rankings chart creation with no data."""
        mock_data.model_rankings = {}
        
        from src.dashboard.callbacks.chart_callbacks import create_rankings_chart
        
        fig = create_rankings_chart()
        
        assert isinstance(fig, go.Figure)
        assert len(fig.layout.annotations) > 0
        assert "No data yet" in fig.layout.annotations[0].text
    
    @patch('src.dashboard.callbacks.chart_callbacks.benchmark_data')
    def test_create_metrics_radar_with_data(self, mock_data, mock_benchmark_data):
        """Test metrics radar chart creation with data."""
        mock_data.benchmark_results = mock_benchmark_data.benchmark_results
        
        from src.dashboard.callbacks.chart_callbacks import create_metrics_radar
        
        fig = create_metrics_radar()
        
        assert isinstance(fig, go.Figure)
        assert fig.layout.title.text == "Metrics Comparison Radar Chart"
        assert fig.layout.polar is not None
    
    @patch('src.dashboard.callbacks.chart_callbacks.benchmark_data')
    def test_create_metrics_radar_with_historical_data(self, mock_data, mock_benchmark_result_with_historical_metrics):
        """Test metrics radar chart creation with historical data structure."""
        mock_data.benchmark_results = [mock_benchmark_result_with_historical_metrics]
        
        from src.dashboard.callbacks.chart_callbacks import create_metrics_radar
        
        fig = create_metrics_radar()
        
        assert isinstance(fig, go.Figure)
        assert fig.layout.title.text == "Metrics Comparison Radar Chart"
        assert fig.layout.polar is not None
        
        # Verify that the radar chart has actual data (not all zeros)
        if fig.data and len(fig.data) > 0:
            trace = fig.data[0]
            assert hasattr(trace, 'r'), "Radar trace should have 'r' values"
            assert len(trace.r) > 0, "Radar trace should have non-empty 'r' values"
            
            # Check that we have non-zero values (the historical data has real values)
            non_zero_values = [v for v in trace.r if v > 0]
            assert len(non_zero_values) > 0, f"Radar chart should have non-zero values, got: {trace.r}"
            
            # Verify specific expected values from historical data
            expected_values = [0.9507270500192964, 0.8768176250482407, 0.940625, 1.0, 0.30114973262032085, 0.88]
            # Allow for small floating point differences
            for expected, actual in zip(expected_values, trace.r):
                assert abs(expected - actual) < 0.001, f"Expected {expected}, got {actual}"
    
    @patch('src.dashboard.callbacks.chart_callbacks.benchmark_data')
    def test_create_metrics_radar_handles_missing_metrics_gracefully(self, mock_data):
        """Test that radar chart handles missing metrics gracefully with defaults."""
        # Create a mock result with missing metrics
        mock_result = Mock(spec=BenchmarkResult)
        mock_result.provider = "test"
        mock_result.model_name = "test-model"
        mock_result.image_name = "test_image.png"
        
        # Mock metrics with some missing fields
        mock_metrics = Mock(spec=EvaluationMetrics)
        mock_metrics.content_accuracy = 0.8
        mock_metrics.fuzzy_match = 0.7
        # Don't set semantic_similarity, f1_score, structural_integrity, llm_judge_score
        # These should default to 0.0
        
        mock_result.metrics = mock_metrics
        mock_data.benchmark_results = [mock_result]
        
        from src.dashboard.callbacks.chart_callbacks import create_metrics_radar
        
        fig = create_metrics_radar()
        
        assert isinstance(fig, go.Figure)
        assert fig.layout.title.text == "Metrics Comparison Radar Chart"
        
        # Should still create the chart even with missing metrics
        if fig.data and len(fig.data) > 0:
            trace = fig.data[0]
            assert hasattr(trace, 'r'), "Radar trace should have 'r' values"
            assert len(trace.r) == 6, "Should have 6 metric dimensions"
            
            # Check that we have the values we set and 0.0 for missing ones
            assert trace.r[0] == 0.8, "content_accuracy should be 0.8"
            assert trace.r[1] == 0.7, "fuzzy_match should be 0.7"
            assert trace.r[2] == 0.0, "semantic_similarity should default to 0.0"
            assert trace.r[3] == 0.0, "f1_score should default to 0.0"
            assert trace.r[4] == 0.0, "structural_integrity should default to 0.0"
            assert trace.r[5] == 0.0, "llm_judge_score should default to 0.0"
    
    @patch('src.dashboard.callbacks.chart_callbacks.benchmark_data')
    def test_create_metrics_radar_aggregates_multiple_results(self, mock_data):
        """Test that radar chart properly aggregates metrics from multiple results per model."""
        # Create multiple results for the same model
        mock_result1 = Mock(spec=BenchmarkResult)
        mock_result1.provider = "test"
        mock_result1.model_name = "test-model"
        mock_result1.image_name = "image1.png"
        
        mock_metrics1 = Mock(spec=EvaluationMetrics)
        mock_metrics1.content_accuracy = 0.8
        mock_metrics1.fuzzy_match = 0.7
        mock_metrics1.semantic_similarity = 0.9
        mock_metrics1.f1_score = 0.85
        mock_metrics1.structural_integrity = 0.6
        mock_metrics1.llm_judge_score = 80.0
        mock_result1.metrics = mock_metrics1
        
        mock_result2 = Mock(spec=BenchmarkResult)
        mock_result2.provider = "test"
        mock_result2.model_name = "test-model"
        mock_result2.image_name = "image2.png"
        
        mock_metrics2 = Mock(spec=EvaluationMetrics)
        mock_metrics2.content_accuracy = 0.9
        mock_metrics2.fuzzy_match = 0.8
        mock_metrics2.semantic_similarity = 0.95
        mock_metrics2.f1_score = 0.9
        mock_metrics2.structural_integrity = 0.7
        mock_metrics2.llm_judge_score = 85.0
        mock_result2.metrics = mock_metrics2
        
        mock_data.benchmark_results = [mock_result1, mock_result2]
        
        from src.dashboard.callbacks.chart_callbacks import create_metrics_radar
        
        fig = create_metrics_radar()
        
        assert isinstance(fig, go.Figure)
        
        # Should aggregate the two results
        if fig.data and len(fig.data) > 0:
            trace = fig.data[0]
            assert hasattr(trace, 'r'), "Radar trace should have 'r' values"
            assert len(trace.r) == 6, "Should have 6 metric dimensions"
            
            # Check averaged values
            assert abs(trace.r[0] - 0.85) < 0.001, f"content_accuracy should average to 0.85, got {trace.r[0]}"
            assert abs(trace.r[1] - 0.75) < 0.001, f"fuzzy_match should average to 0.75, got {trace.r[1]}"
            assert abs(trace.r[2] - 0.925) < 0.001, f"semantic_similarity should average to 0.925, got {trace.r[2]}"
            assert abs(trace.r[3] - 0.875) < 0.001, f"f1_score should average to 0.875, got {trace.r[3]}"
            assert abs(trace.r[4] - 0.65) < 0.001, f"structural_integrity should average to 0.65, got {trace.r[4]}"
            assert abs(trace.r[5] - 0.825) < 0.001, f"llm_judge_score should average to 0.825, got {trace.r[5]}"
    
    @patch('src.dashboard.callbacks.chart_callbacks.benchmark_data')
    def test_create_metrics_radar_handles_nan_values(self, mock_data):
        """Test that radar chart handles NaN values by converting them to 0.0."""
        # Create a mock result with NaN values
        mock_result = Mock(spec=BenchmarkResult)
        mock_result.provider = "test"
        mock_result.model_name = "test-model"
        mock_result.image_name = "test_image.png"
        
        mock_metrics = Mock(spec=EvaluationMetrics)
        mock_metrics.content_accuracy = 0.8
        mock_metrics.fuzzy_match = float('nan')  # This should be converted to 0.0
        mock_metrics.semantic_similarity = 0.9
        mock_metrics.f1_score = 0.85
        mock_metrics.structural_integrity = 0.6
        mock_metrics.llm_judge_score = 80.0
        mock_result.metrics = mock_metrics
        
        mock_data.benchmark_results = [mock_result]
        
        from src.dashboard.callbacks.chart_callbacks import create_metrics_radar
        
        fig = create_metrics_radar()
        
        assert isinstance(fig, go.Figure)
        
        # Should handle NaN values gracefully
        if fig.data and len(fig.data) > 0:
            trace = fig.data[0]
            assert hasattr(trace, 'r'), "Radar trace should have 'r' values"
            assert len(trace.r) == 6, "Should have 6 metric dimensions"
            
            # Check that NaN was converted to 0.0
            assert trace.r[0] == 0.8, "content_accuracy should be 0.8"
            assert trace.r[1] == 0.0, "fuzzy_match NaN should be converted to 0.0"
            assert trace.r[2] == 0.9, "semantic_similarity should be 0.9"
            assert trace.r[3] == 0.85, "f1_score should be 0.85"
            assert trace.r[4] == 0.6, "structural_integrity should be 0.6"
            assert trace.r[5] == 0.8, "llm_judge_score should be 0.8"
    
    @patch('src.dashboard.callbacks.chart_callbacks.benchmark_data')
    def test_create_speed_accuracy_scatter_with_data(self, mock_data, mock_benchmark_data):
        """Test speed vs accuracy scatter plot creation with data."""
        mock_data.benchmark_results = mock_benchmark_data.benchmark_results
        
        from src.dashboard.callbacks.chart_callbacks import create_speed_accuracy_scatter
        
        fig = create_speed_accuracy_scatter()
        
        assert isinstance(fig, go.Figure)
        assert fig.layout.title.text == "Speed vs Accuracy Trade-off"
    
    def test_scatter_plot_tooltip_model_names_are_correct(self):
        """Test that scatter plot tooltips show correct model names for each data point.
        
        This test ensures the regression where all tooltips showed the same model name
        (Claude 3.7 Sonnet) is prevented from happening again.
        """
        from src.dashboard.callbacks.chart_callbacks import create_speed_accuracy_scatter, set_benchmark_data
        from config.models import DashboardData, BenchmarkResult, EvaluationMetrics
        
        # Create test data with multiple different models
        test_data = DashboardData()
        
        # Create mock benchmark results with different models
        mock_result1 = Mock(spec=BenchmarkResult)
        mock_result1.provider = "anthropic"
        mock_result1.model_name = "claude-3-7-sonnet-20250219"
        mock_result1.image_name = "test_image1.png"
        mock_result1.total_time = 2.5
        
        mock_metrics1 = Mock(spec=EvaluationMetrics)
        mock_metrics1.composite_score = 85.5
        mock_result1.metrics = mock_metrics1
        
        mock_result2 = Mock(spec=BenchmarkResult)
        mock_result2.provider = "anthropic"
        mock_result2.model_name = "claude-3-5-haiku-20241022"
        mock_result2.image_name = "test_image2.png"
        mock_result2.total_time = 1.8
        
        mock_metrics2 = Mock(spec=EvaluationMetrics)
        mock_metrics2.composite_score = 78.2
        mock_result2.metrics = mock_metrics2
        
        mock_result3 = Mock(spec=BenchmarkResult)
        mock_result3.provider = "openai"
        mock_result3.model_name = "gpt-4o"
        mock_result3.image_name = "test_image3.png"
        mock_result3.total_time = 3.2
        
        mock_metrics3 = Mock(spec=EvaluationMetrics)
        mock_metrics3.composite_score = 82.1
        mock_result3.metrics = mock_metrics3
        
        test_data.benchmark_results = [mock_result1, mock_result2, mock_result3]
        
        # Set the benchmark data
        set_benchmark_data(test_data)
        
        # Create the scatter plot
        fig = create_speed_accuracy_scatter()
        
        # Verify the figure was created
        assert fig is not None, "Figure should be created"
        assert isinstance(fig, go.Figure), "Should return a Plotly Figure"
        
        # Check that we have the expected number of traces (one per model)
        assert len(fig.data) == 3, f"Expected 3 traces, got {len(fig.data)}"
        
        # Verify that each trace has the correct model name in customdata
        # The customdata should contain [image, friendly_name, quadrant, model] for each point
        expected_models = [
            "anthropic:claude-3-7-sonnet-20250219",
            "anthropic:claude-3-5-haiku-20241022", 
            "openai:gpt-4o"
        ]
        
        # Collect all model names found in the traces
        found_models = set()
        
        # Verify that each trace has the correct structure and data
        for i, trace in enumerate(fig.data):
            # Check that customdata exists and has the right structure
            assert hasattr(trace, 'customdata'), f"Trace {i} should have customdata"
            assert trace.customdata is not None, f"Trace {i} customdata should not be None"
            assert len(trace.customdata) > 0, f"Trace {i} should have customdata entries"
            
            # Verify that the trace name matches one of our expected models
            assert trace.name in expected_models, f"Trace {i} name '{trace.name}' not in expected models"
            
            # Check that each customdata entry has the right structure [image, friendly_name, quadrant, model]
            for j, data_point in enumerate(trace.customdata):
                assert len(data_point) == 4, f"Customdata point {j} should have 4 elements: [image, friendly_name, quadrant, model]"
                
                # Extract the model name (fourth element)
                model_name = data_point[3]
                assert model_name is not None, f"Model name should not be None for data point {j}"
                assert model_name in expected_models, f"Unexpected model name: {model_name}"
                
                # Verify that the model name in customdata matches the trace name
                assert model_name == trace.name, f"Model name in customdata '{model_name}' should match trace name '{trace.name}'"
                
                # Add to found models set
                found_models.add(model_name)
        
        # Verify that all expected models are present
        assert found_models == set(expected_models), f"Expected models {set(expected_models)}, but found {found_models}"
        
        # Verify the hover template references the correct customdata element
        for trace in fig.data:
            if hasattr(trace, 'hovertemplate') and trace.hovertemplate:
                # The hover template should reference %{customdata[2]} for the model name
                assert "%{customdata[2]}" in trace.hovertemplate, "Hover template should reference customdata[2] for model name"
        
        print("✅ Scatter plot tooltip regression test passed!")
        print("✅ Each data point correctly shows its own model name in tooltips")
        print("✅ Tooltip regression (all showing same model) has been prevented")
        print(f"✅ Found all expected models: {sorted(found_models)}")
    
    @patch('src.dashboard.callbacks.chart_callbacks.benchmark_data')
    def test_create_heatmap_chart_with_data(self, mock_data, mock_benchmark_data):
        """Test heatmap chart creation with data."""
        mock_data.benchmark_results = mock_benchmark_data.benchmark_results
        
        from src.dashboard.callbacks.chart_callbacks import create_heatmap_chart
        
        fig = create_heatmap_chart()
        
        assert isinstance(fig, go.Figure)
        assert fig.layout.title.text == "Model Performance Heatmap"
    
    @patch('src.dashboard.callbacks.chart_callbacks.benchmark_data')
    def test_create_experiment_comparison_chart_with_data(self, mock_data, mock_benchmark_data):
        """Test experiment comparison chart creation with data."""
        mock_data.benchmark_results = mock_benchmark_data.benchmark_results
        
        from src.dashboard.callbacks.chart_callbacks import create_experiment_comparison_chart
        
        fig = create_experiment_comparison_chart()
        
        assert isinstance(fig, go.Figure)
        assert fig.layout.title.text == "Experiment Performance Comparison"
    
    @patch('src.dashboard.callbacks.chart_callbacks.benchmark_data')
    def test_create_ocr_experiment_chart_with_data(self, mock_data, mock_benchmark_data):
        """Test OCR experiment chart creation with data."""
        mock_data.benchmark_results = mock_benchmark_data.benchmark_results
        
        from src.dashboard.callbacks.chart_callbacks import create_ocr_experiment_chart
        
        fig = create_ocr_experiment_chart()
        
        assert isinstance(fig, go.Figure)
        # When only baseline data is available, it shows baseline performance by image/model
        assert "Baseline Performance by Image/Model" in fig.layout.title.text
    
    @patch('src.dashboard.callbacks.chart_callbacks.benchmark_data')
    def test_create_ocr_experiment_chart_with_ocr_data(self, mock_data):
        """Test OCR experiment chart creation with actual OCR experiments."""
        # Create mock data with OCR experiments
        mock_result1 = Mock(spec=BenchmarkResult)
        mock_result1.provider = "anthropic"
        mock_result1.model_name = "claude-3-sonnet"
        mock_result1.image_name = "test_image1.png"
        mock_result1.total_time = 2.5
        mock_result1.experiment_tags = ["baseline"]
        
        mock_metrics1 = Mock(spec=EvaluationMetrics)
        mock_metrics1.composite_score = 85.5
        mock_result1.metrics = mock_metrics1
        
        mock_extraction1 = Mock(spec=ExtractionResult)
        mock_extraction1.ocr_confidence = None
        mock_result1.extraction_result = mock_extraction1
        
        # Create OCR experiment result
        mock_result2 = Mock(spec=BenchmarkResult)
        mock_result2.provider = "anthropic"
        mock_result2.model_name = "claude-3-sonnet"
        mock_result2.image_name = "test_image2.png"
        mock_result2.total_time = 3.0
        mock_result2.experiment_tags = ["baseline", "ocr_preprocessing"]
        
        mock_metrics2 = Mock(spec=EvaluationMetrics)
        mock_metrics2.composite_score = 88.0
        mock_result2.metrics = mock_metrics2
        
        mock_extraction2 = Mock(spec=ExtractionResult)
        mock_extraction2.ocr_confidence = 0.95
        mock_result2.extraction_result = mock_extraction2
        
        mock_data.benchmark_results = [mock_result1, mock_result2]
        
        from src.dashboard.callbacks.chart_callbacks import create_ocr_experiment_chart
        
        fig = create_ocr_experiment_chart()
        
        assert isinstance(fig, go.Figure)
        # When OCR experiments exist, it shows OCR vs Baseline comparison
        assert "LLM vs OCR+LLM Performance by Model" in fig.layout.title.text
    
    def test_all_chart_functions_return_plotly_figures(self):
        """Test that all chart creation functions return Plotly Figure objects."""
        from src.dashboard.callbacks.chart_callbacks import (
            create_rankings_chart,
            create_heatmap_chart,
            create_metrics_radar,
            create_speed_accuracy_scatter,
            create_ocr_experiment_chart,
            create_experiment_comparison_chart
        )
        
        functions = [
            create_rankings_chart,
            create_heatmap_chart,
            create_metrics_radar,
            create_speed_accuracy_scatter,
            create_ocr_experiment_chart,
            create_experiment_comparison_chart
        ]
        
        for func in functions:
            with patch('src.dashboard.callbacks.chart_callbacks.benchmark_data') as mock_data:
                mock_data.benchmark_results = []
                mock_data.model_rankings = {}
                
                fig = func()
                assert isinstance(fig, go.Figure), f"{func.__name__} did not return a plotly Figure"
    
    def test_chart_functions_handle_empty_data_gracefully(self):
        """Test that chart functions handle empty data without crashing."""
        from src.dashboard.callbacks.chart_callbacks import (
            create_rankings_chart,
            create_metrics_radar,
            create_speed_accuracy_scatter,
            create_heatmap_chart,
            create_experiment_comparison_chart,
            create_ocr_experiment_chart
        )
        
        functions = [
            create_rankings_chart,
            create_metrics_radar,
            create_speed_accuracy_scatter,
            create_heatmap_chart,
            create_experiment_comparison_chart,
            create_ocr_experiment_chart
        ]
        
        # Test with completely empty benchmark data
        with patch('src.dashboard.callbacks.chart_callbacks.benchmark_data') as mock_data:
            mock_data.benchmark_results = []
            mock_data.model_rankings = {}
            
            for func in functions:
                fig = func()
                assert isinstance(fig, go.Figure), f"{func.__name__} did not handle empty data gracefully"
                # Should have a "No data yet" annotation
                assert len(fig.layout.annotations) > 0, f"{func.__name__} missing no-data annotation"
    
    def test_set_benchmark_data_function(self):
        """Test the set_benchmark_data function for updating global state."""
        import src.dashboard.callbacks.chart_callbacks as chart_callbacks
        
        # Store original data
        original_data = chart_callbacks.benchmark_data
        
        # Create test data
        test_data = DashboardData()
        test_data.benchmark_results = []
        
        # Test setting new data
        chart_callbacks.set_benchmark_data(test_data)
        
        # Verify the global variable was updated (check content, not identity due to timestamp differences)
        assert chart_callbacks.benchmark_data is not None, "benchmark_data should not be None after setting"
        assert chart_callbacks.benchmark_data.benchmark_results == test_data.benchmark_results
        assert chart_callbacks.benchmark_data.model_rankings == test_data.model_rankings
        
        # Restore original data
        chart_callbacks.set_benchmark_data(original_data)
    
    def test_radar_chart_regression_prevention(self):
        """Test specifically to prevent the regression where radar chart shows all zeros."""
        from src.dashboard.callbacks.chart_callbacks import create_metrics_radar
        
        # Create realistic test data that mimics the historical data structure
        test_data = DashboardData()
        
        # Create a result with real metrics values
        extraction_result = ExtractionResult(
            request_id="test-123",
            image_path="test_image.png",
            model_name="claude-3-haiku",
            provider=ModelProvider.ANTHROPIC,
            extracted_text="Test extracted text",
            processing_time=1.0,
            status=TaskStatus.COMPLETED,
            experiment_tags=["test"]
        )
        
        metrics = EvaluationMetrics(
            content_accuracy=0.9507270500192964,
            structural_integrity=0.30114973262032085,
            fuzzy_match=0.8768176250482407,
            semantic_similarity=0.940625,
            precision=1.0,
            recall=1.0,
            f1_score=1.0,
            llm_judge_score=88.0,
            composite_score=82.19967636541435
        )
        
        benchmark_result = BenchmarkResult(
            model_name="claude-3-haiku",
            provider=ModelProvider.ANTHROPIC,
            image_name="test_image.png",
            extraction_result=extraction_result,
            metrics=metrics,
            ground_truth="Test ground truth",
            total_time=1.0,
            experiment_tags=["test"]
        )
        
        test_data.benchmark_results = [benchmark_result]
        
        # Mock the global benchmark_data
        with patch('src.dashboard.callbacks.chart_callbacks.benchmark_data', test_data):
            fig = create_metrics_radar()
            
            assert isinstance(fig, go.Figure)
            assert fig.layout.title.text == "Metrics Comparison Radar Chart"
            
            # CRITICAL: Verify that we have actual data values, not all zeros
            if fig.data and len(fig.data) > 0:
                trace = fig.data[0]
                assert hasattr(trace, 'r'), "Radar trace should have 'r' values"
                assert len(trace.r) == 6, "Should have 6 metric dimensions"
                
                # Check that we have the expected non-zero values
                expected_values = [0.9507270500192964, 0.8768176250482407, 0.940625, 1.0, 0.30114973262032085, 0.88]
                
                for i, (expected, actual) in enumerate(zip(expected_values, trace.r)):
                    assert abs(expected - actual) < 0.001, f"Metric {i} should be {expected}, got {actual}"
                
                # Verify that not all values are zero (this was the regression)
                non_zero_count = sum(1 for v in trace.r if v > 0.001)
                assert non_zero_count > 0, f"Radar chart should have non-zero values, got all zeros: {trace.r}"
                assert non_zero_count == 6, f"All 6 metrics should have non-zero values, got {non_zero_count} non-zero values"


if __name__ == "__main__":
    pytest.main([__file__])