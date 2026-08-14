# Quality module implementing logic for detecting dataset and column quality issues
import pandas as pd
import numpy as np
from typing import List, Optional
from src.models import DataQualityIssue, DataQualityReport, ColumnProfile

def generate_data_quality_report(df: pd.DataFrame, columns_profile: List[ColumnProfile]) -> DataQualityReport:
    """Evaluates DataFrame against common quality issue checks to build a DataQualityReport."""
    issues: List[DataQualityIssue] = []
    
    if len(df) == 0:
        return DataQualityReport(issues=[], overall_status="PASSED")
        
    row_count = len(df)
    
    # 1. Check duplicate rows
    try:
        dup_count = int(df.duplicated().sum())
        if dup_count > 0:
            pct = float(dup_count / row_count)
            issues.append(DataQualityIssue(
                column=None,
                issue_type="duplicate_rows",
                severity="warning" if pct > 0.05 else "info",
                affected_rows=dup_count,
                percentage=pct,
                message=f"The dataset contains {dup_count} duplicate rows ({pct:.1%})."
            ))
    except Exception:
        pass
        
    for col in columns_profile:
        col_name = col.name
        col_series = df[col_name]
        
        # 2. Empty columns (100% null)
        if col.null_count == row_count:
            issues.append(DataQualityIssue(
                column=col_name,
                issue_type="empty_column",
                severity="critical",
                affected_rows=col.null_count,
                percentage=1.0,
                message=f"Column '{col_name}' is completely empty."
            ))
            continue
            
        # 3. Extremely high missing-value percentages (> 50%)
        if col.null_percentage > 0.5:
            issues.append(DataQualityIssue(
                column=col_name,
                issue_type="high_null_percentage",
                severity="warning",
                affected_rows=col.null_count,
                percentage=col.null_percentage,
                message=f"Column '{col_name}' has a high percentage of missing values ({col.null_percentage:.1%})."
            ))
        # 4. Standard missing values check (< 50% but > 0)
        elif col.null_count > 0:
            issues.append(DataQualityIssue(
                column=col_name,
                issue_type="missing_values",
                severity="info",
                affected_rows=col.null_count,
                percentage=col.null_percentage,
                message=f"Column '{col_name}' contains {col.null_count} missing values ({col.null_percentage:.1%})."
            ))
            
        # Get non-null series for content validation
        non_null_series = col_series.dropna()
        non_null_count = len(non_null_series)
        
        if non_null_count > 0:
            # 5. Invalid dates (failed parse checks in date semantic columns)
            if col.semantic_type == "date":
                try:
                    parsed_dates = pd.to_datetime(non_null_series.astype(str), errors='coerce', format='mixed')
                    invalid_dates = int(parsed_dates.isnull().sum())
                    if invalid_dates > 0:
                        pct = float(invalid_dates / non_null_count)
                        issues.append(DataQualityIssue(
                            column=col_name,
                            issue_type="invalid_dates",
                            severity="warning" if pct > 0.05 else "info",
                            affected_rows=invalid_dates,
                            percentage=pct,
                            message=f"Column '{col_name}' contains {invalid_dates} values that could not be interpreted as dates ({pct:.1%})."
                        ))
                except Exception:
                    pass
                    
            # 6. Mixed/invalid numeric values (non-numeric strings in numeric semantic columns, or object columns that are mostly numeric)
            is_numeric_like = col.semantic_type == "numeric"
            if col.semantic_type in ["categorical", "text"] and non_null_count > 0:
                try:
                    parsed_nums = pd.to_numeric(non_null_series, errors='coerce')
                    valid_nums = int(parsed_nums.notnull().sum())
                    if valid_nums / non_null_count >= 0.5:
                        is_numeric_like = True
                except Exception:
                    pass

            if is_numeric_like:
                try:
                    parsed_nums = pd.to_numeric(non_null_series, errors='coerce')
                    invalid_nums = int(parsed_nums.isnull().sum())
                    if invalid_nums > 0:
                        pct = float(invalid_nums / non_null_count)
                        issues.append(DataQualityIssue(
                            column=col_name,
                            issue_type="invalid_numeric",
                            severity="warning" if pct > 0.05 else "info",
                            affected_rows=invalid_nums,
                            percentage=pct,
                            message=f"Column '{col_name}' contains {invalid_nums} non-numeric/invalid values ({pct:.1%})."
                        ))
                except Exception:
                    pass
                    
            # 7. Suspicious categorical cardinality (> 50 unique values & ratio > 15%)
            if col.semantic_type == "categorical":
                try:
                    unique_cnt = col.unique_count
                    pct = float(unique_cnt / row_count)
                    if unique_cnt > 50 and pct > 0.15:
                        issues.append(DataQualityIssue(
                            column=col_name,
                            issue_type="suspicious_cardinality",
                            severity="info",
                            affected_rows=unique_cnt,
                            percentage=pct,
                            message=f"Categorical column '{col_name}' has suspicious high cardinality ({unique_cnt} unique values, {pct:.1%})."
                        ))
                except Exception:
                    pass

    # Overall status determination
    overall_status = "PASSED"
    if any(issue.severity == "critical" for issue in issues):
        overall_status = "FAILED"
    elif any(issue.severity == "warning" for issue in issues):
        overall_status = "WARNING"
        
    return DataQualityReport(issues=issues, overall_status=overall_status)
