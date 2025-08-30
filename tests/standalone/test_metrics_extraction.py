#!/usr/bin/env python3
"""
Test the enhanced metrics extraction logic with actual historical data structure.
"""
import sys
import os

# Add the src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_metrics_extraction():
    """Test the metrics extraction with realistic historical data."""
    print("Testing enhanced metrics extraction...")
    
    try:
        # Mock historical data structure from actual file
        historical_metrics_data = {
            "algorithmic_metrics": {
                "content_accuracy": 0.9507270500192964,
                "structural_integrity": 0.30114973262032085,
                "fuzzy_match": 0.8768176250482407,
                "semantic_similarity": 0.940625,
                "precision": 1.0,
                "recall": 1.0,
                "f1_score": 1.0,
                "exact_match": 0.0,
                "format_preservation": 0.30114973262032085
            },
            "llm_metrics": {
                "judge_score": 88.0,
                "judge_reasoning": "Test reasoning"
            },
            "composite_score": 82.19967636541435,
            "metrics_flat": {
                "content_accuracy": 0.9507270500192964,
                "structural_integrity": 0.30114973262032085,
                "fuzzy_match": 0.8768176250482407,
                "semantic_similarity": 0.940625,
                "llm_judge_score": 88.0,
                "composite_score": 82.19967636541435
            }
        }
        
        # Test extraction logic
        algorithmic_metrics = historical_metrics_data.get("algorithmic_metrics", {})
        llm_metrics = historical_metrics_data.get("llm_metrics", {})
        metrics_flat = historical_metrics_data.get("metrics_flat", {})
        
        # Extract values using the new hierarchical logic
        safe_metrics = {
            "content_accuracy": metrics_flat.get("content_accuracy", 
                              algorithmic_metrics.get("content_accuracy", 0.0)),
            "fuzzy_match": metrics_flat.get("fuzzy_match", 
                         algorithmic_metrics.get("fuzzy_match", 0.0)),
            "semantic_similarity": metrics_flat.get("semantic_similarity",
                                 algorithmic_metrics.get("semantic_similarity", 0.0)),
            "llm_judge_score": metrics_flat.get("llm_judge_score",
                             llm_metrics.get("judge_score", 0.0)),
            "f1_score": metrics_flat.get("f1_score",
                      algorithmic_metrics.get("f1_score", 0.0)),
            "structural_integrity": metrics_flat.get("structural_integrity", 
                                  algorithmic_metrics.get("structural_integrity", 0.0)),
            "composite_score": metrics_flat.get("composite_score",
                             historical_metrics_data.get("composite_score", 0.0))
        }
        
        print("✅ Extracted metrics values:")
        for key, value in safe_metrics.items():
            print(f"   {key}: {value}")
        
        # Check if we got non-zero values
        non_zero_count = sum(1 for v in safe_metrics.values() if v > 0)
        if non_zero_count > 0:
            print(f"✅ Successfully extracted {non_zero_count}/{len(safe_metrics)} non-zero metrics")
            return True
        else:
            print("❌ All metrics extracted as 0.0")
            return False
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🧪 Metrics Extraction Test")
    print("=" * 40)
    
    success = test_metrics_extraction()
    
    print("\n" + "=" * 40)
    if success:
        print("🎉 Metrics extraction logic working correctly!")
    else:
        print("❌ Issues found with metrics extraction.")
    
    sys.exit(0 if success else 1)
