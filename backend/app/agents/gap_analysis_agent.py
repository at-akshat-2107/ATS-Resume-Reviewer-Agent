"""
Gap Analysis Agent  (Agent 3 of 5)
=====================================
Compares parsed resume against structured JD requirements.
Pure Python — no LLM calls; fast and deterministic.

Output: GapAnalysis Pydantic model
"""
import re
from typing import Dict, List, Optional, Tuple

from app.agents.base import BaseAgent
from app.core.logging import get_logger
from app.infrastructure.llm.client import LLMClient
from app.pipeline.models import GapAnalysis, JDAnalysis, ParsedResume

logger = get_logger(__name__)


# ── Pure helpers ──────────────────────────────────────────────────────────────

def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9+#\s]", " ", text.lower()).strip()


def _keyword_in_text(keyword: str, resume_text: str) -> bool:
    if not keyword:
        return False
    kw   = _normalize(keyword)
    text = _normalize(resume_text)
    if kw in text:
        return True
    if " " not in kw:
        return bool(re.search(rf"\b{re.escape(kw)}\b", text))
    return False


def _split_matched_missing(
    keywords: List[str], resume_text: str
) -> Tuple[List[str], List[str]]:
    matched, missing = [], []
    for kw in keywords:
        (matched if _keyword_in_text(kw, resume_text) else missing).append(kw) if kw else None
    return matched, missing


def _detect_weak_areas(
    resume: ParsedResume,
    missing_required: List[str],
    missing_tools: List[str],
) -> List[str]:
    weak: List[str] = []

    if missing_required:
        sample = missing_required[:5]
        tail   = f" and {len(missing_required) - 5} more" if len(missing_required) > 5 else ""
        weak.append(f"Missing {len(missing_required)} required skill(s): {', '.join(sample)}{tail}")

    if missing_tools:
        sample = missing_tools[:5]
        tail   = f" and {len(missing_tools) - 5} more" if len(missing_tools) > 5 else ""
        weak.append(f"Missing {len(missing_tools)} tool(s)/technology(ies): {', '.join(sample)}{tail}")

    metrics = re.findall(r"\d+\s*%|\d+x\b|\$\s*\d+|\b\d{2,}\s+(?:users|customers|records)\b",
                         resume.raw_text)
    if len(metrics) < 3:
        weak.append("Limited quantified achievements — add %, $ values, and measurable outcomes")

    if not resume.sections.get("summary", "").strip():
        weak.append("No professional summary — add a 2–3 sentence summary targeted at the role")
    elif len(resume.sections.get("summary", "").split()) < 25:
        wc = len(resume.sections.get("summary", "").split())
        weak.append(f"Summary too short ({wc} words) — expand to 40–80 words targeting this role")

    bullets = len(re.findall(r"^[\s]*[•\-\*▶▸→➤]\s+.{15,}", resume.raw_text, re.MULTILINE))
    if bullets < 5:
        weak.append("Too few achievement bullets — aim for 3–5 per role with action verbs + results")

    return weak[:8]


# ── Agent class ───────────────────────────────────────────────────────────────

class GapAnalysisAgent(BaseAgent):
    """
    Agent 3: Compare resume against JD requirements and report all gaps.
    Does not make LLM calls — fast and deterministic.
    """

    def __init__(self, llm: Optional[LLMClient] = None) -> None:
        if llm is not None:
            super().__init__(llm)
        else:
            self.llm    = None          # type: ignore[assignment]
            self.logger = logger

    def run(self, resume: ParsedResume, jd: JDAnalysis) -> GapAnalysis:
        self.logger.info("[GapAnalysisAgent] Running gap analysis")

        all_kws  = jd.all_keywords
        required = jd.required_skills
        tools    = jd.tools

        if not all_kws:
            self.logger.info("[GapAnalysisAgent] No JD keywords — skipping")
            return GapAnalysis.empty()

        text = resume.raw_text

        matched_kws,   missing_kws   = _split_matched_missing(all_kws,  text)
        matched_req,   missing_req   = _split_matched_missing(required, text)
        matched_tools, missing_tools = _split_matched_missing(tools,    text)

        total      = len(all_kws)
        match_rate = round(len(matched_kws) / total * 100, 1) if total else 0.0

        req_total = len(required)
        req_rate  = len(matched_req) / req_total if req_total else (match_rate / 100)
        kw_score  = round((req_rate * 0.6 + (match_rate / 100) * 0.4) * 100, 1)

        weak = _detect_weak_areas(resume, missing_req, missing_tools)

        result = GapAnalysis(
            matched_keywords = matched_kws[:30],
            missing_keywords = missing_kws[:30],
            match_rate       = match_rate,
            keyword_score    = kw_score,
            weak_areas       = weak,
            matched_required = matched_req,
            missing_required = missing_req,
            matched_tools    = matched_tools,
            missing_tools    = missing_tools,
        )
        self.logger.info(
            f"[GapAnalysisAgent] Done — matched={len(matched_kws)}/{total} "
            f"({match_rate}%) score={kw_score}"
        )
        return result


# ── Backward-compatible functional entry point ────────────────────────────────

def run_gap_analysis_agent(
    parsed_resume: Dict,
    jd_data: Dict,
) -> Dict:
    """Legacy entry point for old routes — converts dicts to/from models."""
    resume = ParsedResume(**parsed_resume) if isinstance(parsed_resume, dict) else parsed_resume
    jd     = JDAnalysis(**jd_data)        if isinstance(jd_data, dict)        else jd_data
    return GapAnalysisAgent().run(resume, jd).model_dump()
