# Cloud Deployment Manual

This manual provides complete step-by-step instructions for deploying the **CSV / Excel Data Q&A Agent** to **Streamlit Community Cloud** or containerized cloud runtimes.

---

## 1. Prerequisites

Before starting deployment, ensure you have:
1. A **GitHub account** with access to create repositories.
2. A **Streamlit Community Cloud** account linked to your GitHub.
3. An LLM API key (**OpenRouter API key** or **OpenAI API key**).

---

## 2. GitHub Repository Deployment Setup

1. Initialize git and commit all project files:
   ```bash
   git init
   git add .
   git commit -m "Deploy: Sprint 16 Complete Data Q&A Agent"
   ```

2. Create a remote repository on GitHub (e.g., `hireai-qa-agent`) and push the `main` branch:
   ```bash
   git remote add origin https://github.com/<your-username>/hireai-qa-agent.git
   git branch -M main
   git push -u origin main
   ```

---

## 3. Streamlit Community Cloud Configuration

1. Log into [Streamlit Community Cloud](https://share.streamlit.io/).
2. Click the **"New App"** button in the top-right corner.
3. Select your repository: `<your-username>/hireai-qa-agent`.
4. Set **Branch**: `main`.
5. Set **Main file path**: `app.py`.
6. Set **Python runtime version**: Select **3.11** or **3.12** in Advanced Settings (matches `runtime.txt`).

---

## 4. Environment Variables & Secrets Configuration

In the Streamlit Cloud deployment modal, open **"Advanced Settings..."** -> **"Secrets"** and enter the following configuration in TOML format:

```toml
# Primary / OpenRouter API configuration (Default)
OPENROUTER_API_KEY = "sk-or-v1-..."
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_MODEL = "meta-llama/llama-3.1-8b-instruct:free"

# Optional direct OpenAI configuration
OPENAI_API_KEY = "sk-..."
OPENAI_MODEL = "gpt-4o-mini"

# Guardrail & Resource Limits
MAX_UPLOAD_MB = 200
MAX_ROWS = 100000
MAX_COLUMNS = 100
MAX_EXECUTION_SECONDS = 30
MAX_DISPLAY_ROWS = 50
```

Click **Save** and then click **Deploy!**.

---

## 5. Deployment Verification & Testing

Once Streamlit finishes provisioning the container, perform the following verification checks on the live app:
1. **Header & Status:** Verify the title *"CSV / Excel Data Q&A Agent"* and subtitle render.
2. **File Ingestion:** Drag and drop `data/sample_sales.csv` or `data/sample_sales.xlsx`.
3. **Dataset Overview:** Confirm metrics (Rows, Columns, Date Range, Numeric Columns) and the preview table appear.
4. **Interactive Q&A:** Click an example question or enter *"What is the total revenue?"*.
5. **Answer Presentation:** Confirm the 5 sections appear:
   - `ANSWER`
   - `CALCULATION`
   - `SUPPORTING DATA`
   - `VISUALIZATION`
   - `HOW WAS THIS CALCULATED?`
6. **Computation Evidence:** Expand the evidence drawer to verify generated Python code and execution time.

---

## 6. Live Demo URL

- **Status:** Staging / Ready for deployment.
- **Deployment URL:** *To be populated upon connecting the repository to Streamlit Community Cloud (e.g., `https://<app-name>.streamlit.app`).*
