"""
Improvement Agent  (Agent 5 of 5)
====================================
Generates actionable resume improvement suggestions.
Does NOT rewrite — that's the Rewriter Agent's job.

Strategy
─────────
1. Rule-based suggestions (always runs, uses gap_analysis data when available)
2. LLM suggestions (optional — fails gracefully)
3. Merge, deduplicate, sort by priority

Output: ImprovementResult Pydantic model
"""
from typing import Any, Dict, List, Optional

from app.agents.base import BaseAgent
from app.core.logging import get_logger
from app.infrastructure.llm.client import LLMClient
from app.pipeline.models import GapAnalysis, ImprovementResult, ImprovementSuggestion, ParsedResume
from app.services.keyword_service import detect_weak_verbs, extract_keywords_from_jd, match_keywords

logger = get_logger(__name__)

# ── Prompts ───────────────────────────────────────────────────────────────────

_SYSTEM = """\
You are an expert resume coach and career advisor.
Provide actionable improvement suggestions only — do NOT rewrite content.
Do NOT invent skills or experience not in the resume.
Return ONLY valid JSON.
"""

_USER = """\
Analyze this resume against the job description and return improvement suggestions.

Return this exact JSON:
{{
  "suggestions": [
    {{
      "section"    : "<section name>",
      "issue"      : "<specific issue found>",
      "suggestion" : "<how to fix it>",
      "priority"   : "<high|medium|low>"
    }}
  ],
  "missing_keywords" : ["<keyword>", ...],
  "structural_issues": ["<issue>", ...],
  "overall_feedback" : "<2-3 sentence overall assessment>"
}}

RESUME:
{resume_text}

JOB DESCRIPTION:
{job_description}

Return ONLY the JSON.
"""

_PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


# ── Agent class ───────────────────────────────────────────────────────────────

class ImprovementAgent(BaseAgent):
    """Agent 5: Generate actionable improvement suggestions."""

    def run(
        self,
        resume: ParsedResume,
        job_description: str = "",
        gap_analysis: Optional[GapAnalysis] = None,
    ) -> ImprovementResult:
        self.logger.info("[ImprovementAgent] Generating suggestions")

        # Prefer pre-computed gap keywords over re-deriving them
        if gap_analysis and gap_analysis.missing_keywords:
            missing_for_rules = gap_analysis.missing_keywords
        else:
            jd_kws = extract_keywords_from_jd(job_description)
            _, missing_for_rules = match_keywords(resume.raw_text, jd_kws)

        # Step 1: Rule-based suggestions
        rule_suggestions = self._rule_based(resume, missing_for_rules)

        # Step 2: LLM suggestions (optional)
        llm_data = None
        if job_description.strip():
            llm_data = self._call_llm_json(
                system = _SYSTEM,
                user   = _USER.format(
                    resume_text     = resume.raw_text[:3000],
                    job_description = job_description[:1500],
                ),
            )

        llm_suggestions = []
        if llm_data:
            for s in llm_data.get("suggestions", []):
                try:
                    llm_suggestions.append(ImprovementSuggestion(**s))
                except Exception:
                    pass

        # Step 3: Merge & deduplicate (LLM first, then rule)
        all_sugs = llm_suggestions + rule_suggestions
        seen: set = set()
        unique: List[ImprovementSuggestion] = []
        for s in all_sugs:
            key = s.issue[:50].lower()
            if key not in seen:
                seen.add(key)
                unique.append(s)

        unique.sort(key=lambda s: _PRIORITY_ORDER.get(s.priority, 3))

        # Step 4: Missing keywords
        if gap_analysis and gap_analysis.missing_keywords:
            missing_kws = gap_analysis.missing_keywords[:10]
        elif llm_data:
            missing_kws = (llm_data.get("missing_keywords") or missing_for_rules)[:10]
        else:
            missing_kws = missing_for_rules[:10]

        # Step 5: Structural issues (from LLM + gap weak areas)
        structural: List[str] = []
        if llm_data:
            structural += llm_data.get("structural_issues", [])
        if gap_analysis:
            structural += gap_analysis.weak_areas

        result = ImprovementResult(
            suggestions      = unique[:15],
            missing_keywords = missing_kws,
            structural_issues = structural,
            overall_feedback = (llm_data or {}).get("overall_feedback", ""),
        )
        self.logger.info(f"[ImprovementAgent] Done — {len(result.suggestions)} suggestions")
        return result

    def _rule_based(
        self,
        resume: ParsedResume,
        missing_kws: List[str],
    ) -> List[ImprovementSuggestion]:
        """Fast rule-based suggestion generation."""
        suggestions: List[ImprovementSuggestion] = []
        c = resume.contact_info

        if not c.linkedin:
            suggestions.append(ImprovementSuggestion(
                section="Contact", priority="high",
                issue="LinkedIn profile URL missing",
                suggestion="Add your LinkedIn URL — recruiters verify candidates this way",
            ))
        if not c.email:
            suggestions.append(ImprovementSuggestion(
                section="Contact", priority="high",
                issue="Email address not found",
                suggestion="Include a professional email address at the top",
            ))
        if not resume.sections.get("summary"):
            suggestions.append(ImprovementSuggestion(
                section="Summary", priority="high",
                issue="No professional summary found",
                suggestion="Add a 3–4 sentence summary highlighting your experience, key skills, and goal",
            ))
        if len(resume.skills) < 8:
            suggestions.append(ImprovementSuggestion(
                section="Skills", priority="medium",
                issue=f"Only {len(resume.skills)} skills listed — ATS expects 10+",
                suggestion="Expand Skills section with specific tools, languages, and frameworks",
            ))

        weak = detect_weak_verbs(resume.raw_text)
        if weak:
            suggestions.append(ImprovementSuggestion(
                section="Experience", priority="medium",
                issue=f"Weak action verbs: {', '.join(weak[:5])}",
                suggestion="Replace with: led, built, optimized, engineered, delivered",
            ))

        for kw in missing_kws[:5]:
            suggestions.append(ImprovementSuggestion(
                section="Skills / Experience", priority="high",
                issue=f"JD keyword '{kw}' missing from resume",
                suggestion=f"If you have experience with '{kw}', add it explicitly to Skills or Experience",
            ))

        return suggestions


# ── Backward-compatible functional entry point ────────────────────────────────

def run_improvement_agent(
    parsed_resume: Dict[str, Any],
    job_description: str = "",
    gap_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Legacy entry point for old routes."""
    from app.core.config import settings
    llm = LLMClient(
        api_key     = settings.groq_api_key,
        model       = settings.llm_model,
        temperature = settings.llm_temperature,
        max_tokens  = settings.llm_max_tokens,
    )
    resume = ParsedResume(**parsed_resume)                      if isinstance(parsed_resume, dict) else parsed_resume
    gap    = GapAnalysis(**gap_data) if gap_data else None
    return ImprovementAgent(llm).run(resume, job_description, gap).model_dump()
