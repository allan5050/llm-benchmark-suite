# src\document_processors\utils\safe_get.py
import re
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
import logging
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)

def safe_get(obj: Any, attr: Any, default: Any = None) -> Any:
    """Safely get an attribute, key, or index from an object.
    
    Args:
        obj: Object to get attribute from
        attr: Attribute name, key, or index (can be string or int)
        default: Default value if attribute not found
        
    Returns:
        Attribute value or default
    """
    try:
        if obj is None:
            logger.debug(f"Object is None when accessing attribute '{attr}'")
            return default
            
        # If attr is a list, delegate to safe_get_nested
        if isinstance(attr, list):
            return safe_get_nested(obj, attr, default)
            
        # Try as list index
        if isinstance(obj, (list, tuple)) and isinstance(attr, int):
            if 0 <= attr < len(obj):
                value = obj[attr]
                return value if value is not None else default
            else:
                logger.debug(f"Index {attr} out of range for {type(obj).__name__} with length {len(obj)}")
                return default
            
        # Try as attribute
        if hasattr(obj, attr):
            value = getattr(obj, attr)
            return value if value is not None else default
            
        # Try as dictionary key
        if isinstance(obj, dict) and attr in obj:
            value = obj[attr]
            return value if value is not None else default
        
        return default
    except Exception as e:
        logger.warning(f"Error accessing attribute '{attr}' on {type(obj).__name__}: {str(e)}")
        return default

def safe_get_enum_value(obj: Any, default: Any = None) -> Any:
    """Safely get the value from an enum object or return the object itself if it's not an enum.
    
    Args:
        obj: Object to get enum value from
        default: Default value if object is None or enum value cannot be determined
        
    Returns:
        Enum value, original object, or default
    """
    try:
        if obj is None:
            return default
        
        # Check for enum first (before other checks) since string enums are also strings
        if isinstance(obj, Enum):
            return obj.value
        
        # If it's already a string, return as-is
        if isinstance(obj, str):
            return obj
        
        # If it has a value attribute (like some enum-like objects), use it
        if hasattr(obj, 'value'):
            value = getattr(obj, 'value')
            return value if value is not None else obj
        
        # For any other object, return as-is
        return obj
        
    except Exception as e:
        logger.warning(f"Error getting enum value from {type(obj).__name__}: {str(e)}")
        return obj if obj is not None else default

def safe_get_provider_value(provider: Any, default: str = "unknown") -> str:
    """Safely get a provider value as a string, handling various provider types.
    
    Args:
        provider: Provider object (enum, string, or other)
        default: Default value if provider is None or cannot be determined
        
    Returns:
        Provider value as string
    """
    try:
        if provider is None:
            return default
        
        # Check for enum first (before str check) since string enums are also strings
        if isinstance(provider, Enum):
            return str(provider.value)
        
        # If it's already a string, return as-is
        if isinstance(provider, str):
            return provider
        
        # If it has a value attribute but isn't an enum, use it
        if hasattr(provider, 'value'):
            value = getattr(provider, 'value')
            if value is not None:
                return str(value)
        
        # For any other object, convert to string
        return str(provider)
        
    except Exception as e:
        logger.warning(f"Error getting provider value from {type(provider).__name__}: {str(e)}")
        return default

def safe_get_nested(obj: Any, path: List[Any], default: Any = None) -> Any:
    """Safely navigate nested objects or dictionaries with a path list.
    
    Args:
        obj: Starting object
        path: List of attributes/keys/indices to traverse (can be strings or integers)
        default: Default value if path not found
        
    Returns:
        Value at path or default
    """
    try:
        if not path:
            logger.debug("Empty path provided to safe_get_nested")
            return obj if obj is not None else default
            
        current = obj
        for i, key in enumerate(path):
            if current is None:
                logger.debug(f"Null encountered at path segment {i}: '{key}', returning default")
                return default
                
            current = safe_get(current, key)
            if current is None:
                logger.debug(f"Path traversal failed at segment {i}: '{key}', returning default")
                return default
                
        # Final check to ensure we don't return None when a default is provided
        return current if current is not None else default
    except Exception as e:
        logger.warning(f"Error traversing path {path}: {str(e)}, returning default")
        return default