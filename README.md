# CSV / Excel Data Q&A Agent

An AI-powered data analysis agent that answers natural-language questions about CSV and Excel files using validated Python/Pandas computation.

---

## 1. PROJECT OVERVIEW

Traditional Large Language Model (LLM) data Q&A systems frequently hallucinate numerical answers. When asked quantitative questions directly (such as totals, averages, growth rates, or grouped aggregations), general-purpose LLMs attempt to predict numbers probabilistically rather than computing them mathematically. This leads to inaccurate calculations, formula misapplications, lost numerical precision, and untrustworthy reports.

This project solves numerical hallucination by completely separating **QUESTION UNDERSTANDING** from **NUMERICAL COMPUTATION**.

The LLM is responsible only for understanding natural-language intent and formulating a structured Python/Pandas computation plan. The actual numerical computation is performed deterministically by the Python/Pandas execution engine on the uploaded dataset. Once computed, the final LLM response merely explains the verified result, backed by supporting data tables, dynamic Plotly visualizations, and auditable code evidence.

```
User Question
      ↓
Dataset Profile
      ↓
LLM Planner
      ↓
Generated Pandas Code
      ↓
AST Safety Validator
      ↓
Pandas Executor
      ↓
Actual Result
      ↓
Answer Generator
      ↓
Answer + Table + Chart
```

---

## 2. KEY FEATURES

- **CSV Upload:** Ingests standard `.csv` flat files with defensive file-size and row/column limits.
- **XLSX Upload & Sheet Selection:** Ingests multi-sheet `.xlsx` Excel workbooks using `openpyxl` with dynamic sheet selection menus.
- **Automatic Schema Profiling:** Automatically extracts row counts, column counts, missing value percentages, unique value counts, sample data, and semantic column types (`numeric`, `categorical`, `date`, `boolean`, `text`).
- **Column Type Detection:** Classifies dataset fields to infer numerical range limits, top categorical values, and temporal ranges.
- **Natural-Language Data Questions:** Accepts arbitrary natural-language queries regarding dataset metrics, trends, rankings, aggregations, and derived ratios.
- **LLM-Generated Analysis Plans:** Uses structured Pydantic schema constraints (`AnalysisPlan`) to generate exact, syntax-valid Pandas code.
- **Pandas-Based Computation:** Executes calculations deterministically using standard `pandas` and `numpy` functions.
- **AST-Based Code Validation:** Inspects code via Python’s Abstract Syntax Tree (`ast`) module to block disallowed imports, dangerous builtins, file system access, and system calls before execution.
- **Restricted Execution Environment:** Runs validated code in an isolated execution namespace containing only the active DataFrame (`df`), `pd`, `np`, and sanitized harmless builtins.
- **Execution Timeout Protection:** Enforces a thread-isolated execution timeout limit (default: 30 seconds) to prevent infinite loops or CPU exhaustion.
- **Result Normalizer:** Standardizes heterogeneous calculation results (scalars, Series, DataFrames, single-element tables) into a uniform contract format.
- **Natural-Language Answer Generation:** Formulates clear plain-English summaries explaining the computed numbers.
- **Numerical Grounding Guardrail:** Verifies that every number mentioned in the final natural language answer exists in the raw execution output; automatically falls back to deterministic fact templates if ungrounded numbers are detected.
- **Supporting Data Tables:** Displays interactive preview tables capped at 50 rows for multi-row or grouped outputs.
- **Dynamic Charts:** Renders interactive Plotly bar charts, line charts, scatter plots, and histograms based on recommended visual intents.
- **Computation Evidence:** Provides an expandable *"HOW WAS THIS CALCULATED?"* container displaying question interpretation, columns used, generated Pandas code, execution status, and execution duration in milliseconds.
- **Dataset-Agnostic Operation:** Operates seamlessly on arbitrary tabular datasets without requiring hardcoded schema assumptions or custom SQL wrappers.
- **Benchmark Suite:** Includes an end-to-end automated 10-question evaluation benchmark suite (`scripts/run_benchmark.py`) comparing agent execution against independent Python ground truths.

---

## 3. WHY THIS PROJECT IS DIFFERENT

