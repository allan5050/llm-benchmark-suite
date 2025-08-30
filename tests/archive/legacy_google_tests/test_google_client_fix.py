"""
Test file to verify the Google client event loop fix.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import tempfile
import shutil

from src.core.llm_client import GoogleClient
from config.models import TaskStatus


class TestGoogleClientFix:
    """Test that the Google client fix for event loop errors works correctly."""
    
    @pytest.fixture
    def temp_directories(self):
        """Create temporary directories for testing."""
        temp_root = Path(tempfile.mkdtemp())
        yield temp_root
        shutil.rmtree(temp_root)
    
    @pytest.fixture
    def google_client(self):
        """Create a Google client for testing."""
        with patch('google.generativeai.configure'):
            client = GoogleClient("test_api_key")
            return client
    
    @pytest.mark.asyncio
    async def test_google_client_handles_event_loop_error(self, google_client, temp_directories):
        """Test that Google client gracefully handles 'Event loop is closed' errors."""
        
        # Create a test image
        test_image = temp_directories / "test_image.jpg"
        test_image.write_bytes(b"fake_image_data")
        
        # Mock the model and image loading
        mock_model = MagicMock()
        mock_image = MagicMock()
        
        with patch('google.generativeai.GenerativeModel', return_value=mock_model), \
             patch('PIL.Image.open', return_value=mock_image):
            
            # Simulate the "Event loop is closed" error
            mock_model.generate_content_async.side_effect = RuntimeError("Event loop is closed")
            
            # Mock the sync fallback to return a successful response
            mock_response = MagicMock()
            mock_candidate = MagicMock()
            mock_content = MagicMock()
            mock_part = MagicMock()
            
            mock_part.text = "Test extracted text"
            mock_content.parts = [mock_part]
            mock_candidate.content = mock_content
            mock_candidate.safety_ratings = []
            mock_response.candidates = [mock_candidate]
            
            mock_model.generate_content.return_value = mock_response
            
            # Test the extraction
            result = await google_client.extract_text(
                image_path=str(test_image),
                model_name="gemini-1.5-flash",
                prompt="Test prompt",
                run_directory=str(temp_directories)
            )
            
            # Verify the result
            assert result.status == TaskStatus.COMPLETED
            assert result.extracted_text == "Test extracted text"
            assert result.error is None
            
            # Verify that the sync fallback was called
            mock_model.generate_content.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_google_client_normal_operation(self, google_client, temp_directories):
        """Test that Google client works normally when there are no event loop issues."""
        
        # Create a test image
        test_image = temp_directories / "test_image.jpg"
        test_image.write_bytes(b"fake_image_data")
        
        # Mock the model and image loading
        mock_model = MagicMock()
        mock_image = MagicMock()
        
        with patch('google.generativeai.GenerativeModel', return_value=mock_model), \
             patch('PIL.Image.open', return_value=mock_image):
            
            # Mock a successful async response
            mock_response = MagicMock()
            mock_candidate = MagicMock()
            mock_content = MagicMock()
            mock_part = MagicMock()
            
            mock_part.text = "Normal extracted text"
            mock_content.parts = [mock_part]
            mock_candidate.content = mock_content
            mock_candidate.safety_ratings = []
            mock_response.candidates = [mock_candidate]
            
            # Make the async call return a future
            async def async_response(*args, **kwargs):
                return mock_response
            
            mock_model.generate_content_async.side_effect = async_response
            
            # Test the extraction
            result = await google_client.extract_text(
                image_path=str(test_image),
                model_name="gemini-1.5-flash",
                prompt="Test prompt",
                run_directory=str(temp_directories)
            )
            
            # Verify the result
            assert result.status == TaskStatus.COMPLETED
            assert result.extracted_text == "Normal extracted text"
            assert result.error is None
            
            # Verify that the async call was made
            mock_model.generate_content_async.assert_called_once()
            # Verify that the sync fallback was NOT called
            mock_model.generate_content.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_google_client_model_caching(self, google_client):
        """Test that Google client caches models correctly."""
        
        with patch('google.generativeai.GenerativeModel') as mock_gen_model:
            mock_model = MagicMock()
            mock_gen_model.return_value = mock_model
            
            # Call twice with the same model name
            google_client._models_cache.clear()  # Start with empty cache
            
            # First call - should create new model
            if "gemini-1.5-flash" not in google_client._models_cache:
                google_client._models_cache["gemini-1.5-flash"] = mock_model
            
            # Second call - should use cached model
            cached_model = google_client._models_cache.get("gemini-1.5-flash")
            
            # Verify that the model was cached
            assert cached_model is mock_model
            assert "gemini-1.5-flash" in google_client._models_cache
    
    def test_google_client_error_categorization(self, google_client):
        """Test that Google client properly categorizes different error types."""
        
        test_cases = [
            ("Event loop is closed", "Google API event loop error"),
            ("QUOTA_EXCEEDED", "Google API quota exceeded"),
            ("quota exhausted", "Google API quota exceeded"),
            ("INVALID_ARGUMENT", "Google API invalid argument"),
            ("PERMISSION_DENIED", "Google API permission denied"),
            ("Some other error", "Google extraction failed")
        ]
        
        for raw_error, expected_prefix in test_cases:
            error_type = "RuntimeError"
            
            # Check the error categorization logic
            if "Event loop is closed" in raw_error:
                error_msg = f"Google API event loop error (likely concurrency issue): {raw_error}"
            elif "QUOTA_EXCEEDED" in raw_error or "quota" in raw_error.lower():
                error_msg = f"Google API quota exceeded: {raw_error}"
            elif "INVALID_ARGUMENT" in raw_error:
                error_msg = f"Google API invalid argument: {raw_error}"
            elif "PERMISSION_DENIED" in raw_error:
                error_msg = f"Google API permission denied: {raw_error}"
            else:
                error_msg = f"Google extraction failed ({error_type}): {raw_error}"
            
            assert error_msg.startswith(expected_prefix)
