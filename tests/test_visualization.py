# Unit tests for Plotly chart generator layer
import pytest
import pandas as pd
from src.models import AnalysisPlan, NormalizedResult
from src.visualization.charts import create_visualization

@pytest.fixture
def scalar_result() -> NormalizedResult:
    return NormalizedResult(
        result_type="scalar", scalar=1525650.0, row_count=1, display_text="1525650.0"
    )

@pytest.fixture
def table_result() -> NormalizedResult:
    return NormalizedResult(
        result_type="table",
        table=[
            {"region": "North", "revenue": 455225.0},
            {"region": "West", "revenue": 407582.0}
        ],
        columns=["region", "revenue"],
        row_count=2,
        display_text="North: 455225, West: 407582"
    )

def test_scalar_produces_no_chart(scalar_result):
    plan = AnalysisPlan(
        question="What is total revenue?", intent="sum", interpretation="sum",
        columns_used=["revenue"], calculation="df['revenue'].sum()",
        generated_code="result = df['revenue'].sum()", status="SUCCESS",
        visualization="none", reasoning_summary="total"
    )
    fig = create_visualization(plan, scalar_result)
    assert fig is None

def test_ranking_produces_horizontal_bar(table_result):
    plan = AnalysisPlan(
        question="Which region?", intent="rank", interpretation="rank",
        columns_used=["region", "revenue"], calculation="...",
        generated_code="...", status="SUCCESS",
        visualization="horizontal_bar", reasoning_summary="ranking"
    )
    fig = create_visualization(plan, table_result)
    assert fig is not None
    assert fig.layout.title.text == "revenue by region"

def test_category_comparison_produces_bar(table_result):
    plan = AnalysisPlan(
        question="Which region?", intent="compare", interpretation="compare",
        columns_used=["region", "revenue"], calculation="...",
        generated_code="...", status="SUCCESS",
        visualization="bar", reasoning_summary="comparison"
    )
    fig = create_visualization(plan, table_result)
    assert fig is not None
    assert fig.layout.title.text == "revenue by region"

def test_time_series_produces_line():
    ts_result = NormalizedResult(
        result_type="table",
        table=[
            {"date": "2025-01-01", "revenue": 1000.0},
            {"date": "2025-01-02", "revenue": 1200.0}
        ],
        columns=["date", "revenue"],
        row_count=2,
        display_text="trend"
    )
    plan = AnalysisPlan(
        question="Trend?", intent="trend", interpretation="trend",
        columns_used=["date", "revenue"], calculation="...",
        generated_code="...", status="SUCCESS",
        visualization="line", reasoning_summary="trend line"
    )
    fig = create_visualization(plan, ts_result)
    assert fig is not None
    assert fig.layout.title.text == "revenue over date"

def test_two_numeric_columns_produces_scatter():
    scatter_res = NormalizedResult(
        result_type="table",
        table=[
            {"units_sold": 10.0, "revenue": 1000.0},
            {"units_sold": 20.0, "revenue": 2000.0}
        ],
        columns=["units_sold", "revenue"],
        row_count=2,
        display_text="scatter"
    )
    plan = AnalysisPlan(
        question="Scatter?", intent="scatter", interpretation="scatter",
        columns_used=["units_sold", "revenue"], calculation="...",
        generated_code="...", status="SUCCESS",
        visualization="scatter", reasoning_summary="scatter"
    )
    fig = create_visualization(plan, scatter_res)
    assert fig is not None
    assert fig.layout.title.text == "revenue vs units_sold"

def test_unsupported_result_returns_none():
    res = NormalizedResult(
        result_type="empty", scalar=None, row_count=0, display_text="empty"
    )
    plan = AnalysisPlan(
        question="Empty?", intent="empty", interpretation="empty",
        columns_used=[], calculation="...", generated_code="...",
        status="SUCCESS", visualization="bar", reasoning_summary="empty"
    )
    fig = create_visualization(plan, res)
    assert fig is None

def test_empty_result_returns_none(table_result):
    table_result.table = []
    plan = AnalysisPlan(
        question="Empty?", intent="empty", interpretation="empty",
        columns_used=[], calculation="...", generated_code="...",
        status="SUCCESS", visualization="bar", reasoning_summary="empty"
    )
    fig = create_visualization(plan, table_result)
    assert fig is None

def test_invalid_visualization_type_fallback(table_result):
    # Invalid visualization format e.g. "pie"
    plan = AnalysisPlan(
        question="Compare?", intent="compare", interpretation="compare",
        columns_used=["region", "revenue"], calculation="...",
        generated_code="...", status="SUCCESS",
        visualization="pie", reasoning_summary="pie chart"
    )
    fig = create_visualization(plan, table_result)
    # Should safely fallback to a default bar chart or line chart, not fail
    assert fig is not None