## Why This Is Not Just "Ask an LLM About a CSV"

Most naive AI spreadsheet assistants pass raw CSV text directly into an LLM prompt context window and ask the LLM to return the final answer. This architecture is fundamentally flawed for data analysis.

### Bad Architecture (Probabilistic Calculation)

```
User
 ↓
LLM (tries to perform math internally)
 ↓
"Revenue is $1.5 million" (Hallucinated or imprecise number)
```

### Better Architecture (Separated Deterministic Calculation)

```
User
 ↓
LLM generates computation code
 ↓
Python AST validates code safety
 ↓
Python/Pandas executes computation on raw data
 ↓
Actual numerical result (Exact & Deterministic)
 ↓
LLM explains verified result
```

> **The LLM is not treated as the numerical source of truth.**

In this project, the LLM functions as a natural-language-to-code translator and explanation generator. All arithmetic operations, group aggregations, temporal filtering, and metric derivations are strictly computed by Python's battle-tested data science stack (`pandas`/`numpy`).

---

## 4. DEMO

## Live Demo

Live demo: To be added.

*(To deploy your own live instance on Streamlit Community Cloud, see Section 14: Deployment).*

---

## 5. EXAMPLE WORKFLOW

1. **Open the Application:** Launch the Streamlit dashboard in your web browser.
2. **Upload Dataset:** Drag and drop a CSV file (`.csv`) or Excel workbook (`.xlsx`).
3. **Select Excel Sheet:** If uploading an Excel file with multiple sheets, select the target worksheet from the dropdown.
4. **Review Schema:** Inspect the automatically generated metrics (Row Count, Column Count, Date Range, Numeric Columns) and the 10-row Data Preview grid. Optionally open *"View dataset schema"* for detailed statistical profiling.
5. **Select or Enter Question:** Click one of the dynamically suggested example questions or type a custom natural-language query in the input field.
6. **Submit Question:** Click **"Run Analytics Pipeline"**.
7. **Pipeline Progress:** Watch the real-time stage progress (`Understanding question` ➔ `Planning computation` ➔ `Validating computation` ➔ `Running calculation` ➔ `Preparing answer`).
8. **Code Validation:** The system parses the generated Pandas code through the AST Safety Validator to verify security compliance.
9. **Sandboxed Execution:** Python/Pandas executes the calculation within the restricted execution context under a 30-second timeout limit.
10. **Result Normalization:** The raw output is normalized into a standardized contract structure.
11. **Grounded Answer Generation:** The Answer Generator creates a plain-English response and verifies numerical grounding against the calculated output.
12. **Review Output & Evidence:** Examine the prominent **ANSWER** banner, plain-English **CALCULATION** summary, **SUPPORTING DATA** table, interactive **VISUALIZATION** chart, and expandable **HOW WAS THIS CALCULATED?** evidence drawer.

---

## 6. EXAMPLE QUESTIONS

The following questions can be evaluated directly using the included sample sales dataset (`data/sample_sales.csv` / `data/sample_sales.xlsx`):

1. **Total Aggregation:** *"What is the total revenue?"*
2. **Grouped Aggregation:** *"Which region generated the most revenue?"*
3. **Ranking:** *"Which product generated the highest total profit?"*
4. **Average Metric:** *"What is the average revenue per transaction?"*
5. **Profit Analysis:** *"Which salesperson generated the most profit?"*
6. **Time-Series Analysis:** *"What was the monthly revenue trend?"*
7. **Quarterly Breakdown:** *"Which quarter had the highest revenue?"*
8. **Growth Calculation:** *"Which region grew fastest between the latest two quarters?"*
9. **Volume Leader:** *"Which region sold the most units?"*
10. **Derived Formula Metric:** *"Which product had the highest profit margin?"*

---

## 7. SUPPORTED FILES

### Supported File Formats

- **CSV (`.csv`):** Standard comma-separated value tabular text files.
- **Excel Workbooks (`.xlsx`):** Multi-sheet Excel spreadsheets parsed via `openpyxl`. When an `.xlsx` file is uploaded, the app inspects sheet names and allows sheet selection.

### File & Dataset Requirements

