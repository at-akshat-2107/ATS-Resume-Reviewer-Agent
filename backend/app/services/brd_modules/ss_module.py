"""
SS — Summary Section  (7 pts)
==============================
SS-01  Section presence               : 1.00
SS-02  Word count (40–120 ideal)      : 1.00
SS-03  Role / domain identification   : 1.00
SS-04  Skills presence                : 0.75
SS-05  Experience / education mention : 0.75
SS-06  Action-oriented language       : 0.75
SS-07  Content quality                : 1.00
SS-08  Grammar & readability          : 0.75
"""

import re
from collections import Counter
from typing import Dict, List, Tuple

MAX = 7.0

# ── SS-01: Section header detection ──────────────────────────────────────────
_SUMMARY_HEADERS = re.compile(
    r'^\s*(professional\s+summary|career\s+summary|executive\s+summary'
    r'|profile|about\s+me|summary|objective|career\s+objective)\s*$',
    re.IGNORECASE | re.MULTILINE,
)

# ── SS-03: Role / domain keyword library ─────────────────────────────────────
# Full-phrase matches → 1.0 pt; single generic word → 0.5 pt
_ROLE_PHRASES = {
    'software engineer', 'software developer', 'backend developer',
    'frontend developer', 'full stack developer', 'fullstack developer',
    'web developer', 'mobile app developer', 'android developer',
    'ios developer', 'game developer', 'embedded systems engineer',
    'firmware engineer', 'devops engineer', 'site reliability engineer',
    'cloud engineer', 'cloud architect', 'solutions architect',
    'data analyst', 'data scientist', 'machine learning engineer',
    'ai engineer', 'nlp engineer', 'computer vision engineer',
    'business analyst', 'product manager', 'program manager',
    'project manager', 'technical project manager', 'scrum master',
    'qa engineer', 'test engineer', 'automation tester', 'manual tester',
    'security engineer', 'cybersecurity analyst', 'ethical hacker',
    'network engineer', 'systems engineer', 'database administrator',
    'data engineer', 'big data engineer', 'bi developer', 'etl developer',
    'salesforce developer', 'sap consultant', 'oracle developer',
    'blockchain developer', 'ar/vr developer', 'robotics engineer',
    'iot engineer', 'ui designer', 'ux designer', 'graphic designer',
    'content writer', 'technical writer', 'digital marketing specialist',
    'seo analyst', 'sem specialist', 'social media manager',
    'marketing manager', 'sales executive', 'account manager',
    'financial analyst', 'investment banker', 'accountant',
    'hr manager', 'recruiter', 'operations manager',
    'supply chain analyst', 'logistics manager', 'customer support executive',
    'research engineer', 'research scientist', 'data architect',
    'platform engineer', 'infrastructure engineer', 'release engineer',
    'technical lead', 'tech lead', 'engineering manager',
    'machine learning', 'artificial intelligence',
}

_ROLE_GENERIC_WORDS = {
    'developer', 'engineer', 'designer', 'manager', 'analyst',
    'consultant', 'architect', 'specialist', 'lead', 'intern',
    'scientist', 'administrator', 'tester', 'writer', 'recruiter',
}

# ── SS-04: Skill library ──────────────────────────────────────────────────────
_SKILLS = {
    'python', 'java', 'c++', 'c#', 'javascript', 'typescript', 'sql',
    'nosql', 'mongodb', 'mysql', 'postgresql', 'oracle', 'html', 'css',
    'react', 'angular', 'vue', 'node.js', 'nodejs', 'express', 'django',
    'flask', 'spring', 'spring boot', '.net', 'rest api', 'graphql',
    'microservices', 'docker', 'kubernetes', 'jenkins', 'git', 'github',
    'gitlab', 'bitbucket', 'aws', 'azure', 'gcp', 'terraform', 'ansible',
    'hadoop', 'spark', 'kafka', 'power bi', 'tableau', 'excel', 'vba',
    'machine learning', 'deep learning', 'nlp', 'computer vision',
    'pandas', 'numpy', 'scikit-learn', 'tensorflow', 'pytorch',
    'data analysis', 'data visualization', 'statistics', 'forecasting',
    'business intelligence', 'etl', 'snowflake', 'redshift', 'bigquery',
    'cybersecurity', 'penetration testing', 'networking', 'linux',
    'shell scripting', 'agile', 'scrum', 'jira', 'confluence',
    'communication', 'leadership', 'problem solving', 'critical thinking',
    'teamwork', 'adaptability', 'decision making', 'presentation skills',
    'figma', 'sketch', 'photoshop', 'illustrator', 'ci/cd', 'devops',
    'redis', 'elasticsearch', 'rabbitmq', 'celery', 'fastapi',
}

