# Unit tests for checking Pydantic contract model structures and serializability.
import json
from src.models import (
    ColumnProfile, DatasetProfile, AnalysisPlan,
    ExecutionResult, NormalizedResult, AnswerResult
)

def test_column_profile_validation():
    col = ColumnProfile(
        name="sales",
        dtype="float64",
        semantic_type="numeric",
        nullable=True,
        null_count=10,
        null_percentage=0.01,
        unique_count=500,
        sample_values=[100.5, 200.0, 300.2],
        min_value=5.0,
        max_value=1200.0,
        mean_value=450.0,
        median_value=400.0
    )
    assert col.name == "sales"
    assert col.date_min is None
    
    # Test JSON serialization
    serialized = col.model_dump_json()
    deserialized = json.loads(serialized)
    assert deserialized["min_value"] == 5.0

def test_dataset_profile_validation():
    col = ColumnProfile(
        name="date",
        dtype="object",
        semantic_type="date",
        nullable=False,
        null_count=0,
        null_percentage=0.0,
        unique_count=365,
        sample_values=["2025-01-01"],
        date_min="2025-01-01",
        date_max="2025-12-31"
    )
    profile = DatasetProfile(
        row_count=1000,
        column_count=1,
        columns=[col],
        date_columns=["date"],
        numeric_columns=[],
        categorical_columns=[],
        summary="A single date column test dataset."
    )
    assert len(profile.columns) == 1
    assert profile.date_columns == ["date"]
    
    # Test JSON serialization
    data = json.loads(profile.model_dump_json())
    assert data["summary"] == "A single date column test dataset."
    assert data["columns"][0]["date_min"] == "2025-01-01"

def test_analysis_plan_validation():
    plan = AnalysisPlan(
        question="What is the total revenue?",
        intent="Summarize column 'revenue'",
        interpretation="Sum of the 'revenue' column.",
        columns_used=["revenue"],
        filters=["date >= '2025-01-01'"],
        aggregation="sum",
        calculation="df['revenue'].sum()",
        generated_code="result = df['revenue'].sum()",
        reasoning_summary="Calculate total revenue sum for 2025."
    )
    assert plan.columns_used == ["revenue"]
    assert "revenue" in plan.calculation
    
    # Serialization
    serialized = plan.model_dump_json()
    assert '"aggregation":"sum"' in serialized

def test_execution_result_validation():
    res = ExecutionResult(
        success=True,
        result_type="scalar",
        result=1525.65,
        execution_time_ms=12.4,
        rows_processed=1000,
        columns_used=["revenue"]
    )
    assert res.success
    assert res.result == 1525.65
    
    # Serialization
    serialized = res.model_dump_json()
    assert '"result_type":"scalar"' in serialized

def test_normalized_result_validation():
    res = NormalizedResult(
        result_type="table",
        table=[{"region": "North", "profit": 5000.0}],
        columns=["region", "profit"],
        row_count=1,
        display_text="North region total profit is 5000.0.",
        numeric_values=[5000.0]
    )
    assert res.row_count == 1
    assert len(res.table) == 1
    
    # Serialization
    serialized = res.model_dump_json()
    assert '"numeric_values":[5000.0]' in serialized

def test_answer_result_validation():
    exec_res = ExecutionResult(
        success=True,
        result_type="scalar",
        result=500.0,
        execution_time_ms=5.0,
        rows_processed=100,
        columns_used=["profit"]
    )
    ans = AnswerResult(
        success=True,
        answer="The total profit is 500.0.",
        calculation_summary="Sum of profit column.",
        columns_used=["profit"],
        computation_code="result = df['profit'].sum()",
        execution=exec_res
    )
    assert ans.success
    assert ans.execution.result == 500.0
    
    # Serialization
    data = json.loads(ans.model_dump_json())
    assert data["execution"]["result"] == 500.0
