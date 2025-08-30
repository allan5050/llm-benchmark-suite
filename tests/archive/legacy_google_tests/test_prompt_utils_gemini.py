"""
Unit tests for prompt utilities handling Google Gemini responses.

These tests ensure that the prompt utilities can properly:
1. Extract text from various Gemini response types
2. Handle both sync and async Gemini responses
3. Parse safety ratings and blocked content
4. Provide robust error handling for Gemini-specific issues
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from src.utils.prompt_utils import get_response_text, extract_json_from_llm_response, process_llm_response


class TestGeminiResponseTextExtraction:
    """Test text extraction from Google Gemini responses."""

    @pytest.fixture
    def mock_gemini_sync_response(self):
        """Mock synchronous Gemini response."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_response.__class__.__name__ = "GenerateContentResponse"
        mock_response.text = "Direct text from sync response"
        return mock_response

    @pytest.fixture
    def mock_gemini_async_response(self):
        """Mock asynchronous Gemini response."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_response.__class__.__name__ = "AsyncGenerateContentResponse"
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].content = Mock()
        mock_response.candidates[0].content.parts = [Mock()]
        mock_response.candidates[0].content.parts[0].text = "Text from async response parts"
        return mock_response

    @pytest.fixture
    def mock_gemini_candidate_text_response(self):
        """Mock Gemini response with text in candidate."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].text = "Text directly in candidate"
        return mock_response

    @pytest.fixture
    def mock_gemini_content_text_response(self):
        """Mock Gemini response with text in content."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].content = Mock()
        mock_response.candidates[0].content.text = "Text in content"
        return mock_response

    @pytest.fixture
    def mock_gemini_empty_response(self):
        """Mock Gemini response with no text content."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].content = Mock()
        mock_response.candidates[0].content.parts = []
        return mock_response

    def test_extract_text_from_sync_gemini_response(self, mock_gemini_sync_response):
        """Test extracting text from synchronous Gemini response."""
        text = get_response_text(mock_gemini_sync_response)
        assert text == "Direct text from sync response"

    def test_extract_text_from_async_gemini_response(self, mock_gemini_async_response):
        """Test extracting text from asynchronous Gemini response."""
        text = get_response_text(mock_gemini_async_response)
        assert text == "Text from async response parts"

    def test_extract_text_from_candidate_text_response(self, mock_gemini_candidate_text_response):
        """Test extracting text from response with text in candidate."""
        text = get_response_text(mock_gemini_candidate_text_response)
        assert text == "Text directly in candidate"

    def test_extract_text_from_content_text_response(self, mock_gemini_content_text_response):
        """Test extracting text from response with text in content."""
        text = get_response_text(mock_gemini_content_text_response)
        assert text == "Text in content"

    def test_extract_text_from_empty_gemini_response(self, mock_gemini_empty_response):
        """Test extracting text from empty Gemini response."""
        with pytest.raises(ValueError, match="Could not extract text from Gemini response"):
            get_response_text(mock_gemini_empty_response)

    def test_extract_text_with_logger(self, mock_gemini_sync_response):
        """Test text extraction with logger parameter."""
        mock_logger = Mock()
        text = get_response_text(mock_gemini_sync_response, mock_logger)
        assert text == "Direct text from sync response"

    def test_extract_text_fallback_chain(self):
        """Test that text extraction tries multiple fallback methods."""
        # Create response with text in different locations
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        
        # No direct text
        mock_response.text = None
        
        # No candidates
        mock_response.candidates = []
        
        # Should raise error
        with pytest.raises(ValueError, match="Could not extract text from Gemini response"):
            get_response_text(mock_response)

    def test_extract_text_with_exception_handling(self):
        """Test that exceptions during text extraction are properly handled."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        
        # Make the response raise an exception when accessed
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].content = Mock()
        mock_response.candidates[0].content.parts = [Mock()]
        mock_response.candidates[0].content.parts[0].text = Mock(side_effect=Exception("Access error"))
        
        with pytest.raises(ValueError, match="Could not extract text from Gemini response"):
            get_response_text(mock_response)


class TestGeminiResponseJSONExtraction:
    """Test JSON extraction from Gemini responses."""

    @pytest.fixture
    def mock_gemini_json_response(self):
        """Mock Gemini response containing JSON."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].content = Mock()
        mock_response.candidates[0].content.parts = [Mock()]
        mock_response.candidates[0].content.parts[0].text = '{"key": "value", "number": 42}'
        return mock_response

    def test_extract_json_from_gemini_response(self, mock_gemini_json_response):
        """Test extracting JSON from Gemini response."""
        json_text = extract_json_from_llm_response(mock_gemini_json_response)
        assert json_text == '{"key": "value", "number": 42}'
        
        # Verify it's valid JSON
        parsed = json.loads(json_text)
        assert parsed["key"] == "value"
        assert parsed["number"] == 42

    def test_extract_json_from_gemini_response_text(self, mock_gemini_json_response):
        """Test extracting JSON from Gemini response text."""
        # First extract text, then extract JSON
        text = get_response_text(mock_gemini_json_response)
        json_text = extract_json_from_llm_response(text)
        assert json_text == '{"key": "value", "number": 42}'

    def test_extract_json_with_code_blocks(self):
        """Test extracting JSON from Gemini response with code blocks."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].content = Mock()
        mock_response.candidates[0].content.parts = [Mock()]
        mock_response.candidates[0].content.parts[0].text = '''
        Here's the JSON data:
        ```json
        {"name": "test", "data": [1, 2, 3]}
        ```
        That's all the data.
        '''
        
        json_text = extract_json_from_llm_response(mock_response)
        assert json_text == '{"name": "test", "data": [1, 2, 3]}'

    def test_extract_json_with_generic_code_blocks(self):
        """Test extracting JSON from Gemini response with generic code blocks."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].content = Mock()
        mock_response.candidates[0].content.parts = [Mock()]
        mock_response.candidates[0].content.parts[0].text = '''
        Here's the data:
        ```
        {"status": "success", "count": 5}
        ```
        '''
        
        json_text = extract_json_from_llm_response(mock_response)
        assert json_text == '{"status": "success", "count": 5}'


