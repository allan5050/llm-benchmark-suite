# Radar Chart Regression Prevention Tests

## Overview

This document describes the comprehensive test suite created to prevent the regression where the radar chart displayed all zero values (0.0) for all metrics dimensions. This issue occurred when loading historical benchmark data due to improper metrics extraction from nested data structures.

## Problem Description

### The Regression
The radar chart was showing all metrics as 0.0, making it appear as if all models had zero performance across all dimensions. This happened when:

1. **Historical data structure mismatch**: Historical metrics files use a nested structure that wasn't being properly parsed
2. **Missing metrics extraction**: The code was looking for metrics in the wrong locations within the data structure
3. **Default value fallback**: When metrics couldn't be found, the system defaulted to 0.0, causing all radar dimensions to show zeros

### Root Cause
Historical data uses this nested structure:
```json
{
  "algorithmic_metrics": {
    "content_accuracy": 0.9507270500192964,
    "fuzzy_match": 0.8768176250482407,
    "semantic_similarity": 0.940625,
    "f1_score": 1.0,
    "structural_integrity": 0.30114973262032085
  },
  "llm_metrics": {
    "judge_score": 88.0
  },
  "metrics_flat": {
    "content_accuracy": 0.9507270500192964,
    "fuzzy_match": 0.8768176250482407,
    "semantic_similarity": 0.940625,
    "llm_judge_score": 88.0
  }
}
```

The original code was looking for metrics at the top level, but they were nested within these sub-objects.

## Solution Implemented

### 1. Enhanced Metrics Extraction Logic
Implemented hierarchical metrics extraction that checks multiple locations:
- `metrics_flat` (most complete) → `algorithmic_metrics` → `llm_metrics` → default to 0.0

### 2. Comprehensive Error Handling
- Graceful fallbacks for missing metrics
- NaN value conversion to 0.0
- Provider mapping for unknown providers
- UUID generation for missing request IDs

### 3. Data Synchronization
- Added `set_benchmark_data()` function to ensure chart callbacks have latest data
- Proper synchronization between historical data loading and chart generation

## Test Files Created

### 1. `test_radar_chart_regression.py`
**Purpose**: Core regression prevention tests specifically designed to catch the "all zeros" issue.

**Key Tests**:
- `test_radar_chart_never_shows_all_zeros`: CRITICAL test ensuring radar chart never displays all zeros
- `test_radar_chart_regression_scenario_reproduction`: Reproduces the exact scenario that caused the regression
- `test_radar_chart_handles_historical_data_structure`: Tests the hierarchical metrics extraction logic
- `test_radar_chart_graceful_fallback_for_missing_metrics`: Tests graceful handling of missing data
- `test_radar_chart_aggregation_preserves_non_zero_values`: Tests metrics aggregation across multiple results
- `test_radar_chart_nan_handling`: Tests NaN value handling
- `test_radar_chart_empty_data_handling`: Tests empty data scenarios

### 2. `test_historical_data_loading.py`
**Purpose**: Tests the historical data loading functionality to prevent regressions in data parsing.

**Key Tests**:
- `test_historical_metrics_structure_validation`: Validates historical data structure
- `test_historical_metrics_value_extraction`: Tests the hierarchical extraction logic
- `test_historical_metrics_fallback_logic`: Tests fallback behavior for missing fields
- `test_historical_data_conversion_to_benchmark_result`: Tests data conversion to Pydantic models
- `test_historical_data_error_handling`: Tests error handling for corrupted data
- `test_historical_data_provider_mapping`: Tests provider string to enum mapping
- `test_historical_data_required_field_validation`: Tests required field presence
- `test_historical_data_metrics_flat_completeness`: Tests metrics_flat completeness

### 3. Enhanced Existing Tests
**Enhanced `test_chart_callbacks.py`**:
- Added tests for historical data structure handling
- Added tests for missing metrics graceful fallback
- Added tests for metrics aggregation
- Added tests for NaN value handling
- Added tests for the `set_benchmark_data` function

**Enhanced `test_general_callbacks.py`**:
- Added comprehensive tests for historical data loading
- Added tests for metrics extraction logic
- Added tests for data validation and error handling

## Test Coverage

