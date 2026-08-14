# Integration verification script for Sprint 19 (Data Quality Intelligence)
import sys
import os
import pandas as pd
import numpy as np

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data.profiler import profile_dataframe
from src.agent.orchestrator import Orchestrator

def main():
    print("=== SPRINT 19 DATA QUALITY VERIFICATION ===")
    
    # 1. Profile a clean dataset (sample_sales.csv)
    csv_path = "data/sample_sales.csv"
    if os.path.exists(csv_path):
        df_clean = pd.read_csv(csv_path)
        profile_clean = profile_dataframe(df_clean)
        print(f"\n[Test 1] Profiling clean dataset: {csv_path}")
        print(f"Overall status: {profile_clean.data_quality.overall_status}")
        print(f"Issues detected: {len(profile_clean.data_quality.issues)}")
        if profile_clean.data_quality.overall_status != "PASSED":
            print("FAIL: Expected clean dataset to pass.")
            sys.exit(1)
            
    # 2. Profile a dirty dataset
    print("\n[Test 2] Profiling synthetic dirty dataset...")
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
    
    profile_dirty = profile_dataframe(df_dirty)
    dq = profile_dirty.data_quality
    print(f"Dirty dataset overall status: {dq.overall_status}")
    print(f"Total issues detected: {len(dq.issues)}")
    
    # Check issue types
    detected_types = [issue.issue_type for issue in dq.issues]
    print(f"Detected issue types: {detected_types}")
    
    expected_types = ["duplicate_rows", "empty_column", "high_null_percentage", "missing_values", "invalid_dates", "invalid_numeric"]
    for t in expected_types:
        if t not in detected_types:
            print(f"FAIL: Missing expected quality issue type '{t}'")
            sys.exit(1)
    print("SUCCESS: All expected quality issue types detected correctly.")
    
    # 3. Test question relevance filtering during answer explanation
    print("\n[Test 3] Verifying relevant warnings are included in explanation fallback...")
    orchestrator = Orchestrator()
    
    # Ask a question about 'high_null' column
    res_high_null = orchestrator.answer_question("What is the sum of high_null?", df_dirty, profile_dirty)
    print(f"Query: 'What is the sum of high_null?'")
    print(f"Answer: {res_high_null.answer}")
    if "missing" not in res_high_null.answer.lower() and "null" not in res_high_null.answer.lower():
        print("FAIL: Expected warning about missing values/high nulls to be in answer.")
        sys.exit(1)
        
    print("\n=== ALL DATA QUALITY VERIFICATION PASSED ===")

if __name__ == "__main__":
    main()
