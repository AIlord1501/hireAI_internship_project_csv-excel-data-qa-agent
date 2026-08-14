# Unit tests for CSV and Excel loader logic
import pytest
import pandas as pd
from src.data.loader import load_file, load_csv, load_excel, inspect_excel_sheets
from src.data.validators import validate_uploaded_file, validate_dataframe
from tests.conftest import MockUploadedFile

def test_load_valid_csv(valid_csv_file):
    res = load_file(valid_csv_file)
    assert res.success
    assert res.file_type == "csv"
    assert res.row_count == 2
    assert res.column_count == 3
    assert "revenue" in res.dataframe.columns

def test_load_empty_csv(empty_csv_file):
    res = load_file(empty_csv_file)
    assert not res.success
    assert "empty" in res.error.lower()

def test_load_valid_xlsx(valid_xlsx_file):
    res = load_file(valid_xlsx_file)
    assert res.success
    assert res.file_type == "xlsx"
    assert res.selected_sheet == "Sales"
    assert res.row_count == 2
    assert res.column_count == 2

def test_load_xlsx_multiple_sheets(multi_sheet_xlsx_file):
    sheets = inspect_excel_sheets(multi_sheet_xlsx_file)
    assert "Sales" in sheets
    assert "Inventory" in sheets
    
    # Load sheet 1
    res1 = load_file(multi_sheet_xlsx_file, sheet_name="Sales")
    assert res1.success
    assert "sales" in res1.dataframe.columns
    
    # Load sheet 2
    res2 = load_file(multi_sheet_xlsx_file, sheet_name="Inventory")
    assert res2.success
    assert "stock" in res2.dataframe.columns

def test_invalid_extension(invalid_extension_file):
    # Check upload validator rejects it
    success, err = validate_uploaded_file(invalid_extension_file)
    assert not success
    assert "extension" in err.lower()

def test_empty_dataframe():
    df_empty = pd.DataFrame()
    success, err = validate_dataframe(df_empty)
    assert not success
    assert "0 rows" in err or "empty" in err.lower()

def test_oversized_dataset_behavior():
    # Make a dataframe exceeding limits (limit is 100,000 in config.py)
    df_large = pd.DataFrame({"a": range(100005)})
    success, err = validate_dataframe(df_large)
    assert not success
    assert "exceeds" in err.lower()

def test_duplicate_column_names(duplicate_cols_csv_file):
    res = load_file(duplicate_cols_csv_file)
    assert res.success
    # Pandas handles duplicate columns by suffixing them (e.g. revenue, revenue.1)
    cols = list(res.dataframe.columns)
    assert len(cols) == 3
    assert cols[0] == "revenue"
    assert cols[2] == "revenue.1"

def test_load_sample_sales_files():
    # Verify sample CSV
    res_csv = load_file("data/sample_sales.csv")
    assert res_csv.success
    assert res_csv.row_count == 1000
    assert res_csv.column_count == 10
    
    # Verify sample XLSX
    res_xlsx = load_file("data/sample_sales.xlsx", sheet_name="Sales")
    assert res_xlsx.success
    assert res_xlsx.row_count == 1000
    assert res_xlsx.column_count == 10

