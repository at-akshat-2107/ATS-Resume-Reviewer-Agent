"""
TD — Technical Depth  (3 pts)
================================
TD-01  Technology category coverage   : 0.5
TD-02  Version / specificity mentions  : 0.5
TD-03  Modern stack presence           : 1.5
TD-04  Skill-to-evidence depth         : 0.5
"""

import re
from typing import Dict, List
from .shared import TECH_CATEGORIES, MODERN_TECH, VERSION_RE, is_technical_role, skills_in_evidence

MAX = 3


def score_technical_depth(parsed: Dict) -> Dict:
    raw_text  = parsed.get('raw_text', '')
    skills    = parsed.get('skills', [])
    sections  = parsed.get('sections', {})
    exp_text  = sections.get('experience', '')
    proj_text = sections.get('projects', '') or parsed.get('projects', '')
    is_tech   = is_technical_role(raw_text, skills)

    score     = 0.0
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    # If not a tech role, give full score (module not applicable)
    if not is_tech:
        return {
            'module_id':   'TD',
            'module_name': 'Technical Depth',
            'category':    'TD',
            'label':       'Technical Depth',
            'score':       float(MAX),
            'max':         MAX,
            'max_score':   MAX,
            'flags':       [],
            'reasons':     [],
            'bonuses':     ['Not a technical role — Technical Depth module not applicable; full score awarded'],
            'penalties':   [],
            'sub_scores':  {k: 0 for k in ['tech_categorization', 'version_specificity', 'stack_recency', 'depth_evidence']},
        }

    lower_skills = ' '.join(skills).lower()
    lower_resume = raw_text.lower()

    # TD-01: Technology category coverage (0.5)
    categories_present = []
    for cat, keywords in TECH_CATEGORIES.items():
        if any(kw in lower_skills or kw in lower_resume for kw in keywords):
            categories_present.append(cat)

    if len(categories_present) >= 4:
        score += 0.5
        bonuses.append(f"Tech categories covered: {', '.join(categories_present)} — broad technical foundation")
    elif len(categories_present) >= 2:
        score += 0.25
        missing_cats = [c for c in TECH_CATEGORIES if c not in categories_present]
        flags.append(
            f"TD-01: Only {len(categories_present)} tech categories present "
            f"({', '.join(categories_present)}) — consider adding {', '.join(missing_cats[:2])}"
        )
    else:
        flags.append(
            "TD-01: Very limited tech category coverage — "
            "list tools across: languages, frameworks, databases, cloud, and DevOps"
        )

    # TD-02: Version / specificity mentions (0.5)
    version_matches = VERSION_RE.findall(raw_text)
    if len(version_matches) >= 2:
        score += 0.5
        bonuses.append(f"Specific tech versions mentioned ({', '.join(version_matches[:3])}) — demonstrates recency awareness")
    elif len(version_matches) == 1:
        score += 0.25
        flags.append(
            f"TD-02: Only 1 version-specific mention — "
            "add versions where relevant: 'Python 3.11', 'React 18', 'Node 20'"
        )
    else:
        flags.append(
            "TD-02: No technology version mentions — "
            "specifying versions (Python 3.x, React 18, Java 17) signals up-to-date knowledge"
        )

    # TD-03: Modern stack presence (1.5)
    modern_found = [t for t in MODERN_TECH if t in lower_resume or t in lower_skills]
    if len(modern_found) >= 4:
        score += 1.5
        bonuses.append(f"Strong modern stack — {len(modern_found)} modern technologies: {', '.join(modern_found[:5])}")
    elif len(modern_found) >= 2:
        score += 0.75
        flags.append(
            f"TD-03: {len(modern_found)} modern technologies detected — "
            "strengthen profile with current tools: Docker, TypeScript, CI/CD, Redis, Kafka, etc."
        )
    else:
        flags.append(
            "TD-03: Few modern technologies detected — "
            "ATS and recruiters look for current stack; add Docker, TypeScript, "
            "cloud services, or current frameworks relevant to your target role"
        )

    # TD-04: Skills backed by experience/projects (0.5)
    if skills:
        matched, total = skills_in_evidence(skills, exp_text, proj_text)
        depth_rate = matched / max(total, 1)
        if depth_rate >= 0.5:
            score += 0.5
            bonuses.append(f"{matched}/{total} listed skills evidenced in experience/projects — strong depth signal")
        elif depth_rate >= 0.25:
            score += 0.25
            flags.append(
                f"TD-04: Only {matched}/{total} skills appear in experience/projects — "
                "ensure skills you list are demonstrated in at least one role or project"
            )
        else:
            flags.append(
                f"TD-04: Most listed skills ({total - matched}/{total}) are unsupported — "
                "skills without project/role evidence are weak ATS signals"
            )
    else:
        flags.append("TD-04: No skills listed — cannot assess technical depth without a skills section")

    score = round(max(0.0, min(float(MAX), score)), 1)

    return {
        'module_id':   'TD',
        'module_name': 'Technical Depth',
        'category':    'TD',
        'label':       'Technical Depth',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores': {
            'tech_categorization': 0.5 if len(categories_present) >= 4 else (0.25 if len(categories_present) >= 2 else 0),
            'version_specificity': 0.5 if len(version_matches) >= 2 else (0.25 if version_matches else 0),
            'stack_recency':       1.5 if len(modern_found) >= 4 else (0.75 if len(modern_found) >= 2 else 0),
            'depth_evidence':      0.5 if (skills and (sum(1 for s in skills if s.lower() in (exp_text + proj_text).lower()) / max(len(skills), 1)) >= 0.5) else 0.25,
        },
    }
