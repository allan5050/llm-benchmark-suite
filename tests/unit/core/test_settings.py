import os
from config.settings import settings


def test_env_keys_loaded():
    """Ensure required API keys are loaded if provided in .env."""
    # At least one provider should be configured
    providers = []
    if settings.llm.anthropic_api_key:
        providers.append("anthropic")
    if settings.llm.openai_api_key:
        providers.append("openai")
    if settings.llm.google_api_key:
        providers.append("google")

    assert len(providers) >= 1, "At least one LLM provider API key must be set in .env"


def test_data_directories_exist():
    """Ensure data directories exist or are auto-created."""
    assert settings.data.images_dir.exists()
    assert settings.data.ground_truth_dir.exists()
    assert settings.data.results_dir.exists()
    assert settings.data.cache_dir.exists()


def test_dashboard_config_defaults():
    """Basic sanity checks on dashboard config values."""
    assert isinstance(settings.dashboard.port, int) and settings.dashboard.port > 0
    assert settings.dashboard.host


