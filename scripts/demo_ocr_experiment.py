#!/usr/bin/env python3
"""
OCR Experiment Demonstration Script

This script demonstrates how to test and compare OCR preprocessing vs baseline performance
to clearly show whether OCR helps improve LLM text extraction.
"""

import asyncio
import logging
from pathlib import Path
import sys

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from src.core.extractor import ExtractionOrchestrator
from config.models import BatchBenchmarkRequest, ModelProvider
from config.settings import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def run_ocr_comparison_demo():
    """Run a demonstration comparing OCR vs non-OCR performance."""
    print("OCR Experiment Demonstration")
    print("=" * 60)
    print("This demo will show you how to compare OCR preprocessing vs baseline performance")
    print("to determine whether OCR helps improve LLM text extraction accuracy.")
    print()
    
    # Initialize the orchestrator
    orchestrator = ExtractionOrchestrator()
    
    # Get available models
    client = orchestrator.client
    available = client.get_available_models()
    
    if not available:
        print("[ERROR] No models available for testing")
        return
    
    # Use first available model for demo
    provider = list(available.keys())[0]
    model = available[provider][0]
    
    # Get test images
    images = list(settings.data.images_dir.glob("*.png")) + list(settings.data.images_dir.glob("*.jpg"))
    if not images:
        print("[ERROR] No test images found")
        return
    
    # Use first 2 images for demo
    test_images = [str(img) for img in images[:2]]
    
    print(f"Testing Model: {provider}:{model}")
    print(f"Test Images: {[Path(img).name for img in test_images]}")
    print()
    
    # Test 1: Baseline (No OCR)
    print("Test 1: Baseline Performance (No OCR)")
    print("-" * 50)
    
    baseline_request = BatchBenchmarkRequest(
        models=[{"provider": provider, "name": model}],
        image_paths=test_images,
        parallel_execution=False,
        enable_ocr_experiment=False,
        enable_two_pass_experiment=False,
        experiment_tags=["baseline"]
    )
    
    baseline_results = await orchestrator.run_batch_benchmark(baseline_request, use_judge=True)
    
    # Display baseline results
    for result in baseline_results:
        print(f"  Image: {Path(result.image_name).name}")
        print(f"  Composite Score: {result.metrics.composite_score:.2f}/100")
        print(f"  F1 Score: {result.metrics.f1_score:.3f}")
        print(f"  Processing Time: {result.total_time:.2f}s")
        print(f"  Experiment Tags: {result.experiment_tags}")
        print()
    
    # Test 2: With OCR Preprocessing
    print("Test 2: OCR Preprocessing Performance")
    print("-" * 50)
    
    ocr_request = BatchBenchmarkRequest(
        models=[{"provider": provider, "name": model}],
        image_paths=test_images,
        parallel_execution=False,
        enable_ocr_experiment=True,
        enable_two_pass_experiment=False,
        experiment_tags=["ocr_preprocessing"]
    )
    
    ocr_results = await orchestrator.run_batch_benchmark(ocr_request, use_judge=True)
    
    # Display OCR results
    for result in ocr_results:
        print(f"  Image: {Path(result.image_name).name}")
        print(f"  Composite Score: {result.metrics.composite_score:.2f}/100")
        print(f"  F1 Score: {result.metrics.f1_score:.3f}")
        print(f"  Processing Time: {result.total_time:.2f}s")
        print(f"  Experiment Tags: {result.experiment_tags}")
        
        # Show OCR details
        if result.extraction_result.ocr_text:
            print(f"  OCR Text Length: {len(result.extraction_result.ocr_text)} chars")
            print(f"  OCR Confidence: {result.extraction_result.ocr_confidence:.2f}")
            print(f"  OCR Processing Time: {result.extraction_result.ocr_processing_time:.2f}s")
        print()
    
    # Performance Comparison
    print("📈 Performance Comparison")
    print("=" * 60)
    
    baseline_scores = [r.metrics.composite_score for r in baseline_results]
    ocr_scores = [r.metrics.composite_score for r in ocr_results]
    
    baseline_avg = sum(baseline_scores) / len(baseline_scores)
    ocr_avg = sum(ocr_scores) / len(ocr_scores)
    
    print(f"Baseline Average Score: {baseline_avg:.2f}/100")
    print(f"OCR Preprocessing Average Score: {ocr_avg:.2f}/100")
    
    if ocr_avg > baseline_avg:
        improvement = ((ocr_avg - baseline_avg) / baseline_avg) * 100
        print(f"[OK] OCR IMPROVES performance by {improvement:.1f}%")
    elif ocr_avg < baseline_avg:
        degradation = ((baseline_avg - ocr_avg) / baseline_avg) * 100
        print(f"[WARN] OCR DEGRADES performance by {degradation:.1f}%")
    else:
        print(f"[INFO] OCR has NO EFFECT on performance")
    
    print()
    
    # Timing Analysis
    print("⏱️ Timing Analysis")
    print("-" * 30)
    
    baseline_times = [r.total_time for r in baseline_results]
    ocr_times = [r.total_time for r in ocr_results]
    
    baseline_avg_time = sum(baseline_times) / len(baseline_times)
    ocr_avg_time = sum(ocr_times) / len(ocr_times)
    
    print(f"Baseline Average Time: {baseline_avg_time:.2f}s")
    print(f"OCR Preprocessing Average Time: {ocr_avg_time:.2f}s")
    
    if ocr_avg_time > baseline_avg_time:
        time_increase = ((ocr_avg_time - baseline_avg_time) / baseline_avg_time) * 100
        print(f"⏰ OCR adds {time_increase:.1f}% processing time")
    else:
        time_decrease = ((baseline_avg_time - ocr_avg_time) / baseline_avg_time) * 100
        print(f"⚡ OCR reduces time by {time_decrease:.1f}%")
    
    print()
    
    # Recommendations
    print("💡 Recommendations")
    print("=" * 30)
    
    if ocr_avg > baseline_avg + 5:  # Significant improvement
        print("[OK] Use OCR preprocessing - it significantly improves accuracy")
        if ocr_avg_time < baseline_avg_time * 1.2:  # Time increase < 20%
            print("   OCR also maintains reasonable processing speed")
        else:
            print("   Consider the trade-off between accuracy and speed")
    elif ocr_avg < baseline_avg - 5:  # Significant degradation
        print("[WARN] Avoid OCR preprocessing - it degrades performance")
    else:
        print("[INFO] OCR has minimal impact - use based on specific requirements")
    
    print()
    print("🎯 To run this comparison in the dashboard:")
    print("1. Open http://127.0.0.1:8050 in your browser")
    print("2. Select the same model and images")
    print("3. Run baseline test (OCR disabled)")
    print("4. Run OCR test (OCR enabled)")
    print("5. Compare results in the Experiment Analysis tab")
    print("6. View OCR vs Baseline charts for visual comparison")


async def main():
    """Main demonstration function."""
    print("LLM Optimizer - OCR Experiment Demo")
    print("=" * 60)
    
    try:
        await run_ocr_comparison_demo()
        print("[OK] Demo completed successfully!")
    except Exception as e:
        print(f"[ERROR] Demo failed: {e}")
        logger.error(f"Demo error: {e}", exc_info=True)


if __name__ == "__main__":
    asyncio.run(main())
