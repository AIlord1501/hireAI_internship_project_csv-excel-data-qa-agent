# Unit tests verifying strict numerical grounding and anti-hallucination policies
import pytest
import pandas as pd
from unittest.mock import MagicMock, patch
from src.agent.answer_generator import AnswerGenerator, LLMAnswerResponse, extract_numbers_from_str
from src.models import AnalysisPlan, ExecutionResult, NormalizedResult

@pytest.fixture
def group_plan() -> AnalysisPlan:
    return AnalysisPlan(
        question="Which region generated the most revenue?",
        intent="groupby region sum revenue sort descending",
        interpretation="Sum of revenue grouped by region sorted descending.",
        columns_used=["region", "revenue"],
        group_by=["region"],
        aggregation="sum",
        calculation="df.groupby('region')['revenue'].sum().sort_values(ascending=False)",
        generated_code="result = df.groupby('region')['revenue'].sum().sort_values(ascending=False)",
        reasoning_summary="Aggregate by region.",
        status="SUCCESS"
    )

@patch("src.agent.answer_generator.OpenAI")
def test_antihallucination_series_grouping_success(mock_openai, group_plan):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    # Mock clean correct response referencing only existing values (455225)
    mock_response = LLMAnswerResponse(
        answer="North generated the most revenue with 455225.",
        calculation_summary="Highest region.",
        key_values=["North", "455225"],
        caveats=[]
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = mock_response
    
    raw_series = pd.Series([455225.0, 407582.0], index=["North", "West"])
    exec_res = ExecutionResult(
        success=True, result_type="series", result=raw_series,
        execution_time_ms=1.0, rows_processed=1000, columns_used=["region", "revenue"]
    )
    norm_res = NormalizedResult(
        result_type="table",
        table=[{"index": "North", "value": 455225.0}, {"index": "West", "value": 407582.0}],
        columns=["index", "value"],
        row_count=2,
        display_text="North: 455225, West: 407582",
        numeric_values=[455225.0, 407582.0]
    )
    
    generator = AnswerGenerator()
    generator.api_key = "test-key"
    
    res = generator.generate_explanation("Which region generated the most revenue?", group_plan, norm_res, exec_res)
    assert res.success
    assert res.answer == "North generated the most revenue with 455225."

@patch("src.agent.answer_generator.OpenAI")
def test_antihallucination_rejects_unsupported_percentage(mock_openai, group_plan):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    # Mock response containing a hallucinated percentage (82.4%) not in execution results
    mock_response = LLMAnswerResponse(
        answer="North generated the most revenue with 455225, representing 82.4% of revenue.",
        calculation_summary="Highest region.",
        key_values=["North", "455225", "82.4%"],
        caveats=[]
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = mock_response
    
    raw_series = pd.Series([455225.0, 407582.0], index=["North", "West"])
    exec_res = ExecutionResult(
        success=True, result_type="series", result=raw_series,
        execution_time_ms=1.0, rows_processed=1000, columns_used=["region", "revenue"]
    )
    norm_res = NormalizedResult(
        result_type="table",
        table=[{"index": "North", "value": 455225.0}, {"index": "West", "value": 407582.0}],
        columns=["index", "value"],
        row_count=2,
        display_text="North: 455225, West: 407582",
        numeric_values=[455225.0, 407582.0]
    )
    
    generator = AnswerGenerator()
    generator.api_key = "test-key"
    
    res = generator.generate_explanation("Which region generated the most revenue?", group_plan, norm_res, exec_res)
    assert res.success
    # Must reject the ungrounded percentage and trigger the fallback format
    assert "82.4" not in res.answer
    assert "North" in res.answer
    assert "455225" in res.answer

@patch("src.agent.answer_generator.OpenAI")
def test_antihallucination_verifies_numerical_grounding_match_executor(mock_openai, group_plan):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    # The LLM outputs a hallucinated value (999999.0)
    mock_response = LLMAnswerResponse(
        answer="The calculated highest total is 999999.0.",
        calculation_summary="Highest total.",
        key_values=["999999.0"],
        caveats=[]
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = mock_response
    
    exec_res = ExecutionResult(
        success=True, result_type="scalar", result=1525650.0,
        execution_time_ms=1.0, rows_processed=1000, columns_used=["revenue"]
    )
    norm_res = NormalizedResult(
        result_type="scalar", scalar=1525650.0, row_count=1,
        display_text="1525650.0", numeric_values=[1525650.0]
    )
    
    generator = AnswerGenerator()
    generator.api_key = "test-key"
    
    res = generator.generate_explanation("What is total revenue?", group_plan, norm_res, exec_res)
    assert res.success
    
    # Crucial assertion proving that:
    # Final numerical answer == executor numerical result (not LLM-generated number!)
    numbers_in_answer = extract_numbers_from_str(res.answer)
    assert 1525650.0 in numbers_in_answer
    assert 999999.0 not in numbers_in_answer
