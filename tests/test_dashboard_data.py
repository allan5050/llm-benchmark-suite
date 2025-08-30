"""
Test script to understand dashboard data loading
"""

import json
from pathlib import Path

def test_dashboard_data_loading():
    """Test how dashboard data is loaded and transformed."""
    
    # Load the raw index.json file
    index_file = Path("data/results/run_20250825_221337/index.json")
    with open(index_file, 'r') as f:
        raw_data = json.load(f)
    
    print("📊 Raw Index Data Structure:")
    print(f"Type: {type(raw_data)}")
    print(f"Length: {len(raw_data)}")
    print(f"First item keys: {list(raw_data[0].keys())}")
    
    # Show first few items
    for i in range(min(3, len(raw_data))):
        item = raw_data[i]
        print(f"\nItem {i}:")
        print(f"  Model: {item.get('model')}")
        print(f"  Provider: {item.get('provider')}")
        print(f"  Image: {item.get('image')}")
        print(f"  Result files: {list(item.get('result_files', {}).keys())}")
    
    # Check if metrics files contain processing time
    print("\n🔍 Checking Metrics Files for Processing Time:")
    for i in range(min(3, len(raw_data))):
        item = raw_data[i]
        metrics_file = Path("data/results/run_20250825_221337") / item['result_files']['metrics']
        
        if metrics_file.exists():
            with open(metrics_file, 'r') as f:
                metrics = json.load(f)
            
            print(f"\nMetrics for {item['image']}:")
            print(f"  Total time (sec): {metrics.get('total_time_sec')}")
            print(f"  API cost (USD): {metrics.get('api_cost_usd')}")
            print(f"  Model: {metrics.get('model')}")
            print(f"  Provider: {metrics.get('provider')}")
        else:
            print(f"\nMetrics file not found: {metrics_file}")
    
    # Simulate what the dashboard might be doing
    print("\n🔄 Simulating Dashboard Data Transformation:")
    
    # Create a mock dashboard data structure
    dashboard_data = []
    for item in raw_data:
        # Load metrics for processing time
        metrics_file = Path("data/results/run_20250825_221337") / item['result_files']['metrics']
        processing_time = 0
        
        if metrics_file.exists():
            with open(metrics_file, 'r') as f:
                metrics = json.load(f)
            processing_time = metrics.get('total_time_sec', 0)
        
        # Transform to dashboard format
        dashboard_item = {
            'image_name': item['image'],
            'model_name': item['model'],
            'provider': item['provider'],
            'total_time': processing_time,
            'extraction_result': 'mock',  # Placeholder
            'metrics': 'mock',           # Placeholder
            'ground_truth': 'mock',      # Placeholder
            'api_cost': 0,               # Placeholder
            'experiment_tags': [],       # Placeholder
            'experiment_config': {}      # Placeholder
        }
        dashboard_data.append(dashboard_item)
    
    print(f"Transformed {len(dashboard_data)} items")
    print(f"First transformed item keys: {list(dashboard_data[0].keys())}")
    
    # Test the reading speed calculator with this data
    print("\n🧪 Testing Reading Speed Calculator:")
    try:
        from src.utils.reading_speed_calculator import ReadingSpeedCalculator
        
        calculator = ReadingSpeedCalculator()
        
        # Create the format expected by the calculator
        benchmark_dict = {
            "benchmark_results": dashboard_data
        }
        
        # Analyze the data
        analysis_results = calculator.analyze_benchmark_results(
            benchmark_dict,
            ground_truth_dir=Path("data/ground_truth")
        )
        
        print(f"✅ Analysis successful! Found {len(analysis_results)} results")
        
        # Show first result
        if analysis_results:
            first_result = analysis_results[0]
            print(f"\nFirst analysis result:")
            print(f"  Image: {first_result['image_name']}")
            print(f"  Model: {first_result['model']}")
            print(f"  Provider: {first_result['provider']}")
            print(f"  Processing time: {first_result['processing_time_seconds']}s")
            print(f"  Words: {first_result['reading_analysis']['words']}")
            print(f"  Human time: {first_result['reading_analysis']['human_time_seconds']}s")
            print(f"  LLM time: {first_result['reading_analysis']['llm_time_seconds']}s")
        
    except Exception as e:
        print(f"❌ Error testing reading speed calculator: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_dashboard_data_loading()
