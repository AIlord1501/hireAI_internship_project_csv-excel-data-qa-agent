# Loader module for ingestion of CSV and Excel spreadsheet files
import os
import pandas as pd
from typing import List, Optional, Union, IO
from dataclasses import dataclass

@dataclass
class DataLoadResult:
    """Standardized result wrapper returned by data load operations."""
    success: bool
    dataframe: Optional[pd.DataFrame] = None
    filename: str = ""
    file_type: str = ""
    sheet_names: Optional[List[str]] = None
    selected_sheet: Optional[str] = None
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    error: Optional[str] = None

def inspect_excel_sheets(uploaded_file) -> List[str]:
    """Inspects Excel workbook and lists sheet names without loading tables."""
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)
    xl = pd.ExcelFile(uploaded_file)
    return xl.sheet_names

def load_csv(uploaded_file, **kwargs) -> DataLoadResult:
    """Loads CSV files with support for various encodings and safety checks."""
    filename = getattr(uploaded_file, "name", "unknown.csv")
    try:
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(0)
            
        # Try loading with utf-8, fallback to utf-8-sig (with BOM), then latin-1
        try:
            df = pd.read_csv(uploaded_file, encoding="utf-8", **kwargs)
        except UnicodeDecodeError:
            if hasattr(uploaded_file, "seek"):
                uploaded_file.seek(0)
            try:
                df = pd.read_csv(uploaded_file, encoding="utf-8-sig", **kwargs)
            except UnicodeDecodeError:
                if hasattr(uploaded_file, "seek"):
                    uploaded_file.seek(0)
                df = pd.read_csv(uploaded_file, encoding="latin-1", **kwargs)
                
        return DataLoadResult(
            success=True,
            dataframe=df,
            filename=filename,
            file_type="csv",
            row_count=len(df),
            column_count=len(df.columns)
        )
    except pd.errors.EmptyDataError:
        return DataLoadResult(
            success=False,
            filename=filename,
            file_type="csv",
            error="The uploaded CSV file is empty."
        )
    except Exception as e:
        return DataLoadResult(
            success=False,
            filename=filename,
            file_type="csv",
            error=str(e)
        )

def load_excel(uploaded_file, sheet_name: Optional[Union[str, int]] = None, **kwargs) -> DataLoadResult:
    """Loads a specific sheet from Excel file without reading the whole file into memory."""
    filename = getattr(uploaded_file, "name", "unknown.xlsx")
    try:
        sheet_names = inspect_excel_sheets(uploaded_file)
        if sheet_name is None:
            sheet_name = sheet_names[0]
            
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(0)
            
        df = pd.read_excel(uploaded_file, sheet_name=sheet_name, **kwargs)
        return DataLoadResult(
            success=True,
            dataframe=df,
            filename=filename,
            file_type="xlsx",
            sheet_names=sheet_names,
            selected_sheet=str(sheet_name),
            row_count=len(df),
            column_count=len(df.columns)
        )
    except Exception as e:
        return DataLoadResult(
            success=False,
            filename=filename,
            file_type="xlsx",
            error=str(e)
        )

def load_file(uploaded_file, sheet_name: Optional[Union[str, int]] = None, **kwargs) -> DataLoadResult:
    """Generic router loading CSV or Excel files based on extension."""
    filename = getattr(uploaded_file, "name", "")
    if not filename and isinstance(uploaded_file, str):
        filename = uploaded_file
        
    _, ext = os.path.splitext(filename.lower())
    if ext == ".csv":
        return load_csv(uploaded_file, **kwargs)
    elif ext in [".xlsx", ".xls"]:
        return load_excel(uploaded_file, sheet_name=sheet_name, **kwargs)
    else:
        return DataLoadResult(
            success=False,
            filename=filename,
            error=f"Unsupported file extension: {ext}"
        )
