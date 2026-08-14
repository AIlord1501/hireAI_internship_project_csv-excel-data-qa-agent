# 5-Minute Internship Demonstration Script

This script provides a concise, professional, 5-minute demonstration walkthrough of the **CSV / Excel Data Q&A Agent**.

---

## Timeline & Presentation Flow

```
0:00 ──── 0:30 : Problem Statement
0:30 ──── 1:00 : Architecture & Data Flow
1:00 ──── 2:00 : Upload Spreadsheet (CSV & Multi-Sheet Excel)
2:00 ──── 3:00 : Ask Analytical Question & View Answer
3:00 ──── 3:45 : Inspect Computation Evidence & Code
3:45 ──── 4:30 : Upload Different Dataset (Reset Behavior)
4:30 ──── 5:00 : Anti-Hallucination Design & Conclusion
```

---

### [0:00 – 0:30] 1. Problem Statement
- **Presenter:**
  > *"When analysts and business stakeholders ask Large Language Models questions about spreadsheets, raw LLMs frequently hallucinate calculations, invent non-existent statistics, or drop decimal accuracy. LLMs are pattern matchers, not calculation engines.*
  > 
  > *Our solution—the **CSV / Excel Data Q&A Agent**—bridges natural language to real computation. The AI translates questions into verifiable Pandas operations, executes them in a sandboxed Python runtime, and grounds every number directly in real data."*

---

### [0:30 – 1:00] 2. Architecture & Data Flow
- **Presenter:**
  > *"The architecture follows a strict 5-stage pipeline:*
  > 1. *The **Data Loader & Profiler** extracts schema, types, and summary metadata.*
  > 2. *The **LLM Planner** converts the user question and schema into an `AnalysisPlan`.*
  > 3. *The **AST Code Validator** checks Python syntax against strict sandboxing rules, blocking file system, network, and arbitrary OS calls.*
  > 4. *The **Sandboxed Executor** runs the Pandas code against the active DataFrame with timeout enforcement.*
  > 5. *The **Answer Generator** verifies numerical grounding against the computed result before presenting the final answer."*

---

### [1:00 – 2:00] 3. Upload CSV/XLSX
- **Action:** Drag and drop `data/sample_sales.xlsx`.
- **Presenter:**
  > *"Let's upload a multi-sheet Excel workbook (`sample_sales.xlsx`). Notice that the application immediately inspects workbook sheets, allowing us to select between `Sales` and `Metadata`.*
  > 
  > *Once selected, the green **'✓ Dataset loaded'** status appears. We see compact dataset metrics: **1,000 rows**, **10 columns**, date range spanning 2025, and **4 numeric columns**.*
  > 
  > *We also see a capped 10-row preview and can expand **'View dataset schema'** to inspect missing value percentages, semantic types, and ranges without cluttering the screen."*

---

### [2:00 – 3:00] 4. Ask Analytical Question
- **Action:** Click one of the dynamically suggested questions: *"Which region generated the most revenue?"* or enter *"What is the total revenue by category?"* and click **Run Analytics Pipeline**.
- **Presenter:**
  > *"Notice the live operational loading indicator: it moves through **Understanding question**, **Planning computation**, **Validating computation**, **Running calculation**, and **Preparing answer**.*
  > 
  > *Once complete, the answer appears prominently:*
  > - **ANSWER:** Direct, clear natural language summary.
  > - **CALCULATION:** Plain-English explanation of the aggregation method.
  > - **SUPPORTING DATA:** Formatted table with thousand separators and exact values.
  > - **VISUALIZATION:** Interactive Plotly chart rendered automatically from the result.*"

---

### [3:00 – 3:45] 5. Show Computation Evidence
- **Action:** Expand the **"HOW WAS THIS CALCULATED?"** drawer.
- **Presenter:**
  > *"Full auditability is paramount. Inside 'How was this calculated?', we expose:*
  > 1. *The question interpretation and analysis intent.*
  > 2. *The exact columns utilized (`region`, `revenue`).*
  > 3. *The clean, generated Pandas computation code.*
  > 4. *The execution status and execution duration in milliseconds (e.g., 4.2 ms).*
  > 
  > *We never expose system prompts, API keys, or raw provider internals—only reproducible computational evidence."*

---

### [3:45 – 4:30] 6. Show Different Dataset & Reset Behavior
- **Action:** Drag and drop `data/test_datasets/employees.csv`.
- **Presenter:**
  > *"Now let's test a completely different domain: an HR dataset (`employees.csv`).*
  > 
  > *Observe the **Dataset Reset** behavior: previous answers, evidence, stale questions, and charts are cleared immediately. The newly ingested dataset becomes active.*
  > 
  > *Notice that the dynamic example questions automatically adapt to the new columns: **'Which department has the highest average salary?'** and **'What is the total salary?'**.*
  > 
  > *Running this calculates the department salary averages directly and updates the visualization instantly."*

---

### [4:30 – 5:00] 7. Anti-Hallucination Design & Conclusion
- **Presenter:**
  > *"Our anti-hallucination guardrail runs automated mathematical grounding: every single number in the natural language output is checked against the raw executor return object. If an LLM attempts to fabricate or drift on numbers, the system rejects the output and triggers a deterministic, verified fallback.*
  > 
  > *To summarize: 100% computational accuracy across our 10-question benchmark suite, sub-2-second latency, AST-validated security, and full computation auditability.*
  > 
  > *Thank you! I am happy to answer any questions."*
