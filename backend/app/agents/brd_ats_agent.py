"""
BRD ATS Scorer Agent
=====================
Implements the full BRD-compliant scoring model:
  • 12 rule-based modules  (80 pts total)
  • 1 JD / gap-analysis module (20 pts, optional)
  • LLM enrichment for CT module (Consistency) and Smart Summary
  • Generates a Smart Summary with readiness level, strengths, risks,
    missing keywords, and rewrite opportunities.
"""
import re
from typing import Any, Dict, List, Optional

from app.agents.base import BaseAgent
from app.core.exceptions import ScorerError
from app.core.logging import get_logger
from app.infrastructure.llm.client import LLMClient
from app.pipeline.models import (
    ATSScore,
    BRDModuleResult,
    CategoryScore,
    GapAnalysis,
    ParsedResume,
    ScoreBreakdown,
    SmartSummary,
    Suggestion,
)
from app.services.brd_scoring_service import run_brd_scoring

logger = get_logger(__name__)


# ── LLM prompts ───────────────────────────────────────────────────────────────

_CT_SYSTEM = """\
You are an expert resume fraud-detection and consistency analyst.
Analyse the resume text and identify inconsistencies between claims and evidence.
Be fair, professional, and specific. Return ONLY valid JSON. Do NOT hallucinate.
"""

_CT_USER = """\
Analyse this resume for consistency and truthfulness issues. Return ONLY this JSON:
{{
  "seniority_inflation": "<null | one-sentence description of seniority mismatch>",
  "keyword_stuffing_note": "<null | describe suspicious keyword overuse>",
  "unsupported_claims": ["<skill or claim that lacks evidence>", ...],
  "date_notes": "<null | any suspicious date pattern>",
  "overall_truthfulness": "high | medium | low"
}}

RESUME (first 3500 chars):
{resume_text}

Return ONLY the JSON.
"""

_SUMMARY_SYSTEM = """\
You are a senior recruiter and ATS expert writing a resume readiness report.
Be direct, specific, and actionable. Return ONLY valid JSON. Do NOT hallucinate.
"""

_SUMMARY_USER = """\
Based on the BRD module scores and resume text below, generate a recruiter-style
smart summary. Return ONLY this JSON:
{{
  "top_strengths": ["<specific strength with evidence>", "<strength>", "<strength>", "<strength>", "<strength>"],
  "top_risks": ["<specific risk with recommended fix>", "<risk>", "<risk>", "<risk>", "<risk>"],
  "rewrite_opportunities": [
    "<most impactful rewrite that would boost ATS score>",
    "<rewrite>", "<rewrite>", "<rewrite>", "<rewrite>"
  ],
  "non_ats_elements": ["<element if found, else empty list>"],
  "overall_assessment": "<2-3 sentence honest assessment of this resume's ATS readiness>"
}}

MODULE SCORES SUMMARY:
{module_summary}

RESUME TEXT (first 2500 chars):
{resume_text}

Return ONLY the JSON.
"""

# ── Grade + readiness mapping ─────────────────────────────────────────────────

def _score_to_grade(score: float) -> str:
    if score >= 85: return "A"
    if score >= 70: return "B"
    if score >= 55: return "C"
    if score >= 40: return "D"
    return "F"


def _score_to_readiness(score: float) -> str:
    if score >= 85: return "Strong fit"
    if score >= 70: return "Moderate fit"
    if score >= 50: return "Needs improvement"
    return "High risk for ATS rejection"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _module_summary_text(modules: List[Dict]) -> str:
    lines = []
    for m in modules:
        pct = round((m['score'] / max(m['max_score'], 1)) * 100)
        lines.append(f"  {m['module_name']}: {m['score']}/{m['max_score']} ({pct}%)")
        for f in m.get('flags', [])[:2]:
            lines.append(f"    ⚠ {f}")
    return "\n".join(lines)


