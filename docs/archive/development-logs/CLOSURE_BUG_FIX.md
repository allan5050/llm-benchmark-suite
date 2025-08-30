# Closure Bug Fix in Batch Benchmark Processing

## Problem Description

The batch benchmark system was experiencing a closure variable capture bug that caused all tasks to execute with the same model parameters, despite requesting multiple different models. This resulted in:

1. **Dashboard Issue**: Only showing results for one model (usually the last one processed)
2. **Index File Issue**: `index.json` containing duplicate entries for the same model
3. **Missing Results**: Other models' results were not being saved or displayed

## Root Cause

The issue was in the `run_batch_benchmark` method in `src/core/extractor.py`, specifically in how async task functions were created within a loop:

```python
# BUGGY CODE (before fix)
for model_info in request.models:
    provider = ModelProvider(model_info['provider'])
    model_name = model_info['name']
    
    for image_path in request.image_paths:
        async def create_benchmark_task():
            return await self.benchmark_single(
                model_name=model_name,      # ❌ Closure captures by reference
                provider=provider,          # ❌ All tasks get last values
                image_path=image_path,      # ❌ from the loop
                # ... other parameters
            )
        tasks.append((provider, create_benchmark_task))
```

### The Closure Problem

In Python, when you create a closure (like the `create_benchmark_task` function) inside a loop, the closure captures variables **by reference**, not by value. This means:

1. All closures refer to the same variables
2. When the loop finishes, all variables have their final values
3. When the closures execute later, they all use these final values
4. Result: All tasks execute with the parameters from the last iteration

## Solution

The fix involves using default parameter values to capture variables **by value** at closure creation time:

```python
# FIXED CODE
async def create_benchmark_task(
    _model_name=model_name,           # ✅ Captured by value
    _provider=provider,               # ✅ Each closure gets its own copy
    _image_path=image_path,           # ✅ No shared references
    _ground_truth=ground_truths[image_path],
    _prompt=prompt,
    _use_judge=use_judge,
    _use_ocr=use_ocr,
    _experiment_tags=experiment_tags.copy(),
    _run_directory=str(run_dir)
):
    return await self.benchmark_single(
        model_name=_model_name,       # ✅ Uses captured values
        provider=_provider,
        image_path=_image_path,
        # ... other parameters
    )
```

## Additional Improvements

Along with fixing the closure bug, several improvements were made:

### 1. Enhanced Error Handling
- Added try-catch blocks around model processing
- Individual task error handling to prevent one failure from stopping others
- Comprehensive error logging with stack traces

### 2. Improved Logging
- Added model and task indexing in logs
- More detailed index creation logging
- Debug-level task execution logging
- Better error context in failure messages

### 3. Robust Index Creation
- Added validation for index entry creation
- Individual error handling for each result
- Detailed logging of what's being saved to index.json

## Verification

The fix was verified through:

1. **Manual Testing**: Running batch benchmarks with multiple models
2. **Unit Tests**: Created `test_multi_model_fix.py` to test the specific scenario
3. **Index Validation**: Confirming `index.json` contains all expected models
4. **Dashboard Testing**: Verifying all models appear in the dashboard

## Files Modified

- `src/core/extractor.py`: Main fix and improvements
- `tests/unit/core/test_multi_model_fix.py`: Test coverage
- `src/utils/safe_get.py`: Enhanced enum handling (related fix)

## Prevention

To prevent similar issues in the future:

1. **Code Review**: Look for closures created in loops
2. **Testing**: Always test with multiple items when dealing with batch operations
3. **Logging**: Implement detailed logging to catch such issues early
4. **Pattern**: Use default parameters or `functools.partial` for closure variable capture

## Example Usage

```python
# This now works correctly
request = BatchBenchmarkRequest(
    models=[
        {'provider': 'google', 'name': 'gemini-1.5-flash'},
        {'provider': 'google', 'name': 'gemini-2.5-flash'},
        {'provider': 'google', 'name': 'gemini-2.5-flash-lite'}
    ],
    image_paths=['path/to/image.jpg'],
    parallel_execution=False
)

results = await orchestrator.run_batch_benchmark(request)
# Results will contain separate entries for each model
```

The dashboard will now correctly display results for all requested models instead of just the last one.
