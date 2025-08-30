"""
src/dashboard/app.py

Main Dash application for LLM performance visualization.
Interactive dashboard for comparing model performance on image-to-text tasks.
"""

import logging
import dash
import dash_bootstrap_components as dbc
from flask import request

from config.settings import settings
from config.models import DashboardData
from ..core.extractor import ExtractionOrchestrator
from ..utils.logging_config import configure_logging
from .layouts.main_layout import create_layout
from .callbacks.general_callbacks import register_general_callbacks
from .callbacks.chart_callbacks import register_chart_callbacks
# from .callbacks.chart_interaction_callbacks import register_chart_interaction_callbacks
from .callbacks.tab_callbacks import register_tab_callbacks
from .callbacks.calculator_callbacks import register_calculator_callbacks

# Configure logging using centralized configuration
configure_logging(use_color=False)  # No color in web context
logger = logging.getLogger(__name__)

# Reduce noise from web frameworks
if not settings.verbose_logging:
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    logging.getLogger("dash").setLevel(logging.WARNING)

# Initialize Dash app with Bootstrap theme
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True
)

# Global data store (in production, use Redis or database)
benchmark_data = DashboardData()

# Initialize console logger
from ..utils.console_logger import console_logger, log_error, log_info

# Set up automatic error logging for the Flask app
@app.server.errorhandler(Exception)
def handle_exception(e):
    """Log all unhandled exceptions."""
    log_error(f"Dashboard error: {str(e)}", e, {
        "endpoint": request.endpoint if hasattr(request, 'endpoint') else 'unknown',
        "method": request.method if hasattr(request, 'method') else 'unknown',
        "url": request.url if hasattr(request, 'url') else 'unknown'
    })
    return "Internal Server Error", 500

console_logger.log_info("Dashboard app initialized", {
    "host": settings.dashboard.host,
    "port": settings.dashboard.port,
    "debug": settings.dashboard.debug
})

# Initialize the orchestrator
orchestrator = ExtractionOrchestrator()

# Set the layout
app.layout = create_layout()

# Register callbacks
register_general_callbacks(app, benchmark_data, orchestrator)
register_chart_callbacks(app, benchmark_data)
# register_chart_interaction_callbacks(app)  # Temporarily disabled due to import issue
register_tab_callbacks(app, benchmark_data)
register_calculator_callbacks(app, benchmark_data)

# Register chart expand/fullscreen callbacks
try:
    from .callbacks.chart_expand import register_expand_callbacks
    register_expand_callbacks(app)
    logger.info("Chart expand callbacks registered successfully")
except Exception as e:
    logger.warning(f"Could not register chart expand callbacks: {e}")

def run_dashboard():
    """Run the Dash application."""
    logger.info(f"Starting dashboard on {settings.dashboard.host}:{settings.dashboard.port}")
    app.run_server(
        host=settings.dashboard.host,
        port=settings.dashboard.port,
        debug=settings.dashboard.debug
    )

if __name__ == "__main__":
    run_dashboard()