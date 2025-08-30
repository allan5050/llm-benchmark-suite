# Chart expansion and fullscreen callbacks
import logging
from dash import Input, Output, State, callback_context, no_update

logger = logging.getLogger(__name__)

def register_expand_callbacks(app):
    # Chart IDs - must match the actual IDs in the layout
    charts = ["rankings", "heatmap", "radar", "scatter", "ocr", "experiment"]
    
    # Map chart types to actual layout IDs
    chart_id_map = {
        "rankings": "rankings-chart",
        "heatmap": "heatmap-chart", 
        "radar": "metrics-radar",
        "scatter": "speed-accuracy-scatter",
        "ocr": "ocr-experiment-chart",
        "experiment": "experiment-comparison-chart"
    }
    
    # Expand toggle callback
    @app.callback(
        [Output(f"{c}-card", "style") for c in charts] +
        [Output(f"{c}-expand-btn", "children") for c in charts],
        [Input(f"{c}-expand-btn", "n_clicks") for c in charts],
        [State(f"{c}-card", "style") for c in charts],
        prevent_initial_call=True
    )
    def toggle_expand(*args):
        if not callback_context.triggered:
            return [no_update] * 12
        
        btn = callback_context.triggered[0]["prop_id"].split(".")[0]
        chart = btn.replace("-expand-btn", "")
        
        styles = args[6:]
        idx = charts.index(chart)
        current = styles[idx] or {}
        
        if current.get("height") == "600px":
            new_style = {}
            btn_text = "📏"
        else:
            new_style = {"height": "600px", "paddingBottom": "30px"}
            btn_text = "📐"
        
        outputs = []
        for i in range(6):
            if i == idx:
                outputs.append(new_style)
            else:
                outputs.append(no_update)
        
        for i in range(6):
            if i == idx:
                outputs.append(btn_text)
            else:
                outputs.append(no_update)
        
        return outputs
    
    # Fullscreen callback
    @app.callback(
        [Output("fullscreen-chart-modal", "is_open"),
         Output("fullscreen-chart", "figure"),
         Output("fullscreen-chart-title", "children")],
        [Input(f"{c}-fullscreen-btn", "n_clicks") for c in charts],
        [State(chart_id_map[c], "figure") for c in charts],
        prevent_initial_call=True
    )
    def toggle_fullscreen(*args):
        if not callback_context.triggered:
            return False, no_update, ""
        
        btn = callback_context.triggered[0]["prop_id"].split(".")[0]
        
        if btn.endswith("-fullscreen-btn"):
            chart = btn.replace("-fullscreen-btn", "")
            idx = charts.index(chart)
            
            # args[0:6] are the n_clicks inputs, args[6:] are the State figures
            figs = args[6:]
            fig = figs[idx]
            
            titles = {
                "rankings": "🏆 Model Rankings",
                "heatmap": "🗺️ Performance Heatmap", 
                "radar": "📊 Metrics Radar",
                "scatter": "⚡ Speed vs Accuracy",
                "ocr": "🔍 OCR Results",
                "experiment": "🧪 Experiments"
            }
            
            if fig and fig is not None and hasattr(fig, 'get'):
                try:
                    fig = dict(fig)
                except (TypeError, ValueError):
                    fig = {}
                if "layout" in fig:
                    fig["layout"]["height"] = 800
                    
                    # DRAMATICALLY increase all font sizes for presentation
                    if "font" not in fig["layout"]:
                        fig["layout"]["font"] = {}
                    fig["layout"]["font"]["size"] = 24  # Main font much larger
                    
                    # Title font
                    if "title" not in fig["layout"]:
                        fig["layout"]["title"] = {}
                    if "font" not in fig["layout"]["title"]:
                        fig["layout"]["title"]["font"] = {}
                    fig["layout"]["title"]["font"]["size"] = 32  # Large title
                    
                    # Axis fonts
                    if "xaxis" not in fig["layout"]:
                        fig["layout"]["xaxis"] = {}
                    if "title" not in fig["layout"]["xaxis"]:
                        fig["layout"]["xaxis"]["title"] = {}
                    if "font" not in fig["layout"]["xaxis"]["title"]:
                        fig["layout"]["xaxis"]["title"]["font"] = {}
                    fig["layout"]["xaxis"]["title"]["font"]["size"] = 28
                    fig["layout"]["xaxis"]["tickfont"] = {"size": 22}
                    
                    if "yaxis" not in fig["layout"]:
                        fig["layout"]["yaxis"] = {}
                    if "title" not in fig["layout"]["yaxis"]:
                        fig["layout"]["yaxis"]["title"] = {}
                    if "font" not in fig["layout"]["yaxis"]["title"]:
                        fig["layout"]["yaxis"]["title"]["font"] = {}
                    fig["layout"]["yaxis"]["title"]["font"]["size"] = 28
                    fig["layout"]["yaxis"]["tickfont"] = {"size": 22}
                    
                    # Legend font
                    if "legend" not in fig["layout"]:
                        fig["layout"]["legend"] = {}
                    if "font" not in fig["layout"]["legend"]:
                        fig["layout"]["legend"]["font"] = {}
                    fig["layout"]["legend"]["font"]["size"] = 20  # Large legend
                    
                    # Polar chart specific (for radar)
                    if "polar" in fig["layout"]:
                        if "radialaxis" not in fig["layout"]["polar"]:
                            fig["layout"]["polar"]["radialaxis"] = {}
                        fig["layout"]["polar"]["radialaxis"]["tickfont"] = {"size": 20}
                        if "angularaxis" not in fig["layout"]["polar"]:
                            fig["layout"]["polar"]["angularaxis"] = {}
                        fig["layout"]["polar"]["angularaxis"]["tickfont"] = {"size": 22}
                    
                    # Annotations (for text on charts)
                    if "annotations" in fig["layout"]:
                        for annotation in fig["layout"]["annotations"]:
                            if "font" not in annotation:
                                annotation["font"] = {}
                            annotation["font"]["size"] = 20
                    
                    # Handle specific chart types for presentation enhancement
                    if "data" in fig:
                        for trace in fig["data"]:
                            # Make scatter plot dots even bigger in fullscreen
                            if trace.get("type") == "scatter":
                                if "marker" not in trace:
                                    trace["marker"] = {}
                                trace["marker"]["size"] = 30  # Very large dots for fullscreen
                                if "line" not in trace["marker"]:
                                    trace["marker"]["line"] = {}
                                trace["marker"]["line"]["width"] = 3  # Thicker border
                                trace["marker"]["line"]["color"] = "black"
                            
                            # Make heatmap text much bigger in fullscreen
                            elif trace.get("type") == "heatmap":
                                if "textfont" not in trace:
                                    trace["textfont"] = {}
                                trace["textfont"]["size"] = 24  # Very large text for fullscreen
            
            # Handle empty or null figures gracefully
            if not fig or not isinstance(fig, dict) or "data" not in fig:
                fig = {"data": [], "layout": {"height": 800}}
            
            return True, fig, titles.get(chart, "Chart")
        
        return no_update, no_update, no_update
    
    # Chart height sync
    @app.callback(
        [Output(chart_id_map[c], "style") for c in charts],
        [Input(f"{c}-card", "style") for c in charts],
        prevent_initial_call=True
    )
    def sync_heights(*args):
        result = []
        for style in args:
            if style and style.get("height") == "600px":
                result.append({"height": "520px", "marginBottom": "20px"})  # Account for card padding
            else:
                result.append({"height": "380px"})
        return result
