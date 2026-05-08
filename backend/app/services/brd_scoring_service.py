"""
BRD ATS Scoring Service — 14-Module Rule Engine
================================================
Orchestrates all BRD modules and produces the final 0–100 score.

Module weights (83 pts rule-based):
  MC  Personal Details                 :  7 pts
  SS  Summary Section                  :  7 pts
  SK  Skills Section                   : 10 pts
  SP  Section Presence                 :  4 pts
  FR  Formatting & Readability         :  5 pts
  LD  Length & Density                 :  3 pts
  PV  Project Validation               :  7 pts
  EC  Education & Certification        :  5 pts
  CT  Consistency & Truthfulness       :  7 pts
  WQ  Writing Quality                  :  7 pts
  IM  Impact & Metrics                 : 10 pts
  AP  ATS Parsing Safety               :  5 pts
  CS  Career Signals                   :  3 pts
  TD  Technical Depth                  :  3 pts
  ──────────────────────────────────────────────
  Rule-based sub-total                 : 83 pts

  JD  ATS / JD Keyword Fit (optional)  : 20 pts
  ──────────────────────────────────────────────
  Total (with JD)                      : 100 pts
  Total (without JD → scaled ×100/83)  : 100 pts

Score formula:
  Without JD:  final = (rule_83 / 83) × 100
  With JD:     final = rule_83 + jd_17   (naturally ≤ 100)
"""

from typing import Any, Dict, List, Optional

from .brd_modules import (
    score_identity_contact,
    score_summary_section,
    score_skills_section,
    score_section_presence,
    score_formatting_readability,
    score_length_density,
    score_project_validation,
    score_education_certification,
    score_consistency_truthfulness,
    score_jd_fit,
    score_writing_quality,
    score_impact_metrics,
    score_ats_parsing_safety,
    score_career_signals,
    score_technical_depth,
)

# Rule-based total (without JD)
RULE_MAX = 83
JD_MAX   = 20


def run_brd_scoring(
    parsed: Dict,
    gap_analysis: Optional[Dict] = None,
    ct_llm_flags: Optional[List[str]] = None,
) -> Dict:
    """
    Run all 14 BRD modules and return an aggregated result dict.

    Args:
        parsed:       Structured resume dict from ParserAgent
        gap_analysis: Optional keyword gap dict from GapAnalysisAgent
        ct_llm_flags: Optional list of LLM-detected consistency issues

    Returns dict with keys:
        rule_modules   List[Dict]  — 14 rule-module results
        jd_module      Dict        — JD fit module result
        all_modules    List[Dict]  — all 15 module results
        rule_score     float       — sum of 14 rule modules (0–83)
        jd_score       float       — JD module score (0–20)
        total_score    float       — final 0–100 score
        jd_provided    bool
    """

    # ── Run all 14 rule-based modules ─────────────────────────────────────────
    mc = score_identity_contact(parsed)
    ss = score_summary_section(parsed)
    sk = score_skills_section(parsed)
    sp = score_section_presence(parsed)
    fr = score_formatting_readability(parsed)
    ld = score_length_density(parsed)
    pv = score_project_validation(parsed)
    ec = score_education_certification(parsed)
    ct = score_consistency_truthfulness(parsed, llm_flags=ct_llm_flags)
    wq = score_writing_quality(parsed)
    im = score_impact_metrics(parsed)
    ap = score_ats_parsing_safety(parsed)
    cs = score_career_signals(parsed)
    td = score_technical_depth(parsed)

    # ── Optional JD module ────────────────────────────────────────────────────
    jd = score_jd_fit(gap_analysis)

    rule_modules: List[Dict] = [mc, ss, sk, sp, fr, ld, pv, ec, ct, wq, im, ap, cs, td]
    rule_score   = round(sum(m['score'] for m in rule_modules), 1)
    jd_score     = jd['score']
    jd_provided  = jd.get('jd_provided', False)

    # ── Final score formula ───────────────────────────────────────────────────
    if jd_provided:
        total_score = round(rule_score + jd_score, 1)
    else:
        total_score = round((rule_score / RULE_MAX) * 100, 1)

    total_score = max(0.0, min(100.0, total_score))

    return {
        'rule_modules':  rule_modules,
        'jd_module':     jd,
        'all_modules':   rule_modules + [jd],
        'rule_score':    rule_score,
        'jd_score':      jd_score,
        'total_score':   total_score,
        'jd_provided':   jd_provided,
    }


# ── Convenience re-exports (backward compatibility) ───────────────────────────
# Callers that import individual functions directly from this module still work.

__all__ = [
    'run_brd_scoring',
    'score_identity_contact',
    'score_summary_section',
    'score_skills_section',
    'score_section_presence',
    'score_formatting_readability',
    'score_length_density',
    'score_project_validation',
    'score_education_certification',
    'score_consistency_truthfulness',
    'score_jd_fit',
    'score_writing_quality',
    'score_impact_metrics',
    'score_ats_parsing_safety',
    'score_career_signals',
    'score_technical_depth',
]
