"""
JD Analyzer Agent  (Agent 2 of 5)
===================================
Extracts structured requirements from a job description.

Strategy
─────────
1. Rule-based pass (fast, always succeeds) — keyword matching + regex patterns
2. LLM enrichment (may fail gracefully) — deeper semantic extraction
3. Merge: prefer LLM where available, fall back to rule data

Output: JDAnalysis Pydantic model
"""
import re
from typing import Any, Dict, List, Optional

from app.agents.base import BaseAgent
from app.core.exceptions import JDAnalyzerError
from app.core.logging import get_logger
from app.infrastructure.llm.client import LLMClient
from app.pipeline.models import JDAnalysis
from app.services.keyword_service import ALL_TECH_KEYWORDS, extract_keywords_from_jd

logger = get_logger(__name__)

# ── Prompts ───────────────────────────────────────────────────────────────────

_SYSTEM = """\
You are an expert job description analyst and technical recruiter.
Extract structured requirements from job descriptions accurately.
Return ONLY valid JSON — no markdown, no extra text.
"""

_USER = """\
Analyze this job description and extract structured requirements.

Return ONLY this JSON (no extra text):
{{
  "required_skills"  : ["<skill or technology>", ...],
  "nice_to_have"     : ["<skill or technology>", ...],
  "tools"            : ["<specific tool/technology>", ...],
  "responsibilities" : ["<key responsibility>", ...],
  "role_level"       : "<junior|mid|senior|lead|not_specified>",
  "domain"           : "<backend|frontend|fullstack|data|devops|ml|mobile|other>"
}}

JOB DESCRIPTION:
{job_description}

Return ONLY the JSON object.
"""

# ── Detectors ─────────────────────────────────────────────────────────────────

_ROLE_LEVEL = {
    "junior": [r"\bjunior\b", r"\bentry.?level\b", r"\b0[-–]2\s*years?\b", r"\bgraduate\b", r"\bfresher\b"],
    "mid":    [r"\bmid.?level\b", r"\b2[-–]5\s*years?\b", r"\b[34]\+\s*years?\b"],
    "senior": [r"\bsenior\b", r"\b5\+\s*years?\b", r"\b[67]\+\s*years?\b"],
    "lead":   [r"\b(tech|engineering|team)\s*lead\b", r"\bprincipal\b", r"\bstaff\s*engineer\b",
               r"\barchitect\b", r"\bvp\b", r"\bhead\s*of\b", r"\bdirector\b"],
}

_DOMAIN = {
    "fullstack": [r"\bfull.?stack\b"],
    "backend":   [r"\bbackend\b", r"\bback.?end\b", r"\bserver.?side\b"],
    "frontend":  [r"\bfrontend\b", r"\bfront.?end\b", r"\bui\s*developer\b"],
    "data":      [r"\bdata\s*(engineer|scientist|analyst)\b", r"\betl\b", r"\bdata\s*pipeline\b"],
    "devops":    [r"\bdevops\b", r"\bsre\b", r"\bplatform\s*engineer\b", r"\bsite\s*reliability\b"],
    "ml":        [r"\bmachine\s*learning\b", r"\bml\s*engineer\b", r"\bai\s*engineer\b"],
    "mobile":    [r"\bmobile\b", r"\bios\b", r"\bandroid\b", r"\bflutter\b", r"\breact\s*native\b"],
}


def _detect_role_level(text: str) -> str:
    lower = text.lower()
    for level, patterns in _ROLE_LEVEL.items():
        if any(re.search(p, lower) for p in patterns):
            return level
    return "not_specified"


def _detect_domain(text: str) -> str:
    lower = text.lower()
    for domain, patterns in _DOMAIN.items():
        if any(re.search(p, lower) for p in patterns):
            return domain
    return "other"


def _rule_extract(job_description: str) -> Dict[str, Any]:
    keywords   = extract_keywords_from_jd(job_description)
    tools      = [kw for kw in keywords if kw.lower() in ALL_TECH_KEYWORDS]
    skills     = [kw for kw in keywords if kw.lower() not in ALL_TECH_KEYWORDS]
    return {
        "required_skills":  skills[:20],
        "nice_to_have":     [],
        "tools":            tools[:30],
        "responsibilities": [],
        "role_level":       _detect_role_level(job_description),
        "domain":           _detect_domain(job_description),
        "all_keywords":     keywords,
    }


# ── Agent class ───────────────────────────────────────────────────────────────

class JDAnalyzerAgent(BaseAgent):
    """Agent 2: Analyze a job description and extract structured requirements."""

    def run(self, job_description: str) -> JDAnalysis:
        if not job_description or not job_description.strip():
            return JDAnalysis.empty()

        self.logger.info("[JDAnalyzerAgent] Analyzing JD")

        # Step 1: Rule-based baseline (always succeeds)
        rule = _rule_extract(job_description)

        # Step 2: LLM enrichment (optional — fails gracefully)
        llm = self._call_llm_json(
            system = _SYSTEM,
            user   = _USER.format(job_description=job_description[:2000]),
            max_tokens = 1024,
        )

        if llm:
            required  = llm.get("required_skills") or rule["required_skills"]
            nice      = llm.get("nice_to_have", [])
            tools     = llm.get("tools")            or rule["tools"]
            resps     = llm.get("responsibilities", [])
            level     = llm.get("role_level",       rule["role_level"])
            domain    = llm.get("domain",           rule["domain"])
        else:
            self.logger.info("[JDAnalyzerAgent] LLM unavailable — using rule extraction")
            required, nice, tools, resps = (
                rule["required_skills"], [], rule["tools"], []
            )
            level, domain = rule["role_level"], rule["domain"]

        all_kws = list(dict.fromkeys(
            [kw.lower().strip() for kw in (required + nice + tools) if kw]
            + [kw.lower().strip() for kw in rule["all_keywords"] if kw]
        ))

        result = JDAnalysis(
            required_skills  = [s for s in required  if s][:25],
            nice_to_have     = [s for s in nice       if s][:15],
            tools            = [s for s in tools      if s][:30],
            responsibilities = [r for r in resps      if r][:10],
            role_level       = level,
            domain           = domain,
            all_keywords     = all_kws[:50],
        )
        self.logger.info(
            f"[JDAnalyzerAgent] Done — {len(result.all_keywords)} keywords "
            f"level={level} domain={domain}"
        )
        return result


# ── Backward-compatible functional entry point ────────────────────────────────

def run_jd_analyzer_agent(job_description: str) -> Dict[str, Any]:
    """Legacy entry point — used by old routes."""
    from app.core.config import settings
    llm = LLMClient(
        api_key     = settings.groq_api_key,
        model       = settings.llm_model,
        temperature = settings.llm_temperature,
        max_tokens  = settings.llm_max_tokens,
    )
    return JDAnalyzerAgent(llm).run(job_description).model_dump()
