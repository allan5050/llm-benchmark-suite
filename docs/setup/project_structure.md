# Project Structure

## Overview

This project implements a comprehensive LLM benchmarking system with real-time progress tracking and interactive visualizations.

## Directory Structure

```
llm_optimizer/
├── config/                          # Configuration and data models
│   ├── __init__.py
│   ├── models.py                    # Pydantic models for data validation
│   └── settings.py                  # Application settings and configuration
├── data/                           # Data storage
│   ├── cache/                      # Cached results and temporary files
│   ├── ground_truth/               # Reference text files for evaluation
│   ├── images/                     # Test images (PNG, JPG, JPEG)
│   └── results/                    # Benchmark results and reports
├── src/                           # Source code
│   ├── core/                      # Core business logic
│   │   ├── __init__.py
│   │   ├── extractor.py           # Main extraction orchestrator
│   │   ├── image_processor.py     # Image handling and encoding
│   │   └── llm_client.py          # Unified LLM client interface
│   ├── dashboard/                  # Dash Plotly web application
│   │   ├── __init__.py
│   │   ├── app.py                 # Main dashboard application
│   │   ├── callbacks/             # Dashboard callbacks and interactions
│   │   │   ├── __init__.py
│   │   │   ├── chart_callbacks.py # Chart update callbacks
│   │   │   ├── general_callbacks.py # Progress tracking and benchmark control
│   │   │   └── tab_callbacks.py   # Tab-specific callbacks
│   │   └── layouts/               # Dashboard layout components
│   │       ├── __init__.py
│   │       └── main_layout.py     # Main dashboard layout
│   ├── evaluation/                 # Evaluation metrics and scoring
│   │   ├── __init__.py
│   │   ├── fuzzy_matcher.py       # Fuzzy string matching
│   │   ├── judge.py               # LLM-as-judge evaluation
│   │   └── metrics.py             # Traditional evaluation metrics
│   └── utils/                     # Utility functions
│       ├── __init__.py
│       ├── json_utils.py          # JSON handling utilities
│       ├── llm_provider.py        # LLM provider factory
│       └── prompt_utils.py        # Prompt management
├── tests/                         # Test suite
├── __init__.py
├── main.py                        # Application entry point
├── demo_notebook.py               # Jupyter notebook for testing
├── requirements.txt               # Python dependencies
├── setup_instructions.md          # Setup and installation guide
└── README.md                      # Project documentation
```

## Key Components

1. **Unified LLM Client** (`src/core/llm_client.py`)
   - Abstracts multiple LLM providers behind a single interface
   - Handles image encoding, API calls, and error recovery
   - Supports Anthropic Claude, OpenAI GPT, and Google Gemini models

2. **Extraction Orchestrator** (`src/core/extractor.py`)
   - Coordinates benchmark execution with real-time progress tracking
   - Manages parallel processing with semaphore-based concurrency control
   - Aggregates results and calculates metrics
   - **OCR Experiment Integration**: Supports OCR preprocessing experiments

3. **Evaluation System** (`src/evaluation/`)
   - **Traditional Metrics**: Exact match, fuzzy match, F1 score, IoU
   - **LLM Judge**: Uses powerful models for holistic quality assessment
   - **Composite Scoring**: Weighted combination of all metrics

4. **Interactive Dashboard** (`src/dashboard/app.py`)
   - Real-time visualization of benchmark results
   - **Live Progress Tracking**: Shows which models are currently being tested (⏳) and completed (✅)
   - **Real-time Updates**: Progress updates every second during benchmark execution
   - **Sequential Execution**: Models tested one at a time for better progress visibility
   - **Background Processing**: Non-blocking UI with threaded benchmark execution
   - **Experiment Controls**: OCR preprocessing and two-pass refinement toggles
   - **Experiment Visualizations**: Charts comparing different experiment approaches

5. **OCR Experiment System** (`src/utils/ocr_experiment_manager.py`) 🆕
   - **OCR Preprocessing**: Integrates OCR text extraction before LLM processing
   - **Enhanced Prompts**: Creates prompts that include OCR context for better LLM performance
   - **Confidence Scoring**: Quality thresholds to ensure OCR text is useful
   - **Experiment Tracking**: Manages experiment tags and configuration

### Progress Tracking System

The dashboard implements a sophisticated progress tracking system:

- **Global State Management**: `progress_state` dictionary tracks benchmark status
- **Real-time Updates**: Progress refreshes every second during benchmarks
- **Sequential Execution**: Models tested one at a time for better visibility
- **Background Threading**: Uses `threading.Thread` with `asyncio` for non-blocking execution
- **Live Status Indicators**: Shows current model being tested and completion status

### Key Features

1. **Multi-format Image Support**: PNG, JPG, JPEG with automatic detection
2. **Real-time Progress**: Live updates during benchmark execution
3. **Automatic Chart Updates**: Charts refresh when new results arrive
4. **Robust Error Handling**: Graceful recovery from API failures
5. **Background Processing**: Non-blocking UI updates
6. **Sequential Execution**: Better progress visibility and control

## Data Flow

1. **Image Selection**: User selects images from supported formats
2. **Model Selection**: User chooses LLM models to test
3. **Benchmark Execution**: Sequential testing with real-time progress updates
4. **Result Processing**: Metrics calculation and evaluation
5. **Visualization**: Automatic chart updates with new data
6. **Storage**: Results saved for offline analysis

## Configuration

- **Environment Variables**: API keys and settings via `.env` file
- **Model Configuration**: Available models defined in `config/settings.py`
- **Progress Settings**: Update intervals and threading configuration

## Testing

- **Unit Tests**: Individual component testing
- **Integration Tests**: End-to-end workflow testing
- **Dashboard Testing**: Interactive testing with real-time progress tracking