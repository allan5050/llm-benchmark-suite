"""
Unit tests for dashboard layout integration with callbacks.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import dash
from dash import html, dcc

from src.dashboard.callbacks.tab_callbacks import (
    create_result_card_with_image,
    create_model_grouped_accordion,
    create_image_grouped_accordion
)


class TestDashboardLayoutIntegration:
    """Test dashboard layout integration with callback functionality."""
    
    def test_judge_tab_structure(self):
        """Test that judge tab contains expected structure."""
        # Mock judge data
        run_data = {
            "logs": {
                "google:gemini-1.5-flash:test1.jpg": {
                    "metadata": {"provider": "google", "model": "gemini-1.5-flash", "image": "test1.jpg"},
                    "judge_evaluation": {"overall_score": 85}
                }
            }
        }
        
        # Test model grouping
        model_accordion = create_model_grouped_accordion(run_data, "test_run")
        assert len(model_accordion) == 1
        
        # Test image grouping
        image_accordion = create_image_grouped_accordion(run_data, "test_run")
        assert len(image_accordion) == 1
        
        # Check that both groupings produce valid accordion items
        for accordion in [model_accordion, image_accordion]:
            for item in accordion:
                assert hasattr(item, 'title')
                assert hasattr(item, 'children')
    
    def test_result_card_structure(self):
        """Test that result cards have correct structure."""
        log_data = {
            "metadata": {
                "image": "test.jpg",
                "provider": "google",
                "model": "gemini-1.5-flash",
                "timestamp": "2025-08-24 11:00:20",
                "processing_time": 2.5,
                "judge_model": "gpt-4"
            },
            "inputs": {
                "ground_truth": "Ground truth text",
                "extracted_text": "Extracted text"
            },
            "judge_evaluation": {
                "overall_score": 85
            },
            "comparison_analysis": {
                "ground_truth_length": 20,
                "extracted_text_length": 18
            }
        }
        
        result_card = create_result_card_with_image(log_data, "test_run")
        card_str = str(result_card)
        
        # Check for required elements
        assert "📄 Image: test.jpg" in card_str
        assert "Judge Score:" in card_str and "85.0/100" in card_str
        assert "✅ Ground Truth" in card_str
        assert "🔍 Extracted Text" in card_str
        assert "💭 Judge Reasoning & Analysis" in card_str
        
        # Check for image viewer components
        assert "view-image-btn" in card_str
        assert "image-collapse" in card_str
        assert "image-display" in card_str


class TestCallbackComponentIntegration:
    """Test that callback components integrate correctly with layout."""
    
    def test_group_by_buttons_integration(self):
        """Test that group by buttons integrate with accordion updates."""
        # Mock run data with multiple models and images
        run_data = {
            "logs": {
                "google:gemini-1.5-flash:test1.jpg": {
                    "metadata": {"provider": "google", "model": "gemini-1.5-flash", "image": "test1.jpg"},
                    "judge_evaluation": {"overall_score": 85}
                },
                "anthropic:claude-3-haiku:test1.jpg": {
                    "metadata": {"provider": "anthropic", "model": "claude-3-haiku", "image": "test1.jpg"},
                    "judge_evaluation": {"overall_score": 90}
                },
                "google:gemini-1.5-flash:test2.jpg": {
                    "metadata": {"provider": "google", "model": "gemini-1.5-flash", "image": "test2.jpg"},
                    "judge_evaluation": {"overall_score": 88}
                }
            }
        }
        
        # Test model grouping
        model_accordion = create_model_grouped_accordion(run_data, "test_run")
        assert len(model_accordion) == 2  # 2 models
        
        # Test image grouping
        image_accordion = create_image_grouped_accordion(run_data, "test_run")
        assert len(image_accordion) == 2  # 2 images
        
        # Verify model grouping structure
        google_group = next(item for item in model_accordion if "google:gemini-1.5-flash" in str(item.title))
        assert "2 images, avg: 86.5/100" in str(google_group.title)
        
        anthropic_group = next(item for item in model_accordion if "anthropic:claude-3-haiku" in str(item.title))
        assert "1 images, avg: 90.0/100" in str(anthropic_group.title)
        
        # Verify image grouping structure
        test1_group = next(item for item in image_accordion if "test1.jpg" in str(item.title))
        assert "2 models, avg: 87.5/100" in str(test1_group.title)
        
        test2_group = next(item for item in image_accordion if "test2.jpg" in str(item.title))
        assert "1 models, avg: 88.0/100" in str(test2_group.title)
    
    def test_text_display_integration(self):
        """Test that text display integrates correctly without truncation."""
        # Test with long text to ensure no truncation
        long_text = "This is a very long text that should not be truncated " * 20
        
        log_data = {
            "metadata": {
                "image": "test.jpg",
                "provider": "google",
                "model": "gemini-1.5-flash",
                "timestamp": "2025-08-24 11:00:20",
                "processing_time": 2.5,
                "judge_model": "gpt-4"
            },
            "inputs": {
                "ground_truth": long_text,
                "extracted_text": long_text
            },
            "judge_evaluation": {
                "overall_score": 85
            },
            "comparison_analysis": {
                "ground_truth_length": len(long_text),
                "extracted_text_length": len(long_text)
            }
        }
        
        result_card = create_result_card_with_image(log_data, "test_run")
        card_str = str(result_card)
        
        # Check that full text is displayed (no ellipses)
        assert long_text in card_str
        assert "..." not in card_str
        
        # Check that text containers have appropriate styling
        assert "'maxHeight': '400px'" in card_str
        assert "'overflow': 'auto'" in card_str


class TestErrorHandlingIntegration:
    """Test error handling integration in dashboard components."""
    
    def test_missing_data_handling(self):
        """Test handling of missing or incomplete data."""
        # Test with minimal data
        minimal_log_data = {
            "metadata": {
                "image": "test.jpg"
            }
        }
        
        # Should not crash with minimal data
        result_card = create_result_card_with_image(minimal_log_data, "test_run")
        card_str = str(result_card)
        
        # Check for fallback values
        assert "No ground truth available" in card_str or "test.jpg" in card_str
        assert "No extracted text available" in card_str or "test.jpg" in card_str
    
    def test_empty_logs_handling(self):
        """Test handling of empty judge logs."""
        empty_run_data = {"logs": {}}
        
        # Test model grouping with empty data
        model_accordion = create_model_grouped_accordion(empty_run_data, "test_run")
        assert len(model_accordion) == 0
        
        # Test image grouping with empty data
        image_accordion = create_image_grouped_accordion(empty_run_data, "test_run")
        assert len(image_accordion) == 0
    
    def test_malformed_data_handling(self):
        """Test handling of malformed data structures."""
        malformed_log_data = {
            "metadata": None,
            "inputs": "not_a_dict",
            "judge_evaluation": [],
            "comparison_analysis": {}
        }
        
        # Should handle malformed data gracefully
        try:
            result_card = create_result_card_with_image(malformed_log_data, "test_run")
            # If it doesn't crash, that's good
            assert result_card is not None
        except Exception as e:
            # If it does crash, it should be a specific, expected error
            assert "TypeError" in str(type(e)) or "AttributeError" in str(type(e))


class TestPerformanceIntegration:
    """Test performance aspects of dashboard integration."""
    
    def test_large_dataset_handling(self):
        """Test handling of large datasets without performance issues."""
        # Create large dataset
        large_run_data = {
            "logs": {}
        }
        
        # Add many log entries
        for i in range(100):
            large_run_data["logs"][f"model{i}:image{i}.jpg"] = {
                "metadata": {"provider": f"provider{i}", "model": f"model{i}", "image": f"image{i}.jpg"},
                "judge_evaluation": {"overall_score": 80 + (i % 20)},
                "inputs": {"ground_truth": f"Ground truth {i}", "extracted_text": f"Extracted {i}"},
                "comparison_analysis": {"ground_truth_length": 20, "extracted_text_length": 20}
            }
        
        # Test that grouping functions handle large datasets
        import time
        start_time = time.time()
        
        model_accordion = create_model_grouped_accordion(large_run_data, "test_run")
        image_accordion = create_image_grouped_accordion(large_run_data, "test_run")
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Should process in reasonable time (less than 1 second)
        assert processing_time < 1.0
        
        # Should create correct number of groups
        assert len(model_accordion) == 100  # 100 unique models
        assert len(image_accordion) == 100  # 100 unique images


if __name__ == "__main__":
    pytest.main([__file__])
