"""
Calculator Callbacks for LLM Optimizer Dashboard

This module handles all the interactive functionality for the business impact calculator,
including process management, calculations, and template handling.
"""

import json
import logging
from typing import Dict, List, Any
from dash import Input, Output, State, callback_context, no_update, html, dcc
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from pathlib import Path

from ...utils.business_calculator import (
    BusinessCalculator, BusinessProcess, EmployeeProfile, 
    BusinessImpact, DocumentAnalyzer
)
from ...utils.reading_speed_calculator import ReadingSpeedCalculator
from ...utils.console_logger import log_error, log_info, log_warning

logger = logging.getLogger(__name__)


def register_calculator_callbacks(app, benchmark_data):
    """Register all calculator-related callbacks."""
    
    # Initialize reading speed calculator
    reading_calculator = ReadingSpeedCalculator()
    
    @app.callback(
        Output("process-list-container", "children"),
        Output("no-processes-message", "children"),
        Input("add-process-btn", "n_clicks"),
        Input("template-invoice-btn", "n_clicks"),
        Input("template-receipt-btn", "n_clicks"),
        Input("template-contract-btn", "n_clicks"),
        Input("template-form-btn", "n_clicks"),
        Input({"type": "remove-process-btn", "index": "ALL"}, "n_clicks"),
        State("process-name-input", "value"),
        State("documents-per-week-input", "value"),
        State("manual-time-input", "value"),
        State("automated-time-input", "value"),
        State("complexity-dropdown", "value"),
        prevent_initial_call=True
    )
    def manage_processes(
        add_clicks, invoice_clicks, receipt_clicks, contract_clicks, form_clicks,
        remove_clicks, process_name, docs_per_week, manual_time, automated_time, complexity
    ):
        """Manage adding and removing processes, and applying templates."""
        ctx = callback_context
        if not ctx.triggered:
            return no_update, no_update
        
        trigger_id = ctx.triggered[0]["prop_id"].split(".")[0]
        
        # Initialize processes list if not exists
        try:
            if not benchmark_data.calculator_processes:
                benchmark_data.calculator_processes = []
                log_info("Initialized calculator processes list", {
                    "benchmark_data_type": type(benchmark_data).__name__,
                    "available_attrs": [attr for attr in dir(benchmark_data) if not attr.startswith('_')]
                })
        except Exception as e:
            log_error("Failed to initialize calculator processes", e, {
                "benchmark_data_type": type(benchmark_data).__name__,
                "available_attrs": [attr for attr in dir(benchmark_data) if not attr.startswith('_')],
                "benchmark_data_dict": benchmark_data.dict() if hasattr(benchmark_data, 'dict') else "No dict method"
            })
            return [], "Error initializing calculator. Please refresh the page."
        
        # Handle remove process buttons
        if trigger_id.startswith('{"type":"remove-process-btn"'):
            log_info("Remove process button clicked", {"trigger_id": trigger_id})
            if remove_clicks and any(remove_clicks):
                # Find which button was clicked
                for i, clicks in enumerate(remove_clicks):
                    if clicks and benchmark_data.calculator_processes and i < len(benchmark_data.calculator_processes):
                        removed_process = benchmark_data.calculator_processes.pop(i)
                        log_info(f"Removed process: {removed_process.name}", {
                            "process_count": len(benchmark_data.calculator_processes)
                        })
                        break
        
        # Handle template buttons
        elif trigger_id in ["template-invoice-btn", "template-receipt-btn", "template-contract-btn", "template-form-btn"]:
            log_info(f"Template button clicked: {trigger_id}")
            template_data = get_template_data(trigger_id)
            if template_data:
                try:
                    process = BusinessProcess(
                        name=template_data["name"],
                        manual_time_seconds=template_data["manual_time"],
                        automated_time_seconds=template_data["automated_time"],
                        documents_per_week=template_data["documents_per_week"],
                        complexity_factor=BusinessCalculator.DOCUMENT_COMPLEXITY_FACTORS.get(
                            template_data["complexity"], 1.0
                        )
                    )
                    benchmark_data.calculator_processes.append(process)
                    log_info(f"Added template process: {template_data['name']}", {
                        "process_count": len(benchmark_data.calculator_processes),
                        "template_data": template_data
                    })
                except Exception as e:
                    log_error(f"Failed to create template process: {template_data['name']}", e, {
                        "template_data": template_data
                    })
            else:
                log_warning(f"No template data found for: {trigger_id}")
        
        # Handle manual process addition
        elif trigger_id == "add-process-btn" and all([process_name, docs_per_week, manual_time, automated_time]):
            log_info("Manual process addition triggered", {
                "process_name": process_name,
                "docs_per_week": docs_per_week,
                "manual_time": manual_time,
                "automated_time": automated_time,
                "complexity": complexity
            })
            try:
                process = BusinessProcess(
                    name=process_name,
                    manual_time_seconds=float(manual_time),
                    automated_time_seconds=float(automated_time),
                    documents_per_week=int(docs_per_week),
                    complexity_factor=BusinessCalculator.DOCUMENT_COMPLEXITY_FACTORS.get(complexity, 1.0)
                )
                benchmark_data.calculator_processes.append(process)
                log_info(f"Added manual process: {process_name}", {
                    "process_count": len(benchmark_data.calculator_processes),
                    "process_data": {
                        "name": process_name,
                        "docs_per_week": docs_per_week,
                        "manual_time": manual_time,
                        "automated_time": automated_time
                    }
                })
            except Exception as e:
                log_error(f"Failed to create manual process: {process_name}", e, {
                    "input_data": {
                        "process_name": process_name,
                        "docs_per_week": docs_per_week,
                        "manual_time": manual_time,
                        "automated_time": automated_time,
                        "complexity": complexity
                    }
                })
        elif trigger_id == "add-process-btn":
            log_warning("Add process button clicked but missing required fields", {
                "process_name": process_name,
                "docs_per_week": docs_per_week,
                "manual_time": manual_time,
                "automated_time": automated_time,
                "complexity": complexity
            })
        
        # Return updated process list and no-processes message
        process_list = create_process_list(benchmark_data.calculator_processes)
        no_processes_msg = "No business processes added yet. Use the form above or quick templates to get started." if not benchmark_data.calculator_processes else ""
        return process_list, no_processes_msg
    
    @app.callback(
        Output("calculator-results", "children"),
        Output("calculator-results", "style"),
        Input("calculate-impact-btn", "n_clicks"),
        State("annual-salary-input", "value"),
        State("overhead-percentage-input", "value"),
        prevent_initial_call=True
    )
    def calculate_business_impact(salary_clicks, annual_salary, overhead_percentage):
        """Calculate and display business impact results."""
        if not salary_clicks:
            return no_update, no_update
        
        if not benchmark_data.calculator_processes:
            return create_error_message("No processes configured"), {"display": "block"}
        
        try:
            # Create calculator and set data
            calculator = BusinessCalculator()
            
            # Set employee profile
            employee_profile = EmployeeProfile(
                annual_salary=float(annual_salary),
                overhead_percentage=float(overhead_percentage) / 100
            )
            calculator.set_employee_profile(employee_profile)
            
            # Add all processes
            for process in benchmark_data.calculator_processes:
                calculator.add_business_process(process)
            
            # Calculate impact
            impact = calculator.calculate_impact()
            process_breakdown = calculator.get_process_breakdown()
            benchmarks = calculator.get_industry_benchmarks()
            
            # Create results layout
            results_layout = create_results_layout(impact, process_breakdown, benchmarks)
            
            return results_layout, {"display": "block"}
            
        except Exception as e:
            logger.error(f"Error calculating business impact: {e}")
            return create_error_message(f"Calculation error: {str(e)}"), {"display": "block"}
    
    @app.callback(
        Output("reading-speed-analysis", "children"),
        Output("reading-speed-analysis", "style"),
        Input("analyze-reading-speed-btn", "n_clicks"),
        State("parallelization-dropdown", "value"),
        prevent_initial_call=True
    )
    def analyze_reading_speed(n_clicks, parallelization_level):
        """Analyze reading speed differences between humans and LLMs."""
        if not n_clicks:
            return no_update, no_update
        
        # Default to high parallelization if not specified
        if not parallelization_level:
            parallelization_level = "high"
        
        try:
            # Check if we have benchmark data
            if not hasattr(benchmark_data, 'benchmark_results') or not benchmark_data.benchmark_results:
                return create_error_message("No benchmark data available. Please run a benchmark or load previous results first."), {"display": "block"}
            
            # Log benchmark data structure for debugging
            logger.info(f"Benchmark data has {len(benchmark_data.benchmark_results)} results")
            logger.info(f"First result keys: {list(benchmark_data.benchmark_results[0].__dict__.keys()) if hasattr(benchmark_data.benchmark_results[0], '__dict__') else 'No __dict__'}")
            
            # Log the first few results in detail
            for i in range(min(3, len(benchmark_data.benchmark_results))):
                result = benchmark_data.benchmark_results[i]
                logger.info(f"Result {i} details:")
                logger.info(f"  Type: {type(result)}")
                logger.info(f"  Dir: {[attr for attr in dir(result) if not attr.startswith('_')]}")
                if hasattr(result, '__dict__'):
                    logger.info(f"  __dict__: {result.__dict__}")
                else:
                    logger.info(f"  No __dict__ attribute")
            
            # Convert benchmark data to dictionary format for analysis
            benchmark_dict = {
                "benchmark_results": []
            }
            
            for i, result in enumerate(benchmark_data.benchmark_results):
                # Extract image name - try different possible attributes
                image_name = None
                if hasattr(result, 'image_name'):
                    image_name = result.image_name
                elif hasattr(result, 'image'):
                    image_name = result.image
                elif hasattr(result, 'image_path'):
                    image_name = result.image_path
                elif hasattr(result, '__dict__') and 'image_name' in result.__dict__:
                    image_name = result.__dict__['image_name']
                elif hasattr(result, '__dict__') and 'image' in result.__dict__:
                    image_name = result.__dict__['image']
                elif hasattr(result, '__dict__') and 'image_path' in result.__dict__:
                    image_name = result.__dict__['image_path']
                
                # Extract model name
                model_name = None
                if hasattr(result, 'model_name'):
                    model_name = result.model_name
                elif hasattr(result, 'model'):
                    model_name = result.model
                elif hasattr(result, '__dict__') and 'model_name' in result.__dict__:
                    model_name = result.__dict__['model_name']
                elif hasattr(result, '__dict__') and 'model' in result.__dict__:
                    model_name = result.__dict__['model']
                
                # Extract provider
                provider = None
                if hasattr(result, 'provider'):
                    provider = result.provider
                elif hasattr(result, '__dict__') and 'provider' in result.__dict__:
                    provider = result.__dict__['provider']
                
                # Extract processing time - try different field names
                processing_time = 0
                if hasattr(result, 'total_time'):
                    processing_time = result.total_time
                elif hasattr(result, 'total_time_sec'):
                    processing_time = result.total_time_sec
                elif hasattr(result, 'processing_time'):
                    processing_time = result.processing_time
                elif hasattr(result, '__dict__') and 'total_time' in result.__dict__:
                    processing_time = result.__dict__['total_time']
                elif hasattr(result, '__dict__') and 'total_time_sec' in result.__dict__:
                    processing_time = result.__dict__['total_time_sec']
                elif hasattr(result, '__dict__') and 'processing_time' in result.__dict__:
                    processing_time = result.__dict__['processing_time']
                
                if image_name:
                    benchmark_dict["benchmark_results"].append({
                        "image": image_name,
                        "model_name": model_name or "Unknown",
                        "provider": provider or "Unknown",
                        "processing_time": processing_time
                    })
                    logger.info(f"Result {i}: image={image_name}, model={model_name}, provider={provider}, time={processing_time}")
                else:
                    logger.warning(f"Result {i}: Could not extract image name from {type(result)}")
                    logger.warning(f"Available attributes: {[attr for attr in dir(result) if not attr.startswith('_')]}")
                    if hasattr(result, '__dict__'):
                        logger.warning(f"__dict__ keys: {list(result.__dict__.keys())}")
            
            if not benchmark_dict["benchmark_results"]:
                return create_error_message("No valid benchmark results found. Please check the data structure."), {"display": "block"}
            
            logger.info(f"Converted {len(benchmark_dict['benchmark_results'])} benchmark results for analysis")
            
            # Analyze reading speed with specified parallelization
            analysis_results = reading_calculator.analyze_benchmark_results(
                benchmark_dict,
                ground_truth_dir=Path("data/ground_truth"),
                parallelization_level=parallelization_level
            )
            
            if not analysis_results:
                return create_error_message("No ground truth data found for analysis. Please ensure ground truth files exist."), {"display": "block"}
            
            # Generate summary statistics
            summary_stats = reading_calculator.generate_summary_statistics(analysis_results)
            
            # Create reading speed analysis layout
            analysis_layout = create_reading_speed_layout(analysis_results, summary_stats, parallelization_level)
            
            return analysis_layout, {"display": "block"}
            
        except Exception as e:
            logger.error(f"Error analyzing reading speed: {e}")
            return create_error_message(f"Analysis error: {str(e)}"), {"display": "block"}
    
    @app.callback(
        Output("weekly-hours-saved", "children"),
        Output("weekly-cost-saved", "children"),
        Output("annual-cost-saved", "children"),
        Output("roi-percentage", "children"),
        Input("calculator-results", "children"),
        prevent_initial_call=True
    )
    def update_summary_metrics(results_children):
        """Update the summary metric cards."""
        if not results_children:
            return no_update, no_update, no_update, no_update
        
        # Extract values from the results (this is a simplified approach)
        # In a real implementation, you might want to use a Store component to pass data
        return no_update, no_update, no_update, no_update
    
    @app.callback(
        Output("process-breakdown-table", "children"),
        Input("calculator-results", "children"),
        prevent_initial_call=True
    )
    def update_process_breakdown(results_children):
        """Update the process breakdown table."""
        if not results_children:
            return no_update
        
        return no_update
    
    @app.callback(
        Output("impact-chart", "figure"),
        Input("calculator-results", "children"),
        prevent_initial_call=True
    )
    def update_impact_chart(results_children):
        """Update the impact visualization chart."""
        if not results_children:
            return no_update
        
        return no_update
    
    @app.callback(
        Output("industry-benchmarks", "children"),
        Input("calculator-results", "children"),
        prevent_initial_call=True
    )
    def update_industry_benchmarks(results_children):
        """Update the industry benchmarks table."""
        if not results_children:
            return no_update
        
        return no_update


