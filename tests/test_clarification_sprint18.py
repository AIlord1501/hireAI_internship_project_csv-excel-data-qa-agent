import pytest
import pandas as pd
from unittest.mock import MagicMock, patch
import streamlit as st

from src.agent.intent_analyzer import IntentAnalyzer
from src.agent.orchestrator import Orchestrator
from src.models import DatasetProfile, ColumnProfile, QuestionIntent, AnswerResult, AnalysisPlan
from src.ui.state import initialize_state

@pytest.fixture
def dummy_profile() -> DatasetProfile:
    cols = [
        ColumnProfile(
            name="revenue", dtype="float64", semantic_type="numeric",
            nullable=False, null_count=0, null_percentage=0.0, unique_count=100,
            sample_values=[100.0, 200.0], min_value=10.0, max_value=1000.0
        ),
        ColumnProfile(
            name="profit", dtype="float64", semantic_type="numeric",
            nullable=False, null_count=0, null_percentage=0.0, unique_count=100,
            sample_values=[50.0, 100.0], min_value=5.0, max_value=500.0
        ),
        ColumnProfile(
            name="units_sold", dtype="int64", semantic_type="numeric",
            nullable=False, null_count=0, null_percentage=0.0, unique_count=50,
            sample_values=[5, 10], min_value=1.0, max_value=100.0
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
        column_count=5,
        columns=cols,
        date_columns=["date"],
        numeric_columns=["revenue", "profit", "units_sold"],
        categorical_columns=["region"],
        summary="Sales, profit, and region transactional data."
    )

@pytest.fixture
def dummy_df() -> pd.DataFrame:
    return pd.DataFrame({
        "revenue": [100.0, 200.0],
        "profit": [50.0, 100.0],
        "units_sold": [5, 10],
        "region": ["North", "South"],
        "date": ["2025-01-01", "2025-01-02"]
    })

# 1. Clear aggregation -> returns READY
@patch("src.agent.intent_analyzer.OpenAI")
def test_intent_analyzer_ready_aggregation(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_intent = QuestionIntent(
        status="READY",
        interpretation="Calculate total sum of revenue column."
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_intent
    
    analyzer = IntentAnalyzer()
    analyzer.api_key = "test-key"
    
    intent = analyzer.analyze_intent("What is the total revenue?", dummy_profile)
    assert intent.status == "READY"
    assert "revenue" in intent.interpretation

# 2. Clear ranking -> returns READY
@patch("src.agent.intent_analyzer.OpenAI")
def test_intent_analyzer_ready_ranking(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_intent = QuestionIntent(
        status="READY",
        interpretation="Find region with highest total profit."
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_intent
    
    analyzer = IntentAnalyzer()
    analyzer.api_key = "test-key"
    
    intent = analyzer.analyze_intent("Which region generated the most profit?", dummy_profile)
    assert intent.status == "READY"

# 3. Ambiguous metric -> returns NEEDS_CLARIFICATION
@patch("src.agent.intent_analyzer.OpenAI")
def test_intent_analyzer_needs_clarification_metric(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_intent = QuestionIntent(
        status="NEEDS_CLARIFICATION",
        interpretation="Find best performance, but metric is not specified.",
        ambiguity_reason="The term 'performed best' is ambiguous because there are multiple numeric metrics: revenue, profit, and units sold.",
        clarification_question="What metric would you like to compare?",
        suggested_options=["Revenue", "Profit", "Units sold"]
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_intent
    
    analyzer = IntentAnalyzer()
    analyzer.api_key = "test-key"
    
    intent = analyzer.analyze_intent("What performed best?", dummy_profile)
    assert intent.status == "NEEDS_CLARIFICATION"
    assert "metric" in intent.clarification_question
    assert "Revenue" in intent.suggested_options

# 4. Ambiguous entity -> returns NEEDS_CLARIFICATION
@patch("src.agent.intent_analyzer.OpenAI")
def test_intent_analyzer_needs_clarification_entity(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_intent = QuestionIntent(
        status="NEEDS_CLARIFICATION",
        interpretation="Vague request about accounts.",
        ambiguity_reason="Vague entity filter request.",
        clarification_question="Which type of accounts do you want to inspect?",
        suggested_options=["Active", "Inactive", "Pending"]
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_intent
    
    analyzer = IntentAnalyzer()
    analyzer.api_key = "test-key"
    
    intent = analyzer.analyze_intent("Show me details for accounts", dummy_profile)
    assert intent.status == "NEEDS_CLARIFICATION"

# 5. Unsupported forecasting -> returns UNSUPPORTED
@patch("src.agent.intent_analyzer.OpenAI")
def test_intent_analyzer_unsupported_forecasting(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_intent = QuestionIntent(
        status="UNSUPPORTED",
        interpretation="Forecasting and projections are not supported by this deterministic historical tool."
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_intent
    
    analyzer = IntentAnalyzer()
    analyzer.api_key = "test-key"
    
    intent = analyzer.analyze_intent("What will revenue be next year?", dummy_profile)
    assert intent.status == "UNSUPPORTED"

# 6. Missing required column -> returns UNSUPPORTED
@patch("src.agent.intent_analyzer.OpenAI")
def test_intent_analyzer_unsupported_missing_column(mock_openai, dummy_profile):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    expected_intent = QuestionIntent(
        status="UNSUPPORTED",
        interpretation="Column 'rating' is missing from the dataset."
    )
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = expected_intent
    
    analyzer = IntentAnalyzer()
    analyzer.api_key = "test-key"
    
    intent = analyzer.analyze_intent("Show average customer rating", dummy_profile)
    assert intent.status == "UNSUPPORTED"

# 7. Clarification formulation helper produces correct output
@patch("src.agent.intent_analyzer.OpenAI")
def test_formulate_clarified_question(mock_openai):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    mock_client.chat.completions.create.return_value.choices[0].message.content = "Which product performed best by revenue?"
    
    analyzer = IntentAnalyzer()
    analyzer.api_key = "test-key"
    
    clarified = analyzer.formulate_clarified_question(
        original_question="What performed best?",
        clarification_question="What metric would you like to compare?",
        selected_option="Revenue"
    )
    assert clarified == "Which product performed best by revenue?"

# 8. End-to-end Orchestrator handling of intent layer outputs
@patch("src.agent.orchestrator.IntentAnalyzer")
@patch("src.agent.orchestrator.Planner")
def test_orchestrator_routing_ready(mock_planner_cls, mock_analyzer_cls, dummy_df, dummy_profile):
    mock_analyzer = MagicMock()
    mock_analyzer_cls.return_value = mock_analyzer
    mock_planner = MagicMock()
    mock_planner_cls.return_value = mock_planner
    
    mock_analyzer.analyze_intent.return_value = QuestionIntent(
        status="READY",
        interpretation="Calculate total revenue"
    )
    
    # We must mock planner.generate_plan to return a dummy plan
    mock_planner.generate_plan.return_value = AnalysisPlan(
        question="What is total revenue?",
        intent="Sum of revenue",
        interpretation="Sum",
        columns_used=["revenue"],
        calculation="df['revenue'].sum()",
        generated_code="result = df['revenue'].sum()",
        reasoning_summary="Summed revenue",
        status="SUCCESS"
    )
    
    orchestrator = Orchestrator()
    res = orchestrator.answer_question("What is total revenue?", dummy_df, dummy_profile)
    
    # Ready runs normally, calls existing planner
    assert mock_analyzer.analyze_intent.called
    assert mock_planner.generate_plan.called
    assert res.success

@patch("src.agent.orchestrator.IntentAnalyzer")
@patch("src.agent.orchestrator.Planner")
def test_orchestrator_routing_clarification(mock_planner_cls, mock_analyzer_cls, dummy_df, dummy_profile):
    mock_analyzer = MagicMock()
    mock_analyzer_cls.return_value = mock_analyzer
    mock_planner = MagicMock()
    mock_planner_cls.return_value = mock_planner
    
    mock_analyzer.analyze_intent.return_value = QuestionIntent(
        status="NEEDS_CLARIFICATION",
        interpretation="Ambiguous best query",
        ambiguity_reason="Vague best performance metric",
        clarification_question="What metric would you like to compare?",
        suggested_options=["Revenue", "Profit"]
    )
    
    orchestrator = Orchestrator()
    res = orchestrator.answer_question("What performed best?", dummy_df, dummy_profile)
    
    # Should stop early, return NEEDS_CLARIFICATION details and not call planner
    assert mock_analyzer.analyze_intent.called
    assert not mock_planner.generate_plan.called
    assert res.error == "NEEDS_CLARIFICATION"
    assert res.clarification_question == "What metric would you like to compare?"
    assert res.suggested_options == ["Revenue", "Profit"]

@patch("src.agent.orchestrator.IntentAnalyzer")
@patch("src.agent.orchestrator.Planner")
def test_orchestrator_routing_unsupported(mock_planner_cls, mock_analyzer_cls, dummy_df, dummy_profile):
    mock_analyzer = MagicMock()
    mock_analyzer_cls.return_value = mock_analyzer
    mock_planner = MagicMock()
    mock_planner_cls.return_value = mock_planner
    
    mock_analyzer.analyze_intent.return_value = QuestionIntent(
        status="UNSUPPORTED",
        interpretation="Projections are not supported."
    )
    
    orchestrator = Orchestrator()
    res = orchestrator.answer_question("What will revenue be next year?", dummy_df, dummy_profile)
    
    # Should stop early, return UNSUPPORTED and not call planner
    assert mock_analyzer.analyze_intent.called
    assert not mock_planner.generate_plan.called
    assert res.error == "UNSUPPORTED"
    assert "not currently supported" in res.answer

# 9. Session State management
def test_session_state_initialization():
    mock_state = {}
    with patch.object(st, "session_state", mock_state):
        initialize_state()
        assert "clarification_state" in mock_state
        assert mock_state["clarification_state"] is None
        assert "auto_run" in mock_state
        assert mock_state["auto_run"] is False
