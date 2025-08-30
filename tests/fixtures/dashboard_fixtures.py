"""Test fixtures for dashboard testing."""

import pytest
from unittest.mock import Mock
from pathlib import Path

from config.models import DashboardData, BenchmarkResult, ExtractionResult, EvaluationMetrics


@pytest.fixture
def mock_benchmark_data():
    """Create mock benchmark data with realistic test data."""
    data = DashboardData()
    
    # Add model rankings
    data.model_rankings = {
        "anthropic:claude-3-7-sonnet-20250219": 85.5,
        "anthropic:claude-3-5-haiku-20241022": 78.2,


        "google:gemini-2.5-pro": 79.1
    }
    
    # Create realistic benchmark results
    results = []
    
    # Result 1: Anthropic Claude Sonnet
    result1 = Mock(spec=BenchmarkResult)
    result1.provider = "anthropic"
    result1.model_name = "claude-3-7-sonnet-20250219"
    result1.image_name = "test_image1.png"
    result1.total_time = 2.5
    result1.experiment_tags = ["baseline"]
    
    metrics1 = Mock(spec=EvaluationMetrics)
    metrics1.composite_score = 85.5
    metrics1.fuzzy_match = 0.92
    metrics1.semantic_similarity = 0.88
    metrics1.f1_score = 0.90
    metrics1.llm_judge_score = 88
    metrics1.content_accuracy = 0.89
    metrics1.structural_integrity = 0.85
    result1.metrics = metrics1
    
    extraction1 = Mock(spec=ExtractionResult)
    extraction1.ocr_confidence = 0.95
    extraction1.text = "Sample extracted text from image 1"
    result1.extraction_result = extraction1
    
    results.append(result1)
    

    
    # Result 3: OCR Experiment
    result3 = Mock(spec=BenchmarkResult)
    result3.provider = "anthropic"
    result3.model_name = "claude-3-7-sonnet-20250219"
    result3.image_name = "test_image1.png"
    result3.total_time = 3.2
    result3.experiment_tags = ["baseline", "ocr_preprocessing"]
    
    metrics3 = Mock(spec=EvaluationMetrics)
    metrics3.composite_score = 87.2
    metrics3.fuzzy_match = 0.94
    metrics3.semantic_similarity = 0.91
    metrics3.f1_score = 0.93
    metrics3.llm_judge_score = 90
    metrics3.content_accuracy = 0.92
    metrics3.structural_integrity = 0.88
    result3.metrics = metrics3
    
    extraction3 = Mock(spec=ExtractionResult)
    extraction3.ocr_confidence = 0.97
    extraction3.text = "Enhanced extracted text with OCR preprocessing"
    result3.extraction_result = extraction3
    
    results.append(result3)
    
    data.benchmark_results = results
    return data


@pytest.fixture
def empty_benchmark_data():
    """Create empty benchmark data for testing edge cases."""
    data = DashboardData()
    data.benchmark_results = []
    data.model_rankings = {}
    return data


@pytest.fixture
def mock_orchestrator():
    """Create a mock orchestrator for testing."""
    orchestrator = Mock()
    orchestrator.run_batch_benchmark.return_value = []
    return orchestrator


@pytest.fixture
def sample_image_paths():
    """Provide sample image paths for testing."""
    return [
        "test_images/sample1.png",
        "test_images/sample2.jpg", 
        "test_images/sample3.pdf"
    ]


@pytest.fixture
def mock_settings():
    """Create mock settings for testing."""
    settings = Mock()
    settings.get_available_models.return_value = {
        "anthropic": ["claude-3-7-sonnet-20250219", "claude-3-5-haiku-20241022"],
        "openai": ["gpt-4o"],
        "google": ["gemini-2.5-pro", "gemini-2.5-flash"]
    }
    
    # Mock images directory
    mock_images_dir = Mock()
    mock_images_dir.glob.return_value = [
        Path("test_images/sample1.png"),
        Path("test_images/sample2.jpg")
    ]
    settings.data.images_dir = mock_images_dir
    
    return settings


@pytest.fixture
def dashboard_test_data():
    """Complete test data setup for dashboard testing."""
    return {
        'models': [
            {"provider": "anthropic", "name": "claude-3-7-sonnet-20250219"},
            {"provider": "openai", "name": "gpt-4o"}
        ],
        'images': [
            "test_images/sample1.png",
            "test_images/sample2.jpg"
        ],
        'experiment_tags': ["baseline", "ocr_preprocessing"],
        'expected_results': 4  # 2 models * 2 images = 4 results
    }