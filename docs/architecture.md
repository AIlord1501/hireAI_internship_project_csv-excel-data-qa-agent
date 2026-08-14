# Architecture & Component Design

The **CSV / Excel Data Q&A Agent** is an end-to-end analytical assistant designed to ingest tabular spreadsheets, interpret natural language questions, generate deterministic Pandas data manipulation code, validate and execute the code in a sandboxed Python execution environment, and present verifiable numerical answers with supporting data, charts, and computational evidence.

---

## High-Level Architecture Flow

```
[Uploaded CSV/XLSX] 
        │
        ▼
[1. File Loader] ──► [2. Dataset Profiler] 
                              │ (Schema & Summary)
                              ▼
                      [3. LLM Planner] ◄── [User Question]
                              │ (AnalysisPlan with Pandas Code)
                              ▼
                      [4. Code Validator] (AST Security Check)
                              │
                              ▼
                      [5. Sandboxed Executor] (Restricted Global/Local Context)
                              │ (ExecutionResult)
                              ▼
                      [6. Result Normalizer] (NormalizedResult: scalar/table)
                              │
        ┌─────────────────────┴─────────────────────┐
        ▼                                           ▼
[7. Answer Generator] (Grounding Check)    [8. Visualization Engine]
        │                                           │
        └─────────────────────┬─────────────────────┘
                              ▼
                [9. Evidence Layer & UI Display]
```

---

## Detailed Component Specifications

### 1. UI Layer (`src/ui/`, `app.py`)
- **Responsibility:** Provides an interactive Streamlit web dashboard for file uploads, sheet selection, schema viewing, dynamic question suggestions, execution progress tracking, prominent answer presentation, and computation evidence inspection.
- **Input:** User interactions (file upload bytes, sheet selection, text query, button triggers).
- **Output:** Rendered UI components, status badges, metric cards, Plotly charts, data preview grids, and expandable evidence containers.
- **Failure Modes:** Browser disconnections, session state desynchronization, unhandled rendering exceptions.

---

### 2. File Loader (`src/data/loader.py`)
- **Responsibility:** Ingests raw CSV and Excel (`.xlsx`) byte streams or files, parses workbook sheets, validates structure, and converts files into standard pandas `DataFrame` objects.
- **Input:** File path or uploaded file buffer (`io.BytesIO`), optional `sheet_name`.
- **Output:** `LoadResult(success: bool, dataframe: Optional[pd.DataFrame], error: Optional[str])`.
- **Failure Modes:** Unsupported file extension, corrupted file format, empty file, sheet name not found, Excel engine (`openpyxl`) parse error.

---

### 3. Dataset Profiler (`src/data/profiler.py`)
- **Responsibility:** Analyzes DataFrame structures to generate a rich schema profile, identifying row/column counts, semantic data types (numeric, categorical, date, text, boolean), null percentages, sample values, date ranges, and summary statistics.
- **Input:** `pd.DataFrame`.
- **Output:** `DatasetProfile(row_count: int, column_count: int, columns: List[ColumnProfile], date_columns: List[str], numeric_columns: List[str], categorical_columns: List[str], summary: str)`.
- **Failure Modes:** Memory pressure on large datasets, unexpected/mixed data types in object columns, date parsing ambiguity.

---

### 4. LLM Planner (`src/agent/planner.py`)
- **Responsibility:** Utilizes structured outputs from an LLM (OpenRouter / OpenAI) to translate natural language user questions and dataset profiles into a concrete `AnalysisPlan`. Identifies intent, required columns, filters, aggregations, and the exact Pandas calculation code.
- **Input:** `question: str`, `profile: DatasetProfile`.
- **Output:** `AnalysisPlan(question: str, intent: str, interpretation: str, columns_used: List[str], filters: Optional[List[str]], group_by: Optional[List[str]], aggregation: Optional[str], time_operation: Optional[str], calculation: str, generated_code: str, visualization: Optional[str], reasoning_summary: str, status: str)`.
- **Failure Modes:** Missing API key, LLM timeout or network disconnect, unparseable response schema, ambiguous question (`NEEDS_CLARIFICATION`), missing relevant columns (`IMPOSSIBLE`).

