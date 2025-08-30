# 🚀 Setup Instructions for LLM Optimizer

## Project Setup

### 1. Create Project Structure
```bash
# Create all directories
mkdir -p llm_optimizer/{config,src/{core,evaluation,utils,dashboard},data/{images,ground_truth,results,cache}}

# Navigate to project
cd llm_optimizer
```

### 2. Copy All Files
Place all the provided Python files in their respective directories according to the structure shown in README.md

### 3. Create __init__.py Files
Create empty `__init__.py` files in:
- `config/`
- `src/`
- `src/core/`
- `src/evaluation/`
- `src/utils/`
- `src/dashboard/`

### 4. Install Dependencies
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install all packages
pip install -r requirements.txt
```

### 5. Configure Environment
```bash
# Copy environment template
cp .env.example .env

# Edit .env and add at least ONE API key:
# - ANTHROPIC_API_KEY=sk-ant-...
# - OPENAI_API_KEY=sk-...
# - GOOGLE_API_KEY=...
```

### 6. Test Setup
```bash
# Run test script
python test_setup.py

# Quick test of main app
python main.py --test
```

### 7. Prepare Test Images
Add 5-10 diverse PNG/JPG images to `data/images/`:
- Receipt/invoice (numbers are important)
- Data table (structure matters)
- Document with paragraphs (formatting)
- Handwritten note (challenging)
- Screenshot with code (technical)

For each image `image_name.png`, create `data/ground_truth/image_name.txt` with the correct text.

## Running the Application

### 1. Start the Dashboard
```bash
# Activate environment
source venv/bin/activate

# Start dashboard
python main.py
```

### 2. Browser Setup
- Open Chrome/Firefox to `http://localhost:8050`
- The dashboard will show benchmark results and visualizations

## Project Structure

```
llm_optimizer/
├── config/          # Configuration and data models
├── src/
│   ├── core/        # Core business logic (LLM clients, extraction)
│   ├── evaluation/  # Metrics and evaluation (including LLM judge)
│   ├── utils/       # Utility functions (JSON, prompts, LLM provider)
│   └── dashboard/   # Dash Plotly application
└── data/           # Images, ground truth, results
```

## Key Features

- **Multi-model LLM benchmarking** across providers (Anthropic, OpenAI, Google)
- **Comprehensive evaluation metrics** including fuzzy matching, semantic similarity, and LLM-as-judge
- **Interactive Dash Plotly visualizations** for real-time performance analysis
- **Production-ready architecture** with proper error handling, logging, and type safety

## Troubleshooting

### If API calls fail:
- Check your API keys in the .env file
- Verify you have sufficient API credits
- Check network connectivity

### If dashboard won't start:
- Ensure all dependencies are installed
- Check that the port 8050 is available
- Verify the virtual environment is activated

## Files to Explore

1. **src/core/llm_client.py** - Clean abstraction pattern for LLM providers
2. **src/evaluation/judge.py** - LLM-as-judge implementation
3. **src/dashboard/app.py** - Interactive visualizations
4. **config/models.py** - Pydantic validation models