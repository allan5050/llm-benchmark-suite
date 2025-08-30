"""
test_setup.py

Quick test script to verify the installation and run basic benchmarks.
Run this before the live demo to ensure everything works.
"""

import asyncio
import sys
import logging
from pathlib import Path
from typing import List, Dict
import json

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import settings
from config.models import (
    BatchBenchmarkRequest,
    ModelProvider
)
from src.core.llm_client import UnifiedLLMClient
from src.core.extractor import ExtractionOrchestrator
from src.evaluation.metrics import ExtractionMetrics
from src.evaluation.judge import LLMJudge


class SetupTestRunner:
    """Test runner for verifying setup and functionality."""
    
    def __init__(self):
        """Initialize test runner."""
        self.logger = logging.getLogger(__name__)
        self.passed_tests = []
        self.failed_tests = []
        
    def test_api_keys(self) -> bool:
        """Test that at least one API key is configured."""
        print("\n📝 Testing API Keys...")
        
        has_key = False
        providers = []
        
        if settings.llm.anthropic_api_key:
            providers.append("Anthropic")
            has_key = True
            
        if settings.llm.openai_api_key:
            providers.append("OpenAI")
            has_key = True
            
        if settings.llm.google_api_key:
            providers.append("Google")
            has_key = True
            
        if has_key:
            print(f"  ✅ Found API keys for: {', '.join(providers)}")
            self.passed_tests.append("API Keys")
            return True
        else:
            print("  ❌ No API keys found")
            self.failed_tests.append("API Keys")
            return False
    
    def test_llm_client(self) -> bool:
        """Test LLM client initialization."""
        print("\n📝 Testing LLM Client...")
        
        try:
            client = UnifiedLLMClient()
            models = client.get_available_models()
            
            total_models = sum(len(m) for m in models.values())
            print(f"  ✅ Client initialized with {total_models} models")
            
            for provider, model_list in models.items():
                print(f"     {provider}: {len(model_list)} models")
                
            self.passed_tests.append("LLM Client")
            return True
            
        except Exception as e:
            print(f"  ❌ Client initialization failed: {e}")
            self.failed_tests.append("LLM Client")
            return False
    
    def test_metrics(self) -> bool:
        """Test metrics calculation."""
        print("\n📝 Testing Metrics Calculator...")
        
        try:
            calculator = ExtractionMetrics()
            
            # Test with sample data
            extracted = "Hello World\nThis is a test."
            ground_truth = "Hello World\nThis is a test."
            
            metrics = calculator.calculate_all_metrics(extracted, ground_truth)
            
            print(f"  ✅ Metrics calculated successfully")
            print(f"     Exact match: {metrics['exact_match']}")
            print(f"     Fuzzy match: {metrics['fuzzy_match']:.2f}")
            
            self.passed_tests.append("Metrics")
            return True
            
        except Exception as e:
            print(f"  ❌ Metrics calculation failed: {e}")
            self.failed_tests.append("Metrics")
            return False
    
    def test_data_directories(self) -> bool:
        """Test data directory structure."""
        print("\n📝 Testing Data Directories...")
        
        all_exist = True
        
        dirs = {
            "Images": settings.data.images_dir,
            "Ground Truth": settings.data.ground_truth_dir,
            "Results": settings.data.results_dir,
            "Cache": settings.data.cache_dir
        }
        
        for name, path in dirs.items():
            if path.exists():
                print(f"  ✅ {name}: {path}")
            else:
                print(f"  ⚠️  {name}: Creating {path}")
                path.mkdir(parents=True, exist_ok=True)
                
        self.passed_tests.append("Data Directories")
        return True
    
    async def test_extraction(self) -> bool:
        """Test actual extraction with a model."""
        print("\n📝 Testing Text Extraction...")
        
        try:
            # Get first available model
            client = UnifiedLLMClient()
            models = client.get_available_models()
            
            if not models:
                print("  ❌ No models available")
                self.failed_tests.append("Extraction")
                return False
            
            provider = list(models.keys())[0]
            model = models[provider][0]
            
            print(f"  Using {provider}:{model}")
            
            # Create test image if needed
            test_image = settings.data.images_dir / "test_image.png"
            if not test_image.exists():
                self._create_test_image(test_image)
            
            # Run extraction
            orchestrator = ExtractionOrchestrator()
            result = await orchestrator.extract_with_model(
                image_path=str(test_image),
                model_name=model,
                provider=ModelProvider(provider)
            )
            
            if result.status.value == "completed":
                print(f"  ✅ Extraction successful")
                print(f"     Time: {result.processing_time:.2f}s")
                print(f"     Text preview: {result.extracted_text[:50]}...")
                self.passed_tests.append("Extraction")
                return True
            else:
                print(f"  ❌ Extraction failed: {result.error}")
                self.failed_tests.append("Extraction")
                return False
                
        except Exception as e:
            print(f"  ❌ Extraction test failed: {e}")
            self.failed_tests.append("Extraction")
            return False
    
    async def test_benchmark(self) -> bool:
        """Test full benchmark pipeline."""
        print("\n📝 Testing Benchmark Pipeline...")
        
        try:
            client = UnifiedLLMClient()
            models = client.get_available_models()
            
            if not models:
                print("  ❌ No models available")
                self.failed_tests.append("Benchmark")
                return False
            
            # Use first available model
            provider = list(models.keys())[0]
            model = models[provider][0]
            
            # Create test data
            test_image = settings.data.images_dir / "test_benchmark.png"
            if not test_image.exists():
                self._create_test_image(test_image)
            
            ground_truth = "TEST\nBenchmark Image\n123"
            
            # Save ground truth
            gt_path = settings.data.ground_truth_dir / "test_benchmark.txt"
            gt_path.write_text(ground_truth)
            
            # Run benchmark
            orchestrator = ExtractionOrchestrator()
            result = await orchestrator.benchmark_single(
                model_name=model,
                provider=ModelProvider(provider),
                image_path=str(test_image),
                ground_truth=ground_truth,
                use_judge=False  # Skip judge for speed
            )
            
            print(f"  ✅ Benchmark completed")
            print(f"     Model: {result.model_name}")
            print(f"     Composite Score: {result.metrics.composite_score:.2f}")
            print(f"     F1 Score: {result.metrics.f1_score:.3f}")
            print(f"     Total Time: {result.total_time:.2f}s")
            
            self.passed_tests.append("Benchmark")
            return True
            
        except Exception as e:
            print(f"  ❌ Benchmark test failed: {e}")
            self.failed_tests.append("Benchmark")
            return False
    
    def test_dashboard_import(self) -> bool:
        """Test that dashboard can be imported."""
        print("\n📝 Testing Dashboard Import...")
        
        try:
            from src.dashboard.app import app, create_layout
            
            print("  ✅ Dashboard modules imported successfully")
            self.passed_tests.append("Dashboard Import")
            return True
            
        except Exception as e:
            print(f"  ❌ Dashboard import failed: {e}")
            self.failed_tests.append("Dashboard Import")
            return False
    
    def _create_test_image(self, path: Path):
        """Create a simple test image."""
        from PIL import Image, ImageDraw, ImageFont
        
        img = Image.new('RGB', (400, 200), color='white')
        draw = ImageDraw.Draw(img)
        
        try:
            font = ImageFont.load_default()
        except:
            font = None
            
        draw.text((50, 50), "TEST", fill='black', font=font)
        draw.text((50, 80), "Benchmark Image", fill='black', font=font)
        draw.text((50, 110), "123", fill='black', font=font)
        
        img.save(path)
        print(f"     Created test image: {path}")
    
    def print_summary(self):
        """Print test summary."""
        print("\n" + "="*60)
        print("📊 TEST SUMMARY")
        print("="*60)
        
        total = len(self.passed_tests) + len(self.failed_tests)
        
        if self.passed_tests:
            print(f"\n✅ PASSED ({len(self.passed_tests)}/{total}):")
            for test in self.passed_tests:
                print(f"  • {test}")
        
        if self.failed_tests:
            print(f"\n❌ FAILED ({len(self.failed_tests)}/{total}):")
            for test in self.failed_tests:
                print(f"  • {test}")
        
        print("\n" + "="*60)
        
        if not self.failed_tests:
            print("🎉 All tests passed! Ready for demo.")
        else:
            print("⚠️  Some tests failed. Please check configuration.")
        
        print("="*60 + "\n")


async def main():
    """Run all tests."""
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║              🧪 LLM OPTIMIZER TEST SUITE                 ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Reduce noise from libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    
    runner = TestRunner()
    
    # Run synchronous tests
    runner.test_api_keys()
    runner.test_llm_client()
    runner.test_metrics()
    runner.test_data_directories()
    runner.test_dashboard_import()
    
    # Run async tests
    await runner.test_extraction()
    await runner.test_benchmark()
    
    # Print summary
    runner.print_summary()
    
    return 0 if not runner.failed_tests else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)