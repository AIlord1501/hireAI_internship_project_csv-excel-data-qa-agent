# Dataset profiler analyzing column metadata, statistics, and semantic types
import numpy as np
import pandas as pd
import datetime
from typing import Dict, Any, List, Tuple
from src.models import DatasetProfile, ColumnProfile
from src.data.quality import generate_data_quality_report

def to_serializable(val: Any) -> Any:
    """Converts numpy or pandas types to native JSON-serializable Python types."""
    if pd.isnull(val):
        return None
    if isinstance(val, (pd.Timestamp, datetime.datetime, datetime.date)):
        return val.isoformat()
    if isinstance(val, (np.integer, int)):
        return int(val)
    if isinstance(val, (np.floating, float)):
        return float(val)
    if isinstance(val, (np.bool_, bool)):
        return bool(val)
    return str(val)

def detect_date_column(col_series: pd.Series, name: str) -> Tuple[bool, str]:
    """Detects if a column represents date or datetime values using multiple heuristic rules."""
    if pd.api.types.is_datetime64_any_dtype(col_series):
        return True, "Pandas datetime dtype"
        
    non_null = col_series.dropna()
    if len(non_null) == 0:
        return False, "All values are null"
        
    name_lower = name.lower()
    
    # Numeric columns should not be auto-detected as dates unless they are year range named fields
    if pd.api.types.is_numeric_dtype(col_series):
        if "year" in name_lower or "yr" in name_lower:
            val_min = non_null.min()
            val_max = non_null.max()
            if val_min >= 1700 and val_max <= 2100:
                return True, "Numeric year range"
        return False, "Numeric dtype"
        
    # Check parsing rate on samples
    sample_size = min(100, len(non_null))
    sample = non_null.head(sample_size).astype(str)
    
    try:
        def is_numeric_str(s):
            try:
                float(s)
                return True
            except ValueError:
                return False
        if all(is_numeric_str(val) for val in sample):
            if "year" in name_lower or "date" in name_lower:
                return True, "Numeric strings matching name hint"
            return False, "Numeric string values"
            
        parsed = pd.to_datetime(sample, errors='coerce', format='mixed')
        valid_count = parsed.notnull().sum()
        if valid_count > 0 and (valid_count / sample_size) >= 0.8:
            return True, f"High parsing success rate ({valid_count/sample_size:.1%})"
    except Exception:
        pass
        
    return False, "Not date-like"

def determine_semantic_type(col_series: pd.Series, is_date: bool) -> str:
    """Heuristic logic to resolve semantic category: numeric, categorical, date, boolean, text."""
    if is_date:
        return "date"
        
    non_null = col_series.dropna()
    if len(non_null) == 0:
        return "text"
        
    if pd.api.types.is_bool_dtype(col_series):
        return "boolean"
        
    # Check if values act like booleans
    unique_vals = set(non_null.unique())
    if unique_vals.issubset({0, 1, 0.0, 1.0, True, False, "True", "False", "true", "false"}):
        return "boolean"
        
    if pd.api.types.is_numeric_dtype(col_series):
        return "numeric"
        
    # Check uniqueness ratio
    num_unique = len(unique_vals)
    if num_unique <= 50 or (num_unique / len(col_series)) <= 0.15:
        return "categorical"
        
    return "text"

def profile_dataframe(df: pd.DataFrame) -> DatasetProfile:
    """Generates structural analysis profiles of pandas DataFrames."""
    row_count = len(df)
    column_count = len(df.columns)
    
    columns_profile: List[ColumnProfile] = []
    likely_date_cols: List[str] = []
    numeric_cols: List[str] = []
    categorical_cols: List[str] = []
    
    for col_name in df.columns:
        col_series = df[col_name]
        null_cnt = int(col_series.isnull().sum())
        null_pct = float(null_cnt / row_count) if row_count > 0 else 0.0
        uniq_cnt = int(col_series.nunique())
        
        is_date, date_reason = detect_date_column(col_series, col_name)
        semantic_type = determine_semantic_type(col_series, is_date)
        sample_vals = [to_serializable(x) for x in col_series.dropna().head(5).tolist()]
        
        min_v = max_v = mean_v = median_v = None
        top_v = frequencies_dict = None
        d_min = d_max = None
        
        if semantic_type == "numeric":
            numeric_cols.append(col_name)
            try:
                min_val_raw = col_series.min()
                max_val_raw = col_series.max()
                mean_val_raw = col_series.mean()
                median_val_raw = col_series.median()
                
                min_v = float(min_val_raw) if not pd.isnull(min_val_raw) else None
                max_v = float(max_val_raw) if not pd.isnull(max_val_raw) else None
                mean_v = float(mean_val_raw) if not pd.isnull(mean_val_raw) else None
                median_v = float(median_val_raw) if not pd.isnull(median_val_raw) else None
            except Exception:
                pass
        elif semantic_type == "date":
            likely_date_cols.append(col_name)
            try:
                parsed_dates = pd.to_datetime(col_series.dropna(), errors='coerce', format='mixed')
                valid_dates = parsed_dates.dropna()
                if len(valid_dates) > 0:
                    d_min = valid_dates.min().strftime('%Y-%m-%d')
                    d_max = valid_dates.max().strftime('%Y-%m-%d')
            except Exception:
                pass
        elif semantic_type in ["categorical", "boolean", "text"]:
            categorical_cols.append(col_name)
            try:
                counts = col_series.value_counts().head(5)
                top_v = [to_serializable(x) for x in counts.index.tolist()]
                frequencies_dict = {str(k): int(v) for k, v in counts.to_dict().items()}
            except Exception:
                pass
                
        col_prof = ColumnProfile(
            name=col_name,
            dtype=str(col_series.dtype),
            semantic_type=semantic_type,
            nullable=(null_cnt > 0),
            null_count=null_cnt,
            null_percentage=null_pct,
            unique_count=uniq_cnt,
            sample_values=sample_vals,
            min_value=min_v,
            max_value=max_v,
            mean_value=mean_v,
            median_value=median_v,
            top_values=top_v,
            frequencies=frequencies_dict,
            date_min=d_min,
            date_max=d_max
        )
        columns_profile.append(col_prof)
        
    summary_text = (
        f"This dataset has {row_count:,} rows and {column_count:,} columns. "
        f"It contains {len(numeric_cols)} numeric columns, "
        f"{len(categorical_cols)} categorical columns, and "
        f"{len(likely_date_cols)} date columns."
    )
    
    dq_report = generate_data_quality_report(df, columns_profile)
    
    return DatasetProfile(
        row_count=row_count,
        column_count=column_count,
        columns=columns_profile,
        date_columns=likely_date_cols,
        numeric_columns=numeric_cols,
        categorical_columns=categorical_cols,
        summary=summary_text,
        data_quality=dq_report
    )
