import sys
import os
sys.path.insert(0, os.path.abspath("."))
import pandas as pd
import numpy as np

print("=" * 65)
print("  CSV / EXCEL DATA Q&A AGENT - FULL INTEGRATION TEST")
print("=" * 65)

# 1. Configuration & Health Check
from src.config import validate_application_configuration
ok, errors = validate_application_configuration()
print(f"\n[1/8] App Configuration & Health Check...")
assert ok, f"Configuration errors: {errors}"
print("       -> Status: HEALTHY (No configuration errors)")

# 2. Ingestion & Multi-Format Loading
from src.data.loader import load_file, inspect_excel_sheets
from src.data.validators import validate_uploaded_file, validate_dataframe
from src.data.profiler import profile_dataframe

print("\n[2/8] Ingestion & Multi-Format Loading...")
with open("data/sample_sales.csv", "rb") as f:
    v_ok, v_err = validate_uploaded_file(f)
    assert v_ok, v_err
    f.seek(0)
    res_csv = load_file(f)
assert res_csv.success, res_csv.error
df_sales = res_csv.dataframe
prof_sales = profile_dataframe(df_sales)
print(f"       -> CSV Loaded: shape {df_sales.shape}, {prof_sales.row_count} rows, {prof_sales.column_count} cols")

with open("data/sample_sales.xlsx", "rb") as f:
    sheets = inspect_excel_sheets(f)
    assert len(sheets) >= 2, f"Expected multiple sheets, got {sheets}"
    f.seek(0)
    res_xlsx = load_file(f, sheet_name=sheets[0])
assert res_xlsx.success
print(f"       -> XLSX Loaded: sheets {sheets}, active '{sheets[0]}' ({res_xlsx.dataframe.shape})")

# 3. Dynamic Question Generation
from src.ui.components import get_example_questions
eqs = get_example_questions(prof_sales)
assert len(eqs) >= 3, f"Expected >= 3 questions, got {eqs}"
print(f"\n[3/8] Dynamic Example Questions Generated ({len(eqs)}):")
for q in eqs:
    print(f"       - {q}")

# 4. Code AST Validator
from src.execution.validator import validate_generated_code
v_safe = validate_generated_code("result = df.groupby('region')['revenue'].sum()")
v_unsafe = validate_generated_code("import os\nresult = os.listdir()")
assert v_safe.valid
assert not v_unsafe.valid
print("\n[4/8] Code AST Security Validator...")
print("       -> Safe Pandas operation: ALLOWED")
print(f"       -> Malicious code ('import os'): BLOCKED ({v_unsafe.errors})")

# 5. Sandboxed Python Executor
from src.execution.executor import execute_code
exec_res = execute_code("result = df.groupby('region')['revenue'].sum()", df_sales, timeout_seconds=5)
assert exec_res.success
assert exec_res.result_type == "series"
print(f"\n[5/8] Sandboxed Execution Engine...")
print(f"       -> Result Type: {exec_res.result_type}")
print(f"       -> Execution Time: {exec_res.execution_time_ms:.2f} ms")
print(f"       -> Rows Processed: {exec_res.rows_processed}")

# 6. Result Normalizer
from src.execution.normalizer import normalize_result
norm_res = normalize_result(exec_res)
assert norm_res.result_type == "table"
assert len(norm_res.table) == 4
print(f"\n[6/8] Result Normalizer...")
print(f"       -> Normalized to: {norm_res.result_type} ({len(norm_res.table)} rows)")

# 7. Visualization Engine
from src.visualization.charts import create_visualization
from src.models import AnalysisPlan

plan_bar = AnalysisPlan(
    question="Which region has highest revenue?",
    intent="Sum revenue by region",
    interpretation="Regional revenue breakdown",
    columns_used=["region", "revenue"],
    calculation="df.groupby('region')['revenue'].sum()",
    generated_code="result = df.groupby('region')['revenue'].sum()",
    visualization="bar",
    reasoning_summary="Regional revenue breakdown"
)
fig = create_visualization(plan_bar, norm_res)
assert fig is not None, "Failed to render Plotly figure"
print(f"\n[7/8] Visualization Engine...")
print(f"       -> Plotly Bar Chart: GENERATED SUCCESSFULLY")

# 8. Full Orchestrator 5-Stage Pipeline
from src.agent.orchestrator import Orchestrator
from unittest.mock import patch

orch = Orchestrator()
stages = []
def track_stage(stage):
    stages.append(stage)

with patch("src.agent.planner.Planner.generate_plan") as mock_plan:
    mock_plan.return_value = plan_bar
    ans_res = orch.answer_question(
        "Which region has highest revenue?",
        df_sales,
        prof_sales,
        progress_callback=track_stage
    )

assert ans_res.success
assert ans_res.execution is not None
assert ans_res.execution.success
assert len(stages) == 5
print(f"\n[8/8] End-to-End Orchestrator Pipeline...")
print(f"       -> Stages Executed: {stages}")
print(f"       -> Answer: {ans_res.answer}")
print(f"       -> Columns Used: {ans_res.columns_used}")
print(f"       -> Computation Code: {ans_res.computation_code}")
print(f"       -> Evidence Available: True")

print("\n" + "=" * 65)
print("  >>> ALL INTEGRATION CHECKS PASSED WITH 100% SUCCESS <<<")
print("=" * 65)
