# UI components rendering tables, formats, and suggestions in Streamlit
import streamlit as st
import pandas as pd
import numpy as np
from typing import Any, List, Dict, Optional
from src.models import DatasetProfile, NormalizedResult

from src.config import MAX_DISPLAY_ROWS

def format_display_number(val: Any) -> str:
    """Formats numeric values with commas for display only, preserving exact decimals."""
    if val is None:
        return "None"
        
    # Check np/pandas null
    if pd.isnull(val):
        return "NaN"
        
    if isinstance(val, (int, np.integer)):
        return f"{val:,}"
        
    if isinstance(val, (float, np.floating)):
        f_val = float(val)
        if np.isnan(f_val):
            return "NaN"
        if np.isinf(f_val):
            return "Infinity" if f_val > 0 else "-Infinity"
            
        s = str(f_val)
        if "." in s:
            int_part, dec_part = s.split(".", 1)
            # Remove trailing zeros in float if they are meaningless, but keep decimals
            if dec_part == "0":
                try:
                    return f"{int(int_part):,}"
                except ValueError:
                    return int_part
            try:
                formatted_int = f"{int(int_part):,}"
                return f"{formatted_int}.{dec_part}"
            except ValueError:
                return s
        else:
            try:
                return f"{int(f_val):,}"
            except ValueError:
                return s
                
    return str(val)

def render_supporting_table(norm_res: NormalizedResult):
    """Renders the normalized data result table in the Streamlit UI."""
    if not norm_res or norm_res.result_type == "empty":
        st.warning("No data values available.")
        return
        
    if norm_res.result_type == "scalar":
        # Compact computed value section
        formatted = format_display_number(norm_res.scalar)
        st.metric(label="Computed Value", value=formatted)
        return
        
    if norm_res.result_type == "table":
        if not norm_res.table:
            st.info("The table result is empty.")
            return
            
        # Reconstruct DataFrame from normalized records list
        df_display = pd.DataFrame(norm_res.table)
        total_rows = norm_res.row_count
        
        # Apply display capping limit (max 50 rows)
        if total_rows > MAX_DISPLAY_ROWS:
            st.info(f"Showing first {MAX_DISPLAY_ROWS} of {total_rows} result rows.")
            display_slice = df_display.head(MAX_DISPLAY_ROWS)
        else:
            display_slice = df_display
            
        # Format values in the display table only
        formatted_table = []
        for row in display_slice.to_dict(orient="records"):
            formatted_table.append({str(k): format_display_number(v) for k, v in row.items()})
            
        st.dataframe(pd.DataFrame(formatted_table), use_container_width=True)
        return
        
    if norm_res.result_type in ("list", "dict"):
        # Format elements
        if isinstance(norm_res.scalar, list):
            formatted_list = [format_display_number(x) for x in norm_res.scalar[:MAX_DISPLAY_ROWS]]
            st.write(formatted_list)
            if len(norm_res.scalar) > MAX_DISPLAY_ROWS:
                st.caption(f"Showing first {MAX_DISPLAY_ROWS} of {len(norm_res.scalar)} items.")
        else:
            # dict format
            formatted_dict = {str(k): format_display_number(v) for k, v in norm_res.scalar.items()}
            st.json(formatted_dict)

def get_example_questions(profile: DatasetProfile) -> List[str]:
    """Generates 3-5 example queries dynamically based on column profiles."""
    if not profile or not profile.columns:
        return [
            "What is the total count of records?",
            "Show a summary of the dataset."
        ]
        
    cols = profile.columns
    num_cols = [c.name for c in cols if c.semantic_type == "numeric"]
    # Sort/prioritize descriptive categorical columns over IDs/keys
    raw_cat_cols = [c.name for c in cols if c.semantic_type == "categorical"]
    cat_cols = sorted(
        raw_cat_cols,
        key=lambda x: 1 if any(x.lower().endswith(suffix) for suffix in ("_id", "id", "code", "key", "uuid")) else 0
    )
    date_cols = [c.name for c in cols if c.semantic_type == "date"]
    
    suggestions = []
    
    # 1. Ranking/Group comparison (e.g., Which department has the highest average salary?)
    if cat_cols and num_cols:
        target_cat = cat_cols[0]
        target_num = num_cols[0]
        suggestions.append(f"Which {target_cat} has the highest average {target_num}?")
        
    # 2. Total / Aggregation of first numeric column
    if num_cols:
        target_num = num_cols[0]
        suggestions.append(f"What is the total {target_num}?")
        suggestions.append(f"What is the average {target_num}?")
        
    # 3. Time Series trend
    if num_cols and date_cols:
        target_num = num_cols[0]
        target_date = date_cols[0]
        suggestions.append(f"Show the trend of {target_num} over {target_date}.")
        
    # 4. Categorical frequency / count
    if cat_cols:
        target_cat = cat_cols[0]
        suggestions.append(f"Which {target_cat} is the most frequent?")
        
    # 5. Additional combination if multiple categorical or numeric columns exist
    if len(cat_cols) > 1 and num_cols:
        target_cat2 = cat_cols[1]
        target_num = num_cols[0]
        suggestions.append(f"What is the total {target_num} by {target_cat2}?")
    elif len(num_cols) > 1 and cat_cols:
        target_num2 = num_cols[1]
        target_cat = cat_cols[0]
        suggestions.append(f"What is the average {target_num2} for each {target_cat}?")
        
    # Fallback to defaults if we have less than 3
    if len(suggestions) < 3:
        all_col_names = [c.name for c in cols[:3]]
        suggestions.append(f"Show a summary of {', '.join(all_col_names)}.")
        
    # Deduplicate while preserving order, return 3 to 5 questions
    unique_suggestions = []
    for s in suggestions:
        if s not in unique_suggestions:
            unique_suggestions.append(s)
            
    return unique_suggestions[:5]
