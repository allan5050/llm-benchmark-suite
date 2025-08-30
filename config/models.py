"""
config/models.py

Pydantic models for data validation and serialization.
Ensures type safety and data consistency throughout the application.
"""

from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator
import json


class ModelProvider(str, Enum):
    """Supported LLM providers."""
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GOOGLE = "google"


class TaskStatus(str, Enum):
    """Task execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ExtractionRequest(BaseModel):
    """Request model for text extraction from image."""
    
    image_path: str = Field(..., description="Path to the image file")
    model_name: str = Field(..., description="LLM model to use")
    provider: ModelProvider = Field(..., description="Model provider")
    prompt_template: Optional[str] = Field(None, description="Custom prompt template")
    max_tokens: int = Field(4096, description="Maximum tokens for response")
    temperature: float = Field(0.3, description="Temperature for generation")
    
    # Experiment configuration
    use_ocr_preprocessing: bool = Field(False, description="Use OCR preprocessing before LLM")
    use_two_pass_refinement: bool = Field(False, description="Use two-pass LLM refinement")
    experiment_tags: List[str] = Field(default_factory=lambda: ["baseline"], description="Experiment tags")
    
    model_config = ConfigDict(use_enum_values=True, protected_namespaces=())


class ExtractionResult(BaseModel):
    """Result model for text extraction."""
    
    request_id: str = Field(..., description="Unique request identifier")
    image_path: str = Field(..., description="Path to processed image")
    model_name: str = Field(..., description="Model used for extraction")
    provider: ModelProvider = Field(..., description="Model provider")
    
    # Extraction data
    extracted_text: str = Field(..., description="Extracted text content")
    structured_data: Optional[Dict[str, Any]] = Field(None, description="Structured extraction if applicable")
    
    # OCR experiment data
    ocr_text: Optional[str] = Field(None, description="OCR extracted text if preprocessing was used")
    ocr_confidence: Optional[float] = Field(None, description="OCR confidence score")
    ocr_processing_time: Optional[float] = Field(None, description="OCR processing time in seconds")
    
    # Two-pass experiment data
    first_pass_text: Optional[str] = Field(None, description="First pass extraction text")
    refinement_prompt: Optional[str] = Field(None, description="Prompt used for refinement")
    
    # Metadata
    processing_time: float = Field(..., description="Time taken in seconds")
    token_count: Optional[int] = Field(None, description="Tokens used")
    timestamp: datetime = Field(default_factory=datetime.now)
    error: Optional[str] = Field(None, description="Error message if failed")
    status: TaskStatus = Field(TaskStatus.PENDING)
    
    # Experiment tags
    experiment_tags: List[str] = Field(default_factory=lambda: ["baseline"], description="Experiment tags")
    
    model_config = ConfigDict(use_enum_values=True, protected_namespaces=())


class EvaluationMetrics(BaseModel):
    """Comprehensive evaluation metrics for extraction quality."""
    
    # New improved metrics
    content_accuracy: float = Field(..., ge=0, le=1, description="LLM-assessed content accuracy")
    structural_integrity: float = Field(..., ge=0, le=1, description="Document structure preservation")
    
    # Traditional metrics
    fuzzy_match: float = Field(..., ge=0, le=1, description="Fuzzy string matching score")
    semantic_similarity: float = Field(..., ge=0, le=1, description="Semantic similarity score")
    
    # Deprecated but kept for compatibility
    exact_match: float = Field(0.0, ge=0, le=1, description="Deprecated: always 0.0, use content_accuracy")
    format_preservation: float = Field(0.0, ge=0, le=1, description="Deprecated: use structural_integrity")
    
    # Token-level metrics
    precision: float = Field(..., ge=0, le=1, description="Token precision")
    recall: float = Field(..., ge=0, le=1, description="Token recall")
    f1_score: float = Field(..., ge=0, le=1, description="F1 score")
    
    # LLM judge metrics
    llm_judge_score: float = Field(..., ge=0, le=100, description="LLM judge score (0-100)")
    judge_reasoning: Optional[str] = Field(None, description="Judge's reasoning")
    
    # Composite score
    composite_score: float = Field(..., ge=0, le=100, description="Weighted composite score")

    model_config = ConfigDict(protected_namespaces=())

    @model_validator(mode="after")
    def set_composite(self) -> "EvaluationMetrics":
        if self.composite_score is None or self.composite_score == 0:
            weights = {
                "content_accuracy": 0.20,
                "fuzzy_match": 0.15,
                "semantic_similarity": 0.25,
                "structural_integrity": 0.15,
                "llm_judge_score": 0.25,
            }
            score = (
                self.content_accuracy * weights["content_accuracy"]
                + self.fuzzy_match * weights["fuzzy_match"]
                + self.semantic_similarity * weights["semantic_similarity"]
                + self.structural_integrity * weights["structural_integrity"]
                + (self.llm_judge_score / 100.0) * weights["llm_judge_score"]
            )
            self.composite_score = score * 100.0
        return self


class BenchmarkResult(BaseModel):
    """Complete benchmark result for a single model on a single image."""
    
    model_name: str = Field(..., description="Model name")
    provider: ModelProvider = Field(..., description="Model provider")
    image_name: str = Field(..., description="Image file name")
    
    # Results
    extraction_result: ExtractionResult = Field(..., description="Extraction result")
    metrics: EvaluationMetrics = Field(..., description="Evaluation metrics")
    ground_truth: str = Field(..., description="Ground truth text")
    
    # Performance
    total_time: float = Field(..., description="Total processing time")
    api_cost: Optional[float] = Field(None, description="Estimated API cost")
    
    # Experiment metadata
    experiment_tags: List[str] = Field(default_factory=lambda: ["baseline"], description="Experiment tags")
    experiment_config: Dict[str, Any] = Field(default_factory=dict, description="Experiment configuration")
    
    model_config = ConfigDict(use_enum_values=True, protected_namespaces=())


class BatchBenchmarkRequest(BaseModel):
    """Request for batch benchmarking multiple models."""
    
    models: List[Dict[str, str]] = Field(
        ..., 
        description="List of models with provider info"
    )
    image_paths: List[str] = Field(..., description="List of image paths to process")
    prompt_templates: Optional[Dict[str, str]] = Field(
        None, 
        description="Custom prompts per model"
    )
    parallel_execution: bool = Field(True, description="Run models in parallel")
    
    # Experiment configuration
    enable_ocr_experiment: bool = Field(False, description="Enable OCR preprocessing experiment")
    enable_two_pass_experiment: bool = Field(False, description="Enable two-pass LLM refinement")
    experiment_tags: List[str] = Field(default_factory=lambda: ["baseline"], description="Experiment tags")
    
    @field_validator("models")
    def validate_models(cls, v: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Ensure models have required fields."""
        for model in v:
            if "provider" not in model or "name" not in model:
                raise ValueError("Each model must have 'provider' and 'name' fields")
        return v