# ── SS-05: Experience / education patterns ────────────────────────────────────
_EXP_RE = re.compile(
    r'\d+\+?\s*years?\s*(of\s+)?(experience|exp)\b'
    r'|\bexperience\s+in\b'
    r'|\bworked\s+as\b'
    r'|\bprofessional\s+with\b',
    re.IGNORECASE,
)
_EDU_RE = re.compile(
    r'\b(b\.?tech|m\.?tech|b\.?sc|m\.?sc|mba|bca|mca|b\.?e|m\.?e'
    r'|bachelor|master|phd|doctorate|diploma|engineering|graduate)\b',
    re.IGNORECASE,
)

# ── SS-06: Action verbs ────────────────────────────────────────────────────────
_ACTION_VERBS = {
    'developed', 'built', 'designed', 'implemented', 'created', 'led',
    'optimized', 'analyzed', 'engineered', 'delivered', 'managed',
    'architected', 'deployed', 'launched', 'automated', 'improved',
    'streamlined', 'spearheaded', 'established', 'transformed',
    'reduced', 'increased', 'scaled', 'integrated', 'migrated',
    'directed', 'mentored', 'published', 'researched', 'innovated',
}

# ── SS-07: Generic / low-quality indicators ───────────────────────────────────
_GENERIC_INDICATORS = {
    'hardworking', 'passionate', 'dedicated', 'quick learner', 'fast learner',
    'looking for opportunity', 'looking for a challenging', 'seeking a position',
    'team player', 'go-getter', 'self-motivated', 'results-driven',
    'detail-oriented', 'self-starter', 'proactive', 'motivated',
    'out-of-the-box', 'innovative thinker', 'dynamic', 'synergy',
    'versatile', 'enthusiastic', 'eager to learn',
}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _extract_summary_text(parsed: Dict) -> Tuple[str, bool]:
    """Return (summary_text, section_header_found)."""
    sections = parsed.get('sections', {})
    summary  = (sections.get('summary') or sections.get('profile') or '').strip()
    if summary:
        return summary, True

    # Fallback: scan raw_text for a summary block
    raw = parsed.get('raw_text', '')
    header_match = _SUMMARY_HEADERS.search(raw)
    if header_match:
        start = header_match.end()
        # Grab text until next all-caps header or 300 chars
        remainder = raw[start:start + 600]
        next_header = re.search(r'\n[A-Z][A-Z\s]{3,}\n', remainder)
        block = remainder[:next_header.start()].strip() if next_header else remainder.strip()
        return block, True

    return '', False


def _count_words(text: str) -> int:
    return len(text.split()) if text.strip() else 0


def _match_role(text: str) -> float:
    lower = text.lower()
    for phrase in _ROLE_PHRASES:
        if phrase in lower:
            return 1.0
    for word in _ROLE_GENERIC_WORDS:
        if re.search(rf'\b{re.escape(word)}\b', lower):
            return 0.5
    return 0.0


def _count_skills(text: str) -> int:
    lower = text.lower()
    return sum(1 for skill in _SKILLS if skill in lower)


def _count_action_verbs(text: str) -> int:
    lower = text.lower()
    return sum(1 for v in _ACTION_VERBS if re.search(rf'\b{re.escape(v)}\b', lower))


def _count_generic(text: str) -> int:
    lower = text.lower()
    return sum(1 for g in _GENERIC_INDICATORS if g in lower)


