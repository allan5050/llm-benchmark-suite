"""
Business Calculator Module for LLM Optimizer Dashboard

This module provides calculations for business impact metrics including:
- Time savings from LLM automation
- Cost savings based on salary and overhead
- ROI calculations for stakeholders
- Productivity improvements
"""

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta


@dataclass
class BusinessProcess:
    """Represents a business process that can be automated with LLM."""
    name: str
    manual_time_seconds: float
    automated_time_seconds: float
    documents_per_week: int
    complexity_factor: float = 1.0  # Multiplier for complex tasks like financial data
    
    @property
    def time_saved_per_document(self) -> float:
        """Time saved per document in seconds."""
        return max(0, self.manual_time_seconds - self.automated_time_seconds)
    
    @property
    def weekly_time_saved(self) -> float:
        """Total time saved per week in seconds."""
        return self.time_saved_per_document * self.documents_per_week
    
    @property
    def weekly_time_saved_hours(self) -> float:
        """Total time saved per week in hours."""
        return self.weekly_time_saved / 3600


@dataclass
class EmployeeProfile:
    """Represents an employee profile for cost calculations."""
    annual_salary: float
    overhead_percentage: float = 0.3  # 30% overhead (benefits, taxes, etc.)
    working_hours_per_week: float = 40.0
    working_weeks_per_year: float = 52.0
    
    @property
    def hourly_rate(self) -> float:
        """Calculate hourly rate including overhead."""
        total_annual_cost = self.annual_salary * (1 + self.overhead_percentage)
        total_hours = self.working_hours_per_week * self.working_weeks_per_year
        return total_annual_cost / total_hours
    
    @property
    def weekly_cost(self) -> float:
        """Weekly cost including overhead."""
        total_annual_cost = self.annual_salary * (1 + self.overhead_percentage)
        return total_annual_cost / self.working_weeks_per_year


@dataclass
class BusinessImpact:
    """Represents the business impact of LLM automation."""
    weekly_time_saved_hours: float
    weekly_cost_saved: float
    monthly_time_saved_hours: float
    monthly_cost_saved: float
    annual_time_saved_hours: float
    annual_cost_saved: float
    roi_percentage: float
    payback_period_months: float


