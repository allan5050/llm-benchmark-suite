# 🔬 The Model Kitchen: LLM Performance Lab

A professional-grade benchmarking tool for comparing LLM performance on image-to-text extraction tasks, built with Python and Dash Plotly.

## 🎯 Purpose

This application provides:
- **Multi-model LLM benchmarking** across providers (Anthropic, OpenAI, Google)
- **Comprehensive evaluation metrics** including fuzzy matching, semantic similarity, and LLM-as-judge
- **Interactive Dash Plotly visualizations** for real-time performance analysis
- **Real-time progress tracking** with live updates during benchmark execution
- **Production-ready architecture** with proper error handling, logging, and type safety

## 🏗️ Architecture Overview

```
llm_optimizer/
├── config/          # Configuration and data models
├── src/
│   ├── core/        # Core business logic (LLM clients, extraction)
│   ├── evaluation/  # Metrics and evaluation (including LLM judge)
│   ├── utils/       # Utility functions (JSON, prompts, LLM provider)
│   └── dashboard/   # Dash Plotly application with real-time updates
└── data/           # Images, ground truth, results
```

*🏗️ [System Architecture](docs/SYSTEM_ARCHITECTURE.md) - Detailed architectural diagrams and design decisions*

### Key Components

1. **Unified LLM Client** (`src/core/llm_client.py`)
   - Abstracts multiple LLM providers behind a single interface
   - Handles image encoding, API calls, and error recovery
   - Supports Anthropic Claude, OpenAI GPT, and Google Gemini models

2. **Extraction Orchestrator** (`src/core/extractor.py`)
   - Coordinates benchmark execution
   - Manages parallel processing with semaphore-based concurrency control
   - Aggregates results and calculates metrics

3. **Evaluation System** (`src/evaluation/`)
   - **Traditional Metrics**: Exact match, fuzzy match, F1 score, IoU
   - **LLM Judge**: Uses a powerful model to provide holistic quality assessment
   - **Composite Scoring**: Weighted combination of all metrics

4. **Interactive Dashboard** (`src/dashboard/app.py`)
   - Real-time visualization of benchmark results
   - **Live Progress Tracking**: Shows which models are currently being tested
   - **Real-time Updates**: Progress indicators update every second during benchmarks
   - Multiple chart types: rankings, heatmaps, radar charts, scatter plots
   - Interactive results exploration with automatic chart refreshes

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.8+
- At least one LLM API key (Anthropic, OpenAI, or Google)

### 📚 Documentation
- **📊 [Dashboard Metrics Guide](docs/DASHBOARD_METRICS_GUIDE.md)** - Complete explanation of all metrics and charts
- **🏗️ [System Architecture](docs/SYSTEM_ARCHITECTURE.md)** - Detailed architectural diagrams and design decisions
- **🎤 [Presentation Cheat Sheet](docs/PRESENTATION_CHEAT_SHEET.md)** - Quick reference for presenting to stakeholders

### 2. Installation

```bash
# Clone the repository
git clone <repository-url>
cd llm_optimizer

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

Create a `.env` file from the template:

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:

```env
# At least one of these is required
ANTHROPIC_API_KEY=your_anthropic_key_here
OPENAI_API_KEY=your_openai_key_here
GOOGLE_API_KEY=your_google_key_here

# Optional settings
ENVIRONMENT=development
LOG_LEVEL=INFO
```

### 4. Prepare Test Data

Create the data directories and add test images:

```bash
# Create directories (auto-created on first run)
mkdir -p data/images data/ground_truth

# Add PNG/JPG/JPEG images to data/images/
# Add corresponding .txt files with ground truth to data/ground_truth/
# Ground truth files should have same name as image (e.g., receipt1.png -> receipt1.txt)
```

### 5. Run the Application

```bash
python main.py
```

Open your browser to `http://localhost:8050`

## 📊 Features

### Multi-Provider Support
- Compare models across Anthropic, OpenAI, and Google
- Unified interface for consistent testing

### 📈 Understanding the Metrics

The system evaluates LLM performance across six key dimensions:

