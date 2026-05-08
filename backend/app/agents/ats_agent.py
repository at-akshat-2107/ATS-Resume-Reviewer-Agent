"""
ATS Scorer Agent  (Agent 4 of 5)
==================================
Hybrid scoring: Final = Rule × 0.7  +  LLM × 0.3

Rule engine : 5-category model (scoring_service.py)
LLM engine  : LLaMA 3.3 — evaluates clarity, wording, impact
XAI output  : per-category reasons, bonuses, structured suggestion cards
"""
import re
from typing import Any, Dict, List, Optional, Tuple

from app.agents.base import BaseAgent
from app.core.exceptions import ScorerError
from app.core.logging import get_logger
from app.infrastructure.llm.client import LLMClient
from app.pipeline.models import (
    ATSScore,
    CategoryScore,
    ParsedResume,
    ScoreBreakdown,
    Suggestion,
)
from app.services.scoring_service import (
    apply_hybrid_formula,
    run_rule_based_scoring,
    score_to_grade,
)

logger = get_logger(__name__)

# ── Prompts ───────────────────────────────────────────────────────────────────

_SYSTEM = """\
You are an expert ATS resume evaluator and senior HR professional.
Score the resume quality 0–100, identify strengths and weaknesses with specifics.
Do NOT hallucinate. Return ONLY valid JSON.
"""

_USER = """\
Evaluate this resume. Return ONLY this JSON:
{{
  "llm_score"       : <integer 0-100>,
  "strengths"       : ["<strength with example>", ...],
  "weaknesses"      : ["<weakness with example>", ...],
  "top_suggestions" : ["<most impactful actionable suggestion>", ...]
}}

Rubric:
  Structure & Completeness : 0-25
  Experience Quality       : 0-25
  Skills & Tools           : 0-15
  Content Strength         : 0-20
  Readability              : 0-15

RESUME (first 3000 chars):
{resume_text}

Return ONLY the JSON.
"""

# ── Example library for suggestion cards ─────────────────────────────────────

_EXAMPLES: Dict[str, Dict[str, str]] = {
    "weak phrase": {
        "before": "Responsible for managing backend services and helped with API development.",
        "after":  "Engineered backend microservices handling 100K+ requests/day; developed REST APIs used by 3 client teams.",
        "tip":    "Start every bullet with a strong past-tense verb: Led, Built, Optimized, Reduced, Launched.",
    },
    "no strong action verb": {
        "before": "Worked on developing features and was involved in testing.",
        "after":  "Developed 12 product features using React; architected automated test suite reducing QA time by 40%.",
        "tip":    "Replace 'worked on', 'helped', 'was involved in' with impact-driven verbs.",
    },
    "no bullet": {
        "before": "At Acme Corp I was responsible for web apps, bug fixes, and deployments.",
        "after":  "• Developed 8 customer-facing features, increasing engagement by 22%\n• Resolved 40+ production bugs, improving uptime from 97% to 99.5%",
        "tip":    "One bullet = one achievement. Start with a verb, end with a result.",
    },
    "quantif": {
        "before": "Improved application performance and reduced infrastructure costs.",
        "after":  "Reduced API response time by 65% via query optimization; cut cloud costs by $12,000/year.",
        "tip":    "For every achievement ask: how much? how many? how fast? Add %, $, counts, or time.",
    },
    "no professional summary": {
        "before": "(no summary)",
        "after":  "Full-Stack Engineer with 5 years building scalable products with Python, React, AWS. Delivered features for 500K+ users.",
        "tip":    "Formula: [Role] with [X years] in [skills]. [One quantified win].",
    },
    "no skills": {
        "before": "(no skills section)",
        "after":  "Languages: Python, JavaScript\nFrameworks: React, FastAPI\nCloud: AWS, Docker\nDatabases: PostgreSQL, Redis",
        "tip":    "Add a dedicated Skills section — ATS systems scan it heavily.",
    },
    "no recognizable tool": {
        "before": "Used cloud and backend technologies.",
        "after":  "Built REST APIs with FastAPI; deployed on AWS ECS; used PostgreSQL + Redis.",
        "tip":    "Name every language, framework, database, and platform — ATS keyword-matches tool names.",
    },
    "categoriz": {
        "before": "Python, React, Docker, SQL, Agile, Git",
        "after":  "Languages: Python, JS\nFrameworks: React, FastAPI\nCloud: AWS, Docker\nDatabases: PostgreSQL",
        "tip":    "Sub-headings (Languages:, Frameworks:, Cloud:, Databases:) score higher on ATS.",
    },
    "generic skill": {
        "before": "Communication, Teamwork, Problem Solving, Microsoft Office",
        "after":  "Python, TypeScript, React, FastAPI, PostgreSQL, Docker, AWS, Git",
        "tip":    "Every skill should be a searchable, specific technology.",
    },
}

_CATEGORY_PRIORITY = {
    "Content Strength & Impact":       "high",
    "Experience Quality":              "high",
    "Resume Structure & Completeness": "medium",
    "Skills & Tools Quality":          "medium",
    "Readability & Formatting":        "low",
}


def _find_example(issue: str) -> Optional[Dict[str, str]]:
    lower = issue.lower()
    for pattern, ex in _EXAMPLES.items():
        if pattern in lower:
            return ex
    return None


def _split_issue_fix(text: str) -> Tuple[str, str]:
    clean = re.sub(r"^\[.*?\]\s*", "", text.strip())
    for sep in (" — ", " - "):
        if sep in clean:
            parts = clean.split(sep, 1)
            return parts[0].strip(), parts[1].strip()
    return clean, f"Review and fix: {clean}"


