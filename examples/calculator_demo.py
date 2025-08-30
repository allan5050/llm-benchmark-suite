#!/usr/bin/env python3
"""
Demo script for the Business Impact Calculator.
This script demonstrates the calculator functionality for presentations.
"""

import sys
import os

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.utils.business_calculator import (
    BusinessCalculator, BusinessProcess, EmployeeProfile
)


def demo_financial_services():
    """Demo for financial services company."""
    print("🏦 FINANCIAL SERVICES DEMO")
    print("=" * 50)
    
    calculator = BusinessCalculator()
    
    # Set employee profile (Financial Analyst)
    employee = EmployeeProfile(
        annual_salary=75000,  # €75k annual salary
        overhead_percentage=0.35  # 35% overhead for financial services
    )
    calculator.set_employee_profile(employee)
    
    # Add financial processes
    processes = [
        BusinessProcess(
            name="Invoice Processing",
            manual_time_seconds=240,  # 4 minutes
            automated_time_seconds=20,  # 20 seconds
            documents_per_week=200,
            complexity_factor=1.5
        ),
        BusinessProcess(
            name="Bank Statement Analysis",
            manual_time_seconds=300,  # 5 minutes
            automated_time_seconds=25,  # 25 seconds
            documents_per_week=80,
            complexity_factor=1.5
        ),
        BusinessProcess(
            name="Expense Report Review",
            manual_time_seconds=180,  # 3 minutes
            automated_time_seconds=15,  # 15 seconds
            documents_per_week=150,
            complexity_factor=1.3
        )
    ]
    
    for process in processes:
        calculator.add_business_process(process)
        print(f"✅ {process.name}: {process.documents_per_week} docs/week")
    
    # Calculate impact
    impact = calculator.calculate_impact()
    
    print(f"\n📊 RESULTS:")
    print(f"   Weekly time saved: {impact.weekly_time_saved_hours:.1f} hours")
    print(f"   Weekly cost saved: €{impact.weekly_cost_saved:.0f}")
    print(f"   Annual cost saved: €{impact.annual_cost_saved:.0f}")
    print(f"   ROI: {impact.roi_percentage:.0f}%")
    print(f"   Payback: {impact.payback_period_months:.1f} months")
    
    return calculator, impact


def demo_legal_services():
    """Demo for legal services company."""
    print("\n⚖️ LEGAL SERVICES DEMO")
    print("=" * 50)
    
    calculator = BusinessCalculator()
    
    # Set employee profile (Legal Assistant)
    employee = EmployeeProfile(
        annual_salary=65000,  # €65k annual salary
        overhead_percentage=0.3  # 30% overhead
    )
    calculator.set_employee_profile(employee)
    
    # Add legal processes
    processes = [
        BusinessProcess(
            name="Contract Review",
            manual_time_seconds=480,  # 8 minutes
            automated_time_seconds=30,  # 30 seconds
            documents_per_week=25,
            complexity_factor=1.8
        ),
        BusinessProcess(
            name="Legal Document Analysis",
            manual_time_seconds=360,  # 6 minutes
            automated_time_seconds=25,  # 25 seconds
            documents_per_week=40,
            complexity_factor=1.8
        ),
        BusinessProcess(
            name="Case File Processing",
            manual_time_seconds=600,  # 10 minutes
            automated_time_seconds=45,  # 45 seconds
            documents_per_week=15,
            complexity_factor=1.6
        )
    ]
    
    for process in processes:
        calculator.add_business_process(process)
        print(f"✅ {process.name}: {process.documents_per_week} docs/week")
    
    # Calculate impact
    impact = calculator.calculate_impact()
    
    print(f"\n📊 RESULTS:")
    print(f"   Weekly time saved: {impact.weekly_time_saved_hours:.1f} hours")
    print(f"   Weekly cost saved: €{impact.weekly_cost_saved:.0f}")
    print(f"   Annual cost saved: €{impact.annual_cost_saved:.0f}")
    print(f"   ROI: {impact.roi_percentage:.0f}%")
    print(f"   Payback: {impact.payback_period_months:.1f} months")
    
    return calculator, impact


