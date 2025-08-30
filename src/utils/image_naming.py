"""
Utility functions for generating human-readable names for image files.
"""

import re
from pathlib import Path
from typing import Dict, Optional


def generate_friendly_image_name(filename: str, ground_truth_content: str) -> str:
    """
    Generate a human-readable name for an image based on its ground truth content.
    
    Args:
        filename: The original filename
        ground_truth_content: The text content extracted from the image
        
    Returns:
        A friendly, human-readable name describing the image content
    """
    if not ground_truth_content:
        return "Document"
        
    content = ground_truth_content.lower().strip()
    
    # Common patterns for different document types - order matters for priority
    patterns = [
        # Receipts and invoices (highest priority)
        (r'(s-market|hok-elanto|k008|m015663|bonusta|card transaction|alv|vero|veroton|verollinen|yhteensä)', 'Receipt'),
        (r'(receipt|invoice|bill|payment|transaction|card|mastercard|visa)', 'Receipt'),
        
        # Product comparisons and recommendations (check before shopping patterns to avoid false matches)
        (r'(recommendation|comparison|headset|apple vision|meta quest|htc vive|steamvr)', 'Product Comp'),
        (r'(country of origin|mac integration|virtual screen|quality)', 'Product Comp'),
        
        # Shopping lists and notes (check after product comparison to avoid false matches)
        (r'(kulta|ikävöin|puuttuu|omenoita|pastaa|etikka|wc-paperi|kaurahiutaleet)', 'Shopping'),
        (r'(shopping|list|buy|purchase|item|product)', 'Shopping'),
        
        # Travel and service information (check before menu patterns to avoid false matches)
        (r'(settling in|1st service|pillow|kussen|blanket|deken|earbuds|oordopjes|sleep kit|slaapkit)', 'Travel'),
        (r'(in-flight|flight|hot towel|warme handdoek|water bottle|fles water)', 'Travel'),
        (r'(wi-fi|wifi|entertainment|entertainment tijdens)', 'Travel'),
        
        # Menus and food (check after travel patterns to avoid false matches)
        (r'(menu|food|dish|entrée|chicken|pasta|salad|dessert)', 'Menu'),
        (r'(seared|rosemary|truffle|mashed potatoes|green beans|carrots)', 'Menu'),
        (r'(pasta duet|ravioli|pomodoro|parmesan|alfredo)', 'Menu'),
        (r'(thai chicken salad|sesame ginger|dressing)', 'Menu'),
        
        # Forms and official documents
        (r'(form|application|document|official|government)', 'Official'),
        (r'(license|permit|certificate|registration)', 'Official'),
    ]
    
    # Check for matches
    for pattern, friendly_name in patterns:
        if re.search(pattern, content):
            return friendly_name
    
    # If no specific pattern matches, try to infer from content structure
    lines = content.split('\n')
    non_empty_lines = [line.strip() for line in lines if line.strip()]
    
    if len(non_empty_lines) <= 3:
        return "Note"
    elif len(non_empty_lines) <= 8:
        return "Medium"
    else:
        return "Long"


def truncate_filename(filename: str, max_length: int = 20) -> str:
    """
    Smartly truncate a filename to fit within max_length while preserving uniqueness.
    
    Args:
        filename: The filename to truncate
        max_length: Maximum length for the truncated filename
        
    Returns:
        Truncated filename that fits within max_length
    """
    if len(filename) <= max_length:
        return filename
    
    # Remove file extension for truncation
    name_parts = filename.rsplit('.', 1)
    base_name = name_parts[0]
    extension = f".{name_parts[1]}" if len(name_parts) > 1 else ""
    
    # Calculate how much we can keep from the base name
    available_length = max_length - len(extension)
    
    if available_length <= 3:
        # Very short space, just show extension or first few chars
        return filename[:max_length-3] + "..."
    
    # Keep start and end of filename, truncate middle
    start_length = available_length // 2
    end_length = available_length - start_length - 3  # -3 for "..."
    
    if end_length <= 0:
        # Not enough space for both start and end
        return base_name[:available_length-3] + "..." + extension
    
    truncated = base_name[:start_length] + "..." + base_name[-end_length:] + extension
    return truncated


def get_image_display_name(filename: str, ground_truth_content: str, include_filename: bool = True, max_filename_length: int = 20) -> str:
    """
    Get a display name for an image that includes both friendly name and truncated filename.
    
    Args:
        filename: The original filename
        ground_truth_content: The text content extracted from the image
        include_filename: Whether to include the filename in the display name
        max_filename_length: Maximum length for the filename part
        
    Returns:
        A formatted display name
    """
    friendly_name = generate_friendly_image_name(filename, ground_truth_content)
    
    if include_filename:
        # Extract just the filename without path and truncate it
        clean_filename = Path(filename).name
        truncated_filename = truncate_filename(clean_filename, max_filename_length)
        return f"{friendly_name} ({truncated_filename})"
    else:
        return friendly_name


def create_image_name_mapping(image_results: list) -> Dict[str, str]:
    """
    Create a mapping from image filenames to their friendly names.
    
    Args:
        image_results: List of benchmark results containing image names and ground truth
        
    Returns:
        Dictionary mapping filenames to friendly names
    """
    name_mapping = {}
    
    for result in image_results:
        if hasattr(result, 'image_name') and hasattr(result, 'ground_truth'):
            filename = Path(result.image_name).name
            # Only process if ground truth exists and is not None
            if result.ground_truth:
                friendly_name = get_image_display_name(filename, result.ground_truth)
                name_mapping[filename] = friendly_name
    
    return name_mapping