def get_template_data(template_id: str) -> Dict[str, Any]:
    """Get template data for quick setup buttons."""
    templates = {
        "template-invoice-btn": {
            "name": "Invoice Processing",
            "manual_time": 200,
            "automated_time": 15,
            "documents_per_week": 50,
            "complexity": "financial_data"
        },
        "template-receipt-btn": {
            "name": "Receipt Processing",
            "manual_time": 60,
            "automated_time": 10,
            "documents_per_week": 100,
            "complexity": "simple_text"
        },
        "template-contract-btn": {
            "name": "Contract Review",
            "manual_time": 300,
            "automated_time": 20,
            "documents_per_week": 20,
            "complexity": "legal_documents"
        },
        "template-form-btn": {
            "name": "Form Processing",
            "manual_time": 90,
            "automated_time": 12,
            "documents_per_week": 75,
            "complexity": "forms_and_tables"
        }
    }
    
    return templates.get(template_id, {})


def create_process_list(processes: List[BusinessProcess]) -> List[dbc.Card]:
    """Create the process list display."""
    if not processes:
        return []
    
    process_cards = []
    for i, process in enumerate(processes):
        process_data = {
            "name": process.name,
            "documents_per_week": process.documents_per_week,
            "manual_time": int(process.manual_time_seconds),
            "automated_time": int(process.automated_time_seconds)
        }
        process_cards.append(create_process_item(process_data, i))
    
    return process_cards


