# Unit tests for structured explanation generation and fallback triggers
import pytest
import pandas as pd
from unittest.mock import MagicMock, patch
from src.agent.answer_generator import AnswerGenerator, LLMAnswerResponse
from src.models import AnalysisPlan, ExecutionResult, NormalizedResult

@pytest.fixture
def dummy_plan() -> AnalysisPlan:
    return AnalysisPlan(
        question="What is total revenue?",
        intent="sum revenue",
        interpretation="Sum of all records in 'revenue' column.",
        columns_used=["revenue"],
        calculation="df['revenue'].sum()",
        generated_code="result = df['revenue'].sum()",
        reasoning_summary="Sum of revenue.",
        status="SUCCESS"
    )

@patch("src.agent.answer_generator.OpenAI")
def test_answer_generation_success(mock_openai, dummy_plan):
    # Mock successful LLM structured explanation response
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    mock_response = LLMAnswerResponse(
        answer="Total revenue was $1,525,650.",
        calculation_summary="Sum of revenue.",
        key_values=["1525650"],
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
    
    res = generator.generate_explanation("What is total revenue?", dummy_plan, norm_res, exec_res)
    assert res.success
    assert "1,525,650" in res.answer
    assert res.error is None

@patch("src.agent.answer_generator.OpenAI")
def test_answer_generation_grounding_rejects_hallucination(mock_openai, dummy_plan):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    # LLM returns a hallucinated number not present in the execution output (1999999)
    mock_response = LLMAnswerResponse(
        answer="Total revenue was $1,999,999.",
        calculation_summary="Sum of revenue.",
        key_values=["1999999"],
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
    
    res = generator.generate_explanation("What is total revenue?", dummy_plan, norm_res, exec_res)
    # The system must reject the ungrounded numerical value and trigger the fallback answer
    assert res.success
    # The fallback contains the correct execution number, NOT the hallucinated one
    assert "1525650" in res.answer
    assert "1999999" not in res.answer

@patch("src.agent.answer_generator.OpenAI")
def test_answer_generation_llm_unavailable(mock_openai, dummy_plan):
    # LLM is unavailable or raises an exception
    mock_openai.side_effect = Exception("Service Unavailable")
    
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
    
    res = generator.generate_explanation("What is total revenue?", dummy_plan, norm_res, exec_res)
    # Falls back gracefully to deterministic answer
    assert res.success
    assert "1525650" in res.answer

@patch("src.agent.answer_generator.OpenAI")
def test_answer_generation_malformed_response(mock_openai, dummy_plan):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = None
    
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
    
    res = generator.generate_explanation("What is total revenue?", dummy_plan, norm_res, exec_res)
    assert res.success
    assert "1525650" in res.answer

def test_answer_generation_empty_result(dummy_plan):
    exec_res = ExecutionResult(
        success=True, result_type="empty", result=None,
        execution_time_ms=1.0, rows_processed=1000, columns_used=["revenue"]
    )
    norm_res = NormalizedResult(
        result_type="empty", scalar=None, row_count=0,
        display_text="Empty"
    )
    
    generator = AnswerGenerator()
    res = generator.generate_explanation("What is total revenue?", dummy_plan, norm_res, exec_res)
    assert not res.success
    assert res.error == "NO_RESULT"

def test_answer_generation_failed_execution(dummy_plan):
    exec_res = ExecutionResult(
        success=False, result_type="empty", result=None,
        execution_time_ms=1.0, rows_processed=1000, columns_used=["revenue"],
        error_code="EXECUTION_FAILED", error_message="ZeroDivisionError"
    )
    norm_res = NormalizedResult(
        result_type="empty", scalar=None, row_count=0,
        display_text="Error"
    )
    
    generator = AnswerGenerator()
    res = generator.generate_explanation("What is total revenue?", dummy_plan, norm_res, exec_res)
    assert not res.success
    assert res.error == "EXECUTION_FAILED"
