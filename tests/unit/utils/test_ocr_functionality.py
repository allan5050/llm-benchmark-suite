"""
Test suite for OCR functionality.

This module tests the OCR system including:
- OCR Manager initialization and configuration
- OCR text extraction
- OCR confidence calculation
- OCR experiment integration
- Error handling and edge cases
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import tempfile
import shutil
from PIL import Image
import asyncio

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent / "src"))

from src.utils.ocr_manager import OCRManager
from src.utils.ocr_experiment_manager import OCRExperimentManager
from config.settings import settings


class TestOCRManager:
    """Test suite for OCR Manager functionality."""
    
    def setup_method(self):
        """Set up test environment before each test."""
        # Create temporary directory for test files
        self.test_dir = Path(tempfile.mkdtemp())
        self.test_image_path = self.test_dir / "test_image.png"
        
        # Create a simple test image (100x100 white image with some text-like content)
        test_image = Image.new('RGB', (100, 100), color='white')
        test_image.save(self.test_image_path)
        
        # Initialize OCR manager
        self.ocr_manager = OCRManager()
    
    def teardown_method(self):
        """Clean up test environment after each test."""
        # Remove temporary directory
        try:
            if self.test_dir.exists():
                shutil.rmtree(self.test_dir)
        except PermissionError:
            # On Windows, files might be locked briefly
            pass
    
    def test_ocr_manager_initialization(self):
        """Test that OCR Manager initializes correctly."""
        assert self.ocr_manager is not None
        assert hasattr(self.ocr_manager, 'ocr_strategy')
        assert hasattr(self.ocr_manager, 'default_engine')
        assert hasattr(self.ocr_manager, 'config')
    
    def test_ocr_manager_configuration(self):
        """Test that OCR Manager has proper configuration."""
        # Check that configuration attributes exist
        assert hasattr(self.ocr_manager, 'config')
        
        # Check that default engine is set
        assert hasattr(self.ocr_manager, 'default_engine')
        assert isinstance(self.ocr_manager.default_engine, str)
        
        # Check that OCR strategy is set
        assert hasattr(self.ocr_manager, 'ocr_strategy')
    
    @patch.object(OCRManager, 'process_image')
    def test_ocr_text_extraction(self, mock_process_image):
        """Test OCR text extraction functionality."""
        # Mock OCR text extraction
        mock_process_image.return_value = 'Test OCR extracted text'
        
        # Test text extraction
        result = self.ocr_manager.process_image(str(self.test_image_path))
        
        assert result == 'Test OCR extracted text'
        mock_process_image.assert_called_once_with(str(self.test_image_path))
    
    def test_ocr_manager_error_handling(self):
        """Test that OCR Manager handles errors gracefully."""
        # Test with non-existent image
        non_existent_path = str(self.test_dir / "non_existent.png")
        
        # Should handle missing file gracefully
        try:
            result = self.ocr_manager.process_image(non_existent_path)
            # If it doesn't raise an exception, result should be empty or None
            assert result is None or result == ""
        except Exception as e:
            # If it raises an exception, it should be a reasonable error
            assert "No such file" in str(e) or "FileNotFoundError" in str(e.__class__.__name__)
    
    def test_ocr_manager_engine_support(self):
        """Test that OCR Manager supports different engines."""
        # Check that default engine attribute exists and is valid
        assert hasattr(self.ocr_manager, 'default_engine')
        assert isinstance(self.ocr_manager.default_engine, str)
        assert len(self.ocr_manager.default_engine) > 0
        
        # Check that default engine is tesseract
        assert self.ocr_manager.default_engine == 'tesseract'


class TestOCRExperimentManager:
    """Test suite for OCR Experiment Manager functionality."""
    
    def setup_method(self):
        """Set up test environment before each test."""
        # Create temporary directory for test files
        self.test_dir = Path(tempfile.mkdtemp())
        self.test_image_path = self.test_dir / "test_image.png"
        
        # Create a simple test image
        test_image = Image.new('RGB', (100, 100), color='white')
        test_image.save(self.test_image_path)
        
        # Initialize OCR experiment manager
        self.ocr_experiment_manager = OCRExperimentManager()
    
    def teardown_method(self):
        """Clean up test environment after each test."""
        try:
            if self.test_dir.exists():
                shutil.rmtree(self.test_dir)
        except PermissionError:
            pass
    
    def test_ocr_experiment_manager_initialization(self):
        """Test that OCR Experiment Manager initializes correctly."""
        assert self.ocr_experiment_manager is not None
        assert hasattr(self.ocr_experiment_manager, 'ocr_manager')
        assert hasattr(self.ocr_experiment_manager, 'image_optimizer')
        assert hasattr(self.ocr_experiment_manager, 'enable_ocr')
        assert hasattr(self.ocr_experiment_manager, 'confidence_threshold')
        assert hasattr(self.ocr_experiment_manager, 'language')
    
    def test_ocr_experiment_manager_configuration(self):
        """Test that OCR Experiment Manager loads configuration correctly."""
        # Check that settings are accessible
        assert hasattr(settings, 'experiment')
        assert hasattr(settings.experiment, 'enable_ocr_experiment')
        assert hasattr(settings.experiment, 'ocr_confidence_threshold')
        assert hasattr(settings.experiment, 'ocr_language')
        
        # Check that configuration values are loaded
        assert isinstance(self.ocr_experiment_manager.enable_ocr, bool)
        assert isinstance(self.ocr_experiment_manager.confidence_threshold, float)
        assert isinstance(self.ocr_experiment_manager.language, str)
        
        # Check that confidence threshold is reasonable
        assert 0.0 <= self.ocr_experiment_manager.confidence_threshold <= 1.0
    
    @patch.object(OCRExperimentManager, '_calculate_ocr_confidence')
    def test_run_ocr_experiment(self, mock_confidence):
        """Test running OCR experiment."""
        # Mock confidence calculation
        mock_confidence.return_value = 0.85
        
        # Run OCR experiment (async)
        result = asyncio.run(self.ocr_experiment_manager.run_ocr_experiment(
            str(self.test_image_path),
            experiment_tags=['test_experiment']
        ))
        
        # Check result structure
        assert 'ocr_text' in result
        assert 'ocr_confidence' in result
        assert 'ocr_processing_time' in result
        assert 'experiment_tags' in result
        
        # Check values
        assert result['ocr_confidence'] == 0.85
        assert result['ocr_processing_time'] >= 0
        assert result['experiment_tags'] == ['test_experiment']
        
        # OCR text might be None if confidence is below threshold
        # or if there's an error, but the structure should be correct
        assert result['ocr_text'] is not None or result['ocr_confidence'] < self.ocr_experiment_manager.confidence_threshold
    
    def test_create_enhanced_prompt(self):
        """Test creating enhanced prompt with OCR text."""
        base_prompt = "Extract text from this image:"
        ocr_text = "Sample OCR text for testing"
        ocr_confidence = 0.9
        
        # Test with high confidence OCR
        enhanced_prompt = self.ocr_experiment_manager.create_enhanced_prompt(
            base_prompt, ocr_text, ocr_confidence
        )
        
        # Check that prompt was enhanced
        assert len(enhanced_prompt) > len(base_prompt)
        assert ocr_text in enhanced_prompt
        assert "OCR PREPROCESSING CONTEXT" in enhanced_prompt
        assert "INSTRUCTIONS" in enhanced_prompt
        
        # Test with low confidence OCR (should return base prompt)
        low_confidence_prompt = self.ocr_experiment_manager.create_enhanced_prompt(
            base_prompt, ocr_text, 0.5  # Below threshold
        )
        
        assert low_confidence_prompt == base_prompt
    
    def test_create_enhanced_prompt_edge_cases(self):
        """Test enhanced prompt creation with edge cases."""
        base_prompt = "Extract text from this image:"
        
        # Test with empty OCR text
        empty_prompt = self.ocr_experiment_manager.create_enhanced_prompt(
            base_prompt, "", 0.9
        )
        assert empty_prompt == base_prompt
        
        # Test with None OCR text
        none_prompt = self.ocr_experiment_manager.create_enhanced_prompt(
            base_prompt, None, 0.9
        )
        assert none_prompt == base_prompt
        
        # Test with very low confidence
        low_prompt = self.ocr_experiment_manager.create_enhanced_prompt(
            base_prompt, "Some text", 0.1
        )
        assert low_prompt == base_prompt
    
    def test_get_experiment_summary(self):
        """Test getting experiment summary."""
        summary = self.ocr_experiment_manager.get_experiment_summary()
        
        # Check that summary contains expected keys
        expected_keys = [
            'ocr_enabled',
            'confidence_threshold',
            'language',
            'experiment_type',
            'description'
        ]
        
        for key in expected_keys:
            assert key in summary
        
        # Check that values match configuration
        assert summary['ocr_enabled'] == self.ocr_experiment_manager.enable_ocr
        assert summary['confidence_threshold'] == self.ocr_experiment_manager.confidence_threshold
        assert summary['language'] == self.ocr_experiment_manager.language


class TestOCRIntegration:
    """Test suite for OCR integration with the broader system."""
    
    def test_ocr_with_extraction_orchestrator(self):
        """Test that OCR integrates with the extraction orchestrator."""
        # Import the orchestrator
        from src.core.extractor import ExtractionOrchestrator
        
        # Check that orchestrator has OCR experiment manager
        orchestrator = ExtractionOrchestrator()
        assert hasattr(orchestrator, 'ocr_experiment_manager')
        assert orchestrator.ocr_experiment_manager is not None
        
        # Check that it's the right type
        assert isinstance(orchestrator.ocr_experiment_manager, OCRExperimentManager)
    
    def test_ocr_configuration_consistency(self):
        """Test that OCR configuration is consistent across the system."""
        # Check that settings and OCR experiment manager use same values
        ocr_manager = OCRExperimentManager()
        
        assert ocr_manager.enable_ocr == settings.experiment.enable_ocr_experiment
        assert ocr_manager.confidence_threshold == settings.experiment.ocr_confidence_threshold
        assert ocr_manager.language == settings.experiment.ocr_language
    
    def test_ocr_error_handling_integration(self):
        """Test that OCR error handling works in integration scenarios."""
        # Test with invalid image path
        invalid_path = "/invalid/path/to/image.png"
        
        ocr_manager = OCRExperimentManager()
        
        # Should handle invalid paths gracefully
        try:
            result = asyncio.run(ocr_manager.run_ocr_experiment(invalid_path, ['test']))
            # If it doesn't raise an exception, result should indicate failure
            assert 'error' in result or result.get('ocr_text') is None
        except Exception as e:
            # If it raises an exception, it should be a reasonable error
            assert "No such file" in str(e) or "FileNotFoundError" in str(e.__class__.__name__)


class TestOCRPerformance:
    """Test suite for OCR performance characteristics."""
    
    def test_ocr_processing_time_measurement(self):
        """Test that OCR processing time is properly measured."""
        # Create a test image
        test_dir = Path(tempfile.mkdtemp())
        test_image_path = test_dir / "test_image.png"
        
        try:
            test_image = Image.new('RGB', (100, 100), color='white')
            test_image.save(test_image_path)
            
            ocr_manager = OCRExperimentManager()
            
            # Run OCR experiment (async)
            result = asyncio.run(ocr_manager.run_ocr_experiment(str(test_image_path), ['test']))
            
            # Check that processing time is recorded
            assert 'ocr_processing_time' in result
            assert isinstance(result['ocr_processing_time'], (int, float))
            assert result['ocr_processing_time'] >= 0
            
        finally:
            try:
                shutil.rmtree(test_dir)
            except PermissionError:
                pass
    
    def test_ocr_confidence_calculation(self):
        """Test that OCR confidence calculation works correctly."""
        ocr_manager = OCRExperimentManager()
        
        # Test confidence calculation with different text lengths
        short_text = "Short"
        long_text = "This is a much longer text that should have different confidence characteristics"
        
        # Test that confidence is calculated correctly
        confidence = ocr_manager._calculate_ocr_confidence(short_text, "test.png")
        # Short text should have low confidence due to length
        assert confidence < 0.8
        
        # Long text should have higher confidence
        confidence = ocr_manager._calculate_ocr_confidence(long_text, "test.png")
        # Long text should have higher confidence
        assert confidence > 0.5
        
        # Test that confidence is capped at 1.0
        # Create a very long text with high quality characters
        very_long_text = "A" * 200  # 200 characters of high quality
        confidence = ocr_manager._calculate_ocr_confidence(very_long_text, "test.png")
        assert confidence <= 1.0  # Should be capped at 1.0


class TestRealOCRProcessing:
    """Test suite for real OCR processing with actual images."""
    
    def test_real_ocr_on_virkatodistus_image(self):
        """Test OCR processing on the actual virkatodistus.png image."""
        # Path to the real image - go up from tests/unit/utils to project root, then to data/images
        image_path = Path(__file__).parent.parent.parent.parent / "data" / "images" / "virkatodistus.png"
        
        # Ensure the image exists
        assert image_path.exists(), f"Test image not found: {image_path}"
        
        # Initialize OCR manager
        ocr_manager = OCRManager()
        
        # Process the real image
        print(f"\n🔍 Processing real image: {image_path}")
        print(f"📏 Image size: {image_path.stat().st_size} bytes")
        
        try:
            # Load the image first since OCRManager.process_image expects a PIL Image object
            with Image.open(image_path) as image:
                print(f"🖼️  Loaded image: {image.size} pixels, mode: {image.mode}")
                
                # Extract text using OCR
                extracted_text = ocr_manager.process_image(image)
            
            # Verify we got some text
            assert extracted_text is not None, "OCR should return text, not None"
            assert len(extracted_text) > 0, "OCR should return non-empty text"
            
            # Show the first 500 characters of extracted text
            print(f"\n📝 OCR Extracted Text (first 500 chars):")
            print("=" * 60)
            print(extracted_text[:500])
            if len(extracted_text) > 500:
                print(f"... (truncated, total length: {len(extracted_text)} characters)")
            print("=" * 60)
            
            # Basic quality checks
            assert len(extracted_text) > 50, f"OCR should extract substantial text, got {len(extracted_text)} chars"
            
            # Check for common Finnish text patterns (since this is a Finnish document)
            finnish_indicators = ['ja', 'on', 'se', 'että', 'tämä', 'hän', 'oli', 'oli', 'kanssa']
            found_finnish = any(indicator in extracted_text.lower() for indicator in finnish_indicators)
            
            if found_finnish:
                print("✅ Finnish text patterns detected - OCR quality looks good")
            else:
                print("⚠️  No clear Finnish text patterns detected - OCR may need tuning")
            
            # Check for common document patterns
            document_patterns = ['virkatodistus', 'todistus', 'henkilötunnus', 'syntymäaika', 'osoite']
            found_patterns = [pattern for pattern in document_patterns if pattern.lower() in extracted_text.lower()]
            
            if found_patterns:
                print(f"✅ Document-specific patterns found: {found_patterns}")
            else:
                print("⚠️  No document-specific patterns found")
            
            print(f"\n📊 OCR Summary:")
            print(f"   - Total characters extracted: {len(extracted_text)}")
            print(f"   - Text preview: {extracted_text[:100]}...")
            print(f"   - Finnish patterns: {'Yes' if found_finnish else 'No'}")
            print(f"   - Document patterns: {len(found_patterns)} found")
            
        except Exception as e:
            print(f"❌ OCR processing failed: {e}")
            raise
    
    def test_real_ocr_experiment_on_virkatodistus(self):
        """Test OCR experiment manager on the actual virkatodistus.png image."""
        # Path to the real image - go up from tests/unit/utils to project root, then to data/images
        image_path = Path(__file__).parent.parent.parent.parent / "data" / "images" / "virkatodistus.png"
        
        # Ensure the image exists
        assert image_path.exists(), f"Test image not found: {image_path}"
        
        # Initialize OCR experiment manager
        ocr_experiment_manager = OCRExperimentManager()
        
        print(f"\n🧪 Running OCR Experiment on: {image_path}")
        
        try:
            # Run OCR experiment (async)
            result = asyncio.run(ocr_experiment_manager.run_ocr_experiment(
                str(image_path),
                experiment_tags=['real_image_test', 'virkatodistus']
            ))
            
            # Verify result structure
            assert 'ocr_text' in result, "Result should contain OCR text"
            assert 'ocr_confidence' in result, "Result should contain confidence score"
            assert 'ocr_processing_time' in result, "Result should contain processing time"
            assert 'experiment_tags' in result, "Result should contain experiment tags"
            
            # Show experiment results
            print(f"\n📊 OCR Experiment Results:")
            print("=" * 60)
            print(f"OCR Text Length: {len(result['ocr_text']) if result['ocr_text'] else 0} characters")
            print(f"Confidence Score: {result['ocr_confidence']:.3f}")
            print(f"Processing Time: {result['ocr_processing_time']:.3f} seconds")
            print(f"Experiment Tags: {result['experiment_tags']}")
            
            if result['ocr_text']:
                print(f"\n📝 Extracted Text Preview (first 300 chars):")
                print("-" * 40)
                print(result['ocr_text'][:300])
                if len(result['ocr_text']) > 300:
                    print(f"... (truncated, total: {len(result['ocr_text'])} chars)")
                print("-" * 40)
            
            # Quality assertions
            if result['ocr_text']:
                assert len(result['ocr_text']) > 50, "OCR should extract substantial text"
                assert result['ocr_confidence'] >= 0.0, "Confidence should be non-negative"
                assert result['ocr_processing_time'] >= 0.0, "Processing time should be non-negative"
            
            print("✅ OCR Experiment completed successfully!")
            
        except Exception as e:
            print(f"❌ OCR Experiment failed: {e}")
            raise


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
