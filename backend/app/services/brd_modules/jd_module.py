"""
JD — ATS / JD Keyword Fit  (20 pts)
======================================
Derived from gap_analysis result.
Returns 0 pts when no JD provided.

JD-01  Overall keyword match rate     : scaled to 20 pts
"""

from typing import Dict, Optional

MAX = 20


def score_jd_fit(gap_analysis: Optional[Dict]) -> Dict:
    if not gap_analysis:
        return {
            'module_id':   'JD',
            'module_name': 'ATS / JD Keyword Fit',
            'category':    'JD',
            'label':       'JD / ATS Fit',
            'score':       0,
            'max':         MAX,
            'max_score':   MAX,
            'flags':       ["No job description provided — submit a JD to unlock keyword alignment (worth 20 pts)"],
            'reasons':     ["No job description provided — submit a JD to unlock keyword alignment (worth 20 pts)"],
            'bonuses':     [],
            'penalties':   [],
            'sub_scores':  {'keyword_match': 0, 'required_coverage': 0, 'tool_match': 0},
            'jd_provided': False,
        }

    keyword_score  = gap_analysis.get('keyword_score', 0)
    match_rate     = gap_analysis.get('match_rate', 0)
    matched_req    = len(gap_analysis.get('matched_required', []))
    total_req      = matched_req + len(gap_analysis.get('missing_required', []))
    matched_tools  = len(gap_analysis.get('matched_tools', []))
    missing_tools  = len(gap_analysis.get('missing_tools', []))

    jd_score = round((keyword_score / 100) * MAX, 1)

    flags:   list = []
    bonuses: list = []

    if keyword_score >= 70:
        bonuses.append(f"Strong keyword alignment ({keyword_score:.0f}%) — resume covers most JD requirements")
    elif keyword_score >= 40:
        flags.append(f"Moderate keyword match ({keyword_score:.0f}%) — add missing JD keywords to improve ATS pass rate")
    else:
        flags.append(f"Low keyword alignment ({keyword_score:.0f}%) — significant JD keyword gaps detected")

    if total_req > 0:
        req_pct = matched_req / total_req
        if req_pct >= 0.7:
            bonuses.append(f"Required skills: {matched_req}/{total_req} matched")
        else:
            flags.append(f"Required skill gaps: only {matched_req}/{total_req} required skills found")

    if missing_tools:
        flags.append("Missing required tools — see Missing Keywords section for details")

    return {
        'module_id':   'JD',
        'module_name': 'ATS / JD Keyword Fit',
        'category':    'JD',
        'label':       'JD / ATS Fit',
        'score':       jd_score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   [],
        'sub_scores': {
            'keyword_match':     round(match_rate, 1),
            'required_coverage': round((matched_req / max(total_req, 1)) * 100, 1),
            'tool_match':        round((matched_tools / max(matched_tools + missing_tools, 1)) * 100, 1),
        },
        'jd_provided': True,
    }
