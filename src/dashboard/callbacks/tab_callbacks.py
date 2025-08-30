"""
Tab callbacks for the dashboard.
"""

import logging
import json
from pathlib import Path
import base64
import io
from typing import Dict, Any, List, Optional, Tuple
from PIL import Image
import pandas as pd
import dash
from dash import dcc, html, Input, Output, State, dash_table, ALL, callback_context
import dash_bootstrap_components as dbc
import time

from config.models import DashboardData
from config.settings import settings

# Configure logger for this module
logger = logging.getLogger(__name__)


def get_available_runs(limit: int = 20) -> List[Dict[str, str]]:
    """
    Get list of available runs with their timestamps for dropdown selection.
    
    Args:
        limit: Maximum number of recent runs to return
        
    Returns:
        List of dictionaries with 'label' and 'value' for dropdown options
    """
    runs = []
    
    try:
        results_dir = Path(settings.data.results_dir)
        if not results_dir.exists():
            return runs
        
        # Get run directories
        run_dirs = [d for d in results_dir.iterdir() if d.is_dir() and d.name.startswith("run_")]
        run_dirs.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        for run_dir in run_dirs[:limit]:
            # Check if this run has judge logs
            judge_logs_dir = run_dir / "judge_logs"
            index_file = run_dir / "index.json"
            
            if judge_logs_dir.exists() and index_file.exists():
                # Parse timestamp from directory name
                timestamp_str = run_dir.name.replace("run_", "")
                try:
                    # Format: YYYYMMDD_HHMMSS
                    from datetime import datetime
                    dt = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                    formatted_label = dt.strftime("%Y-%m-%d %H:%M:%S")
                    
                    # Count number of judge logs in this run
                    judge_count = len(list(judge_logs_dir.glob("*__judge.json")))
                    
                    runs.append({
                        "label": f"{formatted_label} ({judge_count} evaluations)",
                        "value": run_dir.name
                    })
                except ValueError:
                    # Fallback for malformed timestamps
                    runs.append({
                        "label": f"{timestamp_str} (Raw timestamp)",
                        "value": run_dir.name
                    })
                    
    except Exception as e:
        logger.error(f"Failed to get available runs: {e}")
    
    return runs


def load_judge_logs_from_runs(limit: int = 10) -> Dict[str, Any]:
    """
    Load judge logs from the most recent run directories.
    
    Args:
        limit: Maximum number of recent runs to check
        
    Returns:
        Dictionary of judge logs organized by run and model-image combination
    """
    judge_logs = {}
    
    try:
        results_dir = Path(settings.data.results_dir)
        if not results_dir.exists():
            return judge_logs
        
        # Get recent run directories
        run_dirs = [d for d in results_dir.iterdir() if d.is_dir() and d.name.startswith("run_")]
        run_dirs.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        for run_dir in run_dirs[:limit]:
            judge_logs_dir = run_dir / "judge_logs"
            if not judge_logs_dir.exists():
                continue
                
            # Load index.json to get file mappings
            index_file = run_dir / "index.json"
            if index_file.exists():
                try:
                    index_data = json.loads(index_file.read_text(encoding='utf-8'))
                    
                    run_key = run_dir.name
                    judge_logs[run_key] = {
                        "timestamp": run_dir.name.replace("run_", ""),
                        "logs": {}
                    }
                    
                    for entry in index_data:
                        if "judge_log" in entry.get("result_files", {}):
                            judge_log_path = run_dir / entry["result_files"]["judge_log"]
                            if judge_log_path.exists():
                                try:
                                    log_data = json.loads(judge_log_path.read_text(encoding='utf-8'))
                                    key = f"{entry['provider']}:{entry['model']}:{entry['image']}"
                                    judge_logs[run_key]["logs"][key] = log_data
                                except Exception as e:
                                    logger.warning(f"Failed to load judge log {judge_log_path}: {e}")
                                    
                except Exception as e:
                    logger.warning(f"Failed to load index from {index_file}: {e}")
                    
    except Exception as e:
        logger.error(f"Failed to load judge logs: {e}")
    
    return judge_logs


def create_category_scores_display(criteria_scores: Dict[str, float]) -> html.Div:
    """
    Create a visual display of category scores from judge evaluation.
    
    Args:
        criteria_scores: Dictionary of criterion names to scores (0-100)
        
    Returns:
        HTML component displaying scores in a grid layout
    """
    if not criteria_scores:
        return html.Div("No category scores available", className="text-muted fst-italic")
    
    # Define category display names and icons
    category_display = {
        'accuracy': ('🎯 Accuracy', 'How well the content matches ground truth'),
        'completeness': ('📋 Completeness', 'How much content was captured'),
        'format': ('📐 Format & Structure', 'How well layout and formatting were preserved'),
        'readability': ('📖 Readability', 'How clear and coherent the text is'),
        'numbers': ('🔢 Numerical Values', 'How accurately numbers were extracted'),
        'key_terms': ('🔑 Key Terms', 'How well important identifiers were captured')
    }
    
    # Create score cards for each category
    score_cards = []
    for criterion, score in criteria_scores.items():
        if criterion in category_display:
            display_name, description = category_display[criterion]
            
            # Determine score color based on value
            if score >= 90:
                score_color = "success"
                score_icon = "🟢"
            elif score >= 80:
                score_color = "success"
                score_icon = "🟢"
            elif score >= 70:
                score_color = "warning"
                score_icon = "🟡"
            elif score >= 60:
                score_color = "warning"
                score_icon = "🟡"
            else:
                score_color = "danger"
                score_icon = "🔴"
            
            score_cards.append(
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.Div([
                                html.Span(score_icon, className="fs-2 me-2"),
                                html.Span(display_name, className="fw-bold text-dark", style={"fontSize": "18px", "color": "#212529"})
                            ], className="mb-2"),
                            html.Div([
                                html.Span(
                                    f"{score:.1f}", 
                                    className=f"badge bg-{score_color} fs-4 px-4 py-3",
                                    style={"fontSize": "20px", "fontWeight": "bold"}
                                )
                            ], className="text-center mb-2"),
                            html.Small(description, className="text-dark d-block text-center", style={"fontSize": "14px", "color": "#212529", "fontWeight": "500"})
                        ], className="text-center p-3")
                    ])
                ], width=6, className="mb-3")
            )
    
    # Arrange in a responsive grid
    return dbc.Row(score_cards, className="g-2")


def create_category_scores_chart(criteria_scores: Dict[str, float]) -> html.Div:
    """
    Create a radar chart visualization of category scores.
    
    Args:
        criteria_scores: Dictionary of criterion names to scores (0-100)
        
    Returns:
        HTML component with Plotly radar chart
    """
    if not criteria_scores:
        return html.Div("No category scores available for chart", className="text-muted fst-italic")
    
    # Define category display names
    category_display = {
        'accuracy': 'Accuracy',
        'completeness': 'Completeness',
        'format': 'Format & Structure',
        'readability': 'Readability',
        'numbers': 'Numerical Values',
        'key_terms': 'Key Terms'
    }
    
    # Prepare data for radar chart
    categories = []
    scores = []
    
    for criterion, score in criteria_scores.items():
        if criterion in category_display:
            categories.append(category_display[criterion])
            scores.append(score)
    
    if not categories:
        return html.Div("No valid category scores found", className="text-muted fst-italic")
    
    # Create radar chart
    import plotly.graph_objects as go
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatterpolar(
        r=scores,
        theta=categories,
        fill='toself',
        name='Category Scores',
        line_color='rgb(32, 201, 151)',
        fillcolor='rgba(32, 201, 151, 0.3)'
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100],
                ticktext=['0', '25', '50', '75', '100'],
                tickvals=[0, 25, 50, 75, 100],
                tickfont=dict(size=10)
            ),
            angularaxis=dict(
                tickfont=dict(size=11)
            )
        ),
        showlegend=False,
        title={
            'text': 'Category Performance Breakdown',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 14}
        },
        margin=dict(l=50, r=50, t=50, b=50),
        height=300
    )
    
    return dcc.Graph(
        figure=fig,
        config={'displayModeBar': False},
        className="mb-3"
    )


