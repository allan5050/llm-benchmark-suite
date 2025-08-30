import pytest
from dash import html
from src.dashboard.callbacks.tab_callbacks import create_category_scores_display, create_category_scores_chart


class TestCategoryScoresDisplay:
    """Test cases for the category scores display functionality."""
    
    def test_empty_criteria_scores(self):
        """Test handling of empty criteria scores."""
        result = create_category_scores_display({})
        assert "No category scores available" in str(result)
        
        result = create_category_scores_display(None)
        assert "No category scores available" in str(result)
    
    def test_single_category_score(self):
        """Test display of a single category score."""
        criteria_scores = {"accuracy": 95.0}
        result = create_category_scores_display(criteria_scores)
        
        # Should contain the accuracy category
        assert "🎯 Accuracy" in str(result)
        assert "95.0" in str(result)
        assert "success" in str(result)  # Green color for high score
    
    def test_multiple_category_scores(self):
        """Test display of multiple category scores."""
        criteria_scores = {
            "accuracy": 95.0,
            "completeness": 85.0,
            "format": 70.0,
            "readability": 90.0
        }
        result = create_category_scores_display(criteria_scores)
        
        # Should contain all categories
        assert "🎯 Accuracy" in str(result)
        assert "📋 Completeness" in str(result)
        assert "📐 Format & Structure" in str(result)
        assert "📖 Readability" in str(result)
        
        # Should contain all scores
        assert "95.0" in str(result)
        assert "85.0" in str(result)
        assert "70.0" in str(result)
        assert "90.0" in str(result)
    
    def test_score_color_coding(self):
        """Test that scores are color-coded correctly based on value."""
        # High scores (90+) should be green
        high_score_result = create_category_scores_display({"accuracy": 95.0})
        assert "bg-success" in str(high_score_result)
        
        # Medium scores (70-89) should be yellow
        medium_score_result = create_category_scores_display({"accuracy": 75.0})
        assert "bg-warning" in str(medium_score_result)
        
        # Low scores (<60) should be red
        low_score_result = create_category_scores_display({"accuracy": 45.0})
        assert "bg-danger" in str(low_score_result)
    
    def test_unknown_criteria_handling(self):
        """Test handling of unknown criteria names."""
        criteria_scores = {"unknown_criterion": 80.0, "accuracy": 90.0}
        result = create_category_scores_display(criteria_scores)
        
        # Should only show known criteria
        assert "🎯 Accuracy" in str(result)
        assert "unknown_criterion" not in str(result)
    
    def test_score_formatting(self):
        """Test that scores are formatted to one decimal place."""
        criteria_scores = {"accuracy": 87.654}
        result = create_category_scores_display(criteria_scores)
        
        # Should show formatted score
        assert "87.7" in str(result)


class TestCategoryScoresChart:
    """Test cases for the category scores chart functionality."""
    
    def test_empty_criteria_scores_chart(self):
        """Test handling of empty criteria scores for chart."""
        result = create_category_scores_chart({})
        assert "No category scores available for chart" in str(result)
        
        result = create_category_scores_chart(None)
        assert "No category scores available for chart" in str(result)
    
    def test_single_category_chart(self):
        """Test chart creation with single category."""
        criteria_scores = {"accuracy": 95.0}
        result = create_category_scores_chart(criteria_scores)
        
        # Should be a Plotly graph component
        assert "Graph" in str(result)
    
    def test_multiple_categories_chart(self):
        """Test chart creation with multiple categories."""
        criteria_scores = {
            "accuracy": 95.0,
            "completeness": 85.0,
            "format": 70.0
        }
        result = create_category_scores_chart(criteria_scores)
        
        # Should be a Plotly graph component
        assert "Graph" in str(result)
    
    def test_unknown_criteria_chart_handling(self):
        """Test chart handling of unknown criteria names."""
        criteria_scores = {"unknown_criterion": 80.0, "accuracy": 90.0}
        result = create_category_scores_chart(criteria_scores)
        
        # Should still create a chart with known criteria
        assert "Graph" in str(result)
    
    def test_chart_configuration(self):
        """Test that chart has proper configuration."""
        criteria_scores = {"accuracy": 85.0, "completeness": 90.0}
        result = create_category_scores_chart(criteria_scores)
        
        # Should have displayModeBar disabled for cleaner appearance
        assert "displayModeBar" in str(result)
        assert "False" in str(result)
