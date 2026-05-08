"""
BRD Modules — Shared constants and detection helpers.
All module files import exclusively from here.
"""

import re
from typing import Dict, List, Tuple

# ── Tech role indicators ──────────────────────────────────────────────────────
TECH_INDICATORS = {
    'software', 'developer', 'engineer', 'data scientist', 'machine learning',
    'artificial intelligence', 'ai', 'ml', 'fullstack', 'full-stack',
    'backend', 'frontend', 'devops', 'cloud', 'python', 'java', 'javascript',
    'typescript', 'react', 'node', 'django', 'fastapi', 'docker', 'kubernetes',
    'aws', 'azure', 'gcp', 'database', 'sql', 'nosql', 'api', 'rest',
    'microservices', 'qa', 'automation', 'analytics', 'data analyst',
    'data engineer', 'architect', 'llm', 'nlp', 'deep learning',
}

# ── Strong action verbs ───────────────────────────────────────────────────────
STRONG_ACTION_VERBS = {
    'developed', 'implemented', 'optimized', 'designed', 'built', 'led',
    'created', 'delivered', 'engineered', 'launched', 'automated', 'architected',
    'improved', 'increased', 'reduced', 'scaled', 'spearheaded', 'drove',
    'established', 'deployed', 'migrated', 'integrated', 'streamlined',
    'managed', 'directed', 'mentored', 'achieved', 'exceeded', 'generated',
    'transformed', 'revamped', 'overhauled', 'solved', 'resolved', 'accelerated',
    'shipped', 'released', 'published', 'refactored', 'debugged', 'analysed',
}

# ── Weak / passive writing patterns ──────────────────────────────────────────
WEAK_PHRASES = {
    'responsible for', 'worked on', 'helped with', 'assisted in',
    'participated in', 'involved in', 'part of', 'tasked with',
    'in charge of', 'dealt with', 'handled', 'did', 'made',
}

CLICHE_BUZZWORDS = {
    'team player', 'synergy', 'synergize', 'passionate', 'go-getter',
    'results-driven', 'results oriented', 'dynamic', 'leverage', 'leveraging',
    'detail-oriented', 'self-starter', 'proactive', 'hardworking', 'motivated',
    'fast learner', 'quick learner', 'out-of-the-box', 'think outside the box',
    'innovative thinker', 'communication skills', 'interpersonal skills',
    'problem solver', 'critical thinker', 'multitasker', 'go to person',
}

FILLER_PHRASES = [
    r'\betc\.?\b', r'\band more\b', r'\bvarious tasks\b', r'\band so on\b',
    r'\band others\b', r'\bseveral other\b', r'\band more\.\b',
]

# ── Metric / quantification pattern ──────────────────────────────────────────
METRIC_RE = re.compile(
    r'\d+\s*%'
    r'|\d+x\b'
    r'|\$\s*\d[\d,]*'
    r'|\d+\s*(?:million|billion|k)\b'
    r'|\b\d{2,}\s*(?:users|customers|records|requests|transactions|employees|clients)\b',
    re.IGNORECASE,
)

# ── Scale indicators ──────────────────────────────────────────────────────────
SCALE_RE = re.compile(
    r'\b\d[\d,]*\s*(?:users|customers|clients|employees|requests|records|'
    r'transactions|downloads|installs|active users|dau|mau)\b'
    r'|\$[\d,]+(?:k|m|b|million|billion)?\b'
    r'|\d+\s*(?:million|billion|k)\b'
    r'|\bteam\s+of\s+\d+\b'
    r'|\b\d+\s*(?:engineers?|developers?|members?)\b',
    re.IGNORECASE,
)

# ── Result outcome framing ────────────────────────────────────────────────────
RESULT_OUTCOME_RE = re.compile(
    r'\b(?:reduced|increased|improved|saved|generated|cut|boosted|grew|'
    r'achieved|delivered|exceeded|accelerated|decreased|eliminated|'
    r'doubled|tripled|halved|streamlined)\b.{0,60}(?:\d+\s*%|\d+x|\$\d)',
    re.IGNORECASE,
)

ACHIEVEMENT_WORDS = re.compile(
    r'\b(?:promoted|award|recognition|top\s+\d+%|best\s+employee|'
    r'led\s+team|spearheaded|launched\s+(?:new|the)|hired|mentored)\b',
    re.IGNORECASE,
)

# ── Date / consistency patterns ───────────────────────────────────────────────
DATE_MMM_YYYY = re.compile(
    r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w{0,6}\s+\d{4}\b',
    re.IGNORECASE,
)
DATE_MM_YYYY   = re.compile(r'\b\d{2}/\d{4}\b')
DATE_YYYY_MM   = re.compile(r'\b\d{4}-\d{2}\b')
DATE_MONTH_YYYY = re.compile(
    r'\b(?:January|February|March|April|June|July|August|September|'
    r'October|November|December)\s+\d{4}\b',
    re.IGNORECASE,
)

