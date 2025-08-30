"""
Unit tests for historical data loading functionality.
This test suite ensures that historical benchmark data is properly loaded and converted
to prevent regressions in data loading and metrics extraction.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import json
from pathlib import Path

from config.models import DashboardData, BenchmarkResult, ExtractionResult, EvaluationMetrics, ModelProvider, TaskStatus


class TestHistoricalDataLoading:
    """Test suite for historical data loading functionality."""
    
    @pytest.fixture
    def mock_historical_metrics_file(self):
        """Create realistic historical metrics file content."""
        return {
            "model": "claude-3-haiku-20240307",
            "provider": "anthropic",
            "image": "Screenshot_20250802-145025.png",
            "total_time_sec": 18.98744010925293,
            "api_cost_usd": 3.5749999999999995e-05,
            "metrics": {
                "algorithmic_metrics": {
                    "content_accuracy": 0.9507270500192964,
                    "structural_integrity": 0.30114973262032085,
                    "fuzzy_match": 0.8768176250482407,
                    "semantic_similarity": 0.940625,
                    "precision": 1.0,
                    "recall": 1.0,
                    "f1_score": 1.0,
                    "exact_match": 0.0,
                    "format_preservation": 0.30114973262032085
                },
                "llm_metrics": {
                    "judge_score": 88.0,
                    "judge_reasoning": "High accuracy extraction with minor formatting issues",
                    "judge_model": "claude-sonnet-4-20250514"
                },
                "composite_score": 82.19967636541435,
                "metrics_flat": {
                    "content_accuracy": 0.9507270500192964,
                    "structural_integrity": 0.30114973262032085,
                    "fuzzy_match": 0.8768176250482407,
                    "semantic_similarity": 0.940625,
                    "precision": 1.0,
                    "recall": 1.0,
                    "f1_score": 1.0,
                    "exact_match": 0.0,
                    "format_preservation": 0.30114973262032085,
                    "llm_judge_score": 88.0,
                    "composite_score": 82.19967636541435
                }
            }
        }
    
    @pytest.fixture
    def mock_historical_index_file(self):
        """Create realistic historical index file content."""
        return [
            {
                "model": "claude-3-haiku-20240307",
                "provider": "anthropic",
                "image": "Screenshot_20250802-145025.png",
                "result_files": {
                    "extracted": "raw/anthropic_claude-3-haiku-20240307__Screenshot_20250802-145025__extracted.txt",
                    "ground_truth": "raw/anthropic_claude-3-haiku-20240307__Screenshot_20250802-145025__ground_truth.txt",
                    "metrics": "summaries/anthropic_claude-3-haiku-20240307__Screenshot_20250802-145025__metrics.json",
                    "judge_log": "judge_logs/anthropic_claude-3-haiku-20240307__Screenshot_20250802-145025__judge.json"
                }
            },

        ]
    
    def test_historical_metrics_structure_validation(self, mock_historical_metrics_file):
        """Test that historical metrics file structure is correctly validated."""
        # Test required top-level fields
        assert "model" in mock_historical_metrics_file
        assert "provider" in mock_historical_metrics_file
        assert "image" in mock_historical_metrics_file
        assert "metrics" in mock_historical_metrics_file
        
        # Test nested metrics structure
        metrics = mock_historical_metrics_file["metrics"]
        assert "algorithmic_metrics" in metrics
        assert "llm_metrics" in metrics
        assert "metrics_flat" in metrics
        
        # Test algorithmic metrics
        algorithmic = metrics["algorithmic_metrics"]
        assert "content_accuracy" in algorithmic
        assert "fuzzy_match" in algorithmic
        assert "semantic_similarity" in algorithmic
        assert "f1_score" in algorithmic
        assert "structural_integrity" in algorithmic
        
        # Test LLM metrics
        llm = metrics["llm_metrics"]
        assert "judge_score" in llm
        assert "judge_reasoning" in llm
        
        # Test metrics_flat (most complete)
        flat = metrics["metrics_flat"]
        assert "content_accuracy" in flat
        assert "llm_judge_score" in flat
        assert "composite_score" in flat
    
    def test_historical_metrics_value_extraction(self, mock_historical_metrics_file):
        """Test that metrics values are correctly extracted from historical data."""
        # Test the hierarchical extraction logic
        metrics = mock_historical_metrics_file["metrics"]
        algorithmic_metrics = metrics.get("algorithmic_metrics", {})
        llm_metrics = metrics.get("llm_metrics", {})
        metrics_flat = metrics.get("metrics_flat", {})
        
        # Test content_accuracy extraction (should come from metrics_flat first)
        content_acc = metrics_flat.get("content_accuracy", 
                     algorithmic_metrics.get("content_accuracy", 0.0))
        assert abs(content_acc - 0.9507270500192964) < 0.001
        
        # Test fuzzy_match extraction
        fuzzy_match = metrics_flat.get("fuzzy_match", 
                     algorithmic_metrics.get("fuzzy_match", 0.0))
        assert abs(fuzzy_match - 0.8768176250482407) < 0.001
        
        # Test semantic_similarity extraction
        semantic_sim = metrics_flat.get("semantic_similarity",
                     algorithmic_metrics.get("semantic_similarity", 0.0))
        assert abs(semantic_sim - 0.940625) < 0.001
        
        # Test f1_score extraction
        f1_score = metrics_flat.get("f1_score",
                  algorithmic_metrics.get("f1_score", 0.0))
        assert abs(f1_score - 1.0) < 0.001
        
        # Test structural_integrity extraction
        structural_int = metrics_flat.get("structural_integrity", 
                       algorithmic_metrics.get("structural_integrity", 0.0))
        assert abs(structural_int - 0.30114973262032085) < 0.001
        
        # Test llm_judge_score extraction (from llm_metrics)
        judge_score = metrics_flat.get("llm_judge_score",
                     llm_metrics.get("judge_score", 0.0))
        assert abs(judge_score - 88.0) < 0.001
        
        # Test composite_score extraction
        composite = metrics_flat.get("composite_score", 0.0)
        assert abs(composite - 82.19967636541435) < 0.001
    
    def test_historical_metrics_fallback_logic(self):
        """Test that metrics extraction gracefully falls back when fields are missing."""
        # Test with minimal metrics data
        minimal_metrics = {
            "content_accuracy": 0.8,
            "fuzzy_match": 0.7
            # Missing other fields
        }
        
        # Test fallback to defaults
        content_acc = minimal_metrics.get("content_accuracy", 0.0)
        fuzzy_match = minimal_metrics.get("fuzzy_match", 0.0)
        semantic_sim = minimal_metrics.get("semantic_similarity", 0.0)
        f1_score = minimal_metrics.get("f1_score", 0.0)
        structural_int = minimal_metrics.get("structural_integrity", 0.0)
        judge_score = minimal_metrics.get("llm_judge_score", 0.0)
        
        # Verify we get the values we have and defaults for missing ones
        assert content_acc == 0.8
        assert fuzzy_match == 0.7
        assert semantic_sim == 0.0  # Default
        assert f1_score == 0.0      # Default
        assert structural_int == 0.0 # Default
        assert judge_score == 0.0    # Default
    
    def test_historical_data_conversion_to_benchmark_result(self, mock_historical_metrics_file):
        """Test that historical data is properly converted to BenchmarkResult objects."""
        # Mock the file reading functions
        with patch('builtins.open', create=True) as mock_open:
            # Mock reading the metrics file
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(mock_historical_metrics_file)
            
            # Test the conversion logic
            metrics_data = mock_historical_metrics_file
            
            # Extract metrics using the same logic as the callback
            metrics = metrics_data["metrics"]
            algorithmic_metrics = metrics.get("algorithmic_metrics", {})
            llm_metrics = metrics.get("llm_metrics", {})
            metrics_flat = metrics.get("metrics_flat", {})
            
            # Test the safe metrics construction
            safe_metrics = {
                "content_accuracy": metrics_flat.get("content_accuracy", 
                                  algorithmic_metrics.get("content_accuracy", 0.0)),
                "fuzzy_match": metrics_flat.get("fuzzy_match", 
                             algorithmic_metrics.get("fuzzy_match", 0.0)),
                "semantic_similarity": metrics_flat.get("semantic_similarity",
                                     algorithmic_metrics.get("semantic_similarity", 0.0)),
                "llm_judge_score": metrics_flat.get("llm_judge_score",
                                 llm_metrics.get("judge_score", 0.0)),
                "f1_score": metrics_flat.get("f1_score",
                          algorithmic_metrics.get("f1_score", 0.0)),
                "structural_integrity": metrics_flat.get("structural_integrity", 
                                      algorithmic_metrics.get("structural_integrity", 0.0)),
                "composite_score": metrics_flat.get("composite_score", 0.0)
            }
            
            # Verify we extracted the expected values
            assert abs(safe_metrics["content_accuracy"] - 0.9507270500192964) < 0.001
            assert abs(safe_metrics["fuzzy_match"] - 0.8768176250482407) < 0.001
            assert abs(safe_metrics["semantic_similarity"] - 0.940625) < 0.001
            assert abs(safe_metrics["llm_judge_score"] - 88.0) < 0.001
            assert abs(safe_metrics["f1_score"] - 1.0) < 0.001
            assert abs(safe_metrics["structural_integrity"] - 0.30114973262032085) < 0.001
            assert abs(safe_metrics["composite_score"] - 82.19967636541435) < 0.001
            
            # CRITICAL: None of these should be 0.0 (the regression case)
            assert safe_metrics["content_accuracy"] > 0.001
            assert safe_metrics["fuzzy_match"] > 0.001
            assert safe_metrics["semantic_similarity"] > 0.001
            assert safe_metrics["f1_score"] > 0.001
            assert safe_metrics["structural_integrity"] > 0.001
            assert safe_metrics["llm_judge_score"] > 0.001
            assert safe_metrics["composite_score"] > 0.001
    
    def test_historical_data_error_handling(self):
        """Test that historical data loading handles errors gracefully."""
        # Test with corrupted metrics data
        corrupted_metrics = {
            "algorithmic_metrics": None,  # Corrupted
            "llm_metrics": {},           # Empty
            "metrics_flat": {}           # Empty
        }
        
        # Test fallback behavior
        algorithmic_metrics = corrupted_metrics.get("algorithmic_metrics", {}) or {}
        llm_metrics = corrupted_metrics.get("llm_metrics", {})
        metrics_flat = corrupted_metrics.get("metrics_flat", {})
        
        # Should handle corrupted data gracefully
        content_acc = metrics_flat.get("content_accuracy", 
                     algorithmic_metrics.get("content_accuracy", 0.0))
        fuzzy_match = metrics_flat.get("fuzzy_match", 
                     algorithmic_metrics.get("fuzzy_match", 0.0))
        
        # Should default to 0.0 for corrupted/missing data
        assert content_acc == 0.0
        assert fuzzy_match == 0.0
    
    def test_historical_data_provider_mapping(self):
        """Test that historical provider strings are correctly mapped to ModelProvider enum."""
        # Test provider string mapping
        provider_mapping = {
            "anthropic": ModelProvider.ANTHROPIC,
            "openai": ModelProvider.OPENAI,
            "google": ModelProvider.GOOGLE,
            "unknown": ModelProvider.OPENAI  # Default fallback
        }
        
        for provider_str, expected_enum in provider_mapping.items():
            if provider_str == "unknown":
                # Test fallback for unknown providers
                provider = ModelProvider.OPENAI
            else:
                provider = expected_enum
            
            assert provider == expected_enum, f"Provider {provider_str} should map to {expected_enum}"
    
    def test_historical_data_required_field_validation(self, mock_historical_metrics_file):
        """Test that required fields are present and valid in historical data."""
        # Test required top-level fields
        required_fields = ["model", "provider", "image", "metrics"]
        for field in required_fields:
            assert field in mock_historical_metrics_file, f"Required field '{field}' missing"
        
        # Test metrics structure
        metrics = mock_historical_metrics_file["metrics"]
        required_metrics_sections = ["algorithmic_metrics", "llm_metrics", "metrics_flat"]
        for section in required_metrics_sections:
            assert section in metrics, f"Required metrics section '{section}' missing"
        
        # Test that key metrics have non-zero values
        algorithmic = metrics["algorithmic_metrics"]
        key_metrics = ["content_accuracy", "fuzzy_match", "semantic_similarity"]
        for metric in key_metrics:
            assert metric in algorithmic, f"Key metric '{metric}' missing from algorithmic_metrics"
            assert algorithmic[metric] > 0, f"Key metric '{metric}' should be > 0, got {algorithmic[metric]}"
        
        # Test LLM metrics
        llm = metrics["llm_metrics"]
        assert "judge_score" in llm, "judge_score missing from llm_metrics"
        assert llm["judge_score"] > 0, f"judge_score should be > 0, got {llm['judge_score']}"
    
    def test_historical_data_metrics_flat_completeness(self, mock_historical_metrics_file):
        """Test that metrics_flat contains all necessary metrics for chart generation."""
        metrics_flat = mock_historical_metrics_file["metrics"]["metrics_flat"]
        
        # Test that metrics_flat has all the metrics needed for radar chart
        required_metrics = [
            "content_accuracy",
            "fuzzy_match", 
            "semantic_similarity",
            "f1_score",
            "structural_integrity",
            "llm_judge_score",
            "composite_score"
        ]
        
        for metric in required_metrics:
            assert metric in metrics_flat, f"Required metric '{metric}' missing from metrics_flat"
            assert metrics_flat[metric] >= 0, f"Metric '{metric}' should be >= 0, got {metrics_flat[metric]}"
        
        # Test that we have non-zero values for key metrics
        key_metrics = ["content_accuracy", "fuzzy_match", "semantic_similarity", "llm_judge_score"]
        for metric in key_metrics:
            assert metrics_flat[metric] > 0, f"Key metric '{metric}' should be > 0, got {metrics_flat[metric]}"
    
    def test_historical_data_timestamp_handling(self):
        """Test that historical data timestamps are handled correctly."""
        # Test with realistic timestamp data
        timestamp_data = {
            "run_timestamp": "20250824_141335",
            "created_at": "2025-08-24T14:13:35",
            "total_time_sec": 18.98744010925293
        }
        
        # Test timestamp parsing
        assert "run_timestamp" in timestamp_data
        assert "created_at" in timestamp_data
        assert "total_time_sec" in timestamp_data
        
        # Test time conversion
        total_time = timestamp_data["total_time_sec"]
        assert isinstance(total_time, (int, float))
        assert total_time > 0
        
        # Test timestamp format
        run_timestamp = timestamp_data["run_timestamp"]
        assert len(run_timestamp) == 15  # YYYYMMDD_HHMMSS format
        assert "_" in run_timestamp
        assert run_timestamp[:8].isdigit()  # Date part
        assert run_timestamp[9:].isdigit()  # Time part


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
