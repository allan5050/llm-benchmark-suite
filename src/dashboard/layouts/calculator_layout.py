"""
Calculator Layout Component for LLM Optimizer Dashboard

This module provides the layout for the business impact calculator,
allowing users to input business process parameters and see ROI calculations.
"""

from dash import dcc, html
import dash_bootstrap_components as dbc


def create_calculator_layout() -> dbc.Card:
    """Create the business calculator layout card."""
    return dbc.Card([
        dbc.CardBody([
            # Employee Profile Section
            dbc.Row([
                dbc.Col([
                    html.H5("👤 Employee Profile", className="mb-3"),
                    dbc.Row([
                        dbc.Col([
                            html.Label("Annual Salary (€)", className="fw-bold"),
                            dcc.Input(
                                id="annual-salary-input",
                                type="number",
                                value=50000,
                                min=20000,
                                max=200000,
                                step=5000,
                                className="form-control"
                            ),
                            html.Small("Base salary before benefits and taxes", className="text-muted")
                        ], md=6),
                        dbc.Col([
                            html.Label("Overhead %", className="fw-bold"),
                            dcc.Input(
                                id="overhead-percentage-input",
                                type="number",
                                value=30,
                                min=20,
                                max=50,
                                step=5,
                                className="form-control"
                            ),
                            html.Small("Benefits, taxes, office costs (default: 30%)", className="text-muted")
                        ], md=6)
                    ], className="mb-3")
                ])
            ], className="mb-4"),
            
            # Business Process Section
            dbc.Row([
                dbc.Col([
                    html.H5("📋 Business Process Configuration", className="mb-3"),
                    
                    # Process Input Form
                    dbc.Card([
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col([
                                    html.Label("Process Name", className="fw-bold"),
                                    dcc.Input(
                                        id="process-name-input",
                                        type="text",
                                        placeholder="e.g., Invoice Processing",
                                        className="form-control"
                                    )
                                ], md=6),
                                dbc.Col([
                                    html.Label("Documents per Week", className="fw-bold"),
                                    dcc.Input(
                                        id="documents-per-week-input",
                                        type="number",
                                        value=50,
                                        min=1,
                                        max=1000,
                                        className="form-control"
                                    )
                                ], md=6)
                            ], className="mb-3"),
                            
                            dbc.Row([
                                dbc.Col([
                                    html.Label("Manual Time (seconds)", className="fw-bold"),
                                    dcc.Input(
                                        id="manual-time-input",
                                        type="number",
                                        value=120,
                                        min=10,
                                        max=600,
                                        step=10,
                                        className="form-control"
                                    ),
                                    html.Small("Time per document when done manually", className="text-muted")
                                ], md=6),
                                dbc.Col([
                                    html.Label("Automated Time (seconds)", className="fw-bold"),
                                    dcc.Input(
                                        id="automated-time-input",
                                        type="number",
                                        value=15,
                                        min=1,
                                        max=300,
                                        step=1,
                                        className="form-control"
                                    ),
                                    html.Small("Time per document with LLM automation", className="text-muted")
                                ], md=6)
                            ], className="mb-3"),
                            
                            dbc.Row([
                                dbc.Col([
                                    html.Label("Document Complexity", className="fw-bold"),
                                    dcc.Dropdown(
                                        id="complexity-dropdown",
                                        options=[
                                            {"label": "Simple Text", "value": "simple_text"},
                                            {"label": "Financial Data", "value": "financial_data"},
                                            {"label": "Legal Documents", "value": "legal_documents"},
                                            {"label": "Technical Reports", "value": "technical_reports"},
                                            {"label": "Forms & Tables", "value": "forms_and_tables"},
                                            {"label": "Handwritten Text", "value": "handwritten_text"},
                                            {"label": "Mixed Content", "value": "mixed_content"}
                                        ],
                                        value="simple_text",
                                        className="form-control"
                                    ),
                                    html.Small("Complexity affects time calculations", className="text-muted")
                                ], md=12)
                            ], className="mb-3"),
                            
                            dbc.Button(
                                "➕ Add Process",
                                id="add-process-btn",
                                color="primary",
                                className="w-100"
                            )
                        ])
                    ], className="mb-3"),
                    
                    # Quick Templates
                    html.H6("🚀 Quick Templates", className="mb-2"),
                    dbc.Row([
                        dbc.Col([
                            dbc.Button(
                                "📄 Invoice Processing",
                                id="template-invoice-btn",
                                color="outline-primary",
                                size="sm",
                                className="w-100"
                            )
                        ], md=3),
                        dbc.Col([
                            dbc.Button(
                                "🧾 Receipt Processing",
                                id="template-receipt-btn",
                                color="outline-success",
                                size="sm",
                                className="w-100"
                            )
                        ], md=3),
                        dbc.Col([
                            dbc.Button(
                                "📋 Contract Review",
                                id="template-contract-btn",
                                color="outline-warning",
                                size="sm",
                                className="w-100"
                            )
                        ], md=3),
                        dbc.Col([
                            dbc.Button(
                                "📝 Form Processing",
                                id="template-form-btn",
                                color="outline-info",
                                size="sm",
                                className="w-100"
                            )
                        ], md=3)
                    ], className="mb-3"),
                    
                    # Process List
                    html.H6("📋 Configured Processes", className="mb-2"),
                    html.Div(id="process-list-container"),
                    html.Div(id="no-processes-message", className="text-muted text-center")
                ])
            ], className="mb-4"),
            
            # Reading Speed Analysis Section
            dbc.Card([
                dbc.CardHeader([
                    html.H3("📚 Reading Speed Analysis", className="mb-0 text-primary fw-bold"),
                    html.Small("Human vs LLM Reading Speed Comparison", className="text-muted fs-5")
                ], className="bg-light"),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            html.Label("Parallelization Level:", className="form-label fw-bold fs-5"),
                            dcc.Dropdown(
                                id="parallelization-dropdown",
                                options=[
                                    {"label": "Sequential (1x)", "value": "sequential"},
                                    {"label": "Moderate (3x)", "value": "moderate"},
                                    {"label": "High (5x)", "value": "high"},
                                    {"label": "Extreme (10x)", "value": "extreme"}
                                ],
                                value="high",
                                className="mb-3"
                            ),
                            dbc.Button(
                                "🚀 Analyze Reading Speed",
                                id="analyze-reading-speed-btn",
                                color="primary",
                                size="lg",
                                className="w-100 fw-bold fs-5"
                            )
                        ], md=4),
                        dbc.Col([
                            html.Div([
                                html.H5("💡 How it works:", className="text-info fw-bold"),
                                html.Ul([
                                    html.Li("Compares human vs LLM processing time for each image"),
                                    html.Li("Accounts for full human workflow (reading + extraction + typing + verification)"),
                                    html.Li("Includes parallelization benefits for LLMs"),
                                    html.Li("Uses ground truth text complexity analysis")
                                ], className="fs-6")
                            ])
                        ], md=8)
                    ], className="mb-4"),
                    dcc.Loading(
                        id="reading-speed-loading",
                        children=[
                            html.Div(id="reading-speed-analysis", style={"display": "none"})
                        ],
                        type="circle",
                        color="primary"
                    )
                ])
            ], className="mb-4 shadow"),
            
            # Calculate Button
            dbc.Row([
                dbc.Col([
                    dbc.Button(
                        "💰 Calculate Business Impact",
                        id="calculate-impact-btn",
                        color="primary",
                        size="lg",
                        className="w-100"
                    )
                ], md=6, className="mx-auto")
            ], className="mb-4"),
            
            # Results Section
            html.Div(id="calculator-results", style={"display": "none"})
        ])
    ], className="mb-4")


