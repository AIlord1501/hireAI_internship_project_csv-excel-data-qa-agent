# Visualization layer generating Plotly charts from normalized outputs
import logging
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from typing import Optional
from src.models import AnalysisPlan, NormalizedResult

logger = logging.getLogger("visualization.charts")

def create_visualization(
    analysis_plan: AnalysisPlan,
    normalized_result: NormalizedResult
) -> Optional[go.Figure]:
    """Generates simple and clean Plotly figures based on AnalysisPlan preferences."""
    if normalized_result.result_type not in ("table", "list"):
        return None
        
    if not normalized_result.table:
        return None
        
    # Build plot DataFrame from normalized result table (avoids querying original DataFrame)
    try:
        plot_df = pd.DataFrame(normalized_result.table)
    except Exception as e:
        logger.error(f"Failed to build Plotly DataFrame: {str(e)}")
        return None
        
    if plot_df.empty:
        return None
        
    vis_type = (analysis_plan.visualization or "none").lower().strip()
    if vis_type == "none" or vis_type == "scalar":
        return None
        
    cols = list(plot_df.columns)
    if len(cols) < 2:
        # Fallback to histogram if there's only 1 column and it is numeric
        if vis_type == "histogram" or pd.api.types.is_numeric_dtype(plot_df[cols[0]]):
            fig = px.histogram(
                plot_df, 
                x=cols[0], 
                title=f"Distribution of {cols[0]}"
            )
            fig.update_layout(template="plotly_dark")
            return fig
        return None
        
    x_col = cols[0]
    y_col = cols[1]
    
    # Simple safe fallback checking
    supported_types = {"bar", "horizontal_bar", "line", "scatter", "histogram"}
    if vis_type not in supported_types:
        # Fallback based on column metrics
        if "date" in str(x_col).lower() or "month" in str(x_col).lower():
            vis_type = "line"
        else:
            vis_type = "bar"
            
    try:
        if vis_type == "horizontal_bar":
            # Ranking - Y is category, X is value
            fig = px.bar(
                plot_df,
                x=y_col,
                y=x_col,
                orientation='h',
                title=f"{y_col} by {x_col}",
                labels={x_col: str(x_col), y_col: str(y_col)}
            )
            fig.update_layout(yaxis={'categoryorder': 'total ascending'}, template="plotly_dark")
            return fig
            
        elif vis_type == "bar":
            # Category comparison
            fig = px.bar(
                plot_df,
                x=x_col,
                y=y_col,
                title=f"{y_col} by {x_col}",
                labels={x_col: str(x_col), y_col: str(y_col)}
            )
            fig.update_layout(template="plotly_dark")
            return fig
            
        elif vis_type == "line":
            # Time Series
            fig = px.line(
                plot_df,
                x=x_col,
                y=y_col,
                title=f"{y_col} over {x_col}",
                labels={x_col: str(x_col), y_col: str(y_col)}
            )
            fig.update_layout(template="plotly_dark")
            return fig
            
        elif vis_type == "scatter":
            # Two numeric columns
            fig = px.scatter(
                plot_df,
                x=x_col,
                y=y_col,
                title=f"{y_col} vs {x_col}",
                labels={x_col: str(x_col), y_col: str(y_col)}
            )
            fig.update_layout(template="plotly_dark")
            return fig
            
        elif vis_type == "histogram":
            # Distribution of numeric columns
            numeric_cols = plot_df.select_dtypes(include=[np.number]).columns
            target_col = numeric_cols[0] if len(numeric_cols) > 0 else y_col
            fig = px.histogram(
                plot_df,
                x=target_col,
                title=f"Distribution of {target_col}",
                labels={target_col: str(target_col)}
            )
            fig.update_layout(template="plotly_dark")
            return fig
            
    except Exception as e:
        logger.error(f"Plotly drawing failed: {str(e)}")
        return None
        
    return None
