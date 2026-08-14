# Docker Containerization Guide

This document provides a comprehensive operational guide for containerizing, building, running, and managing the **CSV / Excel Data Q&A Agent** using Docker and Docker Compose.

---

## 1. Why Docker is Used

Containerizing the **CSV / Excel Data Q&A Agent** provides:
- **Environment Parity:** Guarantees that the application runs identically across development, staging, and production environments without environment drift or dependency mismatches.
- **Simplified Deployment:** Encapsulates Python 3.12, system dependencies, libraries (`pandas`, `streamlit`, `openpyxl`, `plotly`, `openai`), and configuration into a single portable image artifact.
- **Process Isolation:** Runs the Streamlit application as a non-privileged `appuser` (UID 1000) inside an isolated container file system.

---

## 2. Prerequisites

- **Docker Desktop** (or Docker Engine 20.10+) installed and running.
- **Docker Compose** (V2 CLI plugin `docker compose` or `docker-compose`).
- An active **OpenRouter API Key** or **OpenAI API Key** stored in a local `.env` file.

---

## 3. Building the Image

Build the container image using the project's root `Dockerfile`:

```bash
docker build -t csv-excel-data-qa-agent:latest .
```

### Dockerfile Architecture Highlights:
- **Base Image:** `python:3.12-slim` (Minimal, security-patched Linux distribution).
- **Layer Caching:** Copies `requirements.txt` and executes `pip install --no-cache-dir` before copying source code.
- **Non-Root Execution:** Creates user `appuser` (`uid: 1000`) and transfers ownership of `/app`.
- **Port:** Exposes port `8501`.
- **Healthcheck:** Built-in Python `urllib` probe targeting `http://localhost:8501/_stcore/health`.

---

## 4. Running the Container

Run the built image using a `.env` file to inject runtime secrets:

```bash
# On Linux / macOS / Windows PowerShell
docker run --rm -it \
  --name csv-excel-qa-app \
  --env-file .env \
  -p 8501:8501 \
  csv-excel-data-qa-agent:latest
```

Access the Streamlit user interface in your web browser at:
[http://localhost:8501](http://localhost:8501)

---

## 5. Passing Environment Variables

The application does **NOT** bake secrets or `.env` files into the Docker image (guaranteed via `.dockerignore`). API credentials must be supplied dynamically at container startup.

### Option A: Using `.env` File (Recommended)
Ensure your `.env` file contains:
```ini
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_MODEL=meta-llama/llama-3.1-8b-instruct
```

Then run:
```bash
docker run --rm --env-file .env -p 8501:8501 csv-excel-data-qa-agent:latest
```

### Option B: Passing Environment Variables Directly
```bash
docker run --rm \
  -e OPENROUTER_API_KEY="sk-or-v1-..." \
  -e OPENROUTER_MODEL="meta-llama/llama-3.1-8b-instruct" \
  -p 8501:8501 \
  csv-excel-data-qa-agent:latest
```

---

## 6. Port Mapping

Streamlit runs internally inside the container on port `8501`.
- `-p 8501:8501` maps host port `8501` to container port `8501`.
- If host port `8501` is already in use, map to a different host port (e.g., `-p 8080:8501`). Access at `http://localhost:8080`.

---

## 7. Health Check

The container includes a native Docker `HEALTHCHECK` probing Streamlit's internal health endpoint:

```dockerfile
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"
```

### Checking Container Health Status:
```bash
docker ps
```
The status column will display `(healthy)` once Streamlit initializes.

### Direct HTTP Probe:
```bash
curl http://localhost:8501/_stcore/health
# Expected Response: ok
```

> **Note:** The health check verifies that the Streamlit web server is alive and accepting traffic. It does **not** consume API credits or perform LLM calls.

---

## 8. Viewing Logs

Stream container output logs:

```bash
docker logs -f csv-excel-qa-app
```

---

## 9. Stopping the Container

To stop a running container:

```bash
docker stop csv-excel-qa-app
```

---

## 10. Rebuilding the Image

Whenever source code (`src/`), dependencies (`requirements.txt`), or `app.py` change, rebuild the image:

```bash
docker build --no-cache -t csv-excel-data-qa-agent:latest .
```

---

## 11. Docker Compose

For single-command container orchestration during local development:

### Start Application with Docker Compose:
```bash
docker compose up --build -d
```

### View Status & Logs:
```bash
docker compose ps
docker compose logs -f
```

### Stop & Down Application:
```bash
docker compose down
```

---

## 12. Security & Sandbox Boundary Disclaimer

> [!IMPORTANT]
> **Containerization vs. Code Execution Sandboxing:**
> Docker containerization isolates the host operating system from the running Streamlit Python application process. 
> 
> However, **within** the Python application process, the agent executes generated Pandas code inside the thread-isolated execution engine (`src/execution/executor.py`) guarded by Abstract Syntax Tree (AST) validation (`src/execution/validator.py`). 
> 
> Containerizing the app protects the underlying host machine from host OS access, but within the container runtime, the application retains its documented AST rules and 30-second thread execution timeout limits.

---

## 13. Troubleshooting

| Problem | Cause | Solution |
|:---|:---|:---|
| `API_KEY_MISSING` in UI | `.env` was not passed at startup | Add `--env-file .env` to `docker run`. |
| Port 8501 already bound | Local Streamlit instance running on host | Use `-p 8502:8501` to bind to a different host port. |
| Container status `(unhealthy)` | Streamlit failed startup health check | Run `docker logs csv-excel-qa-app` to inspect traceback. |
| Permission Denied on `/app` | Non-root `appuser` permission issue | Verify `chown -R appuser:appuser /app` in `Dockerfile`. |
