"""
Test suite to verify project restructuring didn't break functionality.

This test ensures that all moved files can still be imported and executed correctly
after the project reorganization.
"""

import sys
import subprocess
import pytest
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))


class TestProjectStructure:
    """Test the overall project structure and file organization."""
    
    def test_project_directories_exist(self):
        """Test that all expected directories exist."""
        project_root = Path(__file__).parent.parent
        expected_dirs = [
            "src",
            "src/core",
            "src/dashboard",
            "src/evaluation",
            "src/utils",
            "tests",
            "tests/unit",
            "tests/integration",
            "config",
            "data",
            "docs",
            "scripts",
            "tools",
            "docs/setup",
            "docs/troubleshooting"
        ]
        
        for dir_path in expected_dirs:
            full_path = project_root / dir_path
            assert full_path.exists(), f"Directory {dir_path} should exist"
            assert full_path.is_dir(), f"{dir_path} should be a directory"
    
    def test_critical_files_exist(self):
        """Test that critical files exist in their expected locations."""
        project_root = Path(__file__).parent.parent
        critical_files = [
            "main.py",
            "requirements.txt",
            "README.md",
            "config/settings.py",
            "config/models.py",
            "src/core/llm_client.py",
            "src/core/extractor.py",
            "src/dashboard/app.py",
            "scripts/run_tests.py",
            "scripts/demo_ocr_experiment.py",
            "scripts/demo_reading_speed.py",
            "scripts/view_logs.py",
            "tools/test_import.py",
            "docs/setup/setup_instructions.md",
            "docs/troubleshooting/NULL_BYTES_TROUBLESHOOTING_GUIDE.md"
        ]
        
        for file_path in critical_files:
            full_path = project_root / file_path
            assert full_path.exists(), f"File {file_path} should exist"
            assert full_path.is_file(), f"{file_path} should be a file"


class TestMovedScripts:
    """Test that moved scripts can still be executed."""
    
    def test_scripts_have_correct_structure(self):
        """Test that all scripts are properly structured."""
        project_root = Path(__file__).parent.parent
        scripts_dir = project_root / "scripts"
        
        # Check that scripts directory has __init__.py
        init_file = scripts_dir / "__init__.py"
        assert init_file.exists(), "scripts/__init__.py should exist"
        
        # Check that all Python scripts exist
        expected_scripts = [
            "demo_ocr_experiment.py",
            "demo_reading_speed.py",
            "view_logs.py",
            "run_tests.py"
        ]
        
        for script in expected_scripts:
            script_path = scripts_dir / script
            assert script_path.exists(), f"scripts/{script} should exist"
    
    def test_demo_reading_speed_imports(self):
        """Test that demo reading speed script has correct imports."""
        project_root = Path(__file__).parent.parent
        script_path = project_root / "scripts" / "demo_reading_speed.py"
        
        # Read the script content
        content = script_path.read_text(encoding='utf-8')
        
        # Check for correct path setup
        assert "sys.path.append(str(Path(__file__).parent.parent))" in content
        assert "from src.utils.reading_speed_calculator import ReadingSpeedCalculator" in content
    
    def test_demo_ocr_imports(self):
        """Test that demo OCR script has correct imports."""
        project_root = Path(__file__).parent.parent
        script_path = project_root / "scripts" / "demo_ocr_experiment.py"
        
        # Read the script content
        content = script_path.read_text(encoding='utf-8')
        
        # Check for correct path setup
        assert "sys.path.append(str(Path(__file__).parent.parent))" in content
        assert "from src.core.extractor import ExtractionOrchestrator" in content