def create_process_item(process_data: dict, index: int) -> dbc.Card:
    """Create a process item card for the process list."""
    return dbc.Card([
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    html.H6(process_data["name"], className="mb-1"),
                    html.Small(f"{process_data['documents_per_week']} docs/week • "
                             f"{process_data['manual_time']}s → {process_data['automated_time']}s", 
                             className="text-muted")
                ], md=8),
                dbc.Col([
                    dbc.Button(
                        "🗑️",
                        id={"type": "remove-process-btn", "index": index},
                        color="danger",
                        size="sm"
                    )
                ], md=4, className="text-end")
            ])
        ])
    ], className="mb-2")


def create_results_layout(impact: BusinessImpact, process_breakdown: List[Dict], benchmarks: Dict) -> dbc.Card:
    """Create the results display layout."""
    from ..layouts.calculator_layout import create_results_layout as create_base_results
    
    # Create base results layout
    base_layout = create_base_results()
    
    # Update the summary metrics
    base_layout.children[0].children[0].children[0].children[0].children[0].children = f"{impact.weekly_time_saved_hours:.1f}h"
    base_layout.children[0].children[1].children[0].children[0].children[0].children = f"€{impact.weekly_cost_saved:.0f}"
    base_layout.children[0].children[2].children[0].children[0].children[0].children = f"€{impact.annual_cost_saved:.0f}"
    base_layout.children[0].children[3].children[0].children[0].children[0].children = f"{impact.roi_percentage:.0f}%"
    
    # Create process breakdown table
    breakdown_table = create_breakdown_table(process_breakdown)
    base_layout.children[1].children[0].children[1] = breakdown_table
    
    # Create impact chart
    impact_chart = create_impact_chart(process_breakdown)
    base_layout.children[1].children[1].children[1] = impact_chart
    
    # Create industry benchmarks
    benchmarks_table = create_benchmarks_table(benchmarks)
    base_layout.children[2].children[0].children[1] = benchmarks_table
    
    return base_layout


