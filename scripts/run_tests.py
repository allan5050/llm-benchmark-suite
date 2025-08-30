#!/usr/bin/env python3
"""
Test runner script for the LLM Optimizer project.
"""

import sys
import subprocess
import argparse
from pathlib import Path


def run_tests(test_type="all", verbose=False, coverage=False):
    """
    Run tests based on specified type.
    
    Args:
        test_type: Type of tests to run ('all', 'unit', 'integration', 'e2e', 'robust')
        verbose: Whether to run with verbose output
        coverage: Whether to run with coverage reporting
    """
    # Get the tests directory (now relative to project root)
    project_root = Path(__file__).parent.parent
    tests_dir = project_root / "tests"
    
    # Build pytest command
    cmd = ["python", "-m", "pytest"]
    
    if verbose:
        cmd.append("-v")
    
    if coverage:
        cmd.append("--cov=src")
        cmd.append("--cov-report=html")
        cmd.append("--cov-report=term-missing")
    
    # Add test type specific paths
    if test_type == "unit":
        cmd.append(str(tests_dir / "unit"))
    elif test_type == "integration":
        cmd.append(str(tests_dir / "integration"))
    elif test_type == "e2e":
        cmd.append(str(tests_dir / "e2e"))
    elif test_type == "dashboard":
        cmd.append(str(tests_dir / "unit/dashboard"))
        cmd.append(str(tests_dir / "integration"))
    elif test_type == "robust":
        # Run the robust formatting tests specifically
        cmd.append(str(tests_dir / "unit/dashboard/test_judge_reasoning_formatting_robust.py"))
        cmd.append(str(tests_dir / "unit/dashboard/test_judge_reasoning_formatting.py"))
    elif test_type == "model-validation":
        # Run the model validation tests specifically
        cmd.append(str(tests_dir / "unit/test_model_validation.py"))
    elif test_type == "scatter-regression":
        # Run the scatter plot tooltip regression prevention tests specifically
        cmd.append(str(tests_dir / "unit/dashboard/test_chart_callbacks.py"))
        print("🎯 Running Scatter Plot Tooltip Regression Prevention Tests")
        print("These tests ensure the tooltip issue where all points showed the same model name is prevented.")
    else:  # all
        cmd.append(str(tests_dir))
    
    # Add pytest configuration
    cmd.extend([
        "--tb=short",
        "--disable-warnings"
    ])
    
    print(f"Running {test_type} tests...")
    print(f"Command: {' '.join(cmd)}")
    print("-" * 50)
    
    try:
        result = subprocess.run(cmd, cwd=Path(__file__).parent, check=True)
        print("-" * 50)
        print(f"✅ All {test_type} tests passed!")
        return True
    except subprocess.CalledProcessError as e:
        print("-" * 50)
        print(f"❌ Some {test_type} tests failed with exit code {e.returncode}")
        return False


def run_specific_test(test_file):
    """
    Run a specific test file.
    
    Args:
        test_file: Path to the test file to run
    """
    cmd = ["python", "-m", "pytest", str(test_file), "-v"]
    
    print(f"Running specific test: {test_file}")
    print(f"Command: {' '.join(cmd)}")
    print("-" * 50)
    
    try:
        result = subprocess.run(cmd, cwd=Path(__file__).parent, check=True)
        print("-" * 50)
        print("✅ Test passed!")
        return True
    except subprocess.CalledProcessError as e:
        print("-" * 50)
        print(f"❌ Test failed with exit code {e.returncode}")
        return False


def run_robust_formatting_tests(verbose=False):
    """
    Run the robust formatting tests specifically.
    
    Args:
        verbose: Whether to run with verbose output
    """
    print("🧪 Running Robust Judge Reasoning Formatting Tests")
    print("=" * 60)
    print("These tests ensure the formatting function maintains its structure")
    print("and behavior to prevent regressions in future updates.")
    print("=" * 60)
    
    # Run the robust tests
    robust_test = Path(__file__).parent / "tests" / "unit" / "dashboard" / "test_judge_reasoning_formatting_robust.py"
    basic_test = Path(__file__).parent / "tests" / "unit" / "dashboard" / "test_judge_reasoning_formatting.py"
    
    if not robust_test.exists():
        print(f"❌ Robust test file not found: {robust_test}")
        return False
    
    if not basic_test.exists():
        print(f"❌ Basic test file not found: {basic_test}")
        return False
    
    # Build command for robust tests
    cmd = ["python", "-m", "pytest"]
    if verbose:
        cmd.append("-v")
    
    cmd.extend([
        str(robust_test),
        str(basic_test),
        "--tb=short",
        "--disable-warnings"
    ])
    
    print(f"Command: {' '.join(cmd)}")
    print("-" * 60)
    
    try:
        result = subprocess.run(cmd, cwd=Path(__file__).parent, check=True)
        print("-" * 60)
        print("✅ All robust formatting tests passed!")
        print("🎯 Judge reasoning formatting is working correctly.")
        return True
    except subprocess.CalledProcessError as e:
        print("-" * 60)
        print(f"❌ Some robust formatting tests failed with exit code {e.returncode}")
        print("⚠️  The judge reasoning formatting may have regressed!")
        return False


