"""
CT — Consistency & Truthfulness  (7 pts)
==========================================
CT-01  Title aligns with body content    : 1.0
CT-02  Claimed skills backed by evidence : 2.0
CT-03  Date logic consistent             : 1.0
CT-04  Current role matches latest entry : 1.0
CT-05  Seniority claim is realistic      : 1.5
CT-06  No keyword stuffing               : 0.5
"""

import re
from typing import Dict, List, Optional
from .shared import (
    SENIORITY_SENIOR, SENIORITY_JUNIOR,
    detect_keyword_stuffing, skills_in_evidence,
    detect_current_role_mismatch, detect_date_issues,
)

MAX = 7


def score_consistency_truthfulness(parsed: Dict, llm_flags: Optional[List[str]] = None) -> Dict:
    raw_text   = parsed.get('raw_text', '')
    skills     = parsed.get('skills', [])
    experience = parsed.get('experience', [])
    sections   = parsed.get('sections', {})
    exp_text   = sections.get('experience', '')
    proj_text  = sections.get('projects', '') or parsed.get('projects', '')
    llm_flags  = llm_flags or []

    score     = 0.0
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    summary = sections.get('summary', '').lower()
    header  = (parsed.get('contact_info', {}).get('name') or '') + ' ' + summary

    senior_in_header = bool(SENIORITY_SENIOR.search(header[:300]))

    # CT-01: Title alignment (1.0)
    if senior_in_header:
        has_depth = (
            len(experience) >= 3
            or (parsed.get('experience_years') or 0) >= 4
            or len(re.findall(r'\b(led|managed|architected|directed|principal|senior)\b', exp_text, re.IGNORECASE)) >= 3
        )
        if has_depth:
            score += 1.0
            bonuses.append("Senior-level claim supported by experience depth")
        else:
            flags.append(
                "CT-01: Resume claims senior title but body shows limited depth — "
                "ensure experience, leadership, and scope back up the seniority claim"
            )
    else:
        score += 1.0
        bonuses.append("Resume title and content appear aligned")

    # CT-02: Skills evidenced (2.0)
    coverage = 0.0
    if skills:
        matched, total = skills_in_evidence(skills, exp_text, proj_text)
        coverage = matched / max(total, 1)
        if coverage >= 0.6:
            score += 2.0
            bonuses.append(f"{matched}/{total} listed skills appear in experience/projects — strong evidence")
        elif coverage >= 0.35:
            score += 1.25
            flags.append(
                f"CT-02: Only {matched}/{total} listed skills appear in experience/projects — "
                "ensure every skill is backed by real usage"
            )
        elif coverage >= 0.15:
            score += 0.5
            flags.append(
                f"CT-02: Most listed skills ({total - matched}/{total}) have no evidence in resume body"
            )
        else:
            penalties.append(
                f"CT-02: Very few listed skills ({matched}/{total}) are evidenced — "
                "ATS and recruiters can detect unsupported skill claims"
            )
    else:
        score += 1

    # CT-03: Date consistency (1)
    date_issues = detect_date_issues(parsed)
    if not date_issues:
        score += 1
        bonuses.append("Dates appear consistent and logical")
    elif len(date_issues) == 1:
        score += 0.5
        flags.append(f"CT-03: Date issue — {date_issues[0]}")
    else:
        penalties.append(f"CT-03: Multiple date issues: {'; '.join(date_issues)}")

    # CT-04: Current role match (1)
    mismatch = detect_current_role_mismatch(parsed)
    if not mismatch:
        score += 1
        if experience:
            bonuses.append("Current role claim matches latest experience entry")
    else:
        flags.append(
            "CT-04: Summary says 'currently' but the latest experience entry has no 'Present' date — "
            "update end date to 'Present' or remove the current claim"
        )

    # CT-05: Seniority realism (1.5)
    if not senior_in_header:
        score += 1.5
        bonuses.append("Seniority level appears realistic")
    elif senior_in_header and score > 4:
        score += 1.5
        bonuses.append("Senior claim appears justified by resume evidence")

    # Add LLM flags
    for lf in llm_flags:
        flags.append(f"[AI] {lf}")

    # CT-06: No keyword stuffing (0.5)
    stuffed = detect_keyword_stuffing(raw_text, skills)
    if not stuffed:
        score += 0.5
        bonuses.append("No keyword stuffing detected — keyword usage appears natural")
    else:
        penalties.append(
            f"CT-06: Keyword stuffing — '{', '.join(stuffed[:3])}' appear excessively repeated. "
            "Use keywords contextually, not repeatedly."
        )

    score = round(max(0.0, min(float(MAX), score)), 1)

    return {
        'module_id':   'CT',
        'module_name': 'Consistency & Truthfulness',
        'category':    'CT',
        'label':       'Consistency & Truthfulness',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores': {
            'title_alignment':    1.0 if (not senior_in_header or score > 3) else 0,
            'skills_evidenced':   round(min(2.0, coverage * 2.0), 1) if skills else 1,
            'date_consistency':   1 if not date_issues else (0.5 if len(date_issues) == 1 else 0),
            'current_role_match': 1 if not mismatch else 0,
            'seniority_realistic':1.5 if not senior_in_header else (1.5 if score > 3 else 0),
            'no_keyword_stuffing':0.5 if not stuffed else 0,
        },
    }
