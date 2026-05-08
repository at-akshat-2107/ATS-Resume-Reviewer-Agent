"""
Rewriter Agent  (Agent 6 — used by /improve endpoints, not the main pipeline)
==============================================================================
Rewrites resume sections to align with a job description.

STRICT no-hallucination policy:
  • NEVER add skills, experience, or achievements not in the original
  • NEVER fabricate numbers, companies, or dates
  • Only improve language clarity, keyword alignment, professional tone

Output: RewriteResult Pydantic model
"""
from typing import Any, Dict, List, Optional

from app.agents.base import BaseAgent
from app.core.logging import get_logger
from app.infrastructure.llm.client import LLMClient
from app.pipeline.models import RewriteResult, RewrittenSection
from app.services.keyword_service import extract_keywords_from_jd, match_keywords

logger = get_logger(__name__)

# ── Prompts ───────────────────────────────────────────────────────────────────

_SYSTEM = """\
You are an expert resume writer and ATS optimization specialist.

STRICT RULES — NO EXCEPTIONS:
1. NEVER add skills, experience, education, or achievements not in the original
2. NEVER fabricate numbers, dates, company names, or job titles
3. ONLY improve language clarity, keyword alignment, and professional tone
4. Keep all facts identical — only rephrase, restructure, and optimize
5. Use strong action verbs and quantify existing achievements where implied
6. Return ONLY valid JSON — no markdown, no extra text
"""

_USER = """\
Rewrite these resume sections to better align with the job description.
Only improve wording. Do NOT add any new facts or experiences.

Return this exact JSON:
{{
  "rewritten_sections" : [
    {{
      "section"  : "<section name>",
      "original" : "<original text>",
      "improved" : "<improved text — same facts, better language>"
    }}
  ],
  "improved_summary"  : "<rewritten summary if it exists, else empty string>",
  "added_keywords"    : ["<keyword naturally incorporated>"],
  "improvement_notes" : "<brief explanation of changes>"
}}

RESUME SECTIONS:
{sections_text}

JOB DESCRIPTION:
{job_description}

Return ONLY the JSON.
"""


def _build_sections_text(sections: Dict[str, str]) -> str:
    order = {"summary": "PROFESSIONAL SUMMARY", "experience": "WORK EXPERIENCE",
             "skills": "SKILLS", "projects": "PROJECTS"}
    parts = []
    for key, label in order.items():
        content = sections.get(key, "").strip()
        if content:
            parts.append(f"## {label}\n{content}")
    return "\n\n".join(parts)


def _calc_improvement_score(
    original_text: str,
    rewritten: List[RewrittenSection],
    jd_keywords: List[str],
) -> float:
    if not jd_keywords:
        return 70.0
    improved_text  = " ".join(s.improved for s in rewritten)
    orig_matched, _ = match_keywords(original_text, jd_keywords)
    new_matched,  _ = match_keywords(improved_text, jd_keywords)
    orig_rate = len(orig_matched) / len(jd_keywords) * 100
    new_rate  = len(new_matched)  / len(jd_keywords) * 100
    return round(min(100.0, max(0.0, 60 + (new_rate - orig_rate) * 2)), 1)


# ── Agent class ───────────────────────────────────────────────────────────────

class RewriterAgent(BaseAgent):
    """Agent 6: Rewrite resume sections without hallucination."""

    def run(self, parsed_resume: Dict[str, Any], job_description: str) -> RewriteResult:
        self.logger.info("[RewriterAgent] Starting rewrite")

        sections_text = _build_sections_text(parsed_resume.get("sections", {}))
        jd_keywords   = extract_keywords_from_jd(job_description)

        llm_data = self._call_llm_json(
            system = _SYSTEM,
            user   = _USER.format(
                sections_text   = sections_text[:3500],
                job_description = job_description[:1500],
            ),
        )

        if not llm_data:
            self.logger.warning("[RewriterAgent] LLM unavailable — returning empty rewrite")
            return RewriteResult()

        raw_sections = llm_data.get("rewritten_sections", [])
        rewritten = []
        for s in raw_sections:
            try:
                rewritten.append(RewrittenSection(**s))
            except Exception:
                pass

        score = _calc_improvement_score(
            parsed_resume.get("raw_text", ""), rewritten, jd_keywords
        )

        result = RewriteResult(
            rewritten_sections        = rewritten,
            improved_summary          = llm_data.get("improved_summary", ""),
            added_keywords            = llm_data.get("added_keywords", []),
            improvement_notes         = llm_data.get("improvement_notes", ""),
            overall_improvement_score = score,
        )
        self.logger.info(
            f"[RewriterAgent] Rewrote {len(rewritten)} sections | score={score}"
        )
        return result


# ── Backward-compatible functional entry point ────────────────────────────────

def run_rewriter_agent(parsed_resume: Dict[str, Any], job_description: str) -> Dict[str, Any]:
    """Legacy entry point for old routes."""
    from app.core.config import settings
    llm = LLMClient(
        api_key     = settings.groq_api_key,
        model       = settings.llm_model,
        temperature = settings.llm_temperature,
        max_tokens  = settings.llm_max_tokens,
    )
    return RewriterAgent(llm).run(parsed_resume, job_description).model_dump()