1. **🏆 Model Rankings** - Overall performance scores (0-100) combining all metrics
2. **📊 Metrics Radar** - Six-dimensional performance comparison:
   - **Content Accuracy (20%)**: Factual information extraction
   - **Fuzzy Match (15%)**: Character-level similarity
   - **Semantic Similarity (25%)**: Meaning preservation
   - **Structural Integrity (15%)**: Layout and formatting
   - **LLM Judge Score (25%)**: AI-powered quality assessment
3. **🗺️ Performance Heatmap** - Model performance across different document types
4. **⚡ Speed vs Accuracy** - Processing time vs. quality trade-offs
5. **🔍 OCR Experiments** - Preprocessing optimization results
6. **🧪 Experiment Comparison** - Systematic approach testing

*For detailed explanations of each metric and chart, see the [Dashboard Metrics Guide](docs/DASHBOARD_METRICS_GUIDE.md)*



### Real-Time Progress Tracking
- **Live Model Status**: See which models are currently being tested (⏳) and completed (✅)
- **Real-time Updates**: Progress updates every second during benchmark execution
- **Sequential Execution**: Models tested one at a time for better progress visibility
- **Background Processing**: Non-blocking UI with threaded benchmark execution

### Interactive Visualizations
- Model ranking bar charts
- Performance heatmaps
- Radar charts for metric comparison
- Speed vs accuracy scatter plots
- Detailed results tables
- **Automatic Chart Updates**: Charts refresh automatically when new results arrive

### Production Quality
- Pydantic data validation
- Comprehensive error handling
- Structured logging
- Type hints throughout
- Docstrings and comments
- **Robust Error Recovery**: Graceful handling of API failures and network issues

## 🧪 Testing the Application

### Quick Test Script

```python
# test_extraction.py
import asyncio
from src.core.extractor import ExtractionOrchestrator
from config.models import BatchBenchmarkRequest

async def test():
    orchestrator = ExtractionOrchestrator()
    
    request = BatchBenchmarkRequest(
        models=[
            {"provider": "anthropic", "name": "claude-3-5-haiku-20241022"}
        ],
        image_paths=["data/images/test.png"],
        parallel_execution=False
    )
    
    results = await orchestrator.run_batch_benchmark(request)
    print(f"Composite Score: {results[0].metrics.composite_score:.2f}")

asyncio.run(test())
```

### Dashboard Testing

1. **Start the Dashboard**: Run `python main.py`
2. **Select Models**: Choose 2-3 models from different providers
3. **Select Images**: Pick PNG, JPG, or JPEG images to test
4. **Run Benchmark**: Click "Run Benchmark" and watch real-time progress
5. **Monitor Results**: See live updates as models complete testing
6. **View Charts**: Automatic chart updates with new benchmark data

## 🔑 Key Technical Highlights

### Architecture Patterns

1. **Async/Await Pattern** - Modern Python concurrency
2. **Pydantic Models** - Type safety and validation
3. **Factory Pattern** - LLM client abstraction
4. **Strategy Pattern** - Pluggable evaluation metrics
5. **Observer Pattern** - Dash callbacks
6. **Background Threading** - Non-blocking UI updates

### Code Quality Features

- **Type Hints**: Full typing throughout
- **Docstrings**: Comprehensive documentation
- **Error Handling**: Graceful degradation
- **Logging**: Structured logging with levels
- **Configuration**: Environment-based settings
- **Testing**: Modular design for easy testing
- **Progress State Management**: Global state tracking for real-time updates

## 📈 Performance Considerations

- **Parallel Execution**: Semaphore-limited concurrent API calls
- **Sequential Progress Tracking**: Models tested sequentially for better visibility
- **Caching**: Results stored for offline analysis
- **Token Optimization**: Prompt compression utilities
- **Cost Tracking**: API usage estimation
- **Real-time Updates**: Efficient callback system for live progress

## 🛠️ Extending the Application

### Adding New Models

```python
# In config/settings.py
anthropic_models: List[str] = Field(
    default=[
        "claude-3-5-haiku-20241022",
        "new-model-name-here"  # Add new model
    ]
)
```

### Adding New Metrics

