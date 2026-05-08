"""
PV — Project Validation  (7 pts)
==================================
PV-01  Project presence (2+ projects) : 1.0
PV-02  T/P/A/O completeness           : 1.5
PV-03  Skill–project alignment        : 1.5
PV-04  Tools clearly named            : 1.0
PV-05  Action verbs in projects       : 1.0
PV-06  Measurable outcomes            : 1.0
"""

import re
from typing import Dict, List
from .shared import STRONG_ACTION_VERBS, METRIC_RE, is_technical_role, is_fresher

MAX = 7

_PROJ_TECH_RE = re.compile(
    r'\b(?:Python|Java|React|Node|Django|FastAPI|SQL|MongoDB|Docker|AWS|'
    r'TensorFlow|PyTorch|Scikit|Flask|Spring|Angular|Vue|ML|NLP|API|'
    r'GitHub|Git|PostgreSQL|MySQL|Redis|Kafka|C\+\+|C#|HTML|CSS|'
    r'JavaScript|TypeScript|LangChain|HuggingFace)\b',
    re.IGNORECASE,
)

_PROJ_TOOLS_RE = re.compile(
    r'\b(?:Python|Java|JavaScript|TypeScript|React|Node|Angular|Vue|Django|'
    r'Flask|FastAPI|Spring|SQL|PostgreSQL|MySQL|MongoDB|Redis|Docker|'
    r'Kubernetes|AWS|Azure|GCP|Git|TensorFlow|PyTorch|Scikit-learn|'
    r'Pandas|NumPy|Spark|Kafka|Hadoop|Selenium|Cypress|Jest|REST|GraphQL)\b',
    re.IGNORECASE,
)


