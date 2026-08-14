# Unit tests for the result comparator mechanisms used in the benchmark engine
import pytest
import pandas as pd
import numpy as np
from typing import Any

def compare_results(actual: Any, expected: Any, comp_type: str, tolerance: float = 1e-5) -> bool:
    """Core comparator helper function replicating comparison logic."""
    if actual is None or expected is None:
        return False
        
    try:
        if comp_type == "numeric":
            val_act = float(actual)
            val_exp = float(expected)
            return abs(val_act - val_exp) < tolerance
            
        elif comp_type == "string":
            return str(actual).strip().lower() == str(expected).strip().lower()
            
        elif comp_type == "time_series":
            # Convert dict to Series if needed
            if isinstance(actual, dict):
                actual = pd.Series(actual)
            if isinstance(expected, dict):
                expected = pd.Series(expected)
                
            if not isinstance(actual, pd.Series) or not isinstance(expected, pd.Series):
                return False
            if len(actual) != len(expected):
                return False
            # Check indices
            act_idx = [str(i) for i in actual.index]
            exp_idx = [str(i) for i in expected.index]
            if act_idx != exp_idx:
                return False
            # Check numeric match
            for val_a, val_e in zip(actual.values, expected.values):
                if abs(float(val_a) - float(val_e)) >= tolerance:
                    return False
            return True
            
        elif comp_type == "table":
            if not isinstance(actual, pd.DataFrame) or not isinstance(expected, pd.DataFrame):
                return False
            if actual.shape != expected.shape:
                return False
            # Check column alignment
            if list(actual.columns) != list(expected.columns):
                return False
            # Check data equality
            for col in actual.columns:
                for a_val, e_val in zip(actual[col], expected[col]):
                    if isinstance(a_val, (int, float)) and isinstance(e_val, (int, float)):
                        if abs(a_val - e_val) >= tolerance:
                            return False
                    else:
                        if str(a_val).strip().lower() != str(e_val).strip().lower():
                            return False
            return True
            
    except Exception:
        return False
        
    return False

# Unit tests
from typing import Any

def test_numeric_comparison_within_tolerance():
    assert compare_results(1525650.0, 1525650.0000001, "numeric")
    assert not compare_results(1525650.0, 1525651.0, "numeric")

def test_string_comparison_case_insensitive():
    assert compare_results("North", "north ", "string")
    assert not compare_results("North", "West", "string")

def test_series_time_series_comparison():
    s1 = pd.Series([100.0, 200.0], index=["2025-01", "2025-02"])
    s2 = pd.Series([100.000001, 200.0], index=["2025-01", "2025-02"])
    s3 = pd.Series([100.0, 300.0], index=["2025-01", "2025-02"])
    s4 = pd.Series([100.0, 200.0], index=["2025-01", "2025-03"])
    
    assert compare_results(s1, s2, "time_series")
    assert not compare_results(s1, s3, "time_series")
    assert not compare_results(s1, s4, "time_series")

def test_dataframe_table_comparison():
    df1 = pd.DataFrame({"col1": [1, 2], "col2": ["A", "B"]})
    df2 = pd.DataFrame({"col1": [1, 2], "col2": ["a", "b"]})
    df3 = pd.DataFrame({"col1": [1, 3], "col2": ["A", "B"]})
    
    assert compare_results(df1, df2, "table")
    assert not compare_results(df1, df3, "table")

def test_comparison_handles_missing_result():
    assert not compare_results(None, 152.0, "numeric")
    assert not compare_results(152.0, None, "numeric")

def test_grounding_unsupported_answer_number():
    from src.agent.answer_generator import verify_numerical_grounding
    allowed = {1525650.0, 455225.0}
    assert verify_numerical_grounding("Total is 1525650.", allowed)
    assert not verify_numerical_grounding("Total is 1999999.", allowed)
