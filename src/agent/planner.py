# Planning agent parsing query intents into structured execution plans
from openai import OpenAI
from src.config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL
from src.models import DatasetProfile, AnalysisPlan
from src.agent.prompts import PLANNER_SYSTEM_PROMPT, USER_PROMPT_TEMPLATE

class Planner:
    """Planning agent that converts natural language requests into Pandas query operations."""
    def __init__(self):
        # Instantiate client using OpenRouter configuration details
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

    def generate_plan(self, question: str, profile: DatasetProfile) -> AnalysisPlan:
        """Invokes OpenRouter completions parser to derive structured computation plans."""
        if not self.api_key:
            raise ValueError(
                "OpenRouter API key is missing. Please set the OPENROUTER_API_KEY environment variable "
                "or configure it in your Streamlit secrets."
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
        user_prompt = USER_PROMPT_TEMPLATE.format(
            row_count=profile.row_count,
            column_count=profile.column_count,
            summary=profile.summary,
            columns_description=columns_desc,
            question=question
        )
        
        response = client.beta.chat.completions.parse(
            model=self.model,
            messages=[
                {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            response_format=AnalysisPlan
        )
        
        parsed_plan = response.choices[0].message.parsed
        if parsed_plan is None:
            raise RuntimeError("Failed to parse AnalysisPlan from LLM response.")
            
        # Sanitize generated_code by stripping markdown code blocks and redundant imports
        if parsed_plan.generated_code:
            code = parsed_plan.generated_code.strip()
            if code.startswith("```"):
                lines = code.splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                code = "\n".join(lines).strip()
            # Strip redundant import statements or df reassignments
            clean_lines = []
            for line in code.splitlines():
                l_strip = line.strip()
                if (
                    l_strip.startswith("import ") or
                    l_strip.startswith("from ") or
                    l_strip.startswith("df = ") or
                    l_strip.startswith("df=")
                ):
                    continue
                clean_lines.append(line)
            parsed_plan.generated_code = "\n".join(clean_lines).strip()
            
        # Normalize status to canonical categories ('SUCCESS', 'NEEDS_CLARIFICATION', 'IMPOSSIBLE')
        raw_status = (parsed_plan.status or "").upper()
        if "CLARIF" in raw_status or "AMBIG" in raw_status:
            parsed_plan.status = "NEEDS_CLARIFICATION"
        elif "IMPOSS" in raw_status or "UNAVAIL" in raw_status:
            parsed_plan.status = "IMPOSSIBLE"
        elif parsed_plan.generated_code and parsed_plan.generated_code.strip():
            parsed_plan.status = "SUCCESS"
            
        return parsed_plan
