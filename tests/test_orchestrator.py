# Unit tests for agent orchestrator pipeline using mocks
import pytest
import pandas as pd
from unittest.mock import MagicMock, patch
from src.agent.orchestrator import Orchestrator
from src.models import DatasetProfile, AnalysisPlan, ExecutionResult, AnswerResult, ColumnProfile

@pytest.fixture
def test_df() -> pd.DataFrame:
    return pd.DataFrame({
        "revenue": [100.0, 200.0],
        "region": ["North", "South"]
    })

@pytest.fixture
def dummy_profile() -> DatasetProfile:
    return DatasetProfile(
        row_count=2,
        column_count=2,
        columns=[
            ColumnProfile(
                name="revenue", dtype="float64", semantic_type="numeric",
                nullable=False, null_count=0, null_percentage=0.0, unique_count=2,
                sample_values=[100.0, 200.0]
            ),
            ColumnProfile(
                name="region", dtype="object", semantic_type="categorical",
                nullable=False, null_count=0, null_percentage=0.0, unique_count=2,
                sample_values=["North", "South"]
            )
        ],
        date_columns=[],
        numeric_columns=["revenue"],
        categorical_columns=["region"],
        summary="dummy"
    )

@patch("src.agent.orchestrator.Planner.generate_plan")
@patch("src.agent.orchestrator.execute_code")
def test_orchestrator_success(mock_execute, mock_generate_plan, test_df, dummy_profile):
    # Mock planning stage
    mock_plan = AnalysisPlan(
        question="What is total revenue?",
        intent="Calculate sum of revenue",
        interpretation="Sum of all records in the 'revenue' column.",
        columns_used=["revenue"],
        calculation="df['revenue'].sum()",
        generated_code="result = df['revenue'].sum()",
        reasoning_summary="Aggregate the sum of revenue.",
        status="SUCCESS"
    )
    mock_generate_plan.return_value = mock_plan
    
    # Mock execution stage returning actual calculation result
    mock_exec_res = ExecutionResult(
        success=True,
        result_type="scalar",
        result=300.0,
        execution_time_ms=5.0,
        rows_processed=2,
        columns_used=["revenue"]
    )
    mock_execute.return_value = mock_exec_res
    
    orch = Orchestrator()
    res = orch.answer_question("What is total revenue?", test_df, dummy_profile)
    
    assert res.success
    # The output must prove numerical result originates from the executor
    assert res.execution.result == 300.0
    assert res.supporting_table == [{"scalar": 300.0}] or res.supporting_table is None
    assert res.computation_code == "result = df['revenue'].sum()"
    assert res.columns_used == ["revenue"]
    assert res.error is None

@patch("src.agent.orchestrator.Planner.generate_plan")
def test_orchestrator_planner_failure(mock_generate_plan, test_df, dummy_profile):
    mock_generate_plan.side_effect = Exception("OpenAI Connection Timeout")
    
    orch = Orchestrator()
    res = orch.answer_question("What is total revenue?", test_df, dummy_profile)
    
    assert not res.success
    assert res.error == "PLANNING_FAILED"

@patch("src.agent.orchestrator.Planner.generate_plan")
def test_orchestrator_validator_failure(mock_generate_plan, test_df, dummy_profile):
    # Mock a plan that generates dangerous/invalid code
    mock_plan = AnalysisPlan(
        question="What is total revenue?",
        intent="List files",
        interpretation="Try to run shell command.",
        columns_used=[],
        calculation="",
        generated_code="import os\nresult = os.listdir('.')",
        reasoning_summary="Run listdir.",
        status="SUCCESS"
    )
    mock_generate_plan.return_value = mock_plan
    
    orch = Orchestrator()
    res = orch.answer_question("What is total revenue?", test_df, dummy_profile)
    
    assert not res.success
    assert res.error == "INVALID_CODE"