def create_breakdown_table(process_breakdown: List[Dict]) -> dbc.Table:
    """Create the process breakdown table."""
    if not process_breakdown:
        return html.P("No processes to display", className="text-muted")
    
    headers = [
        "Process", "Hours/Week", "Cost/Week", "Cost/Month", "Cost/Year", "Docs/Week"
    ]
    
    rows = []
    for process in process_breakdown:
        rows.append(html.Tr([
            html.Td(process["process_name"], className="fw-bold"),
            html.Td(f"{process['weekly_hours_saved']:.1f}h", className="text-center"),
            html.Td(f"€{process['weekly_cost_saved']:.0f}", className="text-center"),
            html.Td(f"€{process['monthly_cost_saved']:.0f}", className="text-center"),
            html.Td(f"€{process['annual_cost_saved']:.0f}", className="text-center"),
            html.Td(process["documents_per_week"], className="text-center")
        ]))
    
    return dbc.Table([
        html.Thead([
            html.Tr([html.Th(header, className="text-center") for header in headers])
        ]),
        html.Tbody(rows)
    ], striped=True, bordered=True, hover=True, className="text-center")


def create_impact_chart(process_breakdown: List[Dict]) -> go.Figure:
    """Create the impact visualization chart."""
    if not process_breakdown:
        return go.Figure().add_annotation(
            text="No data to display",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
    
    # Create subplot with bar chart and pie chart
    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=("Weekly Hours Saved by Process", "Cost Savings Distribution"),
        specs=[[{"type": "bar"}, {"type": "pie"}]]
    )
    
    # Bar chart data
    process_names = [p["process_name"] for p in process_breakdown]
    hours_saved = [p["weekly_hours_saved"] for p in process_breakdown]
    
    fig.add_trace(
        go.Bar(x=process_names, y=hours_saved, name="Hours Saved", marker_color="lightblue"),
        row=1, col=1
    )
    
    # Pie chart data
    weekly_costs = [p["weekly_cost_saved"] for p in process_breakdown]
    
    fig.add_trace(
        go.Pie(labels=process_names, values=weekly_costs, name="Cost Savings"),
        row=1, col=2
    )
    
    fig.update_layout(
        height=300,
        showlegend=False,
        margin=dict(l=20, r=20, t=40, b=20)
    )
    
    return fig


