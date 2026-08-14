# Unit tests for sandboxed execution engine
import pytest
import pandas as pd
import numpy as np
from src.execution.executor import execute_code

@pytest.fixture
def test_df() -> pd.DataFrame:
    return pd.DataFrame({
        "product": ["Laptop", "Mouse", "Laptop", "Keyboard"],
        "category": ["Electronics", "Electronics", "Electronics", "Electronics"],
        "sales": [10.0, 20.0, 15.0, 5.0],
        "date": ["2025-01-10", "2025-03-15", "2025-06-20", "2025-09-05"]
    })

def test_execute_sum(test_df):
    code = "result = df['sales'].sum()"
    res = execute_code(code, test_df, timeout_seconds=5)
    assert res.success
    assert res.result_type == "scalar"
    assert res.result == 50.0
    assert "sales" in res.columns_used

def test_execute_mean(test_df):
    code = "result = df['sales'].mean()"
    res = execute_code(code, test_df, timeout_seconds=5)
    assert res.success
    assert res.result == 12.5

def test_execute_groupby(test_df):
    code = "result = df.groupby('product')['sales'].sum()"
    res = execute_code(code, test_df, timeout_seconds=5)
    assert res.success
    assert res.result_type == "series"
    assert res.result["Laptop"] == 25.0

def test_execute_sort(test_df):
    code = "result = df.sort_values(by='sales', ascending=True)"
    res = execute_code(code, test_df, timeout_seconds=5)
    assert res.success
    assert res.result_type == "table"
    assert list(res.result["sales"]) == [5.0, 10.0, 15.0, 20.0]

def test_execute_filtering(test_df):
    code = "result = df[df['sales'] > 10]"
    res = execute_code(code, test_df, timeout_seconds=5)
    assert res.success
    assert len(res.result) == 2

def test_execute_date_operations(test_df):
    code = "result = pd.to_datetime(df['date']).dt.month.tolist()"
    res = execute_code(code, test_df, timeout_seconds=5)
    assert res.success
    assert res.result == [1, 3, 6, 9]

def test_execute_dataframe_result(test_df):
    code = "result = df.head(2)"
    res = execute_code(code, test_df, timeout_seconds=5)
    assert res.success
    assert res.result_type == "table"
    assert isinstance(res.result, pd.DataFrame)

def test_execute_scalar_result(test_df):
    code = "result = 42"
    res = execute_code(code, test_df, timeout_seconds=5)
    assert res.success
    assert res.result_type == "scalar"
    assert res.result == 42

def test_execute_invalid_code(test_df):
    code = "result = df['sales'.sum()"
    res = execute_code(code, test_df, timeout_seconds=5)
    assert not res.success
    assert res.error_code == "VALIDATION_ERROR"

def test_execute_timeout(test_df):
    # Triggers a timeout using a busy loop that takes more than 1 second
    code = """
result = 0
for i in range(10000):
    for j in range(10000):
        result += i * j
"""
    res = execute_code(code, test_df, timeout_seconds=1)
    assert not res.success
    assert res.error_code == "TIMEOUT"

def test_execute_dangerous_code(test_df):
    code = "import os\nresult = os.listdir('.')"
    res = execute_code(code, test_df, timeout_seconds=5)
    assert not res.success
    assert res.error_code == "VALIDATION_ERROR"

def test_execute_missing_result(test_df):
    code = "df['sales'].sum()"
    res = execute_code(code, test_df, timeout_seconds=5)
    assert not res.success
    assert res.error_code == "VALIDATION_ERROR"
    assert "result" in res.error_message