def _grammar_score(text: str) -> float:
    """
    Heuristic grammar & readability check.
    Checks: avg sentence length, run-ons, excessive repetition.
    """
    if not text.strip():
        return 0.0

    sentences = [s.strip() for s in re.split(r'[.!?]+', text) if s.strip()]
    if not sentences:
        return 0.0

    word_counts = [len(s.split()) for s in sentences]
    avg_len     = sum(word_counts) / len(word_counts)

    # Run-on detection: any single sentence > 50 words
    has_runon = any(wc > 50 for wc in word_counts)

    # Repetition: any non-stop word appearing > 3 times in short text
    stopwords = {'a', 'an', 'the', 'and', 'or', 'in', 'of', 'to', 'for',
                 'with', 'on', 'at', 'by', 'is', 'are', 'was', 'were',
                 'i', 'my', 'me', 'have', 'has', 'been', 'be'}
    words  = re.findall(r'\b[a-z]{3,}\b', text.lower())
    counts = Counter(w for w in words if w not in stopwords)
    max_repeat = counts.most_common(1)[0][1] if counts else 0
    has_excessive_repeat = max_repeat >= 4

    issues = sum([avg_len > 30, has_runon, has_excessive_repeat])

    if issues == 0:
        return 0.75
    if issues == 1:
        return 0.5
    return 0.0


# ── Scorer ────────────────────────────────────────────────────────────────────

