# src/document_processing/ocr_manager.py
import os
import cv2
import numpy as np
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple, Union
from PIL import Image, ImageEnhance
from abc import ABC, abstractmethod
import pytesseract
import io
import json
import re
from dataclasses import dataclass
from collections import defaultdict
from pathlib import Path
import time
import fitz
from .logging_config import configure_logging

# Configure logging using centralized configuration
configure_logging(use_color=False)

logger = logging.getLogger(__name__)

class OCRStrategy(ABC):
    """Abstract base class for OCR strategies."""
    
    @abstractmethod
    def extract_text(self, image: Image.Image, page_info: Dict = None) -> str:
        """Extract text from image."""
        pass


@dataclass
class OCRElement:
    """Represents an OCR element with position and text."""
    text: str
    x: int
    y: int
    width: int
    height: int
    confidence: float
    is_table_cell: bool = False
    column_index: Optional[int] = None


class TesseractOCR:
    """Enhanced OCR using Tesseract with table and structure preservation."""
    
    def __init__(self, logger: Optional[logging.Logger] = None, language='fin', config='--psm 6'):
        """Initialize Tesseract OCR with Finnish language support."""
        self.logger = logger or logging.getLogger(__name__)
        
        # Set environment encoding explicitly
        os.environ['PYTHONIOENCODING'] = 'utf-8'
        
        # Get Tesseract paths from environment or use defaults
        if os.name == 'nt':  # Windows
            default_tessdata = r'C:\Program Files\Tesseract-OCR\tessdata'
            default_tesseract = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        else:  # Linux/Unix
            default_tessdata = '/usr/share/tesseract-ocr/4.00/tessdata'
            default_tesseract = '/usr/bin/tesseract'
            
        os.environ['TESSDATA_PREFIX'] = os.getenv('TESSDATA_PREFIX', default_tessdata)
        pytesseract.pytesseract.tesseract_cmd = os.getenv('TESSERACT_CMD', default_tesseract)
        
        #self.logger.debug("Using Tesseract at: %s", pytesseract.pytesseract.tesseract_cmd)
        #self.logger.debug("Using TESSDATA_PREFIX: %s", os.environ['TESSDATA_PREFIX'])

        # Set up Tesseract
        self._check_tesseract_requirements()

        # Basic proven config
        self.tesseract_config = '--psm 6 -l fin'

        # Image preprocessing settings from pdf_splitter
        self.preprocess_config = {
            'zoom': 2.0,  # Upscale for better char recognition
            'dpi': 300,   # Higher DPI for better quality
            'quality': 100 # Maximum image quality
        }

        # Minimum text thresholds
        self.MIN_TEXT_LENGTH = 30

    def _check_tesseract_requirements(self):
        """
        Verify Tesseract installation and language packs.
        Raises RuntimeError if requirements not met.
        """
        try:
            # Get tessdata directory
            tessdata_dir = os.getenv('TESSDATA_PREFIX', r'C:\Program Files\Tesseract-OCR\tessdata')
            if not tessdata_dir:
                raise RuntimeError(
                    "TESSDATA_PREFIX environment variable not set.\n"
                    "Please set it to your tessdata directory path."
                )

            tessdata_path = Path(tessdata_dir)
            if not tessdata_path.exists():
                raise RuntimeError(
                    f"Tessdata directory not found at: {tessdata_path}\n"
                    "Please create the directory and install language packs."
                )

            # Check Finnish language pack
            fin_traineddata = tessdata_path / 'fin.traineddata'
            if not fin_traineddata.exists():
                raise RuntimeError(
                    f"Finnish language pack not found at: {fin_traineddata}\n"
                    "Please download fin.traineddata from https://github.com/tesseract-ocr/tessdata"
                )

            # Try to get version (will fail if installation is broken)
            version = pytesseract.get_tesseract_version()
            #self.logger.info("Tesseract version %s configured correctly at %s", version, pytesseract.pytesseract.tesseract_cmd)
            #self.logger.info("Using Tesseract language pack at: %s", fin_traineddata)

        except Exception as e:
            raise RuntimeError(f"Tesseract not properly installed: {str(e)}")

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Preprocess image for better OCR results using proven approach from pdf_splitter.
        """
        try:
            # Log original image details
            self.logger.debug("Original image size: %s", image.size)

            # Use custom run directory if provided, otherwise create timestamped folder
            if hasattr(self, '_run_directory') and self._run_directory:
                run_folder = Path(self._run_directory)
                run_folder.mkdir(parents=True, exist_ok=True)
            else:
                timestamp = int(time.time())
                run_folder = Path("debug_output") / f"ocr_run_{timestamp}"
                run_folder.mkdir(parents=True, exist_ok=True)
            
            # Save debug image if enabled
            debugging_the_image_quality = True  # Enable for debugging
            if debugging_the_image_quality:
                # Save original image to run folder with descriptive name
                if hasattr(self, '_run_directory') and self._run_directory:
                    # Use the image name from the run directory context
                    orig_path = run_folder / f'ocr_original_{Path(self._image_name_for_saving).stem}.png'
                else:
                    # Fallback to timestamp if no run directory context
                    orig_path = run_folder / f'ocr_original_{int(time.time())}.png'
                image.save(orig_path)
                self.logger.info("Saved original image to: %s", os.path.abspath(orig_path))

            # Convert to grayscale
            processed = image.convert('L')
            
            # Increase contrast with lower enhancement
            processed = ImageEnhance.Contrast(processed).enhance(1.5)  # Reduced from 2.0
            
            # Increase sharpness slightly
            processed = ImageEnhance.Sharpness(processed).enhance(1.2)
            
            # Upscale image with higher quality
            w, h = processed.size
            processed = processed.resize((w*3, h*3), Image.Resampling.LANCZOS)  # Increased scale factor
            
            # Convert to numpy array for additional processing
            img_array = np.array(processed)
            
            # Apply adaptive thresholding
            block_size = 25
            img_array = img_array.astype(np.uint8)
            binary = cv2.adaptiveThreshold(
                img_array,
                255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY,
                block_size,
                10
            )
            
            # Denoise
            denoised = cv2.fastNlMeansDenoising(binary)
                    
            # Convert back to PIL
            processed = Image.fromarray(denoised)
                    
            # Save processed image for debugging in run folder
            if debugging_the_image_quality:
                if hasattr(self, '_run_directory') and self._run_directory:
                    # Use the image name from the run directory context
                    proc_path = run_folder / f'ocr_processed_{Path(self._image_name_for_saving).stem}.png'
                else:
                    # Fallback to timestamp if no run directory context
                    proc_path = run_folder / f'ocr_processed_{int(time.time())}.png'
                processed.save(proc_path)
                self.logger.debug("    Saved processed image to: %s", os.path.abspath(proc_path))
                # Store the processed image path for retrieval
                self._last_processed_image_path = str(proc_path)
                    
            return processed

        except Exception as e:
            self.logger.error("Image preprocessing failed: %s", str(e))

        
    def extract_text(self, image: Image.Image, page_info: Dict = None) -> str:
        """
        Extract text from a single image using Tesseract OCR.
        
        Args:
            image: PIL Image to process
            page_info: Optional dict with page information
        
        Returns:
            str: Extracted text or empty string if extraction fails
        """
        try:
            # Log page info if available
            if page_info:
                self.logger.info("Processing page %s/%s (size: %sx%s)", page_info.get('page_num', '?'), page_info.get('total_pages', '?'), image.width, image.height)

            # Preprocess image
            processed_image = self._preprocess_image(image)
            
            # Save debug image if enabled
            #debugging_the_image_quality = True  # Enable for debugging
            #if debugging_the_image_quality:
            #    debug_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'debug_output')
            #    os.makedirs(debug_dir, exist_ok=True)
            #    debug_path = os.path.join(debug_dir, f'ocr_debug_{int(time.time())}.png')
            #    processed_image.save(debug_path)
            #    self.logger.debug("Saved preprocessed image to: %s", os.path.abspath(debug_path))
            
            # Extract text using tesseract
            text = pytesseract.image_to_string(
                processed_image,
                lang='fin',
                config=self.tesseract_config
            )

            # Clean and validate extracted text
            text = text.strip()
            
            # Log results
            char_count = len(text)
            line_count = text.count('\n') + 1
            self.logger.info("OCR successful: %s lines, %s characters", line_count, char_count)
            
            # Log text preview in debug mode
            if self.logger.isEnabledFor(logging.DEBUG):
                preview = text[:500] + ("..." if len(text) > 500 else "")
                self.logger.debug("OCR text preview:\n%s", preview)
            
            return text

        except Exception as e:
            self.logger.error("OCR extraction failed: %s", str(e), exc_info=True)
            return ""

    def is_likely_blank_page(self, ocr_text: str, min_valid_chars: int = 10) -> bool:
        """
        Check if OCR text indicates a blank or meaningless page.
        
        Args:
            ocr_text: OCR extracted text
            min_valid_chars: Minimum number of valid characters required
            
        Returns:
            bool: True if page appears to be blank/meaningless
        """
        if not ocr_text or len(ocr_text.strip()) < min_valid_chars:
            return True
            
        # Remove noise characters including various line-like characters
        noise_pattern = r'[.,/|\\{}\[\]()_\-–—=+<>!†‡§¶©®™°\s\n\r\t]+'
        cleaned_text = re.sub(noise_pattern, '', ocr_text)
        
        # Count valid characters (letters and numbers)
        valid_chars = sum(1 for c in cleaned_text if c.isalnum())
        
        # Check for repeating patterns that might indicate noise
        if valid_chars < min_valid_chars:
            # Look for repeating patterns of special characters
            repeating_chars = re.findall(r'(.)\1{2,}', ocr_text)  # 3 or more repeating chars
            if repeating_chars:
                self.logger.debug("Found repeating noise patterns: %s", repeating_chars)
                return True
                
            # Check for alternating patterns (like /-/-/-)
            alternating = re.findall(r'(.)(.)(\1\2){2,}', ocr_text)
            if alternating:
                self.logger.debug("Found alternating noise patterns: %s", alternating)
                return True
        
        return valid_chars < min_valid_chars


class OCRManager:
    """Manages OCR extraction across multiple pages/images."""
    
    def __init__(self, logger: Optional[logging.Logger] = None, config: Dict = None):
        """Initialize OCR manager with configured strategies."""
        # Use the same logger instance for both manager and strategy
        self.logger = logger or logging.getLogger(__name__)
        self.MIN_TEXT_LENGTH = 10
        self.config = config or {}
        
        # Pass our logger instance to TesseractOCR to avoid creating a new one
        self.ocr_strategy = TesseractOCR(logger=self.logger)
        
        
        # Default engine
        self.default_engine = self.config.get('default_engine', 'tesseract')
        
        self.logger.debug("Initialized OCRManager with default engine: %s", self.default_engine)


    def process_image(self, image: Image.Image, page_info: Dict = None, engine: str = None) -> str:
        """
        Process a single image with OCR using Tesseract.
        
        Args:
            image: PIL Image to process
            page_info: Optional dict with page information
            engine: OCR engine to use (only 'tesseract' supported)
        
        Returns:
            str: Extracted text from the image
        """
        # Ensure we're using tesseract regardless of input
        if engine and engine != 'tesseract':
            self.logger.warning(f"Engine '{engine}' not supported, using tesseract")
            
        # Pass run directory context to the OCR strategy
        if hasattr(self, '_run_directory'):
            self.ocr_strategy._run_directory = self._run_directory
        if hasattr(self, '_image_name_for_saving'):
            self.ocr_strategy._image_name_for_saving = self._image_name_for_saving
            
        # Process with Tesseract OCR
        result = self.ocr_strategy.extract_text(image, page_info)
        
        # Get the processed image path from the strategy if available
        if hasattr(self.ocr_strategy, '_last_processed_image_path'):
            self._last_processed_image_path = self.ocr_strategy._last_processed_image_path
            
        return result

    def process_pages(self, pages: List[Union[Image.Image, fitz.Page]], page_info: List[Dict] = None, 
                     engine: str = None) -> List[str]:
        """
        Process multiple pages with OCR.
        
        Args:
            pages: List of PIL Images or PyMuPDF pages
            page_info: Optional list of page information dicts
            engine: OCR engine to use (only 'tesseract' supported)
            
        Returns:
            List[str]: List of extracted text strings
        """
        results = []
        
        for i, page in enumerate(pages):
            info = page_info[i] if page_info else {'page_num': i + 1, 'total_pages': len(pages)}
            
            # If page is PyMuPDF, convert to PIL
            if isinstance(page, fitz.Page):
                # Try built-in text extraction first
                text = page.get_text().strip()
                if len(text) >= self.MIN_TEXT_LENGTH:
                    results.append(text)
                    continue
                    
                # Convert to image for OCR
                zoom = 2.0
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(
                    matrix=mat,
                    colorspace=fitz.csRGB,
                    alpha=False,
                    annots=True
                )
                page = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            
            # Process image with Tesseract
            text = self.ocr_strategy.extract_text(page, info)
            results.append(text)
            
        return results
def process_pages_sync(self, pages: List[Union[Image.Image, fitz.Page]], page_info: List[Dict] = None,
                      engine: str = None) -> List[str]:
    """
    Process multiple pages with OCR synchronously.
    
    Args:
        pages: List of PIL Images or PyMuPDF pages
        page_info: Optional list of page information dicts
        engine: OCR engine to use (only 'tesseract' supported)
        
    Returns:
        List[str]: List of extracted text strings
    """
    results = []
    
    for i, page in enumerate(pages):
        info = page_info[i] if page_info else {'page_num': i + 1, 'total_pages': len(pages)}
        
        # If page is PyMuPDF, convert to PIL
        if isinstance(page, fitz.Page):
            # Try built-in text extraction first
            text = page.get_text().strip()
            if len(text) >= self.MIN_TEXT_LENGTH:
                results.append(text)
                continue
                
            # Convert to image for OCR
            zoom = 2.0
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(
                matrix=mat,
                colorspace=fitz.csRGB,
                alpha=False,
                annots=True
            )
            page = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        
        # Process image with Tesseract
        text = self.ocr_strategy.extract_text(page, info)
        results.append(text)
        
    return results