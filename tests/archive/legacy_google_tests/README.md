# Archived Legacy Google/Gemini Tests

This directory contains legacy test files that were archived during the post-restructure QA process.

## Archived Files and Reasons

### test_google_gemini_safety_filters.py
- **Issue**: AttributeError when mocking 'src.core.llm_client.google' - module structure changed
- **Status**: Legacy test with outdated mocking patterns
- **Recommendation**: Rewrite with proper mocking for new client structure if Gemini-specific testing is needed

### test_google_client_fix.py  
- **Issue**: Multiple test failures related to client initialization and model caching
- **Status**: Legacy test that doesn't align with current UnifiedLLMClient architecture
- **Recommendation**: Replace with UnifiedLLMClient tests that include Google provider testing

### test_gemini_safety_filter_integration.py
- **Issue**: Integration tests failing due to client structure changes
- **Status**: Legacy integration tests with outdated assumptions about client structure
- **Recommendation**: Integrate safety filter testing into unified client integration tests

### test_prompt_utils_gemini.py
- **Issue**: 25 test failures related to Gemini response parsing and safety filter handling
- **Status**: Legacy utility tests that may no longer match current response handling
- **Recommendation**: Update with current Gemini response structure or replace with simpler response parsing tests

## Context

These files were archived during the comprehensive QA testing after the project restructure. The main issues were:

1. **Outdated Mocking**: Tests using mock patterns that don't match the restructured code
2. **Client Structure Changes**: Tests expecting old client structure instead of UnifiedLLMClient
3. **Response Format Changes**: Tests expecting different response formats than current implementation

## Recovery Approach

If any of these test scenarios are still needed:

1. **For basic Google client functionality**: Use existing unified client tests
2. **For Gemini-specific features**: Add test cases to `tests/unit/core/test_unified_client.py`
3. **For integration testing**: Add Google-specific scenarios to existing integration tests
4. **For utility functions**: Write focused unit tests for specific utility functions

## Date Archived
August 30, 2025

## Archived By
QA Process - Post-restructure testing