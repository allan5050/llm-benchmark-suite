"""
Demonstration script for Reading Speed Calculator

This script shows how the reading speed calculator works with sample data.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from src.utils.reading_speed_calculator import ReadingSpeedCalculator


def main():
    """Demonstrate the reading speed calculator functionality."""
    import sys
    
    # Handle Unicode output on Windows
    if sys.platform == "win32":
        import os
        os.system("chcp 65001 > nul")  # Set console to UTF-8
    
    print("Reading Speed Calculator Demo")
    print("=" * 50)
    
    # Initialize calculator
    calculator = ReadingSpeedCalculator()
    
    # Sample texts for demonstration
    sample_texts = {
        "simple_text": "This is a simple text document with basic information.",
        "financial_data": "Bank statement showing account balance €1,250.00, transaction date 15.01.2025, reference number RF32 1234 5678.",
        "legal_documents": "Contract agreement between parties A and B, effective date January 1st, 2025, subject to applicable laws and regulations.",
        "forms_and_tables": "Form data:\tName: John Doe\tAge: 30\tDepartment: Engineering\tSalary: €50,000"
    }
    
    print("\nReading Time Analysis by Document Type:")
    print("-" * 50)
    
    for doc_type, text in sample_texts.items():
        print(f"\n{doc_type.replace('_', ' ').title()}:")
        print(f"   Text: {text[:60]}{'...' if len(text) > 60 else ''}")
        
        # Calculate reading times for different speeds
        for speed in ["slow", "average", "fast"]:
            result = calculator.calculate_reading_time(text, speed, doc_type)
            print(f"   {speed.title()} reader: {result['human_time_seconds']:.1f}s human, {result['llm_time_seconds']:.1f}s LLM")
            print(f"   Speedup: {result['speedup_factor']}x, Words: {result['words']}, Chars: {result['characters']}")
    
    print("\nComplexity Factor Analysis:")
    print("-" * 50)
    
    # Show how complexity affects reading time
    base_text = "Sample text for complexity comparison."
    base_result = calculator.calculate_reading_time(base_text, "average", "simple_text")
    
    for complexity, factor in calculator.COMPLEXITY_FACTORS.items():
        result = calculator.calculate_reading_time(base_text, "average", complexity)
        print(f"   {complexity.replace('_', ' ').title()}: {factor}x factor, {result['human_time_seconds']:.1f}s")
    
    print("\nLLM Speed Multipliers:")
    print("-" * 50)
    
    # Show different LLM speed scenarios
    sample_text = "This is a sample text for speed multiplier demonstration."
    base_result = calculator.calculate_reading_time(sample_text, "average", "simple_text")
    
    for scenario, multiplier in calculator.LLM_SPEED_MULTIPLIERS.items():
        theoretical_time = base_result["human_time_seconds"] / multiplier
        print(f"   {scenario.title()}: {multiplier}x faster, {theoretical_time:.2f}s processing time")
    
    print("\nBusiness Impact Example:")
    print("-" * 50)
    
    # Simulate a business scenario
    daily_documents = 100
    avg_human_time = base_result["human_time_seconds"] / 60  # minutes
    avg_llm_time = base_result["llm_time_seconds"] / 60      # minutes
    
    daily_human_time = daily_documents * avg_human_time
    daily_llm_time = daily_documents * avg_llm_time
    daily_time_saved = daily_human_time - daily_llm_time
    
    print(f"   Daily documents processed: {daily_documents}")
    print(f"   Human processing time: {daily_human_time:.1f} minutes")
    print(f"   LLM processing time: {daily_llm_time:.1f} minutes")
    print(f"   Daily time saved: {daily_time_saved:.1f} minutes")
    print(f"   Weekly time saved: {daily_time_saved * 5:.1f} minutes")
    print(f"   Annual time saved: {daily_time_saved * 260:.1f} minutes ({daily_time_saved * 260 / 60:.1f} hours)")
    
    print("\n[OK] Demo completed successfully!")
    print("\nKey Insights:")
    print("   • LLMs are 15-100x faster than human reading")
    print("   • Document complexity affects human reading time significantly")
    print("   • Parallel processing can achieve extreme speedups")
    print("   • Business impact scales with document volume")


if __name__ == "__main__":
    main()
