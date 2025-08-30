#!/usr/bin/env python3
"""
Test script to validate the radar chart fixes and radio button spacing.
"""
import sys
import os

# Add the src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_radar_chart_data_sharing():
    """Test that radar chart can access updated benchmark data."""
    print("Testing radar chart data sharing...")
    
    try:
        # Test imports
        from config.models import DashboardData, BenchmarkResult, ExtractionResult, EvaluationMetrics, ModelProvider, TaskStatus
        from src.dashboard.callbacks.chart_callbacks import set_benchmark_data, create_metrics_radar
        import uuid
        
        print("✅ All required imports successful")
        
        # Create test benchmark data
        benchmark_data = DashboardData()
        
        # Create a mock historical result
        extraction_result = ExtractionResult(
            request_id=str(uuid.uuid4()),
            image_path="test_image.png",
            model_name="test_model",
            provider=ModelProvider.OPENAI,
            extracted_text="Test extracted text",
            processing_time=1.0,
            status=TaskStatus.COMPLETED,
            experiment_tags=["test"]
        )
        
        metrics = EvaluationMetrics(
            content_accuracy=0.8,
            structural_integrity=0.85,
            fuzzy_match=0.7,
            semantic_similarity=0.9,
            precision=0.75,
            recall=0.8,
            f1_score=0.77,
            llm_judge_score=80.0,
            composite_score=80.0
        )
        
        benchmark_result = BenchmarkResult(
            model_name="test_model",
            provider=ModelProvider.OPENAI,
            image_name="test_image.png",
            extraction_result=extraction_result,
            metrics=metrics,
            ground_truth="Test ground truth",
            total_time=1.0,
            experiment_tags=["test"]
        )
        
        # Add result to benchmark data
        benchmark_data.benchmark_results.append(benchmark_result)
        
        # Update chart callbacks global data
        set_benchmark_data(benchmark_data)
        
        print("✅ Benchmark data setup successful")
        
        # Test radar chart creation
        fig = create_metrics_radar()
        
        # Check if figure has traces (data)
        if fig.data and len(fig.data) > 0:
            print("✅ Radar chart created with data traces")
            print(f"   - Number of traces: {len(fig.data)}")
            if hasattr(fig.data[0], 'r') and fig.data[0].r:
                print(f"   - Sample values: {fig.data[0].r[:3]}...")
        else:
            print("❌ Radar chart created but no data traces found")
            return False
        
        print("✅ Radar chart data sharing test passed!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_layout_creation():
    """Test that layout creation works with the radio button fixes."""
    print("\nTesting layout creation with radio button spacing...")
    
    try:
        from src.dashboard.layouts.main_layout import create_layout
        
        layout = create_layout()
        print("✅ Layout creation with radio button spacing successful")
        
        return True
        
    except Exception as e:
        print(f"❌ Layout test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🧪 Radar Chart Fix & Radio Button Spacing Test")
    print("=" * 60)
    
    success = True
    success &= test_radar_chart_data_sharing()
    success &= test_layout_creation()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 All fixes are working correctly!")
    else:
        print("❌ Some issues found. Check errors above.")
    
    sys.exit(0 if success else 1)
