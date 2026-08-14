# Unit tests for the output normalizer module
import pytest
import pandas as pd
import numpy as np
from src.models import ExecutionResult
from src.execution.normalizer import normalize_result

def test_normalize_scalar():
    # Int scalar
    res1 = ExecutionResult(success=True, result_type="scalar", result=42, execution_time_ms=1.0, rows_processed=1, columns_used=[])
    norm1 = normalize_result(res1)
    assert norm1.result_type == "scalar"
    assert norm1.scalar == 42
    assert norm1.numeric_values == [42.0]
    
    # Float scalar
    res2 = ExecutionResult(success=True, result_type="scalar", result=3.14, execution_time_ms=1.0, rows_processed=1, columns_used=[])
    norm2 = normalize_result(res2)
    assert norm2.result_type == "scalar"
    assert norm2.scalar == 3.14
    
    # NumPy scalar
    res3 = ExecutionResult(success=True, result_type="scalar", result=np.int64(100), execution_time_ms=1.0, rows_processed=1, columns_used=[])
    norm3 = normalize_result(res3)
    assert isinstance(norm3.scalar, int)
    assert norm3.scalar == 100

def test_normalize_series():
    s = pd.Series([10, 20, 30], index=["a", "b", "c"])
    res = ExecutionResult(success=True, result_type="series", result=s, execution_time_ms=1.0, rows_processed=3, columns_used=[])
    norm = normalize_result(res)
    assert norm.result_type == "table"
    assert norm.row_count == 3
    assert norm.columns == ["index", "value"]
    assert norm.table == [
        {"index": "a", "value": 10},
        {"index": "b", "value": 20},
        {"index": "c", "value": 30}
    ]
    assert norm.numeric_values == [10.0, 20.0, 30.0]

def test_normalize_dataframe():
    df = pd.DataFrame({
        "product": ["Laptop", "Mouse"],
        "price": [1200.0, 25.5]
    })
    res = ExecutionResult(success=True, result_type="table", result=df, execution_time_ms=1.0, rows_processed=2, columns_used=[])
    norm = normalize_result(res)
    assert norm.result_type == "table"
    assert norm.row_count == 2
    assert norm.columns == ["product", "price"]
    assert norm.table == [
        {"product": "Laptop", "price": 1200.0},
        {"product": "Mouse", "price": 25.5}
    ]
    assert norm.numeric_values == [1200.0, 25.5]

def test_normalize_large_dataframe():
    # Make a large dataframe (e.g. 500 rows)
    df_large = pd.DataFrame({
        "id": range(500),
        "val": range(500)
    })
    res = ExecutionResult(success=True, result_type="table", result=df_large, execution_time_ms=1.0, rows_processed=500, columns_used=[])
    norm = normalize_result(res)
    assert norm.result_type == "table"
    assert norm.row_count == 500
    # Confirm UI table representation is capped at 100 rows
    assert len(norm.table) == 100
    assert norm.table[0]["id"] == 0
    assert norm.table[-1]["id"] == 99

def test_normalize_nan_and_inf():
    # Scalar NaN
    res_nan = ExecutionResult(success=True, result_type="scalar", result=float("nan"), execution_time_ms=1.0, rows_processed=1, columns_used=[])
    norm_nan = normalize_result(res_nan)
    assert norm_nan.scalar is None
    
    # Series with NaNs and Infinite values
    s = pd.Series([10.0, float("nan"), float("inf"), float("-inf")])
    res_s = ExecutionResult(success=True, result_type="series", result=s, execution_time_ms=1.0, rows_processed=4, columns_used=[])
    norm_s = normalize_result(res_s)
    assert norm_s.table[0]["value"] == 10.0
    assert norm_s.table[1]["value"] is None
    assert norm_s.table[2]["value"] == "Infinity"
    assert norm_s.table[3]["value"] == "-Infinity"

def test_normalize_list_and_dict():
    # List of values
    res_list = ExecutionResult(success=True, result_type="structure", result=[10, "test", None], execution_time_ms=1.0, rows_processed=1, columns_used=[])
    norm_list = normalize_result(res_list)
    assert norm_list.result_type == "list"
    assert norm_list.scalar == [10, "test", None]
    
    # Dict
    res_dict = ExecutionResult(success=True, result_type="structure", result={"status": "ok", "val": 42}, execution_time_ms=1.0, rows_processed=1, columns_used=[])
    norm_dict = normalize_result(res_dict)
    assert norm_dict.result_type == "dict"
    assert norm_dict.scalar == {"status": "ok", "val": 42}
