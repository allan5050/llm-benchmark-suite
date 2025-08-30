import pytest
from src.core.llm_client import UnifiedLLMClient


def test_unified_client_initializes_with_available_providers():
    client = UnifiedLLMClient()
    # Should have at least one provider
    assert len(client.clients) >= 1

    # get_available_models should return matching providers
    available = client.get_available_models()
    for provider in available.keys():
        assert provider in {p.value for p in client.clients.keys()}


