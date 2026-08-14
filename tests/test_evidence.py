# Unit tests for evidence representation and verification layers
import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from src.ui.components import render_supporting_table, format_display_number, MAX_DISPLAY_ROWS
from src.models import NormalizedResult, ExecutionResult

def test_format_display_number():
    # Ints
    assert format_display_number(1525650) == "1,525,650"
    # Floats
    assert format_display_number(1525.65) == "1,525.65"
    assert format_display_number(0.302) == "0.302"
    # Edge values
    assert format_display_number(float("nan")) == "NaN"
    assert format_display_number(float("inf")) == "Infinity"
    assert format_display_number(None) == "None"

@patch("src.ui.components.st")
def test_render_supporting_table_scalar(mock_st):
    res = NormalizedResult(
        result_type="scalar", scalar=1525650.0, row_count=1, display_text="1525650.0"
    )
    render_supporting_table(res)
    mock_st.metric.assert_called_once_with(label="Computed Value", value="1,525,650")

@patch("src.ui.components.st")
def test_render_supporting_table_dataframe(mock_st):
    res = NormalizedResult(
        result_type="table",
        table=[
            {"region": "North", "revenue": 455225.0},
            {"region": "West", "revenue": 407582.0}
        ],
        columns=["region", "revenue"],
        row_count=2,
        display_text="table"
    )
    render_supporting_table(res)
    mock_st.dataframe.assert_called_once()
    
    # Extract the DataFrame argument passed to st.dataframe
    args, kwargs = mock_st.dataframe.call_args
    passed_df = args[0]
    assert passed_df.shape == (2, 2)
    assert passed_df.iloc[0]["revenue"] == "455,225"
    assert passed_df.iloc[1]["revenue"] == "407,582"

@patch("src.ui.components.st")
def test_render_supporting_table_display_cap(mock_st):
    # Setup table with 60 records (larger than cap 50)
    records = [{"id": i, "val": i * 10} for i in range(60)]
    res = NormalizedResult(
        result_type="table",
        table=records,
        columns=["id", "val"],
        row_count=60,
        display_text="large table"
    )
    render_supporting_table(res)
    
    # Assert cap notice is displayed
    mock_st.info.assert_called_once_with("Showing first 50 of 60 result rows.")
    
    args, kwargs = mock_st.dataframe.call_args
    passed_df = args[0]
    # Check that display is capped at exactly 50 rows
    assert len(passed_df) == 50

@patch("src.ui.components.st")
def test_render_supporting_table_failed_computation(mock_st):
    # Verify failed or empty execution result produces warning/info, no table
    res = NormalizedResult(
        result_type="empty", scalar=None, row_count=0, display_text="empty"
    )
    render_supporting_table(res)
    mock_st.warning.assert_called_once_with("No data values available.")
    mock_st.dataframe.assert_not_called()
