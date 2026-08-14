# UI state manager for Streamlit session variables
import streamlit as st

def initialize_state():
    """Initializes all Streamlit session state keys with sensible defaults."""
    if "dataframe" not in st.session_state:
        st.session_state["dataframe"] = None
    if "profile" not in st.session_state:
        st.session_state["profile"] = None
    if "active_sheet" not in st.session_state:
        st.session_state["active_sheet"] = None
    if "sheet_names" not in st.session_state:
        st.session_state["sheet_names"] = []
    if "question" not in st.session_state:
        st.session_state["question"] = ""
    if "answer_result" not in st.session_state:
        st.session_state["answer_result"] = None
    if "file_name" not in st.session_state:
        st.session_state["file_name"] = None
    if "clarification_state" not in st.session_state:
        st.session_state["clarification_state"] = None
    if "auto_run" not in st.session_state:
        st.session_state["auto_run"] = False