def create_result_card_with_image(log_data: Dict[str, Any], run_name: str) -> html.Div:
    """Create a comprehensive result card with expandable image viewer."""
    metadata = log_data.get("metadata", {})
    inputs = log_data.get("inputs", {})
    judge_eval = log_data.get("judge_evaluation", {})
    comparison = log_data.get("comparison_analysis", {})
    
    image_name = metadata.get('image', 'Unknown')
    # Create a safe unique ID without special characters that might break JSON
    safe_provider = metadata.get('provider', '').replace(':', '-').replace('.', '_')
    safe_model = metadata.get('model', '').replace(':', '-').replace('.', '_').replace('/', '_')
    safe_image = image_name.replace('.', '_').replace(':', '-').replace('/', '_')
    unique_id = f"{run_name}_{safe_provider}_{safe_model}_{safe_image}"
    
    return html.Div([
        # Header with image info and expandable viewer
        dbc.Card([
            dbc.CardHeader([
                dbc.Row([
                    dbc.Col([
                        html.H5(f"📄 Image: {image_name}", className="mb-1 text-dark", style={"fontSize": "20px", "color": "#212529", "fontWeight": "bold"}),
                        html.Small(f"🕒 Processed: {metadata.get('timestamp', 'Unknown')[:19]} | ⏱️ Time: {metadata.get('processing_time', 0):.2f}s", className="text-dark", style={"fontSize": "16px", "color": "#212529", "fontWeight": "500"})
                    ], width=8),
                    dbc.Col([
                        dbc.Button(
                            "🖼️ View Image", 
                            id={"type": "view-image-btn", "index": unique_id, "image_name": image_name}, 
                            color="outline-info", 
                            size="sm",
                            className="float-end"
                        )
                    ], width=4)
                ])
            ]),
            dbc.Collapse([
                dbc.CardBody(
                    html.Div(id={"type": "image-display", "index": unique_id, "image_name": image_name})
                )
            ], id={"type": "image-collapse", "index": unique_id, "image_name": image_name}, is_open=False)
        ], className="mb-3"),
        
        # Score summary at the top
        dbc.Alert([
            dbc.Row([
                dbc.Col([
                    html.Strong("Judge Score: ", style={"fontSize": "18px", "color": "#212529", "fontWeight": "bold"}),
                    html.Span(
                        f"{judge_eval.get('overall_score', 0):.1f}/100", 
                        className="badge bg-success fs-5" if judge_eval.get('overall_score', 0) >= 80
                        else "badge bg-warning text-dark fs-5" if judge_eval.get('overall_score', 0) >= 60
                        else "badge bg-danger fs-5",
                        style={"fontSize": "18px", "fontWeight": "bold"}
                    )
                ], width=4),
                dbc.Col([
                    html.Strong("Judge Model: ", style={"fontSize": "18px", "color": "#212529", "fontWeight": "bold"}),
                    html.Code(metadata.get('judge_model', 'Unknown'), className="text-dark", style={"fontSize": "18px", "color": "#212529", "fontWeight": "500"})
                ], width=8)
            ])
        ], color="light", className="mb-3"),
        
        # Side-by-side text comparison
        dbc.Card([
            dbc.CardHeader([
                html.H5("📊 Text Comparison", className="mb-0", style={"fontSize": "22px", "color": "#212529", "fontWeight": "bold"})
            ], style={"backgroundColor": "#f8f9fa", "borderBottom": "2px solid #343a40"}),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        html.H5("✅ Ground Truth", className="text-success", style={"fontSize": "20px", "color": "#28a745", "fontWeight": "bold"}),
                        html.Small(f"📏 {comparison.get('ground_truth_length', 0)} characters", className="text-dark d-block mb-2", style={"fontSize": "16px", "color": "#212529", "fontWeight": "500"}),
                        html.Pre(
                            inputs.get("ground_truth", "No ground truth available"),
                            style={"backgroundColor": "#f8f9fa", "padding": "15px", "maxHeight": "400px", "overflow": "auto", "fontSize": "16px", "border": "2px solid #28a745", "fontWeight": "500", "color": "#212529"}
                        )
                    ], width=6),
                    dbc.Col([
                        html.H5("🔍 Extracted Text", className="text-info", style={"fontSize": "20px", "color": "#17a2b8", "fontWeight": "bold"}),
                        html.Small(f"📏 {comparison.get('extracted_text_length', 0)} characters", className="text-dark d-block mb-2", style={"fontSize": "16px", "color": "#212529", "fontWeight": "500"}),
                        html.Pre(
                            inputs.get("extracted_text", "No extracted text available"),
                            style={"backgroundColor": "#f8f9fa", "padding": "15px", "maxHeight": "400px", "overflow": "auto", "fontSize": "16px", "border": "2px solid #17a2b8", "fontWeight": "500", "color": "#212529"}
                        )
                    ], width=6)
                ])
            ])
        ], className="mb-3"),
        
        # Judge reasoning section (always visible for now)
        dbc.Card([
            dbc.CardHeader([
                html.H4("💭 Judge Reasoning & Analysis", className="mb-0", style={"fontSize": "24px", "color": "#212529", "fontWeight": "bold"})
            ], style={"backgroundColor": "#f8f9fa", "borderBottom": "2px solid #343a40"}),
            dbc.CardBody([
                # Category scores breakdown
                html.Div([
                    html.H5("📊 Category Scores", className="text-dark mb-3", style={"fontSize": "22px", "color": "#212529", "fontWeight": "bold"}),
                    create_category_scores_display(judge_eval.get("criteria_scores", {})),
                    html.Hr(className="my-3"),
                    create_category_scores_chart(judge_eval.get("criteria_scores", {}))
                ], className="mb-4"),
                
                # Reasoning text
                html.Div([
                    html.H5("💭 Detailed Reasoning", className="text-dark mb-3", style={"fontSize": "22px", "color": "#212529", "fontWeight": "bold"}),
                    format_judge_reasoning(judge_eval.get("reasoning", "No reasoning available"))
                ]),
                
                # Suggestions
                html.Div([
                    html.H5("💡 Suggestions:", className="mt-3 mb-2", style={"fontSize": "22px", "color": "#212529", "fontWeight": "bold"}),
                    html.Ul([
                        html.Li(suggestion, className="mb-2", style={"fontSize": "16px", "color": "#212529", "fontWeight": "500"}) 
                        for suggestion in judge_eval.get("suggestions", [])
                    ]) if judge_eval.get("suggestions") else html.P("No suggestions provided", className="text-dark fst-italic", style={"fontSize": "16px", "color": "#212529"})
                ]) if judge_eval.get("suggestions") else html.Div()
            ])
        ])
        
    ], className="border rounded p-3 mb-4", style={"backgroundColor": "white", "boxShadow": "0 2px 4px rgba(0,0,0,0.1)"})


def create_model_grouped_accordion(run_data: Dict[str, Any], selected_run: str) -> List:
    """Create accordion items grouped by model."""
    model_groups = {}
    
    for log_key, log_data in run_data["logs"].items():
        provider_model = f"{log_data['metadata']['provider']}:{log_data['metadata']['model']}"
        if provider_model not in model_groups:
            model_groups[provider_model] = []
        model_groups[provider_model].append((log_key, log_data))
    
    accordion_items = []
    for model_key, logs in model_groups.items():
        # Calculate summary stats
        scores = [log_data.get("judge_evaluation", {}).get("overall_score", 0) for _, log_data in logs]
        avg_score = sum(scores) / len(scores) if scores else 0
        
        # Create content
        model_content = []
        model_content.append(
            dbc.Alert([
                dbc.Row([
                    dbc.Col([
                        html.Strong("Images Processed: ", style={"fontSize": "18px", "color": "#212529", "fontWeight": "bold"}),
                        html.Span(f"{len(logs)}", className="badge bg-info", style={"fontSize": "18px", "fontWeight": "bold"})
                    ], width=6),
                    dbc.Col([
                        html.Strong("Average Score: ", style={"fontSize": "18px", "color": "#212529", "fontWeight": "bold"}),
                        html.Span(
                            f"{avg_score:.1f}/100", 
                            className="badge bg-success" if avg_score >= 80
                            else "badge bg-warning" if avg_score >= 60
                            else "badge bg-danger",
                            style={"fontSize": "18px", "fontWeight": "bold"}
                        )
                    ], width=6)
                ])
            ], color="light", className="mb-3")
        )
        
        for log_key, log_data in logs:
            model_content.append(create_result_card_with_image(log_data, selected_run))
        
        accordion_item = dbc.AccordionItem([
            html.Div(model_content)
        ], title=f"🤖 {model_key} ({len(logs)} images, avg: {avg_score:.1f}/100)", style={"fontSize": "18px", "fontWeight": "bold"})
        
        accordion_items.append(accordion_item)
    
    return accordion_items


