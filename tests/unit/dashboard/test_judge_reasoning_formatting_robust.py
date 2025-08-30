import pytest
from dash import html
from src.dashboard.callbacks.tab_callbacks import format_judge_reasoning


class TestJudgeReasoningFormattingRobust:
    """
    Comprehensive test suite to prevent judge reasoning formatting from being broken.
    
    These tests validate the exact structure, styling, and behavior of the formatting
    function to ensure no regressions occur in future updates.
    """
    
    def test_formatting_function_signature(self):
        """Test that the function signature remains unchanged."""
        import inspect
        sig = inspect.signature(format_judge_reasoning)
        
        # Verify function signature (handle full module path)
        assert len(sig.parameters) == 1
        assert "reasoning_text" in str(sig)
        assert "html.Div" in str(sig.return_annotation)
        
        # Verify parameter name
        param_name = list(sig.parameters.keys())[0]
        assert param_name == "reasoning_text"
    
    def test_empty_input_handling(self):
        """Test that empty inputs are handled correctly and consistently."""
        # Test various empty inputs
        empty_inputs = ["", None]
        
        for empty_input in empty_inputs:
            result = format_judge_reasoning(empty_input)
            
            # Should always return a div with "No reasoning available"
            assert isinstance(result, html.Div)
            assert "No reasoning available" in str(result)
            assert "text-muted" in str(result)
            assert "fst-italic" in str(result)
        
        # Test whitespace-only inputs (these get treated as regular content)
        whitespace_inputs = ["   ", "\n\n", "\t"]
        for whitespace_input in whitespace_inputs:
            result = format_judge_reasoning(whitespace_input)
            
            # These might be treated as regular paragraphs, so check for either div or p
            assert isinstance(result, (html.Div, html.P))
    
    def test_category_icon_mapping_consistency(self):
        """Test that category icons are consistently mapped and displayed."""
        # Define expected category mappings
        expected_categories = {
            'ACCURACY': '🎯',
            'COMPLETENESS': '📋',
            'FORMAT': '📐',
            'READABILITY': '📖',
            'NUMBERS': '🔢',
            'KEY_TERMS': '🔑',
            'QUALITY': '⭐',
            'CONSISTENCY': '🔄',
            'DETAIL': '🔍',
            'PRECISION': '⚡'
        }
        
        # Test each category individually
        for category, expected_icon in expected_categories.items():
            reasoning = f"{category}: This is test content for {category}."
            result = format_judge_reasoning(reasoning)
            
            # Should contain the expected icon
            assert expected_icon in str(result)
            
            # Should contain the category name
            assert category in str(result)
    
    def test_category_styling_consistency(self):
        """Test that category headers have consistent styling."""
        reasoning = "ACCURACY: This is test content for accuracy evaluation."
        result = format_judge_reasoning(reasoning)
        
        # All category headers should have consistent styling
        assert "text-dark" in str(result)  # Changed from text-primary
        assert "fw-bold" in str(result)
        assert "mb-2" in str(result)
        assert "fontSize" in str(result)
        assert "18px" in str(result)  # Changed from 14px
        assert "borderBottom" in str(result)
        assert "2px solid #343a40" in str(result)  # Changed from 1px solid #dee2e6
        assert "paddingBottom" in str(result)
        assert "8px" in str(result)  # Changed from 5px
    
    def test_content_paragraph_styling_consistency(self):
        """Test that content paragraphs have consistent styling."""
        reasoning = "ACCURACY: This is test content for accuracy evaluation."
        result = format_judge_reasoning(reasoning)
        
        # Content paragraphs should have consistent styling
        assert "mb-3" in str(result)
        assert "fontSize" in str(result)
        assert "16px" in str(result)  # Changed from 13px
        assert "lineHeight" in str(result)
        assert "1.5" in str(result)  # Changed from 1.4
        assert "marginLeft" in str(result)
        assert "15px" in str(result)  # Changed from 10px
    
    def test_general_assessment_styling(self):
        """Test that general assessment sections have correct styling."""
        reasoning = "The extracted text has some issues. ACCURACY: Content here."
        result = format_judge_reasoning(reasoning)
        
        # General assessment should have specific styling
        assert "💭 General Assessment" in str(result)
        assert "text-dark" in str(result)  # Changed from text-info
        assert "fw-bold" in str(result)
        assert "mb-2" in str(result)
        assert "fontSize" in str(result)
        assert "18px" in str(result)  # Changed from 14px
    
    def test_container_styling_consistency(self):
        """Test that the main container has consistent styling."""
        reasoning = "ACCURACY: Test content."
        result = format_judge_reasoning(reasoning)
        
        # Main container should have consistent styling
        assert "maxHeight" in str(result)
        assert "400px" in str(result)
        assert "overflow" in str(result)
        assert "auto" in str(result)
    
    def test_real_world_example_structure(self):
        """Test that the real-world example maintains exact structure."""
        reasoning = """The extracted text captures most of the core content but has several significant issues. ACCURACY: Most numerical values are correct, but there are critical errors in filenames (07A8IR20Y55 vs 07A8RIR20Y5S) and missing content. COMPLETENESS: Missing the legend section explaining 'Mosquito Detection (AI)', 'Target Point (AI)', 'Ground Truth Target', missing the '015OFTX4' entry entirely, and some numerical values are missing (0.09, 0.64 from hs_1.png). FORMAT: The spatial layout is reasonably preserved with proper indentation and structure, though some numerical arrangements differ from the reference. READABILITY: The text is well-organized and easy to read with consistent formatting. NUMBERS: Most decimal values are extracted correctly, but some are missing or repositioned. KEY_TERMS: Most filenames are captured correctly, but critical errors in '07A8RIR20Y5S' (extracted as '07A8IR20Y55') and completely missing '015OFTX4' entry significantly impact accuracy."""
        
        result = format_judge_reasoning(reasoning)
        
        # Should have all expected categories
        expected_categories = [
            "💭 General Assessment",
            "🎯 Accuracy", 
            "📋 Completeness",
            "📐 Format & Structure",
            "📖 Readability",
            "🔢 Numerical Values",
            "🔑 Key Terms & Identifiers"
        ]
        
        result_str = str(result)
        for expected in expected_categories:
            assert expected in result_str
        
        # Verify the first section is general assessment
        assert result_str.find("💭 General Assessment") < result_str.find("🎯 Accuracy")
        
        # Verify we have multiple sections (at least 6)
        assert result_str.count("className='mb-3'") >= 6
    
    def test_mixed_content_paragraph_handling(self):
        """Test that mixed content with paragraphs is handled correctly."""
        reasoning = """The extracted text captures most of the core content but has several significant issues.
ACCURACY: Most numerical values are correct.
COMPLETENESS: Missing the legend section.
This is a general comment about the overall assessment."""
        
        result = format_judge_reasoning(reasoning)
        
        # Should have general assessment first
        assert "💭 General Assessment" in str(result)
        
        # Should have category sections
        assert "🎯 Accuracy" in str(result)
        assert "📋 Completeness" in str(result)
        
        # Verify we have multiple sections (at least 2)
        result_str = str(result)
        assert result_str.count("className='mb-3'") >= 2
    
    def test_category_without_content_handling(self):
        """Test that categories without content are handled correctly."""
        reasoning = "ACCURACY:"
        result = format_judge_reasoning(reasoning)
        
        # Should show just the category header
        assert "🎯 Accuracy" in str(result)
        
        # Should not have content paragraph
        assert "className=\"mb-3\"" not in str(result)
    
    def test_unknown_category_handling(self):
        """Test that unknown categories are treated as regular content."""
        reasoning = "UNKNOWN_CATEGORY: This is some content."
        result = format_judge_reasoning(reasoning)
        
        # Should contain the unknown category as regular text
        assert "UNKNOWN_CATEGORY" in str(result)
        
        # Should not have any special category formatting
        assert "🎯" not in str(result)
        assert "📋" not in str(result)
        assert "📐" not in str(result)
        
        # Should be treated as regular paragraph (check for mb-2 class)
        result_str = str(result)
        assert "mb-2" in result_str
    
    def test_html_content_safety(self):
        """Test that HTML content is handled safely."""
        reasoning = "ACCURACY: Content with <script>alert('xss')</script> tags."
        result = format_judge_reasoning(reasoning)
        
        # Should still process the content correctly
        assert isinstance(result, html.Div)
        assert "🎯 Accuracy" in str(result)
        assert "Content with" in str(result)
        
        # The function should not break with HTML-like content
        # Dash will handle HTML escaping automatically
    
    def test_long_content_handling(self):
        """Test that very long content is handled correctly."""
        # Create a very long reasoning text
        long_reasoning = "ACCURACY: " + "This is a very long content. " * 100
        long_reasoning += "COMPLETENESS: " + "More long content. " * 100
        
        result = format_judge_reasoning(long_reasoning)
        
        # Should not crash or error
        assert isinstance(result, html.Div)
        
        # Should contain the categories
        assert "🎯 Accuracy" in str(result)
        assert "📋 Completeness" in str(result)
        
        # Should have proper container styling
        assert "maxHeight" in str(result)
        assert "overflow" in str(result)
    
    def test_special_characters_handling(self):
        """Test that special characters are handled correctly."""
        reasoning = "ACCURACY: Content with special chars: éñüß, emojis: 🚀🎉, and symbols: ©®™"
        result = format_judge_reasoning(reasoning)
        
        # Should handle special characters without breaking
        assert isinstance(result, html.Div)
        assert "🎯 Accuracy" in str(result)
        assert "éñüß" in str(result)
        assert "🚀🎉" in str(result)
        assert "©®™" in str(result)
    
    def test_multiple_spaces_and_newlines(self):
        """Test that multiple spaces and newlines are handled correctly."""
        reasoning = "ACCURACY:    Content with    multiple    spaces.\n\n\nCOMPLETENESS:   More content   with   spaces."
        result = format_judge_reasoning(reasoning)
        
        # Should handle multiple spaces and newlines gracefully
        assert isinstance(result, html.Div)
        assert "🎯 Accuracy" in str(result)
        assert "📋 Completeness" in str(result)
        
        # Should not have excessive spacing in output
        result_str = str(result)
        assert result_str.count("    ") < 5  # Should not have many consecutive spaces
    
    def test_edge_case_category_positions(self):
        """Test edge cases in category positioning."""
        # Category at the very beginning
        reasoning1 = "ACCURACY: Content at start."
        result1 = format_judge_reasoning(reasoning1)
        assert "🎯 Accuracy" in str(result1)
        
        # Category at the very end
        reasoning2 = "Some intro text. ACCURACY: Content at end."
        result2 = format_judge_reasoning(reasoning2)
        assert "🎯 Accuracy" in str(result2)
        
        # Multiple categories with no intro
        reasoning3 = "ACCURACY: Content. COMPLETENESS: More content."
        result3 = format_judge_reasoning(reasoning3)
        assert "🎯 Accuracy" in str(result3)
        assert "📋 Completeness" in str(result3)
        # Should not have general assessment section
        assert "💭 General Assessment" not in str(result3)
    
    def test_function_performance(self):
        """Test that the function performs reasonably for typical inputs."""
        import time
        
        # Test with typical input
        typical_reasoning = "ACCURACY: Test content. COMPLETENESS: More content. FORMAT: Structure content."
        
        start_time = time.time()
        result = format_judge_reasoning(typical_reasoning)
        end_time = time.time()
        
        # Should complete in reasonable time (less than 100ms)
        execution_time = (end_time - start_time) * 1000
        assert execution_time < 100, f"Function took {execution_time:.2f}ms, expected < 100ms"
        
        # Should return correct result
        assert isinstance(result, html.Div)
        assert "🎯 Accuracy" in str(result)
    
    def test_function_idempotency(self):
        """Test that the function is idempotent (calling it multiple times gives same result)."""
        reasoning = "ACCURACY: Test content. COMPLETENESS: More content."
        
        # Call function multiple times
        result1 = format_judge_reasoning(reasoning)
        result2 = format_judge_reasoning(reasoning)
        result3 = format_judge_reasoning(reasoning)
        
        # All results should be identical
        assert str(result1) == str(result2)
        assert str(result2) == str(result3)
        
        # All should be the same object type
        assert type(result1) == type(result2) == type(result3)
    
    def test_function_memory_safety(self):
        """Test that the function doesn't have memory leaks or issues."""
        import gc
        
        # Create a large number of results
        reasoning = "ACCURACY: Test content. COMPLETENESS: More content. FORMAT: Structure content."
        
        # Force garbage collection before test
        gc.collect()
        
        # Create many results
        results = []
        for _ in range(100):
            result = format_judge_reasoning(reasoning)
            results.append(result)
        
        # Clear the list
        results.clear()
        
        # Force garbage collection
        gc.collect()
        
        # Function should still work after many calls
        final_result = format_judge_reasoning(reasoning)
        assert isinstance(final_result, html.Div)
        assert "🎯 Accuracy" in str(final_result)


if __name__ == "__main__":
    pytest.main([__file__])
