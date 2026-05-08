"""
WQ — Writing Quality  (7 pts)
================================
WQ-01  No passive voice in bullets    : 2
WQ-02  No first-person pronouns       : 1
WQ-03  No clichés / buzzwords         : 2
WQ-04  No filler phrases              : 1
WQ-05  Bullet sentence length ≤ 25 w  : 1
"""

import re
from typing import Dict, List
from .shared import CLICHE_BUZZWORDS, WEAK_PHRASES, FILLER_PHRASES

MAX = 7

# Passive voice: "was/were/been/is/are + past participle"
_PASSIVE_RE = re.compile(
    r'\b(?:was|were|been|is|are|be|being)\s+\w+ed\b',
    re.IGNORECASE,
)

_FIRST_PERSON_RE = re.compile(r'\b(I|my|me|myself|mine)\b')

_BULLET_RE = re.compile(r'^[\s]*[•\-\*▶▸→➤✓\d+\.\)]\s+(.+)', re.MULTILINE)


def _get_bullets(raw_text: str) -> List[str]:
    return [m.group(1).strip() for m in _BULLET_RE.finditer(raw_text)]


def score_writing_quality(parsed: Dict) -> Dict:
    raw_text = parsed.get('raw_text', '')
    sections = parsed.get('sections', {})
    exp_text = sections.get('experience', '') + ' ' + sections.get('projects', '')

    score     = 0.0
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    bullets = _get_bullets(raw_text)
    total_bullets = max(len(bullets), 1)

    # WQ-01: Passive voice (2)
    passive_bullets = [b for b in bullets if _PASSIVE_RE.search(b)]
    passive_rate    = len(passive_bullets) / total_bullets

    if passive_rate <= 0.05:
        score += 2
        bonuses.append("Active voice used throughout — no passive constructions detected")
    elif passive_rate <= 0.15:
        score += 1.5
        flags.append(
            f"WQ-01: {len(passive_bullets)} bullet(s) use passive voice "
            f"(e.g. 'was responsible for') — rewrite with active verbs"
        )
    elif passive_rate <= 0.30:
        score += 1.0
        flags.append(
            f"WQ-01: {len(passive_bullets)}/{total_bullets} bullets are passive — "
            "replace 'was/were + verb' with a direct action verb (Built, Led, Delivered)"
        )
    else:
        flags.append(
            f"WQ-01: {len(passive_bullets)}/{total_bullets} bullets use passive voice — "
            "high passive rate significantly weakens resume impact"
        )

    # WQ-02: First-person pronouns (1)
    pronouns_found = _FIRST_PERSON_RE.findall(raw_text)
    if not pronouns_found:
        score += 1
        bonuses.append("No first-person pronouns found — professional tone maintained")
    else:
        unique_pronoun_lines = len(set(
            line.strip() for line in raw_text.split('\n')
            if _FIRST_PERSON_RE.search(line)
        ))
        flags.append(
            f"WQ-02: First-person pronouns found ({', '.join(set(pronouns_found[:5]))} — "
            f"in ~{unique_pronoun_lines} line(s)) — remove all 'I', 'my', 'me' from resume text"
        )

    # WQ-03: No clichés / buzzwords (2)
    lower_text = raw_text.lower()
    found_clichés = [cw for cw in CLICHE_BUZZWORDS if cw in lower_text]
    weak_found    = [wp for wp in WEAK_PHRASES if wp in lower_text]
    all_bad       = found_clichés + weak_found

    if len(all_bad) == 0:
        score += 2
        bonuses.append("No clichés or weak phrases detected — strong professional language")
    elif len(all_bad) <= 2:
        score += 1.5
        flags.append(
            f"WQ-03: {len(all_bad)} weak phrase(s) found: "
            f"'{', '.join(all_bad[:3])}' — replace with specific accomplishments"
        )
    elif len(all_bad) <= 4:
        score += 1.0
        flags.append(
            f"WQ-03: Multiple weak phrases detected: '{', '.join(all_bad[:5])}' — "
            "remove buzzwords and describe concrete actions and outcomes instead"
        )
    else:
        flags.append(
            f"WQ-03: Heavy use of clichés ({len(all_bad)} instances) — "
            "phrases like 'team player', 'passionate', 'results-driven' add no value; "
            "describe what you actually did"
        )

    # WQ-04: Filler phrases (1)
    filler_count = sum(
        len(re.findall(pattern, raw_text, re.IGNORECASE))
        for pattern in FILLER_PHRASES
    )
    if filler_count == 0:
        score += 1
        bonuses.append("No filler phrases detected (etc., and more, various tasks)")
    else:
        flags.append(
            f"WQ-04: {filler_count} filler phrase(s) found (e.g. 'etc.', 'and more', 'various') — "
            "be specific; name exactly what tools, tasks, or outputs are referenced"
        )

    # WQ-05: Bullet sentence length (1)
    if bullets:
        avg_words = sum(len(b.split()) for b in bullets) / len(bullets)
        long_bullets = [b for b in bullets if len(b.split()) > 30]
        if avg_words <= 20 and not long_bullets:
            score += 1
            bonuses.append(f"Bullet points are concise (avg {avg_words:.0f} words)")
        elif avg_words <= 25 and len(long_bullets) <= 2:
            score += 0.5
            flags.append(
                f"WQ-05: Average bullet length is {avg_words:.0f} words — aim for ≤20 words per bullet"
            )
        else:
            flags.append(
                f"WQ-05: {len(long_bullets)} bullet(s) exceed 30 words — "
                "split long bullets into two concise lines"
            )
    else:
        score += 0.5  # No bullets to evaluate

    score = round(max(0.0, min(float(MAX), score)), 1)

    return {
        'module_id':   'WQ',
        'module_name': 'Writing Quality',
        'category':    'WQ',
        'label':       'Writing Quality',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores': {
            'passive_voice':    2 if passive_rate <= 0.05 else (1.5 if passive_rate <= 0.15 else (1.0 if passive_rate <= 0.30 else 0)),
            'first_person':     1 if not pronouns_found else 0,
            'buzzwords_clichés':2 if len(all_bad) == 0 else (1.5 if len(all_bad) <= 2 else (1.0 if len(all_bad) <= 4 else 0)),
            'filler_phrases':   1 if filler_count == 0 else 0,
            'sentence_length':  1 if (bullets and (sum(len(b.split()) for b in bullets) / len(bullets)) <= 20) else 0.5,
        },
    }
