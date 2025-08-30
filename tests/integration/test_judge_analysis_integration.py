"""
Integration tests for judge analysis functionality.
"""

import pytest
import json
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from src.dashboard.callbacks.tab_callbacks import (
    get_available_runs,
    load_judge_logs_from_specific_run,
    generate_judge_content,
    create_model_grouped_accordion,
    create_image_grouped_accordion
)


class TestJudgeAnalysisIntegration:
    """Integration tests for judge analysis functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        # Create temporary test directory structure
        self.test_dir = tempfile.mkdtemp()
        self.results_dir = Path(self.test_dir) / "results"
        self.results_dir.mkdir()
        
        # Create test run directory
        self.run_dir = self.results_dir / "run_20250824_110020"
        self.run_dir.mkdir()
        
        # Create judge_logs directory
        self.judge_logs_dir = self.run_dir / "judge_logs"
        self.judge_logs_dir.mkdir()
        
        # Create test judge logs
        self.create_test_judge_logs()
        
        # Create index.json
        self.create_test_index()
    
    def teardown_method(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.test_dir)
    
    def create_test_judge_logs(self):
        """Create test judge log files."""
        # Google Gemini judge log
        gemini_log = {
            "metadata": {
                "provider": "google",
                "model": "gemini-1.5-flash",
                "image": "sample_receipt.jpg",
                "timestamp": "2025-08-24 11:00:20",
                "processing_time": 2.5,
                "judge_model": "gpt-4"
            },
            "inputs": {
                "ground_truth": "Sample Company Ltd\nSample Address\n123 Business Street",
                "extracted_text": "Sample Company Ltd\nSample Address\n123 Business Street"
            },
            "judge_evaluation": {
                "overall_score": 85,
                "reasoning": "Good extraction of company name and address",
                "suggestions": ["Consider extracting more details"]
            },
            "comparison_analysis": {
                "ground_truth_length": 45,
                "extracted_text_length": 45
            }
        }
        
        # Anthropic Claude judge log
        claude_log = {
            "metadata": {
                "provider": "anthropic",
                "model": "claude-3-haiku",
                "image": "sample_receipt.jpg",
                "timestamp": "2025-08-24 11:00:25",
                "processing_time": 3.2,
                "judge_model": "gpt-4"
            },
            "inputs": {
                "ground_truth": "Sample Company Ltd\nSample Address\n123 Business Street",
                "extracted_text": "Sample Company Ltd\nSample Address\n123 Business Street"
            },
            "judge_evaluation": {
                "overall_score": 90,
                "reasoning": "Excellent extraction with high accuracy",
                "suggestions": ["Great job on this extraction"]
            },
            "comparison_analysis": {
                "ground_truth_length": 45,
                "extracted_text_length": 45
            }
        }
        
        # Write judge logs
        with open(self.judge_logs_dir / "google_gemini-1.5-flash__sample_receipt__judge.json", "w") as f:
            json.dump(gemini_log, f)
        
        with open(self.judge_logs_dir / "anthropic_claude-3-haiku__sample_receipt__judge.json", "w") as f:
            json.dump(claude_log, f)
    
    def create_test_index(self):
        """Create test index.json file."""
        index_data = [
            {
                "provider": "google",
                "model": "gemini-1.5-flash",
                "image": "sample_receipt.jpg",
                "result_files": {
                    "judge_log": "judge_logs/google_gemini-1.5-flash__sample_receipt__judge.json"
                }
            },
            {
                "provider": "anthropic",
                "model": "claude-3-haiku",
                "image": "sample_receipt.jpg",
                "result_files": {
                    "judge_log": "judge_logs/anthropic_claude-3-haiku__sample_receipt__judge.json"
                }
            }
        ]
        
        with open(self.run_dir / "index.json", "w") as f:
            json.dump(index_data, f)
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    def test_end_to_end_judge_analysis_flow(self, mock_settings):
        """Test complete end-to-end flow of judge analysis."""
        # Mock settings to point to our test directory
        mock_settings.data.results_dir = self.results_dir
        
        # Test 1: Get available runs
        runs = get_available_runs(limit=1)
        assert len(runs) == 1
        assert runs[0]["value"] == "run_20250824_110020"
        assert "2 evaluations" in runs[0]["label"]
        
        # Test 2: Load judge logs from specific run
        judge_logs = load_judge_logs_from_specific_run("run_20250824_110020")
        assert "run_20250824_110020" in judge_logs
        assert len(judge_logs["run_20250824_110020"]["logs"]) == 2
        
        # Test 3: Generate judge content
        run_data = judge_logs["run_20250824_110020"]
        content = generate_judge_content(run_data, "run_20250824_110020")
        
        # Check that grouping buttons are present
        assert "Group Results By:" in str(content)
        assert "By Model" in str(content)
        assert "By Image" in str(content)
        
        # Check that accordion is created
        assert "judge-results-accordion" in str(content)
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    def test_model_grouping_integration(self, mock_settings):
        """Test model grouping functionality integration."""
        mock_settings.data.results_dir = self.results_dir
        
        # Load judge logs
        judge_logs = load_judge_logs_from_specific_run("run_20250824_110020")
        run_data = judge_logs["run_20250824_110020"]
        
        # Test model grouping
        model_accordion = create_model_grouped_accordion(run_data, "run_20250824_110020")
        
        # Should have 2 model groups (Google and Anthropic)
        assert len(model_accordion) == 2
        
        # Check Google model group
        google_group = next(item for item in model_accordion if "google:gemini-1.5-flash" in str(item.title))
        assert "1 images, avg: 85.0/100" in str(google_group.title)
        
        # Check Anthropic model group
        anthropic_group = next(item for item in model_accordion if "anthropic:claude-3-haiku" in str(item.title))
        assert "1 images, avg: 90.0/100" in str(anthropic_group.title)
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    def test_image_grouping_integration(self, mock_settings):
        """Test image grouping functionality integration."""
        mock_settings.data.results_dir = self.results_dir
        
        # Load judge logs
        judge_logs = load_judge_logs_from_specific_run("run_20250824_110020")
        run_data = judge_logs["run_20250824_110020"]
        
        # Test image grouping
        image_accordion = create_image_grouped_accordion(run_data, "run_20250824_110020")
        
        # Should have 1 image group (same image, different models)
        assert len(image_accordion) == 1
        
        # Check image group
        image_group = image_accordion[0]
        assert "sample_receipt.jpg (2 models, avg: 87.5/100)" in str(image_group.title)
        
        # Check that model headers are included
        content_str = str(image_group.children[0])
        assert "🤖 Model: google:gemini-1.5-flash" in content_str
        assert "🤖 Model: anthropic:claude-3-haiku" in content_str
        
        # Check that judge scores are displayed
        assert "Judge Score: 85.0/100" in content_str
        assert "Judge Score: 90.0/100" in content_str
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    def test_text_display_integration(self, mock_settings):
        """Test that text is displayed without truncation."""
        mock_settings.data.results_dir = self.results_dir
        
        # Load judge logs
        judge_logs = load_judge_logs_from_specific_run("run_20250824_110020")
        run_data = judge_logs["run_20250824_110020"]
        
        # Test model grouping to check text display
        model_accordion = create_model_grouped_accordion(run_data, "run_20250824_110020")
        
        # Get content string
        content_str = str(model_accordion[0].children[0])
        
        # Check that full text is displayed (no ellipses)
        assert "Sample Company Ltd\\nSample Address\\n123 Business Street" in content_str
        assert "..." not in content_str
        
        # Check that both ground truth and extracted text are present
        assert "✅ Ground Truth" in content_str
        assert "🔍 Extracted Text" in content_str
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    def test_error_handling_integration(self, mock_settings):
        """Test error handling in the integration flow."""
        mock_settings.data.results_dir = self.results_dir
        
        # Test with non-existent run
        judge_logs = load_judge_logs_from_specific_run("nonexistent_run")
        assert judge_logs == {}
        
        # Test with run that has no judge logs
        empty_run_dir = self.results_dir / "run_empty"
        empty_run_dir.mkdir()
        
        with open(empty_run_dir / "index.json", "w") as f:
            json.dump([], f)
        
        judge_logs = load_judge_logs_from_specific_run("run_empty")
        # Empty runs with no judge logs return empty dict
        assert judge_logs == {}
        
        # Test content generation with empty logs
        # Empty runs return empty dict, so we test with empty data
        empty_data = {"logs": {}}
        content = generate_judge_content(empty_data, "run_empty")
        assert "No judge logs found in this run" in str(content)


class TestJudgeAnalysisDataIntegrity:
    """Test data integrity in judge analysis."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.test_dir = tempfile.mkdtemp()
        self.results_dir = Path(self.test_dir) / "results"
        self.results_dir.mkdir()
        
        # Create test run directory
        self.run_dir = self.results_dir / "run_20250824_110020"
        self.run_dir.mkdir()
        
        # Create judge_logs directory
        self.judge_logs_dir = self.run_dir / "judge_logs"
        self.judge_logs_dir.mkdir()
    
    def teardown_method(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.test_dir)
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    def test_malformed_judge_log_handling(self, mock_settings):
        """Test handling of malformed judge log files."""
        mock_settings.data.results_dir = self.results_dir
        
        # Create malformed judge log
        malformed_log = "This is not valid JSON"
        with open(self.judge_logs_dir / "malformed_judge.json", "w") as f:
            f.write(malformed_log)
        
        # Create index with malformed log reference
        index_data = [
            {
                "provider": "google",
                "model": "gemini-1.5-flash",
                "image": "test.jpg",
                "result_files": {
                    "judge_log": "judge_logs/malformed_judge.json"
                }
            }
        ]
        
        with open(self.run_dir / "index.json", "w") as f:
            json.dump(index_data, f)
        
        # Test that malformed logs are handled gracefully
        judge_logs = load_judge_logs_from_specific_run("run_20250824_110020")
        
        # Should not crash, but may not load the malformed log
        assert "run_20250824_110020" in judge_logs
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    def test_missing_file_handling(self, mock_settings):
        """Test handling of missing files referenced in index."""
        mock_settings.data.results_dir = self.results_dir
        
        # Create index with reference to non-existent judge log
        index_data = [
            {
                "provider": "google",
                "model": "gemini-1.5-flash",
                "image": "test.jpg",
                "result_files": {
                    "judge_log": "judge_logs/nonexistent_judge.json"
                }
            }
        ]
        
        with open(self.run_dir / "index.json", "w") as f:
            json.dump(index_data, f)
        
        # Test that missing files are handled gracefully
        judge_logs = load_judge_logs_from_specific_run("run_20250824_110020")
        
        # Should not crash, but may not load the missing file
        assert "run_20250824_110020" in judge_logs


if __name__ == "__main__":
    pytest.main([__file__])
