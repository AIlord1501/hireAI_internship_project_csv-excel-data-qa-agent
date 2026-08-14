# Configuration module supporting environment variables and Streamlit secrets
import os
import streamlit as st
from dotenv import load_dotenv

# Load local .env if present
load_dotenv()

def get_config_value(key: str, default: str = "") -> str:
    """Retrieves configuration from Streamlit secrets or environment variables."""
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return os.getenv(key, default)

# Credentials (do not hardcode actual values)
OPENAI_API_KEY = get_config_value("OPENAI_API_KEY", "")
OPENAI_MODEL = get_config_value("OPENAI_MODEL", "gpt-4o-mini")

# OpenRouter settings
OPENROUTER_API_KEY = get_config_value("OPENROUTER_API_KEY", OPENAI_API_KEY)
OPENROUTER_BASE_URL = get_config_value("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OPENROUTER_MODEL = get_config_value("OPENROUTER_MODEL", "meta-llama/llama-3.1-8b-instruct")

# Resource & Upload Limits
MAX_UPLOAD_MB = int(get_config_value("MAX_UPLOAD_MB", "200"))
MAX_ROWS = int(get_config_value("MAX_ROWS", "100000"))
MAX_COLUMNS = int(get_config_value("MAX_COLUMNS", "100"))
MAX_EXECUTION_SECONDS = int(get_config_value("MAX_EXECUTION_SECONDS", get_config_value("EXECUTION_TIMEOUT_SECONDS", "30")))
MAX_DISPLAY_ROWS = int(get_config_value("MAX_DISPLAY_ROWS", "50"))

def validate_application_configuration() -> tuple[bool, list[str]]:
    """Lightweight health check verifying configuration integrity and runtime dependencies."""
    errors = []
    
    # Check dependencies availability
    required_packages = ["streamlit", "pandas", "numpy", "openpyxl", "plotly", "pydantic", "openai"]
    import importlib
    for pkg in required_packages:
        try:
            importlib.import_module(pkg)
        except ImportError:
            errors.append(f"Missing runtime dependency package: '{pkg}'")
            
    return len(errors) == 0, errors
