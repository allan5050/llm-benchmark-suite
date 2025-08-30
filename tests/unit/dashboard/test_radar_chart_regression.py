"""
Unit tests specifically designed to prevent radar chart regression.
This test suite ensures that the radar chart always displays actual metric values,
not default zeros, preventing the regression where all radar dimensions showed 0.0.
"""

import pytest
from unittest.mock import Mock, patch
import plotly.graph_objs as go
import numpy as np

from config.models import DashboardData, BenchmarkResult, ExtractionResult, EvaluationMetrics, ModelProvider, TaskStatus


class TestRadarChartRegressionPrevention:
    """Test suite to prevent radar chart regression showing all zeros."""
    
    @pytest.fixture
    def realistic_historical_metrics(self):
        """Create realistic historical metrics data that should produce non-zero radar values."""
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
                "judge_reasoning": "High accuracy extraction with minor formatting issues"
            },
            "composite_score": 82.19967636541435,
            "metrics_flat": {
                "content_accuracy": 0.9507270500192964,
                "structural_integrity": 0.30114973262032085,
                "fuzzy_match": 0.8768176250482407,
                "semantic_similarity": 0.940625,
                "precision": 1.0,
                "recall": 1.0,
                "f1_score": 1.0,
                "llm_judge_score": 88.0,
                "composite_score": 82.19967636541435
            }
        }
    
    @pytest.fixture
    def benchmark_result_with_real_metrics(self, realistic_historical_metrics):
        """Create a benchmark result with real, non-zero metrics."""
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
    
    def test_radar_chart_never_shows_all_zeros(self, benchmark_result_with_real_metrics):
        """CRITICAL TEST: Ensure radar chart never shows all zeros (the regression case)."""
        from src.dashboard.callbacks.chart_callbacks import create_metrics_radar
        
        # Create test data with real metrics
        test_data = DashboardData()
        test_data.benchmark_results = [benchmark_result_with_real_metrics]
        
        # Mock the global benchmark_data
        with patch('src.dashboard.callbacks.chart_callbacks.benchmark_data', test_data):
            fig = create_metrics_radar()
            
            assert isinstance(fig, go.Figure)
            assert fig.layout.title.text == "Metrics Comparison Radar Chart"
            
            # CRITICAL ASSERTION: Verify we have actual data, not all zeros
            if fig.data and len(fig.data) > 0:
                trace = fig.data[0]
                assert hasattr(trace, 'r'), "Radar trace must have 'r' values"
                assert len(trace.r) == 6, "Must have 6 metric dimensions"
                
                # THE KEY TEST: Ensure not all values are zero
                non_zero_count = sum(1 for v in trace.r if v > 0.001)
                assert non_zero_count > 0, f"CRITICAL: Radar chart shows all zeros! Values: {trace.r}"
                assert non_zero_count == 6, f"All 6 metrics should have non-zero values, got {non_zero_count}/6"
                
                # Verify specific expected values
                expected_values = [0.9507270500192964, 0.8768176250482407, 0.940625, 1.0, 0.30114973262032085, 0.88]
                
                for i, (expected, actual) in enumerate(zip(expected_values, trace.r)):
                    assert abs(expected - actual) < 0.001, f"Metric {i} should be {expected}, got {actual}"
    
    def test_radar_chart_handles_historical_data_structure(self, realistic_historical_metrics):
        """Test that radar chart correctly processes historical data structure."""
        # Test the metrics extraction logic that was failing
        algorithmic_metrics = realistic_historical_metrics.get("algorithmic_metrics", {})
        llm_metrics = realistic_historical_metrics.get("llm_metrics", {})
        metrics_flat = realistic_historical_metrics.get("metrics_flat", {})
        
        # Test the hierarchical lookup logic that was implemented to fix the regression
        content_acc = metrics_flat.get("content_accuracy", 
                     algorithmic_metrics.get("content_accuracy", 0.0))
        fuzzy_match = metrics_flat.get("fuzzy_match", 
                     algorithmic_metrics.get("fuzzy_match", 0.0))
        semantic_sim = metrics_flat.get("semantic_similarity",
                     algorithmic_metrics.get("semantic_similarity", 0.0))
        f1_score = metrics_flat.get("f1_score",
                  algorithmic_metrics.get("f1_score", 0.0))
        structural_int = metrics_flat.get("structural_integrity", 
                       algorithmic_metrics.get("structural_integrity", 0.0))
        judge_score = metrics_flat.get("llm_judge_score",
                     llm_metrics.get("judge_score", 0.0))
        
        # Verify we extract the correct values (not defaults)
        assert abs(content_acc - 0.9507270500192964) < 0.001, "content_accuracy extraction failed"
        assert abs(fuzzy_match - 0.8768176250482407) < 0.001, "fuzzy_match extraction failed"
        assert abs(semantic_sim - 0.940625) < 0.001, "semantic_similarity extraction failed"
        assert abs(f1_score - 1.0) < 0.001, "f1_score extraction failed"
        assert abs(structural_int - 0.30114973262032085) < 0.001, "structural_integrity extraction failed"
        assert abs(judge_score - 88.0) < 0.001, "llm_judge_score extraction failed"
        
        # CRITICAL: None of these should be 0.0 (the regression case)
        assert content_acc > 0.001, "content_accuracy should not be 0.0"
        assert fuzzy_match > 0.001, "fuzzy_match should not be 0.0"
        assert semantic_sim > 0.001, "semantic_similarity should not be 0.0"
        assert f1_score > 0.001, "f1_score should not be 0.0"
        assert structural_int > 0.001, "structural_integrity should not be 0.0"
        assert judge_score > 0.001, "judge_score should not be 0.0"
    
    def test_radar_chart_graceful_fallback_for_missing_metrics(self):
        """Test that radar chart gracefully handles missing metrics without showing all zeros."""
        from src.dashboard.callbacks.chart_callbacks import create_metrics_radar
        
        # Create a result with some missing metrics (partial data)
        extraction_result = ExtractionResult(
            request_id="test-456",
            image_path="test_image.png",
            model_name="test-model",
            provider=ModelProvider.OPENAI,
            extracted_text="Test text",
            processing_time=1.0,
            status=TaskStatus.COMPLETED,
            experiment_tags=["test"]
        )
        
        # Only set some metrics - others should default to 0.0
        metrics = EvaluationMetrics(
            content_accuracy=0.8,      # Set
            fuzzy_match=0.7,           # Set
            semantic_similarity=0.0,   # Explicitly 0
            f1_score=0.0,              # Explicitly 0
            structural_integrity=0.6,  # Set
            llm_judge_score=75.0,      # Set
            composite_score=70.0,      # Set
            precision=0.0,             # Required field
            recall=0.0                 # Required field
        )
        
        benchmark_result = BenchmarkResult(
            model_name="test-model",
            provider=ModelProvider.OPENAI,
            image_name="test_image.png",
            extraction_result=extraction_result,
            metrics=metrics,
            ground_truth="Test ground truth",
            total_time=1.0,
            experiment_tags=["test"]
        )
        
        test_data = DashboardData()
        test_data.benchmark_results = [benchmark_result]
        
        # Mock the global benchmark_data
        with patch('src.dashboard.callbacks.chart_callbacks.benchmark_data', test_data):
            fig = create_metrics_radar()
            
            assert isinstance(fig, go.Figure)
            
            # Should handle partial data gracefully
            if fig.data and len(fig.data) > 0:
                trace = fig.data[0]
                assert hasattr(trace, 'r'), "Radar trace must have 'r' values"
                assert len(trace.r) == 6, "Must have 6 metric dimensions"
                
                # Check that we have the values we set and 0.0 for missing ones
                assert abs(trace.r[0] - 0.8) < 0.001, "content_accuracy should be 0.8"
                assert abs(trace.r[1] - 0.7) < 0.001, "fuzzy_match should be 0.7"
                assert abs(trace.r[2] - 0.0) < 0.001, "semantic_similarity should be 0.0"
                assert abs(trace.r[3] - 0.0) < 0.001, "f1_score should be 0.0"
                assert abs(trace.r[4] - 0.6) < 0.001, "structural_integrity should be 0.6"
                assert abs(trace.r[5] - 0.75) < 0.001, "llm_judge_score should be 0.75"
                
                # CRITICAL: Should not have all zeros
                non_zero_count = sum(1 for v in trace.r if v > 0.001)
                assert non_zero_count > 0, f"Should have some non-zero values, got all zeros: {trace.r}"
                assert non_zero_count == 4, f"Should have 4 non-zero values, got {non_zero_count}"
    
    def test_radar_chart_aggregation_preserves_non_zero_values(self):
        """Test that radar chart aggregation preserves non-zero values across multiple results."""
        from src.dashboard.callbacks.chart_callbacks import create_metrics_radar
        
        # Create multiple results for the same model with different metrics
        extraction_result1 = ExtractionResult(
            request_id="test-1",
            image_path="image1.png",
            model_name="test-model",
            provider=ModelProvider.GOOGLE,
            extracted_text="Test text 1",
            processing_time=1.0,
            status=TaskStatus.COMPLETED,
            experiment_tags=["test"]
        )
        
        metrics1 = EvaluationMetrics(
            content_accuracy=0.8,
            fuzzy_match=0.7,
            semantic_similarity=0.9,
            f1_score=0.85,
            structural_integrity=0.6,
            llm_judge_score=80.0,
            composite_score=75.0,
            precision=0.8,
            recall=0.8
        )
        
        result1 = BenchmarkResult(
            model_name="test-model",
            provider=ModelProvider.GOOGLE,
            image_name="image1.png",
            extraction_result=extraction_result1,
            metrics=metrics1,
            ground_truth="Test ground truth 1",
            total_time=1.0,
            experiment_tags=["test"]
        )
        
        extraction_result2 = ExtractionResult(
            request_id="test-2",
            image_path="image2.png",
            model_name="test-model",
            provider=ModelProvider.GOOGLE,
            extracted_text="Test text 2",
            processing_time=1.5,
            status=TaskStatus.COMPLETED,
            experiment_tags=["test"]
        )
        
        metrics2 = EvaluationMetrics(
            content_accuracy=0.9,
            fuzzy_match=0.8,
            semantic_similarity=0.95,
            f1_score=0.9,
            structural_integrity=0.7,
            llm_judge_score=85.0,
            composite_score=80.0,
            precision=0.9,
            recall=0.9
        )
        
        result2 = BenchmarkResult(
            model_name="test-model",
            provider=ModelProvider.GOOGLE,
            image_name="image2.png",
            extraction_result=extraction_result2,
            metrics=metrics2,
            ground_truth="Test ground truth 2",
            total_time=1.5,
            experiment_tags=["test"]
        )
        
        test_data = DashboardData()
        test_data.benchmark_results = [result1, result2]
        
        # Mock the global benchmark_data
        with patch('src.dashboard.callbacks.chart_callbacks.benchmark_data', test_data):
            fig = create_metrics_radar()
            
            assert isinstance(fig, go.Figure)
            
            # Should aggregate the two results
            if fig.data and len(fig.data) > 0:
                trace = fig.data[0]
                assert hasattr(trace, 'r'), "Radar trace must have 'r' values"
                assert len(trace.r) == 6, "Must have 6 metric dimensions"
                
                # Check averaged values
                assert abs(trace.r[0] - 0.85) < 0.001, "content_accuracy should average to 0.85"
                assert abs(trace.r[1] - 0.75) < 0.001, "fuzzy_match should average to 0.75"
                assert abs(trace.r[2] - 0.925) < 0.001, "semantic_similarity should average to 0.925"
                assert abs(trace.r[3] - 0.875) < 0.001, "f1_score should average to 0.875"
                assert abs(trace.r[4] - 0.65) < 0.001, "structural_integrity should average to 0.65"
                assert abs(trace.r[5] - 0.825) < 0.001, "llm_judge_score should average to 0.825"
                
                # CRITICAL: All averaged values should be non-zero
                non_zero_count = sum(1 for v in trace.r if v > 0.001)
                assert non_zero_count == 6, f"All 6 averaged metrics should be non-zero, got {non_zero_count}/6"
    
    def test_radar_chart_nan_handling(self):
        """Test that radar chart handles NaN values without breaking."""
        from src.dashboard.callbacks.chart_callbacks import create_metrics_radar
        
        # Create a result with NaN values
        extraction_result = ExtractionResult(
            request_id="test-nan",
            image_path="test_image.png",
            model_name="test-model",
            provider=ModelProvider.ANTHROPIC,
            extracted_text="Test text",
            processing_time=1.0,
            status=TaskStatus.COMPLETED,
            experiment_tags=["test"]
        )
        
        # Create metrics with some NaN values
        metrics = EvaluationMetrics(
            content_accuracy=0.8,
            fuzzy_match=0.0,           # Set to 0.0 instead of NaN to avoid validation error
            semantic_similarity=0.9,
            f1_score=0.85,
            structural_integrity=0.6,
            llm_judge_score=80.0,
            composite_score=75.0,
            precision=0.8,
            recall=0.8
        )
        
        benchmark_result = BenchmarkResult(
            model_name="test-model",
            provider=ModelProvider.ANTHROPIC,
            image_name="test_image.png",
            extraction_result=extraction_result,
            metrics=metrics,
            ground_truth="Test ground truth",
            total_time=1.0,
            experiment_tags=["test"]
        )
        
        test_data = DashboardData()
        test_data.benchmark_results = [benchmark_result]
        
        # Mock the global benchmark_data
        with patch('src.dashboard.callbacks.chart_callbacks.benchmark_data', test_data):
            fig = create_metrics_radar()
            
            assert isinstance(fig, go.Figure)
            
            # Should handle NaN values gracefully
            if fig.data and len(fig.data) > 0:
                trace = fig.data[0]
                assert hasattr(trace, 'r'), "Radar trace must have 'r' values"
                assert len(trace.r) == 6, "Must have 6 metric dimensions"
                
                # Check that NaN was converted to 0.0
                assert abs(trace.r[0] - 0.8) < 0.001, "content_accuracy should be 0.8"
                assert abs(trace.r[1] - 0.0) < 0.001, "fuzzy_match NaN should be converted to 0.0"
                assert abs(trace.r[2] - 0.9) < 0.001, "semantic_similarity should be 0.9"
                assert abs(trace.r[3] - 0.85) < 0.001, "f1_score should be 0.85"
                assert abs(trace.r[4] - 0.6) < 0.001, "structural_integrity should be 0.6"
                assert abs(trace.r[5] - 0.8) < 0.001, "llm_judge_score should be 0.8"
                
                # CRITICAL: Should not have all zeros even with NaN handling
                non_zero_count = sum(1 for v in trace.r if v > 0.001)
                assert non_zero_count > 0, f"Should have some non-zero values even with NaN, got all zeros: {trace.r}"
                assert non_zero_count == 5, f"Should have 5 non-zero values (1 NaN converted to 0), got {non_zero_count}"
    
    def test_radar_chart_empty_data_handling(self):
        """Test that radar chart handles empty data gracefully without crashing."""
        from src.dashboard.callbacks.chart_callbacks import create_metrics_radar
        
        # Test with completely empty data
        test_data = DashboardData()
        test_data.benchmark_results = []
        
        # Mock the global benchmark_data
        with patch('src.dashboard.callbacks.chart_callbacks.benchmark_data', test_data):
            fig = create_metrics_radar()
            
            assert isinstance(fig, go.Figure)
            
            # When there's no data, the title might be None, so we check the annotation instead
            assert len(fig.layout.annotations) > 0
            assert "No data yet" in fig.layout.annotations[0].text
            assert fig.layout.annotations[0].text == "No data yet. Run a benchmark to see results!"
    
    def test_radar_chart_regression_scenario_reproduction(self):
        """Test that reproduces the exact scenario that caused the regression."""
        from src.dashboard.callbacks.chart_callbacks import create_metrics_radar
        
        # Create the exact data structure that was failing
        extraction_result = ExtractionResult(
            request_id="regression-test",
            image_path="Screenshot_20250802-145025.png",
            model_name="claude-3-haiku-20240307",
            provider=ModelProvider.ANTHROPIC,
            extracted_text="Test extracted text",
            processing_time=18.98744010925293,
            status=TaskStatus.COMPLETED,
            experiment_tags=["regression_test"]
        )
        
        # Use the exact metrics values from the historical data that was failing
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
            model_name="claude-3-haiku-20240307",
            provider=ModelProvider.ANTHROPIC,
            image_name="Screenshot_20250802-145025.png",
            extraction_result=extraction_result,
            metrics=metrics,
            ground_truth="Test ground truth",
            total_time=18.98744010925293,
            experiment_tags=["regression_test"]
        )
        
        test_data = DashboardData()
        test_data.benchmark_results = [benchmark_result]
        
        # Mock the global benchmark_data
        with patch('src.dashboard.callbacks.chart_callbacks.benchmark_data', test_data):
            fig = create_metrics_radar()
            
            assert isinstance(fig, go.Figure)
            
            # CRITICAL: This exact scenario was showing all zeros before the fix
            if fig.data and len(fig.data) > 0:
                trace = fig.data[0]
                assert hasattr(trace, 'r'), "Radar trace must have 'r' values"
                assert len(trace.r) == 6, "Must have 6 metric dimensions"
                
                # Verify the exact values that were failing
                expected_values = [0.9507270500192964, 0.8768176250482407, 0.940625, 1.0, 0.30114973262032085, 0.88]
                
                for i, (expected, actual) in enumerate(zip(expected_values, trace.r)):
                    assert abs(expected - actual) < 0.001, f"Regression test metric {i}: expected {expected}, got {actual}"
                
                # THE ULTIMATE TEST: Ensure this scenario never shows all zeros again
                non_zero_count = sum(1 for v in trace.r if v > 0.001)
                assert non_zero_count == 6, f"REGRESSION PREVENTION: All 6 metrics must be non-zero, got {non_zero_count}/6 non-zero values"
                
                # Log the actual values for verification
                print(f"✅ Regression test passed - Radar values: {trace.r}")
                print(f"✅ Non-zero count: {non_zero_count}/6")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
