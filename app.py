import streamlit as st
import pandas as pd
import logging
from src.data.loader import load_file, inspect_excel_sheets
from src.data.validators import validate_uploaded_file, validate_dataframe
from src.data.profiler import profile_dataframe
from src.ui.state import initialize_state
from src.ui.components import render_supporting_table, get_example_questions
from src.agent.orchestrator import Orchestrator
from src.visualization.charts import create_visualization
from src.models import AnalysisPlan, NormalizedResult, AnswerResult
from src.config import validate_application_configuration, OPENAI_API_KEY, OPENROUTER_API_KEY

logger = logging.getLogger("app")

# 1. Initialize UI Session State
initialize_state()

# 2. Run Health Check
config_ok, config_errors = validate_application_configuration()
if not config_ok:
    st.error(f"Application Health Check Failed: {', '.join(config_errors)}")
    st.stop()

# Set page configuration
st.set_page_config(
    page_title="CSV / Excel Data Q&A Agent",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Visual Consistency and Clean Presentation
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');
    
    html, body, [class*="css"], .stMarkdown {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Outfit', sans-serif;
        font-weight: 700;
        letter-spacing: -0.3px;
    }

    .app-header {
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.08) 0%, rgba(6, 182, 212, 0.03) 100%);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 2rem;
        margin-bottom: 2rem;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
    }

    .main-title {
        font-size: 2.3rem;
        font-weight: 800;
        margin-bottom: 0.4rem;
        color: #F8FAFC;
        background: linear-gradient(90deg, #FFFFFF 0%, #CBD5E1 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .subtitle {
        color: #94A3B8;
        font-size: 1.05rem;
        margin-bottom: 0.8rem;
    }

    .status-badge-loaded {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(16, 185, 129, 0.12);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.28);
        padding: 5px 14px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        box-shadow: 0 2px 10px rgba(16, 185, 129, 0.1);
    }

    .metric-card {
        background: rgba(30, 41, 59, 0.45);
        backdrop-filter: blur(8px);
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        padding: 1.1rem;
        text-align: center;
        transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        border-color: rgba(99, 102, 241, 0.35);
        box-shadow: 0 6px 20px rgba(99, 102, 241, 0.08);
    }

    .metric-label {
        font-size: 0.78rem;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        margin-bottom: 0.35rem;
        font-weight: 600;
    }

    .metric-val {
        font-size: 1.45rem;
        font-weight: 700;
        color: #F8FAFC;
        word-break: break-word;
    }

    /* Visually prominent glowing Answer Container */
    .answer-container {
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.07) 0%, rgba(6, 182, 212, 0.03) 100%);
        border-left: 5px solid #6366F1;
        border-right: 1px solid rgba(99, 102, 241, 0.12);
        border-top: 1px solid rgba(99, 102, 241, 0.12);
        border-bottom: 1px solid rgba(99, 102, 241, 0.12);
        border-radius: 12px;
        padding: 1.8rem;
        margin: 1.5rem 0;
        box-shadow: 0 4px 24px rgba(99, 102, 241, 0.1);
    }
    
    .answer-header {
        font-size: 0.82rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: #818CF8;
        font-weight: 700;
        margin-bottom: 0.5rem;
    }
    
    .answer-text {
        font-size: 1.38rem;
        font-weight: 700;
        color: #FFFFFF;
        line-height: 1.45;
    }

    .section-title {
        font-size: 0.92rem;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: #94A3B8;
        font-weight: 700;
        margin-top: 1.6rem;
        margin-bottom: 0.6rem;
        border-left: 3px solid rgba(255, 255, 255, 0.15);
        padding-left: 8px;
    }

    .anti-hallucination-card {
        background: rgba(30, 41, 59, 0.3);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 8px;
        padding: 0.9rem 1.1rem;
        font-size: 0.82rem;
        color: #94A3B8;
        line-height: 1.45;
        margin-top: 1.5rem;
    }

    /* Custom cards for Data Quality issues */
    .dq-issue-card {
        padding: 0.85rem 1.1rem;
        border-radius: 10px;
        margin-bottom: 0.65rem;
        border: 1px solid rgba(255, 255, 255, 0.04);
        display: flex;
        align-items: flex-start;
        gap: 12px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
    }
    
    .dq-critical {
        background: rgba(244, 63, 94, 0.04);
        border-left: 4px solid #F43F5E;
    }
    
    .dq-warning {
        background: rgba(245, 158, 11, 0.04);
        border-left: 4px solid #F59E0B;
    }
    
    .dq-info {
        background: rgba(99, 102, 241, 0.04);
        border-left: 4px solid #6366F1;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- SIDEBAR -----------------
with st.sidebar:
    st.markdown("""
    <div style='padding-bottom: 0.8rem;'>
        <h3 style='margin-bottom: 0.2rem;'>📊 Data Q&A Agent</h3>
        <p style='color: #94A3B8; font-size: 0.85rem;'>Spreadsheet Intelligence</p>
    </div>
    """, unsafe_allow_html=True)
    st.write("---")
    st.markdown("**Supported file formats:**")
    st.markdown("• CSV (`.csv`)\n• Excel (`.xlsx`)")
    st.write("---")
    st.caption("Internship Demonstration Build • Sprint 15 Polish")

# ----------------- APPLICATION HEADER -----------------
has_active_dataset = (
    st.session_state.dataframe is not None and 
    st.session_state.profile is not None
)

header_html = """
<div class="app-header">
    <div class="main-title">CSV / Excel Data Q&A Agent</div>
    <div class="subtitle">Ask questions about your spreadsheet using real computation.</div>
"""
if has_active_dataset:
    header_html += """
    <div style="margin-top: 0.4rem;">
        <span class="status-badge-loaded">✓ Dataset loaded</span>
    </div>
    """
header_html += "</div>"

st.markdown(header_html, unsafe_allow_html=True)

# ----------------- FILE UPLOADER -----------------
uploaded_file = st.file_uploader(
    "Choose a CSV or Excel (XLSX) file",
    type=["csv", "xlsx"],
    help="Upload a CSV or Excel spreadsheet to begin."
)

# Helper function to reset all Q&A and active dataset states
def reset_qa_state():
    st.session_state.question = ""
    st.session_state.answer_result = None
    st.session_state.clarification_state = None

def reset_all_dataset_state():
    st.session_state.dataframe = None
    st.session_state.profile = None
    st.session_state.file_name = None
    st.session_state.active_sheet = None
    st.session_state.sheet_names = []
    reset_qa_state()

# Handle new dataset upload or file change
if uploaded_file is not None:
    filename = uploaded_file.name
    
    # 10. NEW DATASET RESET: Check if a new/different dataset is uploaded
    if st.session_state.file_name != filename:
        st.session_state.file_name = filename
        st.session_state.dataframe = None
        st.session_state.profile = None
        st.session_state.active_sheet = None
        st.session_state.sheet_names = []
        reset_qa_state()

    is_valid_file, err_msg = validate_uploaded_file(uploaded_file)
    
    if not is_valid_file:
        st.error(f"❌ File Validation Failed: {err_msg}")
        st.session_state.dataframe = None
        st.session_state.profile = None
    else:
        file_type = "csv" if filename.lower().endswith(".csv") else "xlsx"
        selected_sheet = None
        
        if file_type == "xlsx":
            try:
                sheet_names = inspect_excel_sheets(uploaded_file)
                st.session_state.sheet_names = sheet_names
                
                idx = 0
                if st.session_state.active_sheet in sheet_names:
                    idx = sheet_names.index(st.session_state.active_sheet)
                    
                selected_sheet = st.selectbox(
                    "Select Excel Sheet:",
                    options=sheet_names,
                    index=idx,
                    help="Choose the workbook sheet to analyze."
                )
                
                if st.session_state.active_sheet != selected_sheet:
                    st.session_state.active_sheet = selected_sheet
                    st.session_state.dataframe = None
                    st.session_state.profile = None
                    reset_qa_state()
            except Exception as e:
                st.error(f"Error inspecting Excel sheets: {str(e)}")
                
        # Perform Load if not already in session state
        if st.session_state.dataframe is None:
            with st.spinner("Loading and profiling dataset..."):
                load_result = load_file(uploaded_file, sheet_name=selected_sheet)
                
            if not load_result.success:
                st.error(f"❌ Load Error: {load_result.error}")
                st.session_state.dataframe = None
                st.session_state.profile = None
            else:
                df = load_result.dataframe
                is_valid_df, df_err = validate_dataframe(df)
                
                if not is_valid_df:
                    st.error(f"❌ Data Quality Issue: {df_err}")
                    st.session_state.dataframe = None
                    st.session_state.profile = None
                else:
                    st.session_state.dataframe = df
                    profile = profile_dataframe(df)
                    st.session_state.profile = profile
                    st.rerun()

# ----------------- ACTIVE DATASET FLOW -----------------
if st.session_state.profile is not None and st.session_state.dataframe is not None:
    profile = st.session_state.profile
    df = st.session_state.dataframe
    
    # 2. DATASET INFORMATION: Compact metrics
    date_range_str = "N/A"
    if profile.date_columns:
        date_mins = [col.date_min for col in profile.columns if col.semantic_type == "date" and col.date_min]
        date_maxs = [col.date_max for col in profile.columns if col.semantic_type == "date" and col.date_max]
        if date_mins and date_maxs:
            date_range_str = f"{min(date_mins)} to {max(date_maxs)}"
        else:
            date_range_str = f"{len(profile.date_columns)} date column(s)"

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Rows</div><div class="metric-val">{profile.row_count:,}</div></div>', unsafe_allow_html=True)
    with m2:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Columns</div><div class="metric-val">{profile.column_count:,}</div></div>', unsafe_allow_html=True)
    with m3:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Date Range</div><div class="metric-val" style="font-size: 1.05rem;">{date_range_str}</div></div>', unsafe_allow_html=True)
    with m4:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Numeric Columns</div><div class="metric-val">{len(profile.numeric_columns)}</div></div>', unsafe_allow_html=True)

    # Data Quality Section (Sprint 19)
    if profile.data_quality is not None:
        report = profile.data_quality
        num_issues = len(report.issues)
        
        st.write("")
        st.markdown("<div class='section-title'>Data Quality</div>", unsafe_allow_html=True)
        if num_issues == 0:
            st.success("✓ No major data quality issues detected.")
        else:
            severity_emoji = "⚠" if report.overall_status == "WARNING" else "🚨"
            status_text = f"{severity_emoji} {num_issues} data quality issue{'s' if num_issues > 1 else ''} detected."
            
            with st.expander(status_text, expanded=False):
                for issue in report.issues:
                    severity_class = "dq-critical" if issue.severity == "critical" else ("dq-warning" if issue.severity == "warning" else "dq-info")
                    col_text = f"Column: <code>{issue.column}</code>" if issue.column else "Table-level"
                    st.markdown(f"""
                    <div class="dq-issue-card {severity_class}">
                        <div style="font-weight: 700; text-transform: uppercase; font-size: 0.72rem; letter-spacing: 0.8px; margin-top: 2px;">
                            [{issue.severity}]
                        </div>
                        <div>
                            <div style="font-weight: 600; font-size: 0.88rem; margin-bottom: 0.2rem; color: #F1F5F9;">
                                {col_text}
                            </div>
                            <div style="font-size: 0.84rem; color: #94A3B8; line-height: 1.45;">{issue.message}</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

    # 3. DATA PREVIEW (First 10 rows)
    st.write("")
    st.markdown("<div class='section-title'>Data Preview</div>", unsafe_allow_html=True)
    st.caption("Showing first 10 rows")
    st.dataframe(df.head(10), use_container_width=True)

    # 2. DATASET SCHEMA: Expandable Section
    with st.expander("View dataset schema", expanded=False):
        schema_records = []
        for col in profile.columns:
            meta_details = ""
            if col.semantic_type == "numeric":
                meta_details = f"Min: {col.min_value}, Max: {col.max_value}, Mean: {col.mean_value:.2f}"
            elif col.semantic_type == "date":
                meta_details = f"Range: {col.date_min} to {col.date_max}"
            elif col.semantic_type in ["categorical", "boolean"]:
                meta_details = f"Top Values: {col.top_values}"
                
            schema_records.append({
                "Column Name": col.name,
                "Pandas Dtype": col.dtype,
                "Semantic Type": col.semantic_type,
                "Nullable": "Yes" if col.nullable else "No",
                "Missing Count": f"{col.null_count} ({col.null_percentage:.1%})",
                "Unique Values": col.unique_count,
                "Sample Values": str(col.sample_values),
                "Metadata Details": meta_details
            })
        st.dataframe(pd.DataFrame(schema_records), use_container_width=True)

    # 4. QUESTION EXPERIENCE: Visually prominent with dynamic suggestions
    st.write("---")
    st.markdown("<div class='section-title'>Ask a question about your data...</div>", unsafe_allow_html=True)
    
    # 3-5 Dynamically generated example questions
    example_qs = get_example_questions(profile)
    st.caption("💡 Example questions:")
    
    cols_eq = st.columns(len(example_qs))
    for idx, eq in enumerate(example_qs):
        with cols_eq[idx]:
            if st.button(eq, key=f"eq_btn_{idx}", use_container_width=True):
                st.session_state.question = eq
                st.session_state.answer_result = None
                st.rerun()

    # Question Input
    q_input = st.text_input(
        "Ask a question about your data...",
        value=st.session_state.question,
        placeholder="e.g. Which department has the highest average salary? / What is the total revenue?",
        key="text_q_input",
        label_visibility="collapsed"
    )

    if q_input != st.session_state.question:
        st.session_state.question = q_input
        st.session_state.answer_result = None
        st.session_state.clarification_state = None
        st.rerun()

    run_btn = st.button("Run Analytics Pipeline", type="primary", use_container_width=False)

    # 8. LOADING STATES & EXECUTION
    should_run = run_btn or st.session_state.get("auto_run", False)
    if should_run and st.session_state.question:
        st.session_state.auto_run = False
        if not OPENAI_API_KEY and not OPENROUTER_API_KEY:
            st.session_state.answer_result = AnswerResult(
                success=False,
                answer="AI analysis is not configured. Please configure the OpenAI API key.",
                calculation_summary="",
                columns_used=[],
                computation_code="",
                error="API_KEY_MISSING"
            )
        else:
            st.session_state.clarification_state = None
            with st.status("Analyzing question...", expanded=True) as status_box:
                def on_progress(stage_name: str):
                    status_box.write(f"✓ {stage_name}")
                    status_box.update(label=f"Analysis in progress: {stage_name}...")

                orchestrator = Orchestrator()
                answer_res = orchestrator.answer_question(
                    st.session_state.question,
                    df,
                    profile,
                    progress_callback=on_progress
                )
                if answer_res.error == "NEEDS_CLARIFICATION":
                    status_box.update(label="Ambiguity detected", state="complete", expanded=False)
                    st.session_state.clarification_state = {
                        "original_question": st.session_state.question,
                        "clarification_question": answer_res.clarification_question,
                        "suggested_options": answer_res.suggested_options
                    }
                    st.session_state.answer_result = None
                elif answer_res.error == "UNSUPPORTED":
                    status_box.update(label="Unsupported query", state="complete", expanded=False)
                    st.session_state.answer_result = answer_res
                else:
                    if answer_res.success:
                        status_box.update(label="✓ Analysis complete", state="complete", expanded=False)
                    else:
                        status_box.update(label="Analysis could not complete", state="error", expanded=False)
                    st.session_state.answer_result = answer_res

    # 8.5 Ambiguity Clarification Block
    if st.session_state.clarification_state is not None:
        clar_state = st.session_state.clarification_state
        st.warning("⚠️ Your question is ambiguous.")
        st.write(f"**{clar_state['clarification_question']}**")
        
        options = clar_state.get("suggested_options", [])
        cols = st.columns(len(options) if options else 1)
        for idx, opt in enumerate(options):
            with cols[idx % len(cols)]:
                if st.button(opt, key=f"clarify_btn_{idx}", use_container_width=True):
                    from src.agent.intent_analyzer import IntentAnalyzer
                    with st.spinner("Formulating clarified question..."):
                        analyzer = IntentAnalyzer()
                        clarified_question = analyzer.formulate_clarified_question(
                            clar_state["original_question"],
                            clar_state["clarification_question"],
                            opt
                        )
                    st.session_state.question = clarified_question
                    st.session_state.clarification_state = None
                    st.session_state.auto_run = True
                    st.rerun()

    # 5. ANSWER PRESENTATION & 9. ERROR STATES
    if st.session_state.answer_result is not None:
        ans_res = st.session_state.answer_result
        
        if not ans_res.success:
            # 9. ERROR STATES: Friendly user-understandable errors
            err = ans_res.error
            if err == "API_KEY_MISSING":
                user_err_msg = "AI analysis is not configured. Please configure the OpenAI API key."
            elif err == "UNSUPPORTED":
                user_err_msg = f"This type of analysis is not currently supported.\n\nExplanation: {ans_res.calculation_summary}"
            elif err in ("INSUFFICIENT_DATA", "NEEDS_CLARIFICATION"):
                user_err_msg = "I couldn't answer that from the available columns."
            elif err in ("INVALID_CODE", "UNSAFE_CODE", "EXECUTION_FAILED"):
                user_err_msg = "The requested calculation could not be executed safely."
            elif err in ("TIMEOUT", "EXECUTION_TIMEOUT"):
                user_err_msg = "The calculation took too long to complete."
            elif err in ("PLANNING_FAILED", "PLANNING_ERROR", "LLM_FAILURE", "LLM_ERROR"):
                user_err_msg = "The analysis service is temporarily unavailable."
            elif err == "INVALID_QUESTION":
                user_err_msg = "Please enter a valid question about your data."
            elif err == "NO_RESULT":
                user_err_msg = "No result was returned from computation."
            else:
                user_err_msg = "The analysis service is temporarily unavailable."
            st.error(f"❌ {user_err_msg}")
        else:
            # 1. ANSWER (Prominent)
            answer_text = ans_res.answer if ans_res.answer else "Calculation successful."
            st.markdown(f"""
            <div class="answer-container">
                <div class="answer-header">ANSWER</div>
                <div class="answer-text">{answer_text}</div>
            </div>
            """, unsafe_allow_html=True)

            # 2. CALCULATION
            st.markdown("<div class='section-title'>CALCULATION</div>", unsafe_allow_html=True)
            st.write(ans_res.calculation_summary or "Calculated directly using structured Pandas operations.")

            # 3. SUPPORTING DATA
            st.markdown("<div class='section-title'>SUPPORTING DATA</div>", unsafe_allow_html=True)
            norm_type = "empty"
            scalar_val = None
            if ans_res.execution:
                if ans_res.supporting_table:
                    norm_type = "table"
                elif isinstance(ans_res.execution.result, (int, float, str, bool)):
                    norm_type = "scalar"
                    scalar_val = ans_res.execution.result
                    
            rebuilt_norm = NormalizedResult(
                result_type=norm_type,
                scalar=scalar_val,
                table=ans_res.supporting_table,
                columns=ans_res.columns_used,
                row_count=len(ans_res.supporting_table) if ans_res.supporting_table else 1,
                display_text=ans_res.calculation_summary
            )
            render_supporting_table(rebuilt_norm)

            # 4. VISUALIZATION
            if ans_res.visualization_type and ans_res.visualization_type != "none":
                st.markdown("<div class='section-title'>VISUALIZATION</div>", unsafe_allow_html=True)
                dummy_plan = AnalysisPlan(
                    question=st.session_state.question,
                    intent="",
                    interpretation=ans_res.interpretation or "",
                    columns_used=ans_res.columns_used,
                    calculation="",
                    generated_code=ans_res.computation_code,
                    visualization=ans_res.visualization_type,
                    status="SUCCESS",
                    reasoning_summary=ans_res.calculation_summary
                )
                try:
                    fig = create_visualization(dummy_plan, rebuilt_norm)
                    if fig is not None:
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.caption("Visualization unavailable for this result.")
                except Exception as e:
                    logger.error(f"UI visualization rendering failed: {str(e)}")
                    st.caption("Visualization unavailable for this result.")

            # 6. COMPUTATION EVIDENCE
            with st.expander("HOW WAS THIS CALCULATED?", expanded=False):
                st.markdown("**Question interpretation**")
                interpretation_text = ans_res.interpretation or ans_res.calculation_summary
                st.write(interpretation_text or "Question mapped to pandas aggregation operations.")
                
                st.markdown("**Columns used**")
                if ans_res.columns_used:
                    st.write(", ".join([f"`{c}`" for c in ans_res.columns_used]))
                else:
                    st.write("None")
                    
                st.markdown("**Generated Pandas code**")
                st.code(ans_res.computation_code, language="python")
                
                exec_time_ms = ans_res.execution.execution_time_ms if ans_res.execution else 0.0
                exec_status = "Completed successfully" if (ans_res.execution and ans_res.execution.success) else "Completed"
                
                st.markdown(f"**Execution status:** `{exec_status}`")
                st.markdown(f"**Execution time:** `{exec_time_ms:.2f} ms`")

            # 7. ANTI-HALLUCINATION MESSAGE
            st.markdown("""
            <div class="anti-hallucination-card">
                🛡️ <strong>Note:</strong> Numbers are computed from your uploaded dataset using Python/Pandas. The AI interprets the question and explains the computed result; it does not calculate the numbers itself.
            </div>
            """, unsafe_allow_html=True)
else:
    # 9. No file state
    reset_all_dataset_state()
    st.info("Upload a CSV or Excel file to begin.")
