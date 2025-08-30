#!/usr/bin/env python3
"""
Comprehensive test suite for the Business Calculator functionality.
Tests core calculation logic, UI rendering, and dashboard integration.
"""

import pytest
import sys
import os

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.utils.business_calculator import (
    BusinessCalculator, BusinessProcess, EmployeeProfile, DocumentAnalyzer
)
from src.dashboard.layouts.calculator_layout import create_calculator_layout
from src.dashboard.layouts.main_layout import create_layout
from src.dashboard.app import app


class TestBusinessCalculatorCore:
    """Test core business calculator functionality."""
    
    def test_basic_calculations(self):
        """Test basic business impact calculations."""
        calculator = BusinessCalculator()
        
        # Create an employee profile
        employee = EmployeeProfile(
            annual_salary=60000,  # €60k annual salary
            overhead_percentage=0.3  # 30% overhead
        )
        calculator.set_employee_profile(employee)
        
        # Add some business processes
        processes = [
            BusinessProcess(
                name="Invoice Processing",
                manual_time_seconds=180,  # 3 minutes
                automated_time_seconds=15,  # 15 seconds
                documents_per_week=50,
                complexity_factor=1.5  # Financial data
            ),
            BusinessProcess(
                name="Receipt Processing",
                manual_time_seconds=60,  # 1 minute
                automated_time_seconds=10,  # 10 seconds
                documents_per_week=100,
                complexity_factor=1.0  # Simple text
            )
        ]
        
        for process in processes:
            calculator.add_business_process(process)
        
        # Calculate impact
        impact = calculator.calculate_impact()
        
        # Assertions
        assert impact.weekly_time_saved_hours > 0
        assert impact.weekly_cost_saved > 0
        assert impact.monthly_cost_saved > 0
        assert impact.annual_cost_saved > 0
        assert impact.roi_percentage > 0
        assert impact.payback_period_months > 0
    
    def test_document_analysis(self):
        """Test document complexity analysis."""
        analyzer = DocumentAnalyzer()
        
        # Test different document types
        test_documents = [
            ("Simple text document with basic information", "simple_text"),
            ("Invoice #12345 Amount: €500.00 Total: €600.00", "financial_data"),
            ("Contract Agreement Terms and Conditions Liability", "legal_documents"),
            ("Technical Specification Requirements Architecture", "technical_reports"),
            ("Form\tField1\tField2\nData1\tData2", "forms_and_tables")
        ]
        
        for text, expected_type in test_documents:
            detected_type = analyzer.estimate_complexity_from_text(text)
            word_count = analyzer.count_effective_words(text)
            
            assert detected_type == expected_type
            assert word_count > 0
    
    def test_time_estimation(self):
        """Test time estimation from word count."""
        calculator = BusinessCalculator()
        
        # Test different word counts and complexities
        test_cases = [
            (100, "simple_text", "Simple document"),
            (500, "financial_data", "Financial report"),
            (1000, "legal_documents", "Legal contract"),
            (200, "forms_and_tables", "Data form")
        ]
        
        for word_count, complexity, description in test_cases:
            manual_time = calculator.estimate_manual_time_from_words(word_count, complexity)
            automated_time = calculator.estimate_automated_time_from_words(word_count)
            time_saved = manual_time - automated_time
            
            assert manual_time > 0
            assert automated_time > 0
            assert time_saved > 0
    
    def test_industry_benchmarks(self):
        """Test industry benchmark data."""
        calculator = BusinessCalculator()
        benchmarks = calculator.get_industry_benchmarks()
        
        assert isinstance(benchmarks, dict)
        assert len(benchmarks) > 0
        
        # Check for expected benchmark keys (actual keys from implementation)
        expected_keys = ['average_manual_processing_time', 'average_automation_savings', 'typical_roi']
        for key in expected_keys:
            assert key in benchmarks
            assert isinstance(benchmarks[key], str)