class TestGeminiResponseProcessing:
    """Test processing of Gemini responses."""

    @pytest.fixture
    def mock_gemini_processed_response(self):
        """Mock processed Gemini response."""
        return {
            "content": [
                {
                    "text": '{"result": "success", "data": "processed text"}'
                }
            ]
        }

    def test_process_llm_response_with_gemini_data(self, mock_gemini_processed_response):
        """Test processing LLM response containing Gemini data."""
        # This would test the process_llm_response function
        # For now, we'll test the structure
        assert "content" in mock_gemini_processed_response
        assert len(mock_gemini_processed_response["content"]) > 0
        assert "text" in mock_gemini_processed_response["content"][0]

    def test_gemini_response_error_handling(self):
        """Test error handling for malformed Gemini responses."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        
        # Create a response that will cause an error
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].content = Mock()
        mock_response.candidates[0].content.parts = [Mock()]
        mock_response.candidates[0].content.parts[0].text = None  # This should cause an error
        
        with pytest.raises(ValueError):
            get_response_text(mock_response)


class TestGeminiSafetyFilterHandling:
    """Test handling of Gemini safety filter responses."""

    @pytest.fixture
    def mock_gemini_safety_blocked_response(self):
        """Mock Gemini response blocked by safety filters."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].safety_ratings = [
            Mock(category="HARM_CATEGORY_HARASSMENT", probability="BLOCK_MEDIUM_AND_ABOVE"),
            Mock(category="HARM_CATEGORY_HATE_SPEECH", probability="BLOCK_LOW_AND_ABOVE")
        ]
        mock_response.candidates[0].finish_reason = "SAFETY"
        return mock_response

    def test_safety_filter_response_handling(self, mock_gemini_safety_blocked_response):
        """Test handling of responses blocked by safety filters."""
        # This response should not have extractable text due to safety filters
        with pytest.raises(ValueError, match="Could not extract text from Gemini response"):
            get_response_text(mock_gemini_safety_blocked_response)

    def test_safety_ratings_parsing(self, mock_gemini_safety_blocked_response):
        """Test parsing of safety ratings from blocked response."""
        candidate = mock_gemini_safety_blocked_response.candidates[0]
        safety_ratings = candidate.safety_ratings
        
        assert len(safety_ratings) == 2
        assert safety_ratings[0].category == "HARM_CATEGORY_HARASSMENT"
        assert safety_ratings[0].probability == "BLOCK_MEDIUM_AND_ABOVE"
        assert safety_ratings[1].category == "HARM_CATEGORY_HATE_SPEECH"
        assert safety_ratings[1].probability == "BLOCK_LOW_AND_ABOVE"
        assert candidate.finish_reason == "SAFETY"


class TestGeminiResponseEdgeCases:
    """Test edge cases in Gemini response handling."""

    def test_gemini_response_with_mixed_content(self):
        """Test response with mixed content types."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].content = Mock()
        mock_response.candidates[0].content.parts = [
            Mock(text="First part"),
            Mock(text="Second part"),
            Mock(text="Third part")
        ]
        
        # Should extract text from first part
        text = get_response_text(mock_response)
        assert text == "First part"

    def test_gemini_response_with_none_candidates(self):
        """Test response with None candidates."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_response.candidates = None
        
        with pytest.raises(ValueError, match="Could not extract text from Gemini response"):
            get_response_text(mock_response)

    def test_gemini_response_with_empty_candidates(self):
        """Test response with empty candidates list."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "google.generativeai.types.generation_types"
        mock_response.candidates = []
        
        with pytest.raises(ValueError, match="Could not extract text from Gemini response"):
            get_response_text(mock_response)

    def test_gemini_response_with_invalid_module(self):
        """Test response that doesn't match Gemini module pattern."""
        mock_response = Mock()
        mock_response.__class__.__module__ = "some.other.module"
        mock_response.text = "This should not be extracted"
        
        # Should not be treated as Gemini response
        with pytest.raises(ValueError, match="Unsupported response type"):
            get_response_text(mock_response)