class BusinessCalculator:
    """Main calculator class for business impact metrics."""
    
    # Standard assumptions for different document types
    DOCUMENT_COMPLEXITY_FACTORS = {
        "simple_text": 1.0,
        "financial_data": 1.5,  # More complex due to numbers, formatting
        "legal_documents": 1.8,  # Very complex due to legal language
        "technical_reports": 1.3,  # Moderate complexity
        "forms_and_tables": 1.4,  # Structured data complexity
        "handwritten_text": 1.6,  # OCR challenges
        "mixed_content": 1.2,  # Images, text, tables combined
    }
    
    # Standard time estimates for common tasks
    STANDARD_TASK_TIMES = {
        "data_entry": 120,  # 2 minutes per document
        "document_review": 180,  # 3 minutes per document
        "information_extraction": 150,  # 2.5 minutes per document
        "form_processing": 90,  # 1.5 minutes per form
        "invoice_processing": 200,  # 3.3 minutes per invoice
        "receipt_processing": 60,  # 1 minute per receipt
        "contract_analysis": 300,  # 5 minutes per contract
        "report_generation": 240,  # 4 minutes per report
    }
    
    def __init__(self):
        self.processes: List[BusinessProcess] = []
        self.employee_profile: Optional[EmployeeProfile] = None
    
    def add_business_process(self, process: BusinessProcess):
        """Add a business process to the calculator."""
        self.processes.append(process)
    
    def set_employee_profile(self, profile: EmployeeProfile):
        """Set the employee profile for cost calculations."""
        self.employee_profile = profile
    
    def calculate_impact(self) -> BusinessImpact:
        """Calculate the overall business impact of all processes."""
        if not self.processes or not self.employee_profile:
            raise ValueError("No processes or employee profile set")
        
        total_weekly_hours = sum(p.weekly_time_saved_hours for p in self.processes)
        total_weekly_cost = total_weekly_hours * self.employee_profile.hourly_rate
        
        # Monthly calculations (assuming 4.33 weeks per month)
        monthly_hours = total_weekly_hours * 4.33
        monthly_cost = total_weekly_cost * 4.33
        
        # Annual calculations
        annual_hours = total_weekly_hours * 52
        annual_cost = total_weekly_cost * 52
        
        # ROI calculation (assuming implementation cost is 3 months of savings)
        implementation_cost = monthly_cost * 3
        roi_percentage = ((annual_cost - implementation_cost) / implementation_cost) * 100 if implementation_cost > 0 else 0
        
        # Payback period
        payback_period = implementation_cost / monthly_cost if monthly_cost > 0 else 0
        
        return BusinessImpact(
            weekly_time_saved_hours=total_weekly_hours,
            weekly_cost_saved=total_weekly_cost,
            monthly_time_saved_hours=monthly_hours,
            monthly_cost_saved=monthly_cost,
            annual_time_saved_hours=annual_hours,
            annual_cost_saved=annual_cost,
            roi_percentage=roi_percentage,
            payback_period_months=payback_period
        )
    
    def get_process_breakdown(self) -> List[Dict]:
        """Get detailed breakdown of each process."""
        if not self.employee_profile:
            return []
        
        breakdown = []
        for process in self.processes:
            weekly_cost = process.weekly_time_saved_hours * self.employee_profile.hourly_rate
            monthly_cost = weekly_cost * 4.33
            annual_cost = weekly_cost * 52
            
            breakdown.append({
                "process_name": process.name,
                "weekly_hours_saved": round(process.weekly_time_saved_hours, 2),
                "weekly_cost_saved": round(weekly_cost, 2),
                "monthly_cost_saved": round(monthly_cost, 2),
                "annual_cost_saved": round(annual_cost, 2),
                "documents_per_week": process.documents_per_week,
                "time_saved_per_document": round(process.time_saved_per_document / 60, 2),  # in minutes
                "complexity_factor": process.complexity_factor
            })
        
        return breakdown
    
    @staticmethod
    def estimate_manual_time_from_words(word_count: int, complexity: str = "simple_text") -> float:
        """Estimate manual processing time based on word count and complexity."""
        # Average reading speed: 200-250 words per minute for comprehension
        # Processing time includes reading, understanding, and data entry
        base_words_per_minute = 225
        
        # Adjust for complexity
        complexity_factor = BusinessCalculator.DOCUMENT_COMPLEXITY_FACTORS.get(
            complexity, 1.0
        )
        
        # Calculate base time in seconds
        base_time_minutes = word_count / base_words_per_minute
        adjusted_time_minutes = base_time_minutes * complexity_factor
        
        # Add buffer for data entry and verification
        total_time_minutes = adjusted_time_minutes * 1.2
        
        return total_time_minutes * 60  # Convert to seconds
    
    @staticmethod
    def estimate_automated_time_from_words(word_count: int, model_efficiency: float = 0.1) -> float:
        """Estimate automated processing time based on word count and model efficiency."""
        # Base time for LLM processing (very fast compared to human)
        # model_efficiency: 0.1 means 10x faster than human
        base_time_seconds = 5  # Base overhead for API calls, processing
        
        # Time scales with document size but much less than human
        scaled_time = (word_count / 100) * 2  # 2 seconds per 100 words
        
        return base_time_seconds + scaled_time
    
    def create_sample_scenarios(self) -> List[Dict]:
        """Create sample business scenarios for demonstration."""
        scenarios = [
            {
                "name": "Invoice Processing",
                "description": "Extracting data from vendor invoices",
                "manual_time": 200,  # 3.3 minutes
                "automated_time": 15,  # 15 seconds
                "documents_per_week": 50,
                "complexity": "financial_data"
            },
            {
                "name": "Receipt Processing",
                "description": "Processing expense receipts",
                "manual_time": 60,  # 1 minute
                "automated_time": 10,  # 10 seconds
                "documents_per_week": 100,
                "complexity": "simple_text"
            },
            {
                "name": "Contract Review",
                "description": "Extracting key terms from contracts",
                "manual_time": 300,  # 5 minutes
                "automated_time": 20,  # 20 seconds
                "documents_per_week": 20,
                "complexity": "legal_documents"
            },
            {
                "name": "Form Processing",
                "description": "Processing application forms",
                "manual_time": 90,  # 1.5 minutes
                "automated_time": 12,  # 12 seconds
                "documents_per_week": 75,
                "complexity": "forms_and_tables"
            }
        ]
        
        return scenarios
    
    def get_industry_benchmarks(self) -> Dict:
        """Get industry benchmark data for comparison."""
        return {
            "average_manual_processing_time": "2-3 minutes per document",
            "average_automation_savings": "80-90% time reduction",
            "typical_roi": "200-400% in first year",
            "payback_period": "3-6 months",
            "productivity_improvement": "5-10x faster processing",
            "error_reduction": "60-80% fewer errors",
            "cost_per_document_manual": "$2-5 per document",
            "cost_per_document_automated": "$0.10-0.50 per document"
        }


class DocumentAnalyzer:
    """Helper class for analyzing document characteristics."""
    
    @staticmethod
    def estimate_complexity_from_text(text: str) -> str:
        """Estimate document complexity based on text content."""
        text_lower = text.lower()
        
        # Check for financial indicators
        financial_indicators = ['€', '$', '£', 'amount', 'total', 'balance', 'payment', 'invoice']
        if any(indicator in text_lower for indicator in financial_indicators):
            return "financial_data"
        
        # Check for legal indicators
        legal_indicators = ['agreement', 'contract', 'terms', 'conditions', 'liability', 'jurisdiction']
        if any(indicator in text_lower for indicator in legal_indicators):
            return "legal_documents"
        
        # Check for technical indicators
        technical_indicators = ['technical', 'specification', 'requirements', 'architecture', 'protocol']
        if any(indicator in text_lower for indicator in technical_indicators):
            return "technical_reports"
        
        # Check for structured data
        if '\t' in text or '|' in text or text.count('\n') > text.count(' ') / 10:
            return "forms_and_tables"
        
        return "simple_text"
    
    @staticmethod
    def count_effective_words(text: str) -> int:
        """Count effective words considering special characters and formatting."""
        # Remove extra whitespace and split
        words = text.strip().split()
        
        # Filter out very short "words" that might be artifacts
        effective_words = [word for word in words if len(word) > 1]
        
        return len(effective_words)
