# Answer generator explaining computed results using Structured Outputs and fallbacks
import re
import logging
from typing import Any, Set, List, Dict, Optional
import pandas as pd
import numpy as np
from openai import OpenAI
from pydantic import BaseModel
from src.config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL
from src.models import AnswerResult, AnalysisPlan, ExecutionResult, NormalizedResult, DataQualityReport, DataQualityIssue
from src.agent.prompts import ANSWER_GENERATOR_SYSTEM_PROMPT, ANSWER_GENERATOR_USER_PROMPT_TEMPLATE

logger = logging.getLogger("agent.answer_generator")

class LLMAnswerResponse(BaseModel):
    """Internal model format expected from explanation LLM."""
    answer: str
    calculation_summary: str
    key_values: List[str]
    caveats: List[str]

def extract_numbers_from_str(s: str) -> Set[float]:
    """Extracts numeric values from a string, parsing formatting characters."""
    numbers = set()
    if not s:
        return numbers
        
    # Match sequences like: 123, -45.67, 1,525,650, 455225, or 82.4%
    pattern = r'-?\b\d+(?:,\d{3})*(?:\.\d+)?\b'
    matches = re.findall(pattern, s)
    for m in matches:
        clean_m = m.replace(',', '')
        try:
            numbers.add(float(clean_m))
        except ValueError:
            pass
    return numbers

def collect_numbers_from_obj(obj: Any) -> Set[float]:
    """Recursively extracts all numeric values present in a Python data structure."""
    numbers = set()
    if obj is None:
        return numbers
        
    if isinstance(obj, (int, float, np.generic)):
        try:
            f_val = float(obj)
            if np.isfinite(f_val):
                numbers.add(f_val)
        except (ValueError, TypeError):
            pass
    elif isinstance(obj, str):
        # Clean potential numeric strings (commas, percentages, etc)
        clean_s = obj.replace(',', '').replace('%', '').strip()
        try:
            f_val = float(clean_s)
            if np.isfinite(f_val):
                numbers.add(f_val)
        except (ValueError, TypeError):
            pass
    elif isinstance(obj, dict):
        for k, v in obj.items():
            numbers.update(collect_numbers_from_obj(k))
            numbers.update(collect_numbers_from_obj(v))
    elif isinstance(obj, (list, tuple, set)):
        for item in obj:
            numbers.update(collect_numbers_from_obj(item))
    elif isinstance(obj, pd.Series):
        for idx, val in obj.items():
            numbers.update(collect_numbers_from_obj(idx))
            numbers.update(collect_numbers_from_obj(val))
    elif isinstance(obj, pd.DataFrame):
        for col in obj.columns:
            numbers.update(collect_numbers_from_obj(col))
        for row in obj.to_dict(orient="records"):
            numbers.update(collect_numbers_from_obj(row))
    return numbers

def verify_numerical_grounding(answer: str, allowed_numbers: Set[float]) -> bool:
    """Verifies that all numerical values in the answer string match allowed values."""
    extracted = extract_numbers_from_str(answer)
    for num in extracted:
        # Match floats within tolerance range to prevent minor precision differences
        matched = False
        for allowed in allowed_numbers:
            if abs(num - allowed) < 1e-4:
                matched = True
                break
        if not matched:
            logger.warning(f"Ungrounded number found in explanation: '{num}'")
            return False
    return True

def generate_deterministic_fallback(question: str, norm_res: NormalizedResult) -> str:
    """Generates a deterministic fact-based fallback explanation directly from results."""
    if norm_res.result_type == "scalar":
        return f"The computed result is {norm_res.scalar}."
    elif norm_res.result_type == "table":
        # Formulate Series (index/value pairs) if present
        if norm_res.table and all(k in norm_res.table[0] for k in ["index", "value"]):
            pairs = []
            for item in norm_res.table[:5]:
                pairs.append(f"{item['index']}: {item['value']}")
            prefix = ", ".join(pairs)
            if len(norm_res.table) > 5:
                prefix += ", ..."
            return f"Calculated values: {prefix}."
        elif norm_res.table:
            # Formulate first row of DataFrame table
            first_row = norm_res.table[0]
            row_str = ", ".join(f"{k}={v}" for k, v in first_row.items())
            return f"Computed a table with {norm_res.row_count} rows. Top row values: {row_str}."
    elif norm_res.result_type == "list":
        elements = [str(x) for x in norm_res.scalar[:5]]
        list_str = ", ".join(elements)
        if len(norm_res.scalar) > 5:
            list_str += ", ..."
        return f"Calculated list: [{list_str}]."
        
    return "The operation completed successfully."

