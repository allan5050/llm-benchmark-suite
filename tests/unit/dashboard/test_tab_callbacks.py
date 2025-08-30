"""
Unit tests for tab callbacks functionality.
"""

import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import pandas as pd

from src.dashboard.callbacks.tab_callbacks import (
    get_available_runs,
    load_judge_logs_from_runs,
    create_result_card_with_image,
    create_model_grouped_accordion,
    create_image_grouped_accordion,
    generate_judge_content,
    load_judge_logs_from_specific_run,
    encode_image_to_base64
)


class TestGetAvailableRuns:
    """Test get_available_runs function."""
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    @patch('src.dashboard.callbacks.tab_callbacks.Path')
    def test_get_available_runs_success(self, mock_path, mock_settings):
        """Test successful retrieval of available runs."""
        # Mock settings
        mock_settings.data.results_dir = Path("/fake/results")
        
        # Mock directory structure
        mock_run_dir1 = Mock()
        mock_run_dir1.name = "run_20250824_110020"
        mock_run_dir1.stat.return_value.st_mtime = 1000
        
        mock_run_dir2 = Mock()
        mock_run_dir2.name = "run_20250824_105957"
        mock_run_dir2.stat.return_value.st_mtime = 999
        
        mock_judge_logs_dir1 = Mock()
        mock_judge_logs_dir1.exists.return_value = True
        mock_judge_logs_dir1.glob.return_value = ["judge1.json", "judge2.json"]
        
        mock_judge_logs_dir2 = Mock()
        mock_judge_logs_dir2.exists.return_value = True
        mock_judge_logs_dir2.glob.return_value = ["judge3.json"]
        
        mock_index_file1 = Mock()
        mock_index_file1.exists.return_value = True
        
        mock_index_file2 = Mock()
        mock_index_file2.exists.return_value = True
        
        # Set up the mock to handle division operations
        mock_run_dir1.__truediv__ = Mock()
        mock_run_dir1.__truediv__.side_effect = lambda x: {
            "judge_logs": mock_judge_logs_dir1,
            "index.json": mock_index_file1
        }[x]
        
        mock_run_dir2.__truediv__ = Mock()
        mock_run_dir2.__truediv__.side_effect = lambda x: {
            "judge_logs": mock_judge_logs_dir2,
            "index.json": mock_index_file2
        }[x]
        
        mock_path.return_value.iterdir.return_value = [mock_run_dir1, mock_run_dir2]
        mock_path.return_value.exists.return_value = True
        
        # Test
        result = get_available_runs(limit=2)
        
        # Assertions
        assert len(result) == 2
        assert result[0]["value"] == "run_20250824_110020"
        assert result[0]["label"] == "2025-08-24 11:00:20 (2 evaluations)"
        assert result[1]["value"] == "run_20250824_105957"
        assert result[1]["label"] == "2025-08-24 10:59:57 (1 evaluations)"
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    @patch('src.dashboard.callbacks.tab_callbacks.Path')
    def test_get_available_runs_no_directory(self, mock_path, mock_settings):
        """Test behavior when results directory doesn't exist."""
        mock_settings.data.results_dir = Path("/fake/results")
        mock_path.return_value.exists.return_value = False
        
        result = get_available_runs()
        assert result == []
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    @patch('src.dashboard.callbacks.tab_callbacks.Path')
    def test_get_available_runs_malformed_timestamp(self, mock_path, mock_settings):
        """Test handling of malformed timestamps."""
        mock_settings.data.results_dir = Path("/fake/results")
        
        mock_run_dir = Mock()
        mock_run_dir.name = "run_invalid_timestamp"
        mock_run_dir.stat.return_value.st_mtime = 1000
        
        mock_judge_logs_dir = Mock()
        mock_judge_logs_dir.exists.return_value = True
        mock_judge_logs_dir.glob.return_value = ["judge1.json"]
        
        mock_index_file = Mock()
        mock_index_file.exists.return_value = True
        
        # Set up the mock to handle division operations
        mock_run_dir.__truediv__ = Mock()
        mock_run_dir.__truediv__.side_effect = lambda x: {
            "judge_logs": mock_judge_logs_dir,
            "index.json": mock_index_file
        }[x]
        
        mock_path.return_value.iterdir.return_value = [mock_run_dir]
        mock_path.return_value.exists.return_value = True
        
        result = get_available_runs(limit=1)
        
        assert len(result) == 1
        assert result[0]["value"] == "run_invalid_timestamp"
        assert "Raw timestamp" in result[0]["label"]