def create_image_grouped_accordion(run_data: Dict[str, Any], selected_run: str) -> List:
    """Create accordion items grouped by image."""
    image_groups = {}
    
    for log_key, log_data in run_data["logs"].items():
        image_name = log_data['metadata']['image']
        if image_name not in image_groups:
            image_groups[image_name] = []
        image_groups[image_name].append((log_key, log_data))
    
    accordion_items = []
    for image_key, logs in image_groups.items():
        # Calculate summary stats
        scores = [log_data.get("judge_evaluation", {}).get("overall_score", 0) for _, log_data in logs]
        avg_score = sum(scores) / len(scores) if scores else 0
        
        # Create content
        image_content = []
        image_content.append(
            dbc.Alert([
                dbc.Row([
                    dbc.Col([
                        html.Strong("Models Tested: ", style={"fontSize": "18px", "color": "#212529", "fontWeight": "bold"}),
                        html.Span(f"{len(logs)}", className="badge bg-info", style={"fontSize": "18px", "fontWeight": "bold"})
                    ], width=6),
                    dbc.Col([
                        html.Strong("Average Score: ", style={"fontSize": "18px", "color": "#212529", "fontWeight": "bold"}),
                        html.Span(
                            f"{avg_score:.1f}/100", 
                            className="badge bg-success" if avg_score >= 80
                            else "badge bg-warning" if avg_score >= 60
                            else "badge bg-danger",
                            style={"fontSize": "18px", "fontWeight": "bold"}
                        )
                    ], width=6)
                ])
            ], color="light", className="mb-3")
        )
        
        for log_key, log_data in logs:
            # Add model information header when grouping by image
            model_info = html.Div([
                dbc.Alert([
                    html.H5(f"🤖 Model: {log_data['metadata']['provider']}:{log_data['metadata']['model']}", 
                           className="mb-2 text-primary", style={"fontSize": "20px", "color": "#0d6efd", "fontWeight": "bold"}),
                    html.Small(f"Judge Score: {log_data.get('judge_evaluation', {}).get('overall_score', 0):.1f}/100", 
                             className="text-dark", style={"fontSize": "16px", "color": "#212529", "fontWeight": "500"})
                ], color="light", className="mb-3")
            ])
            image_content.append(model_info)
            image_content.append(create_result_card_with_image(log_data, selected_run))
        
        accordion_item = dbc.AccordionItem([
            html.Div(image_content)
        ], title=f"🖼️ {image_key} ({len(logs)} models, avg: {avg_score:.1f}/100)", style={"fontSize": "18px", "fontWeight": "bold"})
        
        accordion_items.append(accordion_item)
    
    return accordion_items


def generate_judge_content(run_data: Dict[str, Any], selected_run: str) -> html.Div:
    """Generate judge analysis content for a specific run."""
    content_elements = []
    
    if not run_data["logs"]:
        return html.Div("No judge logs found in this run")
    
    # Add organization selector
    content_elements.extend([
        html.Div([
            html.Label("Group Results By:", className="form-label fw-bold me-3", style={"fontSize": "20px", "color": "#212529", "fontWeight": "bold"}),
            dbc.ButtonGroup([
                dbc.Button("By Model", id="group-by-model-btn", color="primary", size="lg", className="me-2", style={"fontSize": "18px", "fontWeight": "bold"}),
                dbc.Button("By Image", id="group-by-image-btn", color="outline-primary", size="lg", style={"fontSize": "18px", "fontWeight": "bold"})
            ])
        ], className="mb-4"),
        html.Hr()
    ])
    
    # Group by model and image
    model_groups = {}
    image_groups = {}
    
    for log_key, log_data in run_data["logs"].items():
        provider_model = f"{log_data['metadata']['provider']}:{log_data['metadata']['model']}"
        image_name = log_data['metadata']['image']
        
        # Group by model
        if provider_model not in model_groups:
            model_groups[provider_model] = []
        model_groups[provider_model].append((log_key, log_data))
        
        # Group by image  
        if image_name not in image_groups:
            image_groups[image_name] = []
        image_groups[image_name].append((log_key, log_data))
    
    # Create accordion groups (default: by model)
    accordion_items = create_model_grouped_accordion(run_data, selected_run)
    
    # Create the final accordion
    content_elements.append(
        dbc.Accordion(accordion_items, id="judge-results-accordion", start_collapsed=False)
    )
    
    return html.Div(content_elements)


def load_historical_benchmark_data(run_name: str) -> List[Dict[str, Any]]:
    """
    Load historical benchmark data from a specific run for Results Details tabs.
    
    Args:
        run_name: Name of the run directory (e.g., "run_20250824_094608")
        
    Returns:
        List of benchmark result dictionaries
    """
    try:
        run_path = settings.data.results_dir / run_name
        index_file = run_path / "index.json"
        
        if not index_file.exists():
            logger.warning(f"No index.json found in {run_path}")
            return []
        
        # Load index
        with open(index_file, 'r', encoding='utf-8') as f:
            index_data = json.load(f)
        
        historical_results = []
        
        for entry in index_data:
            try:
                # Load metrics data
                metrics_file = run_path / entry["result_files"]["metrics"]
                if metrics_file.exists():
                    with open(metrics_file, 'r', encoding='utf-8') as f:
                        metrics_data = json.load(f)
                    
                    # Load extracted text
                    extracted_file = run_path / entry["result_files"]["extracted"]
                    extracted_text = ""
                    if extracted_file.exists():
                        with open(extracted_file, 'r', encoding='utf-8') as f:
                            extracted_text = f.read()
                    
                    # Load ground truth
                    gt_file = run_path / entry["result_files"]["ground_truth"]
                    ground_truth = ""
                    if gt_file.exists():
                        with open(gt_file, 'r', encoding='utf-8') as f:
                            ground_truth = f.read()
                    
                    # Create a result dictionary compatible with BenchmarkResult
                    result = {
                        "model_name": f"{entry['provider']}:{entry['model']}",
                        "image_name": entry["image"],
                        "extracted_text": extracted_text,
                        "ground_truth": ground_truth,
                        "metrics": metrics_data,
                        "total_time": metrics_data.get("total_time_sec", 0.0),
                        "composite_score": metrics_data.get("composite_score", 0.0),
                        "llm_judge_score": metrics_data.get("llm_metrics", {}).get("judge_score", 0.0),
                        "f1_score": metrics_data.get("algorithmic_metrics", {}).get("f1_score", 0.0),
                        # Extract experiment information - CRITICAL for chart differentiation
                        "experiment_tags": metrics_data.get("experiment_tags", ["baseline"]),
                        "experiment_config": metrics_data.get("experiment_config", {})
                    }
                    historical_results.append(result)
                    
            except Exception as e:
                logger.error(f"Error loading historical data for {entry}: {e}")
                continue
        
        logger.info(f"📊 Loaded {len(historical_results)} historical benchmark results from {run_name}")
        return historical_results
        
    except Exception as e:
        logger.error(f"Error loading historical benchmark data from {run_name}: {e}")
        return []


def load_judge_logs_from_specific_run(run_name: str) -> Dict[str, Any]:
    """
    Load judge logs from a specific run directory.
    
    Args:
        run_name: Name of the run directory (e.g., "run_20250824_094608")
        
    Returns:
        Dictionary of judge logs for the specified run
    """
    judge_logs = {}
    
    try:
        results_dir = Path(settings.data.results_dir)
        run_dir = results_dir / run_name
        
        if not run_dir.exists():
            logger.warning(f"Run directory not found: {run_dir}")
            return judge_logs
        
        judge_logs_dir = run_dir / "judge_logs"
        index_file = run_dir / "index.json"
        
        if not judge_logs_dir.exists() or not index_file.exists():
            logger.warning(f"Judge logs or index not found in: {run_dir}")
            return judge_logs
        
        # Load index.json to get file mappings
        try:
            index_data = json.loads(index_file.read_text(encoding='utf-8'))
            
            judge_logs[run_name] = {
                "timestamp": run_name.replace("run_", ""),
                "logs": {}
            }
            
            for entry in index_data:
                if "judge_log" in entry.get("result_files", {}):
                    judge_log_path = run_dir / entry["result_files"]["judge_log"]
                    if judge_log_path.exists():
                        try:
                            log_data = json.loads(judge_log_path.read_text(encoding='utf-8'))
                            key = f"{entry['provider']}:{entry['model']}:{entry['image']}"
                            judge_logs[run_name]["logs"][key] = log_data
                        except Exception as e:
                            logger.warning(f"Failed to load judge log {judge_log_path}: {e}")
                            
        except Exception as e:
            logger.warning(f"Failed to load index from {index_file}: {e}")
                    
    except Exception as e:
        logger.error(f"Failed to load judge logs from {run_name}: {e}")
    
    return judge_logs


