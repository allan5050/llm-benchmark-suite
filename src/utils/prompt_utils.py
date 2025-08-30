"""
# src/core/prompt_utils.py
Prompt utilities for LLM interaction and response handling.

This module provides utilities for managing LLM prompts, responses, and JSON data
handling, with full support for international characters (ä, ö, etc.) in both
input and output processing.

Key Components:
- Document structure formatting
- JSON compression and processing
- Response text extraction
- Response validation
- Response saving and logging

Features:
- International character support
- JSON compression with format preservation
- Structured response validation
- Error recovery and logging
- File-based response persistence

Example:
    >>> doc = {"sections": [{"title": "Väestörekisteri", "content": "..."}]}
    >>> structure = create_document_structure_section(doc)
    >>> response = get_response_text(llm_output)
    >>> json_data = extract_json_from_llm_response(response)
"""

import logging
import json
import re
from typing import Any, Union, Dict, List, Optional, TypeVar, Tuple
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)
T = TypeVar('T', Dict, List, str)

def create_document_structure_section(doc_structure: Dict) -> str:
    """
    Create a formatted section describing document structure.
    
    Args:
        doc_structure: Document structure object containing sections and content
        
    Returns:
        str: Formatted string describing document structure
        
    Raises:
        ValueError: If document structure is invalid
    """
    try:
        if not doc_structure:
            return "No document structure available."

        # Build section text recursively
        sections_text = []
        for page in doc_structure.get('pages', []):
            for section in page.get('sections', []):
                section_text = f"Section Type: {section.get('type')}\n"
                
                # Add text preview if available
                if section.get('text'):
                    preview = section['text'][:50]
                    if len(section['text']) > 50:
                        preview += "..."
                    section_text += f"Text: {preview}\n"
                
                sections_text.append(section_text)
                
        return "\n".join(sections_text)
        
    except Exception as e:
        logger.error(f"Error creating document structure section: {str(e)}")
        return "Error creating document structure section"



def get_response_text(response: Any, logger: Optional[logging.Logger] = None) -> str:
    """
    Extract text content from LLM response, handling different response types.
    
    Args:
        response: Response from LLM (could be Message object or string)
        logger: Optional logger for debug info
        
    Returns:
        str: Extracted text content
        
    Raises:
        ValueError: If text content cannot be extracted
    """
    try:
        log = logger or logging.getLogger(__name__)
        
        def log_debug(msg: str, *args) -> None:
            """Log debug message if logger is available."""
            if logger:
                logger.debug(msg, *args)
                
        # Handle string input
        if isinstance(response, str):
            log_debug("Response is already a string (length: %d)", len(response))
            return response
            
        # Handle Gemini response (both sync and async)
        if str(type(response).__module__).startswith('google.genai.'):
            log_debug("Extracting text from Gemini response")
            try:
                # Access text from Gemini response
                if hasattr(response, 'text'):
                    text = response.text
                    log_debug("Found text in Gemini response (length: %d)", len(text))
                    return text
                # Try candidates if text not directly available
                if hasattr(response, 'candidates') and response.candidates:
                    for candidate in response.candidates:
                        if hasattr(candidate, 'content') and hasattr(candidate.content, 'parts'):
                            for part in candidate.content.parts:
                                if hasattr(part, 'text'):
                                    text = part.text
                                    log_debug("Found text in Gemini candidate part (length: %d)", len(text))
                                    return text
                        
                        # Handle case where content might be directly accessible
                        if hasattr(candidate, 'content') and hasattr(candidate.content, 'text'):
                            text = candidate.content.text
                            log_debug("Found text in Gemini candidate content (length: %d)", len(text))
                            return text
                            
                        # Handle case where candidate has text directly
                        if hasattr(candidate, 'text'):
                            text = candidate.text
                            log_debug("Found text in Gemini candidate (length: %d)", len(text))
                            return text
                            
            except Exception as e:
                log_debug("Failed to extract text from Gemini response: %s", str(e))
                raise ValueError(f"Could not extract text from Gemini response: {str(e)}")
            
        # Handle Message object (e.g. Anthropic returns <class 'anthropic.types.message.Message'>)
        if hasattr(response, 'content') and isinstance(response.content, list):
            log_debug("Extracting text from Message object content")
            if response.content and hasattr(response.content[0], 'text'):
                text = response.content[0].text
                log_debug("Found text in Message content (length: %d)", len(text))
                return text
            raise ValueError("Message object content has invalid structure")
            
        # Handle dictionary response
        if isinstance(response, dict) and 'content' in response:
            log_debug("Extracting text from dictionary content")
            if isinstance(response['content'], list) and response['content']:
                if isinstance(response['content'][0], dict) and 'text' in response['content'][0]:
                    text = response['content'][0]['text']
                    log_debug("Found text in dictionary content (length: %d)", len(text))
                    return text
            elif isinstance(response['content'], str):
                log_debug("Found string content in dictionary (length: %d)", len(response['content']))
                return response['content']
            raise ValueError("Dictionary content has invalid structure")
            
        raise ValueError("Unsupported response type: %s", type(response).__name__)
        
    except Exception as e:
        if logger:
            logger.error("Failed to extract response text: %s", str(e), exc_info=True)
        raise ValueError(f"Could not extract text from response: {str(e)}")