def score_summary_section(parsed: Dict) -> Dict:
    summary_text, header_found = _extract_summary_text(parsed)

    score     = 0.0
    flags:    List[str] = []
    bonuses:  List[str] = []
    penalties: List[str] = []

    sub = {
        'presence':            0.0,
        'word_count':          0.0,
        'role_identification': 0.0,
        'skills_presence':     0.0,
        'exp_edu_mention':     0.0,
        'action_language':     0.0,
        'content_quality':     0.0,
        'grammar_readability': 0.0,
    }

    # ── SS-01: Section presence (1.0) ─────────────────────────────────────────
    if header_found and summary_text:
        score             += 1.0
        sub['presence']    = 1.0
        bonuses.append("Summary section detected with content")
    else:
        flags.append(
            "SS-01: Summary section not found — add a section with a header "
            "(Summary / Professional Summary / Profile / About Me)"
        )

    # If no summary text, remaining rules score 0 — return early to avoid noise
    if not summary_text:
        score = round(max(0.0, min(MAX, score)), 2)
        return _result(score, sub, flags, bonuses, penalties)

    # ── SS-02: Word count (1.0) ────────────────────────────────────────────────
    wc = _count_words(summary_text)
    if 40 <= wc <= 120:
        score            += 1.0
        sub['word_count'] = 1.0
        bonuses.append(f"Word count ideal: {wc} words (40–120 range)")
    elif 20 <= wc < 40:
        score            += 0.5
        sub['word_count'] = 0.5
        flags.append(
            f"SS-02: Summary too short ({wc} words) — expand to 40–120 words for ATS depth"
        )
    elif wc > 120:
        score            += 0.5
        sub['word_count'] = 0.5
        flags.append(
            f"SS-02: Summary too long ({wc} words) — trim to ≤120 words; "
            "ATS and recruiters prefer concise summaries"
        )
    else:
        flags.append(
            f"SS-02: Summary is very short ({wc} words) — minimum 20 words required; "
            "aim for 40–120"
        )

    # ── SS-03: Role / domain identification (1.0) ─────────────────────────────
    role_score = _match_role(summary_text)
    score                      += role_score
    sub['role_identification']  = role_score
    if role_score == 1.0:
        bonuses.append("Clear role/domain identified in summary")
    elif role_score == 0.5:
        flags.append(
            "SS-03: Generic role wording detected — be specific "
            "(e.g. 'Backend Developer' not just 'Developer')"
        )
    else:
        flags.append(
            "SS-03: No clear role or domain identified — "
            "start summary with your specific job title or domain"
        )

    # ── SS-04: Skills presence (0.75) ─────────────────────────────────────────
    skill_count = _count_skills(summary_text)
    if skill_count >= 2:
        score                += 0.75
        sub['skills_presence'] = 0.75
        bonuses.append(f"{skill_count} skills mentioned in summary — good keyword signal")
    elif skill_count == 1:
        score                += 0.5
        sub['skills_presence'] = 0.5
        flags.append(
            "SS-04: Only 1 skill mentioned in summary — "
            "add 2+ key technologies/skills for ATS keyword density"
        )
    else:
        flags.append(
            "SS-04: No recognisable skills/technologies in summary — "
            "include relevant technical skills for ATS matching"
        )

    # ── SS-05: Experience / education mention (0.75) ──────────────────────────
    has_exp = bool(_EXP_RE.search(summary_text))
    has_edu = bool(_EDU_RE.search(summary_text))

    if has_exp or has_edu:
        if has_exp and has_edu:
            score                 += 0.75
            sub['exp_edu_mention'] = 0.75
            bonuses.append("Both experience and education mentioned in summary")
        else:
            score                 += 0.5
            sub['exp_edu_mention'] = 0.5
            missing = "experience level" if not has_exp else "educational background"
            flags.append(
                f"SS-05: Partial background context — consider adding {missing} to summary"
            )
    else:
        flags.append(
            "SS-05: No experience or education context in summary — "
            "include years of experience or degree (e.g. '3+ years experience' / 'B.Tech graduate')"
        )

    # ── SS-06: Action-oriented language (0.75) ────────────────────────────────
    action_count = _count_action_verbs(summary_text)
    if action_count >= 2:
        score                  += 0.75
        sub['action_language']  = 0.75
        bonuses.append(f"{action_count} action verbs used in summary — strong active language")
    elif action_count == 1:
        score                  += 0.5
        sub['action_language']  = 0.5
        flags.append(
            "SS-06: Only 1 action verb found — use 2+ strong verbs "
            "(Developed, Built, Led, Optimized…) to show impact"
        )
    else:
        flags.append(
            "SS-06: No action verbs in summary — replace passive descriptions "
            "with action verbs (Developed, Designed, Engineered…)"
        )

    # ── SS-07: Content quality — generic vs specific (0.5) ───────────────────
    generic_count = _count_generic(summary_text)
    if generic_count == 0:
        score                  += 1.0
        sub['content_quality']  = 1.0
        bonuses.append("No generic buzzwords — summary is specific and role-focused")
    elif generic_count <= 2:
        score                  += 0.5
        sub['content_quality']  = 0.5
        flags.append(
            f"SS-07: {generic_count} generic phrase(s) detected — "
            "replace buzzwords (passionate, hardworking, team player) with specific achievements"
        )
    else:
        flags.append(
            f"SS-07: {generic_count} generic/cliché phrases found — "
            "summary reads as a template; rewrite with specific role context and evidence"
        )

    # ── SS-08: Grammar & readability (0.25) ───────────────────────────────────
    gram_score                    = _grammar_score(summary_text)
    score                        += gram_score
    sub['grammar_readability']    = gram_score
    if gram_score == 0.75:
        bonuses.append("Grammar and readability look good")
    elif gram_score == 0.5:
        flags.append(
            "SS-08: Minor readability issues — check for run-on sentences "
            "or repeated words in summary"
        )
    else:
        flags.append(
            "SS-08: Poor grammar or readability — sentences too long or heavily repeated words; "
            "aim for clear, concise statements ≤25 words each"
        )

    score = round(max(0.0, min(MAX, score)), 2)
    return _result(score, sub, flags, bonuses, penalties)


def _result(score, sub, flags, bonuses, penalties):
    return {
        'module_id':   'SS',
        'module_name': 'Summary Section',
        'category':    'SS',
        'label':       'Summary Section',
        'score':       score,
        'max':         MAX,
        'max_score':   MAX,
        'flags':       flags,
        'reasons':     flags,
        'bonuses':     bonuses,
        'penalties':   penalties,
        'sub_scores':  sub,
    }