# ── Cert quality patterns ─────────────────────────────────────────────────────
CERT_VAGUE = re.compile(
    r'\b(course|coursera|udemy|online course|certificate course|'
    r'basic|fundamentals|introduction|intro to)\b',
    re.IGNORECASE,
)
CERT_STRONG = re.compile(
    r'\b(aws|azure|gcp|google|microsoft|cisco|oracle|pmp|scrum|agile|'
    r'certified|professional|associate|practitioner|specialist|'
    r'comptia|cpa|cfa|ceh|cissp|rhce|ckad|cka)\b',
    re.IGNORECASE,
)

# ── ATS-safety patterns ───────────────────────────────────────────────────────
EMOJI_RE = re.compile(
    "[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF"
    "\U0001F680-\U0001F6FF\U0001F1E0-\U0001F1FF"
    "\u2600-\u27BF\u2702-\u27B0]+",
    flags=re.UNICODE,
)
DECORATIVE_CHARS_RE  = re.compile(r'[★☆♦◆❖■□▪▫]')
SPECIAL_BULLET_RE    = re.compile(r'^[\s]*[★☆♦◆❖■□▪▫➢➣➤✦✧]\s', re.MULTILINE)
TABLE_PIPE_RE        = re.compile(r'\|.{3,}\|')
TAB_ALIGN_RE         = re.compile(r'\t.{10,}\t', re.MULTILINE)
RATING_BAR_RE        = re.compile(r'[■□●○◉◎]{3,}')

# ── Location pattern ──────────────────────────────────────────────────────────
LOCATION_RE = re.compile(
    r'\b(?:India|USA|US|UK|Canada|Australia|Germany|Singapore|UAE|'
    r'Remote|Hybrid|Mumbai|Delhi|Bangalore|Bengaluru|Chennai|Hyderabad|'
    r'Pune|Kolkata|Noida|Gurugram|Gurgaon|New\s+York|San\s+Francisco|'
    r'London|Seattle|Austin|Boston|Chicago|Toronto|Sydney|Berlin|Dubai)\b',
    re.IGNORECASE,
)

# ── Seniority patterns ────────────────────────────────────────────────────────
SENIORITY_SENIOR = re.compile(
    r'\b(senior|sr\.?|lead|principal|staff|director|head\s+of|vp|'
    r'vice\s+president|chief|architect|manager)\b',
    re.IGNORECASE,
)
SENIORITY_JUNIOR = re.compile(
    r'\b(junior|jr\.?|fresher|intern|trainee|entry[\s-]level|graduate|'
    r'associate|assistant)\b',
    re.IGNORECASE,
)

# ── Modern tech stack ─────────────────────────────────────────────────────────
MODERN_TECH = {
    'docker', 'kubernetes', 'k8s', 'fastapi', 'nextjs', 'next.js', 'typescript',
    'terraform', 'github actions', 'ci/cd', 'graphql', 'grpc', 'redis',
    'kafka', 'airflow', 'spark', 'langchain', 'huggingface', 'pytorch',
    'react', 'vue', 'svelte', 'tailwind', 'prisma', 'supabase', 'vercel',
    'jest', 'playwright', 'cypress', 'deno', 'bun', 'rust', 'go',
}

TECH_CATEGORIES = {
    'languages':   {'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'go', 'rust',
                    'kotlin', 'swift', 'ruby', 'php', 'scala', 'r', 'dart', 'bash'},
    'frameworks':  {'react', 'angular', 'vue', 'django', 'flask', 'fastapi', 'spring',
                    'express', 'nextjs', 'rails', 'laravel', 'dotnet', '.net', 'nestjs',
                    'pytorch', 'tensorflow', 'scikit', 'keras'},
    'databases':   {'postgresql', 'mysql', 'mongodb', 'redis', 'sqlite', 'oracle',
                    'elasticsearch', 'cassandra', 'dynamodb', 'firebase', 'supabase'},
    'cloud':       {'aws', 'azure', 'gcp', 'google cloud', 'heroku', 'vercel',
                    'netlify', 'digitalocean', 'lambda', 'ec2', 's3'},
    'tools':       {'docker', 'kubernetes', 'git', 'github', 'gitlab', 'jenkins',
                    'terraform', 'ansible', 'kafka', 'airflow', 'spark', 'hadoop',
                    'grafana', 'prometheus', 'nginx', 'jira', 'linux'},
}

VERSION_RE = re.compile(
    r'\b(?:Python|Node|React|Angular|Vue|Django|Java|Spring|Docker|'
    r'Kubernetes|TypeScript|PHP|Ruby|Go|Rust|Swift|Kotlin)\s*[\d]+(?:\.[\d]+)*\b'
    r'|\bReact\s+(?:Native|Hooks|18|17|16)\b'
    r'|\bNode\.?JS?\s*(?:v?[\d]+)?\b',
    re.IGNORECASE,
)

# ── Month-to-number mapping ───────────────────────────────────────────────────
_MONTH_MAP = {
    'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
    'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12,
    'january': 1, 'february': 2, 'march': 3, 'april': 4, 'june': 6,
    'july': 7, 'august': 8, 'september': 9, 'october': 10,
    'november': 11, 'december': 12,
}

