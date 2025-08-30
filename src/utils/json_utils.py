# json_utils.py
import json
import re
from typing import Any, Union, Dict, List
import logging
logger = logging.getLogger(__name__)


class JSONCompressor:
    """Utility class for compressing JSON data to reduce token count in LLM interactions."""

    def __init__(self):
        """Initialize with logging configuration."""
        self.logger = logging.getLogger(__name__)
        #self.logger.debug("Initializing JSONCompressor")


    def compress_json(self, data: Union[Dict, List, str], strip_nulls: bool = True, compress_strings: bool = True) -> Any:
        """Compress JSON data with enhanced logging."""
        try:
            logger = self.logger

            # First apply structure compression if strip_nulls is True
            if strip_nulls and isinstance(data, (dict, list)):
                data = self._compress_json_structure(data)
                if data is None:
                    return None

            # Process dictionary
            if isinstance(data, dict):
                #logger.debug("Compressing dictionary")
                #pre_size = len(json.dumps(data))
                result = self._compress_dict(data, strip_nulls, compress_strings)
                #post_size = len(json.dumps(result))
                #logger.debug(f"Dictionary compression: {pre_size} -> {post_size} bytes")
                return result

            # Process list
            elif isinstance(data, list):
                #logger.debug("Compressing list")
                #pre_size = len(json.dumps(data))
                result = self._compress_list(data, strip_nulls, compress_strings)
                #post_size = len(json.dumps(result))
                #logger.debug(f"List compression: {pre_size} -> {post_size} bytes")
                return result

            # Process string
            elif isinstance(data, str):
                # Quick check if the string is potentially JSON (avoid parsing obvious non-JSON)
                data_stripped = data.strip()
                if len(data_stripped) > 1 and ((data_stripped[0] == '{' and data_stripped[-1] == '}') or 
                                                (data_stripped[0] == '[' and data_stripped[-1] == ']')):
                    # Try parsing 
                    
                    try:
                        json_data = json.loads(data)
                        # Apply structure compression to parsed JSON
                        if strip_nulls:
                            json_data = self._compress_json_structure(json_data)
                            if json_data is None:
                                return None
                        return self._compress_dict(json_data, strip_nulls, compress_strings)
                    except json.JSONDecodeError:
                        pass  # Fall through to string handling
                
                # Handle as regular string
                return self._compress_string(data) if compress_strings else data

            #logger.debug("No compression performed - primitive value")
            return data

        except Exception as e:
            self.logger.error(f"Error compressing JSON data: {str(e)}", exc_info=True)
            return data


    @staticmethod
    def _compress_json_structure(data: Union[Dict, List]) -> Union[Dict, List]:
        """More aggressive JSON structure compression."""
        try:
            if isinstance(data, dict):
                # Remove empty arrays and null values
                result = {}
                for key, value in data.items():
                    if value is not None and value != [] and value != {}:
                        compressed_value = JSONCompressor._compress_json_structure(value)
                        if compressed_value is not None:
                            result[key] = compressed_value
                return result if result else None
            
            elif isinstance(data, list):
                # Compress list items and remove empty ones
                compressed = [
                    JSONCompressor._compress_json_structure(item)
                    for item in data
                    if item is not None
                ]
                return [item for item in compressed if item is not None]
            
            return data

        except Exception as e:
            logger.debug(f"JSON structure compression failed: {str(e)}")
            return data

    @staticmethod
    def _compress_json_string(data: Union[Dict, List]) -> str:
        """Convert JSON structure to minimal string representation."""
        try:
            # Use most aggressive JSON compression options
            return json.dumps(
                data,
                separators=(',', ':'),  # Remove whitespace after separators
                ensure_ascii=False,     # Allow UTF-8 characters
                sort_keys=True          # Consistent ordering
            ) 
        except Exception as e:
            logger.debug(f"JSON string compression failed: {str(e)}")
            return json.dumps(data)  # Fallback to normal JSON


    def _compress_dict(self, data: Dict, strip_nulls: bool = True, compress_strings: bool = True) -> Dict:
        """Compress dictionary with detailed logging."""
        try:
            result = {}
            for key, value in data.items():
                # Skip null values if requested
                if strip_nulls and value is None:
                    continue

                if isinstance(value, (dict, list)):
                    compressed_value = self.compress_json(value, strip_nulls, compress_strings)
                    result[key] = compressed_value  # Keep as dict/list, don't convert to string

                elif isinstance(value, str) and compress_strings:
                    result[key] = self._compress_string(value)
                else:
                    result[key] = value

            return result
            
        except Exception as e:
            self.logger.error(f"Error compressing dictionary: {e}", exc_info=True)
            return data

    def _compress_list(
        self,
        data: List,
        strip_nulls: bool,
        compress_strings: bool
    ) -> List:
        """Compress list values with error handling."""
        try:
            result = []
            for item in data:
                try:
                    compressed_item = self.compress_json(item, strip_nulls, compress_strings)
                    if compressed_item is not None or not strip_nulls:
                        result.append(compressed_item)
                except Exception as e:
                    self.logger.warning(f"Failed to compress list item: {str(e)}")
                    result.append(item)  # Keep original item on error
            return result

        except Exception as e:
            self.logger.error(f"List compression failed: {str(e)}", exc_info=True)
            return data  # Return original list if compression fails

    def _compress_string(self, text: str) -> str:
        """
        Compress string by removing extra whitespace while preserving semantic meaning.
        Handles nested JSON structures and preserves important formatting.
        """
        try:
            if not text:
                return text

            # Normalize newlines and remove extra whitespace
            text = text.replace('\r\n', '\n').replace('\r', '\n')
            lines = [' '.join(line.split()) for line in text.split('\n') if line.strip()]
            result = '\n'.join(lines)

            # Find and compress any JSON in the text
            json_pattern = r'({[\s\S]*?}|\[[\s\S]*?\])'
            def compress_json_block(match):
                json_block = match.group(0)
                # Directly try to parse as JSON
                try:
                    data = json.loads(json_block)
                    return json.dumps(data, separators=(',', ':'))
                except json.JSONDecodeError:
                    return json_block  # Return original if not valid JSON
                    
            result = re.sub(json_pattern, compress_json_block, result)
            
            # Remove all spaces around the JSON block
            result = re.sub(r'\s*({[\s\S]*?}|\[[\s\S]*?\])\s*', r'\1', result)
            
            # Remove spaces around colons in non-JSON parts
            result = re.sub(r'\s*:\s*(?!["{[])', ':', result)
            
            return result.strip()

        except Exception as e:
            self.logger.error(f"String compression failed: {str(e)}", exc_info=True)
            return text  # Return original string if compression fails

    def compress_json_aggressive(self, content: Union[Dict, List, str]) -> str:
        """Aggressively compress JSON content while preserving structure."""
        try:
            if isinstance(content, (dict, list)):
                return json.dumps(content, separators=(',', ':'))
            elif isinstance(content, str):
                try:
                    data = json.loads(content)
                    return json.dumps(data, separators=(',', ':'))
                except json.JSONDecodeError:
                    # First compress as text
                    text = self._compress_string(content)
                    
                    # Then do additional pass to find and compress any JSON blocks
                    json_pattern = r'({[\s\S]*?}|\[[\s\S]*?\])'
                    def compress_json_block(match):
                        try:
                            json_block = match.group(0)
                            data = json.loads(json_block)
                            return json.dumps(data, separators=(',', ':'))
                        except json.JSONDecodeError:
                            return match.group(0)
                    return re.sub(json_pattern, compress_json_block, text)
            else:
                return str(content)
        except Exception as e:
            self.logger.error("Error in compress_json_aggressive", exc_info=True)
            return str(content)

    def compress_content_aggressive(self, content: Union[str, Dict, List]) -> Union[str, Dict, List]:
        """Aggressively compress content with special handling for JSON structures and text."""
        try:
            if isinstance(content, dict):
                result = {}
                for key, value in content.items():
                    if value not in (None, "", [], {}, ()):
                        result[key] = self.compress_content_aggressive(value)
                return result
            elif isinstance(content, list):
                return [self.compress_content_aggressive(item) for item in content if item not in (None, "", [], {}, ())]
            elif isinstance(content, str):
                try:
                    data = json.loads(content)
                    return self.compress_content_aggressive(data)
                except json.JSONDecodeError:
                    return self._compress_string(content)
            return content
        except Exception as e:
            self.logger.error(f"Error in compress_content_aggressive: {e}", exc_info=True)
            return content

    def compress_prompt(self, prompt: str) -> str:
        """
        Compress a prompt string containing JSON data with improved compression.
        Handles nested JSON structures and preserves important formatting.
        """
        try:
            if not isinstance(prompt, str):
                self.logger.debug(f"Non-string input received (type: {type(prompt)}), converting to string")
                return str(prompt)

            # Skip compression for base64 content
            if self._is_base64_content(prompt):
                return prompt

            def find_json_blocks(text: str) -> list:
                # Rather than character-by-character, we could use regex for the initial match
                # and then validate structure afterward
                potential_blocks = []
                for match in re.finditer(r'(\{|\[).*?(\}|\])', text, re.DOTALL):
                    start, end = match.span()
                    json_block = text[start:end]
                    # Quick validation here before adding
                    if is_balanced(json_block):
                        potential_blocks.append((start, end))
                return potential_blocks
                
            def is_balanced(text):
                stack = []
                for char in text:
                    if char in "{[":
                        stack.append(char)
                    elif char in "}]":
                        if not stack:
                            return False
                        if (char == "}" and stack[-1] != "{") or (char == "]" and stack[-1] != "["):
                            return False
                        stack.pop()
                return len(stack) == 0

            # First pass: find and compress JSON blocks
            blocks = find_json_blocks(prompt)
            parts = []
            last_end = 0
            
            for start, end in sorted(blocks):
                # Add text before this block
                if start > last_end:
                    parts.append(prompt[last_end:start])
                
                # Get the potential JSON block
                json_block = prompt[start:end]
                
                # Directly try to parse as JSON
                try:
                    data = json.loads(json_block)
                    parts.append(json.dumps(data, separators=(',', ':'), ensure_ascii=False))
                    #self.logger.debug(f"Successfully compressed JSON block of length {len(json_block)}")
                except json.JSONDecodeError:
                    # Not valid JSON, use original
                    parts.append(json_block)
                
                last_end = end
            
            # Add remaining text
            if last_end < len(prompt):
                parts.append(prompt[last_end:])
            
            # Join the parts
            compressed = ''.join(parts)
            
            # Second pass: compress remaining text while preserving structure
            compressed = self._compress_string(compressed)
            
            return compressed

        except Exception as e:
            self.logger.error(f"Prompt compression failed: {str(e)}", exc_info=True)
            return prompt


    def _is_base64_content(self, text: str) -> bool:
        """
        Check if content appears to be base64 encoded.
        More robust checking for various base64 formats.
        """
        try:
            if not isinstance(text, str):
                return False
            if len(text) < 50:  # Minimum length for base64 image data
                return False
            
            # More comprehensive base64 pattern matching
            base64_pattern = r'^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$'
            return bool(re.match(base64_pattern, text.strip()))

        except Exception as e:
            self.logger.error(f"Base64 detection failed: {str(e)}", exc_info=True)
            return False


    def _make_hashable(self, data: Any) -> Any:
        """Convert unhashable types to hashable versions for caching."""
        if isinstance(data, dict):
            return tuple(sorted((k, self._make_hashable(v)) for k, v in data.items()))
        elif isinstance(data, list):
            return tuple(self._make_hashable(x) for x in data)
        elif isinstance(data, set):
            return frozenset(self._make_hashable(x) for x in data)
        return data

    def _compress_data(self, data: Any, strip_nulls: bool = True, compress_strings: bool = True) -> Any:
        """Internal compression implementation."""
        try:
            if isinstance(data, dict):
                return self._compress_dict(data, strip_nulls, compress_strings)
            elif isinstance(data, list):
                return self._compress_list(data, strip_nulls, compress_strings)
            elif isinstance(data, str) and compress_strings:
                return self._compress_string(data)
            return data

        except Exception as e:
            self.logger.error(f"Data compression failed: {str(e)}", exc_info=True)
            return data


    def _compress_json_string_aggressive(self, data: Union[Dict, List]) -> str:
        """
        Convert JSON structure to minimal string representation with no whitespace.
        Preserves empty objects and arrays.
        
        Args:
            data: Dict or List to compress
            
        Returns:
            str: Compressed JSON string
        """
        if isinstance(data, (dict, list)) and not data:
            # Preserve empty objects/arrays
            return "{}" if isinstance(data, dict) else "[]"
        
        try:
            # Check if object has model_dump method (Pydantic models)
            if hasattr(data, 'model_dump'):
                data = data.model_dump()
            
            return json.dumps(data, ensure_ascii=False, separators=(',', ':'))
        
        except TypeError as e:
            self.logger.error(f"Type error in _compress_json_string_aggressive: {str(e)}", exc_info=True)
            return str(data)
        except Exception as e:
            self.logger.error(f"Unexpected error in _compress_json_string_aggressive: {str(e)}", exc_info=True)
            return str(data)


    # Extra JSON cleaning for common LLM errors (like extra braces)
    def try_fix_malformed_json(self, json_str):
        """
        Attempt to fix common JSON malformations, particularly extra closing braces/brackets.
        
        Args:
            json_str (str): Potentially malformed JSON string
            
        Returns:
            str: Cleaned JSON string
        """
        try:
            # Count opening and closing braces/brackets
            open_braces = json_str.count('{')
            close_braces = json_str.count('}')
            open_brackets = json_str.count('[')
            close_brackets = json_str.count(']')
            
            cleaned_str = json_str
            
            # If we have more closing braces than opening, trim the extras
            if close_braces > open_braces:
                self.logger.debug(f"Fixing JSON with {close_braces-open_braces} extra closing braces")
                # Remove excess closing braces
                excess = close_braces - open_braces
                for _ in range(excess):
                    last_brace_index = cleaned_str.rstrip().rfind('}')
                    if last_brace_index > 0:
                        cleaned_str = cleaned_str[:last_brace_index] + cleaned_str[last_brace_index+1:]
            
            # Similarly for brackets
            if close_brackets > open_brackets:
                self.logger.debug(f"Fixing JSON with {close_brackets-open_brackets} extra closing brackets")
                excess = close_brackets - open_brackets
                for _ in range(excess):
                    last_bracket_index = cleaned_str.rstrip().rfind(']') 
                    if last_bracket_index > 0:
                        cleaned_str = cleaned_str[:last_bracket_index] + cleaned_str[last_bracket_index+1:]
            
            return cleaned_str
        except Exception as e:
            self.logger.error(f"Error fixing malformed JSON: {str(e)}")
            return json_str  # Return original if something goes wrong

