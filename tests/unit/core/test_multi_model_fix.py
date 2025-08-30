"""
Test the fix for multiple model processing in batch benchmarks.
"""

import asyncio
import json
import pytest
from pathlib import Path
import tempfile
import shutil

from src.core.extractor import ExtractionOrchestrator
from config.models import BatchBenchmarkRequest, ModelProvider
from config.settings import settings


class TestMultiModelFix:
    """Test the fix for multiple model processing."""
    
    @pytest.fixture
    def temp_directories(self):
        """Create temporary directories for testing."""
        # Create temporary directories
        temp_root = Path(tempfile.mkdtemp())
        temp_results = temp_root / "results"
        temp_images = temp_root / "images" 
        temp_gt = temp_root / "ground_truth"
        
        temp_results.mkdir(parents=True, exist_ok=True)
        temp_images.mkdir(parents=True, exist_ok=True)
        temp_gt.mkdir(parents=True, exist_ok=True)
        
        # Create a test image (just copy an existing one)
        test_image = temp_images / "test_image.jpg"
        original_image = Path("data/images/bank_account.png")
        if original_image.exists():
            shutil.copy2(original_image, test_image)
        else:
            # Create a dummy file if original doesn't exist
            test_image.write_text("dummy image")
        
        # Create test ground truth
        test_gt = temp_gt / "test_image.txt"
        test_gt.write_text("Test ground truth content for verification")
        
        # Temporarily update settings
        original_results_dir = settings.data.results_dir
        original_images_dir = settings.data.images_dir
        original_gt_dir = settings.data.ground_truth_dir
        
        settings.data.results_dir = temp_results
        settings.data.images_dir = temp_images
        settings.data.ground_truth_dir = temp_gt
        
        yield {
            "root": temp_root,
            "results": temp_results,
            "images": temp_images,
            "ground_truth": temp_gt,
            "test_image": str(test_image)
        }
        
        # Restore original settings
        settings.data.results_dir = original_results_dir
        settings.data.images_dir = original_images_dir
        settings.data.ground_truth_dir = original_gt_dir
        
        # Clean up
        shutil.rmtree(temp_root)
    
    def test_multiple_models_different_results(self, temp_directories):
        """Test that multiple models produce different entries in index.json."""
        
        async def run_test():
            # Create request with 2 different models
            request = BatchBenchmarkRequest(
                models=[
                    {'provider': 'google', 'name': 'gemini-1.5-flash'},
                    {'provider': 'google', 'name': 'gemini-2.5-flash'}
                ],
                image_paths=[temp_directories["test_image"]],
                parallel_execution=False,
                enable_ocr_experiment=False,
                experiment_tags=[]
            )
            
            orchestrator = ExtractionOrchestrator()
            results = await orchestrator.run_batch_benchmark(request, use_judge=False)
            
            # Should have 2 results
            assert len(results) == 2
            
            # Results should have different model names
            model_names = [r.model_name for r in results]
            assert 'gemini-1.5-flash' in model_names
            assert 'gemini-2.5-flash' in model_names
            
            # Check that index.json was created correctly
            run_dirs = list(temp_directories["results"].glob("run_*"))
            assert len(run_dirs) == 1
            
            index_file = run_dirs[0] / "index.json"
            assert index_file.exists()
            
            with open(index_file, 'r') as f:
                index_data = json.load(f)
            
            # Should have 2 entries
            assert len(index_data) == 2
            
            # Entries should have different model names
            index_models = [entry['model'] for entry in index_data]
            assert 'gemini-1.5-flash' in index_models
            assert 'gemini-2.5-flash' in index_models
            
            # All entries should have the same provider and image
            for entry in index_data:
                assert entry['provider'] == 'google'
                assert entry['image'] == 'test_image.jpg'
                assert 'result_files' in entry
                assert all(key in entry['result_files'] for key in ['extracted', 'ground_truth', 'metrics', 'judge_log'])
            
            return results
        
        # Run the async test
        results = asyncio.run(run_test())
        
        # Verify results are correct
        assert len(results) == 2
        assert results[0].model_name != results[1].model_name
    
    def test_closure_variable_capture_fix(self, temp_directories):
        """Test that the closure bug fix properly captures variables."""
        
        async def run_test():
            # Create request with 3 models to ensure the closure bug would be visible
            request = BatchBenchmarkRequest(
                models=[
                    {'provider': 'google', 'name': 'gemini-1.5-flash'},
                    {'provider': 'google', 'name': 'gemini-2.5-flash'},
                    {'provider': 'google', 'name': 'gemini-2.5-flash-lite'}
                ],
                image_paths=[temp_directories["test_image"]],
                parallel_execution=False,
                enable_ocr_experiment=False,
                experiment_tags=[]
            )
            
            orchestrator = ExtractionOrchestrator()
            results = await orchestrator.run_batch_benchmark(request, use_judge=False)
            
            # Should have 3 results if available
            # (Note: some models might not be available in test environment)
            expected_models = {'gemini-1.5-flash', 'gemini-2.5-flash', 'gemini-2.5-flash-lite'}
            actual_models = {r.model_name for r in results}
            
            # At least 2 models should be available and processed
            assert len(results) >= 2
            
            # All results should have different model names (no duplicates from closure bug)
            assert len(actual_models) == len(results)
            
            # All models should be from the expected set
            assert actual_models.issubset(expected_models)
            
            return results
        
        # Run the async test
        results = asyncio.run(run_test())
        
        # Additional verification that we don't have the original bug
        # (where all results would have the same model name)
        model_names = [r.model_name for r in results]
        unique_models = set(model_names)
        assert len(unique_models) == len(model_names), "Closure bug detected: duplicate model names in results"
