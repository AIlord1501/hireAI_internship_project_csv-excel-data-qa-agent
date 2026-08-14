# Validators for file types, size limits, and DataFrame structure
import os
import pandas as pd
from typing import Tuple
from src.config import MAX_UPLOAD_MB, MAX_ROWS, MAX_COLUMNS

SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}

def validate_uploaded_file(uploaded_file) -> Tuple[bool, str]:
    """Validates the file wrapper structure, extension, and upload size."""
    if uploaded_file is None:
        return False, "No file was uploaded."
        
    filename = getattr(uploaded_file, "name", "")
    if not filename:
        # Check if it is a file path string
        if isinstance(uploaded_file, str):
            filename = uploaded_file
        else:
            return False, "Uploaded file has no filename."
            
    _, ext = os.path.splitext(filename.lower())
    if ext not in SUPPORTED_EXTENSIONS:
        return False, f"Unsupported file extension: {ext}. Only CSV and Excel (.xlsx, .xls) are supported."
        
    # Limit check on size
    if hasattr(uploaded_file, "size"):
        size_mb = uploaded_file.size / (1024 * 1024)
        if size_mb > MAX_UPLOAD_MB:
            return False, f"File size ({size_mb:.1f} MB) exceeds maximum allowed limit of {MAX_UPLOAD_MB} MB."
            
    return True, ""

def validate_dataframe(df: pd.DataFrame) -> Tuple[bool, str]:
    """Validates row counts, column counts, and column header usability on loaded DataFrames."""
    if df is None:
        return False, "DataFrame is None."
        
    row_count = len(df)
    col_count = len(df.columns)
    
    if row_count == 0:
        return False, "The dataset has 0 rows."
        
    if col_count == 0:
        return False, "The dataset has 0 columns."
        
    if row_count > MAX_ROWS:
        return False, f"Dataset has {row_count:,} rows, which exceeds limit of {MAX_ROWS:,} rows."
        
    if col_count > MAX_COLUMNS:
        return False, f"Dataset has {col_count:,} columns, which exceeds limit of {MAX_COLUMNS:,} columns."
        
    # Column names check
    for i, col in enumerate(df.columns):
        col_str = str(col).strip()
        if not col_str:
            return False, f"Column at index {i} has empty or unusable name."
            
    return True, ""
