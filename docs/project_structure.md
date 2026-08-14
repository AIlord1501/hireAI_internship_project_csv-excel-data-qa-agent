# Project Structure & Repository Organization

This document provides a comprehensive map of all files, modules, and directories in the **CSV / Excel Data Q&A Agent** codebase.

---

## Directory Tree

```
hireai_project/
├── app.py                      # Main Streamlit web application entrypoint
├── requirements.txt            # Python package dependencies
├── runtime.txt                 # Python runtime version for cloud deployments (Python 3.11)
├── README.md                   # Project overview, setup, and engineering manual
│
├── src/                        # Core application source code
│   ├── config.py               # Global settings, environment variables, & health check
│   ├── models.py               # Pydantic data schemas (DatasetProfile, AnalysisPlan, etc.)
│   │
│   ├── agent/                  # LLM reasoning & agent core
│   │   ├── __init__.py
│   │   ├── planner.py          # Translates user questions & profiles into AnalysisPlan
│   │   ├── prompts.py          # Structured system prompts and user prompt templates
│   │   ├── answer_generator.py # Formulates grounded answers with deterministic fallbacks
│   │   └── orchestrator.py     # Coordinates planner, validator, executor, and generator
│   │
│   ├── data/                   # Ingestion, validation, & schema extraction
│   │   ├── __init__.py
│   │   ├── loader.py           # File loader for CSV and multi-sheet XLSX workbooks
│   │   ├── profiler.py         # Extracts semantic column types, metrics, & dataset summary
│   │   └── validators.py       # Validates file size, extension, row/col caps, & DataFrame shape
│   │
│   ├── execution/              # Sandboxed Python runtime & normalizer
│   │   ├── __init__.py
│   │   ├── validator.py        # AST syntax validator blocking dangerous imports/builtins
│   │   ├── executor.py         # Sandboxed code execution with timeout thread isolation
│   │   └── normalizer.py       # Standardizes raw execution results into NormalizedResult
│   │
│   ├── ui/                     # User interface components & session management
│   │   ├── __init__.py
│   │   ├── state.py            # Streamlit session state initialization & helpers
│   │   └── components.py       # Number formatting, dynamic example questions, supporting tables
│   │
│   └── visualization/          # Plotly chart generation
│       ├── __init__.py
│       └── charts.py           # Generates bar, line, scatter, and histogram Plotly figures
│
├── data/                       # Datasets for testing & demonstration
│   ├── sample_sales.csv        # 1,000-row primary sales dataset (2025)
│   ├── sample_sales.xlsx       # Multi-sheet Excel workbook (Sales, Metadata)
│   └── test_datasets/          # Domain-specific test fixtures
│       ├── employees.csv       # HR employee records (departments, salaries)
│       ├── inventory.csv       # Warehouse stock & pricing records
│       ├── students.csv        # Academic score & grade records
│       └── unknown.csv         # Untyped fallback dataset
│
├── tests/                      # Automated pytest unit & benchmark test suite
│   ├── __init__.py
│   ├── conftest.py             # Shared pytest fixtures
│   ├── benchmark_questions.json# 10 standard analytical benchmark questions
│   ├── benchmark_reference.py  # Reference Python/Pandas calculation ground truths
│   ├── test_agent.py           # Unit tests for Planner with LLM mocks
│   ├── test_answer_generator.py# Unit tests for explanation generation & grounding checks
│   ├── test_antihallucination.py# Unit tests for numerical grounding & hallucination rejection
│   ├── test_benchmark.py       # Unit tests for benchmark comparison functions
│   ├── test_evidence.py        # Unit tests for evidence rendering and number formatting
│   ├── test_executor.py        # Unit tests for sandboxed executor & timeout enforcement
│   ├── test_imports.py         # Unit tests validating clean modular imports
│   ├── test_loader.py          # Unit tests for CSV & XLSX loading and sheet inspection
│   ├── test_models.py          # Unit tests for Pydantic schema validation & JSON serialization
│   ├── test_normalizer.py      # Unit tests for result normalizer type handling
│   ├── test_orchestrator.py    # Unit tests for the end-to-end Orchestrator pipeline
│   ├── test_profiler.py        # Unit tests for semantic type detection & dataset profiling
│   ├── test_validator.py       # Unit tests for AST code security validation
│   └── test_visualization.py   # Unit tests for Plotly chart figure generation
│
├── scripts/                    # Command-line utility scripts
│   ├── generate_sample_data.py # Regenerates sample sales CSV & XLSX datasets
│   └── run_benchmark.py        # Runs the end-to-end 10-question evaluation benchmark
│
└── docs/                       # Engineering documentation package
    ├── architecture.md         # Component specifications, inputs, outputs, & failure modes
    ├── architecture.puml       # PlantUML component and data flow diagram
    ├── benchmark.md            # Benchmark accuracy metrics, latency, & methodology
    ├── security.md             # Security sandboxing, AST rules, & limitations
    ├── deployment.md           # Step-by-step Streamlit Cloud deployment guide
    ├── demo_script.md          # 5-minute timed presentation demonstration script
    ├── project_structure.md    # Repository file organization and module descriptions
    └── limitations.md          # Known limitations and realistic future roadmap
```

---

## Key Module Responsibilities

| Module / File | Primary Responsibility |
|:---|:---|
| `app.py` | UI rendering, user interaction, progress updates, and answer display. |
| `src/agent/orchestrator.py` | Central coordinator orchestrating the 5-step analysis pipeline. |
| `src/agent/planner.py` | Structured LLM prompt parser producing deterministic Pandas code plans. |
| `src/agent/answer_generator.py` | Generates plain-English explanations with strict numerical grounding. |
| `src/execution/validator.py` | AST inspector blocking arbitrary imports, builtins, and OS access. |
| `src/execution/executor.py` | Sandboxed Python runner with thread timeout protection. |
| `src/execution/normalizer.py` | Unifies scalar values, tables, and Series into standardized formats. |
| `src/data/profiler.py` | In-depth dataset schema, type classification, and statistical profiling. |
| `src/visualization/charts.py` | Dynamic Plotly visualizer supporting interactive charts. |