def _build_suggestions(rule_result: Dict, llm_top: List[str]) -> List[Suggestion]:
    suggestions: List[Suggestion] = []
    seen: set = set()

    def _add(section: str, issue: str, fix: str, priority: str) -> None:
        key = issue.lower()[:60]
        if key in seen:
            return
        seen.add(key)
        ex = _find_example(issue)
        suggestions.append(Suggestion(
            section    = section,
            issue      = issue,
            suggestion = fix,
            priority   = priority,  # type: ignore[arg-type]
            before     = ex["before"] if ex else None,
            after      = ex["after"]  if ex else None,
            tip        = ex["tip"]    if ex else None,
        ))

    for cat in rule_result["categories"]:
        label    = cat["label"]
        priority = _CATEGORY_PRIORITY.get(label, "medium")
        for penalty in cat.get("penalties", []):
            issue, fix = _split_issue_fix(penalty)
            _add(label, issue, fix, "high")
        for reason in cat.get("reasons", []):
            issue, fix = _split_issue_fix(reason)
            _add(label, issue, fix, priority)

    for s in llm_top:
        if s and s.strip():
            issue, fix = _split_issue_fix(s)
            _add("General", issue, fix, "medium")

    order = {"high": 0, "medium": 1, "low": 2}
    suggestions.sort(key=lambda x: order.get(x.priority, 1))
    return suggestions[:12]


# ── Agent class ───────────────────────────────────────────────────────────────

class ATSScorerAgent(BaseAgent):
    """Agent 4: Hybrid ATS scoring with XAI output."""

    def run(self, resume: ParsedResume) -> ATSScore:
        self.logger.info("[ATSScorerAgent] Scoring resume")

        # Step 1: Rule-based (always succeeds)
        rule_result = run_rule_based_scoring(resume.model_dump())
        rule_score  = rule_result["rule_score"]
        self.logger.info(f"[ATSScorerAgent] Rule score: {rule_score}/100")

        # Step 2: LLM evaluation (optional)
        llm_data = self._call_llm_json(
            system = _SYSTEM,
            user   = _USER.format(resume_text=resume.raw_text[:3000]),
        )
        llm_available = bool(llm_data)
        llm_score: Optional[float] = None

        if llm_data:
            raw_llm = llm_data.get("llm_score")
            if raw_llm is not None:
                llm_score = float(max(0, min(100, int(raw_llm))))
        self.logger.info(f"[ATSScorerAgent] LLM score: {llm_score} (available={llm_available})")

        # Step 3: Hybrid formula
        if llm_available and llm_score is not None:
            final = apply_hybrid_formula(rule_score, llm_score)
        else:
            final = round(float(rule_score), 1)

        grade = score_to_grade(final)

        # Step 4: XAI reasons
        xai = rule_result["all_reasons"] + rule_result["all_penalties"]
        for w in (llm_data or {}).get("weaknesses", []):
            if w and w not in xai:
                xai.append(f"[AI Evaluation] {w}")

        # Step 5: Strengths
        strengths: List[str] = []
        for cat in rule_result["categories"]:
            for bonus in cat.get("bonuses", []):
                strengths.append(f"[{cat['label']}] {bonus}")
        strengths += (llm_data or {}).get("strengths", [])

        # Step 6: Structured suggestions
        llm_top = (llm_data or {}).get("top_suggestions", [])
        structured = _build_suggestions(rule_result, llm_top)

        # Step 7: Assemble breakdown
        bd_raw = rule_result["breakdown"]
        breakdown = ScoreBreakdown(
            structure   = bd_raw.get("structure",   0),
            experience  = bd_raw.get("experience",  0),
            skills      = bd_raw.get("skills",      0),
            content     = bd_raw.get("content",     0),
            readability = bd_raw.get("readability", 0),
        )

        cats = [
            CategoryScore(**cat) if isinstance(cat, dict) else cat
            for cat in rule_result["categories"]
        ]

        self.logger.info(f"[ATSScorerAgent] Final: {final} Grade: {grade}")
        return ATSScore(
            overall_score          = final,
            rule_score             = rule_score,
            llm_score              = llm_score,
            llm_available          = llm_available,
            grade                  = grade,
            breakdown              = breakdown,
            categories             = cats,
            reasons                = xai[:10],
            strengths              = strengths,
            weaknesses             = (llm_data or {}).get("weaknesses", []),
            structured_suggestions = structured,
            top_suggestions        = llm_top,
        )


# ── Backward-compatible functional entry point ────────────────────────────────

def run_ats_agent(parsed_resume: Dict[str, Any], job_description: Optional[str] = None) -> Dict[str, Any]:
    """Legacy entry point — used by old routes."""
    from app.core.config import settings
    llm = LLMClient(
        api_key     = settings.groq_api_key,
        model       = settings.llm_model,
        temperature = settings.llm_temperature,
        max_tokens  = settings.llm_max_tokens,
    )
    resume = ParsedResume(**parsed_resume) if isinstance(parsed_resume, dict) else parsed_resume
    result = ATSScorerAgent(llm).run(resume)
    data = result.model_dump()
    # Legacy fields
    data["overall_score"]      = result.overall_score
    data["keyword_match_rate"] = 0.0
    data["matched_keywords"]   = []
    data["missing_keywords"]   = []
    return data
