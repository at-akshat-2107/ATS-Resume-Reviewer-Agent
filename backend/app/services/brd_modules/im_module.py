"""
IM — Impact & Metrics  (10 pts)
=================================
IM-01  Quantification rate (bullets w/ numbers) : 3
IM-02  Scale indicators                          : 2.5
IM-03  Result-framed bullets                     : 2.5
IM-04  Achievement density                       : 2
"""

import re
from typing import Dict, List
from .shared import METRIC_RE, SCALE_RE, RESULT_OUTCOME_RE, ACHIEVEMENT_WORDS

MAX = 10

_BULLET_RE  = re.compile(r'^[\s]*[•\-\*▶▸→➤✓\d+\.\)]\s+(.+)', re.MULTILINE)
_NUMBER_RE  = re.compile(r'\b\d+\b')


def score_impact_metrics(parsed: Dict) -> Dict:
    raw_text = parsed.get('raw_text', '')
    sections = parsed.get('sections', {})
    exp_text = sections.get('experience', '')
    proj_text = sections.get('projects', '') or parsed.get('projects', '')
    work_area = exp_text + ' ' + proj_text

    score     = 0.0
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    bullets = [m.group(1).strip() for m in _BULLET_RE.finditer(work_area)]
    total_bullets = max(len(bullets), 1)

    # IM-01: Quantification rate (3)
    quantified_bullets = [b for b in bullets if METRIC_RE.search(b) or _NUMBER_RE.search(b)]
    quant_rate         = len(quantified_bullets) / total_bullets

    if quant_rate >= 0.40:
        score += 3
        bonuses.append(f"Strong quantification — {len(quantified_bullets)}/{total_bullets} bullets ({quant_rate*100:.0f}%) contain numbers")
    elif quant_rate >= 0.25:
        score += 2.0
        flags.append(
            f"IM-01: {len(quantified_bullets)}/{total_bullets} bullets quantified — "
            "aim for 40%+ bullets with numbers (%, $, user counts, time saved)"
        )
    elif quant_rate >= 0.10:
        score += 1.0
        flags.append(
            f"IM-01: Only {len(quantified_bullets)}/{total_bullets} bullets have numbers — "
            "add metrics: 'Reduced load time by 40%', 'Served 5,000 users', 'Cut costs by $20K'"
        )
    else:
        flags.append(
            f"IM-01: Almost no quantification in {total_bullets} bullets — "
            "every experience bullet should contain at least one number or metric"
        )

    # IM-02: Scale indicators (2.5)
    scale_matches = SCALE_RE.findall(work_area)
    unique_scales = list(set(s.strip().lower() for s in scale_matches))

    if len(unique_scales) >= 3:
        score += 2.5
        bonuses.append(f"Strong scale signals — {len(unique_scales)} scale indicators detected")
    elif len(unique_scales) >= 1:
        score += 1.25
        flags.append(
            f"IM-02: Limited scale indicators ({len(unique_scales)}) — "
            "add context: team size, user count, revenue impact, data volume, request load"
        )
    else:
        flags.append(
            "IM-02: No scale indicators found — add business impact context: "
            "'team of 5', '10,000 users', '$1M revenue', '500K daily requests'"
        )

    # IM-03: Result-framed bullets (2.5)
    result_bullets = [
        b for b in bullets
        if RESULT_OUTCOME_RE.search(b) or re.search(
            r'\b(?:reduced|increased|improved|saved|generated|boosted|grew|achieved|delivered|'
            r'exceeded|cut|eliminated|doubled|tripled)\b.{0,40}\d',
            b, re.IGNORECASE,
        )
    ]
    result_rate = len(result_bullets) / total_bullets

    if result_rate >= 0.35:
        score += 2.5
        bonuses.append(f"{len(result_bullets)} bullets frame actions as outcomes — excellent impact framing")
    elif result_rate >= 0.20:
        score += 1.5
        flags.append(
            f"IM-03: {len(result_bullets)}/{total_bullets} bullets show outcomes — "
            "improve more bullets: 'Optimized query → reduced response time by 60%'"
        )
    elif result_rate >= 0.08:
        score += 0.5
        flags.append(
            "IM-03: Most bullets describe tasks, not results — "
            "reframe: 'Built X' → 'Built X, resulting in Y%/Z users/N seconds improvement'"
        )
    else:
        flags.append(
            "IM-03: Almost no outcome-framed bullets found — "
            "every bullet should ideally end with: what changed, by how much, for whom"
        )

    # IM-04: Achievement density (2)
    ach_matches = ACHIEVEMENT_WORDS.findall(work_area)
    if len(ach_matches) >= 3:
        score += 2
        bonuses.append(f"Achievement signals present — {len(ach_matches)} achievement keywords detected")
    elif len(ach_matches) >= 1:
        score += 1
        bonuses.append(f"Some achievement signals detected ({len(ach_matches)})")
        flags.append(
            "IM-04: Add more achievement signals — "
            "mention promotions, awards, team leadership, or top-performer recognition"
        )
    else:
        flags.append(
            "IM-04: No achievement signals found — include promotions, awards, or recognition. "
            "Even 'Led a team of 3' or 'Promoted to Senior in 18 months' adds strong credibility"
        )

    score = round(max(0.0, min(float(MAX), score)), 1)

    return {
        'module_id':   'IM',
        'module_name': 'Impact & Metrics',
        'category':    'IM',
        'label':       'Impact & Metrics',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores': {
            'quantification_rate': 3 if quant_rate >= 0.40 else (2.0 if quant_rate >= 0.25 else (1.0 if quant_rate >= 0.10 else 0)),
            'scale_indicators':    2.5 if len(unique_scales) >= 3 else (1.25 if unique_scales else 0),
            'result_framing':      2.5 if result_rate >= 0.35 else (1.5 if result_rate >= 0.20 else (0.5 if result_rate >= 0.08 else 0)),
            'achievement_density': 2 if len(ach_matches) >= 3 else (1 if ach_matches else 0),
        },
    }
