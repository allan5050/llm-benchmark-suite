"""
Tests for safe_get utility functions.
"""

import pytest
from src.utils.safe_get import safe_get, safe_get_nested


class TestSafeGet:
    """Test cases for safe_get function."""
    
    def test_safe_get_dict_key(self):
        """Test safe_get with dictionary key access."""
        data = {"name": "test", "value": 42}
        assert safe_get(data, "name") == "test"
        assert safe_get(data, "value") == 42
        assert safe_get(data, "missing", "default") == "default"
    
    def test_safe_get_object_attribute(self):
        """Test safe_get with object attribute access."""
        class TestObj:
            def __init__(self):
                self.name = "test"
                self.value = 42
        
        obj = TestObj()
        assert safe_get(obj, "name") == "test"
        assert safe_get(obj, "value") == 42
        assert safe_get(obj, "missing", "default") == "default"
    
    def test_safe_get_none_object(self):
        """Test safe_get with None object."""
        assert safe_get(None, "anything") is None
        assert safe_get(None, "anything", "default") == "default"
    
    def test_safe_get_list_path(self):
        """Test safe_get with list path (delegates to safe_get_nested)."""
        data = {"user": {"profile": {"name": "test"}}}
        assert safe_get(data, ["user", "profile", "name"]) == "test"
        assert safe_get(data, ["user", "missing"], "default") == "default"


class TestSafeGetNested:
    """Test cases for safe_get_nested function."""
    
    def test_safe_get_nested_success(self):
        """Test successful nested access."""
        data = {"level1": {"level2": {"level3": "value"}}}
        path = ["level1", "level2", "level3"]
        assert safe_get_nested(data, path) == "value"
    
    def test_safe_get_nested_partial_path(self):
        """Test nested access with partial path."""
        data = {"level1": {"level2": {"level3": "value"}}}
        path = ["level1", "level2"]
        assert safe_get_nested(data, path) == {"level3": "value"}
    
    def test_safe_get_nested_missing_path(self):
        """Test nested access with missing path."""
        data = {"level1": {"level2": {"level3": "value"}}}
        path = ["level1", "level2", "level3", "missing"]
        assert safe_get_nested(data, path, "default") == "default"
    
    def test_safe_get_nested_empty_path(self):
        """Test nested access with empty path."""
        data = {"test": "value"}
        assert safe_get_nested(data, []) == data
        assert safe_get_nested(None, []) is None
        assert safe_get_nested(None, [], "default") == "default"
    
    def test_safe_get_nested_none_encountered(self):
        """Test nested access when None is encountered mid-path."""
        data = {"level1": None}
        path = ["level1", "level2", "level3"]
        assert safe_get_nested(data, path, "default") == "default"
    
    def test_safe_get_nested_exception_handling(self):
        """Test that exceptions are caught and default is returned."""
        # Create an object that raises an exception when accessed
        class ProblematicObj:
            def __getattr__(self, name):
                raise RuntimeError("Access denied")
        
        data = {"level1": ProblematicObj()}
        path = ["level1", "level2"]
        assert safe_get_nested(data, path, "default") == "default"


class TestSafeGetIntegration:
    """Integration tests for safe_get functions."""
    
    def test_complex_nested_structure(self):
        """Test with complex nested structure."""
        data = {
            "users": [
                {
                    "id": 1,
                    "profile": {
                        "name": "Alice",
                        "settings": {
                            "theme": "dark",
                            "notifications": True
                        }
                    }
                },
                {
                    "id": 2,
                    "profile": {
                        "name": "Bob",
                        "settings": {
                            "theme": "light",
                            "notifications": False
                        }
                    }
                }
            ]
        }
        
        # Test various access patterns
        assert safe_get(data, ["users", 0, "profile", "name"]) == "Alice"
        assert safe_get(data, ["users", 1, "profile", "settings", "theme"]) == "light"
        assert safe_get(data, ["users", 0, "profile", "settings", "missing"], "default") == "default"
        assert safe_get(data, ["users", 99, "profile", "name"], "default") == "default"
    
    def test_mixed_access_patterns(self):
        """Test mixing dictionary and attribute access."""
        class UserProfile:
            def __init__(self, name, age):
                self.name = name
                self.age = age
        
        data = {
            "user": UserProfile("Alice", 30),
            "metadata": {"created": "2024-01-01"}
        }
        
        assert safe_get(data, ["user", "name"]) == "Alice"
        assert safe_get(data, ["metadata", "created"]) == "2024-01-01"
        assert safe_get(data, ["user", "age"]) == 30