class TestLoadJudgeLogsFromRuns:
    """Test load_judge_logs_from_runs function."""
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    @patch('src.dashboard.callbacks.tab_callbacks.Path')
    def test_load_judge_logs_from_runs_success(self, mock_path, mock_settings):
        """Test successful loading of judge logs from runs."""
        mock_settings.data.results_dir = Path("/fake/results")
        
        # Mock run directory
        mock_run_dir = Mock()
        mock_run_dir.name = "run_20250824_110020"
        
        mock_judge_logs_dir = Mock()
        mock_judge_logs_dir.exists.return_value = True
        
        mock_index_file = Mock()
        mock_index_file.exists.return_value = True
        mock_index_file.read_text.return_value = json.dumps([
            {
                "provider": "google",
                "model": "gemini-1.5-flash",
                "image": "test.jpg",
                "result_files": {
                    "judge_log": "judge_logs/google_gemini-1.5-flash__test__judge.json"
                }
            }
        ])
        
        mock_judge_log_path = Mock()
        mock_judge_log_path.exists.return_value = True
        mock_judge_log_path.read_text.return_value = json.dumps({
            "metadata": {"provider": "google", "model": "gemini-1.5-flash"},
            "inputs": {"ground_truth": "test", "extracted_text": "test"},
            "judge_evaluation": {"overall_score": 85}
        })
        
        # Set up the mock to handle division operations
        mock_run_dir.__truediv__ = Mock()
        mock_run_dir.__truediv__.side_effect = lambda x: {
            "judge_logs": mock_judge_logs_dir,
            "index.json": mock_index_file,
            "judge_logs/google_gemini-1.5-flash__test__judge.json": mock_judge_log_path
        }[x]
        
        mock_path.return_value.iterdir.return_value = [mock_run_dir]
        mock_path.return_value.exists.return_value = True
        
        result = load_judge_logs_from_runs(limit=1)
        
        assert "run_20250824_110020" in result
        assert len(result["run_20250824_110020"]["logs"]) == 1
        assert "google:gemini-1.5-flash:test.jpg" in result["run_20250824_110020"]["logs"]


class TestCreateResultCardWithImage:
    """Test create_result_card_with_image function."""
    
    def test_create_result_card_with_image_success(self):
        """Test successful creation of result card."""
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
        
        result = create_result_card_with_image(log_data, "test_run")
        
        # Check that the result card contains expected elements
        result_str = str(result)
        assert "📄 Image: test.jpg" in result_str
        assert "Judge Score:" in result_str and "85.0/100" in result_str
        assert "✅ Ground Truth" in result_str
        assert "🔍 Extracted Text" in result_str
        assert "Ground truth text" in result_str
        assert "Extracted text" in result_str


class TestCreateModelGroupedAccordion:
    """Test create_model_grouped_accordion function."""
    
    def test_create_model_grouped_accordion_success(self):
        """Test successful creation of model grouped accordion."""
        run_data = {
            "logs": {
                "google:gemini-1.5-flash:test1.jpg": {
                    "metadata": {"provider": "google", "model": "gemini-1.5-flash"},
                    "judge_evaluation": {"overall_score": 85}
                },
                "google:gemini-1.5-flash:test2.jpg": {
                    "metadata": {"provider": "google", "model": "gemini-1.5-flash"},
                    "judge_evaluation": {"overall_score": 90}
                }
            }
        }
        
        result = create_model_grouped_accordion(run_data, "test_run")
        
        assert len(result) == 1
        assert "🤖 google:gemini-1.5-flash (2 images, avg: 87.5/100)" in str(result[0].title)


class TestCreateImageGroupedAccordion:
    """Test create_image_grouped_accordion function."""
    
    def test_create_image_grouped_accordion_success(self):
        """Test successful creation of image grouped accordion."""
        run_data = {
            "logs": {
                "google:gemini-1.5-flash:test1.jpg": {
                    "metadata": {"provider": "google", "model": "gemini-1.5-flash", "image": "test1.jpg"},
                    "judge_evaluation": {"overall_score": 85}
                },
                "anthropic:claude-3-haiku:test1.jpg": {
                    "metadata": {"provider": "anthropic", "model": "claude-3-haiku", "image": "test1.jpg"},
                    "judge_evaluation": {"overall_score": 90}
                }
            }
        }
        
        result = create_image_grouped_accordion(run_data, "test_run")
        
        assert len(result) == 1
        assert "🖼️ test1.jpg (2 models, avg: 87.5/100)" in str(result[0].title)
        
        # Check that model headers are included
        content_str = str(result[0].children[0])
        assert "🤖 Model: google:gemini-1.5-flash" in content_str
        assert "🤖 Model: anthropic:claude-3-haiku" in content_str


