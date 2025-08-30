"""
Image processing utilities for LLM Optimizer.

This module provides utilities for processing images before sending them to LLM APIs.
"""

import base64
import logging
from pathlib import Path
from typing import Optional, Tuple
from PIL import Image
import io

logger = logging.getLogger(__name__)


class ImageProcessor:
    """Utility class for processing images for LLM consumption."""
    
    @staticmethod
    def encode_image_to_base64(image_path: str) -> str:
        """
        Encode an image file to base64 string.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Base64 encoded string of the image
        """
        try:
            with open(image_path, "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                logger.debug(f"Successfully encoded image: {image_path}")
                return encoded_string
        except Exception as e:
            logger.error(f"Failed to encode image {image_path}: {e}")
            raise
    
    @staticmethod
    def resize_image_if_needed(image_path: str, max_size: Tuple[int, int] = (1024, 1024)) -> str:
        """
        Resize image if it exceeds maximum dimensions.
        
        Args:
            image_path: Path to the image file
            max_size: Maximum width and height as tuple
            
        Returns:
            Path to the processed image (original if no resize needed)
        """
        try:
            with Image.open(image_path) as img:
                width, height = img.size
                
                if width <= max_size[0] and height <= max_size[1]:
                    logger.debug(f"Image {image_path} is within size limits")
                    return image_path
                
                # Calculate new dimensions maintaining aspect ratio
                ratio = min(max_size[0] / width, max_size[1] / height)
                new_size = (int(width * ratio), int(height * ratio))
                
                # Resize image
                resized_img = img.resize(new_size, Image.Resampling.LANCZOS)
                
                # Save to temporary file
                temp_path = image_path.replace('.', '_resized.')
                resized_img.save(temp_path, quality=95, optimize=True)
                
                logger.info(f"Resized image from {img.size} to {new_size}")
                return temp_path
                
        except Exception as e:
            logger.error(f"Failed to resize image {image_path}: {e}")
            return image_path  # Return original if resize fails
    
    @staticmethod
    def get_image_info(image_path: str) -> dict:
        """
        Get basic information about an image.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary with image information
        """
        try:
            with Image.open(image_path) as img:
                info = {
                    "format": img.format,
                    "mode": img.mode,
                    "size": img.size,
                    "width": img.width,
                    "height": img.height,
                    "file_size": Path(image_path).stat().st_size
                }
                logger.debug(f"Image info for {image_path}: {info}")
                return info
        except Exception as e:
            logger.error(f"Failed to get image info for {image_path}: {e}")
            return {}
    
    @staticmethod
    def validate_image_format(image_path: str) -> bool:
        """
        Validate that the image is in a supported format.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            True if format is supported, False otherwise
        """
        supported_formats = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp'}
        file_extension = Path(image_path).suffix.lower()
        
        if file_extension in supported_formats:
            logger.debug(f"Image format {file_extension} is supported")
            return True
        else:
            logger.warning(f"Image format {file_extension} is not supported")
            return False


def process_image_for_llm(image_path: str, max_size: Tuple[int, int] = (1024, 1024)) -> str:
    """
    Process an image for LLM consumption.
    
    Args:
        image_path: Path to the image file
        max_size: Maximum dimensions for the image
        
    Returns:
        Path to the processed image
    """
    processor = ImageProcessor()
    
    # Validate format
    if not processor.validate_image_format(image_path):
        raise ValueError(f"Unsupported image format: {Path(image_path).suffix}")
    
    # Resize if needed
    processed_path = processor.resize_image_if_needed(image_path, max_size)
    
    return processed_path
