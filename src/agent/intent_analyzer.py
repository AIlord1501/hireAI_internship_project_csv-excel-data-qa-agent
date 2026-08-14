# Intent Analyzer module for detecting question ambiguity and scope support before planning.
import logging
from openai import OpenAI
from src.config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL
from src.models import DatasetProfile, QuestionIntent

logger = logging.getLogger("agent.intent_analyzer")

INTENT_SYSTEM_PROMPT = """You are a spreadsheet analysis intent classifier.
Your job is to analyze a user's natural language question against a dataset profile and determine if it is:
1. 'READY': The question is clear, unambiguous, and can be computed directly using the available columns.
2. 'NEEDS_CLARIFICATION': The question is ambiguous, vague, or missing critical parameters (e.g., asking "what performed best" when there are multiple performance columns like revenue, profit, units_sold, or asking to filter on something vague when multiple fields could match).
3. 'UNSUPPORTED': The question asks for features the system does not support (e.g., forecasting/prediction of future trends like "next year", machine learning, external search, or querying columns/entities that simply do not exist in the dataset).

GUIDELINES FOR CLASSIFICATION:
- 'READY':
  - Must have clear mapping to columns.
  - "Which region generated the most revenue?" (Ready: has 'region' and 'revenue').
  - "Which department has the highest average salary?" (Ready: has 'department' and 'salary').
  - "What is the total revenue?" (Ready).
  - "How many students are in each subject?" (Ready).
  - IMPORTANT: If the question includes a superlative (like 'best', 'highest', 'top', or 'most') but EXPLICITLY specifies the metric column to use (e.g., 'by revenue', 'in terms of profit', 'highest revenue', 'most units sold'), then it is NOT ambiguous and must be classified as 'READY'. For example, "Which product performed best by revenue?" or "Which product had the highest profit?" are both 'READY' because they specify the metric.
- 'NEEDS_CLARIFICATION':
  - The system must NEVER guess when the question is materially ambiguous.
  - Vague superlatives ("best", "worst", "top", "leader", "most successful") WITHOUT specifying the metric (e.g. "What performed best?", "Which region is the leader?"). If the dataset contains multiple candidate numeric columns (e.g. 'revenue', 'profit', 'units_sold'), you MUST mark this as NEEDS_CLARIFICATION.
  - Vague entity/state descriptors (e.g., "active accounts", "high-value clients") when multiple columns could represent this state.
  - In your response:
    - Provide a clear, natural-language 'clarification_question' explaining the ambiguity (e.g., "What metric would you like to compare?").
    - Provide a list of 'suggested_options' (e.g., ["Revenue", "Profit", "Units sold"]) which correspond to columns or categories.
- 'UNSUPPORTED':
  - The system CANNOT forecast or predict future data. Any query asking for future predictions (e.g., "next year", "forecast", "predict", "projected") MUST be marked UNSUPPORTED. Do not try to guess or extrapolate.
  - If a query refers to a column or entity that is completely missing from the dataset (e.g. "What is the average rating?" when no rating/rating-like column exists), it must be classified as UNSUPPORTED.
  - In 'interpretation', explain briefly why this is unsupported (e.g., "Forecasting is not supported; the tool only analyzes existing historical data.").

Your response MUST match the QuestionIntent JSON schema structure.
"""

INTENT_USER_PROMPT_TEMPLATE = """Here is the structure and metadata profile of the uploaded dataset:
- Total Row Count: {row_count}
- Total Column Count: {column_count}
- Dataset Summary: {summary}

Column Details:
{columns_description}

User Question:
"{question}"

Analyze the question and generate a QuestionIntent structure.
"""

FORMULATOR_SYSTEM_PROMPT = """You are a helpful data assistant.
Your task is to combine an ambiguous user question, a clarification question, and the user's selected choice into a single, clear, unambiguous natural language question.

Output only the single, reformulated, clear question. Do not add any preamble, conversational filler, or quotes.
Example:
Original Question: "What performed best?"
Clarification Question: "What metric would you like to compare?"
User Choice: "Revenue"
Reformulated Question: "Which product had the highest total revenue?"
"""