def encode_image_to_base64(image_path: Path) -> str:
    """Encode an image file to base64 string for display in Dash."""
    try:
        with open(image_path, "rb") as img_file:
            encoded = base64.b64encode(img_file.read()).decode()
        return encoded
    except Exception as e:
        logger.error(f"Failed to encode image {image_path}: {e}")
        return ""


def format_judge_reasoning(reasoning_text: str) -> html.Div:
    """
    Parse and format judge reasoning text into a more readable structure.
    
    Args:
        reasoning_text: Raw judge reasoning text
        
    Returns:
        Formatted HTML component with structured reasoning display
    """
    if not reasoning_text or reasoning_text == "No reasoning available":
        return html.Div("No reasoning available", className="text-muted fst-italic")
    
    # Define common evaluation categories and their display names
    categories = {
        'ACCURACY': '🎯 Accuracy',
        'COMPLETENESS': '📋 Completeness', 
        'FORMAT': '📐 Format & Structure',
        'READABILITY': '📖 Readability',
        'NUMBERS': '🔢 Numerical Values',
        'KEY_TERMS': '🔑 Key Terms & Identifiers',
        'QUALITY': '⭐ Overall Quality',
        'CONSISTENCY': '🔄 Consistency',
        'DETAIL': '🔍 Detail Level',
        'PRECISION': '⚡ Precision'
    }
    
    # First, try to split by categories if they're all in one paragraph
    # This handles cases like "ACCURACY: content. COMPLETENESS: content. FORMAT: content."
    if any(category in reasoning_text for category in categories.keys()):
        # Split by category indicators
        formatted_sections = []
        
        # Find all category positions
        category_positions = []
        for category in categories.keys():
            pos = reasoning_text.find(category + ':')
            if pos != -1:
                category_positions.append((pos, category))
        
        if category_positions:
            # Sort by position
            category_positions.sort(key=lambda x: x[0])
            
            # Process each category
            for i, (pos, category) in enumerate(category_positions):
                # Find the end of this category's content
                if i + 1 < len(category_positions):
                    end_pos = category_positions[i + 1][0]
                    content = reasoning_text[pos + len(category) + 1:end_pos].strip()
                else:
                    content = reasoning_text[pos + len(category) + 1:].strip()
                
                # Remove trailing periods and clean up
                content = content.rstrip('.' ' ').strip()
                
                if content:
                    formatted_sections.append(
                        html.Div([
                            html.H6(
                                categories[category], 
                                className="text-dark fw-bold mb-2",
                                style={"fontSize": "18px", "borderBottom": "2px solid #343a40", "paddingBottom": "8px", "color": "#212529"}
                            ),
                            html.P(
                                content,
                                className="mb-3",
                                style={"fontSize": "16px", "lineHeight": "1.5", "marginLeft": "15px", "color": "#212529", "fontWeight": "500"}
                            )
                        ], className="mb-3")
                    )
                else:
                    formatted_sections.append(
                        html.H6(
                            categories[category], 
                            className="text-dark fw-bold mb-2",
                            style={"fontSize": "18px", "borderBottom": "2px solid #343a40", "paddingBottom": "8px", "color": "#212529"}
                        )
                    )
            
            # Check if there's content before the first category
            first_category_pos = category_positions[0][0]
            if first_category_pos > 0:
                intro_text = reasoning_text[:first_category_pos].strip()
                if intro_text:
                    formatted_sections.insert(0, 
                        html.Div([
                            html.H6("💭 General Assessment", className="text-dark fw-bold mb-2", style={"fontSize": "18px", "color": "#212529"}),
                            html.P(intro_text, className="mb-3", style={"fontSize": "16px", "lineHeight": "1.5", "color": "#212529", "fontWeight": "500"})
                        ], className="mb-3")
                    )
            
            return html.Div(formatted_sections, style={"maxHeight": "400px", "overflow": "auto"})
    
    # Fallback to paragraph-based processing
    paragraphs = reasoning_text.split('\n')
    formatted_sections = []
    
    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue
            
        # Check if this paragraph contains category indicators
        category_found = None
        for category, display_name in categories.items():
            if category in paragraph:
                category_found = category
                break
        
        if category_found:
            # Extract the category content
            category_content = paragraph.split(category + ':', 1)
            if len(category_content) > 1:
                # Format as a category section with icon and styling
                formatted_sections.append(
                    html.Div([
                        html.H6(
                            categories[category_found], 
                            className="text-primary fw-bold mb-2",
                            style={"fontSize": "14px", "borderBottom": "1px solid #dee2e6", "paddingBottom": "5px"}
                        ),
                        html.P(
                            category_content[1].strip(),
                            className="mb-3",
                            style={"fontSize": "13px", "lineHeight": "1.4", "marginLeft": "10px"}
                        )
                    ], className="mb-3")
                )
            else:
                # If no content after category, just show the category header
                formatted_sections.append(
                    html.H6(
                        categories[category_found], 
                        className="text-primary fw-bold mb-2",
                        style={"fontSize": "14px", "borderBottom": "1px solid #dee2e6", "paddingBottom": "5px"}
                    )
                )
        else:
            # Regular paragraph - check if it contains evaluation-related content
            # Look for evaluation keywords to identify different types of content
            evaluation_keywords = {
                'accuracy': '🎯 Accuracy Assessment',
                'completeness': '📋 Completeness Assessment', 
                'format': '📐 Format Assessment',
                'readability': '📖 Readability Assessment',
                'quality': '⭐ Quality Assessment',
                'structure': '🏗️ Structure Assessment',
                'content': '📄 Content Assessment',
                'extraction': '🔍 Extraction Assessment'
            }
            
            # Check if this paragraph contains evaluation keywords
            category_found = None
            for keyword, display_name in evaluation_keywords.items():
                if keyword.lower() in paragraph.lower():
                    category_found = display_name
                    break
            
            if category_found:
                # Format as an evaluation section
                formatted_sections.append(
                    html.Div([
                        html.H6(
                            category_found, 
                            className="text-dark fw-bold mb-2",
                            style={"fontSize": "18px", "borderBottom": "2px solid #343a40", "paddingBottom": "8px", "color": "#212529"}
                        ),
                        html.P(
                            paragraph,
                            className="mb-3",
                            style={"fontSize": "16px", "lineHeight": "1.5", "marginLeft": "15px", "color": "#212529", "fontWeight": "500"}
                        )
                    ], className="mb-3")
                )
            elif (paragraph.startswith('The extracted text') or paragraph.startswith('Overall') or 
                  paragraph.startswith('In summary') or paragraph.startswith('In conclusion')):
                # Likely a general comment - format as such
                formatted_sections.append(
                    html.Div([
                        html.H6("💭 General Assessment", className="text-dark fw-bold mb-2", style={"fontSize": "18px", "color": "#212529"}),
                        html.P(paragraph, className="mb-3", style={"fontSize": "16px", "lineHeight": "1.5", "color": "#212529", "fontWeight": "500"})
                    ], className="mb-3")
                )
            else:
                # Regular content paragraph
                formatted_sections.append(
                    html.P(paragraph, className="mb-2", style={"fontSize": "16px", "lineHeight": "1.5", "color": "#212529", "fontWeight": "500"})
                )
    
    # If no categories were found and no special formatting applied, 
    # try to intelligently split long paragraphs
    if not formatted_sections:
        # If it's a very long paragraph, try to split it intelligently
        if len(reasoning_text) > 200 and '.' in reasoning_text:
            # Split by sentences and look for evaluation-related content
            sentences = [s.strip() for s in reasoning_text.split('.') if s.strip()]
            intelligent_sections = []
            
            # Define evaluation categories with multiple keywords for each
            evaluation_categories = {
                '🎯 Accuracy Assessment': ['accuracy', 'correctly', 'perfectly preserved', 'accurately captured'],
                '📋 Completeness Assessment': ['completeness', 'capturing all', 'all essential', 'maintains all', 'all critical'],
                '📐 Format Assessment': ['format', 'formatting', 'layout', 'main difference', 'tabular layout', 'markdown table'],
                '📖 Readability Assessment': ['readability', 'readable', 'coherent', 'easy to read'],
                '⭐ Overall Quality': ['excellent', 'high quality', 'demonstrates excellent'],
                '🔑 Key Terms Assessment': ['key terms', 'technical specifications', 'product names'],
                '🔢 Numerical Assessment': ['numerical', 'sequence', '1 2 3 4 5', 'numbers'],
                '🎧 Headset Assessment': ['headset', 'apple vision pro', 'meta quest', 'htc vive'],
                '🔗 Integration Assessment': ['integration', 'mac integration'],
                '📦 Availability Assessment': ['availability', 'amazon germany', 'eu retailers']
            }
            
            current_section = []
            current_category = None
            
            for sentence in sentences:
                # Check if this sentence matches any evaluation category
                category_found = None
                
                for display_name, keywords in evaluation_categories.items():
                    if any(keyword.lower() in sentence.lower() for keyword in keywords):
                        category_found = display_name
                        break
                
                if category_found:
                    # If we have a previous section, add it
                    if current_section and current_category:
                        intelligent_sections.append(
                            html.Div([
                                html.H6(
                                    current_category, 
                                    className="text-dark fw-bold mb-2",
                                    style={"fontSize": "18px", "borderBottom": "2px solid #343a40", "paddingBottom": "8px", "color": "#212529"}
                                ),
                                html.P(
                                    '. '.join(current_section),
                                    className="mb-3",
                                    style={"fontSize": "16px", "lineHeight": "1.5", "marginLeft": "15px", "color": "#212529", "fontWeight": "500"}
                                )
                            ], className="mb-3")
                        )
                    
                    # Start new section
                    current_section = [sentence]
                    current_category = category_found
                else:
                    # Add to current section
                    if current_category:
                        current_section.append(sentence)
                    else:
                        # First sentence without category - treat as general assessment
                        if not intelligent_sections:
                            intelligent_sections.append(
                                html.Div([
                                    html.H6("💭 General Assessment", className="text-dark fw-bold mb-2", style={"fontSize": "18px", "color": "#212529"}),
                                    html.P(sentence, className="mb-3", style={"fontSize": "16px", "lineHeight": "1.5", "color": "#212529", "fontWeight": "500"})
                                ], className="mb-3")
                            )
                        else:
                            # Add to existing general assessment
                            intelligent_sections[0].children[1].children = sentence
            
            # Add the last section if it exists
            if current_section and current_category:
                intelligent_sections.append(
                    html.Div([
                                                        html.H6(
                                    current_category, 
                                    className="text-dark fw-bold mb-2",
                                    style={"fontSize": "18px", "borderBottom": "2px solid #343a40", "paddingBottom": "8px", "color": "#212529"}
                                ),
                                html.P(
                                    '. '.join(current_section),
                                    className="mb-3",
                                    style={"fontSize": "16px", "lineHeight": "1.5", "marginLeft": "15px", "color": "#212529", "fontWeight": "500"}
                                )
                    ], className="mb-3")
                )
            
            if intelligent_sections:
                return html.Div(intelligent_sections, style={"maxHeight": "400px", "overflow": "auto"})
        
        # Fallback to simple paragraph
        return html.P(reasoning_text, style={"fontSize": "16px", "lineHeight": "1.5", "color": "#212529", "fontWeight": "500"})
    
    return html.Div(formatted_sections, style={"maxHeight": "400px", "overflow": "auto"})