def _build_smart_summary(
    modules: List[Dict],
    total_score: float,
    llm_data: Optional[Dict],
    gap_analysis: Optional[GapAnalysis],
    raw_text: str,
) -> SmartSummary:
    """Build SmartSummary from rule results + optional LLM data."""
    readiness = _score_to_readiness(total_score)

    # ── Collect strengths from module bonuses ─────────────────────────────────
    rule_strengths: List[str] = []
    for m in modules:
        for b in m.get('bonuses', [])[:2]:
            rule_strengths.append(f"[{m['module_name']}] {b}")

    # ── Collect risks from module flags ───────────────────────────────────────
    rule_risks: List[str] = []
    for m in modules:
        flags = m.get('flags', []) + m.get('penalties', [])
        for f in flags[:2]:
            rule_risks.append(f"[{m['module_name']}] {f}")

    # ── Collect non-ATS elements ──────────────────────────────────────────────
    non_ats: List[str] = []
    raw_lower = raw_text.lower()
    if re.search(r'[★☆♦◆❖■□▪▫]{3,}', raw_text):
        non_ats.append("Decorative rating bars detected — replace with plain text")
    if re.search(r'[\U0001F600-\U0001F6FF]', raw_text, re.UNICODE):
        non_ats.append("Emoji characters present — remove all emojis for ATS compatibility")
    if len(re.findall(r'\b[A-Z]{5,}\b', raw_text)) > 15:
        non_ats.append("Heavy use of ALL CAPS — may indicate graphical elements that don't parse well")

    # ── Missing keywords from gap analysis ───────────────────────────────────
    missing_kw: List[str] = []
    if gap_analysis:
        missing_kw = (gap_analysis.missing_required or [])[:8] or gap_analysis.missing_keywords[:8]

    # ── Merge with LLM data ───────────────────────────────────────────────────
    if llm_data:
        llm_strengths  = llm_data.get('top_strengths', [])[:5]
        llm_risks      = llm_data.get('top_risks', [])[:5]
        llm_rewrites   = llm_data.get('rewrite_opportunities', [])[:5]
        llm_non_ats    = llm_data.get('non_ats_elements', [])
        overall_assess = llm_data.get('overall_assessment', '')
    else:
        llm_strengths  = []
        llm_risks      = []
        llm_rewrites   = []
        llm_non_ats    = []
        overall_assess = ''

    # ── Rewrite opportunities — rule-based fallback ───────────────────────────
    rule_rewrites: List[str] = []
    for m in modules:
        flags = m.get('flags', [])
        if flags:
            rule_rewrites.append(flags[0])  # top flag per module = top rewrite opportunity

    # Merge: LLM takes priority, fill with rule-based
    final_strengths  = _merge_dedupe(llm_strengths, rule_strengths, limit=5)
    final_risks      = _merge_dedupe(llm_risks, rule_risks, limit=5)
    final_rewrites   = _merge_dedupe(llm_rewrites, rule_rewrites, limit=5)
    final_non_ats    = list(dict.fromkeys(non_ats + llm_non_ats))[:5]

    return SmartSummary(
        ats_readiness_level    = readiness,
        top_strengths          = final_strengths,
        top_risks              = final_risks,
        missing_keywords       = missing_kw,
        rewrite_opportunities  = final_rewrites,
        non_ats_elements       = final_non_ats,
        overall_assessment     = overall_assess,
    )


def _merge_dedupe(primary: List[str], fallback: List[str], limit: int) -> List[str]:
    seen: set = set()
    result: List[str] = []
    for item in primary + fallback:
        key = item.lower()[:50]
        if key not in seen and item.strip():
            seen.add(key)
            result.append(item)
        if len(result) >= limit:
            break
    return result


def _build_structured_suggestions(modules: List[Dict]) -> List[Suggestion]:
    """Build structured suggestion cards from module flags."""
    suggestions: List[Suggestion] = []
    seen: set = set()

    priority_map = {
        'MC': 'high', 'SP': 'high', 'CT': 'high', 'JD': 'high',
        'IM': 'high', 'WQ': 'medium', 'PV': 'medium', 'EC': 'medium',
        'FR': 'medium', 'AP': 'medium', 'TD': 'medium',
        'CS': 'low', 'LD': 'low',
    }

    for mod in modules:
        mod_id   = mod.get('module_id', 'GEN')
        mod_name = mod.get('module_name', 'General')
        priority = priority_map.get(mod_id, 'medium')

        all_issues = mod.get('penalties', []) + mod.get('flags', [])
        for issue in all_issues[:3]:
            key = issue.lower()[:55]
            if key in seen:
                continue
            seen.add(key)
            # Try to split issue into issue + fix
            fix = ""
            if ' — ' in issue:
                parts = issue.split(' — ', 1)
                issue_txt, fix = parts[0].strip(), parts[1].strip()
            else:
                issue_txt = issue.strip()
                fix = f"Review and address: {issue_txt}"

            suggestions.append(Suggestion(
                section    = mod_name,
                issue      = issue_txt,
                suggestion = fix,
                priority   = priority,  # type: ignore[arg-type]
            ))

    order = {'high': 0, 'medium': 1, 'low': 2}
    suggestions.sort(key=lambda x: order.get(x.priority, 1))
    return suggestions[:15]


def _build_score_breakdown(modules: List[Dict]) -> ScoreBreakdown:
    """Build ScoreBreakdown from BRD modules (maps to legacy fields for backward compat)."""
    scores = {m['module_id']: m['score'] for m in modules}
    return ScoreBreakdown(
        structure   = int(scores.get('SP', 0)),
        experience  = int(scores.get('CT', 0)),
        skills      = int(scores.get('MC', 0)),
        content     = int(scores.get('PV', 0)),
        readability = int(scores.get('FR', 0)),
    )


# ── Agent class ───────────────────────────────────────────────────────────────

