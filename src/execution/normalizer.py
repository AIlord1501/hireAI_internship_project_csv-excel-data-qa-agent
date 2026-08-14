# Normalization layer converting raw execution outputs to standard structures
import datetime
import numpy as np
import pandas as pd
from typing import Any, Dict, List, Optional
from src.models import ExecutionResult, NormalizedResult

def to_serializable(val: Any) -> Any:
    """Helper to convert numpy/pandas types, NaNs, and infinites to JSON-safe types."""
    if pd.isnull(val):
        return None
    if isinstance(val, (pd.Timestamp, datetime.datetime, datetime.date)):
        return val.isoformat()
    if isinstance(val, (np.integer, int)):
        return int(val)
    if isinstance(val, (np.floating, float)):
        f_val = float(val)
        if np.isnan(f_val):
            return None
        if np.isinf(f_val):
            return "Infinity" if f_val > 0 else "-Infinity"
        return f_val
    if isinstance(val, (np.bool_, bool)):
        return bool(val)
    # Check if python float is nan/inf
    if isinstance(val, float):
        if np.isnan(val):
            return None
        if np.isinf(val):
            return "Infinity" if val > 0 else "-Infinity"
    return str(val)

def normalize_result(execution_result: ExecutionResult) -> NormalizedResult:
    """Normalizes DataFrame, Series, lists, dicts, and scalars into NormalizedResult records."""
    if not execution_result.success:
        return NormalizedResult(
            result_type="empty",
            row_count=0,
            display_text=f"Execution failed: {execution_result.error_message or 'Unknown Error'}"
        )
        
    raw_res = execution_result.result
    
    # 1. Handle DataFrame
    if isinstance(raw_res, pd.DataFrame):
        cols = list(raw_res.columns)
        row_cnt = len(raw_res)
        
        # Limit rows displayed in UI to head (max 100) to keep Streamlit state clean
        display_df = raw_res.head(100)
        table_records = []
        for row in display_df.to_dict(orient="records"):
            table_records.append({str(k): to_serializable(v) for k, v in row.items()})
            
        # Extract numeric values from first numeric column if any
        num_vals = []
        numeric_cols = raw_res.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            for v in raw_res[numeric_cols[0]].head(100).tolist():
                ser_v = to_serializable(v)
                if isinstance(ser_v, (int, float)):
                    num_vals.append(float(ser_v))
                    
        return NormalizedResult(
            result_type="table",
            table=table_records,
            columns=cols,
            row_count=row_cnt,
            display_text=f"DataFrame of shape {row_cnt} x {len(cols)}",
            numeric_values=num_vals if num_vals else None
        )
        
    # 2. Handle Series
    elif isinstance(raw_res, pd.Series):
        row_cnt = len(raw_res)
        table_records = []
        num_vals = []
        for idx, val in raw_res.items():
            ser_idx = to_serializable(idx)
            ser_val = to_serializable(val)
            table_records.append({
                "index": ser_idx,
                "value": ser_val
            })
            if isinstance(ser_val, (int, float)):
                num_vals.append(float(ser_val))
                
        return NormalizedResult(
            result_type="table",
            table=table_records,
            columns=["index", "value"],
            row_count=row_cnt,
            display_text=f"Series of length {row_cnt}",
            numeric_values=num_vals if num_vals else None
        )
        
    # 3. Handle list of dicts (treated as table)
    elif isinstance(raw_res, list) and len(raw_res) > 0 and all(isinstance(x, dict) for x in raw_res):
        cols = list(raw_res[0].keys())
        table_records = []
        for row in raw_res:
            table_records.append({str(k): to_serializable(v) for k, v in row.items()})
            
        return NormalizedResult(
            result_type="table",
            table=table_records,
            columns=cols,
            row_count=len(raw_res),
            display_text=f"List table of length {len(raw_res)}"
        )
        
    # 4. Handle standard list
    elif isinstance(raw_res, list):
        row_cnt = len(raw_res)
        serializable_list = [to_serializable(x) for x in raw_res]
        num_vals = [float(x) for x in serializable_list if isinstance(x, (int, float))]
        
        return NormalizedResult(
            result_type="list",
            scalar=serializable_list,
            row_count=row_cnt,
            display_text=f"List of length {row_cnt}",
            numeric_values=num_vals if num_vals else None
        )
        
    # 5. Handle dict
    elif isinstance(raw_res, dict):
        serializable_dict = {str(k): to_serializable(v) for k, v in raw_res.items()}
        return NormalizedResult(
            result_type="dict",
            scalar=serializable_dict,
            row_count=len(raw_res),
            display_text=f"Dict of size {len(raw_res)}"
        )
        
    # 6. Handle scalar values (int, float, str, bool, numpy generics)
    else:
        ser_val = to_serializable(raw_res)
        num_vals = [float(ser_val)] if isinstance(ser_val, (int, float)) else None
        
        return NormalizedResult(
            result_type="scalar",
            scalar=ser_val,
            row_count=1 if raw_res is not None else 0,
            display_text=str(ser_val) if ser_val is not None else "None",
            numeric_values=num_vals
        )
