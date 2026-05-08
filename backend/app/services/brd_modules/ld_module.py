"""
LD — Resume Length & Density  (3 pts)
=======================================
LD-01  Appropriate overall length     : 1
LD-02  Core section content ratio     : 1
LD-03  Recent role emphasis           : 0.5
LD-04  Low-value sections minimal     : 0.5
"""

from typing import Dict, List
from .shared import estimate_page_count, is_fresher

MAX = 3


def score_length_density(parsed: Dict) -> Dict:
    raw_text   = parsed.get('raw_text', '')
    sections   = parsed.get('sections', {})
    experience = parsed.get('experience', [])
    fresher    = is_fresher(parsed)
    exp_years  = parsed.get('experience_years') or 0

    score     = 0.0
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    page_count = estimate_page_count(raw_text)

    # LD-01: Appropriate length (1)
    if fresher:
        if 0.5 <= page_count <= 1.3:
            score += 1
            bonuses.append(f"Resume length ({page_count:.1f} pages) ideal for a fresher")
        elif page_count < 0.5:
            flags.append(f"LD-01: Resume very short ({page_count:.1f} pages) — add more detail")
        else:
            score += 0.5
            flags.append(f"LD-01: Resume is {page_count:.1f} pages — freshers should aim for 1 page")
    elif exp_years >= 8:
        if 1.5 <= page_count <= 2.5:
            score += 1
            bonuses.append(f"Length ({page_count:.1f} pages) matches senior experience level")
        else:
            score += 0.5
            flags.append(f"LD-01: Length ({page_count:.1f} pages) — senior profiles should be 1.5–2.5 pages")
    else:
        if 1.0 <= page_count <= 2.0:
            score += 1
            bonuses.append(f"Resume length ({page_count:.1f} pages) is appropriate")
        elif page_count < 1.0:
            score += 0.5
            flags.append(f"LD-01: Resume appears short ({page_count:.1f} pages) — add more detail to key sections")
        else:
            score += 0.5
            flags.append(f"LD-01: Resume is {page_count:.1f} pages — aim for 1–2 pages")

    # LD-02: Core section content ratio (1)
    section_chars = {k: len(v.strip()) for k, v in sections.items() if v.strip()}
    total_chars   = max(sum(section_chars.values()), 1)
    core_sections = ['experience', 'projects', 'skills']
    low_val_secs  = ['awards', 'languages', 'hobbies', 'interests', 'declaration', 'personal']

    core_ratio = sum(section_chars.get(s, 0) for s in core_sections) / total_chars
    low_ratio  = sum(section_chars.get(s, 0) for s in low_val_secs) / total_chars

    if core_ratio >= 0.50:
        score += 1
        bonuses.append(f"Core sections dominate content ({core_ratio*100:.0f}%)")
    elif core_ratio >= 0.35:
        score += 0.5
        flags.append(
            f"LD-02: Core sections only {core_ratio*100:.0f}% of content — "
            "increase depth in experience, projects, and skills"
        )
    else:
        flags.append(
            f"LD-02: Core sections underweighted ({core_ratio*100:.0f}%) — "
            "reduce low-value content and expand key sections"
        )

    # LD-03: Recent emphasis (0.5)
    if len(experience) >= 2:
        recent_bullets = len(experience[0].get('bullets', []))
        oldest_bullets = len(experience[-1].get('bullets', []))
        if recent_bullets >= oldest_bullets:
            score += 0.5
            bonuses.append("Most recent role has more detail than older roles")
        elif recent_bullets >= 2:
            flags.append(
                "LD-03: Older experience has more bullets than the most recent role — "
                "prioritise your latest role with 4–6 strong bullets"
            )
        else:
            flags.append("LD-03: Most recent role has very few bullets — expand latest role detail")
    elif len(experience) == 1:
        score += 0.5

    # LD-04: Low-value sections controlled (0.5)
    if low_ratio <= 0.05:
        score += 0.5
        bonuses.append("Low-value sections (hobbies, declaration) minimal — page space used wisely")
    elif low_ratio <= 0.15:
        flags.append(
            f"LD-04: Non-core sections use {low_ratio*100:.0f}% of space — trim hobbies/declaration"
        )
    else:
        penalties.append(
            f"LD-04: Hobbies/declaration consume {low_ratio*100:.0f}% of resume — remove or drastically reduce"
        )

    score = round(max(0.0, min(float(MAX), score)), 1)

    return {
        'module_id':   'LD',
        'module_name': 'Resume Length & Density',
        'category':    'LD',
        'label':       'Length & Density',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores': {
            'appropriate_length':   1 if (0.5 <= page_count <= 2.5) else 0.5,
            'content_distribution': 1 if core_ratio >= 0.50 else (0.5 if core_ratio >= 0.35 else 0),
            'recent_emphasis':      0.5 if (len(experience) < 2 or len(experience[0].get('bullets', [])) >= len(experience[-1].get('bullets', []))) else 0,
            'low_value_control':    0.5 if low_ratio <= 0.05 else 0,
        },
    }
