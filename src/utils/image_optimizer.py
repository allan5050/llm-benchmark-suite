from dataclasses import dataclass
from pathlib import Path
import time
import io
from PIL import Image
import numpy as np
import logging
from typing import List, Dict, Optional
import uuid

@dataclass
class ImageOptimizationMetrics:
    """Stores metrics about image optimization process"""
    original_size_kb: float
    optimized_size_kb: float
    original_tokens: int
    optimized_tokens: int
    reduction_percentage: float
    is_blank_page: bool = False

@dataclass
class ProcessingMetrics:
    """Tracks overall image processing metrics across multiple images"""
    total_images: int = 0
    successful_images: int = 0
    failed_images: int = 0
    total_original_size_kb: float = 0.0
    total_optimized_size_kb: float = 0.0
    total_original_tokens: int = 0
    total_optimized_tokens: int = 0
    average_reduction_percentage: float = 0.0
    processing_time: float = 0.0
    errors: Dict[str, int] = None

    def __post_init__(self):
        if self.errors is None:
            self.errors = {}

    def update_from_optimization(self, metrics: ImageOptimizationMetrics, success: bool = True):
        """Update metrics from a single image optimization"""
        self.total_images += 1
        if success:
            self.successful_images += 1
            self.total_original_size_kb += metrics.original_size_kb
            self.total_optimized_size_kb += metrics.optimized_size_kb
            self.total_original_tokens += metrics.original_tokens
            self.total_optimized_tokens += metrics.optimized_tokens
            
            # Update running average of reduction percentage
            self.average_reduction_percentage = (
                (self.average_reduction_percentage * (self.successful_images - 1) + 
                 metrics.reduction_percentage) / self.successful_images
            )
        else:
            self.failed_images += 1

    def add_error(self, error_type: str):
        """Track error occurrences by type"""
        self.errors[error_type] = self.errors.get(error_type, 0) + 1

    def __str__(self) -> str:
        """Format metrics as human-readable string"""
        return (
            f"Image Processing Summary:\n"
            f"Total Images: {self.total_images}\n"
            f"Successful: {self.successful_images}\n"
            f"Failed: {self.failed_images}\n"
            f"Original Size: {self.total_original_size_kb:.2f}KB\n"
            f"Optimized Size: {self.total_optimized_size_kb:.2f}KB\n"
            f"Original Tokens: {self.total_original_tokens:,}\n"
            f"Optimized Tokens: {self.total_optimized_tokens:,}\n"
            f"Average Reduction: {self.average_reduction_percentage:.1f}%\n"
            f"Processing Time: {self.processing_time:.2f}s\n"
            f"Errors: {dict(self.errors)}"
        )

