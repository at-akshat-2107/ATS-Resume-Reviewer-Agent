"""
SP — Section Presence  (4 pts)
================================
SP-01  Core sections all present       : 2.0
         All 3 (skills+exp+education)  : 2.0
         2 of 3                        : 1.0
         1 of 3                        : 0.5

SP-02  No duplicate sections           : 1.0

SP-03  Logical section ordering        : 1.0
"""

import re
from collections import Counter
from typing import Dict, List

MAX = 4


def score_section_presence(parsed: Dict) -> Dict:
    sections   = parsed.get('sections', {})
    experience = parsed.get('experience', [])
    education  = parsed.get('education', [])
    skills     = parsed.get('skills', [])
    raw_text   = parsed.get('raw_text', '')

    score     = 0.0
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    # ── SP-01: Core sections present (2.0) ───────────────────────────────────
    has_skills = bool(skills) or bool(
        re.search(r'\b(skills|technologies|technical skills)\b', raw_text, re.IGNORECASE)
    )
    has_experience = bool(experience) or bool(
        re.search(r'\b(experience|work history|employment)\b', raw_text, re.IGNORECASE)
    )
    has_education = bool(education) or bool(
        re.search(r'\b(education|academic|degree|university|college)\b', raw_text, re.IGNORECASE)
    )

    core_present = sum([has_skills, has_experience, has_education])

    if core_present == 3:
        score += 2.0
        bonuses.append("All core sections present: Skills, Experience, Education")
    elif core_present == 2:
        score += 1.0
        missing = [
            n for n, h in [('Skills', has_skills), ('Experience', has_experience), ('Education', has_education)]
            if not h
        ]
        flags.append(f"SP-01: Missing section — {', '.join(missing)} not detected")
    elif core_present == 1:
        score += 0.5
        missing = [
            n for n, h in [('Skills', has_skills), ('Experience', has_experience), ('Education', has_education)]
            if not h
        ]
        flags.append(f"SP-01: Only 1 of 3 core sections found — missing: {', '.join(missing)}")
    else:
        flags.append("SP-01: No core sections detected — add Skills, Experience, and Education sections")

    # ── SP-02: No duplicate sections (1.0) ───────────────────────────────────
    section_counts: Counter = Counter()
    for line in raw_text.split('\n'):
        stripped = line.strip().lower()
        if 5 < len(stripped) < 50:
            for key in ['experience', 'education', 'skills', 'projects', 'certifications', 'summary']:
                if key in stripped:
                    section_counts[key] += 1

    duplicates = [k for k, v in section_counts.items() if v > 2]
    if not duplicates:
        score += 1.0
        bonuses.append("No duplicate sections detected — clean structure")
    else:
        penalties.append(f"SP-02: Possible duplicate sections: {', '.join(duplicates)} — each section should appear once")

    # ── SP-03: Logical section ordering (1.0) ────────────────────────────────
    section_order_map = {
        'summary': 1, 'skills': 2, 'experience': 3,
        'projects': 4, 'education': 5, 'certifications': 6,
    }
    section_positions = {}
    for i, line in enumerate(raw_text.split('\n')):
        stripped = line.strip().lower()
        for k in section_order_map:
            if k in stripped and 3 < len(stripped) < 40 and k not in section_positions:
                section_positions[k] = i

    order_ok = True
    prev_pos  = -1
    for k in ['summary', 'skills', 'experience', 'education']:
        if k in section_positions:
            if section_positions[k] < prev_pos:
                order_ok = False
                break
            prev_pos = section_positions[k]

    if order_ok:
        score += 1.0
        bonuses.append("Sections appear in logical order")
    else:
        flags.append(
            "SP-03: Section order may be suboptimal — "
            "recommended: Summary → Skills → Experience → Projects → Education → Certifications"
        )

    score = round(max(0.0, min(float(MAX), score)), 1)

    return {
        'module_id':   'SP',
        'module_name': 'Section Presence',
        'category':    'SP',
        'label':       'Section Presence',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores': {
            'core_sections': 2.0 if core_present == 3 else (1.0 if core_present == 2 else (0.5 if core_present == 1 else 0)),
            'no_duplicates': 1.0 if not duplicates else 0,
            'logical_order': 1.0 if order_ok else 0,
        },
    }
