# 🧪 OCR Experiment Guide

## Overview

This guide shows you how to use the OCR experiment system to test whether OCR preprocessing improves LLM text extraction performance. The system allows you to run the same models on the same images with and without OCR preprocessing, making it easy to see the impact.

## 🎯 What We're Testing

**Hypothesis**: OCR preprocessing provides context to LLMs, reducing cognitive load and improving accuracy.

**Approach**: Compare performance of the same LLM model on the same images:
1. **Baseline**: Direct LLM extraction (no OCR)
2. **OCR Enhanced**: OCR preprocessing + LLM extraction with enhanced prompts

## 🚀 Quick Start

### 1. Run the Demo Script

```bash
python scripts/demo_ocr_experiment.py
```

This will automatically run both baseline and OCR tests and show you the comparison.

### 2. Use the Dashboard

The dashboard provides a visual interface for running experiments:

1. **Start the dashboard**: `python main.py`
2. **Open browser**: Navigate to `http://127.0.0.1:8050`
3. **Configure experiments**: Use the experiment controls

## 🎛️ Dashboard Experiment Controls

### Experiment Configuration Section

The dashboard includes a dedicated experiment configuration section with:

- **OCR Preprocessing Checkbox**: Enable/disable OCR preprocessing
- **Two-Pass Refinement Checkbox**: Enable two-pass LLM refinement (future feature)
- **Experiment Tags Dropdown**: Select experiment identifiers

### Running Experiments

1. **Select Models**: Choose 1-3 models to test
2. **Select Images**: Pick 2-5 test images
3. **Configure Experiments**:
   - **Baseline Test**: Uncheck "Enable OCR Preprocessing"
   - **OCR Test**: Check "Enable OCR Preprocessing"
4. **Run Benchmark**: Click "🚀 Run Benchmark"

## 📊 Understanding Results

### Key Metrics to Compare

1. **Composite Score**: Overall performance (0-100)
2. **F1 Score**: Balance of precision and recall
3. **Processing Time**: Total time including OCR preprocessing
4. **OCR Confidence**: Quality of OCR text (when enabled)

### Visual Comparisons

The dashboard provides several charts for comparing results:

- **OCR vs Baseline Chart**: Direct performance comparison
- **Experiment Comparison**: Box plots showing performance distributions
- **Experiment Analysis Tab**: Detailed breakdown of experiment results

## 🔍 Experiment Analysis Tab

Navigate to the "Experiment Analysis" tab to see:

- **Experiment Summary Table**: Count, average scores, and timing for each experiment type
- **OCR Details**: Whether OCR was used and its impact
- **Performance Breakdown**: Detailed metrics for each experiment configuration

## 📈 Interpreting Results

### Performance Improvement

- **Score Increase > 5%**: OCR significantly helps
- **Score Increase 1-5%**: OCR provides modest improvement
- **Score Change < 1%**: OCR has minimal impact
- **Score Decrease**: OCR may be degrading performance

### Timing Considerations

- **OCR adds time**: Consider accuracy vs. speed trade-off
- **OCR reduces time**: Best case scenario
- **Time increase < 20%**: Usually acceptable for accuracy gains

## 🎯 Best Practices

### 1. Consistent Testing

- Use the same models and images for both tests
- Run tests in the same session for fair comparison
- Ensure similar image complexity across test sets

### 2. Image Selection

- **Good OCR candidates**: Clean text, high contrast, standard fonts
- **Poor OCR candidates**: Handwriting, low quality, unusual fonts
- **Mixed content**: Test both types to see OCR's impact

### 3. Model Considerations

- **Large models** (GPT-4, Claude-3): May benefit less from OCR
- **Smaller models** (Haiku, GPT-3.5): May benefit more from OCR
- **Multimodal models**: May handle images better without OCR

## 🔧 Advanced Configuration

### OCR Settings

Configure OCR behavior in `config/settings.py`:

```python
class ExperimentConfig(BaseSettings):
    enable_ocr_experiment: bool = True
    ocr_confidence_threshold: float = 0.7
    ocr_language: str = "eng"
```

### Custom Prompts

The system automatically enhances prompts with OCR text when available. You can customize the enhancement logic in `src/utils/ocr_experiment_manager.py`.

## 📋 Example Workflow

### Step 1: Baseline Test
1. Select model: `anthropic:claude-3-haiku-20240307`
2. Select images: `receipt1.png`, `document1.png`
3. **Uncheck** "Enable OCR Preprocessing"
4. Click "Run Benchmark"
5. Note results and timing

### Step 2: OCR Test
1. Keep same model and images
2. **Check** "Enable OCR Preprocessing"
3. Click "Run Benchmark"
4. Compare results with baseline

### Step 3: Analysis
1. Go to "Experiment Analysis" tab
2. Compare average scores and timing
3. View OCR vs Baseline charts
4. Check OCR confidence scores

## 🚨 Troubleshooting

### Common Issues

1. **OCR not working**: Check if dependencies are installed
2. **No improvement**: OCR may not help for your specific use case
3. **Performance degradation**: OCR quality may be poor for your images

### Debug Mode

Enable debug output to see detailed OCR processing:

```python
# In config/settings.py
enable_ocr_experiment: bool = True
ocr_confidence_threshold: float = 0.5  # Lower threshold for testing
```

## 📚 Next Steps

### Future Enhancements

1. **Two-Pass Refinement**: LLM correction of OCR results
2. **Multiple OCR Engines**: Compare Tesseract, Google Vision, AWS Textract
3. **Confidence-Based Routing**: Use OCR only when confidence is high
4. **Cost Analysis**: Include API cost considerations

### Custom Experiments

Extend the system for your specific needs:

1. **Domain-Specific Testing**: Test on your specific document types
2. **Prompt Engineering**: Optimize prompts for your use case
3. **Metric Customization**: Add your own evaluation criteria

## 🎉 Success Metrics

You'll know the OCR experiment system is working when you can:

- ✅ Run baseline and OCR tests in the same dashboard session
- ✅ Clearly see performance differences between approaches
- ✅ Understand whether OCR helps for your specific use case
- ✅ Make informed decisions about using OCR in production

---

**Remember**: The goal is to make it crystal clear whether OCR preprocessing helps improve LLM text extraction performance. The system provides both quantitative metrics and visual comparisons to help you make that determination.
