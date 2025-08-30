#!/usr/bin/env python3
"""
Test script for OCR Experiment System

This script tests the OCR experiment functionality to ensure it works correctly.
"""

import asyncio
import logging
from pathlib import Path
import sys

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from src.utils.ocr_experiment_manager import OCRExperimentManager
from config.settings import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_ocr_experiment():
    """Test the OCR experiment manager."""
    print("🧪 Testing OCR Experiment System")
    print("=" * 50)
    
    # Initialize OCR experiment manager
    ocr_manager = OCRExperimentManager()
    
    # Test configuration
    print(f"✅ OCR Experiment Manager initialized")
    print(f"   OCR Enabled: {ocr_manager.enable_ocr}")
    print(f"   Confidence Threshold: {ocr_manager.confidence_threshold}")
    print(f"   Language: {ocr_manager.language}")
    
    # Test experiment summary
    summary = ocr_manager.get_experiment_summary()
    print(f"\n📋 Experiment Summary:")
    for key, value in summary.items():
        print(f"   {key}: {value}")
    
    # Test OCR experiment on a sample image (if available)
    sample_images = list(Path("data/images").glob("*.png")) + list(Path("data/images").glob("*.jpg"))
    
    if sample_images:
        test_image = str(sample_images[0])
        print(f"\n🔍 Testing OCR on: {Path(test_image).name}")
        
        try:
            result = await ocr_manager.run_ocr_experiment(test_image, ["test"])
            print(f"   OCR Text Length: {len(result.get('ocr_text', ''))}")
            print(f"   OCR Confidence: {result.get('ocr_confidence', 0):.2f}")
            print(f"   Processing Time: {result.get('ocr_processing_time', 0):.2f}s")
            print(f"   Experiment Tags: {result.get('experiment_tags', [])}")
            
            if result.get('ocr_text'):
                print(f"   OCR Text Preview: {result['ocr_text'][:100]}...")
                
        except Exception as e:
            print(f"   ❌ OCR test failed: {e}")
    else:
        print("\n⚠️  No sample images found in data/images/")
        print("   Please add some PNG/JPG images to test OCR functionality")
    
    # Test prompt enhancement
    print(f"\n📝 Testing Prompt Enhancement:")
    base_prompt = "Extract text from this image"
    ocr_text = "Sample OCR text for testing"
    ocr_confidence = 0.85
    
    enhanced_prompt = ocr_manager.create_enhanced_prompt(base_prompt, ocr_text, ocr_confidence)
    print(f"   Base Prompt Length: {len(base_prompt)}")
    print(f"   Enhanced Prompt Length: {len(enhanced_prompt)}")
    print(f"   Enhancement Ratio: {len(enhanced_prompt) / len(base_prompt):.1f}x")
    
    print(f"\n✅ OCR Experiment System test completed!")


def test_configuration():
    """Test that the experiment configuration is loaded correctly."""
    print("\n⚙️  Testing Experiment Configuration")
    print("=" * 50)
    
    print(f"   OCR Experiment Enabled: {settings.experiment.enable_ocr_experiment}")
    print(f"   OCR Confidence Threshold: {settings.experiment.ocr_confidence_threshold}")
    print(f"   OCR Language: {settings.experiment.ocr_language}")
    print(f"   Two-Pass Experiment Enabled: {settings.experiment.enable_two_pass_experiment}")
    print(f"   Default Experiment Tags: {settings.experiment.experiment_tags}")
    
    print(f"✅ Configuration test completed!")


async def main():
    """Main test function."""
    print("🚀 LLM Optimizer - OCR Experiment System Test")
    print("=" * 60)
    
    # Test configuration
    test_configuration()
    
    # Test OCR experiment manager
    await test_ocr_experiment()
    
    print("\n🎉 All tests completed!")
    print("\nTo run the full system:")
    print("1. Ensure you have API keys configured in .env")
    print("2. Add test images to data/images/")
    print("3. Run: python main.py")
    print("4. Enable OCR preprocessing in the dashboard")


if __name__ == "__main__":
    asyncio.run(main())
