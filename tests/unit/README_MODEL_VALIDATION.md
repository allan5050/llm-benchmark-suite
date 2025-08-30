# Model Validation Tests

## Overview

The model validation tests ensure that all configured LLM models in `config/settings.py` are valid and accessible from their respective providers. These tests help prevent configuration errors and ensure the application can successfully connect to the configured models.

## Test Coverage

### 1. Model Existence Validation
- **`test_anthropic_models_exist`**: Validates all configured Anthropic models exist
- **`test_openai_models_exist`**: Validates all configured OpenAI models exist  
- **`test_google_models_exist`**: Validates all configured Google models exist

### 2. Configuration Consistency
- **`test_model_configuration_consistency`**: Ensures all providers have models configured
- **`test_model_availability_in_settings`**: Validates `get_available_models()` returns expected data
- **`test_specific_model_validation`**: Tests specific high-priority models
- **`test_model_version_consistency`**: Ensures model versions are recent (2024+)

### 3. Integration Testing
- **`test_model_validation_integration`**: End-to-end validation through LLM provider (when API keys available)

## Current Model Configuration

### Anthropic Models
- `claude-3-7-sonnet-20250219` (Latest)
- `claude-3-5-haiku-20241022`
- `claude-sonnet-4-20250514`
- `claude-opus-4-1-20250805`

### OpenAI Models
- `gpt-4o`
- `gpt-5-mini-2025-08-07`
- `gpt-5-2025-08-07`
- `gpt-5-nano-2025-08-07`

### Google Models
- `gemini-1.5-flash`
- `gemini-2.5-flash`
- `gemini-2.5-pro`
- `gemini-2.5-flash-lite`

## Running the Tests

### Run Only Model Validation Tests
```bash
python run_tests.py --type model-validation --verbose
```

### Run as Part of Unit Tests
```bash
python run_tests.py --type unit --verbose
```

### Run All Tests
```bash
python run_tests.py --type all --verbose
```

## Test Implementation Details

### Mock Strategy
The tests use comprehensive mocking to avoid requiring actual API keys:
- **Anthropic**: Mocks `anthropic.Anthropic` client
- **OpenAI**: Mocks `openai.OpenAI` client  
- **Google**: Mocks `google.generativeai.GenerativeModel` client

### Validation Method
The `LLMProvider.validate_model()` method provides a centralized way to validate models:
- Checks against known model lists
- Handles provider-specific validation logic
- Returns boolean success/failure status

### Error Handling
Tests gracefully handle:
- Missing API keys (skipped with appropriate message)
- Invalid model configurations
- Provider connection issues
- Mock setup failures

## Benefits

1. **Configuration Validation**: Catches typos or invalid model names early
2. **Provider Compatibility**: Ensures models exist with their respective providers
3. **Version Tracking**: Monitors model version currency
4. **Integration Safety**: Prevents runtime failures due to invalid models
5. **Documentation**: Serves as living documentation of supported models

## Maintenance

### Adding New Models
1. Add model to `config/settings.py` in appropriate provider list
2. Update mock fixtures in test file if needed
3. Run tests to ensure validation passes
4. Update this documentation

### Updating Model Versions
1. Update model names in settings
2. Verify tests still pass
3. Update cost estimation in `src/core/extractor.py`
4. Update mock fixtures if needed

## Cost Estimation

The tests work with the updated cost estimation system that includes current pricing (as of August 2025) for all configured models. This ensures accurate cost tracking for the LLM Optimizer application.

## Future Enhancements

- **Real API Validation**: When API keys are available, perform actual model validation
- **Performance Testing**: Add latency and throughput validation
- **Cost Monitoring**: Integrate with cost estimation for budget tracking
- **Model Comparison**: Automated benchmarking of model capabilities
