# Sandboxed code execution engine with timeout and validation controls
import ast
import time
import threading
import pandas as pd
import numpy as np
from typing import Set, List, Tuple, Any, Optional
from src.models import ExecutionResult
from src.execution.validator import validate_generated_code

class ColumnExtractor(ast.NodeVisitor):
    """Extracts dataframe columns referenced in the code's AST."""
    def __init__(self, df_columns: List[str]):
        self.df_columns = set(df_columns)
        self.used_columns = set()

    def visit_Subscript(self, node):
        if isinstance(node.value, ast.Name) and node.value.id == "df":
            # Handle df['col'] or df[['col1', 'col2']]
            if isinstance(node.slice, ast.Constant):
                val = node.slice.value
                if val in self.df_columns:
                    self.used_columns.add(val)
            elif isinstance(node.slice, ast.List):
                for elt in node.slice.elts:
                    if isinstance(elt, ast.Constant) and elt.value in self.df_columns:
                        self.used_columns.add(elt.value)
        self.generic_visit(node)

    def visit_Attribute(self, node):
        # Handle df.col
        if isinstance(node.value, ast.Name) and node.value.id == "df":
            if node.attr in self.df_columns:
                self.used_columns.add(node.attr)
        self.generic_visit(node)

import builtins

ALLOWED_BUILTINS = {
    'abs', 'all', 'any', 'bin', 'bool', 'chr', 'dict', 'divmod',
    'enumerate', 'filter', 'float', 'format', 'hex', 'id', 'int',
    'isinstance', 'issubclass', 'iter', 'len', 'list', 'map', 'max',
    'min', 'next', 'oct', 'ord', 'pow', 'range', 'repr', 'reversed',
    'round', 'set', 'slice', 'sorted', 'str', 'sum', 'tuple', 'type',
    'zip'
}

SAFE_BUILTINS = {name: getattr(builtins, name) for name in ALLOWED_BUILTINS if hasattr(builtins, name)}

class ExecutionThread(threading.Thread):
    """Runs Python code execution inside a separate thread to support timeouts."""
    def __init__(self, code: str, local_env: dict):
        super().__init__()
        self.code = code
        self.local_env = local_env
        self.result = None
        self.exception = None

    def run(self):
        try:
            # Execute with unified env so all variables and imports assign to env
            env = {
                "__builtins__": SAFE_BUILTINS,
                "df": self.local_env.get("df"),
                "pd": pd,
                "np": np
            }
            exec(self.code, env)
            self.result = env.get("result")
        except Exception as e:
            self.exception = e

def extract_columns_used(code: str, df_columns: List[str]) -> List[str]:
    """Helper to parse AST and extract referenced columns."""
    try:
        tree = ast.parse(code)
        extractor = ColumnExtractor(df_columns)
        extractor.visit(tree)
        return sorted(list(extractor.used_columns))
    except Exception:
        return []

def execute_code(code: str, df: pd.DataFrame, timeout_seconds: int) -> ExecutionResult:
    """Validates and executes generated code in a sandboxed thread with a timeout."""
    start_time = time.perf_counter()
    rows_processed = len(df) if df is not None else 0
    df_cols = list(df.columns) if df is not None else []
    
    # 1. AST Validation
    val_res = validate_generated_code(code)
    if not val_res.valid:
        exec_time = (time.perf_counter() - start_time) * 1000.0
        return ExecutionResult(
            success=False,
            result_type="empty",
            result=None,
            execution_time_ms=exec_time,
            rows_processed=rows_processed,
            columns_used=[],
            error_code="VALIDATION_ERROR",
            error_message="; ".join(val_res.errors)
        )
        
    # Extract columns used via AST
    cols_used = extract_columns_used(code, df_cols)
    
    # 2. Setup restricted sandbox environment
    local_env = {
        "df": df,
        "pd": pd,
        "np": np
    }
    
    # 3. Spin worker thread for execution
    thread = ExecutionThread(code, local_env)
    thread.start()
    thread.join(timeout=timeout_seconds)
    
    exec_time = (time.perf_counter() - start_time) * 1000.0
    
    # Check timeout
    if thread.is_alive():
        return ExecutionResult(
            success=False,
            result_type="empty",
            result=None,
            execution_time_ms=exec_time,
            rows_processed=rows_processed,
            columns_used=cols_used,
            error_code="TIMEOUT",
            error_message=f"Execution exceeded configured limit of {timeout_seconds} seconds."
        )
        
    # Check execution error
    if thread.exception:
        # Convert exception to user-friendly message without exposing traceback details
        error_name = type(thread.exception).__name__
        error_msg = f"{error_name}: {str(thread.exception)}"
        return ExecutionResult(
            success=False,
            result_type="empty",
            result=None,
            execution_time_ms=exec_time,
            rows_processed=rows_processed,
            columns_used=cols_used,
            error_code="EXECUTION_ERROR",
            error_message=error_msg
        )
        
    # 4. Resolve result type
    result = thread.result
    if isinstance(result, pd.DataFrame):
        result_type = "table"
    elif isinstance(result, pd.Series):
        result_type = "series"
    elif isinstance(result, (int, float, str, bool, np.generic)):
        result_type = "scalar"
    elif isinstance(result, (dict, list)):
        result_type = "structure"
    else:
        result_type = "scalar" if result is not None else "empty"
        
    return ExecutionResult(
        success=True,
        result_type=result_type,
        result=result,
        execution_time_ms=exec_time,
        rows_processed=rows_processed,
        columns_used=cols_used
    )
