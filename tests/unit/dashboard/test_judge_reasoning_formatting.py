import pytest
from dash import html
from src.dashboard.callbacks.tab_callbacks import format_judge_reasoning


class TestJudgeReasoningFormatting:
    """Test cases for the judge reasoning formatting functionality."""
    
    def test_empty_reasoning(self):
        """Test handling of empty or None reasoning text."""
        result = format_judge_reasoning("")
        assert "No reasoning available" in str(result)
        
        result = format_judge_reasoning(None)
        assert "No reasoning available" in str(result)
    
    def test_no_categories_found(self):
        """Test formatting when no category indicators are found."""
        reasoning = "This is a simple paragraph without any category indicators."
        result = format_judge_reasoning(reasoning)
        
        # Should return a div containing a paragraph
        assert isinstance(result, html.Div)
        assert reasoning in str(result)
    
    def test_single_category_formatting(self):
        """Test formatting of a single category section."""
        reasoning = "ACCURACY: Most numerical values are correct, but there are critical errors in filenames."
        result = format_judge_reasoning(reasoning)
        
        # Should return a div with formatted sections
        assert isinstance(result, html.Div)
        assert "🎯 Accuracy" in str(result)
        assert "Most numerical values are correct" in str(result)
    
    def test_multiple_categories_formatting(self):
        """Test formatting of multiple category sections."""
        reasoning = """ACCURACY: Most numerical values are correct.
COMPLETENESS: Missing the legend section.
FORMAT: The spatial layout is reasonably preserved."""
        
        result = format_judge_reasoning(reasoning)
        
        # Should return a div with multiple formatted sections
        assert isinstance(result, html.Div)
        assert "🎯 Accuracy" in str(result)
        assert "📋 Completeness" in str(result)
        assert "📐 Format & Structure" in str(result)
    
    def test_mixed_content_formatting(self):
        """Test formatting of mixed content with categories and general text."""
        reasoning = """The extracted text captures most of the core content but has several significant issues.
ACCURACY: Most numerical values are correct.
COMPLETENESS: Missing the legend section.
This is a general comment about the overall assessment."""
        
        result = format_judge_reasoning(reasoning)
        
        # Should return a div with mixed content
        assert isinstance(result, html.Div)
        assert "💭 General Assessment" in str(result)
        assert "🎯 Accuracy" in str(result)
        assert "📋 Completeness" in str(result)
    
    def test_category_without_content(self):
        """Test handling of categories without content."""
        reasoning = "ACCURACY:"
        result = format_judge_reasoning(reasoning)
        
        # Should show just the category header
        assert isinstance(result, html.Div)
        assert "🎯 Accuracy" in str(result)
    
    def test_real_world_example(self):
        """Test with the real-world example from the user."""
        reasoning = """The extracted text captures most of the core content but has several significant issues. ACCURACY: Most numerical values are correct, but there are critical errors in filenames (07A8IR20Y55 vs 07A8RIR20Y5S) and missing content. COMPLETENESS: Missing the legend section explaining 'Mosquito Detection (AI)', 'Target Point (AI)', 'Ground Truth Target', missing the '015OFTX4' entry entirely, and some numerical values are missing (0.09, 0.64 from hs_1.png). FORMAT: The spatial layout is reasonably preserved with proper indentation and structure, though some numerical arrangements differ from the reference. READABILITY: The text is well-organized and easy to read with consistent formatting. NUMBERS: Most decimal values are extracted correctly, but some are missing or repositioned. KEY_TERMS: Most filenames are captured correctly, but critical errors in '07A8RIR20Y5S' (extracted as '07A8IR20Y55') and completely missing '015OFTX4' entry significantly impact accuracy."""
        
        result = format_judge_reasoning(reasoning)
        
        # Should return a div with multiple formatted sections
        assert isinstance(result, html.Div)
        assert "🎯 Accuracy" in str(result)
        assert "📋 Completeness" in str(result)
        assert "📐 Format & Structure" in str(result)
        assert "📖 Readability" in str(result)
        assert "🔢 Numerical Values" in str(result)
        assert "🔑 Key Terms & Identifiers" in str(result)
    
    def test_unknown_category_handling(self):
        """Test handling of unknown category indicators."""
        reasoning = "UNKNOWN_CATEGORY: This is some content."
        result = format_judge_reasoning(reasoning)

        # Should treat as regular content since it's not in our known categories
        assert isinstance(result, html.Div)
        # Should contain the unknown category as regular text (not specially formatted)
        assert "UNKNOWN_CATEGORY" in str(result)
        # Should not have any special category formatting (no icons, no special styling)
        assert "🎯" not in str(result)
        assert "📋" not in str(result)
    
    def test_html_escaping(self):
        """Test that HTML content is properly handled."""
        reasoning = "ACCURACY: Content with <script>alert('xss')</script> tags."
        result = format_judge_reasoning(reasoning)
        
        # Dash automatically escapes HTML, so the content should be safe
        # The function should still process the content correctly
        assert isinstance(result, html.Div)
        assert "🎯 Accuracy" in str(result)
        # The content should be processed and formatted, even if it contains HTML-like text
        assert "Content with" in str(result)


if __name__ == "__main__":
    pytest.main([__file__])
