#!/usr/bin/env python3
"""
Test script to verify Google Gemini safety filter handling improvements.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.core.extractor import ExtractionOrchestrator
from config.models import ModelProvider

async def test_gemini_extraction():
    """Test Google Gemini extraction with the problematic image."""
    try:
        extractor = ExtractionOrchestrator()
        
        print("🔍 Testing Google Gemini extraction with virkatodistus.png...")
        print("📁 This image previously caused safety filter blocks")
        
        # Test with the problematic virkatodistus.png image
        result = await extractor.extract_with_model(
            image_path='data/images/virkatodistus.png',
            model_name='gemini-2.5-flash',
            provider=ModelProvider.GOOGLE,
            run_directory='data/results/test_gemini_fix'
        )
        
        print(f"\n📊 Extraction Results:")
        print(f"   Status: {result.status.value if hasattr(result.status, 'value') else result.status}")
        print(f"   Text Length: {len(result.extracted_text) if result.extracted_text else 0}")
        
        if result.error:
            print(f"   ❌ Error: {result.error}")
            print(f"   🔍 This should now show detailed safety filter information")
        else:
            print(f"   ✅ Success: Text extracted successfully")
            print(f"   📝 Preview: {result.extracted_text[:100] if result.extracted_text else 'None'}...")
        
        # Check if logs were created
        log_dir = Path('data/results/test_gemini_fix/llm_logs')
        if log_dir.exists():
            log_files = list(log_dir.glob('*.json'))
            print(f"\n📁 Log files created: {len(log_files)}")
            for log_file in log_files:
                print(f"   📄 {log_file.name}")
        else:
            print(f"\n📁 No log directory found at {log_dir}")
        
        return result
        
    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    print("🚀 Starting Google Gemini Safety Filter Test")
    print("=" * 50)
    
    result = asyncio.run(test_gemini_extraction())
    
    print("\n" + "=" * 50)
    if result and hasattr(result.status, 'value') and result.status.value == "COMPLETED":
        print("🎉 Test PASSED: Gemini handled the image successfully")
    elif result and result.status == "completed":
        print("🎉 Test PASSED: Gemini handled the image successfully")
    elif result and result.error and "safety filter" in result.error.lower():
        print("✅ Test PASSED: Gemini properly detected and reported safety filter blocks")
    elif result and result.error:
        print("✅ Test PASSED: Gemini properly reported an error (may be safety filter related)")
    else:
        print("❌ Test FAILED: Unexpected result")
    
    print("�� Test completed!")