```python
# In src/evaluation/metrics.py
def custom_metric(self, extracted: str, ground_truth: str) -> float:
    """Your custom metric implementation."""
    # Add logic here
    return score
```

### Custom Visualizations

```python
# In src/dashboard/app.py
@app.callback(...)
def your_custom_chart():
    # Add new visualization
    pass
```

### Progress Tracking Enhancements

```python
# In src/dashboard/callbacks/general_callbacks.py
# Add new progress indicators or status updates
progress_state["custom_metric"] = value
```

## 🆕 Recent Improvements

### Progress Tracking System
- **Real-time Model Status**: Live indicators showing which models are being tested
- **Sequential Execution**: Models tested one at a time for better progress visibility
- **Background Processing**: Non-blocking UI with threaded benchmark execution
- **Live Updates**: Progress refreshes every second during benchmarks

### Enhanced Image Support
- **Multi-format Support**: PNG, JPG, and JPEG image formats
- **Automatic Detection**: Image format detection and handling
- **Consistent Processing**: Unified image processing pipeline

### Dashboard Enhancements
- **Progress Indicators**: Visual feedback during benchmark execution
- **Real-time Results**: Live updates as models complete testing
- **Automatic Chart Updates**: Charts refresh automatically with new data
- **Error Handling**: Robust error recovery and user feedback

### OCR Experiment System 🆕
- **OCR Preprocessing**: Test whether OCR preprocessing improves LLM performance
- **Experiment Tags**: Track different experiment configurations (baseline, OCR, two-pass)
- **Enhanced Prompts**: OCR text integrated into LLM prompts for better context
- **Performance Comparison**: Visualize OCR vs baseline performance differences
- **Confidence Scoring**: OCR confidence thresholds to ensure quality preprocessing
- **Experiment Analysis**: Dedicated tab for analyzing experiment results

## 🧪 OCR Experiment Feature

The OCR experiment system allows you to test whether preprocessing images with OCR improves LLM text extraction performance:

### How It Works
1. **Baseline Test**: Run LLM extraction directly on images
2. **OCR Test**: Use OCR to extract text first, then enhance LLM prompts with OCR context
3. **Comparison**: Analyze performance differences between approaches

### Benefits
- **Reduced Cognitive Load**: LLM focuses on correction rather than initial recognition
- **Better Context**: OCR provides structured starting point for LLM refinement
- **Cost Efficiency**: Potentially faster and more accurate extractions
- **Hybrid Approach**: Combines OCR's character recognition with LLM's semantic understanding

### Configuration
- **OCR Language**: Support for multiple languages (English, Finnish, etc.)
- **Confidence Thresholds**: Only use OCR text above quality thresholds
- **Experiment Tags**: Track and compare different experiment configurations
- **Two-Pass Refinement**: Optional second LLM pass for further improvement

### Visualizations
- **OCR vs Baseline Chart**: Direct performance comparison
- **Experiment Comparison**: Box plots showing performance distributions
- **Experiment Analysis Tab**: Detailed breakdown of experiment results

## 🤝 Contributing

This is an open-source benchmarking tool. Feel free to:
- Fork and experiment
- Suggest improvements
- Use as a template for your own benchmarking needs

## 📝 License

**MIT License**

Copyright (c) 2024 Allan Nevala

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

### What This Means for You

The MIT License is one of the most permissive open source licenses available. It means:

✅ **You can:**
- Use this code for any purpose (commercial, personal, educational)
- Modify and adapt the code to your needs
- Distribute copies of the code
- Use it in proprietary software
- Sublicense it under different terms

❌ **You must:**
- Include the original copyright notice and license text
- Include a disclaimer of warranty

🔄 **You don't need to:**
- Make your modifications open source
- Pay any fees
- Get permission from the author
- Include the original source code

This makes the LLM Benchmark Suite ideal for:
- **Research projects** - Academic and commercial research
- **Commercial applications** - Building products and services
- **Educational use** - Learning and teaching
- **Personal projects** - Experimentation and development

## 🙏 Acknowledgments

- Anthropic, OpenAI, and Google for their APIs
- Plotly team for Dash framework
- Open source community contributors