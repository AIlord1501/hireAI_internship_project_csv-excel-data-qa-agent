# Sprint 18 Integration verification script.
import sys
import os
import pandas as pd

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agent.orchestrator import Orchestrator
from src.agent.intent_analyzer import IntentAnalyzer

def main():
    print("=== SPRINT 18 INTEGRATION VERIFICATION ===")
    
    # 1. Ingest sample sales dataset
    csv_path = "data/sample_sales.csv"
    if not os.path.exists(csv_path):
        print(f"Error: dataset {csv_path} not found.")
        sys.exit(1)
        
    print(f"Loading dataset: {csv_path}")
    df = pd.read_csv(csv_path)
    
    orchestrator = Orchestrator()
    intent_analyzer = IntentAnalyzer()
    
    # Test case 1: Clear aggregation
    q1 = "What is the total revenue?"
    print(f"\n[Test 1] Question: '{q1}'")
    res1 = orchestrator.answer_question(q1, df)
    print(f"Success: {res1.success}")
    print(f"Error status: {res1.error}")
    print(f"Answer: {res1.answer}")
    if not res1.success:
        print("FAIL: Expected query to succeed.")
        sys.exit(1)

    # Test case 2: Clear ranking
    q2 = "Which region generated the most revenue?"
    print(f"\n[Test 2] Question: '{q2}'")
    res2 = orchestrator.answer_question(q2, df)
    print(f"Success: {res2.success}")
    print(f"Error status: {res2.error}")
    print(f"Answer: {res2.answer}")
    if not res2.success:
        print("FAIL: Expected query to succeed.")
        sys.exit(1)

    # Test case 3: Ambiguous metric (NEEDS_CLARIFICATION)
    q3 = "What performed best?"
    print(f"\n[Test 3] Question: '{q3}'")
    res3 = orchestrator.answer_question(q3, df)
    print(f"Success: {res3.success}")
    print(f"Error status: {res3.error}")
    print(f"Clarification Q: {res3.clarification_question}")
    print(f"Suggested options: {res3.suggested_options}")
    if res3.success or res3.error != "NEEDS_CLARIFICATION":
        print("FAIL: Expected NEEDS_CLARIFICATION error status.")
        sys.exit(1)
    if not res3.clarification_question or not res3.suggested_options:
        print("FAIL: Missing clarification question or options.")
        sys.exit(1)
        
    # Simulate option selection (Revenue) and formulation
    selected_option = "Revenue"
    print(f"\n[Test 3.1] Simulating selection of option: '{selected_option}'")
    clarified_q = intent_analyzer.formulate_clarified_question(
        q3,
        res3.clarification_question,
        selected_option
    )
    print(f"Formulated clarified question: '{clarified_q}'")
    
    # Run clarified question
    print(f"Running clarified question: '{clarified_q}'")
    res_clarified = orchestrator.answer_question(clarified_q, df)
    print(f"Clarified question Success: {res_clarified.success}")
    print(f"Clarified question Answer: {res_clarified.answer}")
    if not res_clarified.success:
        print("FAIL: Clarified question failed to execute.")
        sys.exit(1)

    # Test case 4: Unsupported forecasting
    q4 = "What will revenue be next year?"
    print(f"\n[Test 4] Question: '{q4}'")
    res4 = orchestrator.answer_question(q4, df)
    print(f"Success: {res4.success}")
    print(f"Error status: {res4.error}")
    print(f"Explanation: {res4.calculation_summary}")
    if res4.success or res4.error != "UNSUPPORTED":
        print("FAIL: Expected UNSUPPORTED error status.")
        sys.exit(1)
        
    print("\n=== ALL INTEGRATION VERIFICATION TESTS PASSED ===")

if __name__ == "__main__":
    main()
