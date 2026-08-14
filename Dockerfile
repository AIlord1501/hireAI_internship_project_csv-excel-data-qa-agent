# Use small, trusted Python 3.12 slim base image
FROM python:3.12-slim

# Prevent Python from writing .pyc files and buffer stdout/stderr
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_HEADLESS=true

# Set working directory
WORKDIR /app

# Create a non-root system user and group
RUN groupadd -g 1000 appuser && \
    useradd -u 1000 -g appuser -m -s /bin/bash appuser

# Copy dependency definition file first to leverage Docker layer caching
COPY requirements.txt .

# Install dependencies into global environment without caching wheel files
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code, data, docs, and streamlit configuration
COPY app.py .
COPY src/ ./src/
COPY data/ ./data/
COPY docs/ ./docs/
COPY .streamlit/ ./.streamlit/

# Adjust file permissions for non-root user
RUN chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Expose Streamlit default port
EXPOSE 8501

# Add Docker Healthcheck verifying Streamlit health endpoint using Python urllib
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"

# Entrypoint command to start Streamlit application
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]
