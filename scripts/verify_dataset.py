# Verification script to validate correctness of the generated sales dataset.
import pandas as pd
import sys

def verify_df(df: pd.DataFrame, source_name: str):
    print(f"\n--- Verifying {source_name} ---")
    
    # 1. Expected columns exist
    expected_cols = [
        "date", "region", "country", "product", "category",
        "salesperson", "units_sold", "revenue", "cost", "profit"
    ]
    for col in expected_cols:
        if col not in df.columns:
            print(f"[ERROR] Missing expected column '{col}'")
            sys.exit(1)
    print("[OK] All expected columns exist.")
    
    # 2. Row count
    row_count = len(df)
    if not (950 <= row_count <= 1050):
        print(f"[ERROR] Row count is {row_count}, expected around 1000.")
        sys.exit(1)
    print(f"[OK] Row count is valid: {row_count}")
    
    # 3. Date range
    df["parsed_date"] = pd.to_datetime(df["date"])
    min_date = df["parsed_date"].min()
    max_date = df["parsed_date"].max()
    quarters = df["parsed_date"].dt.to_period("Q").nunique()
    
    if quarters < 4:
        print(f"[ERROR] Dataset spans only {quarters} quarters. Expected at least 4.")
        sys.exit(1)
    print(f"[OK] Date range is valid: {min_date.date()} to {max_date.date()} ({quarters} quarters)")
    
    # 4. Regions, Products, Categories
    regions = set(df["region"].unique())
    expected_regions = {"North", "South", "East", "West"}
    if not expected_regions.issubset(regions):
        print(f"[ERROR] Missing required regions. Found: {regions}")
        sys.exit(1)
    print(f"[OK] Regions are correct: {regions}")
    
    categories = set(df["category"].unique())
    print(f"[OK] Categories found: {categories}")
    products = set(df["product"].unique())
    print(f"[OK] Products found: {products}")
    
    # 5. Profit formula: profit = revenue - cost (allow tiny float precision deviations)
    formula_errors = (df["profit"] - (df["revenue"] - df["cost"])).abs() > 0.01
    if formula_errors.any():
        bad_rows = df[formula_errors]
        print(f"[ERROR] Profit formula violation in {len(bad_rows)} rows!")
        print(bad_rows[["revenue", "cost", "profit"]].head())
        sys.exit(1)
    print("[OK] Profit formula (profit = revenue - cost) holds true across all rows.")
    
    # 6. No impossible negative values (units_sold, revenue, cost must be >= 0)
    if (df["units_sold"] <= 0).any():
        print("[ERROR] Found non-positive values in units_sold.")
        sys.exit(1)
    if (df["revenue"] < 0).any():
        print("[ERROR] Found negative values in revenue.")
        sys.exit(1)
    if (df["cost"] < 0).any():
        print("[ERROR] Found negative values in cost.")
        sys.exit(1)
    print("[OK] No impossible negative values found (units_sold, revenue, cost are all positive).")
    
    # 7. No completely empty columns
    for col in df.columns:
        if df[col].isnull().all():
            print(f"[ERROR] Column '{col}' is completely empty/null.")
            sys.exit(1)
    print("[OK] No completely empty columns.")
    
    # Print summary statistics
    print("\n--- Summary Statistics ---")
    summary = df[["units_sold", "revenue", "cost", "profit"]].describe()
    print(summary)

def main():
    try:
        # Load CSV
        csv_df = pd.read_csv("data/sample_sales.csv")
        verify_df(csv_df, "sample_sales.csv")
        
        # Load XLSX
        xlsx_df = pd.read_excel("data/sample_sales.xlsx", sheet_name="Sales")
        verify_df(xlsx_df, "sample_sales.xlsx (Sales sheet)")
        
        print("\n[SUCCESS] All verification checks passed successfully.")
    except Exception as e:
        print(f"[ERROR] Verification failed with error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
