# Security & Execution Safety Architecture

This document describes the multi-layered security controls, sandboxing mechanisms, and current limitations in the **CSV / Excel Data Q&A Agent**.

> [!IMPORTANT]
> **Explicit Disclaimer:**
> *"This is an internship MVP, not a hardened production sandbox."*
> 
> The safeguards documented below provide defense-in-depth against accidental or standard unsafe code execution during demonstrations. For enterprise production deployments handling arbitrary untrusted code, process-level or container-level isolation (e.g., Docker, Firecracker microVMs, gVisor, or ephemeral AWS Lambda / Kubernetes Jobs) must be utilized.

---

## 1. Abstract Syntax Tree (AST) Code Validation

Before any LLM-generated Python string is passed to execution, it is parsed into an Abstract Syntax Tree via Python's standard `ast` module. The validator (`src/execution/validator.py`) statically inspects all nodes:

### A. Blocked Imports
No imports of any module are permitted:
- `ast.Import` and `ast.ImportFrom` nodes are rejected immediately.
- Attempts to import `os`, `sys`, `subprocess`, `socket`, `requests`, `urllib`, `shutil`, `pickle`, `builtins`, or any external package result in an immediate `INVALID_CODE` error.

### B. Blocked Dangerous Builtins & Functions
Calls to potentially dangerous builtins and introspection functions are explicitly blocked:
- Code evaluation: `eval`, `exec`, `compile`, `__import__`
- File system access: `open`, `read`, `write`
- Introspection / attribute manipulation: `getattr`, `setattr`, `delattr`, `hasattr`, `globals`, `locals`, `vars`, `dir`
- Process control: `exit`, `quit`
- Dunder access: Attributes containing double underscores (e.g., `__class__`, `__subclasses__`, `__builtins__`) are rejected to prevent sandbox escape chains.

---

## 2. Allowed Execution Environment

Validated code is executed inside a heavily restricted execution context (`src/execution/executor.py`):
- **Local namespace:** Only `df` (a reference to the active pandas DataFrame).
- **Global namespace:** Restricted strictly to:
  - `pd`: `pandas` module
  - `np`: `numpy` module
  - `result`: initialized to `None` (expected target variable for computation results)
  - `__builtins__`: None or a sanitized dictionary containing only harmless arithmetic builtins (`min`, `max`, `sum`, `len`, `abs`, `round`, `int`, `float`, `str`, `bool`, `list`, `dict`, `set`, `range`).

---

## 3. Timeout Behavior & Thread Limitations

- **Execution Timeout:** Enforced via `MAX_EXECUTION_SECONDS` (default: 30 seconds).
- **Implementation:** Code execution runs inside a separate background `threading.Thread`. The main thread waits with `thread.join(timeout=timeout_seconds)`.
- **Thread Timeout Limitation:** In standard CPython, a worker thread cannot be forcefully terminated from the outside without stopping the entire Python interpreter process. If generated code triggers an infinite CPU loop or blocking operation, the main application returns a `TIMEOUT` error to the user, but the background thread may continue consuming CPU until completion or process teardown.
- **Production Recommendation:** Production systems should run untrusted executions inside isolated subprocesses or container workers where `SIGKILL` / `process.kill()` or container termination can be enforced instantly.

---

## 4. API Secret & Credential Handling

- **Zero Hardcoded Secrets:** API keys (`OPENROUTER_API_KEY`, `OPENAI_API_KEY`) are read strictly from environment variables or Streamlit secrets (`.streamlit/secrets.toml`).
- **No System Leakage:** The application UI and computation evidence layer sanitize all responses. System prompts, API keys, hidden chain-of-thought, and raw provider payloads are never exposed to the user or rendered in DOM elements.
- **Fail-Fast Configuration Validation:** Application startup executes a configuration health check (`validate_application_configuration()` in `src/config.py`) to verify environment parameters before accepting user queries.

---

## 5. Upload Limits & Input Validation

The ingestion engine (`src/data/validators.py`) enforces strict defensive limits:
- **Maximum File Size:** 200 MB (`MAX_UPLOAD_MB`).
- **Maximum Dataset Rows:** 100,000 rows (`MAX_ROWS`).
- **Maximum Dataset Columns:** 100 columns (`MAX_COLUMNS`).
- **Allowed Extensions:** `.csv` and `.xlsx` only.
- **MIME & Data Quality Checks:** Verifies headers, rejects empty sheets, and validates tabular structures before profiling.