- Files must represent structured tabular data with a header row containing unique column names.
- Analysis is executed against one active dataset/sheet at a time.

### Configured Resource Limits

The application enforces strict defensive resource limits configured in `src/config.py`:

| Parameter | Configured Limit | Environment Variable |
| :--- | :---: | :--- |
| **Max File Upload Size** | `200 MB` | `MAX_UPLOAD_MB` |
| **Max Dataset Rows** | `100,000 rows` | `MAX_ROWS` |
| **Max Dataset Columns** | `100 columns` | `MAX_COLUMNS` |
| **Max Execution Timeout** | `30 seconds` | `MAX_EXECUTION_SECONDS` |
| **Max Display Table Rows** | `50 rows` | `MAX_DISPLAY_ROWS` |

---

## 8. QUICK START

### Prerequisites

- **Python 3.11** (or Python 3.12)
- **Git**
- An **OpenRouter API Key** or **OpenAI API Key**

### Step 1: Clone the Repository

```bash
git clone <ACTUAL_REPOSITORY_URL>
cd hireai_project
```

### Step 2: Create and Activate Virtual Environment

```bash
# On Windows
python -m venv .venv
.venv\Scripts\activate

# On macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a `.env` file in the project root directory (or copy from `.env.example`):

```ini
# OpenRouter API Configuration (Default)
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_MODEL=meta-llama/llama-3.1-8b-instruct

# Optional OpenAI Fallback Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

### Step 5: Run the Application Locally

```bash
streamlit run app.py
```

Open your browser at `http://localhost:8501`.

---

## 9. HOW ANSWERS ARE COMPUTED (ARCHITECTURE)

The system executes a 9-component pipeline orchestrated by `src/agent/orchestrator.py`:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           1. UI Layer (app.py)                          │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ File Bytes / Sheet / User Question
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      2. File Loader (loader.py)                         │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ DataFrame
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    3. Dataset Profiler (profiler.py)                    │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ DatasetProfile
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      4. LLM Planner (planner.py)                        │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ AnalysisPlan (Pandas Code)
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                  5. Code Validator (validator.py)                       │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ AST Verification Status
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                 6. Sandboxed Executor (executor.py)                     │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ ExecutionResult
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                 7. Result Normalizer (normalizer.py)                    │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ NormalizedResult
                                     ▼
┌────────────────────────────────────┴────────────────────────────────────┐
│                                                                         │
▼                                                                         ▼
┌─────────────────────────────────────────┐   ┌───────────────────────────┐
│ 8. Answer Generator (answer_generator)  │   │ 9. Visualization Engine   │
└────────────────────┬────────────────────┘   └─────────────┬─────────────┘
                     │ Grounded Text                        │ Plotly Figure
                     └────────────────────┬─────────────────┘
                                          ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                 Evidence & UI Display (components.py)                   │
