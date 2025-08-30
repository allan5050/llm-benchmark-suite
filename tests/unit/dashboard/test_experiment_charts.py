"""Test experiment comparison and OCR experiment charts."""

import pytest
from unittest.mock import Mock, patch
from pathlib import Path

from src.dashboard.callbacks.chart_callbacks import (
    create_experiment_comparison_chart,
    create_ocr_experiment_chart,
    set_benchmark_data
)
from config.models import DashboardData, BenchmarkResult, ExtractionResult, EvaluationMetrics


@pytest.fixture
def mock_benchmark_data():
    """Create mock benchmark data for testing."""
    data = DashboardData()
    
    # Create mock benchmark results with different experiment configurations
    results = []
    
    # Result 1: Baseline experiment
    result1 = Mock(spec=BenchmarkResult)
    result1.provider = "anthropic"
    result1.model_name = "claude-3-5-haiku-20241022"
    result1.image_name = "bank_account.png"
    result1.total_time = 33.16
    result1.experiment_tags = ["baseline"]  # Only base tag
    
    metrics1 = Mock(spec=EvaluationMetrics)
    metrics1.composite_score = 88.23
    result1.metrics = metrics1
    
    extraction1 = Mock(spec=ExtractionResult)
    extraction1.ocr_confidence = None
    result1.extraction_result = extraction1
    
    results.append(result1)
    
    # Result 2: Another baseline experiment
    result2 = Mock(spec=BenchmarkResult)
    result2.provider = "anthropic"
    result2.model_name = "claude-3-5-haiku-20241022"
    result2.image_name = "virkatodistus.png"
    result2.total_time = 28.14
    result2.experiment_tags = ["baseline"]  # Only base tag
    
    metrics2 = Mock(spec=EvaluationMetrics)
    metrics2.composite_score = 89.76
    result2.metrics = metrics2
    
    extraction2 = Mock(spec=ExtractionResult)
    extraction2.ocr_confidence = None
    result2.extraction_result = extraction2
    
    results.append(result2)
    
    data.benchmark_results = results
    return data


@pytest.fixture
def mock_ocr_benchmark_data():
    """Create mock benchmark data with OCR experiments."""
    data = DashboardData()
    
    # Create mock benchmark results with OCR experiments
    results = []
    
    # Result 1: Baseline experiment
    result1 = Mock(spec=BenchmarkResult)
    result1.provider = "anthropic"
    result1.model_name = "claude-3-5-haiku-20241022"
    result1.image_name = "bank_account.png"
    result1.total_time = 33.16
    result1.experiment_tags = ["baseline"]
    
    metrics1 = Mock(spec=EvaluationMetrics)
    metrics1.composite_score = 88.23
    result1.metrics = metrics1
    
    extraction1 = Mock(spec=ExtractionResult)
    extraction1.ocr_confidence = None
    result1.extraction_result = extraction1
    
    results.append(result1)
    
    # Result 2: OCR experiment (different image to ensure proper differentiation)
    result2 = Mock(spec=BenchmarkResult)
    result2.provider = "anthropic"
    result2.model_name = "claude-3-5-haiku-20241022"
    result2.image_name = "virkatodistus.png"  # Different image
    result2.total_time = 35.20
    result2.experiment_tags = ["baseline", "ocr_preprocessing"]
    
    metrics2 = Mock(spec=EvaluationMetrics)
    metrics2.composite_score = 92.45
    result2.metrics = metrics2
    
    extraction2 = Mock(spec=ExtractionResult)
    extraction2.ocr_confidence = 0.95
    result2.extraction_result = extraction2
    
    results.append(result2)
    
    data.benchmark_results = results
    return data


class TestExperimentComparisonChart:
    """Test experiment comparison chart functionality."""
    
    def test_experiment_comparison_chart_with_baseline_only(self, mock_benchmark_data):
        """Test experiment comparison chart when only baseline experiments exist."""
        set_benchmark_data(mock_benchmark_data)
        
        fig = create_experiment_comparison_chart()
        
        # Should create a figure with data
        assert fig is not None
        assert len(fig.data) > 0
        
        # With our new logic, baseline experiments get grouped by model
        experiment_names = [trace.name for trace in fig.data]
        # Should show one group: "LLM Only (anthropic:claude-3-5-haiku-20241022)"
        assert len(experiment_names) == 1  # One model group
        assert "LLM Only" in experiment_names[0]
        
        # Check that annotations are added for LLM-only experiments
        annotations = [ann for ann in fig.layout.annotations if "standard LLM processing" in ann.text]
        assert len(annotations) == 1
    
    def test_experiment_comparison_chart_with_ocr_experiments(self, mock_ocr_benchmark_data):
        """Test experiment comparison chart when OCR experiments exist."""
        set_benchmark_data(mock_ocr_benchmark_data)
        
        fig = create_experiment_comparison_chart()
        
        # Should create a figure with data
        assert fig is not None
        assert len(fig.data) > 0
        
        # Should show different experiment types
        experiment_names = [trace.name for trace in fig.data]
        # When OCR experiments exist, they should be grouped by experiment tags, not by image+model
        assert len(experiment_names) >= 1  # At least one experiment group
        
        # Should not have baseline-only annotation
        annotations = [ann for ann in fig.layout.annotations if "baseline runs" in ann.text]
        assert len(annotations) == 0


class TestOCRExperimentChart:
    """Test OCR experiment chart functionality."""
    
    def test_ocr_experiment_chart_with_baseline_only(self, mock_benchmark_data):
        """Test OCR experiment chart when only baseline experiments exist."""
        set_benchmark_data(mock_benchmark_data)
        
        fig = create_ocr_experiment_chart()
        
        # Should create a figure with data
        assert fig is not None
        assert len(fig.data) > 0
        
        # Should show baseline performance by image/model
        assert "Baseline Performance by Image/Model" in fig.layout.title.text
        
        # Should have helpful instruction annotation
        annotations = [ann for ann in fig.layout.annotations if "Enable OCR Preprocessing" in ann.text]
        assert len(annotations) == 1
    
    def test_ocr_experiment_chart_with_ocr_experiments(self, mock_ocr_benchmark_data):
        """Test OCR experiment chart when OCR experiments exist."""
        set_benchmark_data(mock_ocr_benchmark_data)
        
        fig = create_ocr_experiment_chart()
        
        # Should create a figure with data
        assert fig is not None
        assert len(fig.data) > 0
        
        # Should show LLM vs OCR+LLM comparison by model
        assert "LLM vs OCR+LLM Performance by Model" in fig.layout.title.text
        
        # Should have both baseline and OCR data with new naming
        trace_names = [trace.name for trace in fig.data]
        assert "LLM Only" in trace_names
        assert "OCR + LLM" in trace_names


class TestChartDataProcessing:
    """Test chart data processing logic."""
    
    def test_experiment_key_generation(self, mock_benchmark_data):
        """Test that experiment keys are generated correctly."""
        set_benchmark_data(mock_benchmark_data)
        
        # Test that different image/model combinations get different keys
        experiment_keys = set()
        for result in mock_benchmark_data.benchmark_results:
            base_tag = result.experiment_tags[0] if result.experiment_tags else "baseline"
            experiment_key = f"{base_tag}_{result.image_name}_{result.model_name}"
            experiment_keys.add(experiment_key)
        
        # Should have 2 different experiment keys
        assert len(experiment_keys) == 2
        
        # Check specific keys
        expected_keys = {
            "baseline_bank_account.png_claude-3-5-haiku-20241022",
            "baseline_virkatodistus.png_claude-3-5-haiku-20241022"
        }
        assert experiment_keys == expected_keys


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
