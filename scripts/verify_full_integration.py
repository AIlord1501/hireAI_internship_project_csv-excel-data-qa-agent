# Full integration verification script checking both Sprint 18 (Clarification) and Sprint 19 (Data Quality)
import sys
import os
import pandas as pd
import numpy as np

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agent.orchestrator import Orchestrator
from src.agent.intent_analyzer import IntentAnalyzer
from src.data.profiler import profile_dataframe

def main():
    print("==================================================")
    print("         FULL INTEGRATION RUN & VERIFY            ")
    print("==================================================")
    
    # Check dataset
    csv_path = "data/sample_sales.csv"
    if not os.path.exists(csv_path):
        print(f"Error: dataset {csv_path} not found.")
        sys.exit(1)
        
    df_sales = pd.read_csv(csv_path)
    orchestrator = Orchestrator()
    intent_analyzer = IntentAnalyzer()

    # ==================================================
    # SPRINT 18: QUESTION CLARIFICATION CHECKS
    # ==================================================
    print("\n--- [Sprint 18] Question Clarification ---")
    
    # 1. Aggregation Query
    q1 = "What is the total revenue?"
    print(f"Testing READY aggregation: '{q1}'")
    res1 = orchestrator.answer_question(q1, df_sales)
    print(f"  Success: {res1.success} | Answer: {res1.answer}")
    if not res1.success:
        print("  FAIL: Aggregation query should succeed.")
        sys.exit(1)
        
    # 2. Ranking Query
    q2 = "Which region generated the most revenue?"
    print(f"Testing READY ranking: '{q2}'")
    res2 = orchestrator.answer_question(q2, df_sales)
    print(f"  Success: {res2.success} | Answer: {res2.answer}")
    if not res2.success:
        print("  FAIL: Ranking query should succeed.")
        sys.exit(1)

    # 3. Ambiguous Query
    q3 = "What performed best?"
    print(f"Testing NEEDS_CLARIFICATION: '{q3}'")
    res3 = orchestrator.answer_question(q3, df_sales)
    print(f"  Success: {res3.success} | Status: {res3.error}")
    print(f"  Clarification Prompt: {res3.clarification_question}")
    print(f"  Options: {res3.suggested_options}")
    if res3.success or res3.error != "NEEDS_CLARIFICATION":
        print("  FAIL: Query should trigger NEEDS_CLARIFICATION.")
        sys.exit(1)
        
    # Simulate Clarification Reformulation
    selected_option = "Revenue"
    print(f"  Simulating selection: '{selected_option}'")
    clarified_q = intent_analyzer.formulate_clarified_question(
        q3, res3.clarification_question, selected_option
    )
    print(f"  Reformulated: '{clarified_q}'")
    res_clarified = orchestrator.answer_question(clarified_q, df_sales)
    print(f"  Clarified Run Success: {res_clarified.success} | Answer: {res_clarified.answer}")
    if not res_clarified.success:
        print("  FAIL: Clarified question execution failed.")
        sys.exit(1)
        
    # 4. Unsupported Query
    q4 = "What will revenue be next year?"
    print(f"Testing UNSUPPORTED: '{q4}'")
    res4 = orchestrator.answer_question(q4, df_sales)
    print(f"  Success: {res4.success} | Status: {res4.error} | Explanation: {res4.calculation_summary}")
    if res4.success or res4.error != "UNSUPPORTED":
        print("  FAIL: Query should trigger UNSUPPORTED.")
        sys.exit(1)

    # ==================================================
    # SPRINT 19: DATA QUALITY CHECKS
    # ==================================================
    print("\n--- [Sprint 19] Data Quality Intelligence ---")
    
    # 1. Clean dataset profiling
    profile_clean = profile_dataframe(df_sales)
    print(f"Profiling clean dataset: data_quality status = {profile_clean.data_quality.overall_status}")
    if profile_clean.data_quality.overall_status != "PASSED":
        print("  FAIL: Clean dataset should have PASSED quality status.")
        sys.exit(1)
        
    # 2. Dirty dataset profiling
    df_dirty = pd.DataFrame({
        "revenue": [100.0, np.nan, 300.0, 400.0, 500.0],
        "category": ["A", "B", "A", "A", None],
        "date": ["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04", "not-a-date"],
        "mixed_num": ["1.0", "two", "3.0", "4.0", "5.0"],
        "empty_col": [None, np.nan, None, np.nan, None],
        "high_null": [10.0, None, None, None, None]
    })
    # Add duplicate rows
    df_dirty = pd.concat([df_dirty, df_dirty.iloc[[0]]], ignore_index=True)
    
    print("Profiling synthetic dirty dataset...")
    profile_dirty = profile_dataframe(df_dirty)
    dq = profile_dirty.data_quality
    print(f"  Dirty overall status: {dq.overall_status} | Issues count: {len(dq.issues)}")
    
    detected_types = [issue.issue_type for issue in dq.issues]
    print(f"  Detected issue types: {detected_types}")
    
    expected_types = ["duplicate_rows", "empty_column", "high_null_percentage", "missing_values", "invalid_dates", "invalid_numeric"]
    for t in expected_types:
        if t not in detected_types:
            print(f"  FAIL: Missing expected quality issue type '{t}'")
            sys.exit(1)
    print("  SUCCESS: All expected quality issue types detected correctly.")
    
    # 3. Relevant warning mapping check
    q_dq = "What is the sum of high_null?"
    print(f"Running query targeting dirty column: '{q_dq}'")
    res_dq = orchestrator.answer_question(q_dq, df_dirty, profile_dirty)
    print(f"  Answer: {res_dq.answer}")
    if "missing" not in res_dq.answer.lower() and "null" not in res_dq.answer.lower():
        print("  FAIL: Expected warning note about missing values to be in answer.")
        sys.exit(1)
        
    print("\n==================================================")
    print("       ALL FULL INTEGRATION CHECKS PASSED         ")
    print("==================================================")

if __name__ == "__main__":
    main()