def run_model_validation_tests(verbose=False):
    """
    Run the model validation tests specifically.
    
    Args:
        verbose: Whether to run with verbose output
    """
    print("🔍 Running Model Validation Tests")
    print("=" * 60)
    print("These tests ensure all configured models are valid and accessible")
    print("from their respective LLM providers.")
    print("=" * 60)
    
    # Run the model validation tests
    model_validation_test = Path(__file__).parent / "tests" / "unit" / "test_model_validation.py"
    
    if not model_validation_test.exists():
        print(f"❌ Model validation test file not found: {model_validation_test}")
        return False
    
    # Build command for model validation tests
    cmd = ["python", "-m", "pytest"]
    if verbose:
        cmd.append("-v")
    
    cmd.extend([
        str(model_validation_test),
        "--tb=short",
        "--disable-warnings"
    ])
    
    print(f"Command: {' '.join(cmd)}")
    print("-" * 60)
    
    try:
        result = subprocess.run(cmd, cwd=Path(__file__).parent, check=True)
        print("-" * 60)
        print("✅ All model validation tests passed!")
        print("🎯 All configured models are valid and accessible.")
        return True
    except subprocess.CalledProcessError as e:
        print("-" * 60)
        print(f"❌ Some model validation tests failed with exit code {e.returncode}")
        print("⚠️  Some models may be invalid or inaccessible!")
        return False


def run_scatter_regression_tests(verbose=False):
    """
    Run the scatter plot tooltip regression prevention tests specifically.
    
    Args:
        verbose: Whether to run with verbose output
    """
    print("🎯 Running Scatter Plot Tooltip Regression Prevention Tests")
    print("=" * 60)
    print("These tests ensure the tooltip issue where all points showed the same")
    print("model name (Claude 3.7 Sonnet) is prevented from happening again.")
    print("=" * 60)
    
    # Run the scatter regression tests
    scatter_test = Path(__file__).parent / "tests" / "unit" / "dashboard" / "test_chart_callbacks.py"
    
    if not scatter_test.exists():
        print(f"❌ Scatter regression test file not found: {scatter_test}")
        return False
    
    # Build command for scatter regression tests
    cmd = ["python", "-m", "pytest"]
    if verbose:
        cmd.append("-v")
    
    cmd.extend([
        str(scatter_test),
        "--tb=short",
        "--disable-warnings"
    ])
    
    print(f"Command: {' '.join(cmd)}")
    print("-" * 60)
    
    try:
        result = subprocess.run(cmd, cwd=Path(__file__).parent, check=True)
        print("-" * 60)
        print("✅ All scatter plot tooltip regression tests passed!")
        print("🎯 Scatter plot tooltips correctly show different model names for each point.")
        print("🛡️  The regression where all tooltips showed the same model has been prevented!")
        return True
    except subprocess.CalledProcessError as e:
        print("-" * 60)
        print(f"❌ Some scatter regression tests failed with exit code {e.returncode}")
        print("⚠️  The scatter plot tooltip regression may have returned!")
        return False


def main():
    """Main function to parse arguments and run tests."""
    parser = argparse.ArgumentParser(description="Run tests for LLM Optimizer")
    parser.add_argument(
        "--type", "-t",
        choices=["all", "unit", "integration", "e2e", "dashboard", "robust", "model-validation", "scatter-regression"],
        default="all",
        help="Type of tests to run (default: all)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Run tests with verbose output"
    )
    parser.add_argument(
        "--coverage", "-c",
        action="store_true",
        help="Run tests with coverage reporting"
    )
    parser.add_argument(
        "--file", "-f",
        help="Run a specific test file"
    )
    
    args = parser.parse_args()
    
    if args.file:
        success = run_specific_test(args.file)
    elif args.type == "robust":
        success = run_robust_formatting_tests(args.verbose)
    elif args.type == "scatter-regression":
        success = run_scatter_regression_tests(args.verbose)
    else:
        success = run_tests(args.type, args.verbose, args.coverage)
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