def demo_healthcare():
    """Demo for healthcare organization."""
    print("\n🏥 HEALTHCARE DEMO")
    print("=" * 50)
    
    calculator = BusinessCalculator()
    
    # Set employee profile (Medical Records Specialist)
    employee = EmployeeProfile(
        annual_salary=55000,  # €55k annual salary
        overhead_percentage=0.25  # 25% overhead for healthcare
    )
    calculator.set_employee_profile(employee)
    
    # Add healthcare processes
    processes = [
        BusinessProcess(
            name="Medical Form Processing",
            manual_time_seconds=120,  # 2 minutes
            automated_time_seconds=15,  # 15 seconds
            documents_per_week=300,
            complexity_factor=1.4
        ),
        BusinessProcess(
            name="Patient Record Review",
            manual_time_seconds=180,  # 3 minutes
            automated_time_seconds=20,  # 20 seconds
            documents_per_week=150,
            complexity_factor=1.3
        ),
        BusinessProcess(
            name="Insurance Claim Processing",
            manual_time_seconds=240,  # 4 minutes
            automated_time_seconds=25,  # 25 seconds
            documents_per_week=100,
            complexity_factor=1.5
        )
    ]
    
    for process in processes:
        calculator.add_business_process(process)
        print(f"✅ {process.name}: {process.documents_per_week} docs/week")
    
    # Calculate impact
    impact = calculator.calculate_impact()
    
    print(f"\n📊 RESULTS:")
    print(f"   Weekly time saved: {impact.weekly_time_saved_hours:.1f} hours")
    print(f"   Weekly cost saved: €{impact.weekly_cost_saved:.0f}")
    print(f"   Annual cost saved: €{impact.annual_cost_saved:.0f}")
    print(f"   ROI: {impact.roi_percentage:.0f}%")
    print(f"   Payback: {impact.payback_period_months:.1f} months")
    
    return calculator, impact


def demo_manufacturing():
    """Demo for manufacturing company."""
    print("\n🏭 MANUFACTURING DEMO")
    print("=" * 50)
    
    calculator = BusinessCalculator()
    
    # Set employee profile (Quality Control Specialist)
    employee = EmployeeProfile(
        annual_salary=70000,  # €70k annual salary
        overhead_percentage=0.4  # 40% overhead for manufacturing
    )
    calculator.set_employee_profile(employee)
    
    # Add manufacturing processes
    processes = [
        BusinessProcess(
            name="Quality Control Reports",
            manual_time_seconds=300,  # 5 minutes
            automated_time_seconds=20,  # 20 seconds
            documents_per_week=120,
            complexity_factor=1.3
        ),
        BusinessProcess(
            name="Safety Documentation",
            manual_time_seconds=240,  # 4 minutes
            automated_time_seconds=18,  # 18 seconds
            documents_per_week=80,
            complexity_factor=1.2
        ),
        BusinessProcess(
            name="Production Logs",
            manual_time_seconds=180,  # 3 minutes
            automated_time_seconds=15,  # 15 seconds
            documents_per_week=200,
            complexity_factor=1.1
        )
    ]
    
    for process in processes:
        calculator.add_business_process(process)
        print(f"✅ {process.name}: {process.documents_per_week} docs/week")
    
    # Calculate impact
    impact = calculator.calculate_impact()
    
    print(f"\n📊 RESULTS:")
    print(f"   Weekly time saved: {impact.weekly_time_saved_hours:.1f} hours")
    print(f"   Weekly cost saved: €{impact.weekly_cost_saved:.0f}")
    print(f"   Annual cost saved: €{impact.annual_cost_saved:.0f}")
    print(f"   ROI: {impact.roi_percentage:.0f}%")
    print(f"   Payback: {impact.payback_period_months:.1f} months")
    
    return calculator, impact


def main():
    """Run all demos."""
    print("🚀 Business Impact Calculator - Industry Demos")
    print("=" * 60)
    print("This demo shows how different industries can benefit from LLM automation")
    print("Each scenario uses realistic data and demonstrates the ROI calculations")
    print("=" * 60)
    
    try:
        # Run all demos
        demo_financial_services()
        demo_legal_services()
        demo_healthcare()
        demo_manufacturing()
        
        print("\n" + "=" * 60)
        print("🎉 All demos completed successfully!")
        print("\n💡 Key Takeaways:")
        print("   • High-volume processes show the biggest time savings")
        print("   • Complex documents (legal, financial) have higher ROI potential")
        print("   • Even small time savings add up with high document volumes")
        print("   • Implementation costs are typically recovered within 3-6 months")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
