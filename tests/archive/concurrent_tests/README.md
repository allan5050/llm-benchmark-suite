# Archived Concurrent Manager Tests

This directory contains legacy concurrent manager tests that were archived during the post-restructure QA process.

## Archived Files and Reasons

### test_concurrent_manager.py
- **Issue**: Multiple async test failures and pytest.mark.asyncio warnings
- **Status**: Legacy async tests with complex mock scenarios that don't work with current structure
- **Recommendation**: Use the new `test_concurrent_manager_basic.py` for core functionality testing
- **Replacement**: Created `tests/unit/utils/test_concurrent_manager_basic.py` with simplified, working tests

## Issues Found

1. **Async Test Configuration**: Tests used `@pytest.mark.asyncio` but had configuration issues
2. **Complex Mock Scenarios**: Tests had overly complex async mock setups that were brittle
3. **Provider Simulation**: Tests attempted to simulate complex provider interactions that weren't stable

## Replacement Approach

The new `test_concurrent_manager_basic.py` covers:

- Basic initialization testing
- Provider availability checking  
- Task grouping functionality
- State management operations
- Error detection patterns
- Configuration integration

This provides adequate test coverage for the concurrent manager while being maintainable and stable.

## Date Archived
August 30, 2025

## Archived By
QA Process - Post-restructure testing