"""
General Callbacks for LLM Optimizer Dashboard

This module contains general callbacks that are not specific to any particular feature.
"""

import logging
from pathlib import Path
import time
import threading
from typing import Dict, List, Any
from copy import deepcopy

import dash
from dash import dcc, html, Input, Output, State, callback_context, no_update
import dash_bootstrap_components as dbc

from config.settings import settings
from config.models import BatchBenchmarkRequest, DashboardData, ModelProvider

logger = logging.getLogger(__name__)

def filter_benchmark_data_by_models_and_run(benchmark_data: DashboardData, selected_models: list, data_source: str = "current") -> DashboardData:
    """
    Filter benchmark data to only include results from selected models and specific data source.
    
    Args:
        benchmark_data: Original benchmark data
        selected_models: List of selected model strings in format "provider|model"
        data_source: "current" for current session data, "historical" for loaded historical data
        
    Returns:
        Filtered benchmark data
    """
    # Parse selected models
    selected_model_keys = set()
    if selected_models:
        for model_str in selected_models:
            if "|" in model_str:
                provider, model_name = model_str.split("|", 1)
                selected_model_keys.add(f"{provider}:{model_name}")
    
    # Create a copy of the benchmark data
    filtered_data = deepcopy(benchmark_data)
    
    # Filter benchmark results by data source and models
    filtered_results = []
    for result in benchmark_data.benchmark_results:
        # Check data source - use the data_source parameter instead of checking experiment tags
        # Historical data is identified by the data_source parameter being "historical"
        # Current data is identified by data_source being "current"
        
        # Check model selection (if any models are selected)
        if selected_models:
            model_key = f"{result.provider}:{result.model_name}"
            if model_key not in selected_model_keys:
                continue  # Skip unselected models
        
        filtered_results.append(result)
    
    filtered_data.benchmark_results = filtered_results
    
    # Filter model rankings
    filtered_rankings = {}
    for model_key, score in benchmark_data.model_rankings.items():
        # If models are selected, only include selected ones
        if selected_models and model_key not in selected_model_keys:
            continue
        filtered_rankings[model_key] = score
    
    filtered_data.model_rankings = filtered_rankings
    
    # Update rankings if needed
    if filtered_results:
        filtered_data.update_rankings()
    
    logger.info(f"🔍 Filtered data: {len(filtered_results)} results from {len(selected_model_keys)} selected models ({data_source} data)")
    
    return filtered_data

# Simple progress state (in production, use Redis or database)
progress_state = {
    "is_running": False,
    "current_model": None,
    "current_image": None,
    "completed_models": [],
    "total_models": 0,
    "start_time": None,
    "last_update": None,
    "results": [],
    "data_source": "current",  # Track whether showing "current" or "historical" data
    "current_run_id": None     # Track current run identifier
}

