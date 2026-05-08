"""
AP — ATS Parsing Safety  (5 pts)
===================================
Starts at 5, deducts for each parsing hazard found.

AP-01  No table structures            : 2
AP-02  No multi-column layout         : 1
AP-03  No non-ASCII bullet characters : 1
AP-04  Contact info not header-only   : 1
"""

import re
from typing import Dict, List
from .shared import TABLE_PIPE_RE, TAB_ALIGN_RE, SPECIAL_BULLET_RE

MAX = 5

_HEADER_CONTACT_RE = re.compile(
    r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}'
    r'|\+?\d[\d\s\-\(\)\.]{6,14}\d'
    r'|linkedin\.com/in/\S+',
    re.IGNORECASE,
)

# Multi-column heuristic: multiple segments of text separated by 4+ spaces on same line
_MULTI_COL_RE = re.compile(r'.{10,}\s{4,}.{10,}')


def score_ats_parsing_safety(parsed: Dict) -> Dict:
    raw_text = parsed.get('raw_text', '')
    lines    = raw_text.split('\n')

    score     = float(MAX)
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    # AP-01: Table structures (−2)
    pipe_tables  = TABLE_PIPE_RE.findall(raw_text)
    tab_tables   = TAB_ALIGN_RE.findall(raw_text)
    table_count  = len(pipe_tables) + len(tab_tables)

    if table_count == 0:
        bonuses.append("No table structures detected — safe for ATS parsing")
    elif table_count <= 2:
        score -= 1
        flags.append(
            f"AP-01: {table_count} possible table structure(s) detected — "
            "ATS often fails to parse tables; convert to plain text bullet lists"
        )
    else:
        score -= 2
        penalties.append(
            f"AP-01: {table_count} table-like structures detected — "
            "tables are a major ATS parsing hazard; replace all with single-column text"
        )

    # AP-02: Multi-column layout (−1)
    multi_col_lines = [l for l in lines if _MULTI_COL_RE.match(l.rstrip())]
    if len(multi_col_lines) >= 5:
        score -= 1
        penalties.append(
            f"AP-02: {len(multi_col_lines)} lines suggest multi-column layout — "
            "ATS reads left-to-right sequentially; multi-column text causes word-order corruption"
        )
    else:
        bonuses.append("No multi-column layout detected — single-column format confirmed")

    # AP-03: Non-standard bullet characters (−1)
    special_bullets = SPECIAL_BULLET_RE.findall(raw_text)
    if special_bullets:
        score -= 1
        flags.append(
            f"AP-03: {len(special_bullets)} non-standard bullet character(s) detected (★ ♦ ❖ etc.) — "
            "use standard bullets: • - or * only"
        )
    else:
        bonuses.append("Bullet characters are ATS-standard (•, -, *)")

    # AP-04: Contact info visible in body (not only in header/footer) (−1)
    first_5_lines = '\n'.join(lines[:5])
    rest_of_doc   = '\n'.join(lines[5:])

    contact_in_header = bool(_HEADER_CONTACT_RE.search(first_5_lines))
    contact_in_body   = bool(_HEADER_CONTACT_RE.search(rest_of_doc))

    if contact_in_header and contact_in_body:
        bonuses.append("Contact information present in document body — ATS can safely extract it")
    elif contact_in_header and not contact_in_body:
        score -= 1
        flags.append(
            "AP-04: Contact info appears only in the document header/top — "
            "some ATS systems skip header content; ensure email/phone appear in the body text"
        )
    elif contact_in_body:
        bonuses.append("Contact information found in document body")

    score = round(max(0.0, min(float(MAX), score)), 1)

    return {
        'module_id':   'AP',
        'module_name': 'ATS Parsing Safety',
        'category':    'AP',
        'label':       'ATS Parsing Safety',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores': {
            'table_detection':          2 if table_count == 0 else (1 if table_count <= 2 else 0),
            'multi_column_layout':      1 if len(multi_col_lines) < 5 else 0,
            'special_character_bullets':1 if not special_bullets else 0,
            'header_footer_risk':       1 if (contact_in_body) else 0,
        },
    }
