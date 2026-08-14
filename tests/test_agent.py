# Unit tests for the planning agent with LLM mocks
import pytest
from unittest.mock import MagicMock, patch
from src.agent.planner import Planner
from src.models import DatasetProfile, ColumnProfile, AnalysisPlan

@pytest.fixture
def dummy_profile() -> DatasetProfile:
    cols = [
        ColumnProfile(
            name="revenue", dtype="float64", semantic_type="numeric",
            nullable=False, null_count=0, null_percentage=0.0, unique_count=100,
            sample_values=[100.0, 200.0], min_value=10.0, max_value=1000.0
        ),
        ColumnProfile(
            name="region", dtype="object", semantic_type="categorical",
            nullable=False, null_count=0, null_percentage=0.0, unique_count=4,
            sample_values=["North", "South"], top_values=["North", "South"]
        ),
        ColumnProfile(
            name="date", dtype="object", semantic_type="date",
            nullable=False, null_count=0, null_percentage=0.0, unique_count=365,
            sample_values=["2025-01-01"], date_min="2025-01-01", date_max="2025-12-31"
        )
    ]
    return DatasetProfile(
        row_count=1000,
        column_count=3,
        columns=cols,
        date_columns=["date"],
        numeric_columns=["revenue"],
        categorical_columns=["region"],
        summary="Sales and region transactional data."
    )

@patch("src.agent.planner.OpenAI")
def test_plan_total_revenue(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_plan = AnalysisPlan(
        question="What is total revenue?",
        intent="Calculate sum of revenue",
        interpretation="Total sum of all records in the 'revenue' column.",
        columns_used=["revenue"],
        aggregation="sum",
        calculation="df['revenue'].sum()",
        generated_code="result = df['revenue'].sum()",
        reasoning_summary="Aggregate the sum of revenue.",
        status="SUCCESS"
    )
    
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_plan
    
    planner = Planner()
    # Temporarily set API key so planner doesn't fail key check
    planner.api_key = "test-key"
    
    plan = planner.generate_plan("What is total revenue?", dummy_profile)
    assert plan.status == "SUCCESS"
    assert plan.columns_used == ["revenue"]
    assert "sum" in plan.generated_code

@patch("src.agent.planner.OpenAI")
def test_plan_average(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_plan = AnalysisPlan(
        question="What is the average revenue?",
        intent="Calculate mean of revenue",
        interpretation="Mean value of 'revenue'.",
        columns_used=["revenue"],
        aggregation="mean",
        calculation="df['revenue'].mean()",
        generated_code="result = df['revenue'].mean()",
        reasoning_summary="Average of revenue.",
        status="SUCCESS"
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_plan
    
    planner = Planner()
    planner.api_key = "test-key"
    plan = planner.generate_plan("What is the average revenue?", dummy_profile)
    assert plan.aggregation == "mean"

@patch("src.agent.planner.OpenAI")
def test_plan_groupby_and_ranking(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_plan = AnalysisPlan(
        question="Which region had highest revenue?",
        intent="Group by region and sum revenue",
        interpretation="Aggregate revenue sum grouped by region sorted descending.",
        columns_used=["region", "revenue"],
        group_by=["region"],
        aggregation="sum",
        calculation="df.groupby('region')['revenue'].sum().sort_values(ascending=False)",
        generated_code="result = df.groupby('region')['revenue'].sum().sort_values(ascending=False)",
        reasoning_summary="Sum of revenue by region ranked highest to lowest.",
        status="SUCCESS"
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_plan
    
    planner = Planner()
    planner.api_key = "test-key"
    plan = planner.generate_plan("Which region had highest revenue?", dummy_profile)
    assert "groupby" in plan.generated_code
    assert plan.group_by == ["region"]

@patch("src.agent.planner.OpenAI")
def test_plan_filtering(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_plan = AnalysisPlan(
        question="What is the revenue for North?",
        intent="Filter region == North and sum revenue",
        interpretation="Revenue sum for rows where region is North.",
        columns_used=["region", "revenue"],
        filters=["region == 'North'"],
        aggregation="sum",
        calculation="df[df['region'] == 'North']['revenue'].sum()",
        generated_code="result = df[df['region'] == 'North']['revenue'].sum()",
        reasoning_summary="Filter to North region and sum revenue.",
        status="SUCCESS"
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_plan
    
    planner = Planner()
    planner.api_key = "test-key"
    plan = planner.generate_plan("What is the revenue for North?", dummy_profile)
    assert "North" in plan.generated_code

@patch("src.agent.planner.OpenAI")
def test_plan_time_comparison_and_growth(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_plan = AnalysisPlan(
        question="What is the revenue growth rate?",
        intent="Compare Q2 to Q1 revenue",
        interpretation="Revenue growth change rate.",
        columns_used=["revenue", "date"],
        time_operation="quarterly_pct_change",
        calculation="pct_growth",
        generated_code="result = 0.15",
        reasoning_summary="Calculate growth rate.",
        status="SUCCESS"
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_plan
    
    planner = Planner()
    planner.api_key = "test-key"
    plan = planner.generate_plan("What is the revenue growth rate?", dummy_profile)
    assert plan.time_operation == "quarterly_pct_change"

@patch("src.agent.planner.OpenAI")
def test_plan_unavailable_column(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_plan = AnalysisPlan(
        question="What is the cost?",
        intent="Inability to answer",
        interpretation="Requires 'cost' column which is missing.",
        columns_used=[],
        calculation="",
        generated_code="",
        reasoning_summary="Cannot answer because 'cost' column is not in the profile.",
        status="IMPOSSIBLE"
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_plan
    
    planner = Planner()
    planner.api_key = "test-key"
    plan = planner.generate_plan("What is the cost?", dummy_profile)
    assert plan.status == "IMPOSSIBLE"

@patch("src.agent.planner.OpenAI")
def test_plan_ambiguous_question(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_plan = AnalysisPlan(
        question="Show values",
        intent="Needs clarification",
        interpretation="Unclear what values are requested.",
        columns_used=[],
        calculation="",
        generated_code="",
        reasoning_summary="Ambiguous query. Please specify column or operation.",
        status="NEEDS_CLARIFICATION"
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_plan
    
    planner = Planner()
    planner.api_key = "test-key"
    plan = planner.generate_plan("Show values", dummy_profile)
    assert plan.status == "NEEDS_CLARIFICATION"

@patch("src.agent.planner.OpenAI")
def test_plan_malformed_response(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    # Simulate API failure / None returned from parse beta call
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = None
    
    planner = Planner()
    planner.api_key = "test-key"
    with pytest.raises(RuntimeError):
        planner.generate_plan("What is total revenue?", dummy_profile)
