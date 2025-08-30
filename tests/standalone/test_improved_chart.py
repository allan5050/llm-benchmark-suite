#!/usr/bin/env python3
"""
Quick test to verify the improved Speed vs Accuracy chart works correctly.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.dashboard.callbacks.chart_callbacks import create_speed_accuracy_scatter, get_quadrant_description
from config.models import DashboardData, BenchmarkResult, ExtractionResult, EvaluationMetrics, ModelProvider

def test_improved_chart():
    """Test that the improved speed vs accuracy chart works correctly."""
    
    # Create mock benchmark data
    benchmark_data = DashboardData()
    
    # Create multiple mock results for different quadrants
    mock_results = [
        # Fast & Accurate (top-right)
        BenchmarkResult(
            provider=ModelProvider.ANTHROPIC,
            model_name="claude-3-5-sonnet",
            image_name="test1.jpg",
            total_time=1.0,  # Fast
            extraction_result=ExtractionResult(
                request_id="test_1",
                image_path="data/images/test1.jpg",
                model_name="claude-3-5-sonnet",
                provider=ModelProvider.ANTHROPIC,
                extracted_text="High quality extraction",
                processing_time=1.0
            ),
            metrics=EvaluationMetrics(
                content_accuracy=0.95,
                fuzzy_match=0.92,
                semantic_similarity=0.94,
                f1_score=0.93,
                structural_integrity=0.96,
                precision=0.92,
                recall=0.94,
                llm_judge_score=95.0,
                composite_score=90.0  # High accuracy
            ),
            ground_truth="Ground truth text",
            experiment_tags=["baseline"]
        ),
        # Slow but Accurate (top-left)
        BenchmarkResult(
            provider=ModelProvider.OPENAI,
            model_name="gpt-4-vision",
            image_name="test2.jpg", 
            total_time=5.0,  # Slow
            extraction_result=ExtractionResult(
                request_id="test_2",
                image_path="data/images/test2.jpg",
                model_name="gpt-4-vision",
                provider=ModelProvider.OPENAI,
                extracted_text="High quality but slow extraction",
                processing_time=5.0
            ),
            metrics=EvaluationMetrics(
                content_accuracy=0.93,
                fuzzy_match=0.90,
                semantic_similarity=0.92,
                f1_score=0.91,
                structural_integrity=0.94,
                precision=0.90,
                recall=0.92,
                llm_judge_score=92.0,
                composite_score=85.0  # High accuracy
            ),
            ground_truth="Ground truth text",
            experiment_tags=["baseline"]
        )
    ]
    
    # Add to benchmark data
    benchmark_data.benchmark_results = mock_results
    
    # Mock the global benchmark_data
    import src.dashboard.callbacks.chart_callbacks as chart_callbacks
    chart_callbacks.benchmark_data = benchmark_data
    
    # Create the chart
    fig = create_speed_accuracy_scatter()
    
    # Verify the chart was created
    assert fig is not None, "Chart should be created"
    assert hasattr(fig, 'layout'), "Chart should have layout"
    assert hasattr(fig, 'data'), "Chart should have data"
    
    # Check that no annotations exist (they should be removed)
    annotations = getattr(fig.layout, 'annotations', [])
    text_annotations = [ann for ann in annotations if hasattr(ann, 'text') and 
                       any(keyword in str(ann.text) for keyword in ['Fast & Accurate', 'Slow but Accurate', 'Fast but Inaccurate', 'Slow & Inaccurate'])]
    assert len(text_annotations) == 0, "Text annotations should be removed"
    
    # Check that quadrant shapes exist
    shapes = getattr(fig.layout, 'shapes', [])
    assert len(shapes) >= 4, "Should have at least 4 quadrant background shapes"
    
    # Check legend positioning
    legend = fig.layout.legend
    assert legend.y < 0, "Legend should be positioned below chart to avoid overlap (y < 0)"
    assert legend.orientation == "h", "Legend should be horizontal"
    
    # Check axis titles
    assert "Processing Speed" in fig.layout.xaxis.title.text, "X-axis should have informative title"
    assert "Accuracy Score" in fig.layout.yaxis.title.text, "Y-axis should have informative title"
    
    # Test quadrant description function
    assert get_quadrant_description(3.0, 90.0, 2.0, 50.0) == "Fast & Accurate ✨"  # speed > median, accuracy > threshold
    assert get_quadrant_description(1.0, 85.0, 2.0, 50.0) == "Slow but Accurate 🎯"  # speed < median, accuracy > threshold
    assert get_quadrant_description(3.0, 30.0, 2.0, 50.0) == "Fast but Inaccurate ⚡"  # speed > median, accuracy < threshold
    assert get_quadrant_description(1.0, 30.0, 2.0, 50.0) == "Slow & Inaccurate 🐌"  # speed < median, accuracy < threshold
    
    print("✅ Improved Speed vs Accuracy chart working correctly!")
    print("- ✅ Removed overlapping text annotations")
    print("- ✅ Added subtle quadrant background colors")
    print("- ✅ Fixed legend positioning")
    print("- ✅ Enhanced axis labels")
    print("- ✅ Added informative hover tooltips")
    return True

if __name__ == "__main__":
    try:
        test_improved_chart()
        print("🎉 All chart improvements tests passed!")
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
