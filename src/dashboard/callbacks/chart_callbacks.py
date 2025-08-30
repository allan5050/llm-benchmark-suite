"""
Callbacks for updating charts in the dashboard.
"""

import logging
import pandas as pd
import numpy as np
import plotly.graph_objs as go
import plotly.express as px
from dash import Input, Output
from pathlib import Path

from config.models import DashboardData

logger = logging.getLogger(__name__)

# Global reference to benchmark data - will be set during app initialization
benchmark_data: DashboardData = None

def set_benchmark_data(data: DashboardData):
    """Set the global benchmark data reference."""
    global benchmark_data
    benchmark_data = data

def create_rankings_chart():
    """Create model rankings bar chart."""
    if not benchmark_data or not benchmark_data.model_rankings:
        # Create empty figure
        fig = go.Figure()
        fig.add_annotation(
            text="No data yet. Run a benchmark to see results!",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Create bar chart
    models = list(benchmark_data.model_rankings.keys())
    scores = list(benchmark_data.model_rankings.values())
    
    fig = go.Figure(data=[
        go.Bar(
            x=scores,
            y=models,
            orientation='h',
            marker=dict(
                color=scores,
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(title="Score")
            ),
            text=[f"{s:.1f}" for s in scores],
            textposition='outside'
        )
    ])
    
    fig.update_layout(
        title="Model Rankings by Composite Score",
        xaxis_title="Composite Score (0-100)",
        yaxis_title="Model",
        height=400,
        margin=dict(l=150, r=50, t=80, b=60),
        font=dict(size=12),  # Larger font for presentation
        title_font=dict(size=16),
        # Removed hard-to-read annotation - will be replaced with tooltip
    )
    
    return fig

def create_metrics_radar():
    """Create metrics radar chart."""
    if not benchmark_data or not benchmark_data.benchmark_results:
        fig = go.Figure()
        fig.add_annotation(
            text="No data yet. Run a benchmark to see results!",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # EXTENSIVE LOGGING: Check what data we actually have
    logger.info(f"🔍 Radar chart creating with {len(benchmark_data.benchmark_results)} results")
    
    # Aggregate metrics by model
    model_metrics = {}
    for i, result in enumerate(benchmark_data.benchmark_results):
        model_key = f"{result.provider}:{result.model_name}"
        if model_key not in model_metrics:
            model_metrics[model_key] = []
        
        # DETAILED LOGGING: Examine each result's metrics
        logger.info(f"📊 Result {i} - Model: {model_key}, Image: {result.image_name}")
        logger.info(f"📈 Raw metrics object type: {type(result.metrics)}")
        logger.info(f"📈 Raw metrics dict: {result.metrics.model_dump() if hasattr(result.metrics, 'model_dump') else 'No model_dump method'}")
        
        # Log individual metric access attempts
        try:
            content_acc = getattr(result.metrics, 'content_accuracy', 'MISSING')
            fuzzy = getattr(result.metrics, 'fuzzy_match', 'MISSING')
            semantic = getattr(result.metrics, 'semantic_similarity', 'MISSING')
            f1 = getattr(result.metrics, 'f1_score', 'MISSING')
            structural = getattr(result.metrics, 'structural_integrity', 'MISSING')
            judge = getattr(result.metrics, 'llm_judge_score', 'MISSING')
            
            logger.info(f"📈 Individual metrics: content_accuracy={content_acc}, fuzzy_match={fuzzy}, semantic_similarity={semantic}, f1_score={f1}, structural_integrity={structural}, llm_judge_score={judge}")
        except Exception as e:
            logger.error(f"❌ Error accessing metrics attributes: {e}")
        
        model_metrics[model_key].append(result.metrics)
    
    # Create radar chart
    categories = ['Content Accuracy', 'Fuzzy Match', 'Semantic Sim.', 'F1 Score', 'Structural Int.', 'Judge Score']
    
    fig = go.Figure()
    
    for model, metrics_list in model_metrics.items():
        logger.info(f"🔄 Processing {model} with {len(metrics_list)} metric objects")
        
        # DETAILED LOGGING: Extract values with extensive debugging
        content_values = []
        fuzzy_values = []
        semantic_values = []
        f1_values = []
        structural_values = []
        judge_values = []
        
        for j, m in enumerate(metrics_list):
            logger.info(f"   📊 Metrics object {j}: {type(m)}")
            
            # Extract each value with detailed logging
            content_val = getattr(m, 'content_accuracy', 0.0)
            fuzzy_val = getattr(m, 'fuzzy_match', 0.0)
            semantic_val = getattr(m, 'semantic_similarity', 0.0) 
            f1_val = getattr(m, 'f1_score', 0.0)
            structural_val = getattr(m, 'structural_integrity', getattr(m, 'format_preservation', 0.0))
            judge_val = getattr(m, 'llm_judge_score', 0.0)
            
            logger.info(f"   📈 Values: content={content_val}, fuzzy={fuzzy_val}, semantic={semantic_val}, f1={f1_val}, structural={structural_val}, judge={judge_val}")
            
            content_values.append(content_val)
            fuzzy_values.append(fuzzy_val)
            semantic_values.append(semantic_val)
            f1_values.append(f1_val)
            structural_values.append(structural_val)
            judge_values.append(judge_val)
        
        # Calculate averages with detailed logging
        avg_metrics = {
            'Content Accuracy': np.mean(content_values),
            'Fuzzy Match': np.mean(fuzzy_values),
            'Semantic Sim.': np.mean(semantic_values),
            'F1 Score': np.mean(f1_values),
            'Structural Int.': np.mean(structural_values),
            'Judge Score': np.mean([j / 100 for j in judge_values])
        }
        
        # EXTENSIVE DEBUG LOGGING
        logger.info(f"📊 Raw value arrays for {model}:")
        logger.info(f"   Content: {content_values} -> avg: {avg_metrics['Content Accuracy']}")
        logger.info(f"   Fuzzy: {fuzzy_values} -> avg: {avg_metrics['Fuzzy Match']}")
        logger.info(f"   Semantic: {semantic_values} -> avg: {avg_metrics['Semantic Sim.']}")
        logger.info(f"   F1: {f1_values} -> avg: {avg_metrics['F1 Score']}")
        logger.info(f"   Structural: {structural_values} -> avg: {avg_metrics['Structural Int.']}")
        logger.info(f"   Judge: {judge_values} -> avg: {avg_metrics['Judge Score']}")
        
        logger.info(f"🎯 Final radar chart data for {model}: {avg_metrics}")
        
        # Convert any NaN values to 0.0 for chart display
        for key in avg_metrics:
            if np.isnan(avg_metrics[key]):
                logger.warning(f"⚠️ Converting NaN to 0.0 for {key} in {model}")
                avg_metrics[key] = 0.0
        
        fig.add_trace(go.Scatterpolar(
            r=[avg_metrics[cat] for cat in categories],
            theta=categories,
            fill='toself',
            name=model.split(':')[1]  # Just show model name
        ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 1],
                tickfont=dict(size=12)
            ),
            angularaxis=dict(
                tickfont=dict(size=12)
            )
        ),
        showlegend=True,
        title="Metrics Comparison Radar Chart",
        font=dict(size=12),  # Larger font for presentation
        title_font=dict(size=16),
        legend=dict(
            orientation="h",  # Horizontal legend
            yanchor="bottom",
            y=-0.45,  # Position further below to avoid overlapping chart labels
            xanchor="center",
            x=0.5,
            font=dict(size=12)  # Larger legend font
        ),
        margin=dict(l=50, r=50, t=80, b=120),  # Increase bottom margin for legend
        height=400
        # Removed hard-to-read annotation - will be replaced with tooltip
    )
    
    return fig

