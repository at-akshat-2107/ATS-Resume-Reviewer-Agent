"""
SK — Skills Section  (10 pts)
================================
SK-01  Skills section present (≥5)    : 2.0
         ≥5 skills                    : 2.0
         3–4 skills                   : 1.0
         1–2 skills                   : 0.5
         Missing                      : 0

SK-02  Skills categorised             : 2.0
         3+ categories                : 2.0
         2 categories                 : 1.0
         1 category                   : 0.5

SK-03  Count in ideal range (8–20)    : 1.5
         8–20 skills                  : 1.5
         5–7 skills                   : 1.0
         21–30 skills                 : 0.75
         >30 skills                   : 0.25

SK-04  Hard:soft ratio ≥70% hard      : 1.5
         ≥70% hard                    : 1.5
         50–69% hard                  : 1.0
         30–49% hard                  : 0.5

SK-05  No obsolete technologies       : 1.5
         None detected                : 1.5
         1 obsolete tech              : 0.75
         2+ obsolete technologies     : 0

SK-06  Skills evidenced in exp/proj   : 1.5
         ≥60% cross-referenced        : 1.5
         40–59%                       : 1.0
         20–39%                       : 0.5
"""

import re
from typing import Dict, List

MAX = 10

# ── Category header patterns ──────────────────────────────────────────────────
_CAT_HEADERS = re.compile(
    r'\b(languages?|frameworks?|libraries|databases?|tools?|platforms?|'
    r'cloud|devops|soft\s*skills?|other|front.?end|back.?end|'
    r'technologies|web\s+technologies|testing|version\s+control|'
    r'operating\s+systems?|technical\s+skills?)\s*[:\-–]',
    re.IGNORECASE,
)

# ── Soft skills library ───────────────────────────────────────────────────────
_SOFT_SKILLS = {
    'communication', 'leadership', 'teamwork', 'problem solving', 'critical thinking',
    'adaptability', 'creativity', 'time management', 'collaboration', 'negotiation',
    'presentation', 'interpersonal', 'mentoring', 'conflict resolution', 'decision making',
    'attention to detail', 'emotional intelligence', 'work ethic', 'self-motivated',
    'analytical thinking', 'multitasking', 'customer service', 'project management',
    'strategic thinking', 'organisation', 'organization',
}

# ── Obsolete / deprecated technologies ───────────────────────────────────────
_OBSOLETE_TECH = {
    'adobe flash', 'silverlight', 'cobol', 'fortran', 'visual basic 6',
    'vbscript', 'vb6', 'cold fusion', 'coldfusion', 'delphi', 'perl 5',
    'internet explorer', 'asp classic', 'classic asp', 'foxpro',
    'lotus notes', 'powerbuilder',
}

# ── Minimum set of known hard skills for coverage check ──────────────────────
_HARD_SKILLS_SAMPLE = {
    'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'go', 'rust',
    'ruby', 'php', 'swift', 'kotlin', 'scala', 'r', 'matlab',
    'react', 'angular', 'vue', 'node.js', 'nodejs', 'express', 'django',
    'flask', 'fastapi', 'spring', 'spring boot', '.net', 'laravel', 'rails',
    'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch',
    'cassandra', 'dynamodb', 'oracle', 'sqlite',
    'docker', 'kubernetes', 'jenkins', 'git', 'github', 'gitlab',
    'aws', 'azure', 'gcp', 'terraform', 'ansible', 'ci/cd', 'devops',
    'html', 'css', 'rest api', 'graphql', 'grpc', 'microservices',
    'linux', 'bash', 'shell scripting', 'kafka', 'rabbitmq', 'spark',
    'pandas', 'numpy', 'scikit-learn', 'tensorflow', 'pytorch',
    'machine learning', 'deep learning', 'nlp', 'computer vision',
    'tableau', 'power bi', 'excel', 'figma', 'jira',
}