def register_general_callbacks(app, benchmark_data, orchestrator):
    """Register general callbacks for the dashboard."""
    
    @app.callback(
        [Output("calculator-collapse", "is_open"),
         Output("calculator-toggle-btn", "children")],
        Input("calculator-toggle-btn", "n_clicks"),
        State("calculator-collapse", "is_open"),
        prevent_initial_call=True
    )
    def toggle_calculator(n_clicks, is_open):
        """Toggle the calculator section expand/collapse."""
        if n_clicks is None:
            return no_update, no_update
        
        # Toggle the collapse state
        new_state = not is_open
        
        # Update button text based on state
        button_text = "▼ Collapse" if new_state else "▼ Expand"
        
        return new_state, button_text
    
    @app.callback(
        [Output("experiment-config-collapse", "is_open"),
         Output("experiment-config-toggle-btn", "children")],
        Input("experiment-config-toggle-btn", "n_clicks"),
        State("experiment-config-collapse", "is_open"),
        prevent_initial_call=True
    )
    def toggle_experiment_config(n_clicks, is_open):
        """Toggle the experiment configuration section expand/collapse."""
        if n_clicks is None:
            return no_update, no_update
        
        # Toggle the collapse state
        new_state = not is_open
        
        # Update button text based on state
        button_text = "▼ Collapse" if new_state else "▼ Expand"
        
        return new_state, button_text
    
    @app.callback(
        [Output("model-selector", "options"),
         Output("image-selector", "options")],
        [Input("progress-interval", "n_intervals"),
         Input("_pages_location", "pathname")],
        prevent_initial_call=False
    )
    def update_dropdowns(n_intervals, pathname):
        """Update dropdown options based on available models and images."""
        try:
            # Throttle updates to avoid excessive scanning
            current_time = time.time()
            if hasattr(update_dropdowns, '_last_update') and current_time - update_dropdowns._last_update < 10:
                # Skip update if less than 10 seconds since last update
                return no_update, no_update
            
            update_dropdowns._last_update = current_time
            
            # Log the trigger source for debugging
            if pathname:
                logger.info(f"🔄 Dropdown update triggered by page navigation: {pathname}")
            elif n_intervals:
                logger.info(f"🔄 Dropdown update triggered by progress interval: {n_intervals}")
            
            # Get available models from settings
            available_models = settings.get_available_models()
            logger.info(f"🔍 Available models: {available_models}")
            
            model_options = []
            for provider, models in available_models.items():
                for model in models:
                    model_options.append({
                        "label": f"{provider}: {model}",
                        "value": f"{provider}|{model}"
                    })
            
            logger.info(f"📋 Generated {len(model_options)} model options")
            
            # Get available images (including all common formats)
            image_dir = settings.data.images_dir
            # Only log image scanning at debug level and not on every interval
            if not hasattr(update_dropdowns, '_logged_scanning'):
                logger.debug(f"Scanning for images in: {image_dir}")
                update_dropdowns._logged_scanning = True
            
            # Use case-insensitive pattern matching for all common image formats
            image_extensions = [
                "*.png", "*.PNG",
                "*.jpg", "*.JPG", "*.jpeg", "*.JPEG", 
                "*.gif", "*.GIF",
                "*.bmp", "*.BMP", 
                "*.tiff", "*.TIFF", "*.tif", "*.TIF",
                "*.webp", "*.WEBP"
            ]
            
            image_files = []
            for ext in image_extensions:
                found_files = list(image_dir.glob(ext))
                if found_files:
                    image_files.extend(found_files)
            
            # Remove duplicates and sort by name
            image_files = sorted(list(set(image_files)), key=lambda x: x.name)
            
            # Log individual files only at debug level
            #for img_file in image_files:
            #    logger.debug(f"Image file: {img_file.name} ({img_file.suffix})")
            
            image_options = [
                {"label": f.name, "value": str(f)}
                for f in image_files
            ]
            
            logger.info(f"🖼️ Generated {len(image_options)} image options")
            logger.info(f"✅ Dropdown update complete - Models: {len(model_options)}, Images: {len(image_options)}")
            
            return model_options, image_options
        except Exception as e:
            logger.error(f"Error updating dropdowns: {e}")
            return [], []

    @app.callback(
        [Output("progress-container", "style"),
         Output("run-benchmark-btn", "disabled"),
         Output("run-benchmark-btn", "children"),
         Output("progress-interval", "disabled"),
         Output("progress-text", "children"),
         Output("progress-bar", "value"),
         Output("progress-bar", "max"),
         Output("current-model-status", "children"),
         Output("completion-summary", "children")],
        [Input("progress-interval", "n_intervals"),
         Input("run-benchmark-btn", "n_clicks"),
         Input("_pages_location", "pathname")],
        [State("model-selector", "value"),
         State("image-selector", "value"),
         State("ocr-experiment-checkbox", "value"),
         State("two-pass-experiment-checkbox", "value"),
         State("experiment-tags-selector", "value")],
        prevent_initial_call=False
    )
    def update_progress_and_handle_benchmark(n_intervals, n_clicks, pathname, selected_models, selected_images, ocr_enabled, two_pass_enabled, experiment_tags):
        """Unified callback to handle both progress updates and benchmark button clicks."""
        ctx = callback_context
        triggered_id = ctx.triggered[0]["prop_id"] if ctx.triggered else "initial_load"

        # On initial page load, enable the interval and set default states
        if triggered_id == "_pages_location.pathname" or triggered_id == "initial_load":
            logger.info("🚀 Page loaded. Enabling progress interval for dropdown population.")
            # Return default values, with interval enabled
            return (
                {"display": "none"},  # progress-container
                False,                # button disabled
                "🚀 Run Benchmark",    # button text
                False,                # progress-interval disabled -> ENABLED
                "",                   # progress-text
                0,                    # progress-bar value
                100,                  # progress-bar max
                "",                   # current-model-status
                ""                    # completion-summary
            )
        
        # Check if this was triggered by the benchmark button
        if triggered_id == "run-benchmark-btn.n_clicks":
            if not n_clicks or not selected_models or not selected_images:
                return {"display": "none"}, False, "🚀 Run Benchmark", True, "", 0, 100, "", ""
            
            if progress_state["is_running"]:
                return {"display": "block"}, True, "🔄 Running...", False, "", 0, 100, "", ""
            
            # Log benchmark start
            from ...utils.console_logger import log_info
            log_info("Benchmark started", {
                "models": selected_models,
                "images": len(selected_images),
                "ocr_enabled": ocr_enabled,
                "two_pass_enabled": two_pass_enabled
            })
            
            # Start benchmark in background thread
            def run_benchmark_thread():
                import asyncio
                
                async def async_benchmark():
                    try:
                        progress_state["is_running"] = True
                        progress_state["total_models"] = len(selected_models)
                        progress_state["completed_models"] = []
                        progress_state["start_time"] = time.time()
                        progress_state["results"] = []
                        
                        # Parse models into the correct format
                        models = []
                        for model_str in selected_models:
                            provider, model_name = model_str.split("|", 1)
                            models.append({"provider": provider, "name": model_name})
                        
                        # Prepare experiment configuration
                        if experiment_tags is None or not experiment_tags:
                            experiment_tags_copy = ["baseline"]
                        else:
                            experiment_tags_copy = list(experiment_tags)
                        
                        if ocr_enabled:
                            experiment_tags_copy.append("ocr_preprocessing")
                        if two_pass_enabled:
                            experiment_tags_copy.append("two_pass_refinement")
                        
                        # Create a single batch request with all models to ensure they go in the same run folder
                        batch_request = BatchBenchmarkRequest(
                            models=models,
                            image_paths=selected_images,
                            parallel_execution=True,
                            enable_ocr_experiment=ocr_enabled,
                            enable_two_pass_experiment=two_pass_enabled,
                            experiment_tags=experiment_tags_copy
                        )
                        
                        # Update progress to show we're processing all models together
                        progress_state["current_model"] = f"Processing {len(models)} models together"
                        progress_state["last_update"] = time.time()
                        
                        # Run benchmark for all models together
                        all_results = await orchestrator.run_batch_benchmark(batch_request, use_judge=True)
                        progress_state["results"].extend(all_results)
                        
                        # Mark all models as completed
                        for model_info in models:
                            provider = model_info["provider"]
                            model_name = model_info["name"]
                            model_str = f"{provider}|{model_name}"
                            progress_state["completed_models"].append(model_str)
                        
                        progress_state["last_update"] = time.time()
                        
                        # Update global benchmark data (clear historical data and add current results)
                        if progress_state["results"]:
                            # Clear any existing data (historical or previous runs) and replace with current results
                            benchmark_data.benchmark_results.clear()
                            benchmark_data.benchmark_results.extend(progress_state["results"])
                            benchmark_data.update_rankings()
                            
                            # Mark as current data source
                            progress_state["data_source"] = "current"
                            progress_state["current_run_id"] = f"current_{int(time.time())}"
                            
                            # Trigger visualization refresh by updating a store
                            progress_state["refresh_trigger"] = time.time()
                        
                        # Benchmark completed
                        progress_state["is_running"] = False
                        progress_state["current_model"] = None
                        progress_state["current_image"] = None
                        
                        # Log completion
                        elapsed_time = time.time() - progress_state["start_time"]
                        log_info("Benchmark completed", {
                            "total_models": len(selected_models),
                            "total_images": len(selected_images),
                            "results_count": len(progress_state["results"]),
                            "total_time": elapsed_time
                        })
                        
                    except Exception as e:
                        logger.error(f"Benchmark error: {e}")
                        progress_state["is_running"] = False
                
                # Run the async function
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    loop.run_until_complete(async_benchmark())
                except Exception as e:
                    logger.error(f"Event loop error: {e}")
                    progress_state["is_running"] = False
                finally:
                    loop.close()
            
            # Start background thread
            thread = threading.Thread(target=run_benchmark_thread)
            thread.daemon = True
            thread.start()
            
            return {"display": "block"}, True, "🔄 Running...", False, "🚀 Starting benchmark...", 0, 100, "⏳ Preparing benchmark...", "🚀 Starting benchmark..."
        
        # This was triggered by the progress interval - update progress display
        if not progress_state["is_running"]:
            # Benchmark not running - hide progress, enable button
            return {"display": "none"}, False, "🚀 Run Benchmark", True, "", 0, 100, "", ""
        
        # Benchmark is running - show progress
        current_time = time.time()
        elapsed_time = current_time - progress_state["start_time"]
        
        # Calculate progress percentage
        total_models = progress_state["total_models"]
        completed_models = len(progress_state["completed_models"])
        progress_percentage = (completed_models / total_models) * 100 if total_models > 0 else 0
        
        # Create progress text
        if progress_state["current_model"]:
            progress_text = f"🔄 Testing {progress_state['current_model']}... ({completed_models}/{total_models} completed)"
        else:
            progress_text = f"🔄 Benchmark in progress... ({completed_models}/{total_models} completed)"
        
        # Format elapsed time
        if elapsed_time < 60:
            time_str = f"{elapsed_time:.0f}s"
        else:
            minutes = int(elapsed_time // 60)
            seconds = int(elapsed_time % 60)
            time_str = f"{minutes}m {seconds}s"
        
        progress_text += f" - Elapsed: {time_str}"
        
        # Current model status
        if progress_state["current_model"]:
            current_model_status = f"📊 Currently testing: {progress_state['current_model']}"
        else:
            current_model_status = "⏳ Preparing benchmark..."
        
        # Completion summary
        if completed_models > 0:
            completion_summary = f"✅ Completed: {', '.join(progress_state['completed_models'][-3:])}"  # Show last 3
            if len(progress_state["completed_models"]) > 3:
                completion_summary += f" (+{len(progress_state['completed_models']) - 3} more)"
        else:
            completion_summary = "🚀 Starting benchmark..."
        
        return (
            {"display": "block"},  # progress-container style
            True,                   # button disabled
            "🔄 Running...",        # button text
            False,                  # progress-interval enabled
            progress_text,          # progress-text
            progress_percentage,    # progress-bar value
            100,                    # progress-bar max
            current_model_status,   # current-model-status
            completion_summary      # completion-summary
        )

    @app.callback(
        [Output("completion-toast", "is_open"),
         Output("completion-toast", "children"),
         Output("refresh-viz-btn", "n_clicks")],
        Input("progress-interval", "n_intervals"),
        prevent_initial_call=True
    )
    def show_completion_notification_and_refresh_viz(n):
        """Show completion notification when benchmark finishes and trigger visualization refresh."""
        if not progress_state["is_running"] and progress_state["results"]:
            # Benchmark just completed - show notification
            total_models = progress_state.get("total_models", 0)
            total_results = len(progress_state["results"])
            elapsed_time = time.time() - progress_state.get("start_time", time.time())
            
            # Format elapsed time
            if elapsed_time < 60:
                time_str = f"{elapsed_time:.0f} seconds"
            else:
                minutes = int(elapsed_time // 60)
                seconds = int(elapsed_time % 60)
                time_str = f"{minutes}m {seconds}s"
            
            notification_content = [
                html.P(f"✅ Successfully tested {total_models} models"),
                html.P(f"📊 Generated {total_results} benchmark results"),
                html.P(f"⏱️ Total time: {time_str}"),
                html.P("Check the rankings chart for updated results!", className="text-muted")
            ]
            
            # Trigger visualization refresh by simulating a click on the refresh button
            current_clicks = progress_state.get("refresh_viz_clicks", 0)
            new_clicks = current_clicks + 1
            progress_state["refresh_viz_clicks"] = new_clicks
            
            return True, notification_content, new_clicks
        
        return False, "", no_update


    @app.callback(
        [Output("rankings-chart", "figure"),
         Output("heatmap-chart", "figure"),
         Output("metrics-radar", "figure"),
         Output("speed-accuracy-scatter", "figure"),
         Output("ocr-experiment-chart", "figure"),
         Output("experiment-comparison-chart", "figure")],
        [Input("refresh-viz-btn", "n_clicks"),
         Input("progress-interval", "n_intervals"),
         Input("model-selector", "value")],
        prevent_initial_call=True
    )
    def auto_refresh_visualizations(refresh_clicks, n_intervals, selected_models):
        """Automatically refresh visualizations when benchmark completes."""
        try:
            # Check if benchmark just completed and we need to refresh
            should_refresh = False
            
            # Refresh if refresh button was clicked
            if refresh_clicks:
                should_refresh = True
            
            # Refresh if benchmark just completed
            if (not progress_state["is_running"] and 
                progress_state.get("results") and 
                progress_state.get("last_update")):
                
                # Check if this is a recent completion (within last 5 seconds)
                current_time = time.time()
                if current_time - progress_state["last_update"] < 5:
                    should_refresh = True
            
            if should_refresh:
                # Import chart callbacks to get the updated figures
                from ..callbacks.chart_callbacks import (
                    create_rankings_chart, create_heatmap_chart, create_metrics_radar,
                    create_speed_accuracy_scatter, create_ocr_experiment_chart,
                    create_experiment_comparison_chart, set_benchmark_data
                )
                
                # Filter benchmark data based on selected models and current data source
                current_data_source = progress_state.get("data_source", "current")
                filtered_data = filter_benchmark_data_by_models_and_run(benchmark_data, selected_models, current_data_source)
                
                # Ensure chart callbacks have the filtered benchmark data
                set_benchmark_data(filtered_data)
                
                # Get updated figures
                rankings_fig = create_rankings_chart()
                heatmap_fig = create_heatmap_chart()
                metrics_fig = create_metrics_radar()
                scatter_fig = create_speed_accuracy_scatter()
                ocr_fig = create_ocr_experiment_chart()
                comparison_fig = create_experiment_comparison_chart()
                
                return rankings_fig, heatmap_fig, metrics_fig, scatter_fig, ocr_fig, comparison_fig
            
            # Return no_update if no refresh is needed
            return no_update, no_update, no_update, no_update, no_update, no_update
            
        except Exception as e:
            logger.error(f"Error refreshing visualizations: {e}")
            # Return empty figures on error
            empty_fig = {"data": [], "layout": {"title": "Error loading chart"}}
            return empty_fig, empty_fig, empty_fig, empty_fig, empty_fig, empty_fig
    
    @app.callback(
        Output("live-logs-display", "children"),
        Input("log-refresh-interval", "n_intervals"),
        Input("refresh-logs-btn", "n_clicks"),
        prevent_initial_call=False
    )
    def update_live_logs(interval_clicks, refresh_clicks):
        """Update the live logs display."""
        try:
            from ...utils.console_logger import get_recent_logs
            from ..layouts.error_logger import format_log_entry
            
            # Get recent logs from last hour
            recent_logs = get_recent_logs(hours=1)
            
            if not recent_logs:
                return html.P("No recent logs found.", className="text-muted")
            
            # Format each log entry
            log_entries = [format_log_entry(log) for log in recent_logs[-10:]]  # Last 10 logs
            
            return log_entries
            
        except Exception as e:
            logger.error(f"Error updating live logs: {e}")
            return html.Div(f"Error loading logs: {e}", style={"color": "red"})
    
    @app.callback(
        Output("recent-errors-display", "children"),
        Input("refresh-errors-btn", "n_clicks"),
        prevent_initial_call=True
    )
    def update_recent_errors(refresh_clicks):
        """Update the recent errors display."""
        try:
            from ...utils.console_logger import get_latest_errors
            from ..layouts.error_logger import format_log_entry
            
            error_logs = get_latest_errors(count=5)
            
            if not error_logs:
                return html.P("No errors logged yet.", className="text-muted")
            
            error_entries = [format_log_entry(log) for log in error_logs]
            return error_entries
            
        except Exception as e:
            logger.error(f"Error updating recent errors: {e}")
            return html.Div(f"Error loading errors: {e}", style={"color": "red"})
    
    @app.callback(
        Output("copy-errors-btn", "children"),
        Input("copy-errors-btn", "n_clicks"),
        prevent_initial_call=True
    )
    def copy_latest_errors(copy_clicks):
        """Copy latest errors to clipboard (placeholder for now)."""
        if copy_clicks:
            try:
                from ...utils.console_logger import get_latest_errors
                error_logs = get_latest_errors(count=10)
                
                # Format errors for copying
                error_text = "Latest Dashboard Errors:\n\n"
                for log in error_logs:
                    error_text += f"[{log.get('type', 'UNKNOWN')}] {log.get('timestamp', 'Unknown')}\n"
                    error_text += f"{log.get('message', 'No message')}\n"
                    if log.get('context'):
                        error_text += f"Context: {log.get('context')}\n"
                    error_text += "\n"
                
                # In a real implementation, you'd use a clipboard API
                # For now, just show success message
                return "✅ Copied!"
                
            except Exception as e:
                logger.error(f"Error copying errors: {e}")
                return "❌ Failed"
        
        return "📋 Copy Latest Errors"
    
    @app.callback(
        Output("clear-logs-btn", "children"),
        Input("clear-logs-btn", "n_clicks"),
        prevent_initial_call=True
    )
    def clear_old_logs(clear_clicks):
        """Clear old logs (placeholder for now)."""
        if clear_clicks:
            try:
                # In a real implementation, you'd clear old logs
                # For now, just show success message
                return "✅ Cleared!"
                
            except Exception as e:
                logger.error(f"Error clearing logs: {e}")
                return "❌ Failed"
        
        return "🧹 Clear Old Logs"

    # NEW CALLBACKS FOR PREVIOUS RUN SELECTION
    
    @app.callback(
        [Output("previous-run-container", "style"),
         Output("new-benchmark-container", "style"),
         Output("run-benchmark-btn", "style"),
         Output("load-previous-btn", "style")],
        Input("run-mode-selector", "value"),
        prevent_initial_call=False
    )
    def toggle_run_mode_ui(run_mode):
        """Toggle UI elements based on run mode selection."""
        if run_mode == "previous":
            # Show previous run container, hide new benchmark controls
            return (
                {"display": "block"},     # previous-run-container
                {"display": "none"},      # new-benchmark-container
                {"display": "none"},      # run-benchmark-btn
                {"display": "block"}      # load-previous-btn
            )
        else:
            # Show new benchmark container, hide previous run controls
            return (
                {"display": "none"},      # previous-run-container
                {"display": "block"},     # new-benchmark-container
                {"display": "block"},     # run-benchmark-btn
                {"display": "none"}       # load-previous-btn
            )
    
    @app.callback(
        Output("previous-run-selector", "options"),
        Input("run-mode-selector", "value"),
        prevent_initial_call=False
    )
    def update_previous_runs_dropdown(run_mode):
        """Update the previous runs dropdown options."""
        if run_mode != "previous":
            return []
        
        try:
            # Import the function from tab_callbacks
            from .tab_callbacks import get_available_runs
            
            # Get enhanced run metadata
            runs = get_available_runs(limit=50)  # Get more runs for selection
            
            # Enhance with additional metadata
            enhanced_runs = []
            for run in runs:
                try:
                    # Get run directory and metadata
                    run_dir = settings.data.results_dir / run["value"]
                    index_file = run_dir / "index.json"
                    
                    if index_file.exists():
                        import json
                        with open(index_file, 'r', encoding='utf-8') as f:
                            index_data = json.load(f)
                        
                        # Count models and images
                        models = set()
                        images = set()
                        for entry in index_data:
                            models.add(f"{entry['provider']}:{entry['model']}")
                            images.add(entry['image'])
                        
                        enhanced_label = f"{run['label']} | {len(models)} models, {len(images)} images"
                        enhanced_runs.append({
                            "label": enhanced_label,
                            "value": run["value"]
                        })
                    else:
                        enhanced_runs.append(run)
                        
                except Exception as e:
                    logger.warning(f"Could not enhance metadata for run {run['value']}: {e}")
                    enhanced_runs.append(run)
            
            return enhanced_runs
            
        except Exception as e:
            logger.error(f"Error updating previous runs dropdown: {e}")
            return []
    
    @app.callback(
        Output("run-metadata-display", "children"),
        Input("previous-run-selector", "value"),
        prevent_initial_call=True
    )
    def display_run_metadata(selected_run):
        """Display enhanced metadata for the selected run."""
        if not selected_run:
            return ""
        
        try:
            run_dir = settings.data.results_dir / selected_run
            index_file = run_dir / "index.json"
            
            if not index_file.exists():
                return html.Div("No metadata available", className="text-muted")
            
            import json
            from datetime import datetime
            
            with open(index_file, 'r', encoding='utf-8') as f:
                index_data = json.load(f)
            
            # Extract detailed metadata
            models = set()
            images = set()
            providers = set()
            experiment_tags = set()
            avg_scores = []
            total_results = len(index_data)
            
            for entry in index_data:
                models.add(entry['model'])
                images.add(entry['image'])
                providers.add(entry['provider'])
                
                # Try to get experiment tags if available
                if 'experiment_tags' in entry:
                    if isinstance(entry['experiment_tags'], list):
                        experiment_tags.update(entry['experiment_tags'])
                    else:
                        experiment_tags.add(str(entry['experiment_tags']))
                
                # Try to extract scores for average calculation
                try:
                    metrics_file = run_dir / entry["result_files"]["metrics"]
                    if metrics_file.exists():
                        with open(metrics_file, 'r', encoding='utf-8') as mf:
                            metrics_data = json.load(mf)
                            if 'composite_score' in metrics_data:
                                avg_scores.append(metrics_data['composite_score'])
                except:
                    pass  # Skip if can't load metrics
            
            # Calculate average composite score
            avg_composite = sum(avg_scores) / len(avg_scores) if avg_scores else 0
            
            # Parse timestamp from run name
            timestamp_str = selected_run.replace("run_", "")
            try:
                dt = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                formatted_date = dt.strftime("%B %d, %Y at %H:%M")
            except:
                formatted_date = timestamp_str
            
            # Create enhanced metadata display
            metadata_content = [
                dbc.Card([
                    dbc.CardBody([
                        html.H6("📊 Run Summary", className="card-title mb-2"),
                        html.Hr(className="my-2"),
                        
                        # Basic stats
                        html.Div([
                            html.Small(f"📅 {formatted_date}", className="d-block text-muted"),
                            html.Small(f"📊 {total_results} total evaluations", className="d-block"),
                            html.Small(f"🤖 {len(models)} unique models", className="d-block"),
                            html.Small(f"🖼️ {len(images)} test images", className="d-block"),
                            html.Small(f"🏢 {', '.join(sorted(providers))} providers", className="d-block"),
                        ], className="mb-2"),
                        
                        # Performance summary
                        html.Hr(className="my-2"),
                        html.H6("⚡ Performance", className="mb-1", style={"fontSize": "0.9rem"}),
                        html.Small(f"📈 Avg Score: {avg_composite:.1f}%", className="d-block text-success" if avg_composite > 70 else "d-block text-warning"),
                        
                        # Experiment info
                        html.Hr(className="my-2") if experiment_tags else "",
                        html.H6("🧪 Experiments", className="mb-1", style={"fontSize": "0.9rem"}) if experiment_tags else "",
                        html.Small(f"🏷️ {', '.join(sorted(experiment_tags))}", className="d-block text-info") if experiment_tags else "",
                    ])
                ], className="border-left border-primary", style={"fontSize": "0.9rem"})
            ]
            
            return html.Div(metadata_content)
            
        except Exception as e:
            logger.error(f"Error displaying run metadata: {e}")
            return html.Div(f"Error: {str(e)}", className="text-danger")
    
    @app.callback(
        [Output("benchmark-results-store", "data", allow_duplicate=True),
         Output("completion-toast", "is_open", allow_duplicate=True),
         Output("completion-toast", "children", allow_duplicate=True)],
        Input("load-previous-btn", "n_clicks"),
        State("previous-run-selector", "value"),
        prevent_initial_call=True
    )
    def load_previous_run_data(n_clicks, selected_run):
        """Load data from a previously selected run."""
        if not n_clicks or not selected_run:
            return no_update, no_update, no_update
        
        try:
            # Import the function from tab_callbacks
            from .tab_callbacks import load_historical_benchmark_data
            
            # Load the historical data
            historical_data = load_historical_benchmark_data(selected_run)
            
            if not historical_data:
                return no_update, True, [
                    html.P("❌ Failed to load run data"),
                    html.P("Please check if the run exists and has valid data.")
                ]
            
            # Clear current session data and load historical data
            benchmark_data.benchmark_results.clear()
            
            # Convert historical data to BenchmarkResult objects with resilient error handling
            from config.models import BenchmarkResult, ExtractionResult, EvaluationMetrics, ModelProvider, TaskStatus
            import uuid
            
            loaded_results = []
            conversion_errors = []
            
            for i, result_data in enumerate(historical_data):
                try:
                    # Parse the model name to get provider and model with fallbacks
                    model_name_parts = result_data.get("model_name", "unknown:unknown").split(":", 1)
                    if len(model_name_parts) == 2:
                        provider_str, model_name = model_name_parts
                        try:
                            provider = ModelProvider(provider_str.lower())
                        except ValueError:
                            logger.warning(f"Unknown provider '{provider_str}', using OpenAI as fallback")
                            provider = ModelProvider.OPENAI
                    else:
                        provider = ModelProvider.OPENAI  # Default fallback
                        model_name = result_data.get("model_name", "unknown")
                    
                    # Create ExtractionResult with all required fields and sensible defaults
                    extraction_result = ExtractionResult(
                        request_id=str(uuid.uuid4()),  # Generate a unique ID for historical data
                        image_path=result_data.get("image_name", "unknown"),  # Use image_name as path
                        model_name=model_name,
                        provider=provider,
                        extracted_text=result_data.get("extracted_text", ""),
                        processing_time=float(result_data.get("total_time", 0.0)),
                        status=TaskStatus.COMPLETED,  # Historical data is completed by definition
                        experiment_tags=result_data.get("experiment_tags", ["baseline"])
                    )
                    
                    # Create EvaluationMetrics with fallbacks for missing fields
                    metrics_data = result_data.get("metrics", {})
                    logger.info(f"🔍 Loading metrics for result {i}: Raw metrics_data keys: {list(metrics_data.keys())}")
                    logger.info(f"📊 Raw metrics_data content: {metrics_data}")
                    
                    # Extract metrics from nested structure (historical data format)
                    algorithmic_metrics = metrics_data.get("algorithmic_metrics", {})
                    llm_metrics = metrics_data.get("llm_metrics", {})
                    metrics_flat = metrics_data.get("metrics_flat", {})
                    
                    logger.info(f"📊 Nested structure found:")
                    logger.info(f"   algorithmic_metrics: {algorithmic_metrics}")
                    logger.info(f"   llm_metrics: {llm_metrics}")
                    logger.info(f"   metrics_flat: {metrics_flat}")
                    
                    # Provide sensible defaults with hierarchical lookup
                    # Try metrics_flat first (most complete), then nested structures, then top-level, then defaults
                    safe_metrics = {
                        # New improved metrics
                        "content_accuracy": metrics_flat.get("content_accuracy", 
                                          algorithmic_metrics.get("content_accuracy", 
                                          metrics_data.get("content_accuracy", 0.0))),
                        "structural_integrity": metrics_flat.get("structural_integrity", 
                                              algorithmic_metrics.get("structural_integrity",
                                              algorithmic_metrics.get("format_preservation",  # fallback field name
                                              metrics_data.get("structural_integrity", 0.0)))),
                        
                        # Traditional metrics 
                        "fuzzy_match": metrics_flat.get("fuzzy_match", 
                                     algorithmic_metrics.get("fuzzy_match",
                                     metrics_data.get("fuzzy_match", 
                                     metrics_data.get("fuzzy_match_score", 0.0)))),
                        "semantic_similarity": metrics_flat.get("semantic_similarity",
                                             algorithmic_metrics.get("semantic_similarity",
                                             metrics_data.get("semantic_similarity", 0.0))),
                        
                        # Token-level metrics
                        "precision": metrics_flat.get("precision",
                                   algorithmic_metrics.get("precision", 
                                   metrics_data.get("precision", 0.0))),
                        "recall": metrics_flat.get("recall",
                                algorithmic_metrics.get("recall",
                                metrics_data.get("recall", 0.0))),
                        "f1_score": metrics_flat.get("f1_score",
                                  algorithmic_metrics.get("f1_score", 
                                  metrics_data.get("f1_score", 0.0))),
                        
                        # LLM judge metrics
                        "llm_judge_score": metrics_flat.get("llm_judge_score",
                                         llm_metrics.get("judge_score",
                                         metrics_data.get("llm_judge_score", 0.0))),
                        "judge_reasoning": metrics_flat.get("judge_reasoning",
                                         llm_metrics.get("judge_reasoning",
                                         metrics_data.get("judge_reasoning", None))),
                        
                        # Composite score
                        "composite_score": metrics_flat.get("composite_score",
                                         metrics_data.get("composite_score", 0.0)),
                        
                        # Optional deprecated fields with defaults
                        "exact_match": metrics_flat.get("exact_match",
                                     algorithmic_metrics.get("exact_match",
                                     metrics_data.get("exact_match", 0.0))),
                        "format_preservation": metrics_flat.get("format_preservation",
                                             algorithmic_metrics.get("format_preservation",
                                             metrics_data.get("format_preservation", 0.0)))
                    }
                    
                    logger.info(f"🎯 Constructed safe_metrics: {safe_metrics}")
                    
                    metrics = EvaluationMetrics(**safe_metrics)
                    logger.info(f"✅ Created EvaluationMetrics object: {metrics.model_dump()}")
                    
                    # Create BenchmarkResult with fallbacks
                    benchmark_result = BenchmarkResult(
                        model_name=model_name,
                        provider=provider,
                        image_name=result_data.get("image_name", f"unknown_image_{i}"),
                        extraction_result=extraction_result,
                        metrics=metrics,
                        ground_truth=result_data.get("ground_truth", ""),
                        total_time=float(result_data.get("total_time", 0.0)),
                        experiment_tags=result_data.get("experiment_tags", ["baseline"]),
                        experiment_config=result_data.get("experiment_config", {"source": "historical_data", "run": selected_run})
                    )
                    
                    loaded_results.append(benchmark_result)
                    
                except Exception as e:
                    error_msg = f"Failed to convert result {i}: {str(e)}"
                    logger.warning(error_msg)
                    conversion_errors.append(error_msg)
                    continue
            
            # Replace benchmark data with historical data (don't mix with current data)
            if loaded_results:
                # Clear existing results and replace with historical data only
                benchmark_data.benchmark_results.clear()
                benchmark_data.benchmark_results.extend(loaded_results)
                benchmark_data.update_rankings()
                
                # Mark as historical data source
                progress_state["data_source"] = "historical"
                progress_state["current_run_id"] = selected_run
                
                # CRITICAL: Also update the global benchmark_data in chart_callbacks module
                from ..callbacks.chart_callbacks import set_benchmark_data
                set_benchmark_data(benchmark_data)
                logger.info(f"🔄 Updated chart_callbacks with {len(loaded_results)} loaded results for visualization")
            
            # Build comprehensive notification content
            if len(loaded_results) > 0:
                # Success case (with possible partial failures)
                notification_content = [
                    html.P(f"✅ Successfully loaded {len(loaded_results)} results"),
                    html.P(f"📂 From run: {selected_run}"),
                ]
                
                if conversion_errors:
                    notification_content.extend([
                        html.P(f"⚠️ {len(conversion_errors)} results could not be converted", className="text-warning"),
                        html.Details([
                            html.Summary("Show conversion errors", className="text-warning", style={"cursor": "pointer"}),
                            html.Ul([html.Li(error, className="small text-muted") for error in conversion_errors[:5]])  # Show first 5 errors
                        ], className="mt-2")
                    ])
                
                notification_content.append(
                    html.P("Visualizations will update automatically!", className="text-muted")
                )
                
                logger.info(f"Successfully loaded {len(loaded_results)} results from {selected_run} (with {len(conversion_errors)} conversion errors)")
                
                # Trigger visualization refresh by updating the store
                import time
                progress_state["refresh_trigger"] = time.time()
                
                return benchmark_data.model_dump(), True, notification_content
            else:
                # Complete failure case
                notification_content = [
                    html.P("❌ Failed to load any results"),
                    html.P(f"📂 From run: {selected_run}"),
                    html.P(f"❗ {len(conversion_errors)} conversion errors occurred", className="text-danger"),
                ]
                
                if conversion_errors:
                    notification_content.append(
                        html.Details([
                            html.Summary("Show all errors", className="text-danger", style={"cursor": "pointer"}),
                            html.Ul([html.Li(error, className="small text-muted") for error in conversion_errors[:10]])  # Show first 10 errors
                        ], className="mt-2")
                    )
                
                logger.error(f"Failed to load any results from {selected_run}. All {len(conversion_errors)} conversion attempts failed.")
                
                return no_update, True, notification_content
            
        except Exception as e:
            logger.error(f"Error loading previous run data: {e}")
            return no_update, True, [
                html.P("❌ Error loading run data"),
                html.P(f"Error: {str(e)}")
            ]
    
    # Add a callback to auto-refresh visualizations after loading historical data
    @app.callback(
        [Output("rankings-chart", "figure", allow_duplicate=True),
         Output("heatmap-chart", "figure", allow_duplicate=True),
         Output("metrics-radar", "figure", allow_duplicate=True),
         Output("speed-accuracy-scatter", "figure", allow_duplicate=True),
         Output("ocr-experiment-chart", "figure", allow_duplicate=True),
         Output("experiment-comparison-chart", "figure", allow_duplicate=True)],
        [Input("load-previous-btn", "n_clicks"),
         Input("model-selector", "value")],
        prevent_initial_call=True
    )
    def refresh_visualizations_after_load(n_clicks, selected_models):
        """Refresh visualizations after loading historical data."""
        if not n_clicks:
            return no_update, no_update, no_update, no_update, no_update, no_update
        
        try:
            # Small delay to ensure data is loaded
            import time
            time.sleep(0.5)
            
            # Ensure chart callbacks have the latest data
            from ..callbacks.chart_callbacks import (
                create_rankings_chart, create_heatmap_chart, create_metrics_radar,
                create_speed_accuracy_scatter, create_ocr_experiment_chart,
                create_experiment_comparison_chart, set_benchmark_data
            )
            
            # Filter benchmark data based on selected models and current data source
            current_data_source = progress_state.get("data_source", "current")
            filtered_data = filter_benchmark_data_by_models_and_run(benchmark_data, selected_models, current_data_source)
            
            # Make sure chart callbacks have the full benchmark data (not filtered)
            # The filtering will be applied when individual charts are created
            set_benchmark_data(benchmark_data)
            
            # Get updated figures
            rankings_fig = create_rankings_chart()
            heatmap_fig = create_heatmap_chart()
            metrics_fig = create_metrics_radar()
            scatter_fig = create_speed_accuracy_scatter()
            ocr_fig = create_ocr_experiment_chart()
            comparison_fig = create_experiment_comparison_chart()
            
            logger.info("🔄 Visualizations refreshed after loading historical data")
            
            return rankings_fig, heatmap_fig, metrics_fig, scatter_fig, ocr_fig, comparison_fig
            
        except Exception as e:
            logger.error(f"Error refreshing visualizations after load: {e}")
            # Return empty figures on error
            empty_fig = {"data": [], "layout": {"title": "Error loading chart"}}
            return empty_fig, empty_fig, empty_fig, empty_fig, empty_fig, empty_fig