def get_quadrant_description(speed, accuracy, median_speed, median_accuracy):
    """Get descriptive text for the quadrant based on speed and accuracy."""
    if speed >= median_speed and accuracy >= median_accuracy:
        return "Fast & Accurate ✨"
    elif speed < median_speed and accuracy >= median_accuracy:
        return "Slow but Accurate 🎯"
    elif speed >= median_speed and accuracy < median_accuracy:
        return "Fast but Inaccurate ⚡"
    else:
        return "Slow & Inaccurate 🐌"


def create_speed_accuracy_scatter():
    """Create speed vs accuracy scatter plot."""
    if not benchmark_data or not benchmark_data.benchmark_results:
        fig = go.Figure()
        fig.add_annotation(
            text="No data yet. Run a benchmark to see results!",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Import the image naming utility
    from ...utils.image_naming import get_image_display_name
    
    # Prepare data for scatter plot
    data_points = []
    for result in benchmark_data.benchmark_results:
        # Get friendly name for the image
        filename = Path(result.image_name).name
        friendly_name = filename  # Default to filename
        if hasattr(result, 'ground_truth') and result.ground_truth:
            friendly_name = get_image_display_name(filename, result.ground_truth)
        
        data_points.append({
            'model': f"{result.provider}:{result.model_name}",
            'speed': 1 / result.total_time if result.total_time > 0 else 0,
            'accuracy': result.metrics.composite_score,
            'image': filename,  # Keep original filename for reference
            'friendly_name': friendly_name  # Add friendly name for display
        })
    
    df = pd.DataFrame(data_points)
    
    # Create scatter plot
    fig = px.scatter(
        df,
        x='speed',
        y='accuracy',
        color='model',
        hover_data=['image'],
        labels={
            'speed': 'Processing Speed (images/second)',
            'accuracy': 'Composite Score (0-100)',
            'model': 'Model'
        },
        title="Speed vs Accuracy Trade-off"
    )
    
    # Make dots much bigger for presentation visibility
    for trace in fig.data:
        trace.marker.size = 20  # Much larger dots (default is usually 6-8)
        trace.marker.line.width = 2  # Thicker border for better definition
        trace.marker.line.color = 'black'  # Black border for contrast
    
    # Add quadrant divider lines
    median_speed = df['speed'].median()
    median_accuracy = 50  # Use 50 as accuracy threshold
    
    fig.add_hline(y=median_accuracy, line_dash="dash", line_color="gray", opacity=0.5)
    fig.add_vline(x=median_speed, line_dash="dash", line_color="gray", opacity=0.5)
    
    # Add subtle quadrant background colors
    speed_range = df['speed'].max() - df['speed'].min()
    accuracy_range = df['accuracy'].max() - df['accuracy'].min()
    
    # Top-right quadrant (Fast & Accurate) - light green
    fig.add_shape(
        type="rect",
        xref="x", yref="y",
        x0=median_speed, y0=median_accuracy,
        x1=df['speed'].max() + speed_range * 0.05, y1=df['accuracy'].max() + accuracy_range * 0.05,
        fillcolor="rgba(0, 255, 0, 0.1)",
        line=dict(width=0),
        layer="below"
    )
    
    # Top-left quadrant (Slow but Accurate) - light blue
    fig.add_shape(
        type="rect",
        xref="x", yref="y",
        x0=df['speed'].min() - speed_range * 0.05, y0=median_accuracy,
        x1=median_speed, y1=df['accuracy'].max() + accuracy_range * 0.05,
        fillcolor="rgba(0, 0, 255, 0.1)",
        line=dict(width=0),
        layer="below"
    )
    
    # Bottom-right quadrant (Fast but Inaccurate) - light orange
    fig.add_shape(
        type="rect",
        xref="x", yref="y",
        x0=median_speed, y0=df['accuracy'].min() - accuracy_range * 0.05,
        x1=df['speed'].max() + speed_range * 0.05, y1=median_accuracy,
        fillcolor="rgba(255, 165, 0, 0.1)",
        line=dict(width=0),
        layer="below"
    )
    
    # Bottom-left quadrant (Slow & Inaccurate) - light red
    fig.add_shape(
        type="rect",
        xref="x", yref="y",
        x0=df['speed'].min() - speed_range * 0.05, y0=df['accuracy'].min() - accuracy_range * 0.05,
        x1=median_speed, y1=median_accuracy,
        fillcolor="rgba(255, 0, 0, 0.1)",
        line=dict(width=0),
        layer="below"
    )
    
    # Update layout with better legend positioning to avoid overlapping axis labels
    fig.update_layout(
        legend=dict(
            orientation="h",  # Horizontal legend
            yanchor="top",
            y=-0.25,  # Position further below to avoid overlapping X-axis label
            xanchor="center",
            x=0.5,
            font=dict(size=12),  # Larger legend font
            title=dict(text="Model", font=dict(size=14))
        ),
        margin=dict(l=60, r=60, t=80, b=120),  # Increased bottom margin for legend
        height=400,
        font=dict(size=12),  # Larger font for presentation
        title_font=dict(size=16),
        xaxis=dict(
            title=dict(text="Processing Speed (images/second)", font=dict(size=14)),
            title_standoff=25,  # Add space between axis and title
            tickfont=dict(size=12)
        ),
        yaxis=dict(
            title=dict(text="Accuracy Score (0-100)", font=dict(size=14)),
            title_standoff=25,  # Add space between axis and title
            tickfont=dict(size=12)
        )
    )
    
    # Update hover template to include quadrant information for each trace
    # Plotly Express creates separate traces for each model, so we need to handle them individually
    for i, trace in enumerate(fig.data):
        # Get the model name for this trace (from the trace name)
        trace_model = trace.name
        
        # Filter dataframe to only include points for this model
        model_data = df[df['model'] == trace_model]
        
        # Create customdata for this specific trace
        trace_customdata = [[row['image'], 
                           row['friendly_name'],
                           get_quadrant_description(row['speed'], row['accuracy'], median_speed, median_accuracy), 
                           row['model']] 
                          for _, row in model_data.iterrows()]
        
        # Update this specific trace
        fig.data[i].update(
            hovertemplate="<b style='font-size: 18px;'>%{customdata[3]}</b><br>" +
                         "<span style='font-size: 16px;'>Speed: %{x:.2f} img/sec</span><br>" +
                         "<span style='font-size: 16px;'>Accuracy: %{y:.1f}</span><br>" +
                         "<span style='font-size: 16px;'>Image: %{customdata[1]}</span><br>" +
                         "<span style='font-size: 16px;'>Filename: %{customdata[0]}</span><br>" +
                         "<i style='font-size: 16px;'>Quadrant: %{customdata[2]}</i>" +
                         "<extra></extra>",
            customdata=trace_customdata
        )
    
    return fig

def create_heatmap_chart():
    """Create performance heatmap."""
    if not benchmark_data or not benchmark_data.benchmark_results:
        fig = go.Figure()
        fig.add_annotation(
            text="No data yet. Run a benchmark to see results!",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Import the image naming utility
    from ...utils.image_naming import create_image_name_mapping, get_image_display_name
    
    # Create matrix of scores
    models = list(set([f"{r.model_name}" for r in benchmark_data.benchmark_results]))
    images = list(set([Path(r.image_name).name for r in benchmark_data.benchmark_results]))
    
    # Create friendly name mapping for images with very short filenames for heatmap readability
    image_friendly_names = {}
    for result in benchmark_data.benchmark_results:
        if hasattr(result, 'ground_truth') and result.ground_truth:
            filename = Path(result.image_name).name
            if filename not in image_friendly_names:
                # Use very short filename length (15 chars) for heatmap readability
                friendly_name = get_image_display_name(filename, result.ground_truth, max_filename_length=15)
                image_friendly_names[filename] = friendly_name
    
    # Use friendly names for x-axis labels, fallback to filenames if no ground truth
    x_labels = [image_friendly_names.get(img, img) for img in images]
    
    # Create score matrix
    score_matrix = np.zeros((len(models), len(images)))
    for i, model in enumerate(models):
        for j, image in enumerate(images):
            # Find matching result
            for result in benchmark_data.benchmark_results:
                if result.model_name == model and Path(result.image_name).name == image:
                    score_matrix[i, j] = result.metrics.composite_score
                    break
    
    # Create heatmap
    fig = go.Figure(data=go.Heatmap(
        z=score_matrix,
        x=x_labels,
        y=models,
        colorscale='RdYlGn',
        text=score_matrix.round(1),
        texttemplate="%{text}",
        textfont={"size": 18},  # Much bigger text for presentation visibility
        colorbar=dict(title="Score"),
        # Add custom hover template to show both friendly name and filename
        hovertemplate="<b>%{y}</b><br>" +
                     "Image: %{x}<br>" +
                     "Score: %{z:.1f}<br>" +
                     "<extra></extra>"
    ))
    
    fig.update_layout(
        title="Model Performance Heatmap",
        xaxis_title="Images (with friendly names)",
        yaxis_title="Models",
        height=400,
        font=dict(size=12),  # Larger font for presentation
        title_font=dict(size=16),
        # Improve x-axis label readability
        xaxis=dict(
            tickangle=45,
            tickmode='array',
            ticktext=x_labels,
            tickvals=list(range(len(x_labels))),
            title=dict(font=dict(size=14)),
            tickfont=dict(size=10)
        ),
        yaxis=dict(
            title=dict(font=dict(size=14)),
            tickfont=dict(size=12)
        )
    )
    
    return fig

def create_experiment_comparison_chart():
    """Create experiment comparison chart."""
    if not benchmark_data or not benchmark_data.benchmark_results:
        fig = go.Figure()
        fig.add_annotation(
            text="No data yet. Run a benchmark to see results!",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Group results by meaningful experiment distinctions
    experiment_data = {}
    
    # First, check if we have actual OCR experiments
    has_ocr_experiments = any("ocr_preprocessing" in (r.experiment_tags or []) for r in benchmark_data.benchmark_results)
    has_two_pass_experiments = any("two_pass_refinement" in (r.experiment_tags or []) for r in benchmark_data.benchmark_results)
    
    for result in benchmark_data.benchmark_results:
        tags = result.experiment_tags or ["baseline"]
        
        # Create meaningful experiment categories
        if "ocr_preprocessing" in tags:
            experiment_type = "OCR + LLM"
        elif "two_pass_refinement" in tags:
            experiment_type = "Two-Pass LLM"
        else:
            experiment_type = "LLM Only"
        
        # Include model information for better differentiation
        experiment_key = f"{experiment_type} ({result.provider}:{result.model_name})"
        
        if experiment_key not in experiment_data:
            experiment_data[experiment_key] = []
        experiment_data[experiment_key].append(result.metrics.composite_score)
    
    # Create box plot for experiment comparison
    fig = go.Figure()
    
    # Define colors for different experiment types
    color_map = {
        "LLM Only": "lightblue",
        "OCR + LLM": "orange", 
        "Two-Pass LLM": "lightgreen"
    }
    
    for experiment_key, scores in experiment_data.items():
        # Extract experiment type for coloring
        experiment_type = experiment_key.split(" (")[0]
        color = color_map.get(experiment_type, "gray")
        
        fig.add_trace(go.Box(
            y=scores,
            name=experiment_key,
            boxpoints='outliers',
            jitter=0.3,
            pointpos=-1.8,
            marker_color=color
        ))
    
    fig.update_layout(
        title="Experiment Performance Comparison",
        yaxis_title="Composite Score",
        xaxis_title="Experiment Configuration",
        showlegend=True,
        font=dict(size=12),  # Larger font for presentation
        title_font=dict(size=16),
        legend=dict(
            orientation="v",  # Vertical legend to avoid overlap
            yanchor="top",
            y=1.0,  # Position at top right
            xanchor="left",
            x=1.05,  # Position to the right of the chart
            font=dict(size=10)
        ),
        margin=dict(l=50, r=150, t=80, b=100),  # Increase right margin for legend
        height=500,  # Increase height to accommodate more data
        xaxis=dict(
            title=dict(font=dict(size=14)),
            tickfont=dict(size=10),
            tickangle=45  # Angle labels to prevent overlap
        ),
        yaxis=dict(
            title=dict(font=dict(size=14)),
            tickfont=dict(size=12)
        )
    )
    
    # Add helpful annotation if no experimental variations exist
    if not has_ocr_experiments and not has_two_pass_experiments:
        fig.add_annotation(
            text="💡 All experiments use standard LLM processing. Enable OCR preprocessing or two-pass refinement to see experimental comparisons.",
            xref="paper", yref="paper", 
            x=0.5, y=0.95, showarrow=False,
            font=dict(size=10, color="blue"),
            bgcolor="rgba(173,216,230,0.8)",
            bordercolor="blue",
            borderwidth=1
        )
    
    return fig

def create_ocr_experiment_chart():
    """Create OCR experiment results chart."""
    if not benchmark_data or not benchmark_data.benchmark_results:
        fig = go.Figure()
        fig.add_annotation(
            text="No data yet. Run a benchmark to see results!",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Separate baseline vs OCR results with model breakdown
    baseline_scores_by_model = {}
    ocr_scores_by_model = {}
    ocr_confidences = []
    
    for result in benchmark_data.benchmark_results:
        model_key = f"{result.provider}:{result.model_name}"
        
        if "ocr_preprocessing" in (result.experiment_tags or []):
            if model_key not in ocr_scores_by_model:
                ocr_scores_by_model[model_key] = []
            ocr_scores_by_model[model_key].append(result.metrics.composite_score)
            if result.extraction_result.ocr_confidence:
                ocr_confidences.append(result.extraction_result.ocr_confidence)
        else:
            if model_key not in baseline_scores_by_model:
                baseline_scores_by_model[model_key] = []
            baseline_scores_by_model[model_key].append(result.metrics.composite_score)
    
    # Create comparison chart
    fig = go.Figure()
    
    # Create grouped bar chart showing baseline vs OCR for each model
    if baseline_scores_by_model or ocr_scores_by_model:
        # Get all unique models
        all_models = set(baseline_scores_by_model.keys()) | set(ocr_scores_by_model.keys())
        
        baseline_avgs = []
        ocr_avgs = []
        model_labels = []
        
        for model in sorted(all_models):
            model_labels.append(model)
            
            # Calculate averages
            if model in baseline_scores_by_model:
                baseline_avg = sum(baseline_scores_by_model[model]) / len(baseline_scores_by_model[model])
            else:
                baseline_avg = 0
            baseline_avgs.append(baseline_avg)
            
            if model in ocr_scores_by_model:
                ocr_avg = sum(ocr_scores_by_model[model]) / len(ocr_scores_by_model[model])
            else:
                ocr_avg = 0
            ocr_avgs.append(ocr_avg)
        
        # Add traces for baseline and OCR
        if any(baseline_avgs):
            fig.add_trace(go.Bar(
                x=model_labels,
                y=baseline_avgs,
                name="LLM Only",
                marker_color='lightblue'
            ))
        
        if any(ocr_avgs):
            fig.add_trace(go.Bar(
                x=model_labels,
                y=ocr_avgs,
                name="OCR + LLM",
                marker_color='orange'
            ))
    
    # If no OCR experiments, show more detailed baseline information
    if not ocr_scores_by_model and baseline_scores_by_model:
        # Show individual baseline results by image/model
        image_model_data = {}
        for result in benchmark_data.benchmark_results:
            if "ocr_preprocessing" not in (result.experiment_tags or ["baseline"]):
                key = f"{Path(result.image_name).stem} ({result.model_name})"
                if key not in image_model_data:
                    image_model_data[key] = []
                image_model_data[key].append(result.metrics.composite_score)
        
        # Create detailed baseline comparison
        fig = go.Figure()
        
        for key, scores in image_model_data.items():
            avg_score = sum(scores) / len(scores)
            fig.add_trace(go.Bar(
                x=[key],
                y=[avg_score],
                name=key,
                marker_color='lightblue',
                showlegend=False
            ))
        
        fig.update_layout(
            title="Baseline Performance by Image/Model",
            yaxis_title="Composite Score",
            barmode='group',
            showlegend=False,
            font=dict(size=12),
            title_font=dict(size=16),
            margin=dict(l=50, r=50, t=80, b=100),
            height=400,
            xaxis=dict(
                title=dict(font=dict(size=14)),
                tickfont=dict(size=12)
            ),
            yaxis=dict(
                title=dict(font=dict(size=14)),
                tickfont=dict(size=12)
            )
        )
        
        # Add annotation explaining the data
        fig.add_annotation(
            text="No OCR experiments found. Showing baseline performance across different images/models.",
            xref="paper", yref="paper",
            x=0.5, y=0.95, showarrow=False,
            font=dict(size=10, color="gray"),
            bgcolor="rgba(255,255,255,0.8)",
            bordercolor="gray",
            borderwidth=1
        )
        
        # Add helpful instruction annotation
        fig.add_annotation(
            text="💡 To run OCR experiments: Check 'Enable OCR Preprocessing' in the experiment configuration and run a new benchmark.",
            xref="paper", yref="paper",
            x=0.5, y=0.05, showarrow=False,
            font=dict(size=10, color="blue"),
            bgcolor="rgba(173,216,230,0.8)",
            bordercolor="blue",
            borderwidth=1
        )
        
        return fig
    
    # Standard OCR vs Baseline comparison layout
    if baseline_scores_by_model or ocr_scores_by_model:
        fig.update_layout(
            title="LLM vs OCR+LLM Performance by Model",
            yaxis_title="Average Composite Score",
            xaxis_title="Model",
            barmode='group',
            showlegend=True,
            font=dict(size=12),  # Larger font for presentation
            title_font=dict(size=16),
            legend=dict(
                orientation="h",  # Horizontal legend
                yanchor="bottom",
                y=-0.15,  # Position below the chart
                xanchor="center",
                x=0.5,
                font=dict(size=12)
            ),
            margin=dict(l=50, r=50, t=80, b=100),  # Increase bottom margin for legend
            height=400,
            xaxis=dict(
                title=dict(font=dict(size=14)),
                tickfont=dict(size=12),
                tickangle=45  # Angle model names to prevent overlap
            ),
            yaxis=dict(
                title=dict(font=dict(size=14)),
                tickfont=dict(size=12)
            )
        )
        
        # Add performance summary annotation if we have both types
        if ocr_scores_by_model and baseline_scores_by_model:
            total_ocr_avg = sum(sum(scores)/len(scores) for scores in ocr_scores_by_model.values()) / len(ocr_scores_by_model)
            total_baseline_avg = sum(sum(scores)/len(scores) for scores in baseline_scores_by_model.values()) / len(baseline_scores_by_model)
            improvement = ((total_ocr_avg - total_baseline_avg) / total_baseline_avg) * 100
            
            fig.add_annotation(
                text=f"Overall: OCR+LLM {'improves' if improvement > 0 else 'reduces'} performance by {abs(improvement):.1f}%",
                xref="paper", yref="paper",
                x=0.5, y=0.95, showarrow=False,
                font=dict(size=12, color="green" if improvement > 0 else "red"),
                bgcolor="rgba(255,255,255,0.8)",
                bordercolor="gray",
                borderwidth=1
            )
    
    return fig

def register_chart_callbacks(app, benchmark_data_instance):
    """Register chart callbacks with the app."""
    global benchmark_data
    benchmark_data = benchmark_data_instance