def create_benchmarks_table(benchmarks: Dict) -> dbc.Table:
    """Create the industry benchmarks table."""
    from ..layouts.calculator_layout import create_industry_benchmarks_table
    return create_industry_benchmarks_table(benchmarks)


def create_reading_speed_layout(analysis_results: List[Dict], summary_stats: Dict, parallelization_level: str) -> dbc.Card:
    """Create the reading speed analysis layout with visualizations."""
    
    # Summary metrics cards with larger fonts
    summary_cards = dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H2(f"{summary_stats.get('total_images', 0)}", className="text-primary mb-0 fw-bold"),
                    html.Small("Images Analyzed", className="text-muted fs-5")
                ])
            ], className="text-center shadow-sm")
        ], md=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H2(f"{summary_stats.get('overall_speedup', 0):.1f}x", className="text-success mb-0 fw-bold"),
                    html.Small("Overall Speedup", className="text-muted fs-5")
                ])
            ], className="text-center shadow-sm")
        ], md=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H2(f"{summary_stats.get('total_time_saved_minutes', 0):.1f}m", className="text-info mb-0 fw-bold"),
                    html.Small("Total Time Saved", className="text-muted fs-5")
                ])
            ], className="text-center shadow-sm")
        ], md=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H2(f"{summary_stats.get('avg_time_saved_minutes', 0):.1f}m", className="text-warning mb-0 fw-bold"),
                    html.Small("Avg Time Saved/Image", className="text-muted fs-5")
                ])
            ], className="text-center shadow-sm")
        ], md=3)
    ], className="mb-4")
    
    # Model aggregation analysis
    model_stats = {}
    for result in analysis_results:
        model_key = f"{result['model']} ({result['provider']})"
        if model_key not in model_stats:
            model_stats[model_key] = {
                'count': 0,
                'total_time_saved': 0,
                'avg_efficiency': 0,
                'total_human_time': 0,
                'total_llm_time': 0
            }
        
        model_stats[model_key]['count'] += 1
        model_stats[model_key]['total_time_saved'] += result['efficiency_metrics']['human_time_saved_seconds']
        model_stats[model_key]['total_human_time'] += result['reading_analysis']['human_time_seconds']
        model_stats[model_key]['total_llm_time'] += result['processing_time_seconds']
    
    # Calculate averages
    for model in model_stats.values():
        model['avg_time_saved_minutes'] = model['total_time_saved'] / 60 / model['count']
        model['avg_efficiency'] = model['total_human_time'] / model['total_llm_time'] if model['total_llm_time'] > 0 else 0
    
    # Create model aggregation table
    model_table_rows = []
    for model_name, stats in model_stats.items():
        model_table_rows.append(html.Tr([
            html.Td(model_name, className="fw-bold fs-6"),
            html.Td(f"{stats['count']}", className="text-center fs-6"),
            html.Td(f"{stats['avg_time_saved_minutes']:.1f}m", className="text-center text-info fs-6"),
            html.Td(f"{stats['avg_efficiency']:.1f}x", className="text-center text-success fs-6"),
            html.Td(f"{stats['total_human_time']/60:.1f}m", className="text-center text-danger fs-6"),
            html.Td(f"{stats['total_llm_time']:.1f}s", className="text-center text-success fs-6")
        ]))
    
    model_aggregation_table = dbc.Table([
        html.Thead([
            html.Tr([
                html.Th("Model (Provider)", className="text-center fs-5 fw-bold"),
                html.Th("Images", className="text-center fs-5 fw-bold"),
                html.Th("Avg Time Saved", className="text-center fs-5 fw-bold"),
                html.Th("Avg Efficiency", className="text-center fs-5 fw-bold"),
                html.Th("Total Human Time", className="text-center fs-5 fw-bold"),
                html.Th("Total LLM Time", className="text-center fs-5 fw-bold")
            ])
        ]),
        html.Tbody(model_table_rows)
    ], striped=True, bordered=True, hover=True, className="text-center mb-4")
    
    # Create visualizations
    # 1. Time comparison bar chart
    time_comparison_fig = go.Figure()
    
    images = [r['image_name'] for r in analysis_results]
    human_times = [r['reading_analysis']['human_time_seconds']/60 for r in analysis_results]  # Convert to minutes
    llm_times = [r['processing_time_seconds']/60 for r in analysis_results]  # Convert to minutes
    
    time_comparison_fig.add_trace(go.Bar(
        name='Human Time (min)',
        x=images,
        y=human_times,
        marker_color='#dc3545',
        opacity=0.8
    ))
    
    time_comparison_fig.add_trace(go.Bar(
        name='LLM Time (min)',
        x=images,
        y=llm_times,
        marker_color='#28a745',
        opacity=0.8
    ))
    
    time_comparison_fig.update_layout(
        title=f"Human vs LLM Processing Time Comparison (Parallelization: {parallelization_level.upper()})",
        xaxis_title="Images",
        yaxis_title="Time (minutes)",
        barmode='group',
        height=500,
        font=dict(size=14),
        showlegend=True,
        legend=dict(font=dict(size=16))
    )
    
    # 2. Efficiency scatter plot
    efficiency_fig = go.Figure()
    
    efficiency_fig.add_trace(go.Scatter(
        x=[r['reading_analysis']['words'] for r in analysis_results],
        y=[r['efficiency_metrics']['speedup_vs_theoretical'] for r in analysis_results],
        mode='markers',
        marker=dict(
            size=12,
            color=[r['efficiency_metrics']['human_time_saved_seconds'] for r in analysis_results],
            colorscale='Viridis',
            showscale=True,
            colorbar=dict(title="Time Saved (s)")
        ),
        text=[r['image_name'] for r in analysis_results],
        hovertemplate="<b>%{text}</b><br>" +
                     "Words: %{x}<br>" +
                     "Efficiency: %{y:.1f}x<br>" +
                     "<extra></extra>"
    ))
    
    efficiency_fig.update_layout(
        title="Efficiency vs Content Size",
        xaxis_title="Number of Words",
        yaxis_title="Efficiency (speedup factor)",
        height=400,
        font=dict(size=14),
        showlegend=False
    )
    
    # 3. Model performance comparison
    model_names = list(model_stats.keys())
    model_efficiencies = [stats['avg_efficiency'] for stats in model_stats.values()]
    model_time_savings = [stats['avg_time_saved_minutes'] for stats in model_stats.values()]
    
    model_performance_fig = go.Figure()
    
    model_performance_fig.add_trace(go.Bar(
        x=model_names,
        y=model_efficiencies,
        name='Average Efficiency',
        marker_color='#17a2b8',
        opacity=0.8
    ))
    
    model_performance_fig.update_layout(
        title="Model Performance Comparison",
        xaxis_title="Models",
        yaxis_title="Average Efficiency (speedup factor)",
        height=400,
        font=dict(size=14),
        showlegend=False
    )
    
    # Detailed analysis table with improved styling
    table_rows = []
    for result in analysis_results:
        reading = result["reading_analysis"]
        efficiency = result["efficiency_metrics"]
        
        table_rows.append(html.Tr([
            html.Td(result["image_name"], className="fw-bold fs-6"),
            html.Td(f"{result['model']} ({result['provider']})", className="text-muted fs-6"),
            html.Td(f"{reading['words']} words", className="text-center fs-6"),
            html.Td(f"{reading['human_time_seconds']:.1f}s", className="text-center text-danger fs-6"),
            html.Td(f"{result['processing_time_seconds']:.1f}s", className="text-center text-success fs-6"),
            html.Td(f"{efficiency['human_time_saved_seconds']:.1f}s", className="text-center text-info fs-6"),
            html.Td(f"{reading['parallelization_factor']:.1f}x", className="text-center text-warning fs-6"),
            html.Td(f"{efficiency['speedup_vs_theoretical']:.1f}x", className="text-center fs-6")
        ]))
    
    analysis_table = dbc.Table([
        html.Thead([
            html.Tr([
                html.Th("Image", className="text-center fs-5 fw-bold"),
                html.Th("Model", className="text-center fs-5 fw-bold"),
                html.Th("Content", className="text-center fs-5 fw-bold"),
                html.Th("Human Time", className="text-center fs-5 fw-bold"),
                html.Th("LLM Time", className="text-center fs-5 fw-bold"),
                html.Th("Time Saved", className="text-center fs-5 fw-bold"),
                html.Th("Parallelization", className="text-center fs-5 fw-bold"),
                html.Th("Efficiency", className="text-center fs-5 fw-bold")
            ])
        ]),
        html.Tbody(table_rows)
    ], striped=True, bordered=True, hover=True, className="text-center mb-4")
    
    # Assumptions section
    assumptions_section = dbc.Card([
        dbc.CardHeader([
            html.H4("📋 Analysis Assumptions", className="mb-0 text-secondary fw-bold")
        ], className="bg-light"),
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    html.H6("👤 Human Workflow Factors:", className="fw-bold text-primary"),
                    html.Ul([
                        html.Li("Reading Speed: 250 words per minute (average adult)"),
                        html.Li("Full Workflow: 8x reading time (includes extraction, typing, verification)"),
                        html.Li("Document Complexity: 1.0x to 1.6x based on content type"),
                        html.Li("Sequential Processing: One document at a time")
                    ], className="fs-6")
                ], md=6),
                dbc.Col([
                    html.H6("🤖 LLM Processing Factors:", className="fw-bold text-success"),
                    html.Ul([
                        html.Li("Baseline Speed: 15x faster than human reading"),
                        html.Li(f"Parallelization: {parallelization_level.upper()} ({ReadingSpeedCalculator.PARALLELIZATION_FACTORS.get(parallelization_level, 5.0)}x)"),
                        html.Li("Total Speedup: {:.1f}x".format(15 * ReadingSpeedCalculator.PARALLELIZATION_FACTORS.get(parallelization_level, 5.0))),
                        html.Li("Concurrent Processing: Multiple documents simultaneously")
                    ], className="fs-6")
                ], md=6)
            ])
        ])
    ], className="mb-4 shadow")
    
    # Create the complete layout
    layout = dbc.Card([
        dbc.CardHeader([
            html.H3("📚 Reading Speed Analysis Results", className="mb-0 text-primary fw-bold"),
            html.Small(f"Human vs LLM Reading Speed Comparison (Parallelization: {parallelization_level.upper()})", className="text-muted fs-5")
        ], className="bg-light"),
        dbc.CardBody([
            summary_cards,
            
            # Model aggregation section
            html.H4("📊 Model Performance Summary", className="mb-3 text-primary fw-bold"),
            model_aggregation_table,
            
            # Visualizations section
            html.H4("📈 Performance Visualizations", className="mb-3 text-primary fw-bold"),
            dbc.Row([
                dbc.Col([
                    dcc.Graph(figure=time_comparison_fig, config={'displayModeBar': False})
                ], md=12, className="mb-4")
            ]),
            dbc.Row([
                dbc.Col([
                    dcc.Graph(figure=efficiency_fig, config={'displayModeBar': False})
                ], md=6),
                dbc.Col([
                    dcc.Graph(figure=model_performance_fig, config={'displayModeBar': False})
                ], md=6)
            ], className="mb-4"),
            
            # Detailed analysis section
            html.H4("🔍 Detailed Analysis by Image", className="mb-3 text-primary fw-bold"),
            analysis_table,
            
            # Key insights
            dbc.Alert([
                html.H5("💡 Key Insights", className="alert-heading fw-bold"),
                html.P([
                    html.Strong("Overall Performance: "),
                    f"LLMs are approximately {summary_stats.get('overall_speedup', 0):.1f}x faster than human processing when accounting for full workflow and {parallelization_level} parallelization. ",
                    f"On average, each image saves {summary_stats.get('avg_time_saved_minutes', 0):.1f} minutes of human processing time."
                ], className="mb-2"),
                html.P([
                    html.Strong("Parallelization Impact: "),
                    f"With {parallelization_level} parallelization ({ReadingSpeedCalculator.PARALLELIZATION_FACTORS.get(parallelization_level, 5.0)}x), LLMs can process multiple documents simultaneously, ",
                    "while humans are limited to sequential processing."
                ], className="mb-0")
            ], color="info", className="mb-4"),
            
            # Assumptions section
            assumptions_section
        ])
    ])
    
    return layout


def create_error_message(error_text: str) -> dbc.Alert:
    """Create an error message alert."""
    return dbc.Alert([
        html.H5("❌ Error", className="alert-heading"),
        html.P(error_text),
        html.Hr(),
        html.P("Please check your inputs and try again.", className="mb-0")
    ], color="danger")
