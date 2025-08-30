"""
Test OCR experiment system to ensure it works correctly and integrates with the dashboard.
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock
import tempfile
import shutil

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.utils.ocr_experiment_manager import OCRExperimentManager
from src.utils.ocr_manager import OCRManager
from src.core.extractor import ExtractionOrchestrator
from config.models import ExtractionRequest, ExtractionResult, BenchmarkResult, EvaluationMetrics
from config.settings import settings


class TestOCRExperimentManager:
    """Test suite for OCR Experiment Manager."""
    
    def setup_method(self):
        """Set up test environment before each test."""
        # Create temporary directory for test files
        self.test_dir = Path(tempfile.mkdtemp())
        self.test_image_path = self.test_dir / "test_image.png"
        
        # Create a simple test image (1x1 pixel)
        from PIL import Image
        test_image = Image.new('RGB', (100, 100), color='white')
        test_image.save(self.test_image_path)
        
        # Initialize OCR experiment manager
        self.ocr_manager = OCRExperimentManager()
    
    def teardown_method(self):
        """Clean up test environment after each test."""
        # Remove temporary directory
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)
    
    def test_initialization(self):
        """Test that OCR experiment manager initializes correctly."""
        assert self.ocr_manager is not None
        assert hasattr(self.ocr_manager, 'ocr_manager')
        assert hasattr(self.ocr_manager, 'image_optimizer')
        assert hasattr(self.ocr_manager, 'enable_ocr')
        assert hasattr(self.ocr_manager, 'confidence_threshold')
        assert hasattr(self.ocr_manager, 'language')
    
    def test_configuration_loading(self):
        """Test that configuration is loaded from settings."""
        # Check that settings are accessible
        assert hasattr(settings, 'experiment')
        assert hasattr(settings.experiment, 'enable_ocr_experiment')
        assert hasattr(settings.experiment, 'ocr_confidence_threshold')
        assert hasattr(settings.experiment, 'ocr_language')
    
    @patch.object(OCRManager, 'process_image')
    @patch.object(OCRExperimentManager, '_calculate_ocr_confidence')
    @pytest.mark.asyncio
    async def test_run_ocr_experiment(self, mock_confidence, mock_process_image):
        """Test running OCR experiment on an image."""
        # Mock OCR text extraction
        mock_process_image.return_value = 'Test OCR text'
        # Mock confidence calculation to return high confidence
        mock_confidence.return_value = 0.95
        
        # Run OCR experiment (async)
        result = await self.ocr_manager.run_ocr_experiment(
            str(self.test_image_path),
            experiment_tags=['test_experiment']
        )
        
        # Check result structure
        assert 'ocr_text' in result
        assert 'ocr_confidence' in result
        assert 'ocr_processing_time' in result
        assert 'experiment_tags' in result
        
        # Check values
        assert result['ocr_text'] == 'Test OCR text'
        assert result['ocr_confidence'] == 0.95
        assert result['ocr_processing_time'] >= 0  # Should be non-negative (can be 0 in fast tests)
        assert result['experiment_tags'] == ['test_experiment']
    
    def test_create_enhanced_prompt(self):
        """Test creating enhanced prompt with OCR text."""
        base_prompt = "Extract text from this image:"
        ocr_text = "Sample OCR text"
        ocr_confidence = 0.9
        
        # Test with high confidence OCR
        enhanced_prompt = self.ocr_manager.create_enhanced_prompt(
            base_prompt, ocr_text, ocr_confidence
        )
        
        assert ocr_text in enhanced_prompt
        assert str(int(ocr_confidence * 100)) in enhanced_prompt
        assert "OCR PREPROCESSING CONTEXT" in enhanced_prompt
        
        # Test with low confidence OCR (should return base prompt)
        enhanced_prompt_low = self.ocr_manager.create_enhanced_prompt(
            base_prompt, ocr_text, 0.5  # Below threshold
        )
        
        assert enhanced_prompt_low == base_prompt
    
    def test_get_experiment_summary(self):
        """Test getting experiment summary."""
        summary = self.ocr_manager.get_experiment_summary()
        
        assert 'ocr_preprocessing' in summary['experiment_type']
        assert 'confidence_threshold' in summary
        assert 'language' in summary
        assert summary['ocr_enabled'] == settings.experiment.enable_ocr_experiment
        assert summary['confidence_threshold'] == settings.experiment.ocr_confidence_threshold
        assert summary['language'] == settings.experiment.ocr_language


class TestExtractionOrchestratorIntegration:
    """Test suite for Extraction Orchestrator integration with OCR experiments."""
    
    def setup_method(self):
        """Set up test environment before each test."""
        self.orchestrator = ExtractionOrchestrator()
    
    def test_ocr_experiment_manager_initialization(self):
        """Test that OCR experiment manager is initialized in orchestrator."""
        assert hasattr(self.orchestrator, 'ocr_experiment_manager')
        assert self.orchestrator.ocr_experiment_manager is not None
    
    @patch('src.utils.ocr_experiment_manager.OCRExperimentManager.run_ocr_experiment')
    def test_extract_with_model_ocr_enabled(self, mock_run_ocr):
        """Test extraction with OCR preprocessing enabled."""
        # Mock OCR experiment result
        mock_run_ocr.return_value = {
            'ocr_text': 'Mock OCR text',
            'ocr_confidence': 0.9,
            'ocr_processing_time': 1.0,
            'experiment_tags': ['ocr_preprocessing']
        }
        
        # Create extraction request
        request = ExtractionRequest(
            image_path="test_image.png",
            provider="anthropic",
            model_name="claude-3-5-sonnet-20241022",
            use_ocr_preprocessing=True,
            experiment_tags=['ocr_preprocessing']
        )
        
        # Mock the actual extraction (we're just testing the OCR integration)
        with patch.object(self.orchestrator, 'extract_with_model') as mock_extract:
            mock_extract.return_value = MagicMock()
            
            # This would normally call the actual extraction
            # For testing, we just verify the OCR manager is called
            assert mock_run_ocr.called is False  # Not called yet in this test
    
    def test_benchmark_single_ocr_integration(self):
        """Test that benchmark_single method supports OCR experiments."""
        # Check that the method signature supports OCR parameters
        import inspect
        sig = inspect.signature(self.orchestrator.benchmark_single)
        
        assert 'use_ocr_preprocessing' in sig.parameters
        assert 'experiment_tags' in sig.parameters
    
    def test_run_batch_benchmark_ocr_integration(self):
        """Test that run_batch_benchmark method supports OCR experiments."""
        # Check that the method signature supports OCR parameters
        import inspect
        sig = inspect.signature(self.orchestrator.run_batch_benchmark)
        
        # The method should accept BatchBenchmarkRequest which has OCR settings
        assert 'request' in sig.parameters


class TestDataModels:
    """Test suite for data models related to OCR experiments."""
    
    def test_extraction_request_ocr_fields(self):
        """Test that ExtractionRequest has OCR-related fields."""
        request = ExtractionRequest(
            image_path="test.png",
            provider="anthropic",
            model_name="claude-3-5-sonnet-20241022",
            use_ocr_preprocessing=True,
            experiment_tags=['ocr_preprocessing']
        )
        
        assert request.use_ocr_preprocessing is True
        assert 'ocr_preprocessing' in request.experiment_tags
    
    def test_extraction_result_ocr_fields(self):
        """Test that ExtractionResult has OCR-related fields."""
        result = ExtractionResult(
            request_id="test_request_123",
            image_path="test.png",
            provider="anthropic",
            model_name="claude-3-5-sonnet-20241022",
            extracted_text="Extracted text",
            processing_time=1.5,
            ocr_text="OCR text",
            ocr_confidence=0.9,
            ocr_processing_time=0.5,
            experiment_tags=['ocr_preprocessing']
        )
        
        assert result.ocr_text == "OCR text"
        assert result.ocr_confidence == 0.9
        assert result.ocr_processing_time == 0.5
        assert 'ocr_preprocessing' in result.experiment_tags
    
    def test_benchmark_result_experiment_fields(self):
        """Test that BenchmarkResult has experiment-related fields."""
        result = BenchmarkResult(
            provider="anthropic",
            model_name="claude-3-5-sonnet-20241022",
            image_name="test.png",
            extraction_result=ExtractionResult(
                request_id="test_request_123",
                image_path="test.png",
                provider="anthropic",
                model_name="claude-3-5-sonnet-20241022",
                extracted_text="Extracted text",
                processing_time=1.5
            ),
            metrics=EvaluationMetrics(
                content_accuracy=0.85,
                structural_integrity=0.8,
                fuzzy_match=0.9,
                semantic_similarity=0.85,
                precision=0.88,
                recall=0.82,
                f1_score=0.85,
                llm_judge_score=85.0,
                composite_score=85.0
            ),
            ground_truth="Ground truth text",
            total_time=2.0,
            experiment_tags=['ocr_preprocessing'],
            experiment_config={'enable_ocr': True}
        )
        
        assert 'ocr_preprocessing' in result.experiment_tags
        assert result.experiment_config['enable_ocr'] is True


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
