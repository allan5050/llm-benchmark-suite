"""
Unit tests for ReadingSpeedCalculator
"""

import pytest
from pathlib import Path
from src.utils.reading_speed_calculator import ReadingSpeedCalculator


class TestReadingSpeedCalculator:
    """Test cases for ReadingSpeedCalculator."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.calculator = ReadingSpeedCalculator()
    
    def test_calculate_reading_time_simple_text(self):
        """Test reading time calculation for simple text."""
        text = "This is a simple test text with exactly ten words."
        
        result = self.calculator.calculate_reading_time(text, "average", "simple_text", "full_workflow", "high")
        
        assert result["words"] == 10
        assert result["characters"] == 50  # Actual character count including spaces
        assert result["human_time_seconds"] > 0
        assert result["llm_time_seconds"] > 0
        assert result["speedup_factor"] == 75  # 15 * 5 (baseline * parallelization)
        assert result["parallelization_factor"] == 5.0
        assert result["workflow_factor"] == 8.0
    
    def test_calculate_reading_time_financial_data(self):
        """Test reading time calculation for financial data with complexity factor."""
        text = "Bank account statement with numbers and financial data."
        
        result = self.calculator.calculate_reading_time(text, "average", "financial_data", "full_workflow", "high")
        
        assert result["words"] == 8
        assert result["human_time_seconds"] > 0
        # Financial data should have higher complexity factor
        assert result["human_time_seconds"] > self.calculator.calculate_reading_time(
            text, "average", "simple_text", "full_workflow", "high"
        )["human_time_seconds"]
    
    def test_calculate_reading_time_empty_text(self):
        """Test reading time calculation for empty text."""
        result = self.calculator.calculate_reading_time("", "average", "simple_text", "full_workflow", "high")
        
        assert result["words"] == 0
        assert result["characters"] == 0
        assert result["human_time_seconds"] == 0
        assert result["llm_time_seconds"] == 0
        assert result["speedup_factor"] == 0
        assert result["parallelization_factor"] == 0
        assert result["workflow_factor"] == 0
    
    def test_different_reading_speeds(self):
        """Test different human reading speeds."""
        text = "This is a test text with exactly ten words for speed testing."
        
        slow_result = self.calculator.calculate_reading_time(text, "slow", "simple_text", "full_workflow", "high")
        fast_result = self.calculator.calculate_reading_time(text, "fast", "simple_text", "full_workflow", "high")
        
        # Slow readers should take longer than fast readers
        assert slow_result["human_time_seconds"] > fast_result["human_time_seconds"]
    
    def test_complexity_factors(self):
        """Test that different complexity factors affect reading time."""
        text = "Test text for complexity factor testing."
        
        simple_result = self.calculator.calculate_reading_time(text, "average", "simple_text", "full_workflow", "high")
        legal_result = self.calculator.calculate_reading_time(text, "average", "legal_documents", "full_workflow", "high")
        
        # Legal documents should take longer due to complexity factor
        assert legal_result["human_time_seconds"] > simple_result["human_time_seconds"]
    
    def test_workflow_factors(self):
        """Test that different workflow types affect human time."""
        text = "Test text for workflow factor testing."
        
        reading_only = self.calculator.calculate_reading_time(text, "average", "simple_text", "reading_only", "high")
        full_workflow = self.calculator.calculate_reading_time(text, "average", "simple_text", "full_workflow", "high")
        
        # Full workflow should take longer than reading only
        assert full_workflow["human_time_seconds"] > reading_only["human_time_seconds"]
    
    def test_parallelization_factors(self):
        """Test that different parallelization levels affect LLM time."""
        text = "Test text for parallelization factor testing."
        
        sequential = self.calculator.calculate_reading_time(text, "average", "simple_text", "full_workflow", "sequential")
        high_parallel = self.calculator.calculate_reading_time(text, "average", "simple_text", "full_workflow", "high")
        
        # High parallelization should be faster than sequential
        assert high_parallel["llm_time_seconds"] < sequential["llm_time_seconds"]
    
    def test_determine_complexity(self):
        """Test automatic complexity determination."""
        # Test financial document detection
        assert self.calculator._determine_complexity("bank_account.png", "bank statement") == "financial_data"
        
        # Test legal document detection
        assert self.calculator._determine_complexity("contract.pdf", "legal terms") == "legal_documents"
        
        # Test forms and tables detection - receipt.jpg should be detected as financial_data first
        # since it contains "receipt" in the filename, but we can test with explicit tab content
        assert self.calculator._determine_complexity("form.jpg", "table data\twith tabs") == "forms_and_tables"
        
        # Test default case
        assert self.calculator._determine_complexity("image.png", "simple text") == "simple_text"
    
    def test_efficiency_metrics(self):
        """Test efficiency metrics calculation."""
        reading_analysis = {
            "llm_time_seconds": 2.0,
            "human_time_seconds": 30.0
        }
        actual_processing_time = 1.5
        
        efficiency = self.calculator._calculate_efficiency_metrics(reading_analysis, actual_processing_time)
        
        assert efficiency["theoretical_llm_time"] == 2.0
        assert efficiency["actual_llm_time"] == 1.5
        assert efficiency["efficiency_ratio"] == 1.33  # 2.0 / 1.5
        assert efficiency["human_time_saved_seconds"] == 28.5  # 30.0 - 1.5
    
    def test_generate_summary_statistics(self):
        """Test summary statistics generation."""
        # Create mock analysis results with efficiency_metrics
        analysis_results = [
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
        
        summary = self.calculator.generate_summary_statistics(analysis_results)
        
        assert summary["total_images"] == 2
        assert summary["total_human_time_seconds"] == 75.0
        assert summary["total_actual_llm_time_seconds"] == 4.0
        assert summary["overall_speedup"] == 18.75  # 75.0 / 4.0
        assert summary["total_time_saved_seconds"] == 71.0  # 75.0 - 4.0
    
    def test_analyze_benchmark_results_empty_data(self):
        """Test analysis with empty benchmark data."""
        empty_data = {}
        results = self.calculator.analyze_benchmark_results(empty_data)
        
        assert results == []
    
    def test_analyze_benchmark_results_no_benchmark_results(self):
        """Test analysis with missing benchmark_results key."""
        incomplete_data = {"other_key": "value"}
        results = self.calculator.analyze_benchmark_results(incomplete_data)
        
        assert results == []
    
    def test_analyze_benchmark_results_missing_image(self):
        """Test analysis with missing image field."""
        incomplete_data = {
            "benchmark_results": [
                {"model_name": "test-model", "provider": "test-provider"}
            ]
        }
        results = self.calculator.analyze_benchmark_results(incomplete_data)
        
        assert results == []
    
    def test_analyze_benchmark_results_missing_processing_time(self):
        """Test analysis with missing processing_time field."""
        incomplete_data = {
            "benchmark_results": [
                {
                    "image": "test.png",
                    "model_name": "test-model",
                    "provider": "test-provider"
                }
            ]
        }
        results = self.calculator.analyze_benchmark_results(incomplete_data)
        
        # Should still work, just with 0 processing time
        # But since there's no ground truth file, it will return empty results
        assert len(results) == 0


if __name__ == "__main__":
    pytest.main([__file__])
