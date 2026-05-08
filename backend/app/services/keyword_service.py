import re
from typing import List, Set, Tuple

from app.utils.logger import get_logger
from app.utils.text_cleaner import tokenize, normalize_whitespace

logger = get_logger(__name__)

# Common ATS-critical tech keywords by domain
TECH_KEYWORDS = {
    "programming": [
        "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
        "ruby", "php", "swift", "kotlin", "scala", "r", "matlab",
    ],
    "frameworks": [
        "react", "angular", "vue", "django", "flask", "fastapi", "spring",
        "node.js", "express", "nextjs", "nuxt", "laravel", "rails",
    ],
    "data": [
        "sql", "nosql", "mongodb", "postgresql", "mysql", "redis", "elasticsearch",
        "pandas", "numpy", "spark", "hadoop", "kafka", "airflow",
    ],
    "cloud": [
        "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible",
        "ci/cd", "devops", "jenkins", "github actions",
    ],
    "ml_ai": [
        "machine learning", "deep learning", "nlp", "tensorflow", "pytorch",
        "scikit-learn", "hugging face", "langchain", "llm", "rag",
    ],
    "soft_skills": [
        "leadership", "communication", "collaboration", "problem solving",
        "agile", "scrum", "project management", "mentoring",
    ],
}

ALL_TECH_KEYWORDS: Set[str] = {kw for group in TECH_KEYWORDS.values() for kw in group}

# Action verbs that boost ATS scores
STRONG_ACTION_VERBS = {
    "achieved", "built", "created", "delivered", "designed", "developed",
    "engineered", "established", "implemented", "improved", "increased",
    "launched", "led", "managed", "optimized", "reduced", "scaled",
    "shipped", "spearheaded", "streamlined",
}

WEAK_VERBS = {
    "helped", "worked", "assisted", "participated", "involved", "responsible",
    "handled", "dealt", "did", "made",
}


def extract_keywords_from_jd(job_description: str) -> List[str]:
    """Extract important keywords from a job description."""
    text = normalize_whitespace(job_description.lower())
    tokens = set(tokenize(text))

    # Multi-word phrase matching
    found: List[str] = []
    for kw in ALL_TECH_KEYWORDS:
        if kw in text:
            found.append(kw)

    # Single-word tokens that overlap with known keywords
    for token in tokens:
        if token in ALL_TECH_KEYWORDS and token not in found:
            found.append(token)

    # Also extract capitalized terms (likely proper nouns / tools)
    caps_pattern = re.findall(r"\b[A-Z][a-zA-Z0-9+#]{2,}\b", job_description)
    for word in caps_pattern:
        w = word.lower()
        if w not in found and len(w) > 2:
            found.append(w)

    logger.debug(f"Extracted {len(found)} keywords from JD")
    return list(dict.fromkeys(found))  # deduplicate preserving order


def match_keywords(
    resume_text: str, jd_keywords: List[str]
) -> Tuple[List[str], List[str]]:
    """Return (matched_keywords, missing_keywords)."""
    resume_lower = resume_text.lower()
    matched = [kw for kw in jd_keywords if kw in resume_lower]
    missing = [kw for kw in jd_keywords if kw not in resume_lower]
    return matched, missing


def keyword_match_rate(matched: List[str], total: List[str]) -> float:
    if not total:
        return 0.0
    return round(len(matched) / len(total) * 100, 1)


def detect_weak_verbs(text: str) -> List[str]:
    tokens = set(tokenize(text))
    return [v for v in WEAK_VERBS if v in tokens]


def detect_strong_verbs(text: str) -> List[str]:
    tokens = set(tokenize(text))
    return [v for v in STRONG_ACTION_VERBS if v in tokens]


def extract_resume_keywords(resume_text: str) -> List[str]:
    """Extract keywords from resume for general ATS scoring."""
    text = resume_text.lower()
    found = []
    for kw in ALL_TECH_KEYWORDS:
        if kw in text:
            found.append(kw)
    return found