### Metrics Dimensions Tested
The radar chart displays 6 key metrics:
1. **Content Accuracy** (0.0 - 1.0)
2. **Fuzzy Match** (0.0 - 1.0) 
3. **Semantic Similarity** (0.0 - 1.0)
4. **F1 Score** (0.0 - 1.0)
5. **Structural Integrity** (0.0 - 1.0)
6. **Judge Score** (0.0 - 1.0, normalized from 0-100)

### Data Scenarios Tested
- ✅ **Complete historical data**: All metrics present and non-zero
- ✅ **Partial historical data**: Some metrics missing, graceful fallback to 0.0
- ✅ **Corrupted data**: Malformed metrics structure, graceful error handling
- ✅ **Empty data**: No benchmark results, proper "No data yet" message
- ✅ **Multiple results per model**: Proper aggregation and averaging
- ✅ **NaN values**: Conversion to 0.0 without breaking the chart
- ✅ **Unknown providers**: Fallback to default provider mapping

## Running the Tests

### Individual Test Files
```bash
# Run radar chart regression prevention tests
python -m pytest tests/unit/dashboard/test_radar_chart_regression.py -v

# Run historical data loading tests
python -m pytest tests/unit/dashboard/test_historical_data_loading.py -v

# Run enhanced chart callback tests
python -m pytest tests/unit/dashboard/test_chart_callbacks.py -v
```

### Using run_tests.py
```bash
# Run all dashboard unit tests
python run_tests.py --type dashboard --verbose

# Run all unit tests
python run_tests.py --type unit --verbose

# Run all tests
python run_tests.py --type all --verbose
```

## Prevention Mechanisms

### 1. **CRITICAL ASSERTION**: Never All Zeros
```python
# THE KEY TEST: Ensure not all values are zero
non_zero_count = sum(1 for v in trace.r if v > 0.001)
assert non_zero_count > 0, f"CRITICAL: Radar chart shows all zeros! Values: {trace.r}"
assert non_zero_count == 6, f"All 6 metrics should have non-zero values, got {non_zero_count}/6"
```

### 2. **Exact Value Verification**
```python
# Verify the exact values that were failing
expected_values = [0.9507270500192964, 0.8768176250482407, 0.940625, 1.0, 0.30114973262032085, 0.88]

for i, (expected, actual) in enumerate(zip(expected_values, trace.r)):
    assert abs(expected - actual) < 0.001, f"Regression test metric {i}: expected {expected}, got {actual}"
```

### 3. **Comprehensive Data Structure Testing**
- Tests the exact nested structure used in historical data
- Validates all required fields are present
- Tests fallback logic for missing fields
- Tests error handling for corrupted data

## Future Maintenance

### When Adding New Metrics
1. **Update the test data** in `mock_historical_metrics_data` fixtures
2. **Add assertions** to verify the new metric is properly extracted
3. **Test fallback behavior** when the new metric is missing
4. **Update the radar chart dimension count** from 6 to the new total

### When Modifying Metrics Extraction
1. **Run the regression tests** to ensure they still pass
2. **Update test expectations** if the extraction logic changes
3. **Add new test cases** for any new extraction patterns
4. **Verify the critical assertion** still prevents all-zero scenarios

### Continuous Integration
These tests should be run:
- **Before every merge** to prevent regression introduction
- **After any metrics-related changes** to ensure data integrity
- **As part of the dashboard test suite** to catch issues early

## Success Criteria

The regression prevention is successful when:
- ✅ **All regression tests pass** consistently
- ✅ **Radar chart never shows all zeros** for valid historical data
- ✅ **Graceful fallback** when metrics are missing
- ✅ **Proper error handling** for corrupted data
- ✅ **Data synchronization** between historical loading and chart generation
- ✅ **Comprehensive logging** for debugging future issues

## Conclusion

This comprehensive test suite provides multiple layers of protection against the radar chart regression:

1. **Immediate detection** of all-zero scenarios
2. **Structural validation** of historical data
3. **Extraction logic testing** for the hierarchical metrics parsing
4. **Error handling validation** for robust data processing
5. **Integration testing** between data loading and chart generation

By running these tests regularly, we ensure that the radar chart will always display meaningful metric values and never fall back to the confusing all-zero display that occurred in the original regression.
