"""
CS — Career Signals  (3 pts)
==============================
CS-01  No unexplained employment gaps > 6 months  : 1.5
CS-02  No job hopping (2+ roles < 12 months)      : 1
CS-03  Career progression (upward trajectory)     : 0.5
"""

import re
from typing import Dict, List, Tuple
from .shared import SENIORITY_SENIOR, SENIORITY_JUNIOR, parse_experience_dates

MAX = 3

_SENIORITY_LEVEL = {
    'intern': 0, 'trainee': 0, 'fresher': 0,
    'junior': 1, 'jr': 1, 'associate': 1, 'assistant': 1, 'graduate': 1,
    'mid': 2, 'developer': 2, 'engineer': 2, 'analyst': 2,
    'senior': 3, 'sr': 3, 'lead': 3,
    'principal': 4, 'staff': 4, 'architect': 4,
    'manager': 5, 'director': 5, 'head': 5, 'vp': 6, 'chief': 7,
}


def _get_title_level(title: str) -> int:
    lower = title.lower()
    best = 2  # default: mid-level
    for kw, lvl in _SENIORITY_LEVEL.items():
        if kw in lower:
            best = max(best, lvl)
    return best


def score_career_signals(parsed: Dict) -> Dict:
    experience = parsed.get('experience', [])

    score     = 0.0
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    if not experience:
        # No experience: freshers shouldn't be penalised
        return {
            'module_id':   'CS',
            'module_name': 'Career Signals',
            'category':    'CS',
            'label':       'Career Signals',
            'score':       round(MAX * 0.7, 1),
            'max':         MAX,
            'max_score':   MAX,
            'flags':       [],
            'reasons':     [],
            'bonuses':     ['No experience entries — career signal checks not applicable'],
            'penalties':   [],
            'sub_scores':  {'employment_gap': 1.5, 'job_hopping': 1, 'career_progression': 0},
        }

    periods = parse_experience_dates(experience)

    # CS-01: Employment gaps > 6 months (1.5)
    gaps_found: List[Tuple[int, int]] = []
    if len(periods) >= 2:
        sorted_periods = sorted(periods, reverse=True)  # most recent first
        for i in range(len(sorted_periods) - 1):
            _end_curr   = sorted_periods[i][1]
            _start_next = sorted_periods[i + 1][0]  # older role start
            if _end_curr == 999912:  # present
                continue
            # Convert YYYYMM to approximate months since 2000
            end_m   = (_end_curr // 100 - 2000) * 12 + (_end_curr % 100)
            start_m = (_start_next // 100 - 2000) * 12 + (_start_next % 100)
            # gap = start of older role's end - start of newer role
            # Actually gap is between end of older and start of newer
            prev_end = sorted_periods[i + 1][1]
            if prev_end == 999912:
                continue
            prev_end_m = (prev_end // 100 - 2000) * 12 + (prev_end % 100)
            curr_start_m = (sorted_periods[i][0] // 100 - 2000) * 12 + (sorted_periods[i][0] % 100)
            gap_months = curr_start_m - prev_end_m
            if gap_months > 6:
                gaps_found.append((prev_end, sorted_periods[i][0]))

    if not gaps_found:
        score += 1.5
        bonuses.append("No significant employment gaps detected")
    elif len(gaps_found) == 1:
        score += 0.75
        flags.append(
            "CS-01: 1 employment gap > 6 months detected — "
            "consider adding a brief note (freelance, upskilling, personal leave) to explain the gap"
        )
    else:
        flags.append(
            f"CS-01: {len(gaps_found)} employment gaps > 6 months detected — "
            "address gaps with freelance, certifications, or a brief contextual note"
        )

    # CS-02: Job hopping detection (1)
    short_stints = 0
    recent_cutoff_year = 2021  # only look at last ~4 years

    for period in periods:
        start, end = period
        start_year = start // 100
        if start_year < recent_cutoff_year:
            continue
        if end == 999912:  # still present
            continue
        end_m   = (end // 100 - 2000) * 12 + (end % 100)
        start_m = (start // 100 - 2000) * 12 + (start % 100)
        tenure_months = end_m - start_m
        if 0 < tenure_months < 12:
            short_stints += 1

    if short_stints <= 1:
        score += 1
        if short_stints == 0:
            bonuses.append("Stable tenure across all recent roles — no job hopping detected")
        else:
            bonuses.append("One short tenure found — generally acceptable")
    else:
        score += 0.25
        flags.append(
            f"CS-02: {short_stints} roles with tenure < 12 months in the last 4 years — "
            "high job-hopping rate may concern ATS filters and recruiters"
        )

    # CS-03: Career progression (0.5)
    titles = [exp.get('title', '') for exp in experience if exp.get('title')]
    if len(titles) >= 2:
        levels = [_get_title_level(t) for t in titles]
        # Most recent should be highest level (experience list is newest-first typically)
        if levels[0] >= levels[-1]:
            score += 0.5
            bonuses.append("Career progression appears upward — titles advance over time")
        else:
            flags.append(
                "CS-03: Title progression appears flat or downward — "
                "ensure your most recent role reflects the highest seniority level"
            )
    else:
        score += 0.5  # Single role or no titles extracted — not penalised

    score = round(max(0.0, min(float(MAX), score)), 1)

    return {
        'module_id':   'CS',
        'module_name': 'Career Signals',
        'category':    'CS',
        'label':       'Career Signals',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores': {
            'employment_gap':     1.5 if not gaps_found else (0.75 if len(gaps_found) == 1 else 0),
            'job_hopping':        1 if short_stints <= 1 else 0.25,
            'career_progression': 0.5 if (len(titles) < 2 or (len(titles) >= 2 and _get_title_level(titles[0]) >= _get_title_level(titles[-1]))) else 0,
        },
    }
