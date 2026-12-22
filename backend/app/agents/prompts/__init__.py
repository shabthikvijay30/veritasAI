"""Agent prompt template modules and shared guardrails."""

from app.agents.prompts.analyst_prompt import ANALYST_AUDIT_PROMPT, ANALYST_SYSTEM_PROMPT
from app.agents.prompts.base_prompt import (
    CORE_GUARDRAILS,
    format_arguments_block,
    format_evidence_block,
)
from app.agents.prompts.con_prompt import (
    CON_ANALYSIS_PROMPT,
    CON_INSUFFICIENT_MESSAGE,
    CON_QUERY_PROMPT,
    CON_SYSTEM_PROMPT,
)
from app.agents.prompts.judge_prompt import JUDGE_SYSTEM_PROMPT, JUDGE_VERDICT_PROMPT
from app.agents.prompts.pro_prompt import (
    PRO_ANALYSIS_PROMPT,
    PRO_INSUFFICIENT_MESSAGE,
    PRO_QUERY_PROMPT,
    PRO_SYSTEM_PROMPT,
)

__all__ = [
    "ANALYST_AUDIT_PROMPT",
    "ANALYST_SYSTEM_PROMPT",
    "CON_ANALYSIS_PROMPT",
    "CON_INSUFFICIENT_MESSAGE",
    "CON_QUERY_PROMPT",
    "CON_SYSTEM_PROMPT",
    "CORE_GUARDRAILS",
    "JUDGE_SYSTEM_PROMPT",
    "JUDGE_VERDICT_PROMPT",
    "PRO_ANALYSIS_PROMPT",
    "PRO_INSUFFICIENT_MESSAGE",
    "PRO_QUERY_PROMPT",
    "PRO_SYSTEM_PROMPT",
    "format_arguments_block",
    "format_evidence_block",
]
