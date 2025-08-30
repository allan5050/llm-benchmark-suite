"""
Test file to verify the fix for the 'str' object has no attribute 'value' error.
"""

import pytest
from unittest.mock import Mock, patch
from pathlib import Path
import tempfile
import shutil

from src.core.extractor import ExtractionOrchestrator
from src.utils.safe_get import safe_get_provider_value
from config.models import ModelProvider, TaskStatus


class TestExtractorFix:
    """Test that the extractor fix for provider.value errors works correctly."""
    
    def test_safe_get_provider_value_with_enum(self):
        """Test that safe_get_provider_value works with enum providers."""
        provider = ModelProvider.GOOGLE
        result = safe_get_provider_value(provider)
        assert result == "google"
    
    def test_safe_get_provider_value_with_string(self):
        """Test that safe_get_provider_value works with string providers."""
        provider = "google"
        result = safe_get_provider_value(provider)
        assert result == "google"
    
    def test_safe_get_provider_value_with_none(self):
        """Test that safe_get_provider_value works with None providers."""
        provider = None
        result = safe_get_provider_value(provider)
        assert result == "unknown"
    
    def test_safe_get_provider_value_with_other_object(self):
        """Test that safe_get_provider_value works with other object types."""
        provider = Mock()
        provider.value = "mock_provider"
        result = safe_get_provider_value(provider)
        assert result == "mock_provider"
    
    def test_extractor_can_be_imported(self):
        """Test that the extractor can be imported without errors after our fix."""
        # This should not raise any import errors
        from src.core.extractor import ExtractionOrchestrator
        assert ExtractionOrchestrator is not None
    
    def test_log_filename_generation_with_fix(self):
        """Test that log filename generation works with the fix."""
        # Test with enum provider
        provider = ModelProvider.GOOGLE
        model_name = "gemini-1.5-flash"
        image_name = "test_image"
        timestamp = 1234567890
        
        # This should work without the .value error
        filename = f"{safe_get_provider_value(provider)}_{model_name}__{image_name}__{timestamp}.json"
        assert filename == "google_gemini-1.5-flash__test_image__1234567890.json"
    
    def test_task_name_generation_with_fix(self):
        """Test that task name generation works with the fix."""
        # Test with enum provider
        provider = ModelProvider.GOOGLE
        model_name = "gemini-1.5-flash"
        image_path = "test_image.jpg"
        
        # This should work without the .value error
        task_name = f"{safe_get_provider_value(provider)}:{model_name} + {Path(image_path).name}"
        assert task_name == "google:gemini-1.5-flash + test_image.jpg"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
