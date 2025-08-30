"""
OCR Experiment Manager for LLM Optimizer

Manages OCR preprocessing experiments to test whether OCR helps LLM performance.
Integrates with existing OCR utilities and provides experiment tracking.
"""

import logging
import time
from typing import Dict, Any, Optional, Tuple
from pathlib import Path
import asyncio

from src.utils.ocr_manager import OCRManager
from src.utils.image_optimizer import ImageOptimizer
from config.settings import settings

logger = logging.getLogger(__name__)


class OCRExperimentManager:
    """Manages OCR preprocessing experiments for LLM text extraction."""
    
    def __init__(self):
        """Initialize the OCR experiment manager."""
        self.ocr_manager = OCRManager()
        self.image_optimizer = ImageOptimizer(debug_output=False)
        self.logger = logging.getLogger(__name__)
        
        # Experiment configuration
        self.enable_ocr = settings.experiment.enable_ocr_experiment
        self.confidence_threshold = settings.experiment.ocr_confidence_threshold
        self.language = settings.experiment.ocr_language
        
        self.logger.info(f"OCR Experiment Manager initialized: OCR={self.enable_ocr}, "
                        f"confidence_threshold={self.confidence_threshold}, language={self.language}")
    
    async def run_ocr_experiment(
        self,
        image_path: str,
        experiment_tags: Optional[list] = None,
        run_directory: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Run OCR preprocessing experiment on an image.
        
        Args:
            image_path: Path to the image file
            experiment_tags: Tags to identify the experiment
            run_directory: Optional directory to save OCR debug outputs
            
        Returns:
            Dictionary with OCR results and experiment metadata
        """
        if not self.enable_ocr:
            return {
                "ocr_text": None,
                "ocr_confidence": None,
                "ocr_processing_time": 0.0,
                "experiment_tags": experiment_tags or ["baseline"],
                "ocr_enabled": False
            }
        
        start_time = time.time()
        experiment_tags = experiment_tags or ["ocr_preprocessing"]
        
        try:
            self.logger.info(f"Running OCR experiment on {Path(image_path).name}")
            
            # Load and preprocess image
            from PIL import Image
            image = Image.open(image_path)
            
            # Save original image to run directory if provided
            original_image_path = None
            processed_image_path = None
            if run_directory:
                original_image_path = self._save_original_image(image, image_path, run_directory)
            
            # Run OCR extraction with debug output to run directory
            if run_directory:
                # Temporarily set the OCR manager to save debug output to run directory
                self.ocr_manager._run_directory = run_directory
                # Set the image name for consistent file naming
                self.ocr_manager._image_name_for_saving = Path(image_path).name
                
            ocr_text = self.ocr_manager.process_image(image)
            
            # Get the processed image path if available
            if run_directory and hasattr(self.ocr_manager, '_last_processed_image_path'):
                processed_image_path = self.ocr_manager._last_processed_image_path
                
            # Clean up temporary attributes
            if run_directory:
                if hasattr(self.ocr_manager, '_image_name_for_saving'):
                    delattr(self.ocr_manager, '_image_name_for_saving')
            
            # Calculate OCR confidence (simplified - could be enhanced with actual confidence scores)
            ocr_confidence = self._calculate_ocr_confidence(ocr_text, image_path)
            
            # Check if OCR text meets confidence threshold
            if ocr_confidence < self.confidence_threshold:
                self.logger.warning(f"OCR confidence {ocr_confidence:.2f} below threshold "
                                  f"{self.confidence_threshold}, treating as failed")
                ocr_text = None
                ocr_confidence = 0.0
            
            # Save OCR text to run directory if provided
            ocr_text_path = None
            if run_directory and ocr_text:
                ocr_text_path = self._save_ocr_text(ocr_text, image_path, run_directory)
            
            processing_time = time.time() - start_time
            
            result = {
                "ocr_text": ocr_text,
                "ocr_confidence": ocr_confidence,
                "ocr_processing_time": processing_time,
                "experiment_tags": experiment_tags,
                "ocr_enabled": True,
                "language": self.language,
                "debug_files": {
                    "original_image": original_image_path,
                    "processed_image": processed_image_path,
                    "ocr_text_file": ocr_text_path
                }
            }
            
            self.logger.info(f"OCR experiment completed: confidence={ocr_confidence:.2f}, "
                           f"time={processing_time:.2f}s, text_length={len(ocr_text) if ocr_text else 0}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"OCR experiment failed: {str(e)}")
            processing_time = time.time() - start_time
            
            return {
                "ocr_text": None,
                "ocr_confidence": 0.0,
                "ocr_processing_time": processing_time,
                "experiment_tags": experiment_tags,
                "ocr_enabled": True,
                "error": str(e)
            }
    
    def _calculate_ocr_confidence(self, ocr_text: str, image_path: str) -> float:
        """
        Calculate confidence score for OCR results.
        
        Args:
            ocr_text: Extracted OCR text
            image_path: Path to original image
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        if not ocr_text or len(ocr_text.strip()) < 10:
            return 0.0
        
        # Simple confidence calculation based on text characteristics
        # In production, this could use actual OCR confidence scores
        
        confidence = 0.5  # Base confidence
        
        # Text length factor
        text_length = len(ocr_text.strip())
        if text_length > 100:
            confidence += 0.2
        elif text_length > 50:
            confidence += 0.1
        
        # Character quality factor (ratio of alphanumeric to total characters)
        alphanumeric_chars = sum(1 for c in ocr_text if c.isalnum())
        total_chars = len(ocr_text)
        if total_chars > 0:
            char_ratio = alphanumeric_chars / total_chars
            confidence += char_ratio * 0.2
        
        # Line structure factor
        lines = ocr_text.strip().split('\n')
        if len(lines) > 1:
            confidence += 0.1
        
        # Cap confidence at 1.0
        return min(1.0, confidence)
    
    def create_enhanced_prompt(
        self,
        base_prompt: str,
        ocr_text: str,
        ocr_confidence: float
    ) -> str:
        """
        Create enhanced prompt that includes OCR text for LLM processing.
        
        Args:
            base_prompt: Original extraction prompt
            ocr_text: OCR extracted text
            ocr_confidence: OCR confidence score
            
        Returns:
            Enhanced prompt with OCR context
        """
        if not ocr_text or ocr_confidence < self.confidence_threshold:
            return base_prompt
        
        enhanced_prompt = f"""{base_prompt}

OCR PREPROCESSING CONTEXT:
The following text was extracted using OCR with {ocr_confidence:.1%} confidence:

```
{ocr_text}
```

INSTRUCTIONS:
1. Use the OCR text above as a starting point for your extraction
2. Correct any OCR errors you can identify
3. Improve formatting and structure based on the image
4. If OCR text seems incorrect, rely more on your own image analysis
5. Maintain the original OCR text where it appears accurate

Please provide the final, corrected text extraction."""
        
        return enhanced_prompt
    
    def _save_original_image(self, image, image_path: str, run_directory: str) -> str:
        """Save original image to run directory for debugging."""
        try:
            run_dir = Path(run_directory)
            run_dir.mkdir(parents=True, exist_ok=True)
            
            # Create filename based on original image name
            image_name = Path(image_path).stem
            output_path = run_dir / f"ocr_original_{image_name}.png"
            
            # Save image
            image.save(output_path)
            
            self.logger.info(f"Saved original image to: {output_path}")
            return str(output_path)
            
        except Exception as e:
            self.logger.error(f"Failed to save original image: {e}")
            return None
    
    def _save_ocr_text(self, ocr_text: str, image_path: str, run_directory: str) -> str:
        """Save OCR extracted text to run directory for debugging."""
        try:
            run_dir = Path(run_directory)
            run_dir.mkdir(parents=True, exist_ok=True)
            
            # Create filename based on original image name
            image_name = Path(image_path).stem
            output_path = run_dir / f"ocr_extracted_{image_name}.txt"
            
            # Save OCR text with metadata
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(f"OCR Extracted Text for: {Path(image_path).name}\n")
                f.write(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Language: {self.language}\n")
                f.write("=" * 50 + "\n\n")
                f.write(ocr_text)
            
            self.logger.info(f"Saved OCR text to: {output_path}")
            return str(output_path)
            
        except Exception as e:
            self.logger.error(f"Failed to save OCR text: {e}")
            return None
    
    def get_experiment_summary(self) -> Dict[str, Any]:
        """Get summary of OCR experiment configuration."""
        return {
            "ocr_enabled": self.enable_ocr,
            "confidence_threshold": self.confidence_threshold,
            "language": self.language,
            "experiment_type": "ocr_preprocessing",
            "description": "Tests whether OCR preprocessing improves LLM text extraction performance"
        }