class TestGenerateJudgeContent:
    """Test generate_judge_content function."""
    
    def test_generate_judge_content_success(self):
        """Test successful generation of judge content."""
        run_data = {
            "logs": {
                "google:gemini-1.5-flash:test1.jpg": {
                    "metadata": {"provider": "google", "model": "gemini-1.5-flash", "image": "test1.jpg"},
                    "judge_evaluation": {"overall_score": 85}
                }
            }
        }
        
        result = generate_judge_content(run_data, "test_run")
        
        # Check that grouping buttons are included
        assert "Group Results By:" in str(result)
        assert "By Model" in str(result)
        assert "By Image" in str(result)
        
        # Check that accordion is created
        assert "judge-results-accordion" in str(result)
    
    def test_generate_judge_content_no_logs(self):
        """Test behavior when no judge logs are available."""
        run_data = {"logs": {}}
        
        result = generate_judge_content(run_data, "test_run")
        
        assert "No judge logs found in this run" in str(result)


class TestLoadJudgeLogsFromSpecificRun:
    """Test load_judge_logs_from_specific_run function."""
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    @patch('src.dashboard.callbacks.tab_callbacks.Path')
    def test_load_judge_logs_from_specific_run_success(self, mock_path, mock_settings):
        """Test successful loading of judge logs from specific run."""
        mock_settings.data.results_dir = Path("/fake/results")
        
        mock_run_dir = Mock()
        mock_run_dir.exists.return_value = True
        
        mock_judge_logs_dir = Mock()
        mock_judge_logs_dir.exists.return_value = True
        
        mock_index_file = Mock()
        mock_index_file.exists.return_value = True
        mock_index_file.read_text.return_value = json.dumps([
            {
                "provider": "google",
                "model": "gemini-1.5-flash",
                "image": "test.jpg",
                "result_files": {
                    "judge_log": "judge_logs/google_gemini-1.5-flash__test__judge.json"
                }
            }
        ])
        
        mock_judge_log_path = Mock()
        mock_judge_log_path.exists.return_value = True
        mock_judge_log_path.read_text.return_value = json.dumps({
            "metadata": {"provider": "google", "model": "gemini-1.5-flash"},
            "inputs": {"ground_truth": "test", "extracted_text": "test"},
            "judge_evaluation": {"overall_score": 85}
        })
        
        # Set up the mock to handle division operations
        mock_run_dir.__truediv__ = Mock()
        mock_run_dir.__truediv__.side_effect = lambda x: {
            "judge_logs": mock_judge_logs_dir,
            "index.json": mock_index_file,
            "judge_logs/google_gemini-1.5-flash__test__judge.json": mock_judge_log_path
        }[x]
        
        mock_path.return_value.__truediv__.return_value = mock_run_dir
        
        result = load_judge_logs_from_specific_run("run_20250824_110020")
        
        assert "run_20250824_110020" in result
        assert len(result["run_20250824_110020"]["logs"]) == 1
    
    @patch('src.dashboard.callbacks.tab_callbacks.settings')
    @patch('src.dashboard.callbacks.tab_callbacks.Path')
    def test_load_judge_logs_from_specific_run_not_found(self, mock_path, mock_settings):
        """Test behavior when run directory doesn't exist."""
        mock_settings.data.results_dir = Path("/fake/results")
        
        mock_run_dir = Mock()
        mock_run_dir.exists.return_value = False
        
        mock_path.return_value.__truediv__.return_value = mock_run_dir
        
        result = load_judge_logs_from_specific_run("nonexistent_run")
        
        assert result == {}


class TestEncodeImageToBase64:
    """Test encode_image_to_base64 function."""
    
    @patch('builtins.open')
    def test_encode_image_to_base64_success(self, mock_open):
        """Test successful image encoding."""
        mock_file = Mock()
        mock_file.read.return_value = b"fake_image_data"
        mock_open.return_value.__enter__.return_value = mock_file
        
        result = encode_image_to_base64(Path("fake_image.jpg"))
        
        assert result == "ZmFrZV9pbWFnZV9kYXRh"  # base64 of "fake_image_data"
    
    @patch('builtins.open')
    def test_encode_image_to_base64_file_error(self, mock_open):
        """Test behavior when file cannot be opened."""
        mock_open.side_effect = FileNotFoundError("File not found")
        
        result = encode_image_to_base64(Path("nonexistent_image.jpg"))
        
        assert result == ""


if __name__ == "__main__":
    pytest.main([__file__])