└─────────────────────────────────────────────────────────────────────────┘
```

### Pipeline Component Specification

1. **File Loader (`src/data/loader.py`):** Ingests raw `.csv` or `.xlsx` files and returns a standard `pandas.DataFrame`.
2. **Dataset Profiler (`src/data/profiler.py`):** Extracts dataset metadata including row/column counts, semantic data types, null percentages, date bounds, and statistical summary strings.
3. **LLM Planner (`src/agent/planner.py`):** Sends the user query and dataset schema profile to the LLM. Using Pydantic structured outputs, it receives an `AnalysisPlan` containing question interpretation, required columns, and executable Pandas code.
4. **Code Validator (`src/execution/validator.py`):** Inspects the Python AST to confirm safety compliance before execution.
5. **Sandboxed Executor (`src/execution/executor.py`):** Executes validated Pandas code inside a restricted execution namespace with a 30-second thread timeout limit.
6. **Result Normalizer (`src/execution/normalizer.py`):** Standardizes scalar values, Pandas DataFrames, Series, and dictionaries into a unified `NormalizedResult` format.
7. **Answer Generator (`src/agent/answer_generator.py`):** Formulates plain-English explanations and enforces numerical grounding checks against computed outputs.
8. **Visualization Engine (`src/visualization/charts.py`):** Renders interactive Plotly bar, line, scatter, or histogram figures based on result layout.
9. **Evidence & UI Layer (`src/ui/components.py` & `app.py`):** Displays formatted metric cards, data preview tables, and expandable audit drawers containing the generated code and execution speed.

---

## 10. AST SAFETY VALIDATOR & RESTRICTED EXECUTION

To prevent execution of dangerous code generated by LLMs, the system applies two mandatory security controls prior to running code:

### 1. Abstract Syntax Tree (AST) Inspection

Before execution, generated code strings are parsed using Python's native `ast` module (`src/execution/validator.py`). The validator inspects tree nodes and rejects code containing:

- **Blocked Imports:** Any `import` or `from ... import` statements (e.g., `os`, `sys`, `subprocess`, `requests`, `urllib`, `shutil`).
- **Blocked Dangerous Builtins:** Invocations of `eval`, `exec`, `compile`, `open`, `__import__`, `exit`, `quit`, `getattr`, `setattr`, `delattr`, `hasattr`, `globals`, `locals`, `vars`, `dir`.
- **Blocked Dunder Access:** Double-underscore attributes (e.g., `__class__`, `__subclasses__`, `__builtins__`) to prevent sandbox escape techniques.

### 2. Namespace & Execution Timeout Sandboxing

Validated code is executed via `exec()` in `src/execution/executor.py` under strict limits:

- **Restricted Local Scope:** `{'df': dataframe}`
- **Restricted Global Scope:** Only `pd` (`pandas`), `np` (`numpy`), `result` (target result variable), and sanitized harmless arithmetic builtins (`min`, `max`, `sum`, `len`, `abs`, `round`, `int`, `float`, `str`, `bool`, `list`, `dict`, `set`, `range`).
- **Thread Timeout:** Execution is isolated in a child `threading.Thread`. If execution exceeds `MAX_EXECUTION_SECONDS` (30 seconds), the main thread aborts and returns a timeout error.

---

## 11. ANTI-HALLUCINATION MECHANISM

The anti-hallucination guardrail architecture consists of three enforcement steps:

1. **LLM Planning vs. Deterministic Execution:** The LLM is prohibited from calculating numbers directly. It generates code; Python computes exact values from source data.
2. **Numerical Grounding Verification:** The `AnswerGenerator` (`src/agent/answer_generator.py`) parses all numbers present in the generated natural-language explanation using regex patterns and checks them against numbers present in the raw `ExecutionResult` object.
3. **Automated Fallback to Deterministic Templates:** If any number in the LLM's explanation cannot be matched to raw computed output, the response is rejected as a potential numerical hallucination. The system automatically falls back to a deterministic, fact-based response template (e.g., *"The total revenue calculated from the dataset is 1,234,567.89"*).

---

## 12. BENCHMARK RESULTS

The repository includes an end-to-end benchmark evaluation suite (`scripts/run_benchmark.py` and `tests/test_benchmark.py`).

### Benchmark Dataset

Evaluated on `data/sample_sales.csv` (1,000 transaction records, 10 columns, 4 quarters of 2025 data).

### Evaluation Methodology

The benchmark compares agent outputs against independent reference ground-truth calculations (`tests/benchmark_reference.py`) across 10 standard analytical questions.

### Verified Benchmark Accuracy

| Metric | Result | Target Benchmark | Status |
| :--- | :---: | :---: | :---: |
| **Computation Accuracy** | **100.0%** (10/10) | $\ge 90.0\%$ | **PASS** |
| **Answer Accuracy** | **100.0%** (10/10) | $\ge 90.0\%$ | **PASS** |
| **Answer Grounding** | **100.0%** (10/10) | $100.0\%$ | **PASS** |
| **Evidence Completeness** | **100.0%** (10/10) | $100.0\%$ | **PASS** |
| **Average Latency** | **4.97s** | $< 10.0\text{s}$ | **PASS** |

### Automated Test Suite

- **Pytest Suite:** 96 unit, integration, and benchmark tests (`tests/`).
- **Pass Rate:** 100% (96 passed in 12.67s).

Command to execute full test suite:

```bash
pytest
```

---

## 13. SECURITY LIMITATIONS

> [!IMPORTANT]
> **Explicit Disclaimer:**
> *"This is an internship MVP demonstration project, not a hardened multi-tenant production sandbox."*

### Security Controls Present

- AST static code validation blocking imports, OS access, and builtin execution.
- Restricted execution namespace containing only `df`, `pd`, `np`, and arithmetic builtins.
- 30-second thread execution timeout.

### Known Sandbox Limitations

- **Thread Isolation Boundary:** Standard CPython cannot forcefully terminate a running thread from outside without process teardown. An infinite loop inside C-extensions or dense CPU operations will return a timeout to the user, but the worker thread may persist until process exit.
- **In-Memory Host Execution:** Code runs in the same Python host process as Streamlit.

### Production Recommendations

For enterprise multi-tenant deployments handling untrusted code:

- Execute code inside ephemeral Docker containers, gVisor sandboxes, or Firecracker microVMs.
- Enforce process-level CPU/memory limits (`cgroups`) and `SIGKILL` process termination.

---

## 14. DEPLOYMENT

The project is structured for zero-configuration deployment to **Streamlit Community Cloud**:

### Step-by-Step Deployment Instructions

1. Push your repository code to GitHub.
2. Log into [Streamlit Community Cloud](https://share.streamlit.io/).
3. Click **"New App"** and select your repository and branch (`main`).
4. Set **Main file path** to `app.py`.
5. Select **Python 3.11** or **Python 3.12** under Advanced Settings (matching `runtime.txt`).
6. In **Advanced Settings ➔ Secrets**, configure your API keys in TOML format:

```toml
# Primary OpenRouter API Configuration
OPENROUTER_API_KEY = "your_openrouter_api_key_here"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_MODEL = "meta-llama/llama-3.1-8b-instruct"