---

### 5. Code Validator (`src/execution/validator.py`)
- **Responsibility:** Performs Abstract Syntax Tree (AST) inspection on LLM-generated Python code before execution to guarantee safety and compliance with sandboxing rules.
- **Input:** `generated_code: str`.
- **Output:** `ValidationResult(valid: bool, errors: List[str])`.
- **Failure Modes:** Disallowed Python imports (`import os`, `import sys`, `import requests`), prohibited builtin invocations (`eval`, `exec`, `open`, `__import__`), file system/network access attempts, syntax errors.

---

### 6. Sandboxed Executor (`src/execution/executor.py`)
- **Responsibility:** Executes validated Python code within an isolated execution dictionary providing only the active dataset (`df`), `pd`, and `np`. Enforces a strict execution timeout (default 30 seconds).
- **Input:** `code: str`, `dataframe: pd.DataFrame`, `timeout_seconds: float`.
- **Output:** `ExecutionResult(success: bool, result_type: str, result: Any, execution_time_ms: float, rows_processed: int, columns_used: List[str], error_code: Optional[str], error_message: Optional[str])`.
- **Failure Modes:** Execution timeout, runtime runtime KeyError / ValueError / ZeroDivisionError, infinite loops, memory exhaustion.

---

### 7. Result Normalizer (`src/execution/normalizer.py`)
- **Responsibility:** Standardizes heterogeneous calculation results (scalars, Series, DataFrames, lists, dictionaries, single-element tables) into a consistent contract format for downstream visualization and display.
- **Input:** `ExecutionResult`.
- **Output:** `NormalizedResult(result_type: str, scalar: Optional[Any], table: Optional[List[Dict[str, Any]]], columns: Optional[List[str]], row_count: int, display_text: str, numeric_values: Optional[List[float]])`.
- **Failure Modes:** Unrecognized custom Python objects, un-serializable data types, NaN/Inf numeric extremes.

---

### 8. Answer Generator (`src/agent/answer_generator.py`)
- **Responsibility:** Formulates clear natural language answers explaining the computed numbers. Enforces numerical grounding guardrails by verifying that every number mentioned in the final explanation exists in the execution output; if ungrounded numbers are detected, automatically falls back to deterministic fact-based templates.
- **Input:** `question: str`, `plan: AnalysisPlan`, `norm_res: NormalizedResult`, `exec_res: ExecutionResult`.
- **Output:** `AnswerResult(success: bool, answer: str, calculation_summary: str, columns_used: List[str], supporting_table: Optional[List[Dict[str, Any]]], visualization_type: Optional[str], computation_code: str, execution: Optional[ExecutionResult], error: Optional[str], key_values: Optional[List[str]], caveats: Optional[List[str]], interpretation: Optional[str])`.
- **Failure Modes:** LLM API failure (triggers deterministic fallback), numerical hallucination attempt (triggers deterministic fallback), empty calculation result.

---

### 9. Visualization Engine (`src/visualization/charts.py`)
- **Responsibility:** Creates responsive, interactive Plotly charts (bar charts, line charts, scatter plots, histograms) based on the plan's visual recommendation and normalized data.
- **Input:** `AnalysisPlan`, `NormalizedResult`.
- **Output:** `Optional[plotly.graph_objects.Figure]`.
- **Failure Modes:** Non-numeric values in chart value columns, empty table, mismatched dimension columns, unsupported visual type.

---

### 10. Evidence Layer (`src/ui/components.py`, `app.py`)
- **Responsibility:** Formats numbers with readable separators (preserving exact decimals), caps preview tables to 50 rows, and renders the expandable *"HOW WAS THIS CALCULATED?"* container displaying question interpretation, columns used, generated code, execution status, and execution duration in milliseconds.
- **Input:** `AnswerResult`, `NormalizedResult`.
- **Output:** Formatted metric displays, table grids, code expanders, anti-hallucination guardrail cards.
- **Failure Modes:** None (pure presentation and formatting layer).