class TestCalculatorUI:
    """Test calculator UI components and rendering."""
    
    def test_calculator_layout_creation(self):
        """Test that the calculator layout can be created."""
        layout = create_calculator_layout()
        
        assert layout is not None
        assert hasattr(layout, 'children')
        assert len(layout.children) > 0
    
    def test_calculator_in_main_layout(self):
        """Test that the main layout includes the calculator."""
        layout = create_layout()
        
        assert layout is not None
        
        # Check if calculator exists in the layout by looking for calculator-specific elements
        layout_str = str(layout)
        
        # Look for calculator-specific text or elements
        assert "annual-salary-input" in layout_str, "Calculator salary input not found in main layout"
        assert "Employee Profile" in layout_str, "Calculator employee profile section not found in main layout"
    
    def test_calculator_html_rendering(self):
        """Test that the calculator appears in the HTML output."""
        layout = create_calculator_layout()
        html_str = str(layout)
        
        # Check for calculator-specific elements
        calculator_indicators = [
            "Business Impact Calculator",
            "annual-salary-input",
            "process-name-input",
            "calculate-impact-btn",
            "calculator-results"
        ]
        
        found_indicators = []
        for indicator in calculator_indicators:
            if indicator in html_str:
                found_indicators.append(indicator)
        
        # At least 3 key elements should be present
        assert len(found_indicators) >= 3, f"Only found {len(found_indicators)}/5 indicators"
    
    def test_calculator_layout_structure(self):
        """Test the structure of the calculator layout."""
        layout = create_calculator_layout()
        
        assert hasattr(layout, 'children')
        assert layout.children is not None
        
        # Check for key sections
        html_str = str(layout)
        sections = [
            "Employee Profile",
            "Business Process Configuration", 
            "Current Processes",
            "Calculate Business Impact"
        ]
        
        for section in sections:
            assert section in html_str, f"Missing section: {section}"


class TestCalculatorIntegration:
    """Test calculator integration with the dashboard."""
    
    def test_dashboard_app_creation(self):
        """Test that the dashboard app can be created with calculator components."""
        assert app is not None
        assert hasattr(app, 'callback_map')
    
    def test_calculator_callbacks_registration(self):
        """Test that calculator callbacks are properly registered."""
        callback_map = app.callback_map
        calculator_callbacks = [cb for cb in callback_map.keys() if 'calculator' in str(cb).lower()]
        
        # Should have at least some calculator-related callbacks
        assert len(calculator_callbacks) > 0, "No calculator callbacks found"


class TestCalculatorEdgeCases:
    """Test calculator edge cases and error handling."""
    
    def test_empty_processes(self):
        """Test calculator with no business processes."""
        calculator = BusinessCalculator()
        employee = EmployeeProfile(annual_salary=50000, overhead_percentage=0.25)
        calculator.set_employee_profile(employee)
        
        # Should handle empty processes gracefully by raising an error
        with pytest.raises(ValueError, match="No processes or employee profile set"):
            calculator.calculate_impact()
    
    def test_zero_salary(self):
        """Test calculator with zero salary."""
        calculator = BusinessCalculator()
        employee = EmployeeProfile(annual_salary=0, overhead_percentage=0.3)
        calculator.set_employee_profile(employee)
        
        # Add a process
        process = BusinessProcess(
            name="Test Process",
            manual_time_seconds=60,
            automated_time_seconds=10,
            documents_per_week=10,
            complexity_factor=1.0
        )
        calculator.add_business_process(process)
        
        # Should handle zero salary gracefully
        impact = calculator.calculate_impact()
        assert impact.weekly_cost_saved == 0
        assert impact.roi_percentage == 0
    
    def test_extreme_values(self):
        """Test calculator with extreme values."""
        calculator = BusinessCalculator()
        employee = EmployeeProfile(annual_salary=1000000, overhead_percentage=0.9)
        calculator.set_employee_profile(employee)
        
        process = BusinessProcess(
            name="Extreme Process",
            manual_time_seconds=3600,  # 1 hour
            automated_time_seconds=1,   # 1 second
            documents_per_week=1000,
            complexity_factor=5.0
        )
        calculator.add_business_process(process)
        
        # Should handle extreme values without crashing
        impact = calculator.calculate_impact()
        assert impact.weekly_time_saved_hours > 0
        assert impact.weekly_cost_saved > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