# Optional OpenAI Configuration
OPENAI_API_KEY = "your_openai_api_key_here"
OPENAI_MODEL = "gpt-4o-mini"

# Guardrail Limits
MAX_UPLOAD_MB = 200
MAX_ROWS = 100000
MAX_COLUMNS = 100
MAX_EXECUTION_SECONDS = 30
MAX_DISPLAY_ROWS = 50
```

1. Click **Deploy!**.

---

## 15. DOCKER

The application is containerized using Docker and Docker Compose with a non-root security user model (`python:3.12-slim`).

### Building Image

```bash
docker build -t csv-excel-data-qa-agent:latest .
```

### Running Container Locally

```bash
docker run --rm -p 8501:8501 --env-file .env csv-excel-data-qa-agent:latest
```

### Docker Compose

```bash
docker compose up --build -d
```

### Health Check Endpoint

```bash
curl http://localhost:8501/_stcore/health
```

For complete containerization instructions, non-root user setup, security boundaries, and troubleshooting, see [docs/docker.md](docs/docker.md).

---

## 16. PROJECT STRUCTURE

```
hireai_project/
├── app.py                      # Main Streamlit web application entrypoint
├── requirements.txt            # Python package dependencies
├── runtime.txt                 # Python runtime version for cloud deployments (Python 3.11)
├── Dockerfile                  # Containerization image definition (python:3.12-slim)
├── .dockerignore               # Docker build context exclusions
├── compose.yaml                # Docker Compose orchestration service definition
├── README.md                   # Complete project documentation manual
├── .env.example                # Sample environment variables template
├── .gitignore                  # Git exclusion configuration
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
│   └── test_datasets/          # Domain-specific test fixtures (employees, inventory, students)
│
├── tests/                      # Automated pytest unit & benchmark test suite
│   ├── conftest.py             # Shared pytest fixtures
│   ├── benchmark_questions.json# 10 standard analytical benchmark questions
│   ├── benchmark_reference.py  # Reference Python/Pandas calculation ground truths
│   ├── benchmark_results.json  # Saved benchmark evaluation metrics
│   ├── test_agent.py           # Unit tests for Planner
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
│   ├── generate_test_datasets.py # Regenerates domain test datasets
│   ├── run_benchmark.py        # Runs the end-to-end 10-question evaluation benchmark
│   ├── verify_dataset.py       # Data verification utility
│   └── verify_integration.py   # End-to-end system integration verification script
│
└── docs/                       # Comprehensive engineering documentation package
    ├── architecture.md         # Component specifications, inputs, outputs, & failure modes
    ├── architecture.puml       # PlantUML component and data flow diagram
    ├── benchmark.md            # Benchmark accuracy metrics, latency, & methodology
    ├── security.md             # Security sandboxing, AST rules, & limitations
    ├── deployment.md           # Step-by-step Streamlit Cloud deployment guide
    ├── demo_script.md          # 5-minute presentation demonstration script
    ├── project_structure.md    # Repository file organization and module descriptions
    └── limitations.md          # Known limitations and realistic future roadmap
