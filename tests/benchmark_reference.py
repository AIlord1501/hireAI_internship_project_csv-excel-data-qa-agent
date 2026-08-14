# Deterministic ground truth reference calculations in Python/Pandas
import pandas as pd
import numpy as np

def reference_total_revenue(df: pd.DataFrame) -> float:
    """Calculates total revenue across the dataset."""
    return float(df['revenue'].sum())

def reference_top_region(df: pd.DataFrame) -> str:
    """Finds the region that generated the most revenue."""
    return str(df.groupby('region')['revenue'].sum().idxmax())

def reference_top_product_profit(df: pd.DataFrame) -> str:
    """Finds the product that generated the highest total profit."""
    return str(df.groupby('product')['profit'].sum().idxmax())

def reference_average_revenue(df: pd.DataFrame) -> float:
    """Calculates the average revenue per transaction."""
    return float(df['revenue'].mean())

def reference_top_salesperson_profit(df: pd.DataFrame) -> str:
    """Finds the salesperson that generated the most profit."""
    return str(df.groupby('salesperson')['profit'].sum().idxmax())

def reference_monthly_revenue_trend(df: pd.DataFrame) -> pd.Series:
    """Calculates monthly revenue trends."""
    df_copy = df.copy()
    df_copy['date'] = pd.to_datetime(df_copy['date'])
    df_copy['month'] = df_copy['date'].dt.strftime('%Y-%m')
    trend = df_copy.groupby('month')['revenue'].sum().sort_index()
    return trend

def reference_top_quarter(df: pd.DataFrame) -> str:
    """Finds the quarter (e.g. Q1, Q2, Q3, Q4) with the highest revenue."""
    df_copy = df.copy()
    df_copy['date'] = pd.to_datetime(df_copy['date'])
    df_copy['quarter'] = 'Q' + df_copy['date'].dt.quarter.astype(str)
    return str(df_copy.groupby('quarter')['revenue'].sum().idxmax())

def reference_fastest_growing_region(df: pd.DataFrame) -> str:
    """Finds the region growing fastest in revenue between Q3 and Q4."""
    df_copy = df.copy()
    df_copy['date'] = pd.to_datetime(df_copy['date'])
    df_copy['quarter'] = 'Q' + df_copy['date'].dt.quarter.astype(str)
    q_rev = df_copy.groupby(['region', 'quarter'])['revenue'].sum().unstack()
    # growth rate between Q3 and Q4
    growth = (q_rev['Q4'] - q_rev['Q3']) / q_rev['Q3']
    return str(growth.idxmax())

def reference_top_region_units(df: pd.DataFrame) -> str:
    """Finds the region that sold the most total units."""
    return str(df.groupby('region')['units_sold'].sum().idxmax())

def reference_highest_profit_margin(df: pd.DataFrame) -> str:
    """Finds the product with the highest total profit margin (profit / revenue)."""
    p_fin = df.groupby('product')[['profit', 'revenue']].sum()
    margin = p_fin['profit'] / p_fin['revenue']
    return str(margin.idxmax())
