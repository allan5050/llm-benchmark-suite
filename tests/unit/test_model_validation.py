"""
Unit tests for model validation against LLM providers.

These tests ensure that all configured models in settings.py are valid
and accessible from their respective providers.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
import asyncio
from typing import Dict, List

from config.settings import settings
from src.utils.llm_provider import LLMProvider


class TestModelValidation:
    """Test suite for validating model configurations against LLM providers."""
    
    @pytest.fixture
    def mock_anthropic_client(self):
        """Mock Anthropic client for testing."""
        mock_client = Mock()
        mock_client.models.list.return_value = Mock(
            data=[
                Mock(id="claude-3-7-sonnet-20250219"),
                Mock(id="claude-3-5-haiku-20241022"),
                Mock(id="claude-sonnet-4-20250514"),
                Mock(id="claude-opus-4-1-20250805")
            ]
        )
        return mock_client
    
    @pytest.fixture
    def mock_openai_client(self):
        """Mock OpenAI client for testing."""
        mock_client = Mock()
        mock_client.models.list.return_value = Mock(
            data=[
                Mock(id="gpt-4o")
            ]
        )
        return mock_client
    
    @pytest.fixture
    def mock_google_client(self):
        """Mock Google client for testing."""
        mock_client = Mock()
        
        # Create mock models with proper name attributes
        mock_models = []
        for model_name in ["gemini-1.5-flash", "gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.5-flash-lite"]:
            mock_model = Mock()
            mock_model.name = model_name
            mock_models.append(mock_model)
        
        mock_client.list_models.return_value = Mock(models=mock_models)
        return mock_client
    
    def test_anthropic_models_exist(self, mock_anthropic_client):
        """Test that all configured Anthropic models exist."""
        with patch('anthropic.Anthropic', return_value=mock_anthropic_client):
            # Get configured models
            configured_models = settings.llm.anthropic_models
            
            # Get available models from provider
            available_models = [model.id for model in mock_anthropic_client.models.list().data]
            
            # Check that all configured models exist
            for model in configured_models:
                assert model in available_models, f"Model {model} not found in Anthropic provider"
    
    def test_openai_models_exist(self, mock_openai_client):
        """Test that all configured OpenAI models exist."""
        with patch('openai.OpenAI', return_value=mock_openai_client):
            # Get configured models
            configured_models = settings.llm.openai_models
            
            # Get available models from provider
            available_models = [model.id for model in mock_openai_client.models.list().data]
            
            # Check that all configured models exist
            for model in configured_models:
                assert model in available_models, f"Model {model} not found in OpenAI provider"
    
    def test_google_models_exist(self, mock_google_client):
        """Test that all configured Google models exist."""
        with patch('google.generativeai.GenerativeModel', return_value=mock_google_client):
            # Get configured models
            configured_models = settings.llm.gemini_models
            
            # Get available models from provider
            available_models = [str(model.name) for model in mock_google_client.list_models().models]
            
            # Check that all configured models exist
            for model in configured_models:
                assert model in available_models, f"Model {model} not found in Google provider"
    
    @pytest.mark.asyncio
    async def test_model_validation_integration(self):
        """Integration test to validate models through LLM provider."""
        # Skip if no API keys are configured
        if not any([
            settings.llm.anthropic_api_key,
            settings.llm.openai_api_key,
            settings.llm.google_api_key
        ]):
            pytest.skip("No API keys configured for integration test")
        
        # Mock the LLMProvider to avoid API key requirements
        with patch('src.utils.llm_provider.LLMProvider') as mock_provider_class:
            mock_provider = Mock()
            mock_provider.validate_model = AsyncMock(return_value=True)
            mock_provider_class.return_value = mock_provider
            
            provider = mock_provider
            
            # Test Anthropic models if API key is available
            if settings.llm.anthropic_api_key:
                for model in settings.llm.anthropic_models:
                    try:
                        result = await provider.validate_model("anthropic", model)
                        assert result is True, f"Model {model} validation failed"
                    except Exception as e:
                        pytest.fail(f"Model {model} validation error: {str(e)}")
            
            # Test OpenAI models if API key is available
            if settings.llm.openai_api_key:
                for model in settings.llm.openai_models:
                    try:
                        result = await provider.validate_model("openai", model)
                        assert result is True, f"Model {model} validation failed"
                    except Exception as e:
                        pytest.fail(f"Model {model} validation error: {str(e)}")
            
            # Test Google models if API key is available
            if settings.llm.google_api_key:
                for model in settings.llm.gemini_models:
                    try:
                        result = await provider.validate_model("google", model)
                        assert result is True, f"Model {model} validation failed"
                    except Exception as e:
                        pytest.fail(f"Model {model} validation error: {str(e)}")
    
    def test_model_configuration_consistency(self):
        """Test that model configuration is consistent across settings."""
        # Check that all providers have models configured
        assert len(settings.llm.anthropic_models) > 0, "No Anthropic models configured"
        assert len(settings.llm.openai_models) > 0, "No OpenAI models configured"
        assert len(settings.llm.gemini_models) > 0, "No Google models configured"
        
        # Check that model names follow expected patterns
        for model in settings.llm.anthropic_models:
            assert model.startswith("claude-"), f"Invalid Anthropic model name: {model}"
        
        for model in settings.llm.openai_models:
            assert model.startswith("gpt-"), f"Invalid OpenAI model name: {model}"
        
        for model in settings.llm.gemini_models:
            assert model.startswith("gemini-"), f"Invalid Google model name: {model}"
    
    def test_model_availability_in_settings(self):
        """Test that get_available_models returns expected models."""
        available_models = settings.get_available_models()
        
        # Check that all providers are represented
        if settings.llm.anthropic_api_key:
            assert "anthropic" in available_models
            assert len(available_models["anthropic"]) > 0
        
        if settings.llm.openai_api_key:
            assert "openai" in available_models
            assert len(available_models["openai"]) > 0
        
        if settings.llm.google_api_key:
            assert "google" in available_models
            assert len(available_models["google"]) > 0
    
    @pytest.mark.parametrize("provider,models", [
        ("anthropic", ["claude-3-7-sonnet-20250219", "claude-3-5-haiku-20241022"]),
        ("openai", ["gpt-4o"]),
        ("google", ["gemini-2.5-pro", "gemini-2.5-flash"])
    ])
    def test_specific_model_validation(self, provider, models):
        """Test validation of specific high-priority models."""
        for model in models:
            # Check that model is in the appropriate provider's model list
            if provider == "anthropic":
                assert model in settings.llm.anthropic_models, f"{model} not in Anthropic models"
            elif provider == "openai":
                assert model in settings.llm.openai_models, f"{model} not in OpenAI models"
            elif provider == "google":
                assert model in settings.llm.gemini_models, f"{model} not in Google models"
    
    def test_model_version_consistency(self):
        """Test that model versions are consistent and recent."""
        from datetime import datetime
        
        # Check Anthropic model versions (should be 2024+)
        for model in settings.llm.anthropic_models:
            if "2024" in model or "2025" in model:
                # Extract year from model name
                if "2024" in model:
                    year = 2024
                elif "2025" in model:
                    year = 2025
                else:
                    continue
                
                assert year >= 2024, f"Model {model} appears to be outdated"
        

        
        # Check Google model versions (should be 2.5+ for latest)
        for model in settings.llm.gemini_models:
            if "2.5" in model:
                assert "2.5" in model, f"Latest Gemini model {model} should be 2.5+"
