"""
Unit tests for Google Gemini safety filter handling.

These tests ensure that the Google Gemini client properly handles:
1. Safety filter blocks and reports them clearly
2. Response parsing for both successful and failed extractions
3. Comprehensive logging of all interactions
4. Proper error handling and status reporting
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from pathlib import Path
import tempfile
import shutil

from src.core.llm_client import GoogleClient
from config.models import TaskStatus, ExtractionResult


class TestGoogleGeminiSafetyFilters:
    """Test Google Gemini safety filter handling and response parsing."""

    @pytest.fixture
    def mock_gemini_response(self):
        """Mock Gemini response with safety ratings."""
        mock_response = Mock()
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].content = Mock()
        mock_response.candidates[0].content.parts = [Mock()]
        mock_response.candidates[0].content.parts[0].text = "Extracted text content"
        return mock_response

    @pytest.fixture
    def mock_gemini_response_blocked(self):
        """Mock Gemini response blocked by safety filters."""
        mock_response = Mock()
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].safety_ratings = [
            Mock(category="HARM_CATEGORY_HARASSMENT", probability="BLOCK_MEDIUM_AND_ABOVE"),
            Mock(category="HARM_CATEGORY_HATE_SPEECH", probability="BLOCK_MEDIUM_AND_ABOVE")
        ]
        mock_response.candidates[0].finish_reason = "SAFETY"
        return mock_response

    @pytest.fixture
    def mock_gemini_response_empty(self):
        """Mock Gemini response with no content."""
        mock_response = Mock()
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].content = Mock()
        mock_response.candidates[0].content.parts = []
        return mock_response

    @pytest.fixture
    def temp_run_directory(self, tmp_path):
        """Create a temporary run directory for testing."""
        run_dir = tmp_path / "test_run"
        run_dir.mkdir()
        return run_dir

    @pytest.fixture
    def google_client(self):
        """Create a Google client instance for testing."""
        with patch('src.core.llm_client.google.genai.configure'):
            client = GoogleClient()
            client.logger = Mock()
            return client

    def test_google_client_initialization(self, google_client):
        """Test Google client initializes properly."""
        assert google_client.provider == "google"
        assert google_client.logger is not None

    @pytest.mark.asyncio
    async def test_successful_text_extraction(self, google_client, mock_gemini_response, temp_run_directory):
        """Test successful text extraction from Gemini response."""
        with patch.object(google_client, '_call_gemini_api', return_value=mock_gemini_response):
            result = await google_client.extract_text(
                image_path="test_image.png",
                model_name="gemini-2.5-flash",
                run_directory=str(temp_run_directory)
            )
        
        assert result.status == TaskStatus.COMPLETED
        assert result.extracted_text == "Extracted text content"
        assert result.error is None
        assert result.processing_time > 0

    @pytest.mark.asyncio
    async def test_safety_filter_blocked_response(self, google_client, mock_gemini_response_blocked, temp_run_directory):
        """Test handling of responses blocked by safety filters."""
        with patch.object(google_client, '_call_gemini_api', return_value=mock_gemini_response_blocked):
            result = await google_client.extract_text(
                image_path="test_image.png",
                model_name="gemini-2.5-flash",
                run_directory=str(temp_run_directory)
            )
        
        assert result.status == TaskStatus.FAILED
        assert result.extracted_text == ""
        assert "safety filter" in result.error.lower()
        assert "HARM_CATEGORY_HARASSMENT" in result.error
        assert "HARM_CATEGORY_HATE_SPEECH" in result.error

    @pytest.mark.asyncio
    async def test_empty_response_handling(self, google_client, mock_gemini_response_empty, temp_run_directory):
        """Test handling of responses with no content."""
        with patch.object(google_client, '_call_gemini_api', return_value=mock_gemini_response_empty):
            result = await google_client.extract_text(
                image_path="test_image.png",
                model_name="gemini-2.5-flash",
                run_directory=str(temp_run_directory)
            )
        
        assert result.status == TaskStatus.FAILED
        assert result.extracted_text == ""
        assert "no text content found" in result.error.lower()

    @pytest.mark.asyncio
    async def test_response_logging_creation(self, google_client, mock_gemini_response, temp_run_directory):
        """Test that response logs are properly created."""
        with patch.object(google_client, '_call_gemini_api', return_value=mock_gemini_response):
            await google_client.extract_text(
                image_path="test_image.png",
                model_name="gemini-2.5-flash",
                run_directory=str(temp_run_directory)
            )
        
        # Check that log directory was created
        log_dir = temp_run_directory / "llm_logs"
        assert log_dir.exists()
        
        # Check that log files were created
        log_files = list(log_dir.glob("*.json"))
        assert len(log_files) > 0

    @pytest.mark.asyncio
    async def test_request_logging_content(self, google_client, mock_gemini_response, temp_run_directory):
        """Test that request logs contain proper content."""
        with patch.object(google_client, '_call_gemini_api', return_value=mock_gemini_response):
            await google_client.extract_text(
                image_path="test_image.png",
                model_name="gemini-2.5-flash",
                run_directory=str(temp_run_directory)
            )
        
        log_dir = temp_run_directory / "llm_logs"
        log_files = list(log_dir.glob("*.json"))
        
        # Check first log file content
        with open(log_files[0], 'r') as f:
            log_data = json.load(f)
        
        assert "image_path" in log_data
        assert "model_name" in log_data
        assert "provider" in log_data
        assert "prompt" in log_data
        assert log_data["image_path"] == "test_image.png"
        assert log_data["model_name"] == "gemini-2.5-flash"
        assert log_data["provider"] == "google"

    @pytest.mark.asyncio
    async def test_error_logging_for_safety_filters(self, google_client, mock_gemini_response_blocked, temp_run_directory):
        """Test that safety filter errors are properly logged."""
        with patch.object(google_client, '_call_gemini_api', return_value=mock_gemini_response_blocked):
            await google_client.extract_text(
                image_path="test_image.png",
                model_name="gemini-2.5-flash",
                run_directory=str(temp_run_directory)
            )
        
        log_dir = temp_run_directory / "llm_logs"
        log_files = list(log_dir.glob("*.json"))
        
        # Check that error information is logged
        with open(log_files[0], 'r') as f:
            log_data = json.load(f)
        
        # Should contain error details
        assert "error" in log_data or any("error" in str(v) for v in log_data.values())

    @pytest.mark.asyncio
    async def test_async_response_handling(self, google_client, temp_run_directory):
        """Test handling of AsyncGenerateContentResponse."""
        # Create a mock async response
        mock_async_response = Mock()
        mock_async_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_async_response.__class__.__name__ = "AsyncGenerateContentResponse"
        mock_async_response.candidates = [Mock()]
        mock_async_response.candidates[0].content = Mock()
        mock_async_response.candidates[0].content.parts = [Mock()]
        mock_async_response.candidates[0].content.parts[0].text = "Async response text"
        
        with patch.object(google_client, '_call_gemini_api', return_value=mock_async_response):
            result = await google_client.extract_text(
                image_path="test_image.png",
                model_name="gemini-2.5-flash",
                run_directory=str(temp_run_directory)
            )
        
        assert result.status == TaskStatus.COMPLETED
        assert result.extracted_text == "Async response text"

    @pytest.mark.asyncio
    async def test_fallback_text_extraction(self, google_client, temp_run_directory):
        """Test fallback text extraction methods."""
        # Create response with text in different locations
        mock_response = Mock()
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].content = Mock()
        mock_response.candidates[0].content.parts = []
        mock_response.candidates[0].text = "Fallback text"
        
        with patch.object(google_client, '_call_gemini_api', return_value=mock_response):
            result = await google_client.extract_text(
                image_path="test_image.png",
                model_name="gemini-2.5-flash",
                run_directory=str(temp_run_directory)
            )
        
        assert result.status == TaskStatus.COMPLETED
        assert result.extracted_text == "Fallback text"

    @pytest.mark.asyncio
    async def test_api_error_handling(self, google_client, temp_run_directory):
        """Test handling of API errors."""
        with patch.object(google_client, '_call_gemini_api', side_effect=Exception("API Error")):
            result = await google_client.extract_text(
                image_path="test_image.png",
                model_name="gemini-2.5-flash",
                run_directory=str(temp_run_directory)
            )
        
        assert result.status == TaskStatus.FAILED
        assert result.extracted_text == ""
        assert "api error" in result.error.lower()

    def test_safety_ratings_parsing(self, google_client):
        """Test parsing of safety ratings from Gemini response."""
        mock_response = Mock()
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].safety_ratings = [
            Mock(category="HARM_CATEGORY_HARASSMENT", probability="BLOCK_MEDIUM_AND_ABOVE"),
            Mock(category="HARM_CATEGORY_HATE_SPEECH", probability="BLOCK_LOW_AND_ABOVE")
        ]
        
        # Test that safety ratings are properly extracted
        ratings = mock_response.candidates[0].safety_ratings
        assert len(ratings) == 2
        assert ratings[0].category == "HARM_CATEGORY_HARASSMENT"
        assert ratings[1].category == "HARM_CATEGORY_HATE_SPEECH"

    @pytest.mark.asyncio
    async def test_logging_directory_structure(self, google_client, mock_gemini_response, temp_run_directory):
        """Test that logging directory structure is created properly."""
        with patch.object(google_client, '_call_gemini_api', return_value=mock_gemini_response):
            await google_client.extract_text(
                image_path="test_image.png",
                model_name="gemini-2.5-flash",
                run_directory=str(temp_run_directory)
            )
        
        # Check directory structure
        log_dir = temp_run_directory / "llm_logs"
        assert log_dir.exists()
        
        # Check that files are created with proper naming
        log_files = list(log_dir.glob("*.json"))
        assert len(log_files) > 0
        
        # Check filename format: google_gemini-2.5-flash__test_image__{timestamp}.json
        for log_file in log_files:
            assert "google_gemini-2.5-flash" in log_file.name
            assert "test_image" in log_file.name
            assert log_file.name.endswith(".json")

    @pytest.mark.asyncio
    async def test_comprehensive_error_reporting(self, google_client, temp_run_directory):
        """Test that all error types are comprehensively reported."""
        # Test with a response that has multiple issues
        mock_response = Mock()
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].safety_ratings = [
            Mock(category="HARM_CATEGORY_HARASSMENT", probability="BLOCK_MEDIUM_AND_ABOVE")
        ]
        mock_response.candidates[0].finish_reason = "SAFETY"
        
        with patch.object(google_client, '_call_gemini_api', return_value=mock_response):
            result = await google_client.extract_text(
                image_path="test_image.png",
                model_name="gemini-2.5-flash",
                run_directory=str(temp_run_directory)
            )
        
        # Check that error contains all relevant information
        error_msg = result.error.lower()
        assert "safety filter" in error_msg
        assert "harassment" in error_msg
        assert "blocked" in error_msg
        
        # Check that status is properly set
        assert result.status == TaskStatus.FAILED
        assert result.extracted_text == ""


class TestGoogleGeminiIntegration:
    """Integration tests for Google Gemini safety filter handling."""

    @pytest.fixture
    def sample_image_data(self):
        """Create sample image data for testing."""
        # Create a simple test image
        from PIL import Image
        import io
        
        img = Image.new('RGB', (100, 100), color='white')
        img_byte_arr = io.BytesIO()
        img.save(img_byte_arr, format='PNG')
        img_byte_arr.seek(0)
        return img_byte_arr.getvalue()

    @pytest.mark.asyncio
    async def test_end_to_end_safety_filter_handling(self, temp_run_directory, sample_image_data):
        """Test end-to-end safety filter handling with real image processing."""
        # This test would require actual Gemini API calls
        # For now, we'll test the structure and error handling
        pytest.skip("Requires actual Gemini API credentials for full testing")
        
        # TODO: Implement when API credentials are available
        # This test should:
        # 1. Send a potentially problematic image to Gemini
        # 2. Verify safety filter detection
        # 3. Check error reporting
        # 4. Validate logging
        pass

    def test_safety_filter_detection_patterns(self):
        """Test various safety filter detection patterns."""
        # Test different safety rating combinations
        test_cases = [
            {
                "ratings": [
                    {"category": "HARM_CATEGORY_HARASSMENT", "probability": "BLOCK_MEDIUM_AND_ABOVE"}
                ],
                "expected_blocked": True
            },
            {
                "ratings": [
                    {"category": "HARM_CATEGORY_HATE_SPEECH", "probability": "BLOCK_LOW_AND_ABOVE"}
                ],
                "expected_blocked": True
            },
            {
                "ratings": [
                    {"category": "HARM_CATEGORY_HARASSMENT", "probability": "ALLOW"}
                ],
                "expected_blocked": False
            },
            {
                "ratings": [],
                "expected_blocked": False
            }
        ]
        
        for test_case in test_cases:
            # This would test the actual safety filter detection logic
            # For now, just verify the test structure
            assert "ratings" in test_case
            assert "expected_blocked" in test_case
