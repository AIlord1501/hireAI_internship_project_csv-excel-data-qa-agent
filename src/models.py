# Models module containing data models for schema, execution, and Q&A representation
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class ColumnProfile(BaseModel):
    """Detailed profile of a single column."""
    name: str
    dtype: str
    semantic_type: str  # numeric, categorical, date, boolean, text
    nullable: bool
    null_count: int
    null_percentage: float
    unique_count: int
    sample_values: List[Any]
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    mean_value: Optional[float] = None
    median_value: Optional[float] = None
    top_values: Optional[List[Any]] = None
    date_min: Optional[str] = None
    date_max: Optional[str] = None

class DataQualityIssue(BaseModel):
    """Represents a single data quality warning."""
    column: Optional[str] = None
    issue_type: str
    severity: str
    affected_rows: int
    percentage: float
    message: str

class DataQualityReport(BaseModel):
    """Collection of data quality issues and overall status."""
    issues: List[DataQualityIssue]
    overall_status: str

class DatasetProfile(BaseModel):
    """Profile of the entire dataset structure."""
    row_count: int
    column_count: int
    columns: List[ColumnProfile]
    date_columns: List[str]
    numeric_columns: List[str]
    categorical_columns: List[str]
    summary: str
    data_quality: Optional[DataQualityReport] = None


class AnalysisPlan(BaseModel):
    """Structured conversion plan representing user intent."""
    question: str
    intent: str
    interpretation: str
    columns_used: List[str]
    filters: Optional[List[str]] = None
    group_by: Optional[List[str]] = None
    aggregation: Optional[str] = None
    time_operation: Optional[str] = None
    calculation: str
    generated_code: str
    visualization: Optional[str] = None
    reasoning_summary: str  # Concise, user-facing summary explanation
    status: str = "SUCCESS" # e.g. "SUCCESS", "NEEDS_CLARIFICATION", "IMPOSSIBLE"

class ExecutionResult(BaseModel):
    """Results from code execution engine."""
    success: bool
    result_type: str  # e.g., 'scalar', 'table', 'empty'
    result: Any       # Raw results dictionary, number, or list
    execution_time_ms: float
    rows_processed: int
    columns_used: List[str]
    error_code: Optional[str] = None
    error_message: Optional[str] = None

class NormalizedResult(BaseModel):
    """Standardized result format for visualization and display."""
    result_type: str
    scalar: Optional[Any] = None
    table: Optional[List[Dict[str, Any]]] = None
    columns: Optional[List[str]] = None
    row_count: int
    display_text: str
    numeric_values: Optional[List[float]] = None

class QuestionIntent(BaseModel):
    """Structured classification of user question intent, ambiguity, and capabilities support."""
    status: str  # READY, NEEDS_CLARIFICATION, UNSUPPORTED
    interpretation: str
    ambiguity_reason: Optional[str] = None
    clarification_question: Optional[str] = None
    suggested_options: List[str] = []

class AnswerResult(BaseModel):
    """Final output response structure of the agent Q&A workflow."""
    success: bool
    answer: str
    calculation_summary: str
    columns_used: List[str]
    supporting_table: Optional[List[Dict[str, Any]]] = None
    visualization_type: Optional[str] = None
    computation_code: str
    execution: Optional[ExecutionResult] = None
    error: Optional[str] = None
    key_values: Optional[List[str]] = None
    caveats: Optional[List[str]] = None
    interpretation: Optional[str] = None
    clarification_question: Optional[str] = None
    suggested_options: Optional[List[str]] = None

