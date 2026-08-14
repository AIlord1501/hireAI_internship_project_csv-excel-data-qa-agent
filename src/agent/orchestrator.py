# Main orchestrator pipeline coordinating data Q&A workflows
import time
import logging
import pandas as pd
from typing import Optional, Any, Callable
from src.models import AnswerResult, DatasetProfile, AnalysisPlan, ExecutionResult, NormalizedResult
from src.data.profiler import profile_dataframe
from src.agent.planner import Planner
from src.agent.answer_generator import AnswerGenerator
from src.agent.intent_analyzer import IntentAnalyzer
from src.execution.validator import validate_generated_code
from src.execution.executor import execute_code
from src.execution.normalizer import normalize_result
from src.config import MAX_EXECUTION_SECONDS as EXECUTION_TIMEOUT_SECONDS

logger = logging.getLogger("agent.orchestrator")

class Orchestrator:
    """Orchestrates Q&A steps, executing sandboxed python code on DataFrames safely."""
    def __init__(self):
        self.planner = Planner()
        self.answer_gen = AnswerGenerator()
        self.intent_analyzer = IntentAnalyzer()

    def answer_question(
        self,
        question: str,
        dataframe: pd.DataFrame,
        profile: Optional[DatasetProfile] = None,
        progress_callback: Optional[Any] = None
    ) -> AnswerResult:
        """Main entry point running standard Q&A workflow.
        
        LLM intent plan -> safety check -> sandboxed execution -> result normalization.
        """
        start_time = time.perf_counter()
        
        # 1. Understanding question
        if progress_callback:
            progress_callback("Understanding question")
            
        if not question or not question.strip():
            logger.info("Empty question received. Code: INVALID_QUESTION")
            return AnswerResult(
                success=False,
                answer="Please enter a valid question.",
                calculation_summary="",
                columns_used=[],
                computation_code="",
                error="INVALID_QUESTION"
            )
            
        # 2. Check dataframe loaded
        if dataframe is None or dataframe.empty:
            logger.info("Empty dataframe received. Code: INSUFFICIENT_DATA")
            return AnswerResult(
                success=False,
                answer="No dataset is currently loaded.",
                calculation_summary="",
                columns_used=[],
                computation_code="",
                error="INSUFFICIENT_DATA"
            )
            
        # 3. Create/obtain DatasetProfile
        if profile is None:
            profile = profile_dataframe(dataframe)
            
        # 3.5 Intent Analysis (Sprint 18)
        if progress_callback:
            progress_callback("Analyzing question intent")
            
        try:
            intent = self.intent_analyzer.analyze_intent(question, profile)
        except Exception as e:
            logger.error(f"Intent analysis failed: {str(e)}")
            return AnswerResult(
                success=False,
                answer=f"Analysis failed: {str(e)}",
                calculation_summary="Intent analysis failed to execute.",
                columns_used=[],
                computation_code="",
                error="PLANNING_FAILED"
            )
            
        if intent.status == "NEEDS_CLARIFICATION":
            logger.info("Question requires clarification. Code: NEEDS_CLARIFICATION")
            return AnswerResult(
                success=False,
                answer="Your question is ambiguous.",
                calculation_summary=intent.ambiguity_reason or "Question is ambiguous.",
                columns_used=[],
                computation_code="",
                error="NEEDS_CLARIFICATION",
                interpretation=intent.interpretation,
                clarification_question=intent.clarification_question,
                suggested_options=intent.suggested_options
            )
        elif intent.status == "UNSUPPORTED":
            logger.info("Question is unsupported. Code: UNSUPPORTED")
            return AnswerResult(
                success=False,
                answer="This type of analysis is not currently supported.",
                calculation_summary=intent.interpretation or "Question is not supported by the system.",
                columns_used=[],
                computation_code="",
                error="UNSUPPORTED",
                interpretation=intent.interpretation
            )
            
        # 2. Planning computation
        if progress_callback:
            progress_callback("Planning computation")
            
        try:
            plan = self.planner.generate_plan(question, profile)
        except Exception as e:
            logger.info("Planning generation failed. Code: PLANNING_FAILED")
            return AnswerResult(
                success=False,
                answer=f"Planning failed: {str(e)}",
                calculation_summary="",
                columns_used=[],
                computation_code="",
                error="PLANNING_FAILED"
            )
            
        # Check plan status codes
        if plan.status == "NEEDS_CLARIFICATION":
            logger.info("Question requires clarification. Code: NEEDS_CLARIFICATION")
            return AnswerResult(
                success=False,
                answer=f"Needs clarification: {plan.reasoning_summary}",
                calculation_summary=plan.reasoning_summary,
                columns_used=plan.columns_used or [],
                computation_code="",
                error="NEEDS_CLARIFICATION",
                interpretation=plan.interpretation or plan.reasoning_summary
            )
        elif plan.status == "IMPOSSIBLE":
            logger.info("Question impossible to compute. Code: INSUFFICIENT_DATA")
            return AnswerResult(
                success=False,
                answer=f"Cannot answer question with this data: {plan.reasoning_summary}",
                calculation_summary=plan.reasoning_summary,
                columns_used=plan.columns_used or [],
                computation_code="",
                error="INSUFFICIENT_DATA",
                interpretation=plan.interpretation or plan.reasoning_summary
            )
            
        # 3. Validating computation
        if progress_callback:
            progress_callback("Validating computation")
            
        val_res = validate_generated_code(plan.generated_code)
        if not val_res.valid:
            logger.info("Generated code is invalid. Code: INVALID_CODE")
            return AnswerResult(
                success=False,
                answer=f"Generated code failed validation: {'; '.join(val_res.errors)}",
                calculation_summary=plan.reasoning_summary,
                columns_used=plan.columns_used,
                computation_code=plan.generated_code,
                error="INVALID_CODE",
                interpretation=plan.interpretation or plan.reasoning_summary
            )
            
        # 4. Running calculation
        if progress_callback:
            progress_callback("Running calculation")
            
        exec_res = execute_code(plan.generated_code, dataframe, timeout_seconds=EXECUTION_TIMEOUT_SECONDS)
        
        # Check execution/timeout faults
        if not exec_res.success:
            err_code = exec_res.error_code or "EXECUTION_FAILED"
            logger.info(f"Code execution failed. Code: {err_code}")
            return AnswerResult(
                success=False,
                answer=f"Execution error: {exec_res.error_message}",
                calculation_summary=plan.reasoning_summary,
                columns_used=plan.columns_used,
                computation_code=plan.generated_code,
                execution=exec_res,
                error=err_code,
                interpretation=plan.interpretation or plan.reasoning_summary
            )
            
        # Normalize result
        norm_res = normalize_result(exec_res)
        
        # Check for NO_RESULT
        if norm_res.row_count == 0 and norm_res.scalar is None:
            logger.info("No result produced. Code: NO_RESULT")
            return AnswerResult(
                success=False,
                answer="No result was returned from computation.",
                calculation_summary=plan.reasoning_summary,
                columns_used=plan.columns_used,
                computation_code=plan.generated_code,
                execution=exec_res,
                error="NO_RESULT",
                interpretation=plan.interpretation or plan.reasoning_summary
            )
            
        # 5. Preparing answer
        if progress_callback:
            progress_callback("Preparing answer")
            
        exec_duration = (time.perf_counter() - start_time) * 1000.0
        logger.info(f"Question answered successfully. Duration: {exec_duration:.2f}ms")
        
        return self.answer_gen.generate_explanation(question, plan, norm_res, exec_res, profile.data_quality)
