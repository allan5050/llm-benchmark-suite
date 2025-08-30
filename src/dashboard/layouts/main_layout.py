"""
Main layout for the LLM Optimizer dashboard.
"""

from dash import dcc, html
import dash_bootstrap_components as dbc
from .calculator_layout import create_calculator_layout

def create_layout():
    """Create the main dashboard layout."""
    return dbc.Container([
        dcc.Location(id="_pages_location", refresh=False),
        # Header
        dbc.Row([
            dbc.Col([
                html.H1("🔬 The Model Kitchen", className="text-center mb-2"),
                html.H4("Live LLM Performance Lab", className="text-center text-muted mb-4"),
                html.Hr()
            ])
        ]),
        
        # Control Panel
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("🎛️ Control Panel"),
                    dbc.CardBody([
                        # Run Mode Selection
                        dbc.Row([
                            dbc.Col([
                                html.Label("Choose Action:", className="fw-bold"),
                                dcc.RadioItems(
                                    id="run-mode-selector",
                                    options=[
                                        {"label": "🚀 Run New Benchmark", "value": "new"},
                                        {"label": "📂 Load Previous Run", "value": "previous"}
                                    ],
                                    value="new",
                                    inline=True,
                                    className="mb-3",
                                    inputStyle={"margin-right": "8px"},  # Space between radio and label
                                    labelStyle={"margin-right": "25px", "display": "inline-block"}  # Space between options
                                )
                            ], md=12)
                        ], className="mb-3"),
                        
                        # Previous Run Selection (only visible when mode is "previous")
                        html.Div(id="previous-run-container", children=[
                            dbc.Row([
                                dbc.Col([
                                    html.Label("Select Previous Run:", className="fw-bold mb-2"),
                                    dcc.Dropdown(
                                        id="previous-run-selector",
                                        options=[],  # Will be populated dynamically
                                        value=None,
                                        placeholder="Choose a previous benchmark run..."
                                    ),
                                ], md=8),
                                dbc.Col([
                                    html.Div(id="run-metadata-display")
                                ], md=4)
                            ], className="mb-4", align="start")
                        ], style={"display": "none"}),
                        
                        # New Benchmark Configuration (only visible when mode is "new")
                        html.Div(id="new-benchmark-container", children=[
                            # Model and Image Selection
                            dbc.Row([
                                dbc.Col([
                                    html.Label("Select Models to Compare:", className="fw-bold"),
                                    dcc.Dropdown(
                                        id="model-selector",
                                        options=[],  # Will be populated dynamically
                                        value=[],
                                        multi=True,
                                        placeholder="Choose models..."
                                    ),
                                ], md=6),
                                dbc.Col([
                                    html.Label("Select Images:", className="fw-bold"),
                                    dcc.Dropdown(
                                        id="image-selector",
                                        options=[],  # Will be populated dynamically
                                        value=[],
                                        multi=True,
                                        placeholder="Choose test images..."
                                    ),
                                ], md=6),
                            ], className="mb-4"),
                            
                            # Experiment Configuration (inside new benchmark container)
                            dbc.Row([
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardHeader([
                                            html.H5("🧪 Experiment Configuration", className="mb-0 d-inline"),
                                            html.Small("Configure experimental features and parameters", className="text-muted d-block"),
                                            dbc.Button(
                                                "▼ Expand",
                                                id="experiment-config-toggle-btn",
                                                color="link",
                                                className="float-end p-0",
                                                n_clicks=0
                                            )
                                        ]),
                                        dbc.Collapse([
                                            dbc.CardBody([
                                                dbc.Row([
                                                    dbc.Col([
                                                        dbc.Checkbox(
                                                            id="ocr-experiment-checkbox",
                                                            label="Enable OCR Preprocessing",
                                                            value=False,
                                                            className="me-2"
                                                        ),
                                                        html.Small(
                                                            "Test whether OCR preprocessing improves LLM performance",
                                                            className="text-muted d-block"
                                                        )
                                                    ], md=6),
                                                    dbc.Col([
                                                        dbc.Checkbox(
                                                            id="two-pass-experiment-checkbox",
                                                            label="Enable Two-Pass Refinement",
                                                            value=False,
                                                            className="me-2"
                                                        ),
                                                        html.Small(
                                                            "Test two-pass LLM refinement for better accuracy",
                                                            className="text-muted d-block"
                                                        )
                                                    ], md=6),
                                                ]),
                                                dbc.Row([
                                                    dbc.Col([
                                                        html.Label("Experiment Tags:", className="fw-bold"),
                                                        html.Small(
                                                            "Tags help organize and compare different experiment configurations (e.g., baseline vs OCR preprocessing)",
                                                            className="text-muted d-block mb-2"
                                                        ),
                                                        dcc.Dropdown(
                                                            id="experiment-tags-selector",
                                                            options=[
                                                                {"label": "Baseline", "value": "baseline"},
                                                                {"label": "OCR Preprocessing", "value": "ocr_preprocessing"},
                                                                {"label": "Two-Pass Refinement", "value": "two_pass_refinement"},
                                                                {"label": "Hybrid Approach", "value": "hybrid_approach"}
                                                            ],
                                                            value=["baseline"],
                                                            multi=True,
                                                            placeholder="Select experiment tags..."
                                                        )
                                                    ], md=12),
                                                ], className="mt-3")
                                            ])
                                        ], id="experiment-config-collapse", is_open=False)
                                    ], className="mb-3")
                                ])
                            ], className="mb-3"),
                        ], style={"display": "block"}),
                        
                        # Benchmark Controls
                        dbc.Row([
                            # Dynamic Action Button (Run or Load)
                            dbc.Col([
                                dbc.Button(
                                    "🚀 Run Benchmark",
                                    id="run-benchmark-btn",
                                    color="primary",
                                    size="lg",
                                    className="w-100"
                                ),
                                dbc.Button(
                                    "📂 Load Selected Run",
                                    id="load-previous-btn",
                                    color="secondary",
                                    size="lg",
                                    className="w-100",
                                    style={"display": "none"}
                                ),
                            ], md=6),
                            # Static Utility Buttons
                            dbc.Col([
                                dbc.Button(
                                    "📊 Refresh Visualizations",
                                    id="refresh-viz-btn",
                                    color="info",
                                    size="lg",
                                    className="w-100"
                                ),
                            ], md=6),

                        ], className="mb-3"),
                        
                        # Enhanced Progress Indicators
                        html.Div(id="progress-container", className="mt-3", style={"display": "none"}, children=[
                            dbc.Card([
                                dbc.CardBody([
                                    html.H6("🚀 Benchmark Progress", className="text-center mb-3"),
                                    
                                    # Progress Bar
                                    dbc.Progress(
                                        id="progress-bar",
                                        value=0,
                                        max=100,
                                        className="mb-3",
                                        style={"height": "25px"}
                                    ),
                                    
                                    # Progress Text
                                    html.Div(id="progress-text", className="text-center text-muted"),
                                    
                                    # Current Model Status
                                    html.Div(id="current-model-status", className="text-center mt-2"),
                                    
                                    # Completion Summary
                                    html.Div(id="completion-summary", className="text-center mt-3")
                                ])
                            ])
                        ]),
                        
                        # Model-by-Model Progress
                        html.Div(id="model-progress-container", className="mt-3"),
                        
                        # Status Messages
                        html.Div(id="status-messages", className="mt-3"),
                        
                        # Progress Interval (hidden)
                        dcc.Interval(id="progress-interval", interval=5000, disabled=True),
                        
                        # Benchmark Results Store
                        dcc.Store(id="benchmark-results-store"),
                        
                        # Completion Notification
                        dbc.Toast(
                            id="completion-toast",
                            header="🎉 Benchmark Complete!",
                            is_open=False,
                            dismissable=True,
                            duration=5000,
                            icon="success",
                            style={"position": "fixed", "top": 66, "right": 10, "width": 350}
                        ),
                        
                        # Benchmark Results Display
                        html.Div(id="benchmark-results", className="mt-3"),
                    ])
                ], className="mb-4")
            ])
        ]),
        
        # Main Visualization Area
        dbc.Row([
            # Left Column - Rankings and Metrics
            dbc.Col([
                # Model Rankings Card
                dbc.Card([
                    dbc.CardHeader([
                        html.Span("🏆 Model Rankings", className="me-2"),
                        html.Div([
                            dbc.Button(
                                "ℹ️",
                                id="rankings-info-btn",
                                color="link",
                                size="sm",
                                className="p-0 me-2",
                                style={"fontSize": "16px", "textDecoration": "none"}
                            ),
                            dbc.Button(
                                "📏",
                                id="rankings-expand-btn",
                                color="link",
                                size="sm",
                                className="p-0 me-2",
                                style={"fontSize": "16px", "textDecoration": "none"},
                                title="Expand Chart"
                            ),
                            dbc.Button(
                                "⛶",
                                id="rankings-fullscreen-btn",
                                color="link",
                                size="sm",
                                className="p-0",
                                style={"fontSize": "16px", "textDecoration": "none"},
                                title="Fullscreen"
                            )
                        ], className="ms-auto d-flex")
                    ]),
                    dbc.CardBody([
                        dcc.Graph(
                            id="rankings-chart", 
                            style={"height": "400px"},
                            config={'displayModeBar': True, 'displaylogo': False}
                        )
                    ])
                ], className="mb-3", id="rankings-card"),
                
                # Performance Heatmap
                dbc.Card([
                    dbc.CardHeader([
                        html.Span("🗺️ Performance Heatmap", className="me-2"),
                        html.Div([
                            dbc.Button(
                                "📏",
                                id="heatmap-expand-btn",
                                color="link",
                                size="sm",
                                className="p-0 me-2",
                                style={"fontSize": "16px", "textDecoration": "none"},
                                title="Expand Chart"
                            ),
                            dbc.Button(
                                "⛶",
                                id="heatmap-fullscreen-btn",
                                color="link",
                                size="sm",
                                className="p-0",
                                style={"fontSize": "16px", "textDecoration": "none"},
                                title="Fullscreen"
                            )
                        ], className="ms-auto d-flex")
                    ]),
                    dbc.CardBody([
                        dcc.Graph(
                            id="heatmap-chart", 
                            style={"height": "400px"},
                            config={'displayModeBar': True, 'displaylogo': False}
                        )
                    ])
                ], className="mb-3", id="heatmap-card")
            ], md=6),
            
            # Right Column - Detailed Metrics
            dbc.Col([
                # Metrics Radar Chart
                dbc.Card([
                    dbc.CardHeader([
                        html.Span("📊 Metrics Radar Chart", className="me-2"),
                        html.Div([
                            dbc.Button(
                                "ℹ️",
                                id="radar-info-btn",
                                color="link",
                                size="sm",
                                className="p-0 me-2",
                                style={"fontSize": "16px", "textDecoration": "none"}
                            ),
                            dbc.Button(
                                "📏",
                                id="radar-expand-btn",
                                color="link",
                                size="sm",
                                className="p-0 me-2",
                                style={"fontSize": "16px", "textDecoration": "none"},
                                title="Expand Chart"
                            ),
                            dbc.Button(
                                "⛶",
                                id="radar-fullscreen-btn",
                                color="link",
                                size="sm",
                                className="p-0",
                                style={"fontSize": "16px", "textDecoration": "none"},
                                title="Fullscreen"
                            )
                        ], className="ms-auto d-flex")
                    ]),
                    dbc.CardBody([
                        dcc.Graph(
                            id="metrics-radar", 
                            style={"height": "400px"},
                            config={'displayModeBar': True, 'displaylogo': False}
                        )
                    ])
                ], className="mb-3", id="radar-card"),
                
                # Speed vs Accuracy Scatter
                dbc.Card([
                    dbc.CardHeader([
                        html.Span("⚡ Speed vs Accuracy", className="me-2"),
                        html.Div([
                            dbc.Button(
                                "📏",
                                id="scatter-expand-btn",
                                color="link",
                                size="sm",
                                className="p-0 me-2",
                                style={"fontSize": "16px", "textDecoration": "none"},
                                title="Expand Chart"
                            ),
                            dbc.Button(
                                "⛶",
                                id="scatter-fullscreen-btn",
                                color="link",
                                size="sm",
                                className="p-0",
                                style={"fontSize": "16px", "textDecoration": "none"},
                                title="Fullscreen"
                            )
                        ], className="ms-auto d-flex")
                    ]),
                    dbc.CardBody([
                        dcc.Graph(
                            id="speed-accuracy-scatter", 
                            style={"height": "400px"},
                            config={'displayModeBar': True, 'displaylogo': False}
                        )
                    ])
                ], className="mb-3", id="scatter-card")
            ], md=6)
        ]),
        
        # Tooltips for Chart Explanations
        dbc.Tooltip(
            "Composite Score: Weighted average of Content Accuracy (20%), Fuzzy Match (15%), Semantic Similarity (25%), Structural Integrity (15%), LLM Judge (25%)",
            target="rankings-info-btn",
            placement="top",
            style={"maxWidth": "400px", "fontSize": "14px"}
        ),
        
        dbc.Tooltip(
            "Metrics Explained: Content Accuracy (comprehensive content preservation), Fuzzy Match (string similarity %), Semantic Sim. (meaning preservation), F1 Score (precision+recall balance), Structural Int. (layout/format preservation), Judge Score (LLM evaluation 0-1 scale)",
            target="radar-info-btn",
            placement="top",
            style={"maxWidth": "400px", "fontSize": "14px"}
        ),
        
        # Experiment Results Row
        dbc.Row([
            dbc.Col([
                # OCR Experiment Results
                dbc.Card([
                    dbc.CardHeader([
                        html.Span("🔍 OCR Experiment Results", className="me-2"),
                        html.Div([
                            dbc.Button(
                                "📏",
                                id="ocr-expand-btn",
                                color="link",
                                size="sm",
                                className="p-0 me-2",
                                style={"fontSize": "16px", "textDecoration": "none"},
                                title="Expand Chart"
                            ),
                            dbc.Button(
                                "⛶",
                                id="ocr-fullscreen-btn",
                                color="link",
                                size="sm",
                                className="p-0",
                                style={"fontSize": "16px", "textDecoration": "none"},
                                title="Fullscreen"
                            )
                        ], className="ms-auto d-flex")
                    ]),
                    dbc.CardBody([
                        dcc.Graph(
                            id="ocr-experiment-chart", 
                            style={"height": "400px"},
                            config={'displayModeBar': True, 'displaylogo': False}
                        )
                    ])
                ], className="mb-3", id="ocr-card")
            ], md=6),
            
            dbc.Col([
                # Experiment Comparison
                dbc.Card([
                    dbc.CardHeader([
                        html.Span("🧪 Experiment Comparison", className="me-2"),
                        html.Div([
                            dbc.Button(
                                "📏",
                                id="experiment-expand-btn",
                                color="link",
                                size="sm",
                                className="p-0 me-2",
                                style={"fontSize": "16px", "textDecoration": "none"},
                                title="Expand Chart"
                            ),
                            dbc.Button(
                                "⛶",
                                id="experiment-fullscreen-btn",
                                color="link",
                                size="sm",
                                className="p-0",
                                style={"fontSize": "16px", "textDecoration": "none"},
                                title="Fullscreen"
                            )
                        ], className="ms-auto d-flex")
                    ]),
                    dbc.CardBody([
                        dcc.Graph(
                            id="experiment-comparison-chart", 
                            style={"height": "400px"},
                            config={'displayModeBar': True, 'displaylogo': False}
                        )
                    ])
                ], className="mb-3", id="experiment-card")
            ], md=6)
        ]),
        
        # Results Tabs
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("📋 Results Details"),
                    dbc.CardBody([
                        dbc.Tabs([
                            dbc.Tab(label="Summary", tab_id="summary"),
                            dbc.Tab(label="Confusion Matrix", tab_id="confusion"),
                            dbc.Tab(label="Sample Comparisons", tab_id="samples"),
                            dbc.Tab(label="Judge Analysis", tab_id="judge"),
                            dbc.Tab(label="Experiment Analysis", tab_id="experiments"),
                            dbc.Tab(label="Processed Images", tab_id="processed_images")
                        ], id="results-tabs", active_tab="summary"),
                        html.Div(id="tab-content", className="mt-3")
                    ])
                ])
            ])
        ]),
        
        # Business Impact Calculator (Collapsible)
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.H4("💰 Business Impact Calculator", className="mb-0 d-inline"),
                        html.Small("Calculate ROI and time savings from LLM automation", className="text-muted d-block"),
                        dbc.Button(
                            "▼ Expand",
                            id="calculator-toggle-btn",
                            color="link",
                            className="float-end p-0",
                            n_clicks=0
                        )
                    ]),
                    dbc.Collapse(
                        create_calculator_layout(),
                        id="calculator-collapse",
                        is_open=False
                    )
                ])
            ])
        ], className="mt-4"),
        
        # Fullscreen Chart Modal
        dbc.Modal([
            dbc.ModalHeader([
                html.H4(id="fullscreen-chart-title", className="mb-0")
            ], close_button=True),
            dbc.ModalBody([
                dcc.Graph(
                    id="fullscreen-chart",
                    style={"height": "85vh"},
                    config={
                        'displayModeBar': True, 
                        'displaylogo': False,
                        'modeBarButtonsToRemove': ['pan2d', 'lasso2d', 'select2d'],
                        'toImageButtonOptions': {
                            'format': 'png',
                            'filename': 'chart_presentation',
                            'height': 1200,
                            'width': 1600,
                            'scale': 2
                        }
                    }
                )
            ], className="p-1")
        ], id="fullscreen-chart-modal", size="xl", is_open=False, centered=True),
        
        # Expandable Chart States (hidden)
        html.Div(id="chart-expand-states", style={"display": "none"})
    ], fluid=True)
