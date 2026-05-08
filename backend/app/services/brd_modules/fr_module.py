"""
FR — Formatting & Readability  (5 pts)
========================================
FR-01  No decorative font artifacts   : 1.0
FR-02  Consistent section headings    : 1.0
FR-03  Consistent bullet style        : 1.0
FR-04  Consistent date formatting     : 1.0
FR-05  ATS-friendly visuals           : 1.0
"""

import re
from typing import Dict, List
from .shared import get_date_format_types, is_fresher, EMOJI_RE, DECORATIVE_CHARS_RE, RATING_BAR_RE

MAX = 5


def score_formatting_readability(parsed: Dict) -> Dict:
    raw_text = parsed.get('raw_text', '')
    fresher  = is_fresher(parsed)

    score     = 0.0
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    # FR-01: No decorative artifacts (1.0)
    decorative_count = len(DECORATIVE_CHARS_RE.findall(raw_text))
    if decorative_count == 0:
        score += 1.0
        bonuses.append("No decorative font artifacts detected — clean ATS-safe text")
    elif decorative_count <= 5:
        score += 0.5
        flags.append("FR-01: A few decorative symbols found — use standard characters only")
    else:
        flags.append(
            f"FR-01: {decorative_count} decorative characters detected — "
            "use standard professional fonts (Calibri, Arial, Times New Roman)"
        )

    # FR-02: Consistent section headings (1.0)
    all_caps_headings = re.findall(r'^[A-Z]{4,}(?:\s+[A-Z]+)*$', raw_text, re.MULTILINE)
    standard_headings = re.findall(
        r'^(?:Summary|Profile|Objective|Skills|Technical\s+Skills|Experience|Work\s+Experience|'
        r'Education|Projects|Certifications?|Awards?|Languages?|Achievements?)\s*$',
        raw_text, re.IGNORECASE | re.MULTILINE,
    )
    total_headings = len(set(all_caps_headings) | set(h.strip() for h in standard_headings))
    if total_headings >= 4 or len(standard_headings) >= 3:
        score += 1.0
        bonuses.append(f"{len(standard_headings)} clear section headings detected")
    elif total_headings >= 2 or len(standard_headings) >= 1:
        score += 0.5
        flags.append("FR-02: Fewer section headings than expected — ensure each section has a clear standalone heading")
    else:
        flags.append("FR-02: Section headings not clearly found — ATS may fail to parse sections correctly")

    # FR-03: Consistent bullet formatting (1)
    bullet_types = set()
    for m in re.finditer(r'^[\s]*(•|\-|\*|▶|▸|→|➤|✓|\d+[\.\)])\s', raw_text, re.MULTILINE):
        token = m.group(1)
        bullet_types.add('numbered' if token[0].isdigit() else token)

    if len(bullet_types) <= 2:
        score += 1
        bonuses.append(
            f"Bullet formatting consistent ({', '.join(str(b) for b in bullet_types) or 'no bullets'})"
        )
    elif len(bullet_types) <= 3:
        score += 0.5
        flags.append(f"FR-03: {len(bullet_types)} bullet styles detected — standardise to one type")
    else:
        flags.append(f"FR-03: Mixed bullet formatting ({len(bullet_types)} styles) — ATS may misparse content")

    # FR-04: Consistent date formatting (1)
    date_formats = get_date_format_types(raw_text)
    if len(date_formats) <= 1:
        score += 1
        bonuses.append(
            f"Date formatting consistent — {date_formats[0] if date_formats else 'no dates detected'}"
        )
    elif len(date_formats) == 2:
        score += 0.5
        flags.append(
            f"FR-04: Mixed date formats ({', '.join(date_formats)}) — "
            "pick one style and apply throughout (e.g. 'Jan 2023 – Mar 2025')"
        )
    else:
        penalties.append(
            f"FR-04: {len(date_formats)} different date formats used — inconsistency hurts ATS parsing"
        )

    # FR-05: ATS-friendly visuals (1)
    has_emoji   = bool(EMOJI_RE.search(raw_text))
    rating_bars = len(RATING_BAR_RE.findall(raw_text))
    if has_emoji:
        penalties.append("FR-05: Emoji characters detected — remove all emojis for ATS compatibility")
    elif rating_bars >= 2:
        penalties.append(
            "FR-05: Graphical rating bars (■■■□□) detected — ATS cannot parse these; use text instead"
        )
    else:
        score += 1
        bonuses.append("No emoji or graphical rating bars detected — ATS-friendly")

    score = round(max(0.0, min(float(MAX), score)), 1)

    return {
        'module_id':   'FR',
        'module_name': 'Formatting & Readability',
        'category':    'FR',
        'label':       'Formatting & Readability',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores': {
            'font_style':         1.0 if decorative_count == 0 else (0.5 if decorative_count <= 5 else 0),
            'section_headings':   1.0 if len(standard_headings) >= 3 else (0.5 if standard_headings else 0),
            'bullet_consistency': 1 if len(bullet_types) <= 2 else (0.5 if len(bullet_types) <= 3 else 0),
            'date_consistency':   1 if len(date_formats) <= 1 else (0.5 if len(date_formats) == 2 else 0),
            'ats_visuals':        1 if (not has_emoji and rating_bars < 2) else 0,
        },
    }
