# LLM Optimizer Test Suite

This directory contains the comprehensive test suite for the LLM Optimizer project, organized to prevent bugs and ensure code quality.

## Test Organization

```
tests/
├── unit/                   # Unit tests (fast, isolated)
│   ├── dashboard/         # Dashboard component tests
│   ├── core/              # Core functionality tests  
│   └── utils/             # Utility function tests
├── integration/           # Integration tests (component interactions)
├── e2e/                   # End-to-end tests (full application)
├── fixtures/              # Test fixtures and mock data
├── conftest.py           # Shared pytest configuration
├── pytest.ini           # Pytest settings
└── README.md             # This file
```

## Running Tests

### Run All Tests
```bash
pytest
```

### Run by Category
```bash
# Unit tests only (fast)
pytest tests/unit/

# Integration tests only  
pytest tests/integration/

# End-to-end tests only (slow)
pytest tests/e2e/
```

### Run by Markers
```bash
# Dashboard-related tests
pytest -m dashboard

# Callback tests (important for preventing duplicate callback bugs)
pytest -m callbacks

# Chart generation tests
pytest -m charts

# Slow tests only
pytest -m slow
```

### Run Specific Test Files
```bash
# Test callback duplicates (prevents the bug you just fixed)
pytest tests/unit/dashboard/test_callback_duplicates.py

# Test chart callback functions
pytest tests/unit/dashboard/test_chart_callbacks.py

# Test dashboard startup integration
pytest tests/integration/test_dashboard_startup.py
```

## Key Test Categories

### 1. Unit Tests (`tests/unit/`)
- **Fast execution** (< 1 second each)
- **Isolated components** (mocked dependencies)
- **High coverage** of individual functions/classes

#### Dashboard Tests (`tests/unit/dashboard/`)
- `test_callback_duplicates.py` - **Critical**: Prevents duplicate callback output bugs
- `test_chart_callbacks.py` - Tests individual chart creation functions
- `test_dashboard_layout.py` - Tests layout rendering
- `test_dropdown_callbacks.py` - Tests dropdown functionality

#### Core Tests (`tests/unit/core/`)
- `test_settings.py` - Configuration and settings tests
- `test_unified_client.py` - LLM client functionality tests

#### Utils Tests (`tests/unit/utils/`)
- `test_calculator_comprehensive.py` - Business calculator tests

### 2. Integration Tests (`tests/integration/`)
- **Component interactions** (real dependencies where appropriate)
- **Data flow validation**
- **Callback interactions**

Key files:
- `test_dashboard_startup.py` - **Critical**: Tests dashboard can start without callback conflicts
- `test_callback_interactions.py` - Tests callback interactions and data flow
- `test_integration_basic_extraction.py` - Tests extraction pipeline
- `test_ocr_experiment_system.py` - Tests OCR experiment system

### 3. End-to-End Tests (`tests/e2e/`)
- **Full application testing**
- **User workflow simulation**  
- **Browser automation** (when applicable)

## Critical Tests for Bug Prevention

### Callback Duplicate Prevention
The following tests specifically prevent the callback duplicate bugs you encountered:

1. **`test_callback_duplicates.py`** - **6 comprehensive tests**
   - ✅ Scans ALL callback files for duplicate outputs
   - ✅ Ensures chart_callbacks.py uses functions, not decorators
   - ✅ Validates centralized callback structure
   - ✅ **NEW**: Tests tab-content callback is only in tab_callbacks.py
   - ✅ Prevents chart callback duplicates (rankings-chart, heatmap-chart, etc.)
   - ✅ Comprehensive validation of callback registration

2. **`test_dashboard_startup.py`**  
   - Tests dashboard can start without callback conflicts
   - Validates callback registration process

**Fixed Issues:**
- ✅ Chart callback duplicates (chart_callbacks.py vs general_callbacks.py)
- ✅ Tab content duplicates (tab_callbacks.py vs general_callbacks.py)
- ✅ Any future callback output conflicts

Run these after any callback changes:
```bash
pytest tests/unit/dashboard/test_callback_duplicates.py tests/integration/test_dashboard_startup.py -v
```

## Test Configuration

### Markers
Tests are marked for easy filtering:
- `@pytest.mark.unit` - Unit tests
- `@pytest.mark.integration` - Integration tests  
- `@pytest.mark.e2e` - End-to-end tests
- `@pytest.mark.slow` - Long-running tests
- `@pytest.mark.dashboard` - Dashboard-specific tests
- `@pytest.mark.callbacks` - Callback-related tests

### Example Test Command for CI/CD
```bash
# Fast tests for quick feedback
pytest tests/unit/ -v

# Full test suite (including slow tests)  
pytest --tb=short -v

# Critical tests for callback bugs
pytest -m "callbacks or dashboard" -v
```

## Adding New Tests

### For New Features
1. **Unit tests** in appropriate `tests/unit/` subfolder
2. **Integration tests** in `tests/integration/` for component interactions
3. **E2E tests** in `tests/e2e/` for user workflows

### For Bug Fixes  
1. **Regression test** that reproduces the bug
2. **Validation test** that ensures fix works
3. **Prevention test** that catches similar issues

### Test Naming Convention
- `test_<functionality>_<scenario>.py` for files
- `test_<specific_behavior>()` for functions  
- `Test<ComponentName>` for test classes

## Continuous Integration

These tests are designed to:
- **Prevent regressions** (especially callback conflicts)
- **Validate new features** before deployment
- **Maintain code quality** through comprehensive coverage
- **Enable confident refactoring** with safety net

Run the full suite before major changes:
```bash
pytest --tb=short -v --durations=10
```