def extract_json_from_llm_response(response_text: Any, logger: Optional[logging.Logger] = None) -> str:
    """
    Extract JSON content from LLM response text with enhanced validation and repair.
    
    Args:
        response_text: Raw text from LLM response or Message object
        logger: Optional logger for debug info
        
    Returns:
        str: Clean JSON string
        
    Raises:
        ValueError: If JSON content cannot be extracted
    """
    try:
        log = logger or logging.getLogger(__name__)
        
        # First handle potential Message object using get_response_text
        if not isinstance(response_text, str):
            log.debug("Converting response of type %s to text", type(response_text))
            response_text = get_response_text(response_text)
            
        if not response_text:
            raise ValueError("Empty response text")
            
        def log_debug(msg: str, *args) -> None:
            """Log debug message if logger is available."""
            if logger:
                logger.debug(msg, *args)
                
        # Log full response length and preview
        full_length = len(response_text)
        log_debug("Processing response text (length: %d)", full_length)
        log_debug("Text preview: %s...", response_text[:500])
        
        # First try to parse as a JSON object that might contain nested JSON in content field
        try:
            parsed = json.loads(response_text)
            log_debug("Successfully parsed outer JSON structure")
            
            # Check if this is an API response with content field
            if isinstance(parsed, dict) and 'content' in parsed:
                log_debug("Found content field in response")
                for item in parsed['content']:
                    if isinstance(item, dict) and 'text' in item:
                        text_content = item['text']
                        log_debug("Found text content (length: %d)", len(text_content))
                        try:
                            # Try to parse the text content as JSON
                            json.loads(text_content)  # Validate
                            log_debug("Successfully extracted JSON from content.text field")
                            return text_content
                        except json.JSONDecodeError:
                            log_debug("Failed to parse content.text as JSON, continuing...")
                            pass
            
            # If we got here and the outer JSON is valid, return it
            if isinstance(parsed, dict):
                json.dumps(parsed)  # Validate
                log_debug("Using outer JSON structure")
                return response_text
                
        except json.JSONDecodeError:
            log_debug("Failed to parse outer structure as JSON, trying other methods...")
            pass

        # First try to find complete JSON object with balanced braces
        depth = 0
        start_idx = -1
        for i, char in enumerate(response_text):
            if char == '{':
                if depth == 0:
                    start_idx = i
                depth += 1
            elif char == '}':
                depth -= 1
                if depth == 0 and start_idx != -1:
                    json_str = response_text[start_idx:i+1]
                    try:
                        json.loads(json_str)  # Validate
                        log_debug("Successfully extracted complete JSON (length: %d)", len(json_str))
                        return json_str
                    except json.JSONDecodeError as je:
                        log_debug("Failed to parse extracted JSON: %s", str(je))
                        pass  # Continue to other methods if this fails

        # Store attempted JSON extractions for error reporting
        attempts = []
        
        # Try each marker pair
        markers = [
            ('```json', '```'),  # Code block with json
            ('```', '```'),      # Generic code block
        ]

        for start_marker, end_marker in markers:
            try:
                if start_marker in response_text:
                    parts = response_text.split(start_marker, 1)[1]
                    if end_marker in parts:
                        json_str = parts.split(end_marker, 1)[0].strip()
                        try:
                            json.loads(json_str)  # Test parse
                            log_debug("Successfully extracted JSON using markers: %s, %s", start_marker, end_marker)
                            return json_str
                        except json.JSONDecodeError as je:
                            attempts.append({
                                'method': f'markers ({start_marker}, {end_marker})',
                                'extracted': json_str[:200],
                                'error': str(je)
                            })
            except Exception as e:
                attempts.append({
                    'method': f'markers ({start_marker}, {end_marker})',
                    'error': str(e)
                })

        # Special handling for JSON braces
        try:
            # Find first '{' and matching closing '}'
            opening_idx = response_text.find('{')
            if opening_idx >= 0:
                # Track nested braces
                depth = 0
                for i in range(opening_idx, len(response_text)):
                    if response_text[i] == '{':
                        depth += 1
                    elif response_text[i] == '}':
                        depth -= 1
                        if depth == 0:
                            # Found matching closing brace
                            json_str = response_text[opening_idx:i+1]
                            try:
                                json.loads(json_str)  # Test parse
                                log_debug("Successfully extracted JSON using brace matching (length: %d)", len(json_str))
                                return json_str
                            except json.JSONDecodeError as je:
                                attempts.append({
                                    'method': 'brace matching',
                                    'extracted': json_str[:200],
                                    'error': str(je)
                                })
                            break
        except Exception as e:
            attempts.append({
                'method': 'brace matching',
                'error': str(e)
            })

        # If all attempts failed, construct detailed error message
        error_msg = ["Failed to extract valid JSON. Attempts:"]
        for attempt in attempts:
            error_msg.append(f"\nMethod: {attempt['method']}")
            if 'extracted' in attempt:
                error_msg.append(f"Extracted text: {attempt['extracted']}")
            error_msg.append(f"Error: {attempt['error']}")

        error_msg.append(f"\nOriginal response preview: {response_text[:500]}")
        raise ValueError("\n".join(error_msg))
            
    except Exception as e:
        if logger:
            logger.error("JSON extraction failed: %s", str(e))
        raise ValueError(f"Failed to extract JSON: {str(e)}")

