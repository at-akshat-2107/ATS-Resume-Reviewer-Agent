"""
EC — Education & Certification  (5 pts)
=========================================
EC-01  Degree + institution + year    : 2.5
EC-02  Academic score (freshers)      : 0.5
EC-03  Industry cert relevance        : 1.5
EC-04  Cert name standardisation      : 0.5
"""

import re
from typing import Dict, List
from .shared import CERT_VAGUE, CERT_STRONG, is_fresher, is_technical_role

MAX = 5


def score_education_certification(parsed: Dict) -> Dict:
    education  = parsed.get('education', [])
    raw_text   = parsed.get('raw_text', '')
    sections   = parsed.get('sections', {})
    fresher    = is_fresher(parsed)
    cert_text  = sections.get('certifications', '') or parsed.get('certifications', '')

    score     = 0.0
    edu_ss    = 0.0
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    # EC-01: Education completeness (2.5)
    if not education:
        flags.append("EC-01: Education section missing — required in all resumes")
    else:
        edu_ss = 0
        for edu in education:
            degree      = (edu.get('degree') or '').strip()
            institution = (edu.get('institution') or '').strip()
            year        = (edu.get('year') or '').strip()
            if degree and institution and year:
                edu_ss = 2.5
                bonuses.append(f"Education complete: {degree}, {institution} ({year})")
                break
            elif degree and institution:
                edu_ss = max(edu_ss, 2.0)
                flags.append(f"EC-01: Graduation year missing for {institution}")
            elif institution:
                edu_ss = max(edu_ss, 1.5)
                flags.append(f"EC-01: Degree name missing for {institution}")
            else:
                edu_ss = max(edu_ss, 1.0)
                flags.append("EC-01: Education entry incomplete — add institution, degree, and year")
        score += edu_ss

    # EC-02: Academic score for freshers (0.5)
    if fresher:
        has_cgpa = bool(re.search(
            r'\b(?:CGPA|GPA|percentage|%)\b.{0,30}\b\d[\d\.]+\b', raw_text, re.IGNORECASE
        ))
        if has_cgpa:
            score += 0.5
            bonuses.append("Academic score (CGPA/percentage) included — helps fresher credibility")
        else:
            flags.append("EC-02: Academic score not found — include CGPA/percentage if 7.0+ or 65%+")
    else:
        score += 0.5  # Not required for experienced

    # EC-03: Cert relevance (1)
    is_tech = is_technical_role(raw_text, parsed.get('skills', []))
    if not cert_text.strip():
        if is_tech:
            flags.append("EC-03: No certifications — AWS/Azure/GCP certs significantly boost ATS score")
        score += 0  # no deduction; absence handled by flag only
    else:
        strong_certs = CERT_STRONG.findall(cert_text)
        vague_certs  = CERT_VAGUE.findall(cert_text)

        if len(strong_certs) >= 2:
            score += 1.5
            bonuses.append(f"{len(strong_certs)} industry-recognized certifications — strong credibility signal")
        elif len(strong_certs) >= 1:
            score += 1.25
            bonuses.append(f"Industry cert present: {', '.join(set(strong_certs))}")
        elif cert_text.strip():
            score += 0.5
            flags.append(
                "EC-03: Certifications appear generic — prioritise industry-recognized certs "
                "(AWS, Google, Microsoft, PMP, Scrum)"
            )

        # EC-04: Cert name quality (0.5)
        if vague_certs and not strong_certs:
            flags.append(
                f"EC-04: Cert names are vague ({', '.join(set(vague_certs[:3]))}) — "
                "use the full official certification name"
            )
        else:
            score += 0.5
            if cert_text.strip():
                bonuses.append("Certification names are well-formatted and specific")

    # Give EC-04 score if no certs (not penalising absence twice)
    if not cert_text.strip():
        score += 0.5

    score = round(max(0.0, min(float(MAX), score)), 1)

    return {
        'module_id':   'EC',
        'module_name': 'Education & Certification',
        'category':    'EC',
        'label':       'Education & Certification',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores': {
            'education_completeness': min(2.5, edu_ss) if education else 0,
            'academic_score':         0.5 if (fresher and bool(re.search(r'\bCGPA|GPA|%\b', raw_text))) else (0.5 if not fresher else 0),
            'cert_relevance':         min(1.5, len(CERT_STRONG.findall(cert_text)) * 0.75),
            'cert_names':             0.5 if not CERT_VAGUE.findall(cert_text) else 0,
        },
    }