def score_project_validation(parsed: Dict) -> Dict:
    raw_text   = parsed.get('raw_text', '')
    sections   = parsed.get('sections', {})
    skills     = parsed.get('skills', [])
    is_tech    = is_technical_role(raw_text, skills)
    fresher    = is_fresher(parsed)
    proj_text  = sections.get('projects', '') or parsed.get('projects', '')

    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    _empty_return = {
        'module_id': 'PV', 'module_name': 'Project Validation',
        'category': 'PV', 'label': 'Project Validation',
        'score': 0, 'max': MAX, 'max_score': MAX,
        'flags': flags, 'reasons': flags, 'bonuses': [], 'penalties': [],
        'sub_scores': {k: 0 for k in ['presence', 'completeness', 'relevance', 'tools', 'action_clarity', 'result_clarity']},
    }

    if not proj_text.strip():
        if is_tech or fresher:
            flags.append("PV-01: Projects section missing — major gap for this profile")
            return _empty_return
        else:
            # Non-technical experienced: soft penalty
            flags.append("PV-01: Consider adding a projects section to demonstrate initiative")
            return {**_empty_return, 'score': round(MAX * 0.5, 1), 'bonuses': ['Non-tech profile — projects optional']}

    score = 0.0

    # PV-01: Presence (1.0)
    proj_blocks = re.split(r'\n(?=[A-Z][^\n]{5,80}\n)', proj_text)
    proj_blocks = [b.strip() for b in proj_blocks if b.strip() and len(b.strip()) > 30]
    if not proj_blocks:
        proj_blocks = [proj_text]
    num_projects = len(proj_blocks)

    if num_projects >= 2:
        score += 1.0
        bonuses.append(f"{num_projects} projects detected")
    elif num_projects == 1:
        score += 0.5
        flags.append("PV-01: Only 1 project — aim for 2–4 strong, relevant projects")
    else:
        flags.append("PV-01: Could not parse distinct project entries — structure each project clearly")

    # PV-02: Completeness — title, problem, action, output (1.5)
    completeness_scores = []
    for block in proj_blocks[:4]:
        c = 0
        if _PROJ_TECH_RE.findall(block):
            c += 1
        if any(v in block.lower() for v in STRONG_ACTION_VERBS):
            c += 1
        if METRIC_RE.search(block) or re.search(
            r'\b(result|output|achieved|improved|reduced|increased|deployed|users|accuracy)\b',
            block, re.IGNORECASE,
        ):
            c += 1
        if re.search(r'\b(to|for|problem|challenge|solution|goal|objective|purpose)\b', block, re.IGNORECASE):
            c += 1
        completeness_scores.append(c)

    avg_completeness = sum(completeness_scores) / max(len(completeness_scores), 1)
    if avg_completeness >= 3:
        score += 1.5
        bonuses.append("Projects include tools, actions, and outcomes — well-structured entries")
    elif avg_completeness >= 2:
        score += 0.75
        flags.append("PV-02: Projects partially complete — add problem statement, tools, role, and outcome")
    elif avg_completeness >= 1:
        score += 0.25
        flags.append("PV-02: Project descriptions are thin — expand each project with clear descriptions and results")
    else:
        flags.append("PV-02: Project entries appear as titles only — add description, tools, and results")

    # PV-03: Skill-project alignment (1.5)
    skill_overlap  = sum(1 for s in skills if s.lower() in proj_text.lower())
    tech_in_proj   = len(set(_PROJ_TECH_RE.findall(proj_text)))
    relevance_score = min(1.5, (skill_overlap / max(len(skills), 1)) * 2.5 + (0.5 if tech_in_proj >= 3 else 0))
    if relevance_score >= 1.0:
        score += 1.5
        bonuses.append(f"Projects align well with skills — {skill_overlap} skill overlaps")
    elif relevance_score >= 0.5:
        score += 0.75
        flags.append("PV-03: Some projects seem unrelated to primary skill set — prioritise relevant projects")
    else:
        score += 0.25
        flags.append("PV-03: Projects don't clearly align with stated skills — reframe or replace projects")

    # PV-04: Tools named (1.0)
    unique_tools = set(_PROJ_TOOLS_RE.findall(proj_text))
    if len(unique_tools) >= 4:
        score += 1.0
        bonuses.append(f"{len(unique_tools)} specific tools named in projects")
    elif len(unique_tools) >= 2:
        score += 0.5
        flags.append(f"PV-04: Only {len(unique_tools)} tools mentioned — name every tech, library, and platform used")
    else:
        flags.append("PV-04: No specific tools mentioned in projects — ATS cannot assess technical depth")

    # PV-05: Action verb usage (1)
    action_count = sum(1 for v in STRONG_ACTION_VERBS if v in proj_text.lower())
    if action_count >= 4:
        score += 1
        bonuses.append(f"Strong action verbs used in projects ({action_count} detected)")
    elif action_count >= 2:
        score += 0.5
        flags.append("PV-05: Add more action verbs — built, developed, designed, optimized, deployed")
    else:
        flags.append("PV-05: Project descriptions lack action verbs — start each description with a strong verb")

    # PV-06: Measurable outcomes (1)
    metrics_in_proj = METRIC_RE.findall(proj_text)
    result_phrases  = re.findall(
        r'\b(achieved|improved|reduced|increased|deployed|users|accuracy|precision|saved|generated|scaled)\b',
        proj_text, re.IGNORECASE,
    )
    if metrics_in_proj or len(result_phrases) >= 3:
        score += 1
        bonuses.append("Project outcomes include measurable results")
    elif result_phrases:
        score += 0.5
        flags.append("PV-06: Add quantified results — e.g. '95% accuracy', '1000 users', 'reduced time by 30%'")
    else:
        flags.append("PV-06: No measurable outcomes — every project should end with a result")

    score = round(max(0.0, min(float(MAX), score)), 1)

    return {
        'module_id':   'PV',
        'module_name': 'Project Validation',
        'category':    'PV',
        'label':       'Project Validation',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores': {
            'presence':       1.0 if num_projects >= 2 else (0.5 if num_projects == 1 else 0),
            'completeness':   1.5 if avg_completeness >= 3 else (0.75 if avg_completeness >= 2 else (0.25 if avg_completeness >= 1 else 0)),
            'relevance':      1.5 if relevance_score >= 1.0 else (0.75 if relevance_score >= 0.5 else 0.25),
            'tools':          1.0 if len(unique_tools) >= 4 else (0.5 if len(unique_tools) >= 2 else 0),
            'action_clarity': 1 if action_count >= 4 else (0.5 if action_count >= 2 else 0),
            'result_clarity': 1 if (metrics_in_proj or len(result_phrases) >= 3) else (0.5 if result_phrases else 0),
        },
    }