def process_llm_response(response: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process and validate LLM response against expected structure.
    
    Args:
        response: Raw LLM response dictionary
        
    Returns:
        Dict[str, Any]: Validated and processed response
        
    Raises:
        ValueError: If response has invalid format
    """
    try:
        # Get raw text
        response_text = get_response_text(response)
        if not response_text:
            raise ValueError("Empty response text from LLM")

        logger.debug(f"\n=== Processing LLM Response ===")
        logger.debug(f"Raw response length: {len(response_text)}")

        # Extract JSON directly without compression
        return extract_json_from_llm_response(response_text)
        
        
    except Exception as e:
        if logger:
            logger.error(f"LLM response processing failed: {str(e)}")
        raise ValueError(f"Failed to process LLM response: {str(e)}")



# In prompt_utils.py

def save_llm_response(
    response_text: str,
    batch_num: int,
    log_root: Path = Path("logs"),
    timestamp: str = datetime.now().strftime("%Y%m%d_%H%M%S")
) -> Tuple[Path, Optional[Path]]:
    """
    Save LLM response text and errors with guaranteed file creation.
    
    Args:
        response_text: Raw response text
        batch_num: Batch number for filename
        log_root: Root logging directory
        timestamp: Timestamp for directory naming
        
    Returns:
        Tuple[Path, Optional[Path]]: Paths to response and error files (if any)
    """
    logger = logging.getLogger(__name__)
    
    # Create timestamped directory structure
    run_dir = log_root / f"run_{timestamp}"
    llm_dir = run_dir / "llm_responses"
    error_dir = run_dir / "llm_errors"
    
    for dir_path in [run_dir, llm_dir, error_dir]:
        dir_path.mkdir(parents=True, exist_ok=True)
        
    # Always save the raw response
    resp_file = llm_dir / f"batch_{batch_num}_response.json"
    err_file = None
    
    try:
        # Save response first
        with open(resp_file, "w", encoding="utf-8") as f:
            f.write("=== LLM Response ===\n")
            f.write(f"Timestamp: {timestamp}\n")
            f.write(f"Batch: {batch_num}\n\n")
            f.write(response_text or "[Empty Response]")
            
        logger.info(f"Saved LLM response to: {resp_file}")
        
        # Try to parse as JSON to validate
        try:
            json.loads(response_text)
        except json.JSONDecodeError as je:
            # If invalid JSON, create error file
            err_file = error_dir / f"batch_{batch_num}_error.txt"
            with open(err_file, "w", encoding="utf-8") as f:
                f.write("=== LLM Response Error ===\n")
                f.write(f"Timestamp: {timestamp}\n")
                f.write(f"Batch: {batch_num}\n\n")
                f.write("Raw Response:\n")
                f.write(response_text or "[Empty Response]\n\n")
                f.write(f"Error: Invalid JSON - {str(je)}\n")
                f.write(f"Error Location: Line {je.lineno}, Column {je.colno}\n")
            
            logger.warning(f"Saved error details to: {err_file}")
            
    except Exception as e:
        # If we fail to save response, create emergency error file
        err_file = error_dir / f"batch_{batch_num}_emergency_error.txt"
        try:
            with open(err_file, "w", encoding="utf-8") as f:
                f.write("=== EMERGENCY ERROR LOG ===\n")
                f.write(f"Timestamp: {timestamp}\n")
                f.write(f"Error saving response: {str(e)}\n\n")
                f.write("Attempted to save response:\n")
                f.write(response_text or "[Empty Response]")
        except Exception as emergency_e:
            logger.error(f"Emergency error file creation failed: {str(emergency_e)}")
            
    return resp_file, err_file