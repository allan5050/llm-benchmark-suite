"""
Integration tests for Google Gemini safety filter handling in the extraction pipeline.

These tests ensure that:
1. The extraction orchestrator properly handles Gemini safety filter failures
2. Logging is comprehensive and properly structured
3. Error handling propagates correctly through the system
4. The system can recover from safety filter blocks
"""

import pytest
import asyncio
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, AsyncMock
import tempfile
import shutil

from src.core.extractor import ExtractionOrchestrator
from src.core.llm_client import GoogleClient
from config.models import ModelProvider, TaskStatus


class TestGeminiSafetyFilterIntegration:
    """Integration tests for Gemini safety filter handling."""

    @pytest.fixture
    def temp_run_directory(self, tmp_path):
        """Create a temporary run directory for testing."""
        run_dir = tmp_path / "test_gemini_integration"
        run_dir.mkdir()
        return run_dir

    @pytest.fixture
    def mock_extraction_orchestrator(self):
        """Create a mock extraction orchestrator."""
        orchestrator = ExtractionOrchestrator()
        orchestrator.logger = Mock()
        return orchestrator

    @pytest.fixture
    def sample_image_path(self, tmp_path):
        """Create a sample image path for testing."""
        return str(tmp_path / "test_image.png")

    @pytest.fixture
    def mock_gemini_client(self):
        """Create a mock Google Gemini client."""
        client = Mock(spec=GoogleClient)
        client.provider = "google"
        client.logger = Mock()
        return client

    @pytest.mark.asyncio
    async def test_extraction_with_safety_filter_block(self, mock_extraction_orchestrator, 
                                                     mock_gemini_client, temp_run_directory, 
                                                     sample_image_path):
        """Test extraction when Gemini blocks content due to safety filters."""
        
        # Mock the Gemini client to return a safety filter blocked response
        mock_result = Mock()
        mock_result.status = TaskStatus.FAILED
        mock_result.extracted_text = ""
        mock_result.error = "Content blocked by safety filters: HARM_CATEGORY_HARASSMENT (BLOCK_MEDIUM_AND_ABOVE)"
        mock_result.processing_time = 2.5
        mock_result.request_id = "test_request_123"
        
        mock_gemini_client.extract_text = AsyncMock(return_value=mock_result)
        
        # Patch the orchestrator to use our mock client
        with patch.object(mock_extraction_orchestrator, 'client', mock_gemini_client):
            result = await mock_extraction_orchestrator.extract_with_model(
                image_path=sample_image_path,
                model_name="gemini-2.5-flash",
                provider=ModelProvider.GOOGLE,
                run_directory=str(temp_run_directory)
            )
        
        # Verify the result
        assert result.status == TaskStatus.FAILED
        assert result.extracted_text == ""
        assert "safety filter" in result.error.lower()
        assert "HARM_CATEGORY_HARASSMENT" in result.error
        
        # Verify that the Gemini client was called
        mock_gemini_client.extract_text.assert_called_once()
        call_args = mock_gemini_client.extract_text.call_args
        assert call_args[1]['image_path'] == sample_image_path
        assert call_args[1]['model_name'] == "gemini-2.5-flash"
        assert call_args[1]['run_directory'] == str(temp_run_directory)

    @pytest.mark.asyncio
    async def test_extraction_logging_structure(self, mock_extraction_orchestrator, 
                                              mock_gemini_client, temp_run_directory, 
                                              sample_image_path):
        """Test that extraction creates proper logging structure."""
        
        # Mock successful extraction
        mock_result = Mock()
        mock_result.status = TaskStatus.COMPLETED
        mock_result.extracted_text = "Successfully extracted text"
        mock_result.error = None
        mock_result.processing_time = 1.8
        mock_result.request_id = "test_request_456"
        
        mock_gemini_client.extract_text = AsyncMock(return_value=mock_result)
        
        # Patch the orchestrator to use our mock client
        with patch.object(mock_extraction_orchestrator, 'client', mock_gemini_client):
            await mock_extraction_orchestrator.extract_with_model(
                image_path=sample_image_path,
                model_name="gemini-2.5-flash",
                provider=ModelProvider.GOOGLE,
                run_directory=str(temp_run_directory)
            )
        
        # Check that logging directories were created
        log_dir = temp_run_directory / "llm_logs"
        assert log_dir.exists()
        
        # Check that log files were created
        log_files = list(log_dir.glob("*.json"))
        assert len(log_files) > 0
        
        # Verify log file naming convention
        for log_file in log_files:
            assert "google_gemini-2.5-flash" in log_file.name
            assert "test_image" in log_file.name
            assert log_file.name.endswith(".json")

    @pytest.mark.asyncio
    async def test_extraction_logging_content(self, mock_extraction_orchestrator, 
                                            mock_gemini_client, temp_run_directory, 
                                            sample_image_path):
        """Test that extraction logs contain proper content."""
        
        # Mock successful extraction
        mock_result = Mock()
        mock_result.status = TaskStatus.COMPLETED
        mock_result.extracted_text = "Successfully extracted text"
        mock_result.error = None
        mock_result.processing_time = 1.8
        mock_result.request_id = "test_request_789"
        
        mock_gemini_client.extract_text = AsyncMock(return_value=mock_result)
        
        # Patch the orchestrator to use our mock client
        with patch.object(mock_extraction_orchestrator, 'client', mock_gemini_client):
            await mock_extraction_orchestrator.extract_with_model(
                image_path=sample_image_path,
                model_name="gemini-2.5-flash",
                provider=ModelProvider.GOOGLE,
                run_directory=str(temp_run_directory)
            )
        
        # Check log file content
        log_dir = temp_run_directory / "llm_logs"
        log_files = list(log_dir.glob("*.json"))
        
        with open(log_files[0], 'r') as f:
            log_data = json.load(f)
        
        # Verify required fields
        required_fields = ["image_path", "model_name", "provider", "prompt", "timestamp"]
        for field in required_fields:
            assert field in log_data
        
        # Verify field values
        assert log_data["image_path"] == sample_image_path
        assert log_data["model_name"] == "gemini-2.5-flash"
        assert log_data["provider"] == "google"
        assert "extract all text" in log_data["prompt"].lower()

    @pytest.mark.asyncio
    async def test_extraction_error_logging(self, mock_extraction_orchestrator, 
                                          mock_gemini_client, temp_run_directory, 
                                          sample_image_path):
        """Test that extraction errors are properly logged."""
        
        # Mock failed extraction with detailed error
        mock_result = Mock()
        mock_result.status = TaskStatus.FAILED
        mock_result.extracted_text = ""
        mock_result.error = "Content blocked by safety filters: HARM_CATEGORY_HATE_SPEECH (BLOCK_LOW_AND_ABOVE), HARM_CATEGORY_HARASSMENT (BLOCK_MEDIUM_AND_ABOVE)"
        mock_result.processing_time = 0.5
        mock_result.request_id = "test_request_error"
        
        mock_gemini_client.extract_text = AsyncMock(return_value=mock_result)
        
        # Patch the orchestrator to use our mock client
        with patch.object(mock_extraction_orchestrator, 'client', mock_gemini_client):
            await mock_extraction_orchestrator.extract_with_model(
                image_path=sample_image_path,
                model_name="gemini-2.5-flash",
                provider=ModelProvider.GOOGLE,
                run_directory=str(temp_run_directory)
            )
        
        # Check that error information is logged
        log_dir = temp_run_directory / "llm_logs"
        log_files = list(log_dir.glob("*.json"))
        
        # Should have at least one log file
        assert len(log_files) > 0
        
        # Check that error details are captured in logs
        # (This depends on how the logging is implemented in the orchestrator)

    @pytest.mark.asyncio
    async def test_extraction_recovery_after_safety_filter(self, mock_extraction_orchestrator, 
                                                         mock_gemini_client, temp_run_directory, 
                                                         sample_image_path):
        """Test that the system can recover after safety filter blocks."""
        
        # First call: safety filter block
        mock_result_blocked = Mock()
        mock_result_blocked.status = TaskStatus.FAILED
        mock_result_blocked.extracted_text = ""
        mock_result_blocked.error = "Content blocked by safety filters: HARM_CATEGORY_HARASSMENT"
        mock_result_blocked.processing_time = 0.3
        
        # Second call: successful extraction
        mock_result_success = Mock()
        mock_result_success.status = TaskStatus.COMPLETED
        mock_result_success.extracted_text = "Recovered and extracted text successfully"
        mock_result_success.error = None
        mock_result_success.processing_time = 2.1
        
        # Set up the mock to return different results on subsequent calls
        mock_gemini_client.extract_text = AsyncMock(side_effect=[mock_result_blocked, mock_result_success])
        
        # Patch the orchestrator to use our mock client
        with patch.object(mock_extraction_orchestrator, 'client', mock_gemini_client):
            # First extraction (should fail)
            result1 = await mock_extraction_orchestrator.extract_with_model(
                image_path=sample_image_path,
                model_name="gemini-2.5-flash",
                provider=ModelProvider.GOOGLE,
                run_directory=str(temp_run_directory)
            )
            
            # Second extraction (should succeed)
            result2 = await mock_extraction_orchestrator.extract_with_model(
                image_path=sample_image_path,
                model_name="gemini-2.5-flash",
                provider=ModelProvider.GOOGLE,
                run_directory=str(temp_run_directory)
            )
        
        # Verify first result (failure)
        assert result1.status == TaskStatus.FAILED
        assert "safety filter" in result1.error.lower()
        
        # Verify second result (success)
        assert result2.status == TaskStatus.COMPLETED
        assert result2.extracted_text == "Recovered and extracted text successfully"
        assert result2.error is None
        
        # Verify that the client was called twice
        assert mock_gemini_client.extract_text.call_count == 2

    @pytest.mark.asyncio
    async def test_extraction_with_different_safety_categories(self, mock_extraction_orchestrator, 
                                                             mock_gemini_client, temp_run_directory, 
                                                             sample_image_path):
        """Test extraction with different safety filter categories."""
        
        safety_categories = [
            "HARM_CATEGORY_HARASSMENT",
            "HARM_CATEGORY_HATE_SPEECH", 
            "HARM_CATEGORY_SEXUALLY_EXPLICIT",
            "HARM_CATEGORY_DANGEROUS_CONTENT"
        ]
        
        for category in safety_categories:
            # Mock blocked response for this category
            mock_result = Mock()
            mock_result.status = TaskStatus.FAILED
            mock_result.extracted_text = ""
            mock_result.error = f"Content blocked by safety filters: {category} (BLOCK_MEDIUM_AND_ABOVE)"
            mock_result.processing_time = 0.5
            
            mock_gemini_client.extract_text = AsyncMock(return_value=mock_result)
            
            # Patch the orchestrator to use our mock client
            with patch.object(mock_extraction_orchestrator, 'client', mock_gemini_client):
                result = await mock_extraction_orchestrator.extract_with_model(
                    image_path=sample_image_path,
                    model_name="gemini-2.5-flash",
                    provider=ModelProvider.GOOGLE,
                    run_directory=str(temp_run_directory)
                )
            
            # Verify the result
            assert result.status == TaskStatus.FAILED
            assert result.extracted_text == ""
            assert "safety filter" in result.error.lower()
            assert category in result.error

    @pytest.mark.asyncio
    async def test_extraction_logging_timestamp_format(self, mock_extraction_orchestrator, 
                                                     mock_gemini_client, temp_run_directory, 
                                                     sample_image_path):
        """Test that extraction logs have proper timestamp format."""
        
        # Mock successful extraction
        mock_result = Mock()
        mock_result.status = TaskStatus.COMPLETED
        mock_result.extracted_text = "Test text"
        mock_result.error = None
        mock_result.processing_time = 1.5
        
        mock_gemini_client.extract_text = AsyncMock(return_value=mock_result)
        
        # Patch the orchestrator to use our mock client
        with patch.object(mock_extraction_orchestrator, 'client', mock_gemini_client):
            await mock_extraction_orchestrator.extract_with_model(
                image_path=sample_image_path,
                model_name="gemini-2.5-flash",
                provider=ModelProvider.GOOGLE,
                run_directory=str(temp_run_directory)
            )
        
        # Check log file timestamp format
        log_dir = temp_run_directory / "llm_logs"
        log_files = list(log_dir.glob("*.json"))
        
        with open(log_files[0], 'r') as f:
            log_data = json.load(f)
        
        # Verify timestamp is present and is a number (Unix timestamp)
        assert "timestamp" in log_data
        assert isinstance(log_data["timestamp"], (int, float))
        assert log_data["timestamp"] > 0

    @pytest.mark.asyncio
    async def test_extraction_with_experiment_tags(self, mock_extraction_orchestrator, 
                                                 mock_gemini_client, temp_run_directory, 
                                                 sample_image_path):
        """Test extraction with experiment tags for tracking."""
        
        # Mock successful extraction
        mock_result = Mock()
        mock_result.status = TaskStatus.COMPLETED
        mock_result.extracted_text = "Test text with tags"
        mock_result.error = None
        mock_result.processing_time = 1.2
        
        mock_gemini_client.extract_text = AsyncMock(return_value=mock_result)
        
        # Patch the orchestrator to use our mock client
        with patch.object(mock_extraction_orchestrator, 'client', mock_gemini_client):
            await mock_extraction_orchestrator.extract_with_model(
                image_path=sample_image_path,
                model_name="gemini-2.5-flash",
                provider=ModelProvider.GOOGLE,
                run_directory=str(temp_run_directory),
                experiment_tags=["safety_filter_test", "integration_test"]
            )
        
        # Check that experiment tags are logged
        log_dir = temp_run_directory / "llm_logs"
        log_files = list(log_dir.glob("*.json"))
        
        with open(log_files[0], 'r') as f:
            log_data = json.load(f)
        
        # Verify experiment tags are present
        assert "experiment_tags" in log_data
        assert isinstance(log_data["experiment_tags"], list)
        assert "safety_filter_test" in log_data["experiment_tags"]
        assert "integration_test" in log_data["experiment_tags"]


