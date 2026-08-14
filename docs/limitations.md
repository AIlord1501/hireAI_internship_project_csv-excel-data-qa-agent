# System Limitations & Engineering Roadmap

This document honestly outlines the architectural, computational, and security boundaries of the **CSV / Excel Data Q&A Agent MVP**, followed by practical roadmap enhancements for production maturity.

---

## Current System Limitations

### 1. Large Datasets & In-Memory Constraints
- **Limitation:** Ingestion loads entire datasets into memory (`pandas.DataFrame`). The system enforces hard limits of **200 MB** file size, **100,000 rows**, and **100 columns**.
- **Impact:** Datasets exceeding hundreds of megabytes or millions of rows will cause high memory consumption or browser slowdowns. It is not designed for petabyte-scale big data warehousing.

### 2. Complex & Non-Standard Spreadsheets
- **Limitation:** The loader assumes clean tabular rectangular data with column headers in the initial rows.
- **Impact:** Spreadsheets with merged cells, multi-level/hierarchical index headers, embedded pivot charts, or free-form commentary blocks above tables may fail to profile or produce misaligned column names.

### 3. Multi-Table Workbooks & Cross-Sheet Joins
- **Limitation:** The application allows users to select any individual sheet within an Excel workbook (`.xlsx`), but analysis is executed against one active sheet at a time.
- **Impact:** Cross-sheet joins (e.g., `VLOOKUP` or SQL `JOIN` across multiple sheets in the same workbook) are not supported in this MVP.

### 4. Ambiguous Natural-Language Questions
- **Limitation:** If a user query lacks sufficient domain context (e.g., *"Show the top performers"* without specifying whether performance means sales, margin, or units sold) or references non-existent columns, the LLM Planner may return a `NEEDS_CLARIFICATION` or `INSUFFICIENT_DATA` status.
- **Impact:** The system will prompt the user to rephrase rather than guessing or assuming business definitions.

### 5. LLM Dependency & Latency
- **Limitation:** The Planner and Answer Generator rely on external LLM inference (OpenRouter / OpenAI).
- **Impact:** System availability depends on LLM provider uptime and internet connectivity. Network latency or provider rate limits can increase total turnaround time from ~1.2s to several seconds.

### 6. Execution Isolation Boundaries
- **Limitation:** Code execution relies on AST static validation and thread-level timeouts within the same host Python process.
- **Impact:** While AST validation blocks imports and dangerous builtins, thread timeouts cannot forcefully kill a runaway C-extension or CPU spin loop in CPython. This is suitable for an internship demonstration but requires container/microVM-level isolation for untrusted multi-tenant production.

### 7. Stateless Architecture & No Authentication
- **Limitation:** There is no persistent database, user authentication (RBAC), or historical query storage.
- **Impact:** All session state resides in ephemeral Streamlit session memory. Uploaded files and query results are lost when the browser tab is refreshed or closed.

---

## Realistic Future Roadmap

### Short-Term Improvements (1–3 Months)
1. **Process-Level Sandbox Isolation:** Migrate code execution to ephemeral Docker containers, gVisor sandboxes, or WebAssembly (Pyodide) runtimes for absolute resource and process termination.
2. **Multi-Sheet Cross Joins:** Enhance the Planner to inspect multiple workbook sheets simultaneously and generate pandas `merge` / `join` operations across related tables.
3. **Conversational Multi-Turn Follow-Ups:** Implement session memory allowing users to ask follow-up questions (e.g., *"Now filter that by the West region"*).

### Long-Term Enhancements (6–12 Months)
1. **DuckDB / Polars Engine for Large Data:** Replace pandas with DuckDB or Polars to enable out-of-core streaming execution on datasets with tens of millions of rows.
2. **Enterprise Authentication & History:** Add OAuth2 / SSO authentication and a PostgreSQL metadata store for query history, dataset caching, and team collaboration.
3. **Automated Data Cleaning:** Integrate heuristic detectors to unmerge cells, normalize irregular headers, and handle unstructured spreadsheet layouts automatically.