class ImageOptimizer:
    """Optimizes images for LLM processing while preserving text readability."""
    
    def __init__(self, debug_output: bool = False):
        """
        Initialize the optimizer
        
        Args:
            debug_output: If True, saves before/after images to disk
        """
        self.logger = logging.getLogger('image_optimizer')
        self.debug_output = True #debug_output
        self.debug_dir = Path("debug_images")
        
        # Create debug directory first if debug output is enabled
        if self.debug_output:
            try:
                self.debug_dir.mkdir(parents=True, exist_ok=True)
                self.logger.info(f"Debug output enabled. Images will be saved to {self.debug_dir.absolute()}")
            except Exception as e:
                self.logger.error(f"Failed to create debug directory: {str(e)}")
                self.debug_output = False  # Disable debug output if directory creation fails
    
    @staticmethod
    def estimate_tokens(bytes_size: int) -> int:
        """Estimate number of tokens from bytes size of base64 encoded string"""
        base64_size = ((bytes_size + 2) // 3) * 4  # base64 encoding size
        return base64_size // 4  # approximate tokens (1 token ≈ 4 chars)
    
    @staticmethod
    def crop_whitespace(img: Image.Image) -> Image.Image:
        """Crop white space from image edges"""
        # Convert to grayscale if not already
        if img.mode != 'L':
            img = img.convert('L')
            
        # Get the image as numpy array
        img_array = np.array(img)
        
        # Find non-white pixels
        coords = np.argwhere(img_array < 250)  # threshold near white
        
        if len(coords) == 0:
            return img  # Return original if image is all white
            
        y_min, x_min = coords.min(axis=0)
        y_max, x_max = coords.max(axis=0)
        
        # Add small padding
        padding = 20
        y_min = max(0, y_min - padding)
        x_min = max(0, x_min - padding)
        y_max = min(img_array.shape[0], y_max + padding)
        x_max = min(img_array.shape[1], x_max + padding)
        
        return img.crop((x_min, y_min, x_max, y_max))

    def is_blank_page(self, img_array: np.ndarray, threshold: float = 0.996) -> bool:
        """
        Check if a page is blank (mostly one color).
        
        Args:
            img_array: Numpy array of the image
            threshold: Percentage of pixels that should be similar to determine if blank.
                      Default is 0.996 (99.6%) to better handle pages with sparse text.
            
        Returns:
            bool: True if page is considered blank
        """
        # Convert to grayscale if not already
        if len(img_array.shape) > 2:
            img_array = np.mean(img_array, axis=2)
        
        # Get the most common pixel value (background color)
        background = np.median(img_array)
        
        # Calculate percentage of pixels close to background color
        similar_pixels = np.sum(np.abs(img_array - background) < 10) / img_array.size
        
        # Enhanced logging with more context
        if similar_pixels < threshold:
            self.logger.debug(f"Page NOT blank (may have sparse text): {(1-similar_pixels)*100:.2f}% of pixels differ from background")
        else:
            self.logger.warning(f"Potential blank page detected: {similar_pixels*100:.2f}% similar pixels (threshold: {threshold*100:.1f}%)")
            self.logger.debug(f"Background color value: {background:.1f}, Image shape: {img_array.shape}")
        
        return similar_pixels > threshold

    def optimize_image(self, image_bytes: bytes, target_dpi: int = 200) -> bytes:
        """
        Optimize image for text recognition while reducing size.
        
        Args:
            image_bytes: Original image bytes
            target_dpi: Target DPI for resolution optimization
            
        Returns:
            bytes: Optimized image bytes
        """
        optimized_bytes, _ = self.optimize_image_with_metrics(image_bytes, target_dpi)
        return optimized_bytes

    def optimize_image_with_metrics(self, image_bytes: bytes, target_dpi: int = 200) -> tuple[bytes, ImageOptimizationMetrics]:
        """
        Optimize image and return both the optimized image and optimization metrics.
        
        Args:
            image_bytes: Original image bytes
            target_dpi: Target DPI for resolution optimization
            
        Returns:
            tuple: (optimized image bytes, optimization metrics)
        """
        try:
            self.logger.info("Starting image optimization")
            
            # Get original metrics
            original_size_kb = len(image_bytes) / 1024
            original_tokens = self.estimate_tokens(len(image_bytes))
            #self.logger.debug(f"Original image size: {original_size_kb:.2f}KB, tokens: {original_tokens:,}")
            
            try:
                # Convert bytes to PIL Image
                img = Image.open(io.BytesIO(image_bytes))
                #self.logger.debug(f"Loaded image: size={img.size}, mode={img.mode}")
                
                # Check if page is blank before any processing
                img_array = np.array(img)
                if self.is_blank_page(img_array):
                    #self.logger.info("Detected blank page - returning white image")
                    # Create a white image of the same size
                    white_img = Image.new('L', img.size, 255)
                    output = io.BytesIO()
                    white_img.save(output, format='PNG', optimize=True)
                    optimized_bytes = output.getvalue()
                    
                    metrics = ImageOptimizationMetrics(
                        original_size_kb=original_size_kb,
                        optimized_size_kb=len(optimized_bytes) / 1024,
                        original_tokens=original_tokens,
                        optimized_tokens=0,  # Blank page has no tokens
                        reduction_percentage=((original_size_kb - len(optimized_bytes) / 1024) / original_size_kb) * 100,
                        is_blank_page=True
                    )
                    return optimized_bytes, metrics
                
            except Exception as e:
                self.logger.error(f"Failed to load image: {str(e)}")
                raise
            
            if self.debug_output:
                try:
                    timestamp = int(time.time())
                    unique_id = str(uuid.uuid4())[:8]
                    debug_path = self.debug_dir / f"original_{timestamp}_{unique_id}.png"
                    img.save(debug_path)
                    self.logger.debug(f"Saved original image to {debug_path}")
                except Exception as e:
                    self.logger.error(f"Failed to save debug image: {str(e)}")
            
            try:
                # Crop whitespace
                #self.logger.debug("Cropping whitespace")
                img = self.crop_whitespace(img)
                #self.logger.debug(f"After cropping: size={img.size}")
            except Exception as e:
                self.logger.error(f"Failed to crop whitespace: {str(e)}")
                # Continue with uncropped image
                self.logger.warning("Continuing with uncropped image")
            
            try:
                # Convert to grayscale with better contrast
                #self.logger.debug("Converting to grayscale with enhanced contrast")
                img = img.convert('L')
                
                # Calculate new size maintaining target DPI
                original_dpi = img.info.get('dpi', (300, 300))[0]
                #self.logger.debug(f"Original DPI: {original_dpi}")
                
                if original_dpi > target_dpi:
                    # Increase minimum DPI for better text clarity
                    target_dpi = max(250, target_dpi)  # Minimum 250 DPI for text
                    #self.logger.debug(f"Using adjusted target DPI: {target_dpi}")
                    scale_factor = target_dpi / original_dpi
                    new_size = tuple(int(dim * scale_factor) for dim in img.size)
                    img = img.resize(new_size, Image.Resampling.LANCZOS)
                    #self.logger.debug(f"Resized to: {img.size}")
            except Exception as e:
                self.logger.error(f"Failed during grayscale conversion or resizing: {str(e)}")
                raise
            
            try:
                # Apply improved adaptive thresholding for better text contrast
                #self.logger.debug("Applying enhanced adaptive thresholding")
                img_array = np.array(img)
                
                # Enhance contrast before thresholding
                p2, p98 = np.percentile(img_array, (2, 98))
                img_array = np.clip(((img_array - p2) * (255.0 / (p98 - p2))), 0, 255).astype(np.uint8)
                
                # Adaptive thresholding with better parameters for text
                block_size = 31  # Odd number for better block centering
                C = 13  # Slightly adjusted constant
                
                # Calculate threshold using local stats
                mean = np.mean(img_array)
                std = np.std(img_array)
                threshold = mean - 0.3 * std  # Adjusted for better text preservation
                
                # Apply thresholding with slight smoothing for better character edges
                img_array = np.where(
                    img_array > threshold,
                    255,
                    np.clip((img_array * 0.95), 0, 254)  # Slight gradient for anti-aliasing
                ).astype(np.uint8)
                
                img = Image.fromarray(img_array)
                #self.logger.debug("Enhanced thresholding complete")
            except Exception as e:
                self.logger.error(f"Failed during enhanced thresholding: {str(e)}")
                raise
            
            try:
                # Save as optimized PNG with better quality settings
                #self.logger.debug("Saving optimized PNG with enhanced quality")
                output = io.BytesIO()
                img.save(output, format='PNG', optimize=True, quality=95)
                optimized_bytes = output.getvalue()
                #self.logger.debug("PNG optimization complete")
            except Exception as e:
                self.logger.error(f"Failed to save optimized PNG: {str(e)}")
                raise
            
            if self.debug_output:
                try:
                    unique_id = str(uuid.uuid4())[:8]
                    debug_path = self.debug_dir / f"optimized_{timestamp}_{unique_id}.png"
                    img.save(debug_path)
                    self.logger.debug(f"Saved optimized image to {debug_path}")
                except Exception as e:
                    self.logger.error(f"Failed to save debug image: {str(e)}")
            
            # Calculate metrics
            optimized_size_kb = len(optimized_bytes) / 1024
            optimized_tokens = self.estimate_tokens(len(optimized_bytes))
            reduction_percentage = ((original_size_kb - optimized_size_kb) / original_size_kb) * 100
            
            metrics = ImageOptimizationMetrics(
                original_size_kb=original_size_kb,
                optimized_size_kb=optimized_size_kb,
                original_tokens=original_tokens,
                optimized_tokens=optimized_tokens,
                reduction_percentage=reduction_percentage
            )
            
            #self.logger.info(
            #    f"Optimization complete:\n"
            #    f"Size: {original_size_kb:.1f}KB -> {optimized_size_kb:.1f}KB\n"
            #    f"Tokens: {original_tokens:,} -> {optimized_tokens:,}\n"
            #    f"Reduction: {reduction_percentage:.1f}%"
            #)
            
            return optimized_bytes, metrics
            
        except Exception as e:
            self.logger.error(f"Image optimization failed: {str(e)}")
            raise

    def process_batch(self, image_bytes_list: List[bytes], target_dpi: int = 200) -> tuple[List[bytes], ProcessingMetrics]:
        """
        Process a batch of images and return optimization metrics.
        
        Args:
            image_bytes_list: List of image bytes to process
            target_dpi: Target DPI for optimization
            
        Returns:
            tuple: (list of optimized image bytes, batch processing metrics)
        """
        start_time = time.time()
        metrics = ProcessingMetrics()
        optimized_images = []
        
        for idx, image_bytes in enumerate(image_bytes_list):
            try:
                optimized_bytes, opt_metrics = self.optimize_image_with_metrics(image_bytes, target_dpi)
                optimized_images.append(optimized_bytes)
                metrics.update_from_optimization(opt_metrics)
                
                #self.logger.info(
                #    f"Image {idx + 1}/{len(image_bytes_list)} optimized:\n"
                #    f"Size: {opt_metrics.original_size_kb:.1f}KB -> {opt_metrics.optimized_size_kb:.1f}KB\n"
                #    f"Tokens: {opt_metrics.original_tokens:,} -> {opt_metrics.optimized_tokens:,}\n"
                #    f"Reduction: {opt_metrics.reduction_percentage:.1f}%"
                #)
                
            except Exception as e:
                error_type = type(e).__name__
                self.logger.error(f"Failed to process image {idx + 1}: {str(e)}")
                metrics.add_error(error_type)
                metrics.update_from_optimization(None, success=False)
                optimized_images.append(None)
        
        metrics.processing_time = time.time() - start_time
        #self.logger.info(f"\n{metrics}")
        
        return optimized_images, metrics