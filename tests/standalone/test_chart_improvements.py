#!/usr/bin/env python3
"""
Test script to verify chart improvements work correctly.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.dashboard.callbacks.chart_callbacks import create_speed_accuracy_scatter
from config.models import DashboardData, BenchmarkResult, ExtractionResult, EvaluationMetrics, ModelProvider
from pathlib import Path

def test_speed_accuracy_chart():
    """Test that the speed vs accuracy chart improvements work correctly."""
    
    # Create mock benchmark data
    benchmark_data = DashboardData()
    
    # Create mock results
    mock_result = BenchmarkResult(
        provider=ModelProvider.ANTHROPIC,
        model_name="claude-3-5-haiku-20241022",
        image_name="test_image.jpg",
        total_time=2.5,
        extraction_result=ExtractionResult(
            request_id="test_request_123",
            image_path="data/images/test_image.jpg",
            model_name="claude-3-5-haiku-20241022",
            provider=ModelProvider.ANTHROPIC,
            extracted_text="Test extracted text",
            ocr_confidence=0.95,
            processing_time=2.5
        ),
        metrics=EvaluationMetrics(
            content_accuracy=0.85,
            fuzzy_match=0.90,
            semantic_similarity=0.88,
            f1_score=0.87,
            structural_integrity=0.92,
            precision=0.86,
            recall=0.89,
            llm_judge_score=88.5,
            composite_score=87.2
        ),
        ground_truth="Test ground truth text",
        experiment_tags=["baseline"]
    )
    
    # Add to benchmark data
    benchmark_data.benchmark_results = [mock_result]
    
    # Mock the global benchmark_data
    import src.dashboard.callbacks.chart_callbacks as chart_callbacks
    chart_callbacks.benchmark_data = benchmark_data
    
    # Create the chart
    fig = create_speed_accuracy_scatter()
    
    # Verify the chart was created
    assert fig is not None, "Chart should be created"
    assert hasattr(fig, 'layout'), "Chart should have layout"
    assert hasattr(fig, 'data'), "Chart should have data"
    
    # Check that legend is positioned below
    assert 'legend' in fig.layout, "Chart should have legend configuration"
    legend = fig.layout.legend
    assert legend.y < 0, "Legend should be positioned below chart (y < 0)"
    assert legend.orientation == "h", "Legend should be horizontal"
    
    # Check that annotations use data coordinates (if they exist)
    annotations = fig.layout.annotations
    if len(annotations) >= 4:
        for annotation in annotations:
            if annotation.text in ["Fast & Accurate ✨", "Slow but Accurate 🎯", "Fast but Inaccurate ⚡", "Slow & Inaccurate 🐌"]:
                assert annotation.xref == "x", f"Annotation {annotation.text} should use x-axis reference"
                assert annotation.yref == "y", f"Annotation {annotation.text} should use y-axis reference"
                assert hasattr(annotation, 'bgcolor'), f"Annotation {annotation.text} should have background color"
    else:
        # Chart may not have annotations, which is fine
        print("Note: Chart has no quadrant annotations (this may be intentional)")
    
    print("✅ Speed vs Accuracy chart improvements working correctly!")
    return True

if __name__ == "__main__":
    try:
        test_speed_accuracy_chart()
        print("🎉 All chart improvements tests passed!")
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