UNPROFESSIONAL_EMAIL_PATTERNS = [
    r'cool\d*', r'king\d*', r'queen\d*', r'boss\d*', r'sexy', r'hot\d*',
    r'cute\d*', r'rockstar', r'ninja\d*', r'god\d*', r'love\d*', r'baby',
    r'babe', r'420', r'69(?!\d)', r'666', r'swag', r'dude', r'gangsta',
]


# ── Helper functions ──────────────────────────────────────────────────────────

def is_technical_role(raw_text: str, skills: List[str]) -> bool:
    combined = (raw_text[:2000] + ' ' + ' '.join(skills)).lower()
    return sum(1 for t in TECH_INDICATORS if t in combined) >= 3


def is_fresher(parsed: Dict) -> bool:
    exp_years = parsed.get('experience_years')
    if exp_years is not None:
        return float(exp_years) <= 1.5
    return len(parsed.get('experience', [])) <= 1


def detect_location(raw_text: str) -> bool:
    return bool(LOCATION_RE.search(raw_text[:600]))


def is_unprofessional_email(email: str) -> bool:
    if not email:
        return False
    local = email.split('@')[0].lower()
    for p in UNPROFESSIONAL_EMAIL_PATTERNS:
        if re.search(p, local):
            return True
    if len(local) > 18 and re.search(r'\d{5,}', local):
        return True
    return False


def get_date_format_types(text: str) -> List[str]:
    found = []
    if DATE_MMM_YYYY.search(text):
        found.append('MMM YYYY')
    if DATE_MM_YYYY.search(text):
        found.append('MM/YYYY')
    if DATE_YYYY_MM.search(text):
        found.append('YYYY-MM')
    if DATE_MONTH_YYYY.search(text):
        found.append('Month YYYY')
    return list(set(found))


def estimate_page_count(raw_text: str) -> float:
    return len(raw_text.split()) / 275.0


def detect_keyword_stuffing(raw_text: str, skills: List[str]) -> List[str]:
    lower = raw_text.lower()
    stuffed = []
    for skill in skills:
        if len(skill) < 3:
            continue
        count = len(re.findall(rf'\b{re.escape(skill.lower())}\b', lower))
        if count >= 7:
            stuffed.append(skill)
    return stuffed


def skills_in_evidence(skills: List[str], exp_text: str, proj_text: str) -> Tuple[int, int]:
    combined = (exp_text + ' ' + proj_text).lower()
    matched = sum(1 for s in skills if s.lower() in combined)
    return matched, len(skills)


def detect_current_role_mismatch(parsed: Dict) -> bool:
    summary    = parsed.get('sections', {}).get('summary', '').lower()
    experience = parsed.get('experience', [])
    if not summary or not experience:
        return False
    has_current = bool(re.search(r'\bcurrent(ly)?\b|\bpresent(ly)?\b|\bnow\b', summary))
    if not has_current:
        return False
    latest_dates = experience[0].get('dates', '').lower() if experience else ''
    return 'present' not in latest_dates and 'current' not in latest_dates


def detect_date_issues(parsed: Dict) -> List[str]:
    issues = []
    for exp in parsed.get('experience', []):
        dates = exp.get('dates', '')
        years = re.findall(r'\b(20\d{2}|19\d{2})\b', dates)
        if len(years) >= 2:
            start, end = int(years[0]), int(years[1])
            if start > end:
                issues.append(f"Reversed date range detected: {dates}")
            if start > 2026:
                issues.append(f"Future start date: {dates}")
    return issues


def parse_experience_dates(experience: List[Dict]) -> List[Tuple[int, int]]:
    """Parse (start_year_month, end_year_month) pairs as ints: YYYYMM."""
    periods = []
    for exp in experience:
        dates_str = exp.get('dates', '')
        months    = re.findall(
            r'(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|'
            r'Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|'
            r'Nov(?:ember)?|Dec(?:ember)?)\s+(\d{4})',
            dates_str, re.IGNORECASE
        )
        years = re.findall(r'\b(20\d{2}|19\d{2})\b', dates_str)

        is_present = bool(re.search(r'\bpresent\b|\bcurrent\b', dates_str, re.IGNORECASE))

        if years:
            start_y = int(years[0])
            end_y   = 9999 if is_present else (int(years[-1]) if len(years) > 1 else int(years[0]))
            start_m = 1
            end_m   = 12

            all_months_found = re.findall(
                r'(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|'
                r'Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|'
                r'Nov(?:ember)?|Dec(?:ember)?)',
                dates_str, re.IGNORECASE
            )
            if len(all_months_found) >= 2:
                start_m = _MONTH_MAP.get(all_months_found[0].lower()[:3], 1)
                end_m   = _MONTH_MAP.get(all_months_found[-1].lower()[:3], 12)
            elif len(all_months_found) == 1:
                start_m = _MONTH_MAP.get(all_months_found[0].lower()[:3], 1)

            periods.append((start_y * 100 + start_m, end_y * 100 + end_m))
    return periods
