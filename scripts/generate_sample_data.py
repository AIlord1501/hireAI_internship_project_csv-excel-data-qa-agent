# Script to generate a realistic, statistically meaningful sales dataset for CSV/Excel Data Q&A Agent.
import os
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

def main():
    print("Generating synthetic sales dataset...")
    
    # 1. Fixed random seeds for determinism
    np.random.seed(42)
    random.seed(42)
    
    # Number of rows
    num_rows = 1000
    
    # 2. Date Setup (covers 4 quarters of 2025)
    start_date = datetime(2025, 1, 1)
    date_list = [start_date + timedelta(days=int(d)) for d in np.linspace(0, 364, num_rows)]
    # Shuffle dates to make the dataset look like real random transactions
    random.shuffle(date_list)
    
    # 3. Attributes maps
    regions = ["North", "South", "East", "West"]
    countries_by_region = {
        "North": ["USA", "Canada"],
        "South": ["Mexico", "Brazil"],
        "East": ["UK", "Germany", "France"],
        "West": ["Australia", "Japan"]
    }
    
    products_by_category = {
        "Electronics": ["Laptop", "Smartphone", "Tablet"],
        "Furniture": ["Desk", "Chair", "Bookshelf"],
        "Office Supplies": ["Paper", "Pens", "Binder"]
    }
    
    salespeople_by_region = {
        "North": ["Alice", "Bob"],
        "South": ["Carlos", "Diana"],
        "East": ["Emily", "Frank"],
        "West": ["Grace", "Henry"]
    }
    
    # Base product prices and unit costs
    product_financials = {
        # name: (base_price, base_cost, category)
        "Laptop": (1200.0, 700.0, "Electronics"),
        "Smartphone": (800.0, 450.0, "Electronics"),
        "Tablet": (400.0, 220.0, "Electronics"),
        "Desk": (350.0, 200.0, "Furniture"),
        "Chair": (150.0, 80.0, "Furniture"),
        "Bookshelf": (200.0, 110.0, "Furniture"),
        "Paper": (15.0, 6.0, "Office Supplies"),
        "Pens": (5.0, 2.0, "Office Supplies"),
        "Binder": (12.0, 5.0, "Office Supplies")
    }
    
    salesperson_performance = {
        "Alice": 1.3, "Bob": 0.8,
        "Carlos": 1.15, "Diana": 0.9,
        "Emily": 1.25, "Frank": 0.85,
        "Grace": 1.4, "Henry": 0.75
    }
    
    # Generate rows
    data_rows = []
    
    for i in range(num_rows):
        tx_date = date_list[i]
        quarter = (tx_date.month - 1) // 3 + 1
        
        # Select region & country
        region = random.choice(regions)
        country = random.choice(countries_by_region[region])
        
        # Select product & retrieve financials
        product = random.choice(list(product_financials.keys()))
        base_price, base_cost, category = product_financials[product]
        
        # Select salesperson
        salesperson = random.choice(salespeople_by_region[region])
        salesperson_perf = salesperson_performance[salesperson]
        
        # Calculate Base Units Sold depending on category/product
        if category == "Electronics":
            base_units = random.randint(1, 5)
        elif category == "Furniture":
            base_units = random.randint(1, 3)
        else: # Office Supplies
            base_units = random.randint(10, 50)
            
        # Apply Time Trend / Quarterly modifiers
        # North grows rapidly over the year!
        if region == "North":
            region_growth = 1.0 + (quarter - 1) * 0.45  # Q1=1.0, Q2=1.45, Q3=1.9, Q4=2.35
        else:
            region_growth = 1.0 + (quarter - 1) * 0.08  # Slow steady growth
            
        # Standard Q4 holiday boost for all
        time_modifier = 1.25 if quarter == 4 else 1.0
        
        # Final units sold (at least 1)
        units_sold = int(round(base_units * salesperson_perf * region_growth * time_modifier))
        if units_sold < 1:
            units_sold = 1
            
        # Compute financial metrics
        revenue = round(units_sold * base_price, 2)
        cost = round(units_sold * base_cost, 2)
        profit = round(revenue - cost, 2)
        
        data_rows.append({
            "date": tx_date.strftime("%Y-%m-%d"),
            "region": region,
            "country": country,
            "product": product,
            "category": category,
            "salesperson": salesperson,
            "units_sold": units_sold,
            "revenue": revenue,
            "cost": cost,
            "profit": profit
        })
        
    df = pd.DataFrame(data_rows)
    
    # Sort chronologically for better presentation
    df = df.sort_values("date").reset_index(drop=True)
    
    # Ensure data folder exists
    os.makedirs("data", exist_ok=True)
    
    # Write CSV
    csv_path = "data/sample_sales.csv"
    df.to_csv(csv_path, index=False)
    print(f"Saved CSV dataset to: {csv_path}")
    
    # Write Excel XLSX with 'Sales' and 'Metadata' sheets
    xlsx_path = "data/sample_sales.xlsx"
    metadata_df = pd.DataFrame({
        "Metric": ["Dataset Name", "Generated Date", "Total Rows", "Seed Key", "Description"],
        "Value": [
            "Synthetic Corporate Sales Data",
            datetime.now().strftime("%Y-%m-%d"),
            str(num_rows),
            "42",
            "Deterministic transactional sales records for multi-quarter performance tracking."
        ]
    })
    
    with pd.ExcelWriter(xlsx_path, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name="Sales", index=False)
        metadata_df.to_excel(writer, sheet_name="Metadata", index=False)
        
    print(f"Saved Excel workbook to: {xlsx_path}")

if __name__ == "__main__":
    main()
