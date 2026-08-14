# Unit tests for dataset schema profiling logic
import pytest
import pandas as pd
import json
from src.data.profiler import profile_dataframe, to_serializable

def test_profiler_numeric_detection():
    df = pd.DataFrame({
        "int_col": [10, 20, 30, 40, 50],
        "float_col": [1.5, 2.5, 3.5, 4.5, 5.5]
    })
    profile = profile_dataframe(df)
    assert profile.row_count == 5
    assert profile.column_count == 2
    assert "int_col" in profile.numeric_columns
    assert "float_col" in profile.numeric_columns
    
    # Verify statistics
    int_prof = next(c for c in profile.columns if c.name == "int_col")
    assert int_prof.semantic_type == "numeric"
    assert int_prof.min_value == 10.0
    assert int_prof.max_value == 50.0
    assert int_prof.mean_value == 30.0
    assert int_prof.median_value == 30.0

def test_profiler_categorical_detection():
    df = pd.DataFrame({
        "cat_col": ["A", "B", "A", "B", "C", "A"]
    })
    profile = profile_dataframe(df)
    assert "cat_col" in profile.categorical_columns
    cat_prof = next(c for c in profile.columns if c.name == "cat_col")
    assert cat_prof.semantic_type == "categorical"
    assert cat_prof.unique_count == 3
    assert cat_prof.top_values[0] == "A"

def test_profiler_date_detection():
    df = pd.DataFrame({
        "raw_datetime": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03"]),
        "str_dates": ["2026-01-01", "2026-01-02", "2026-01-03"],
        "year_col": [2020, 2021, 2022],
        "normal_nums": [1, 2, 3]
    })
    profile = profile_dataframe(df)
    assert "raw_datetime" in profile.date_columns
    assert "str_dates" in profile.date_columns
    assert "year_col" in profile.date_columns
    assert "normal_nums" not in profile.date_columns

def test_profiler_missing_values_and_empty():
    df = pd.DataFrame({
        "with_nulls": [1, None, 3, None, 5],
        "all_nulls": [None, None, None, None, None]
    })
    profile = profile_dataframe(df)
    
    nulls_prof = next(c for c in profile.columns if c.name == "with_nulls")
    assert nulls_prof.nullable
    assert nulls_prof.null_count == 2
    assert nulls_prof.null_percentage == 0.4
    
    empty_prof = next(c for c in profile.columns if c.name == "all_nulls")
    assert empty_prof.nullable
    assert empty_prof.null_count == 5
    assert empty_prof.null_percentage == 1.0
    assert empty_prof.unique_count == 0

def test_profiler_boolean_columns():
    df = pd.DataFrame({
        "bool_col": [True, False, True, False, True],
        "zero_one_col": [0, 1, 0, 0, 1],
        "str_bool": ["true", "false", "true", "true", "false"]
    })
    profile = profile_dataframe(df)
    for col in ["bool_col", "zero_one_col", "str_bool"]:
        prof = next(c for c in profile.columns if c.name == col)
        assert prof.semantic_type == "boolean"

def test_mixed_data_handling():
    df = pd.DataFrame({
        "mixed": [1, "two", 3.0, "four", None]
    })
    profile = profile_dataframe(df)
    prof = next(c for c in profile.columns if c.name == "mixed")
    # Low cardinality (4 unique non-nulls out of 4 non-null values) -> text or categorical
    assert prof.semantic_type in ["categorical", "text"]

def test_profile_serialization():
    df = pd.DataFrame({
        "date_col": pd.to_datetime(["2026-08-14"]),
        "num_col": [42],
        "cat_col": ["test"]
    })
    profile = profile_dataframe(df)
    
    # Serialize to dictionary using Pydantic
    p_dict = profile.model_dump()
    
    # Assert it is fully JSON-serializable without raising errors
    try:
        json_str = json.dumps(p_dict)
        deserialized = json.loads(json_str)
        assert deserialized["row_count"] == 1
        assert len(deserialized["columns"]) == 3
    except TypeError as e:
        pytest.fail(f"Serialization failed due to non-serializable type: {str(e)}")
