"""
Integration test for Reading Speed Calculator with Dashboard
"""

import pytest
from pathlib import Path
from src.utils.reading_speed_calculator import ReadingSpeedCalculator


class TestReadingSpeedIntegration:
    """Test reading speed calculator integration with dashboard data."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.calculator = ReadingSpeedCalculator()
        self.ground_truth_dir = Path("data/ground_truth")
    
    def test_ground_truth_file_access(self):
        """Test that ground truth files can be accessed from the expected directory."""
        assert self.ground_truth_dir.exists(), "Ground truth directory should exist"
        
        # Check that we have the expected ground truth files
        txt_files = list(self.ground_truth_dir.glob("*.txt"))
        assert len(txt_files) > 0, "Should have at least one ground truth file"
        
        # Verify specific files exist
        expected_files = [
            "bank_account.txt",
            "virkatodistus.txt", 
            "PXL_20250807_185445018.txt"
        ]
        
        for expected_file in expected_files:
            file_path = self.ground_truth_dir / expected_file
            assert file_path.exists(), f"Expected file {expected_file} should exist"
    
    def test_image_to_ground_truth_mapping(self):
        """Test that image names from benchmark data map to ground truth files."""
        # Test cases from actual benchmark data
        test_mappings = [
            ("PXL_20250807_185445018.jpg", "PXL_20250807_185445018.txt"),
            ("bank_account.png", "bank_account.txt"),
            ("virkatodistus.png", "virkatodistus.png"),
            ("20190317_151433.jpg", "20190317_151433.txt"),
            ("IMG-20250607-WA0000.jpeg", "IMG-20250607-WA0000.txt")
        ]
        
        for image_name, expected_gt_file in test_mappings:
            ground_truth = self.calculator._get_ground_truth_text(
                image_name, self.ground_truth_dir
            )
            assert ground_truth is not None, f"Should find ground truth for {image_name}"
            assert len(ground_truth) > 0, f"Ground truth for {image_name} should not be empty"
    
    def test_benchmark_analysis_with_real_data(self):
        """Test benchmark analysis with mock data that matches real structure."""
        # Mock benchmark data structure similar to what the dashboard provides
        mock_benchmark_data = {
            "benchmark_results": [
                {
                    "image": "PXL_20250807_185445018.jpg",
                    "model_name": "claude-sonnet-4-20250514",
                    "provider": "anthropic",
                    "processing_time": 2.5
                },
                {
                    "image": "bank_account.png",
                    "model_name": "gpt-4o",
                    "provider": "openai", 
                    "processing_time": 1.8
                },
                {
                    "image": "virkatodistus.png",
                    "model_name": "claude-sonnet-4-20250514",
                    "provider": "anthropic",
                    "processing_time": 3.2
                }
            ]
        }
        
        # Analyze the mock data
        analysis_results = self.calculator.analyze_benchmark_results(
            mock_benchmark_data, self.ground_truth_dir
        )
        
        # Should have results for all 3 images
        assert len(analysis_results) == 3, "Should analyze all 3 benchmark results"
        
        # Check that each result has the expected structure
        for result in analysis_results:
            assert "image_name" in result
            assert "model" in result
            assert "provider" in result
            assert "processing_time_seconds" in result
            assert "ground_truth_text" in result
            assert "reading_analysis" in result
            assert "efficiency_metrics" in result
            
            # Check reading analysis has expected fields
            reading = result["reading_analysis"]
            assert "words" in reading
            assert "characters" in reading
            assert "human_time_seconds" in reading
            assert "llm_time_seconds" in reading
            
            # Check efficiency metrics
            efficiency = result["efficiency_metrics"]
            assert "efficiency_ratio" in efficiency
            assert "human_time_saved_seconds" in efficiency
    
    def test_summary_statistics_generation(self):
        """Test that summary statistics are generated correctly from analysis results."""
        # Create mock analysis results
        mock_analysis_results = [
            {
                "reading_analysis": {
                    "human_time_seconds": 30.0,
                    "llm_time_seconds": 2.0
                },
                "processing_time_seconds": 1.5,
                "efficiency_metrics": {
                    "efficiency_ratio": 1.33
                }
            },
            {
                "reading_analysis": {
                    "human_time_seconds": 45.0,
                    "llm_time_seconds": 3.0
                },
                "processing_time_seconds": 2.5,
                "efficiency_metrics": {
                    "efficiency_ratio": 1.2
                }
            }
        ]
        
        summary = self.calculator.generate_summary_statistics(mock_analysis_results)
        
        # Check summary structure
        assert summary["total_images"] == 2
        assert summary["total_human_time_seconds"] == 75.0
        assert summary["total_actual_llm_time_seconds"] == 4.0
        assert summary["overall_speedup"] == 18.75  # 75.0 / 4.0
        assert summary["total_time_saved_seconds"] == 71.0  # 75.0 - 4.0


if __name__ == "__main__":
    pytest.main([__file__])
