"""
Pytest configuration and fixtures for the LLM Optimizer test suite.
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import MagicMock

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent / "src"))


@pytest.fixture
def mock_dashboard_data():
    """Mock dashboard data for testing."""
    mock_data = MagicMock()
    
    # Mock available models
    mock_data.get_available_models.return_value = [
        {"label": "Claude-3.7-Sonnet", "value": "anthropic:claude-3-7-sonnet-20250219"},
        {"label": "Claude-3.5-Haiku", "value": "anthropic:claude-3-5-haiku-20241022"},
        {"label": "GPT-5", "value": "openai:gpt-5-2025-08-07"},
        {"label": "Gemini-2.5-Pro", "value": "google:gemini-2.5-pro"}
    ]
    
    # Mock available images
    mock_data.get_available_images.return_value = [
        {"label": "Test Image 1", "value": "data/images/test1.jpg"},
        {"label": "Test Image 2", "value": "data/images/test2.jpg"},
        {"label": "Test Image 3", "value": "data/images/test3.jpg"}
    ]
    
    return mock_data


@pytest.fixture
def sample_benchmark_results():
    """Sample benchmark results for testing."""
    from config.models import BenchmarkResult
    
    return [
        BenchmarkResult(
            model_provider="anthropic",
            model_name="claude-3-7-sonnet-20250219",
            image_path="data/images/test1.jpg",
            composite_score=85.0,
            processing_time=2.5,
            experiment_tags=["baseline"]
        ),
        BenchmarkResult(
            model_provider="anthropic",
            model_name="claude-3-7-sonnet-20250219",
            image_path="data/images/test1.jpg",
            composite_score=88.0,
            processing_time=3.0,
            experiment_tags=["ocr_preprocessing"]
        ),
        BenchmarkResult(
            model_provider="openai",
            model_name="gpt-5-2025-08-07",
            image_path="data/images/test1.jpg",
            composite_score=82.0,
            processing_time=1.8,
            experiment_tags=["baseline"]
        ),
        BenchmarkResult(
            model_provider="openai",
            model_name="gpt-5-2025-08-07",
            image_path="data/images/test1.jpg",
            composite_score=86.0,
            processing_time=2.2,
            experiment_tags=["ocr_preprocessing"]
        )
    ]


@pytest.fixture
def temp_test_dir(tmp_path):
    """Temporary directory for test files."""
    return tmp_path


@pytest.fixture
def sample_image_path(temp_test_dir):
    """Create a sample image for testing."""
    from PIL import Image
    
    image_path = temp_test_dir / "test_image.png"
    test_image = Image.new('RGB', (100, 100), color='white')
    test_image.save(image_path)
    
    return image_path


@pytest.fixture(autouse=True)
def setup_test_environment():
    """Set up test environment before each test."""
    # This runs automatically before each test
    pass


@pytest.fixture(autouse=True)
def teardown_test_environment():
    """Clean up test environment after each test."""
    yield
    # This runs automatically after each test
    pass