class BRDATSScorerAgent(BaseAgent):
    """
    Agent 4: BRD-compliant ATS scoring with Smart Summary.

    Scoring flow:
      1. Run all 12 rule-based BRD modules (brd_scoring_service, 80 pts)
      2. Run JD fit module (from gap_analysis, 20 pts)
      3. LLM call for CT module enrichment (Consistency & Truthfulness)
      4. LLM call for Smart Summary generation
      5. Assemble ATSScore with brd_modules + smart_summary
    """

    def run(
        self,
        resume: ParsedResume,
        gap_analysis: Optional[GapAnalysis] = None,
    ) -> ATSScore:
        self.logger.info("[BRDATSScorerAgent] Starting BRD scoring")

        # ── Step 1: LLM — Module 7 enrichment (Consistency) ──────────────────
        ct_llm_flags: List[str] = []
        ct_data = self._call_llm_json(
            system = _CT_SYSTEM,
            user   = _CT_USER.format(resume_text=resume.raw_text[:3500]),
        )
        if ct_data:
            if ct_data.get('seniority_inflation'):
                ct_llm_flags.append(ct_data['seniority_inflation'])
            if ct_data.get('keyword_stuffing_note'):
                ct_llm_flags.append(ct_data['keyword_stuffing_note'])
            for claim in (ct_data.get('unsupported_claims') or [])[:2]:
                ct_llm_flags.append(f"Skill '{claim}' listed but not evidenced in resume body")
            if ct_data.get('date_notes'):
                ct_llm_flags.append(ct_data['date_notes'])

        # ── Step 2: Run all BRD modules ───────────────────────────────────────
        gap_dict = gap_analysis.model_dump() if gap_analysis else None
        brd = run_brd_scoring(
            parsed       = resume.model_dump(),
            gap_analysis = gap_dict,
            ct_llm_flags = ct_llm_flags,
        )
        all_modules  = brd['all_modules']
        total_score  = brd['total_score']
        rule_score   = brd['rule_score']
        jd_score     = brd['jd_score']
        jd_provided  = brd['jd_provided']

        self.logger.info(
            f"[BRDATSScorerAgent] rule={rule_score}/80 jd={jd_score}/20 total={total_score}/100"
        )

        # ── Step 3: LLM — Smart Summary ───────────────────────────────────────
        module_summary_text = _module_summary_text(all_modules)
        summary_data = self._call_llm_json(
            system = _SUMMARY_SYSTEM,
            user   = _SUMMARY_USER.format(
                module_summary = module_summary_text,
                resume_text    = resume.raw_text[:2500],
            ),
        )

        # ── Step 4: Build SmartSummary ────────────────────────────────────────
        smart_summary = _build_smart_summary(
            modules      = all_modules,
            total_score  = total_score,
            llm_data     = summary_data,
            gap_analysis = gap_analysis,
            raw_text     = resume.raw_text,
        )

        # ── Step 5: Build output models ───────────────────────────────────────
        brd_module_results = [
            BRDModuleResult(
                module_id   = m['module_id'],
                module_name = m['module_name'],
                score       = round(float(m['score']), 1),
                max_score   = int(m['max_score']),
                flags       = m.get('flags', []),
                bonuses     = m.get('bonuses', []),
                penalties   = m.get('penalties', []),
            )
            for m in all_modules
        ]

        # CategoryScore list for backward-compatible frontend rendering
        categories = [
            CategoryScore(
                category   = m['module_id'],
                label      = m['module_name'],
                score      = int(round(m['score'])),
                max        = m['max_score'],
                reasons    = m.get('flags', []),
                bonuses    = m.get('bonuses', []),
                penalties  = m.get('penalties', []),
                sub_scores = m.get('sub_scores', {}),
            )
            for m in all_modules
        ]

        grade     = _score_to_grade(total_score)
        breakdown = _build_score_breakdown(all_modules)

        # ── Strengths and weaknesses (top items from smart summary) ───────────
        strengths  = smart_summary.top_strengths[:5]
        weaknesses = smart_summary.top_risks[:5]

        # ── Structured suggestions ────────────────────────────────────────────
        structured_suggestions = _build_structured_suggestions(all_modules)

        # ── Flat reason list ──────────────────────────────────────────────────
        all_flags: List[str] = []
        for m in all_modules:
            for f in m.get('flags', [])[:2]:
                all_flags.append(f"[{m['module_name']}] {f}")

        self.logger.info(
            f"[BRDATSScorerAgent] Final: {total_score} | Grade: {grade} | Readiness: {smart_summary.ats_readiness_level}"
        )

        return ATSScore(
            overall_score          = total_score,
            rule_score             = rule_score,
            llm_score              = None,
            llm_available          = bool(ct_data or summary_data),
            grade                  = grade,
            breakdown              = breakdown,
            categories             = categories,
            reasons                = all_flags[:10],
            strengths              = strengths,
            weaknesses             = weaknesses,
            structured_suggestions = structured_suggestions,
            top_suggestions        = [s.issue for s in structured_suggestions[:5]],
            brd_modules            = brd_module_results,
            smart_summary          = smart_summary,
            ats_readiness_level    = smart_summary.ats_readiness_level,
            jd_provided            = jd_provided,
        )
