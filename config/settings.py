"""
config/settings.py

Application configuration and settings management.
Uses Pydantic Settings for environment variable validation and type safety.
"""

import os
from pathlib import Path
from typing import List, Dict, Optional, Any
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator


class LLMConfig(BaseSettings):
    """Configuration for LLM providers."""
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    
    # Anthropic
    anthropic_api_key: Optional[str] = None
    anthropic_models: List[str] = Field(
        default=[
            "claude-3-7-sonnet-20250219",
            "claude-3-5-haiku-20241022",
            "claude-sonnet-4-20250514",
            "claude-opus-4-1-20250805"
        ]
    )
    
    # OpenAI
    openai_api_key: Optional[str] = None
    openai_models: List[str] = Field(
        default=[
            "gpt-4o",
            "gpt-4o-mini",
            "gpt-4-turbo"
        ]
    )
    
    # Google
    google_api_key: Optional[str] = None
    gemini_models: List[str] = Field(
        default=[
            "gemini-1.5-flash",
            "gemini-2.5-flash",
            "gemini-2.5-pro",
            "gemini-2.5-flash-lite"
        ]
    )
    
    # Request settings
    max_retries: int = 3
    timeout: int = 60
    max_tokens: int = 4096
    temperature: float = 0.3
    
    # Concurrency and rate limiting settings
    max_concurrent_requests: int = Field(12, description="Global concurrent limit (auto-calculated to provider_limit * num_providers if higher)")
    max_concurrent_per_provider: int = Field(4, description="Maximum concurrent requests per provider (the real bottleneck)")
    enable_parallel_providers: bool = Field(True, description="Enable parallel processing across different providers")
    
    # Rate limiting and backoff settings
    rate_limit_backoff_enabled: bool = Field(True, description="Enable smart backoff on rate limit errors")
    rate_limit_initial_wait: float = Field(1.0, description="Initial wait time in seconds for rate limit backoff")
    rate_limit_max_wait: float = Field(60.0, description="Maximum wait time in seconds for rate limit backoff")
    rate_limit_backoff_multiplier: float = Field(2.0, description="Multiplier for exponential backoff")
    fallback_to_sequential: bool = Field(True, description="Fallback to sequential processing on persistent rate limits")
    
    model_config = SettingsConfigDict(env_file=".env", extra="allow")


class EvaluationConfig(BaseSettings):
    """Configuration for evaluation metrics."""
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    
    # Judge LLM settings - configurable via environment variables
    judge_model: str = "claude-sonnet-4-20250514"  # Latest as of August 2025
    judge_temperature: float = 0.1
    judge_max_tokens: int = 2048
    
    # Fuzzy matching thresholds
    fuzzy_threshold: float = 0.85
    semantic_threshold: float = 0.90
    
    # Metric weights for composite score
    metric_weights: Dict[str, float] = Field(
        default={
            "content_accuracy": 0.20,  # New: LLM-based content accuracy assessment
            "fuzzy_match": 0.15,
            "semantic_similarity": 0.25,
            "structural_integrity": 0.15,  # New: Better than exact_match
            "llm_judge_score": 0.25,
            "format_preservation": 0.00  # Deprecated, replaced by structural_integrity
        }
    )
    
    model_config = SettingsConfigDict(env_file=".env", extra="allow")


class ExperimentConfig(BaseSettings):
    """Configuration for experimental features and dimensions."""
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    
    # OCR experiment settings
    enable_ocr_experiment: bool = Field(True, description="Enable OCR preprocessing experiment")
    ocr_confidence_threshold: float = Field(0.7, description="Minimum OCR confidence to use OCR text")
    ocr_language: str = Field("eng", description="OCR language (eng, fin, etc.)")
    
    # Two-pass experiment settings
    enable_two_pass_experiment: bool = Field(False, description="Enable two-pass LLM refinement")
    two_pass_auditor_prompt: str = Field(
        "Please review and correct any errors in the following extracted text. "
        "Compare it with the image and provide the corrected version.",
        description="Prompt for second pass LLM refinement"
    )
    
    # Experiment tags and metadata
    experiment_tags: List[str] = Field(
        default_factory=lambda: ["baseline"],
        description="Tags to identify experiment configurations"
    )


class DashboardConfig(BaseSettings):
    """Configuration for Dash dashboard."""
    
    host: str = "127.0.0.1"
    port: int = 8050
    debug: bool = False  # Disable debug to prevent auto-reloads that cause client re-initialization
    auto_reload: bool = False
    
    # Dashboard styling
    theme: str = "bootstrap"
    primary_color: str = "#1f77b4"
    secondary_color: str = "#ff7f0e"
    
    # Update intervals (milliseconds)
    live_update_interval: int = 2000
    progress_update_interval: int = 500
    
    model_config = SettingsConfigDict(env_file=".env", extra="allow")


class DataConfig(BaseSettings):
    """Configuration for data paths and storage."""
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    
    # Paths
    base_dir: Path = Path(__file__).parent.parent
    data_dir: Path = base_dir / "data"
    images_dir: Path = data_dir / "images"
    ground_truth_dir: Path = data_dir / "ground_truth"
    results_dir: Path = data_dir / "results"
    cache_dir: Path = data_dir / "cache"
    
    # File settings
    supported_image_formats: List[str] = Field(
        default=[".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff"]
    )
    max_image_size_mb: int = 10
    
    @field_validator("data_dir", "images_dir", "ground_truth_dir", "results_dir", "cache_dir", mode="after")
    def create_directories(cls, v: Path) -> Path:
        """Ensure directories exist."""
        v.mkdir(parents=True, exist_ok=True)
        return v
    
    model_config = SettingsConfigDict(env_file=".env", extra="allow")


class Settings(BaseSettings):
    """Main application settings combining all configurations."""
    
    # App metadata
    app_name: str = "LLM Optimizer"
    app_version: str = "1.0.0"
    environment: str = Field("development")
    
    # Sub-configurations
    llm: LLMConfig = Field(default_factory=LLMConfig)
    evaluation: EvaluationConfig = Field(default_factory=EvaluationConfig)
    experiment: ExperimentConfig = Field(default_factory=ExperimentConfig)
    dashboard: DashboardConfig = Field(default_factory=DashboardConfig)
    data: DataConfig = Field(default_factory=DataConfig)
    
    # Logging
    log_level: str = Field("INFO")
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    verbose_logging: bool = Field(False, description="Enable verbose logging for debugging")
    
    model_config = SettingsConfigDict(env_file=".env", extra="allow")
    
    def get_available_models(self) -> Dict[str, List[str]]:
        """Get all available models by provider."""
        models = {}
        
        if self.llm.anthropic_api_key:
            models["anthropic"] = self.llm.anthropic_models
        if self.llm.openai_api_key:
            models["openai"] = self.llm.openai_models
        if self.llm.google_api_key:
            models["google"] = self.llm.gemini_models
            
        return models


# Singleton instance
settings = Settings()