class AnswerGenerator:
    """Handles parsing of computed query outputs into final structured answers."""
    def __init__(self):
        self.api_key = OPENROUTER_API_KEY
        self.base_url = OPENROUTER_BASE_URL
        self.model = OPENROUTER_MODEL

    def generate_explanation(
        self,
        question: str,
        plan: AnalysisPlan,
        norm_res: NormalizedResult,
        exec_res: ExecutionResult,
        data_quality: Optional[DataQualityReport] = None
    ) -> AnswerResult:
        """Translates execution outputs into structured natural explanations, with fallbacks."""
        # Filter relevant data quality issues affecting the calculation
        relevant_issues = []
        if data_quality:
            for issue in data_quality.issues:
                if issue.column is None or (plan.columns_used and issue.column in plan.columns_used):
                    relevant_issues.append(issue)
                    
        dq_context_str = ""
        if relevant_issues:
            dq_context_str = "Data Quality Warnings:\n"
            for issue in relevant_issues:
                dq_context_str += f"- {issue.message}\n"
        # 1. Edge check for empty/failed results
        if not exec_res.success:
            return AnswerResult(
                success=False,
                answer=f"Could not generate answer: {exec_res.error_message}",
                calculation_summary=plan.reasoning_summary,
                columns_used=plan.columns_used,
                computation_code=plan.generated_code,
                execution=exec_res,
                error="EXECUTION_FAILED"
            )
            
        if norm_res.row_count == 0 and norm_res.scalar is None:
            return AnswerResult(
                success=False,
                answer="The calculation returned no results.",
                calculation_summary=plan.reasoning_summary,
                columns_used=plan.columns_used,
                computation_code=plan.generated_code,
                execution=exec_res,
                error="NO_RESULT"
            )
            
        # Collect allowed numeric truths from raw executor result
        allowed_nums = collect_numbers_from_obj(exec_res.result)
        
        # Build quality note suffix
        dq_note = ""
        if relevant_issues:
            notes = []
            for issue in relevant_issues:
                if issue.issue_type in ["missing_values", "high_null_percentage"]:
                    notes.append(f"{issue.affected_rows} values in '{issue.column}' were missing and excluded from calculation.")
                elif issue.issue_type == "duplicate_rows":
                    notes.append(f"Calculation includes duplicate rows ({issue.percentage:.1%}).")
                elif issue.issue_type == "invalid_dates":
                    notes.append(f"Column '{issue.column}' contains {issue.affected_rows} invalid date values.")
                elif issue.issue_type == "invalid_numeric":
                    notes.append(f"Column '{issue.column}' contains {issue.affected_rows} invalid numeric values.")
            if notes:
                dq_note = " Note: " + " ".join(notes)
        
        # 2. Try LLM Structured Answer generation
        if self.api_key:
            try:
                client = OpenAI(
                    base_url=self.base_url,
                    api_key=self.api_key,
                    default_headers={
                        "HTTP-Referer": "https://github.com/hireai-agent",
                        "X-Title": "CSV Data QA Agent"
                    }
                )
                
                # Render prompt context
                raw_result_str = str(norm_res.scalar) if norm_res.result_type == "scalar" else str(norm_res.table[:10])
                user_prompt = ANSWER_GENERATOR_USER_PROMPT_TEMPLATE.format(
                    question=question,
                    columns_used=plan.columns_used,
                    reasoning_summary=plan.reasoning_summary,
                    intent=plan.intent,
                    result_type=norm_res.result_type,
                    rows_processed=norm_res.row_count,
                    raw_result_str=raw_result_str,
                    data_quality_context=dq_context_str
                )
                
                response = client.beta.chat.completions.parse(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": ANSWER_GENERATOR_SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt}
                    ],
                    response_format=LLMAnswerResponse
                )
                
                parsed_ans = response.choices[0].message.parsed
                if parsed_ans is not None:
                    # Grounding check on raw LLM answer (which should not contain ungrounded numbers)
                    if verify_numerical_grounding(parsed_ans.answer, allowed_nums):
                        final_ans = parsed_ans.answer
                        if dq_note and dq_note.strip() not in final_ans:
                            final_ans += dq_note
                        return AnswerResult(
                            success=True,
                            answer=final_ans,
                            calculation_summary=parsed_ans.calculation_summary,
                            columns_used=plan.columns_used,
                            supporting_table=norm_res.table,
                            visualization_type=plan.visualization,
                            computation_code=plan.generated_code,
                            execution=exec_res,
                            key_values=parsed_ans.key_values,
                            caveats=parsed_ans.caveats,
                            interpretation=plan.interpretation or plan.reasoning_summary
                        )
                    else:
                        logger.warning("Grounding validation failed. Invoking safe fallback...")
            except Exception as e:
                logger.error(f"Error during LLM explanation generation: {str(e)}")
                
        # 3. Deterministic Fallback Trigger
        fallback_ans = generate_deterministic_fallback(question, norm_res)
        if dq_note:
            fallback_ans += dq_note
                
        return AnswerResult(
            success=True,
            answer=fallback_ans,
            calculation_summary=plan.reasoning_summary,
            columns_used=plan.columns_used,
            supporting_table=norm_res.table,
            visualization_type=plan.visualization,
            computation_code=plan.generated_code,
            execution=exec_res,
            key_values=[str(norm_res.scalar)] if norm_res.scalar is not None else [],
            caveats=["Safe deterministic fallback generated directly from computation results."],
            interpretation=plan.interpretation or plan.reasoning_summary
        )