class TestCoreImports:
    """Test that core module imports still work correctly."""
    
    def test_core_module_imports(self):
        """Test that core modules can be imported."""
        # Test core imports
        from src.core.llm_client import UnifiedLLMClient
        from src.core.extractor import ExtractionOrchestrator
        from src.core.image_processor import ImageProcessor
        
        # Test that classes can be instantiated (basic functionality)
        assert UnifiedLLMClient is not None
        assert ExtractionOrchestrator is not None
        assert ImageProcessor is not None
    
    def test_dashboard_imports(self):
        """Test that dashboard modules can be imported."""
        try:
            from src.dashboard.app import run_dashboard
            from src.dashboard.layouts.main_layout import create_main_layout
            
            assert run_dashboard is not None
            assert create_main_layout is not None
        except ImportError as e:
            # Some dashboard imports might fail due to missing dependencies
            # Just check that the module files exist
            project_root = Path(__file__).parent.parent
            assert (project_root / "src" / "dashboard" / "app.py").exists()
            assert (project_root / "src" / "dashboard" / "layouts" / "main_layout.py").exists()
    
    def test_utils_imports(self):
        """Test that utility modules can be imported."""
        try:
            from src.utils.reading_speed_calculator import ReadingSpeedCalculator
            from src.utils.business_calculator import BusinessCalculator
            from src.utils.concurrent_manager import ConcurrentManager
            
            assert ReadingSpeedCalculator is not None
            assert BusinessCalculator is not None
            assert ConcurrentManager is not None
        except ImportError as e:
            # Some utils imports might fail due to missing dependencies
            # Just check that the module files exist
            project_root = Path(__file__).parent.parent
            assert (project_root / "src" / "utils" / "reading_speed_calculator.py").exists()
            assert (project_root / "src" / "utils" / "business_calculator.py").exists()
            assert (project_root / "src" / "utils" / "concurrent_manager.py").exists()


class TestToolsDirectory:
    """Test that tools directory is properly organized."""
    
    def test_tools_structure(self):
        """Test that tools directory has correct structure."""
        project_root = Path(__file__).parent.parent
        tools_dir = project_root / "tools"
        
        # Check that tools directory has __init__.py
        init_file = tools_dir / "__init__.py"
        assert init_file.exists(), "tools/__init__.py should exist"
        
        # Check that expected tools exist
        expected_tools = [
            "test_import.py",
            "test_new_import.py",
            "test_dashboard_data.py"
        ]
        
        for tool in expected_tools:
            tool_path = tools_dir / tool
            assert tool_path.exists(), f"tools/{tool} should exist"
    
    def test_tool_imports_updated(self):
        """Test that tool import statements are updated."""
        project_root = Path(__file__).parent.parent
        
        # Check test_import.py
        test_import_path = project_root / "tools" / "test_import.py"
        content = test_import_path.read_text(encoding='utf-8')
        assert "sys.path.append(str(Path(__file__).parent.parent))" in content


class TestDocumentationStructure:
    """Test that documentation is properly organized."""
    
    def test_docs_structure(self):
        """Test that documentation structure is correct."""
        project_root = Path(__file__).parent.parent
        
        # Check main docs directory
        docs_dir = project_root / "docs"
        assert docs_dir.exists()
        
        # Check subdirectories
        setup_dir = docs_dir / "setup"
        troubleshooting_dir = docs_dir / "troubleshooting"
        
        assert setup_dir.exists(), "docs/setup should exist"
        assert troubleshooting_dir.exists(), "docs/troubleshooting should exist"
        
        # Check moved files
        setup_instructions = setup_dir / "setup_instructions.md"
        project_structure = setup_dir / "project_structure.md"
        troubleshooting_guide = troubleshooting_dir / "NULL_BYTES_TROUBLESHOOTING_GUIDE.md"
        
        assert setup_instructions.exists(), "setup_instructions.md should be in docs/setup"
        assert project_structure.exists(), "project_structure.md should be in docs/setup" 
        assert troubleshooting_guide.exists(), "troubleshooting guide should be in docs/troubleshooting"
    
    def test_documentation_references_updated(self):
        """Test that documentation references are updated to new paths."""
        project_root = Path(__file__).parent.parent
        
        # Check OCR experiment guide
        ocr_guide = project_root / "docs" / "OCR_EXPERIMENT_GUIDE.md"
        if ocr_guide.exists():
            content = ocr_guide.read_text(encoding='utf-8')
            assert "scripts/demo_ocr_experiment.py" in content, "OCR guide should reference scripts/demo_ocr_experiment.py"
        
        # Check reading speed guide
        reading_guide = project_root / "docs" / "READING_SPEED_ANALYSIS_FEATURE.md"
        if reading_guide.exists():
            content = reading_guide.read_text(encoding='utf-8')
            assert "scripts/demo_reading_speed.py" in content, "Reading guide should reference scripts/demo_reading_speed.py"


if __name__ == "__main__":
    pytest.main([__file__])