import pytest
import pandas as pd
import numpy as np
from unittest.mock import MagicMock, patch

from src.models import ColumnProfile, DatasetProfile, DataQualityIssue, DataQualityReport, AnswerResult, AnalysisPlan, ExecutionResult, NormalizedResult
from src.data.quality import generate_data_quality_report
from src.data.profiler import profile_dataframe
from src.agent.answer_generator import AnswerGenerator

@pytest.fixture
def clean_df() -> pd.DataFrame:
    return pd.DataFrame({
        "revenue": [100.0, 200.0, 300.0],
        "category": ["A", "B", "A"],
        "date": ["2026-01-01", "2026-01-02", "2026-01-03"]
    })

# Helper to generate dummy profiles
def make_dummy_profile(df: pd.DataFrame) -> DatasetProfile:
    return profile_dataframe(df)

# 1. No issues (clean DataFrame)
def test_quality_clean(clean_df):
    prof = make_dummy_profile(clean_df)
    report = generate_data_quality_report(clean_df, prof.columns)
    
    assert report.overall_status == "PASSED"
    assert len(report.issues) == 0

# 2. Missing numeric values
def test_quality_missing_numeric():
    df = pd.DataFrame({
        "val": [10.0, np.nan, 30.0]
    })
    prof = make_dummy_profile(df)
    report = generate_data_quality_report(df, prof.columns)
    
    issues = [i for i in report.issues if i.issue_type == "missing_values" and i.column == "val"]
    assert len(issues) == 1
    assert issues[0].affected_rows == 1
    assert issues[0].severity == "info"

# 3. Missing categorical values
def test_quality_missing_categorical():
    df = pd.DataFrame({
        "cat": ["A", None, "B"]
    })
    prof = make_dummy_profile(df)
    report = generate_data_quality_report(df, prof.columns)
    
    issues = [i for i in report.issues if i.issue_type == "missing_values" and i.column == "cat"]
    assert len(issues) == 1
    assert issues[0].affected_rows == 1

# 4. Duplicate rows
def test_quality_duplicates():
    df = pd.DataFrame({
        "id": [1, 1, 2],
        "val": ["A", "A", "B"]
    })
    prof = make_dummy_profile(df)
    report = generate_data_quality_report(df, prof.columns)
    
    dup_issues = [i for i in report.issues if i.issue_type == "duplicate_rows"]
    assert len(dup_issues) == 1
    assert dup_issues[0].affected_rows == 1
    assert dup_issues[0].percentage == float(1/3)

# 5. Invalid dates
def test_quality_invalid_dates():
    df = pd.DataFrame({
        "date": ["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04", "not-a-date"]
    })
    # Force profile to treat as date column
    prof = make_dummy_profile(df)
    
    # Check if the date column was correctly classified
    date_col = next(c for c in prof.columns if c.name == "date")
    assert date_col.semantic_type == "date"
    
    report = generate_data_quality_report(df, prof.columns)
    issues = [i for i in report.issues if i.issue_type == "invalid_dates" and i.column == "date"]
    assert len(issues) == 1
    assert issues[0].affected_rows == 1

# 6. Invalid numeric values
def test_quality_invalid_numeric():
    df = pd.DataFrame({
        "revenue": ["100", "thousand", "300"]
    })
    # Force profile to detect as numeric if it contains numeric strings
    # But because "thousand" is in there, determine_semantic_type or detect_date_column might change it.
    # We will build ColumnProfile manually to test invalid_numeric detection
    col = ColumnProfile(
        name="revenue", dtype="object", semantic_type="numeric",
        nullable=False, null_count=0, null_percentage=0.0, unique_count=3,
        sample_values=["100", "thousand", "300"]
    )
    report = generate_data_quality_report(df, [col])
    issues = [i for i in report.issues if i.issue_type == "invalid_numeric" and i.column == "revenue"]
    assert len(issues) == 1
    assert issues[0].affected_rows == 1

# 7. Empty column
def test_quality_empty_column():
    df = pd.DataFrame({
        "empty_col": [None, np.nan, None]
    })
    prof = make_dummy_profile(df)
    report = generate_data_quality_report(df, prof.columns)
    
    issues = [i for i in report.issues if i.issue_type == "empty_column" and i.column == "empty_col"]
    assert len(issues) == 1
    assert issues[0].severity == "critical"

# 8. High-null column
def test_quality_high_null():
    df = pd.DataFrame({
        "val": [1.0, None, None, 4.0, None]
    })
    prof = make_dummy_profile(df)
    report = generate_data_quality_report(df, prof.columns)
    
    issues = [i for i in report.issues if i.issue_type == "high_null_percentage" and i.column == "val"]
    assert len(issues) == 1
    assert issues[0].severity == "warning"

# 9. Relevant vs irrelevant warnings
@patch("src.agent.answer_generator.OpenAI")
def test_quality_relevant_warnings_integrated(mock_openai):
    mock_client = MagicMock()
    mock_openai.return_value = mock_client
    
    # Mock LLM response format
    mock_client.beta.chat.completions.parse.return_value.choices[0].message.parsed = MagicMock(
        answer="Average salary is $68,500.",
        calculation_summary="Mean of salary",
        key_values=["68500"],
        caveats=[]
    )
    
    # We have issues on 'salary' and 'irrelevant_col'
    issues = [
        DataQualityIssue(
            column="salary", issue_type="missing_values", severity="info",
            affected_rows=7, percentage=0.23, message="The salary column contains 7 missing values."
        ),
        DataQualityIssue(
            column="irrelevant_col", issue_type="high_null_percentage", severity="warning",
            affected_rows=20, percentage=0.8, message="High null values in irrelevant column."
        )
    ]
    report = DataQualityReport(issues=issues, overall_status="WARNING")
    
    plan = AnalysisPlan(
        question="What is the average salary?",
        intent="Average salary",
        interpretation="salary mean",
        columns_used=["salary"],
        calculation="",
        generated_code="result = df['salary'].mean()",
        reasoning_summary="Average of salary",
        status="SUCCESS"
    )
    
    norm_res = NormalizedResult(
        result_type="scalar", scalar=68500.0, table=None, row_count=1, display_text="68500"
    )
    exec_res = ExecutionResult(
        success=True, result_type="scalar", result=68500.0, execution_time_ms=1.5,
        rows_processed=30, columns_used=["salary"]
    )
    
    generator = AnswerGenerator()
    generator.api_key = "test-key"
    
    res = generator.generate_explanation("What is the average salary?", plan, norm_res, exec_res, report)
    
    # Grab user prompt passed to completions.parse
    called_args = mock_client.beta.chat.completions.parse.call_args[1]
    user_prompt_content = called_args["messages"][1]["content"]
    
    # Should contain salary warning, should NOT contain irrelevant column warning
    assert "The salary column contains 7 missing values." in user_prompt_content
    assert "High null values in irrelevant column." not in user_prompt_content