def register_tab_callbacks(app, benchmark_data: DashboardData):
    @app.callback(
        Output("tab-content", "children"),
        [Input("results-tabs", "active_tab"),
         Input("progress-interval", "n_intervals"),
         Input("run-benchmark-btn", "n_clicks")],
        prevent_initial_call=True
    )
    def update_tab_content(active_tab, n_intervals, n_clicks):
        """Update tab content based on selected tab."""
        # Only log when tab actually changes or benchmark is clicked, not on every interval
        if callback_context.triggered and callback_context.triggered[0]["prop_id"] != "progress-interval.n_intervals":
            logger.debug(f"Tab callback triggered - active_tab: {active_tab}, n_intervals: {n_intervals}, n_clicks: {n_clicks}")
        
        # Check if we have current session data, if not, try to load historical data
        has_current_data = bool(benchmark_data.benchmark_results)
        historical_data = None
        
        if not has_current_data and active_tab in ["summary", "confusion", "samples"]:
            # Only log this once per session, not on every interval
            if not hasattr(update_tab_content, '_logged_no_data'):
                logger.info("💾 No current session data, attempting to load historical data...")
                update_tab_content._logged_no_data = True
            
            # Try to load from most recent run for Results Details tabs
            available_runs = get_available_runs(limit=1)
            if available_runs:
                recent_run = available_runs[0]["value"]
                if not hasattr(update_tab_content, '_logged_loading') or update_tab_content._logged_loading != recent_run:
                    logger.info(f"📂 Loading historical data from: {recent_run}")
                    update_tab_content._logged_loading = recent_run
                
                historical_data = load_historical_benchmark_data(recent_run)
                if historical_data and not hasattr(update_tab_content, '_logged_loaded'):
                    logger.info(f"✅ Loaded {len(historical_data)} historical results")
                    update_tab_content._logged_loaded = True
                elif not historical_data and not hasattr(update_tab_content, '_logged_failed'):
                    logger.warning("⚠️ Failed to load historical data")
                    update_tab_content._logged_failed = True
            else:
                if not hasattr(update_tab_content, '_logged_no_runs'):
                    logger.info("📭 No historical runs available")
                    update_tab_content._logged_no_runs = True
        
        # If no current data and no historical data for Results Details tabs, show message
        if not has_current_data and not historical_data and active_tab in ["summary", "confusion", "samples"]:
            return html.Div([
                html.H5("📊 No Results Available", className="text-muted mb-3"),
                html.P("No current session results and no historical data found.", className="text-muted"),
                html.P("Run a benchmark to generate new results.", className="text-muted")
            ], className="text-center p-5")
        
        if active_tab == "summary":
            # Create summary table
            summary_data = []
            
            # Use current data if available, otherwise use historical data
            data_source = benchmark_data.benchmark_results if has_current_data else historical_data
            data_label = "Current Session" if has_current_data else f"Historical ({recent_run if not has_current_data and historical_data else 'Recent Run'})"
            
            logger.info(f"📋 Building summary table from {data_label} with {len(data_source) if data_source else 0} results")
            
            if data_source:
                for result in data_source[-10:]:  # Show last 10
                    if has_current_data:
                        # Current session data structure
                        summary_data.append({
                            "Model": result.model_name,
                            "Image": Path(result.image_name).name,
                            "Composite Score": f"{result.metrics.composite_score:.1f}",
                            "F1 Score": f"{result.metrics.f1_score:.3f}",
                            "Judge Score": f"{result.metrics.llm_judge_score:.1f}",
                            "Time (s)": f"{result.total_time:.2f}"
                        })
                    else:
                        # Historical data structure
                        summary_data.append({
                            "Model": result["model_name"],
                            "Image": Path(result["image_name"]).name,
                            "Composite Score": f"{result['composite_score']:.1f}",
                            "F1 Score": f"{result['f1_score']:.3f}",
                            "Judge Score": f"{result['llm_judge_score']:.1f}",
                            "Time (s)": f"{result['total_time']:.2f}"
                        })
            
            df = pd.DataFrame(summary_data)
            
            return dash_table.DataTable(
                data=df.to_dict('records'),
                columns=[{"name": i, "id": i} for i in df.columns],
                style_cell={'textAlign': 'left'},
                style_data_conditional=[
                    {
                        'if': {'row_index': 'odd'},
                        'backgroundColor': 'rgb(248, 248, 248)'
                    }
                ],
                style_header={
                    'backgroundColor': 'rgb(230, 230, 230)',
                    'fontWeight': 'bold'
                }
            )
        
        elif active_tab == "confusion":
            return html.Div("Confusion matrix visualization - TODO in live demo", 
                           className="text-center text-muted p-5")
        
        elif active_tab == "samples":
            # Show sample comparisons
            data_source = benchmark_data.benchmark_results if has_current_data else historical_data
            
            if data_source:
                latest = data_source[-1]
                
                if has_current_data:
                    # Current session data structure
                    ground_truth = latest.ground_truth
                    extracted_text = latest.extraction_result.extracted_text
                    model_name = latest.model_name
                else:
                    # Historical data structure
                    ground_truth = latest["ground_truth"]
                    extracted_text = latest["extracted_text"]
                    model_name = latest["model_name"]
                
                data_label = "Current Session" if has_current_data else f"Historical ({recent_run if not has_current_data and historical_data else 'Recent Run'})"
                
                return html.Div([
                    html.H5(f"Sample Comparison - {data_label}"),
                    html.H6("Ground Truth"),
                    html.Pre(
                        ground_truth[:500] + "..." if len(ground_truth) > 500 else ground_truth,
                        style={"backgroundColor": "#f8f9fa", "padding": "10px"}
                    ),
                    html.H6(f"Extracted ({model_name})"),
                    html.Pre(
                        extracted_text[:500] + "..." if len(extracted_text) > 500 else extracted_text,
                        style={"backgroundColor": "#f8f9fa", "padding": "10px"}
                    )
                ])
            return html.Div("No samples available")
        
        elif active_tab == "judge":
            # Show LLM judge analysis for all results
            content_elements = []
            
            # Get available runs for dropdown
            available_runs = get_available_runs(limit=20)
            
            # Initialize judge_logs to avoid UnboundLocalError
            judge_logs = {}
            
            # Add run selector dropdown
            if available_runs:
                content_elements.extend([
                    html.H2("Judge Analysis", className="mb-4", style={"fontSize": "28px", "color": "#212529", "fontWeight": "bold"}),
                    html.P("Select a benchmark run to view detailed judge evaluations", className="text-dark mb-3", style={"fontSize": "18px", "color": "#212529", "fontWeight": "500"}),
                    
                    dbc.Row([
                        dbc.Col([
                            html.Label("Select Benchmark Run:", className="form-label fw-bold", style={"fontSize": "18px", "color": "#212529", "fontWeight": "bold"}),
                            dcc.Dropdown(
                                id="judge-run-selector",
                                options=available_runs,
                                value=available_runs[0]["value"] if len(available_runs) > 0 else None,
                                placeholder="Select a run to view judge analysis...",
                                className="mb-3"
                            )
                        ], width=8),
                        dbc.Col([
                            html.Div(id="run-info-display", className="mt-4")
                        ], width=4)
                    ], className="mb-4"),
                    
                    html.Hr(),
                    html.Div(id="judge-analysis-content")
                ])
                
                # Auto-load content for the first run
                if available_runs:
                    first_run = available_runs[0]["value"]
                    auto_judge_logs = load_judge_logs_from_specific_run(first_run)
                    
                    if auto_judge_logs and first_run in auto_judge_logs:
                        # Generate the same content as the dropdown callback would
                        auto_content = generate_judge_content(auto_judge_logs[first_run], first_run)
                        content_elements.append(auto_content)
                        return html.Div(content_elements)
            else:
                # Fallback: Load detailed judge logs from recent runs (backward compatibility)
                judge_logs = load_judge_logs_from_runs(limit=5)
                
                if judge_logs:
                    content_elements.append(html.H2("Detailed Judge Analysis from Recent Runs", className="mb-4", style={"fontSize": "28px", "color": "#212529", "fontWeight": "bold"}))
                    content_elements.append(html.P("Comprehensive evaluation results showing side-by-side comparisons with detailed judge reasoning", className="text-dark mb-4", style={"fontSize": "18px", "color": "#212529", "fontWeight": "500"}))
                    
                    # Organize by run (most recent first)
                    for run_key in sorted(judge_logs.keys(), reverse=True):
                        run_data = judge_logs[run_key]
                        
                        if not run_data["logs"]:
                            continue
                        
                        # Run header
                        content_elements.append(html.H3(f"Run: {run_data['timestamp']}", className="mt-5 mb-3 text-primary", style={"fontSize": "24px", "color": "#0d6efd", "fontWeight": "bold"}))
                        
                        # Group by model within this run
                        model_groups = {}
                        for log_key, log_data in run_data["logs"].items():
                            provider_model = f"{log_data['metadata']['provider']}:{log_data['metadata']['model']}"
                            if provider_model not in model_groups:
                                model_groups[provider_model] = []
                            model_groups[provider_model].append((log_key, log_data))
                        
                        for model_key, logs in model_groups.items():
                            # Model subheader
                            content_elements.append(html.H4(f"Model: {model_key}", className="mt-4 mb-3 text-secondary", style={"fontSize": "22px", "color": "#6c757d", "fontWeight": "bold"}))
                            
                            for log_key, log_data in logs:
                                # Extract data from log
                                metadata = log_data.get("metadata", {})
                                inputs = log_data.get("inputs", {})
                                judge_eval = log_data.get("judge_evaluation", {})
                                comparison = log_data.get("comparison_analysis", {})
                                
                                # Create comprehensive result card
                                result_card = html.Div([
                                    # Header with image name and metadata
                                    html.Div([
                                    html.H6(f"Image: {metadata.get('image', 'Unknown')}", className="mb-2 text-dark"),
                                    html.Small(f"Processed: {metadata.get('timestamp', 'Unknown')[:19]} | Processing Time: {metadata.get('processing_time', 0):.2f}s", className="text-muted")
                                    ], className="mb-3"),
                                    
                                    # Side-by-side input comparison
                                    html.H6("Input Comparison", className="text-info mb-2"),
                                dbc.Row([
                                    dbc.Col([
                                        html.H6("Ground Truth", className="text-primary"),
                                        html.Small(f"Length: {comparison.get('ground_truth_length', 0)} characters", className="text-muted d-block mb-2"),
                                                                            html.Pre(
                                        inputs.get("ground_truth", "No ground truth available"),
                                        style={"backgroundColor": "#f8f9fa", "padding": "12px", "maxHeight": "400px", "overflow": "auto", "fontSize": "12px", "border": "1px solid #dee2e6"}
                                    )
                                    ], width=6),
                                    dbc.Col([
                                        html.H6("Extracted Text", className="text-success"),
                                        html.Small(f"Length: {comparison.get('extracted_text_length', 0)} characters", className="text-muted d-block mb-2"),
                                                                            html.Pre(
                                        inputs.get("extracted_text", "No extracted text available"),
                                        style={"backgroundColor": "#f8f9fa", "padding": "12px", "maxHeight": "400px", "overflow": "auto", "fontSize": "12px", "border": "1px solid #dee2e6"}
                                    )
                                    ], width=6)
                                ], className="mb-4"),
                                
                                # Judge evaluation section
                                html.H6("Judge Evaluation", className="text-warning mb-2"),
                                html.Div([
                                    dbc.Row([
                                        dbc.Col([
                                            html.P(f"Judge Model: {metadata.get('judge_model', 'Unknown')}", className="mb-2"),
                                            html.P([
                                                html.Strong("Overall Score: "),
                                                html.Span(f"{judge_eval.get('overall_score', 0):.1f}/100", 
                                                         className="badge bg-warning text-dark fs-6" if judge_eval.get('overall_score', 0) >= 70 
                                                         else "badge bg-danger text-white fs-6" if judge_eval.get('overall_score', 0) < 50
                                                         else "badge bg-secondary text-white fs-6")
                                            ], className="mb-2"),
                                        ], width=12),
                                    ]),
                                    html.H6("Judge Reasoning:", className="mt-3 mb-2"),
                                    format_judge_reasoning(judge_eval.get("reasoning", "No reasoning available")),
                                    # Suggestions if available
                                    html.Div([
                                        html.H6("Suggestions:", className="mt-3 mb-2"),
                                        html.Ul([
                                            html.Li(suggestion) 
                                            for suggestion in judge_eval.get("suggestions", [])
                                        ]) if judge_eval.get("suggestions") else html.P("No suggestions provided", className="text-muted")
                                    ]) if judge_eval.get("suggestions") else html.Div()
                                ], style={"backgroundColor": "#f8f9fa", "padding": "15px", "borderRadius": "5px"}),
                                
                            ], className="border rounded p-3 mb-4", style={"backgroundColor": "white", "boxShadow": "0 2px 4px rgba(0,0,0,0.1)"})
                            
                            content_elements.append(result_card)
            
            # Fallback to benchmark data if no judge logs available
            if benchmark_data.benchmark_results and not judge_logs:
                content_elements.append(html.H2("LLM Judge Analysis", className="mb-4", style={"fontSize": "28px", "color": "#212529", "fontWeight": "bold"}))
                content_elements.append(html.P("Showing results from current session (detailed logs will appear after running new benchmarks)", className="text-dark mb-4", style={"fontSize": "18px", "color": "#212529", "fontWeight": "500"}))
                
                # Group results by model for better organization
                model_results = {}
                for result in benchmark_data.benchmark_results:
                    model_key = f"{result.provider}:{result.model_name}"
                    if model_key not in model_results:
                        model_results[model_key] = []
                    model_results[model_key].append(result)
                
                for model_key, results in model_results.items():
                    # Model header
                    content_elements.append(html.H3(f"Model: {model_key}", className="mt-4 mb-3", style={"fontSize": "24px", "color": "#212529", "fontWeight": "bold"}))
                    
                    # Results for this model (simplified view)
                    for result in results:
                        result_card = html.Div([
                            html.H6(f"Image: {Path(result.image_name).name}", className="mb-2"),
                            dbc.Row([
                                dbc.Col([
                                    html.H6("Ground Truth", className="text-primary"),
                                    html.Pre(
                                        result.ground_truth,
                                        style={"backgroundColor": "#f8f9fa", "padding": "10px", "maxHeight": "400px", "overflow": "auto"}
                                    )
                                ], width=6),
                                dbc.Col([
                                    html.H6("Extracted Text", className="text-success"),
                                    html.Pre(
                                        result.extraction_result.extracted_text,
                                        style={"backgroundColor": "#f8f9fa", "padding": "10px", "maxHeight": "400px", "overflow": "auto"}
                                    )
                                ], width=6)
                            ], className="mb-3"),
                            html.H6("Judge Evaluation", className="text-warning"),
                            html.Div([
                                html.P(f"Judge Model: {settings.evaluation.judge_model}"),
                                html.P(f"Overall Score: {result.metrics.llm_judge_score:.1f}/100"),
                                html.H6("Reasoning:"),
                                format_judge_reasoning(
                                    result.metrics.judge_reasoning[:1000] + "..." if len(result.metrics.judge_reasoning) > 1000 else result.metrics.judge_reasoning
                                )
                            ], style={"backgroundColor": "#f8f9fa", "padding": "15px", "borderRadius": "5px"})
                        ], className="border rounded p-3 mb-3", style={"backgroundColor": "white"})
                        
                        content_elements.append(result_card)
            
            if not content_elements:
                return html.Div([
                    html.H2("Judge Analysis", className="mb-4", style={"fontSize": "28px", "color": "#212529", "fontWeight": "bold"}),
                    html.Div([
                        html.P("No judge analysis available.", className="text-dark", style={"fontSize": "18px", "color": "#212529", "fontWeight": "500"}),
                        html.P("Run a benchmark with judge evaluation enabled to see detailed analysis here.", className="text-dark", style={"fontSize": "18px", "color": "#212529", "fontWeight": "500"}),
                    ], className="text-center p-5")
                ])
            
            return html.Div(content_elements)
        
        elif active_tab == "experiments":
            # Experiment Analysis Tab
            if not benchmark_data.benchmark_results:
                return html.Div("No benchmark results available for experiment analysis.")
            
            # Group results by experiment tags, but provide better differentiation
            experiment_data = {}
            for result in benchmark_data.benchmark_results:
                tags = result.experiment_tags or ["baseline"]
                base_tag = tags[0] if tags else "baseline"
                
                # Create more meaningful experiment grouping
                if len(set(r.experiment_tags[0] if r.experiment_tags else "baseline" for r in benchmark_data.benchmark_results)) == 1:
                    # All experiments have same base tags, differentiate by image+model
                    experiment_key = f"{base_tag}_{result.image_name}_{result.model_name}"
                else:
                    # Different experiment tags, use tags as key
                    experiment_key = "_".join(tags)
                
                if experiment_key not in experiment_data:
                    experiment_data[experiment_key] = []
                experiment_data[experiment_key].append(result)
            
            # Create experiment summary table with more details
            rows = []
            for experiment_key, results in experiment_data.items():
                avg_score = sum(r.metrics.composite_score for r in results) / len(results)
                avg_time = sum(r.total_time for r in results) / len(results)
                count = len(results)
                
                # Clean up the experiment key for display
                if "_" in experiment_key:
                    parts = experiment_key.split("_")
                    if len(parts) >= 3:
                        # Format: baseline_image_model
                        display_name = f"{parts[0].title()} - {Path(parts[1]).stem} ({parts[2]})"
                    else:
                        display_name = experiment_key.replace("_", " - ")
                else:
                    display_name = experiment_key.title()
                
                # Get experiment details
                first_result = results[0]
                experiment_type = "Baseline" if "baseline" in (first_result.experiment_tags or ["baseline"]) else "Experimental"
                ocr_enabled = any("ocr_preprocessing" in (r.experiment_tags or []) for r in results)
                two_pass_enabled = any("two_pass_refinement" in (r.experiment_tags or []) for r in results)
                
                # Create experiment features list
                features = []
                if ocr_enabled:
                    features.append("OCR Preprocessing")
                if two_pass_enabled:
                    features.append("Two-Pass Refinement")
                if not features:
                    features.append("Standard Extraction")
                
                features_text = ", ".join(features)
                
                rows.append(html.Tr([
                    html.Td(display_name, className="fw-bold"),
                    html.Td(f"{count}"),
                    html.Td(f"{avg_score:.1f}"),
                    html.Td(f"{avg_time:.2f}s"),
                    html.Td(features_text, className="text-info"),
                    html.Td(experiment_type, className="text-secondary")
                ]))
            
            return html.Div([
                html.H4("🧪 Experiment Analysis"),
                html.P("Performance comparison across different experiment configurations and image/model combinations", className="text-muted mb-4"),
                
                # Add explanation about experiment types
                html.Div([
                    html.H6("Understanding Experiment Types:", className="fw-bold mb-2"),
                    html.Ul([
                        html.Li("Baseline: Standard LLM text extraction without preprocessing"),
                        html.Li("OCR Preprocessing: Uses OCR to extract text first, then LLM refinement"),
                        html.Li("Two-Pass Refinement: LLM extraction followed by refinement pass")
                    ], className="text-muted mb-3")
                ], className="alert alert-info"),
                
                html.Table([
                    html.Thead([
                        html.Tr([
                            html.Th("Experiment Configuration"),
                            html.Th("Count"),
                            html.Th("Avg Score"),
                            html.Th("Avg Time"),
                            html.Th("Features"),
                            html.Th("Type")
                        ])
                    ]),
                    html.Tbody(rows)
                ], className="table table-striped table-hover")
            ])
        
        elif active_tab == "processed_images":
            # Processed Images Tab
            if not benchmark_data.benchmark_results:
                return html.Div("No benchmark results available for processed images.")
            
            # Find OCR processed images from debug output
            debug_dir = Path("debug_output")
            if not debug_dir.exists():
                return html.Div("No debug output directory found. Run OCR experiments to see processed images.")
            
            # Get all OCR run folders and sort by creation time (newest first)
            ocr_runs = [d for d in debug_dir.iterdir() if d.is_dir() and d.name.startswith("ocr_run_")]
            if not ocr_runs:
                return html.Div("No OCR run folders found. Run OCR experiments to see processed images.")
            
            # Sort by creation time and get the most recent
            ocr_runs.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            latest_run = ocr_runs[0]
            
            # Get images from the latest run
            image_files = list(latest_run.glob("*.png"))
            if not image_files:
                return html.Div(f"No images found in latest OCR run: {latest_run.name}")
            
            # Group images by type (original vs processed)
            original_images = [f for f in image_files if "original" in f.name]
            processed_images = [f for f in image_files if "processed" in f.name]
            
            # Create image display
            image_rows = []
            
            # Show run information
            run_timestamp = latest_run.stat().st_mtime
            run_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(run_timestamp))
            
                        # Show original images
            if original_images:
                image_rows.append(html.H5("Original Images", className="mt-3"))
                for img_file in original_images:
                    try:
                        encoded_img = encode_image_to_base64(img_file)
                        if encoded_img:
                            image_rows.append(html.Div([
                                html.H6(f"Original: {img_file.name}"),
                                html.Img(src=f"data:image/png;base64,{encoded_img}", 
                                style={"maxWidth": "100%", "height": "auto"}, className="mb-3")
                            ]))
                    except Exception as e:
                        logger.error(f"Failed to display image {img_file}: {e}")
                        image_rows.append(html.Div([
                            html.H6(f"Original: {img_file.name}"),
                            html.P(f"Failed to load image: {e}", className="text-danger")
                        ]))
            
            # Show processed images
            if processed_images:
                image_rows.append(html.H5("OCR Processed Images", className="mt-3"))
                for img_file in processed_images:
                    try:
                        encoded_img = encode_image_to_base64(img_file)
                        if encoded_img:
                            image_rows.append(html.Div([
                                html.H6(f"Processed: {img_file.name}"),
                                html.Img(src=f"data:image/png;base64,{encoded_img}",
                                style={"maxWidth": "100%", "height": "auto"}, className="mb-3")
                            ]))
                    except Exception as e:
                        logger.error(f"Failed to display image {img_file}: {e}")
                        image_rows.append(html.Div([
                            html.H6(f"Processed: {img_file.name}"),
                            html.P(f"Failed to load image: {e}", className="text-danger")
                        ]))
            
            # Show additional run information
            info_rows = []
            if len(ocr_runs) > 1:
                info_rows.append(html.P(f"📁 Found {len(ocr_runs)} OCR runs total"))
                for run in ocr_runs[1:4]:  # Show up to 3 previous runs
                    run_time_prev = time.strftime("%H:%M:%S", time.localtime(run.stat().st_mtime))
                    info_rows.append(html.Small(f"Previous run: {run.name} ({run_time_prev})", className="text-muted"))
            
            return html.Div([
                html.H4("OCR Processed Images"),
                html.P(f"🕒 Latest run: {latest_run.name} at {run_time}"),
                html.Small(f"📂 Run folder: {latest_run.absolute()}", className="text-muted"),
                html.Hr(),
                *image_rows,
                html.Hr(),
                *info_rows
            ])
        
        return html.Div("Select a tab to view results")

    # Callback for judge run selector dropdown  
    @app.callback(
        [Output("judge-analysis-content", "children"),
         Output("run-info-display", "children")],
        [Input("judge-run-selector", "value")],
        prevent_initial_call=True,
        suppress_callback_exceptions=True
    )
    def update_judge_analysis_from_dropdown(selected_run):
        """Update judge analysis content based on selected run."""
        if not selected_run:
            return html.Div("Please select a run to view analysis"), html.Div()
        
        try:
            # Load judge logs from the specific run
            judge_logs = load_judge_logs_from_specific_run(selected_run)
            
            if not judge_logs or selected_run not in judge_logs:
                return html.Div("No judge analysis found for this run"), html.Div()
            
            run_data = judge_logs[selected_run]
            
            # Create run info display
            run_info = html.Div([
                html.H6("Run Information", className="text-primary"),
                html.P(f"Timestamp: {run_data['timestamp']}", className="mb-1"),
                html.P(f"Evaluations: {len(run_data['logs'])}", className="mb-1")
            ], className="border rounded p-2")
            
            # Generate content using shared function
            judge_content = generate_judge_content(run_data, selected_run)
            
            return judge_content, run_info
            
        except Exception as e:
            logger.error(f"Error in judge dropdown callback: {str(e)}")
            return html.Div(f"Error loading judge analysis: {str(e)}"), html.Div()
    
    # Callback for expanding image viewer (simplified approach)
    @app.callback(
        [Output({"type": "image-collapse", "index": ALL, "image_name": ALL}, "is_open"),
         Output({"type": "image-display", "index": ALL, "image_name": ALL}, "children")],
        [Input({"type": "view-image-btn", "index": ALL, "image_name": ALL}, "n_clicks")],
        [State({"type": "image-collapse", "index": ALL, "image_name": ALL}, "is_open")],
        prevent_initial_call=True,
        suppress_callback_exceptions=True
    )
    def toggle_image_display(n_clicks_list, is_open_list):
        """
        Handles toggling the display of an image within a result card.
        Uses the image_name from the component ID to find the correct image file.
        """
        try:
            ctx = dash.callback_context
            if not ctx.triggered or not ctx.triggered_id:
                logger.debug("🖼️ Image callback triggered with no context.")
                # On initial load, multiple components can trigger this, so we need to return the correct length lists
                num_outputs = len(ctx.outputs_list[0])
                return [False] * num_outputs, [html.Div()] * num_outputs

            triggered_id = ctx.triggered_id
            logger.debug(f"🖼️ Image callback triggered by: {triggered_id}")

            if not isinstance(triggered_id, dict) or "image_name" not in triggered_id:
                logger.warning(f"⚠️ Callback triggered by something unexpected: {triggered_id}")
                return dash.no_update, dash.no_update

            image_name = triggered_id["image_name"]
            
            # Find the index of the button that was clicked
            all_input_ids = [item['id'] for item in ctx.inputs_list[0]]
            try:
                clicked_index = all_input_ids.index(triggered_id)
            except ValueError:
                logger.error(f"❌ Could not find triggered ID {triggered_id} in inputs: {all_input_ids}")
                return dash.no_update, dash.no_update

            # Initialize output lists
            new_is_open = list(is_open_list) if is_open_list else [False] * len(n_clicks_list)
            image_contents = [html.Div()] * len(n_clicks_list)
            
            # Ensure lists are the correct size to prevent index errors
            while len(new_is_open) < len(n_clicks_list):
                new_is_open.append(False)
            while len(image_contents) < len(n_clicks_list):
                image_contents.append(html.Div())

            # Toggle the state of the clicked collapse
            current_state = new_is_open[clicked_index]
            new_state = not current_state
            new_is_open[clicked_index] = new_state
            logger.info(f"🔄 Toggling collapse for '{image_name}' (index {clicked_index}): {current_state} -> {new_state}")

            if new_state:  # If we are opening the collapse, load the image
                image_path = Path("data/images") / image_name
                logger.info(f"🔍 Looking for image: {image_path}")

                if image_path.exists():
                    encoded_img = encode_image_to_base64(image_path)
                    if encoded_img:
                        image_contents[clicked_index] = html.Div([
                            html.H6(f"📸 Original Image: {image_name}", className="mb-3"),
                            html.Img(
                                src=f"data:image/jpeg;base64,{encoded_img}",
                                style={"maxWidth": "100%", "height": "auto", "border": "2px solid #dee2e6", "borderRadius": "5px"},
                                className="img-fluid"
                            )
                        ])
                        logger.info(f"✅ Image loaded successfully: {image_name}")
                    else:
                        image_contents[clicked_index] = html.P("Failed to encode image.", className="text-danger")
                        logger.error(f"❌ Failed to encode image: {image_name}")
                else:
                    image_contents[clicked_index] = html.Div([
                        html.P(f"⚠️ Image not found: {image_name}", className="text-muted"),
                        html.P("The original image may have been moved or deleted.", className="text-muted")
                    ])
                    logger.warning(f"⚠️ Image not found: {image_path}")
            
            return new_is_open, image_contents

        except Exception as e:
            logger.error(f"❌ Error in toggle_image_display: {e}", exc_info=True)
            # On error, return lists of the correct size to avoid another Dash error
            num_outputs = len(dash.callback_context.outputs_list[0])
            return [False] * num_outputs, [html.Div(f"Error: {e}")] * num_outputs
    
    # Callback for Group Results By buttons
    @app.callback(
        [Output("group-by-model-btn", "color"),
         Output("group-by-image-btn", "color"),
         Output("judge-results-accordion", "children")],
        [Input("group-by-model-btn", "n_clicks"),
         Input("group-by-image-btn", "n_clicks")],
        [State("judge-run-selector", "value")],
        prevent_initial_call=True,
        suppress_callback_exceptions=True
    )
    def handle_group_by_buttons(model_clicks, image_clicks, selected_run):
        """Handle grouping buttons for judge results."""
        try:
            logger.debug(f"Group by button callback: model_clicks={model_clicks}, image_clicks={image_clicks}")
            
            ctx = dash.callback_context
            if not ctx.triggered:
                return dash.no_update, dash.no_update, dash.no_update
            
            button_id = ctx.triggered[0]["prop_id"].split(".")[0]
            logger.info(f"🔄 Group by button clicked: {button_id}")
            
            # Load the current run data
            if not selected_run:
                return dash.no_update, dash.no_update, dash.no_update
                
            judge_logs = load_judge_logs_from_specific_run(selected_run)
            if not judge_logs or selected_run not in judge_logs:
                return dash.no_update, dash.no_update, dash.no_update
                
            run_data = judge_logs[selected_run]
            
            # Determine grouping mode
            group_by_model = button_id == "group-by-model-btn"
            
            # Set button colors
            model_color = "primary" if group_by_model else "outline-primary"
            image_color = "outline-primary" if group_by_model else "primary"
            
            # Group the data
            if group_by_model:
                logger.info("📊 Grouping results by model")
                accordion_items = create_model_grouped_accordion(run_data, selected_run)
            else:
                logger.info("🖼️ Grouping results by image")
                accordion_items = create_image_grouped_accordion(run_data, selected_run)
            
            return model_color, image_color, accordion_items
            
        except Exception as e:
            logger.error(f"❌ Error in group by buttons: {str(e)}")
            return dash.no_update, dash.no_update, dash.no_update