@patch("src.agent.orchestrator.Planner.generate_plan")
@patch("src.agent.orchestrator.execute_code")
def test_orchestrator_execution_failure(mock_execute, mock_generate_plan, test_df, dummy_profile):
    mock_plan = AnalysisPlan(
        question="Revenue",
        intent="Revenue",
        interpretation="Revenue",
        columns_used=["revenue"],
        calculation="",
        generated_code="result = df['revenue'].sum()",
        reasoning_summary="Sum",
        status="SUCCESS"
    )
    mock_generate_plan.return_value = mock_plan
    
    # Simulate pandas division by zero or KeyError execution error
    mock_exec_res = ExecutionResult(
        success=False,
        result_type="empty",
        result=None,
        execution_time_ms=2.0,
        rows_processed=2,
        columns_used=["revenue"],
        error_code="EXECUTION_FAILED",
        error_message="KeyError: 'revenue'"
    )
    mock_execute.return_value = mock_exec_res
    
    orch = Orchestrator()
    res = orch.answer_question("Revenue", test_df, dummy_profile)
    
    assert not res.success
    assert res.error == "EXECUTION_FAILED"

@patch("src.agent.orchestrator.Planner.generate_plan")
@patch("src.agent.orchestrator.execute_code")
def test_orchestrator_timeout(mock_execute, mock_generate_plan, test_df, dummy_profile):
    mock_plan = AnalysisPlan(
        question="Revenue",
        intent="Revenue",
        interpretation="Revenue",
        columns_used=["revenue"],
        calculation="",
        generated_code="result = df['revenue'].sum()",
        reasoning_summary="Sum",
        status="SUCCESS"
    )
    mock_generate_plan.return_value = mock_plan
    
    mock_exec_res = ExecutionResult(
        success=False,
        result_type="empty",
        result=None,
        execution_time_ms=1000.0,
        rows_processed=2,
        columns_used=["revenue"],
        error_code="TIMEOUT",
        error_message="Execution timeout limits exceeded."
    )
    mock_execute.return_value = mock_exec_res
    
    orch = Orchestrator()
    res = orch.answer_question("Revenue", test_df, dummy_profile)
    
    assert not res.success
    assert res.error == "TIMEOUT"

@patch("src.agent.orchestrator.Planner.generate_plan")
@patch("src.agent.orchestrator.execute_code")
def test_orchestrator_missing_result(mock_execute, mock_generate_plan, test_df, dummy_profile):
    mock_plan = AnalysisPlan(
        question="Revenue",
        intent="Revenue",
        interpretation="Revenue",
        columns_used=["revenue"],
        calculation="",
        generated_code="result = df['revenue'].sum()",
        reasoning_summary="Sum",
        status="SUCCESS"
    )
    mock_generate_plan.return_value = mock_plan
    
    # Execute succeeds but returns None / empty rows
    mock_exec_res = ExecutionResult(
        success=True,
        result_type="empty",
        result=None,
        execution_time_ms=1.0,
        rows_processed=2,
        columns_used=["revenue"]
    )
    mock_execute.return_value = mock_exec_res
    
    orch = Orchestrator()
    res = orch.answer_question("Revenue", test_df, dummy_profile)
    
    assert not res.success
    assert res.error == "NO_RESULT"

@patch("src.agent.orchestrator.Planner.generate_plan")
@patch("src.agent.orchestrator.execute_code")
def test_orchestrator_progress_callback(mock_execute, mock_generate_plan, test_df, dummy_profile):
    mock_plan = AnalysisPlan(
        question="What is total revenue?",
        intent="Calculate sum of revenue",
        interpretation="Sum of all records in the 'revenue' column.",
        columns_used=["revenue"],
        calculation="df['revenue'].sum()",
        generated_code="result = df['revenue'].sum()",
        reasoning_summary="Aggregate the sum of revenue.",
        status="SUCCESS"
    )
    mock_generate_plan.return_value = mock_plan
    
    mock_exec_res = ExecutionResult(
        success=True,
        result_type="scalar",
        result=300.0,
        execution_time_ms=5.0,
        rows_processed=2,
        columns_used=["revenue"]
    )
    mock_execute.return_value = mock_exec_res
    
    stages = []
    def track_progress(stage):
        stages.append(stage)
        
    orch = Orchestrator()
    res = orch.answer_question("What is total revenue?", test_df, dummy_profile, progress_callback=track_progress)
    
    assert res.success
    assert "Understanding question" in stages
    assert "Planning computation" in stages
    assert "Validating computation" in stages
    assert "Running calculation" in stages
    assert "Preparing answer" in stages