```

### Key Module Responsibilities

| Module / File | Primary Responsibility |
| :--- | :--- |
| [`app.py`](file:///c:/Users/OMEN/OneDrive/Desktop/hireai_project/app.py) | Streamlit dashboard UI rendering, progress tracking, and response display. |
| [`src/agent/orchestrator.py`](file:///c:/Users/OMEN/OneDrive/Desktop/hireai_project/src/agent/orchestrator.py) | Central coordinator orchestrating the 9-stage analysis pipeline. |
| [`src/agent/planner.py`](file:///c:/Users/OMEN/OneDrive/Desktop/hireai_project/src/agent/planner.py) | Translates natural language questions into structured `AnalysisPlan` with Pandas code. |
| [`src/agent/answer_generator.py`](file:///c:/Users/OMEN/OneDrive/Desktop/hireai_project/src/agent/answer_generator.py) | Generates plain-English explanations with strict numerical grounding checks. |
| [`src/execution/validator.py`](file:///c:/Users/OMEN/OneDrive/Desktop/hireai_project/src/execution/validator.py) | AST syntax validator blocking unauthorized imports, builtins, and OS calls. |
| [`src/execution/executor.py`](file:///c:/Users/OMEN/OneDrive/Desktop/hireai_project/src/execution/executor.py) | Sandboxed Python execution runner enforcing thread timeouts. |
| [`src/execution/normalizer.py`](file:///c:/Users/OMEN/OneDrive/Desktop/hireai_project/src/execution/normalizer.py) | Standardizes heterogeneous outputs (scalars, Series, tables) into contract objects. |
| [`src/data/profiler.py`](file:///c:/Users/OMEN/OneDrive/Desktop/hireai_project/src/data/profiler.py) | Extracts dataset metrics, semantic column types, sample data, and summaries. |
| [`src/visualization/charts.py`](file:///c:/Users/OMEN/OneDrive/Desktop/hireai_project/src/visualization/charts.py) | Generates interactive Plotly bar, line, scatter, and histogram charts. |

---

## 16 . Demo screenshots

### with amazon books dataset

![alt text](<Screenshot 2026-08-15 031123.png>)
![alt text](<Screenshot 2026-08-15 031202.png>)
![alt text](<Screenshot 2026-08-15 031233.png>)
![alt text](<Screenshot 2026-08-15 031300.png>)

### with sales dataset

![alt text](<Screenshot 2026-08-15 031803.jpg>)
![alt text](<Screenshot 2026-08-15 031828.jpg>)
![alt text](<Screenshot 2026-08-15 031950.jpg>)
![alt text](<Screenshot 2026-08-15 032011.jpg>)

## 17. ACKNOWLEDGMENTS & TECHNOLOGY STACK

- **UI Framework:** [Streamlit](https://streamlit.io/) (v1.30+)
- **Data Engine:** [Pandas](https://pandas.pydata.org/) & [NumPy](https://numpy.org/)
- **Spreadsheet Parsing:** [OpenPyXL](https://openpyxl.readthedocs.io/)
- **Schema Validation:** [Pydantic](https://docs.pydantic.dev/) (v2)
- **Interactive Visualizations:** [Plotly](https://plotly.com/python/)
- **AI Integration:** [OpenAI Python SDK](https://github.com/openai/openai-python) (OpenRouter / OpenAI APIs)
- **Testing:** [Pytest](https://pytest.org/)