def _classify_skills(skills: List[str]) -> Dict[str, int]:
    hard  = sum(1 for s in skills if s.lower() in _HARD_SKILLS_SAMPLE)
    soft  = sum(1 for s in skills if s.lower() in _SOFT_SKILLS)
    other = len(skills) - hard - soft
    return {'hard': hard + other, 'soft': soft}  # unknown assumed hard


def _count_categories(raw_text: str, skills_section: str) -> int:
    text = skills_section or raw_text
    return len(set(m.group(1).lower() for m in _CAT_HEADERS.finditer(text)))


def _skills_cross_referenced(skills: List[str], exp_text: str, proj_text: str) -> float:
    combined = (exp_text + ' ' + proj_text).lower()
    matched  = sum(1 for s in skills if s.lower() in combined)
    return matched / max(len(skills), 1)


def score_skills_section(parsed: Dict) -> Dict:
    skills     = parsed.get('skills', [])
    sections   = parsed.get('sections', {})
    raw_text   = parsed.get('raw_text', '')
    skills_sec = sections.get('skills', '') or sections.get('technical_skills', '')
    exp_text   = sections.get('experience', '')
    proj_text  = sections.get('projects', '') or parsed.get('projects', '')

    score     = 0.0
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    skill_count = len(skills)

    sub = {
        'presence':      0.0,
        'categorised':   0.0,
        'count_range':   0.0,
        'hard_ratio':    0.0,
        'no_obsolete':   0.0,
        'cross_ref':     0.0,
    }

    # ── SK-01: Skills section present (2.0) ──────────────────────────────────
    if skill_count >= 5:
        score           += 2.0
        sub['presence']  = 2.0
        bonuses.append(f"Skills section present — {skill_count} skills listed")
    elif skill_count >= 3:
        score           += 1.0
        sub['presence']  = 1.0
        flags.append(f"SK-01: Only {skill_count} skills listed — aim for 5+ skills for ATS visibility")
    elif skill_count >= 1:
        score           += 0.5
        sub['presence']  = 0.5
        flags.append(f"SK-01: Only {skill_count} skill(s) found — add a comprehensive skills section")
    else:
        flags.append("SK-01: Skills section missing — critical for ATS keyword matching; add 8–15 key skills")
        # No skills means remaining rules score 0 — return early
        score = round(max(0.0, min(float(MAX), score)), 1)
        return _result(score, sub, flags, bonuses, penalties)

    # ── SK-02: Skills categorised (2.0) ──────────────────────────────────────
    cat_count = _count_categories(raw_text, skills_sec)
    if cat_count >= 3:
        score             += 2.0
        sub['categorised'] = 2.0
        bonuses.append(f"Skills categorised into {cat_count} groups — excellent ATS readability")
    elif cat_count == 2:
        score             += 1.0
        sub['categorised'] = 1.0
        flags.append("SK-02: Skills partially categorised (2 groups) — add more category headers (Languages, Frameworks, Tools, Cloud)")
    elif cat_count == 1:
        score             += 0.5
        sub['categorised'] = 0.5
        flags.append("SK-02: Skills in 1 category — split into logical groups (Languages / Frameworks / Databases / Cloud) for better ATS parsing")
    else:
        flags.append("SK-02: Skills not categorised — organise into groups with headers for better ATS and recruiter readability")

    # ── SK-03: Count in ideal range 8–20 (1.5) ───────────────────────────────
    if 8 <= skill_count <= 20:
        score              += 1.5
        sub['count_range']  = 1.5
        bonuses.append(f"Skill count ideal: {skill_count} skills (8–20 recommended range)")
    elif 5 <= skill_count < 8:
        score              += 1.0
        sub['count_range']  = 1.0
        flags.append(f"SK-03: {skill_count} skills listed — expand to 8–15 for stronger ATS coverage")
    elif 21 <= skill_count <= 30:
        score              += 0.75
        sub['count_range']  = 0.75
        flags.append(f"SK-03: {skill_count} skills may be excessive — trim to top 15–20 most relevant skills")
    elif skill_count > 30:
        score              += 0.25
        sub['count_range']  = 0.25
        flags.append(f"SK-03: {skill_count} skills is too many — recruiters skim; keep 12–20 top skills")

    # ── SK-04: Hard:soft ratio ≥70% hard (1.5) ───────────────────────────────
    classified  = _classify_skills(skills)
    hard_count  = classified['hard']
    soft_count  = classified['soft']
    hard_ratio  = hard_count / max(skill_count, 1)

    if hard_ratio >= 0.70:
        score            += 1.5
        sub['hard_ratio'] = 1.5
        bonuses.append(f"Skills are {hard_ratio*100:.0f}% technical/hard — strong signal for technical roles")
    elif hard_ratio >= 0.50:
        score            += 1.0
        sub['hard_ratio'] = 1.0
        flags.append(
            f"SK-04: {soft_count} soft skills detected — keep soft skills to ≤30% of your skills list; "
            "prioritise technical skills that ATS systems can match to job descriptions"
        )
    elif hard_ratio >= 0.30:
        score            += 0.5
        sub['hard_ratio'] = 0.5
        flags.append(
            f"SK-04: Skills list is {(1-hard_ratio)*100:.0f}% soft skills — "
            "ATS systems primarily match hard/technical skills; reduce generic soft skills"
        )
    else:
        flags.append(
            "SK-04: Skills list is mostly soft skills — replace generic skills "
            "(communication, teamwork) with specific technologies and tools"
        )

    # ── SK-05: No obsolete technologies (1.5) ────────────────────────────────
    lower_skills_text = ' '.join(skills).lower()
    obsolete_found    = [t for t in _OBSOLETE_TECH if t in lower_skills_text]

    if not obsolete_found:
        score              += 1.5
        sub['no_obsolete']  = 1.5
        bonuses.append("No obsolete technologies detected in skills list")
    elif len(obsolete_found) == 1:
        score              += 0.75
        sub['no_obsolete']  = 0.75
        flags.append(
            f"SK-05: Outdated technology detected: '{obsolete_found[0]}' — "
            "remove deprecated tools; focus on current in-demand technologies"
        )
    else:
        penalties.append(
            f"SK-05: Multiple obsolete technologies: {', '.join(obsolete_found[:3])} — "
            "replace with modern equivalents to avoid ATS and recruiter red flags"
        )

    # ── SK-06: Skills cross-referenced in experience/projects (1.5) ──────────
    if exp_text or proj_text:
        coverage = _skills_cross_referenced(skills, exp_text, proj_text)
        if coverage >= 0.60:
            score           += 1.5
            sub['cross_ref'] = 1.5
            bonuses.append(f"{coverage*100:.0f}% of listed skills appear in experience/projects — strong evidence")
        elif coverage >= 0.40:
            score           += 1.0
            sub['cross_ref'] = 1.0
            flags.append(
                f"SK-06: Only {coverage*100:.0f}% of skills evidenced in experience/projects — "
                "ensure each listed skill appears in at least one role or project"
            )
        elif coverage >= 0.20:
            score           += 0.5
            sub['cross_ref'] = 0.5
            flags.append(
                f"SK-06: {coverage*100:.0f}% of skills evidenced — most listed skills have no supporting evidence; "
                "either remove unsupported skills or reference them in project/experience bullets"
            )
        else:
            flags.append(
                f"SK-06: Very few listed skills appear in experience/projects — "
                "ATS and recruiters discount skills that are not backed by real usage"
            )
    else:
        score           += 1.5
        sub['cross_ref'] = 1.5
        bonuses.append("No experience/projects section to cross-reference — benefit of the doubt")

    score = round(max(0.0, min(float(MAX), score)), 1)
    return _result(score, sub, flags, bonuses, penalties)


def _result(score, sub, flags, bonuses, penalties):
    return {
        'module_id':   'SK',
        'module_name': 'Skills Section',
        'category':    'SK',
        'label':       'Skills Section',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores':  sub,
    }