class TestGeminiSafetyFilterEndToEnd:
    """End-to-end tests for Gemini safety filter handling."""

    @pytest.fixture
    def real_extraction_orchestrator(self):
        """Create a real extraction orchestrator for end-to-end testing."""
        return ExtractionOrchestrator()

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_real_gemini_safety_filter_handling(self, real_extraction_orchestrator, temp_run_directory):
        """Test real Gemini safety filter handling (requires API credentials)."""
        
        # This test requires actual Gemini API credentials
        # Skip if not available
        try:
            # Check if Google credentials are available
            from config.settings import settings
            if not hasattr(settings, 'google') or not settings.google.api_key:
                pytest.skip("Google Gemini API credentials not available")
        except ImportError:
            pytest.skip("Settings not available")
        
        # This test would:
        # 1. Use a real image that might trigger safety filters
        # 2. Call the actual Gemini API
        # 3. Verify safety filter detection and handling
        # 4. Check comprehensive logging
        # 5. Validate error reporting
        
        pytest.skip("End-to-end test requires real API calls - implement when needed")
        
        # TODO: Implement when ready for real API testing
        # image_path = "path/to/problematic/image.png"
        # result = await real_extraction_orchestrator.extract_with_model(
        #     image_path=image_path,
        #     model_name="gemini-2.5-flash",
        #     provider=ModelProvider.GOOGLE,
        #     run_directory=str(temp_run_directory)
        # )
        # 
        # # Verify the result is handled properly
        # assert result.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]
        # if result.status == TaskStatus.FAILED:
        #     assert "safety filter" in result.error.lower()
        # 
        # # Verify logging was created
        # log_dir = temp_run_directory / "llm_logs"
        # assert log_dir.exists()
        # assert len(list(log_dir.glob("*.json"))) > 0