class DashboardData(BaseModel):
    """Data model for dashboard visualization."""
    
    benchmark_results: List[BenchmarkResult] = Field(
        default_factory=list,
        description="All benchmark results"
    )
    
    # Aggregated metrics
    model_rankings: Dict[str, float] = Field(
        default_factory=dict,
        description="Model rankings by composite score"
    )
    
    performance_summary: Dict[str, Dict[str, float]] = Field(
        default_factory=dict,
        description="Performance summary per model"
    )
    
    # Comparison matrices
    confusion_matrices: Optional[Dict[str, Any]] = Field(
        None,
        description="Confusion matrices for classification tasks"
    )
    
    # Metadata
    total_images: int = Field(0, description="Total images processed")
    total_models: int = Field(0, description="Total models tested")
    timestamp: datetime = Field(default_factory=datetime.now)
    
    # Calculator data
    calculator_processes: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Business processes for ROI calculations"
    )
    
    model_config = ConfigDict(protected_namespaces=())

    def update_rankings(self) -> None:
        """Update model rankings based on results."""
        if not self.benchmark_results:
            return
            
        model_scores = {}
        for result in self.benchmark_results:
            model_key = f"{result.provider}:{result.model_name}"
            if model_key not in model_scores:
                model_scores[model_key] = []
            model_scores[model_key].append(result.metrics.composite_score)
        
        # Calculate average scores
        self.model_rankings = {
            model: sum(scores) / len(scores)
            for model, scores in model_scores.items()
        }
        
        # Sort by score
        self.model_rankings = dict(
            sorted(self.model_rankings.items(), key=lambda x: x[1], reverse=True)
        )


class LLMJudgeRequest(BaseModel):
    """Request for LLM judge evaluation."""
    
    extracted_text: str = Field(..., description="Extracted text to evaluate")
    ground_truth: str = Field(..., description="Ground truth text")
    evaluation_criteria: Dict[str, str] = Field(
        default_factory=lambda: {
            "accuracy": "How accurately does the extraction match the ground truth?",
            "completeness": "Are all important elements captured?",
            "format": "Is the spatial structure and formatting preserved?",
            "readability": "Is the extracted text readable and coherent?"
        }
    )
    
    
class LLMJudgeResponse(BaseModel):
    """Response from LLM judge evaluation."""
    
    overall_score: float = Field(..., ge=0, le=100, description="Overall score (0-100)")
    criteria_scores: Dict[str, float] = Field(..., description="Individual criteria scores")
    reasoning: str = Field(..., description="Detailed reasoning for the scores")
    suggestions: Optional[List[str]] = Field(None, description="Improvement suggestions")
    
    @field_validator("overall_score")
    def validate_score(cls, v: float) -> float:
        """Ensure score is within valid range."""
        return max(0, min(100, v))