def parse_llm_json(raw_text: str) -> Dict[str, Any]:
    """
    Parse JSON from LLM response with enhanced handling of escape sequences.
    
    Args:
        raw_text: Raw JSON string from LLM
        
    Returns:
        Dict: Parsed JSON data
    """
    logger = logging.getLogger(__name__)
    
    # Define valid escape sequences in JSON
    VALID_ESCAPES = {
        'n',  # newline
        'r',  # carriage return
        't',  # tab
        'b',  # backspace
        'f',  # form feed
        '"',  # double quote
        '/',  # forward slash
        '\\', # backslash
        'u'   # unicode escape (must be followed by exactly 4 hex digits)
    }
    
    try:
        cleaned_json = raw_text.strip()
        
        # Function to handle escape sequences
        def fix_escapes(match):
            full_seq = match.group(0)
            escaped_char = match.group(1)
            
            # If it's a valid escape sequence, keep it
            if escaped_char in VALID_ESCAPES:
                # For unicode escapes, verify it has 4 hex digits following
                if escaped_char == 'u':
                    next_chars = match.string[match.end():match.end()+4]
                    if re.match(r'[0-9a-fA-F]{4}', next_chars):
                        return full_seq
                    return '\n'  # Invalid unicode escape - replace with newline
                return full_seq
            
            # For unknown escape sequences, replace with newline
            return '\n'
        
        # Replace invalid escape sequences
        cleaned_json = re.sub(r'\\(.)', fix_escapes, cleaned_json)
        
        try:
            result = json.loads(cleaned_json)
            logger.debug("Successfully parsed JSON with escape sequence handling")
            return result
            
        except json.JSONDecodeError as e:
            logger.warning(f"JSON parsing failed after escape handling: {str(e)}")
            
            # If we still have a basic structure, try to salvage it
            if '"pages"' in cleaned_json and '"sections"' in cleaned_json:
                logger.info("Found valid structure, attempting to salvage data")
                pages_data = []
                current_page = {"number": 1, "sections": []}  # Initialize with default values
                
                # Basic structure extraction
                for line in cleaned_json.split('\n'):
                    if '"number":' in line:
                        # Only append if current_page has sections
                        if current_page and current_page.get("sections"):
                            pages_data.append(current_page)
                        # Try to extract page number, fallback to incrementing number if fails
                        try:
                            page_num = int(re.search(r'\d+', line).group())
                        except (AttributeError, ValueError):
                            page_num = len(pages_data) + 1
                        current_page = {"number": page_num, "sections": []}
                    elif '"type":' in line and '"text":' in line:
                        # Extract type and text even if malformed
                        type_match = re.search(r'"type":\s*"([^"]+)"', line)
                        text_content = line[line.find('"text":'):].split('"')[3]
                        if type_match:
                            section = {
                                "type": type_match.group(1),
                                "text": text_content
                            }
                            # Ensure current_page is properly initialized
                            if not isinstance(current_page, dict):
                                current_page = {"number": len(pages_data) + 1, "sections": []}
                            if "sections" not in current_page:
                                current_page["sections"] = []
                            current_page["sections"].append(section)
                
                # Don't forget to append the last page if it has sections
                if current_page and current_page.get("sections"):
                    pages_data.append(current_page)
                    
                return {"pages": pages_data}
            
            return {"pages": []}
            
    except Exception as e:
        logger.error(f"JSON parsing failed: {str(e)}")
        return {"pages": []}