def create_results_layout() -> dbc.Card:
    """Create the results display layout."""
    return dbc.Card([
        dbc.CardHeader([
            html.H4("📈 Business Impact Results", className="mb-0"),
            html.Small("ROI and time savings analysis", className="text-muted")
        ]),
        
        dbc.CardBody([
            # Summary Metrics
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H3(id="weekly-hours-saved", className="text-primary mb-0"),
                            html.Small("Hours Saved/Week", className="text-muted")
                        ])
                    ], className="text-center border-primary")
                ], md=3),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H3(id="weekly-cost-saved", className="text-success mb-0"),
                            html.Small("Cost Saved/Week", className="text-muted")
                        ])
                    ], className="text-center border-success")
                ], md=3),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H3(id="annual-cost-saved", className="text-info mb-0"),
                            html.Small("Cost Saved/Year", className="text-muted")
                        ])
                    ], className="text-center border-info")
                ], md=3),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H3(id="roi-percentage", className="text-warning mb-0"),
                            html.Small("ROI %", className="text-muted")
                        ])
                    ], className="text-center border-warning")
                ], md=3)
            ], className="mb-4"),
            
            # Detailed Breakdown
            dbc.Row([
                dbc.Col([
                    html.H5("📋 Process Breakdown", className="mb-3"),
                    html.Div(id="process-breakdown-table")
                ], md=6),
                dbc.Col([
                    html.H5("📊 Impact Charts", className="mb-3"),
                    dcc.Graph(id="impact-chart", style={"height": "300px"})
                ], md=6)
            ], className="mb-4"),
            
            # Industry Benchmarks
            dbc.Row([
                dbc.Col([
                    html.H5("🏭 Industry Benchmarks", className="mb-3"),
                    html.Div(id="industry-benchmarks")
                ])
            ])
        ])
    ])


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


def create_industry_benchmarks_table(benchmarks: dict) -> dbc.Table:
    """Create industry benchmarks table."""
    rows = []
    for key, value in benchmarks.items():
        # Convert key to readable format
        readable_key = key.replace("_", " ").title()
        rows.append(html.Tr([
            html.Td(readable_key, className="fw-bold"),
            html.Td(value, className="text-end")
        ]))
    
    return dbc.Table([
        html.Thead([
            html.Tr([
                html.Th("Metric"),
                html.Th("Industry Average", className="text-end")
            ])
        ]),
        html.Tbody(rows)
    ], striped=True, bordered=True, hover=True)