FORMULATOR_USER_PROMPT_TEMPLATE = """Original Question: "{original_question}"
Clarification Question: "{clarification_question}"
User Choice: "{selected_option}"

Reformulated Question:"""

class IntentAnalyzer:
    """Class to analyze question ambiguity, support, and to formulate clarified questions."""
    def __init__(self):
        self.api_key = OPENROUTER_API_KEY
        self.base_url = OPENROUTER_BASE_URL
        self.model = OPENROUTER_MODEL

    def _format_columns_description(self, profile: DatasetProfile) -> str:
        lines = []
        for col in profile.columns:
            line = f"- '{col.name}' (Dtype: {col.dtype}, Semantic: {col.semantic_type})"
            parts = []
            if col.min_value is not None or col.max_value is not None:
                parts.append(f"Range: [{col.min_value} to {col.max_value}]")
            if col.date_min is not None or col.date_max is not None:
                parts.append(f"Dates: [{col.date_min} to {col.date_max}]")
            if col.top_values:
                parts.append(f"Top values: {col.top_values}")
            if parts:
                line += " | " + ", ".join(parts)
            lines.append(line)
        return "\n".join(lines)

    def analyze_intent(self, question: str, profile: DatasetProfile) -> QuestionIntent:
        """Determines if the question is READY, NEEDS_CLARIFICATION, or UNSUPPORTED using structured output."""
        if not self.api_key:
            raise ValueError(
                "OpenRouter API key is missing. Please configure OPENROUTER_API_KEY."
            )

        client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            default_headers={
                "HTTP-Referer": "https://github.com/hireai-agent",
                "X-Title": "CSV Data QA Agent"
            }
        )

        columns_desc = self._format_columns_description(profile)
        user_prompt = INTENT_USER_PROMPT_TEMPLATE.format(
            row_count=profile.row_count,
            column_count=profile.column_count,
            summary=profile.summary,
            columns_description=columns_desc,
            question=question
        )

        response = client.beta.chat.completions.parse(
            model=self.model,
            messages=[
                {"role": "system", "content": INTENT_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            response_format=QuestionIntent
        )

        parsed_intent = response.choices[0].message.parsed
        if parsed_intent is None:
            raise RuntimeError("Failed to parse QuestionIntent from LLM response.")

        # Ensure status is normalized to READY, NEEDS_CLARIFICATION, UNSUPPORTED
        status = (parsed_intent.status or "").upper()
        if "CLARIF" in status or "AMBIG" in status:
            parsed_intent.status = "NEEDS_CLARIFICATION"
        elif "UNSUP" in status or "FORECAST" in status or "IMPOSS" in status:
            parsed_intent.status = "UNSUPPORTED"
        else:
            parsed_intent.status = "READY"

        return parsed_intent

    def formulate_clarified_question(
        self,
        original_question: str,
        clarification_question: str,
        selected_option: str
    ) -> str:
        """Formulates a single, unified, clear question from the original question, clarification prompt, and selected option."""
        if not self.api_key:
            raise ValueError(
                "OpenRouter API key is missing. Please configure OPENROUTER_API_KEY."
            )

        client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            default_headers={
                "HTTP-Referer": "https://github.com/hireai-agent",
                "X-Title": "CSV Data QA Agent"
            }
        )

        user_prompt = FORMULATOR_USER_PROMPT_TEMPLATE.format(
            original_question=original_question,
            clarification_question=clarification_question,
            selected_option=selected_option
        )

        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": FORMULATOR_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.0
        )

        clarified_q = response.choices[0].message.content
        if clarified_q:
            clarified_q = clarified_q.strip().strip('"').strip("'")
            return clarified_q

        # Fallback if completion fails
        return f"{original_question} by {selected_option}"
