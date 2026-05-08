"""
ATS Scoring Service — Universal Scorer (No JD Required)
========================================================
5 Categories, Total = 100 points

  1. Resume Structure & Completeness  → 25
  2. Experience Quality               → 25
  3. Skills & Tools Quality           → 15
  4. Content Strength (Impact)        → 20
  5. Readability & Formatting         → 15

Final Score = (Rule Score × 0.7) + (LLM Score × 0.3)
"""

import re
from typing import Any, Dict, List, Tuple

from app.utils.logger import get_logger

logger = get_logger(__name__)


# ══════════════════════════════════════════════════════════════════════════
#  DETECTION HELPERS
# ══════════════════════════════════════════════════════════════════════════

# Strong action verbs
STRONG_VERBS = {
    "developed", "implemented", "optimized", "designed", "built", "led",
    "created", "delivered", "engineered", "launched", "automated", "architected",
    "improved", "increased", "reduced", "scaled", "spearheaded", "drove",
    "established", "deployed", "migrated", "integrated", "streamlined",
    "managed", "directed", "mentored", "collaborated", "achieved", "exceeded",
    "generated", "negotiated", "transformed", "revamped", "overhauled",
}

# Weak verbs / phrases that reduce score
WEAK_VERBS = {
    "worked on", "responsible for", "handled", "helped", "assisted",
    "participated", "involved", "did", "made", "dealt with", "in charge of",
    "tasked with", "part of",
}

# Generic (non-technical) skill words that add no value
# Fix #9: expanded from 8 → 30+ items
GENERIC_SKILLS = {
    "programming", "software", "tools", "technologies", "computer",
    "microsoft office", "ms office", "internet", "communication",
    "teamwork", "hardworking", "quick learner", "self-motivated",
    "detail oriented", "problem solving", "multitasking",
    # Additional buzzwords
    "passionate", "results-driven", "dynamic", "innovative", "motivated",
    "strong work ethic", "people person", "go-getter", "team player",
    "organizational skills", "time management", "leadership skills",
    "critical thinking", "adaptable", "proactive", "customer service",
    "microsoft word", "microsoft excel", "microsoft powerpoint",
    "verbal communication", "written communication", "interpersonal skills",
}

# Real technical tools / languages / frameworks
# Fix #1: removed duplicate "kafka"
TECH_KEYWORDS = {
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "ruby", "php", "swift", "kotlin", "scala", "r", "matlab",
    "react", "angular", "vue", "django", "flask", "fastapi", "spring",
    "node", "express", "nextjs", "rails", "laravel",
    "sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
    "docker", "kubernetes", "aws", "azure", "gcp", "terraform", "ansible",
    "git", "linux", "bash", "ci/cd", "jenkins", "github actions",
    "pandas", "numpy", "tensorflow", "pytorch", "scikit-learn", "spark",
    "kafka", "hadoop", "airflow", "selenium", "cypress", "jest",
    "restapi", "graphql", "grpc", "microservices",
}


def _find_numbers_in_text(text: str) -> List[str]:
    """Find all numeric/metric patterns — key signal for impact."""
    patterns = [
        r"\d+\s*%",                         # percentages: 30%, 40 %
        r"\d+x\b",                           # multipliers: 3x, 10x
        r"\$\s*\d[\d,]*",                    # dollar amounts
        r"\d+\s*(million|billion|k)\b",      # large numbers
        r"\b\d{2,}\s*(users|customers|records|requests|transactions|employees)\b",
        r"\b(increased|reduced|improved|decreased|saved|grew|cut)\b.{0,40}\d+",
        r"\b\d+\s*(years?|months?)\b",       # duration
    ]
    found = []
    for p in patterns:
        found.extend(re.findall(p, text, re.IGNORECASE))
    return found


def _count_bullets(text: str) -> int:
    # Fix #8: also counts numbered lists (1. 2. 3.) which PDFs frequently produce
    symbol_bullets  = re.findall(r"^[\s]*[•\-\*▶▸→➤✓]\s+.{10,}", text, re.MULTILINE)
    numbered_bullets = re.findall(r"^[\s]*\d+[\.\)]\s+.{10,}", text, re.MULTILINE)
    return len(symbol_bullets) + len(numbered_bullets)


def _count_strong_verbs(text: str) -> int:
    lower = text.lower()
    return sum(1 for v in STRONG_VERBS if re.search(rf"\b{re.escape(v)}\b", lower))


def _count_weak_phrases(text: str) -> int:
    lower = text.lower()
    return sum(1 for w in WEAK_VERBS if w in lower)


def _count_tech_keywords(text: str) -> int:
    lower = text.lower()
    return sum(1 for kw in TECH_KEYWORDS if re.search(rf"\b{re.escape(kw)}\b", lower))


def _count_generic_skills(skills: List[str]) -> int:
    return sum(1 for s in skills if s.lower().strip() in GENERIC_SKILLS)


def _has_repeated_phrases(text: str, threshold: int = 5) -> bool:
    # Fix #10: raised threshold 3→5, exclude common resume words that legitimately repeat
    _RESUME_COMMON = {
        "experience", "project", "developed", "company", "managed", "working",
        "systems", "software", "engineer", "product", "service", "business",
        "process", "support", "technical", "design", "implemented", "solutions",
        "environment", "application", "applications", "requirements", "including",
        "responsible", "knowledge", "understanding", "ability", "skills",
    }
    from collections import Counter
    words = [w for w in re.findall(r"\b\w{6,}\b", text.lower()) if w not in _RESUME_COMMON]
    freq  = Counter(words)
    return any(v >= threshold for v in freq.values())


def _avg_sentence_length(text: str) -> float:
    sentences = re.split(r"[.!?]\s+", text)
    if not sentences:
        return 0
    lengths = [len(s.split()) for s in sentences if s.strip()]
    return sum(lengths) / len(lengths) if lengths else 0


# ══════════════════════════════════════════════════════════════════════════
#  CATEGORY 1 — STRUCTURE & COMPLETENESS (25 pts)
# ══════════════════════════════════════════════════════════════════════════

def score_structure(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sub-scores:
      Contact Info      5
      Summary           5
      Experience        7
      Education         4
      Skills            4
    """
    sections   = parsed.get("sections", {})
    contact    = parsed.get("contact_info", {})
    skills     = parsed.get("skills", [])
    experience = parsed.get("experience", [])
    education  = parsed.get("education", [])

    score = 0
    reasons  = []
    bonuses  = []

    # Contact (5)
    contact_score = 0
    if contact.get("email"):   contact_score += 2
    if contact.get("phone"):   contact_score += 2
    if contact.get("name"):    contact_score += 1
    if contact_score < 5:
        missing = []
        if not contact.get("email"): missing.append("email")
        if not contact.get("phone"): missing.append("phone")
        if not contact.get("name"):  missing.append("name")
        reasons.append(f"Contact section missing: {', '.join(missing)}")
    score += contact_score

    # Summary (5)
    summary = sections.get("summary", "").strip()
    summary_word_count = len(summary.split()) if summary else 0
    if summary_word_count >= 30:
        score += 5
        if summary_word_count >= 40:
            bonuses.append("Strong professional summary (40+ words, well-detailed)")
    elif summary_word_count >= 10:
        score += 2
        reasons.append(f"Professional summary is too short ({summary_word_count} words) — aim for 40–80 words")
    else:
        reasons.append("No professional summary found — add a 2–3 sentence summary at the top")

    # Experience (7)
    if len(experience) >= 2:
        score += 7
    elif len(experience) == 1:
        score += 4
        reasons.append("Only 1 experience entry detected — aim for 2+")
    else:
        reasons.append("No work experience section detected — missing 7 pts")

    # Education (4)
    if len(education) >= 1:
        score += 4
    else:
        reasons.append("No education section detected — missing 4 pts")

    # Skills (4)
    if len(skills) >= 5:
        score += 4
    elif len(skills) >= 1:
        score += 2
        reasons.append(f"Only {len(skills)} skills listed — aim for 8+")
    else:
        reasons.append("No skills section detected — missing 4 pts")

    # Certifications bonus — Fix #6: cap at 25 directly, no intermediate 27
    if sections.get("certifications", "").strip():
        bonuses.append("Certifications section present — boosts credibility")
        score = min(score + 2, 25)

    # Projects bonus
    if sections.get("projects", "").strip():
        bonuses.append("Projects section present — demonstrates hands-on work")
        score = min(score + 2, 25)

    score = min(score, 25)

    # Fix #3: sub_score for summary uses actual awarded points, not a word-count formula
    summary_sub = 5 if summary_word_count >= 30 else (2 if summary_word_count >= 10 else 0)

    return {
        "category": "structure",
        "label": "Resume Structure & Completeness",
        "score": score,
        "max": 25,
        "reasons": reasons,
        "bonuses": bonuses,
        "sub_scores": {
            "contact":    contact_score,
            "summary":    summary_sub,
            "experience": 7 if len(experience) >= 2 else (4 if experience else 0),
            "education":  4 if education else 0,
            "skills":     4 if len(skills) >= 5 else (2 if skills else 0),
        },
    }


# ══════════════════════════════════════════════════════════════════════════
#  CATEGORY 2 — EXPERIENCE QUALITY (25 pts)
# ══════════════════════════════════════════════════════════════════════════

def score_experience_quality(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sub-scores:
      Action verbs used        5
      Role clarity             5
      Bullet points format     5
      Responsibilities clarity 5
      Relevance of tasks       5
    """
    raw_text   = parsed.get("raw_text", "")
    experience = parsed.get("experience", [])
    sections   = parsed.get("sections", {})
    exp_text   = sections.get("experience", raw_text)

    score   = 0
    reasons = []
    penalties = []

    # Action verbs (5)
    strong_count = _count_strong_verbs(exp_text)
    if strong_count >= 5:
        score += 5
    elif strong_count >= 3:
        score += 3
        reasons.append(f"Only {strong_count} strong action verbs detected — use more (developed, implemented, optimized…)")
    elif strong_count >= 1:
        score += 1
        reasons.append("Very few strong action verbs — bullets sound weak")
    else:
        reasons.append("No strong action verbs found — replace with: developed, implemented, optimized, designed")

    # Weak verb penalty
    weak_count = _count_weak_phrases(exp_text)
    if weak_count >= 3:
        score = max(0, score - 3)
        penalties.append(f"Weak phrases detected ({weak_count}x): 'responsible for', 'worked on', 'handled' — replace with strong action verbs")
    elif weak_count >= 1:
        score = max(0, score - 1)
        penalties.append(f"Weak phrases found ({weak_count}x) — replace 'worked on' / 'helped' with impact-driven verbs")

    bonuses = []

    # Role clarity (5) — check if job titles + company names present
    has_clear_roles = any(
        e.get("title") and len(e.get("title", "")) > 3 and
        e.get("company") and len(e.get("company", "")) > 2
        for e in experience
    )
    if has_clear_roles:
        score += 5
        bonuses.append("Clear job titles and company names present in all roles")
    elif experience:
        score += 2
        reasons.append("Experience entries lack clear job title or company name — add both for every role")
    else:
        reasons.append("Cannot evaluate role clarity — no experience entries parsed")

    # Bullet points format (5)
    bullet_count = _count_bullets(exp_text)
    if bullet_count >= 6:
        score += 5
        bonuses.append(f"Well-formatted with bullet points ({bullet_count} detected)")
    elif bullet_count >= 3:
        score += 3
        reasons.append(f"Only {bullet_count} bullet points detected — aim for 3–5 bullets per role")
    elif bullet_count >= 1:
        score += 1
        penalties.append("Too few bullet points — format all experience duties as bullet points")
    else:
        penalties.append("No bullet points detected in experience — use bullet format for every role")

    # Responsibilities clarity (5) — minimum text per entry
    clear_entries = sum(1 for e in experience if len(" ".join(e.get("bullets", []))) > 80)
    if clear_entries >= 2:
        score += 5
        bonuses.append("Experience entries include detailed, well-described responsibilities")
    elif clear_entries == 1:
        score += 2
        reasons.append("Most experience entries lack detailed responsibilities — expand each role's description")
    else:
        reasons.append("Experience descriptions are too brief or vague — add specific tasks and outcomes per role")

    # Relevance / task description (5) — tech keywords in experience
    tech_in_exp = _count_tech_keywords(exp_text)
    if tech_in_exp >= 5:
        score += 5
        bonuses.append(f"Good technical specificity — {tech_in_exp} tools/technologies mentioned in experience")
    elif tech_in_exp >= 2:
        score += 3
        reasons.append(f"Experience mentions only {tech_in_exp} specific technologies — name the full stack you used")
    else:
        reasons.append("Experience lacks specific tools or technologies — mention languages, frameworks, and platforms used")

    # Action verbs bonus (already scored above, add bonus if excellent)
    if strong_count >= 5:
        bonuses.append(f"Strong action verb usage ({strong_count} detected) — experience bullets sound impactful")

    score = max(0, min(score, 25))

    return {
        "category": "experience",
        "label": "Experience Quality",
        "score": score,
        "max": 25,
        "reasons": reasons,
        "penalties": penalties,
        "bonuses": bonuses,
        "sub_scores": {
            "action_verbs":   min(5, strong_count),
            "role_clarity":   5 if has_clear_roles else (2 if experience else 0),
            "bullet_format":  min(5, bullet_count),
            "responsibilities": min(5, clear_entries * 2),
            "task_relevance": min(5, tech_in_exp),
        },
    }


# ══════════════════════════════════════════════════════════════════════════
#  CATEGORY 3 — SKILLS & TOOLS QUALITY (15 pts)
# ══════════════════════════════════════════════════════════════════════════

def score_skills_quality(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sub-scores:
      Skills listed clearly    5
      Tools/technologies       5
      Categorization (opt)     3
      No generic words         2
    """
    skills   = parsed.get("skills", [])
    raw_text = parsed.get("raw_text", "")
    sections = parsed.get("sections", {})
    skills_text = sections.get("skills", "")

    score   = 0
    reasons = []
    penalties = []
    bonuses = []

    # Skills listed clearly (5)
    if len(skills) >= 10:
        score += 5
        bonuses.append(f"Comprehensive skills list — {len(skills)} skills detected")
    elif len(skills) >= 6:
        score += 3
        reasons.append(f"Only {len(skills)} skills listed — aim for 10+ to improve ATS keyword coverage")
    elif len(skills) >= 2:
        score += 1
        reasons.append(f"Only {len(skills)} skills found — expand skills section significantly with specific tools and technologies")
    else:
        reasons.append("No skills section detected — add a dedicated Skills section with 10+ specific tools")

    # Tools/technologies (5)
    tech_count = _count_tech_keywords(raw_text)
    if tech_count >= 6:
        score += 5
        bonuses.append(f"Strong technical tool coverage — {tech_count} specific technologies detected")
    elif tech_count >= 3:
        score += 3
        reasons.append(f"Only {tech_count} specific tools/technologies found — add your full stack (e.g. Docker, AWS, React, PostgreSQL)")
    elif tech_count >= 1:
        score += 1
        penalties.append("Very few specific tools mentioned — recruiters scan for stack keywords; list every tool you use")
    else:
        penalties.append("No recognizable tools or technologies detected — add languages, frameworks, databases, and cloud platforms")

    # Categorization (3) — look for sub-headings like "Languages:", "Frameworks:"
    category_pattern = r"(languages|frameworks|tools|databases|cloud|testing|libraries)\s*[:\-]"
    has_categories = bool(re.search(category_pattern, skills_text, re.IGNORECASE))
    if has_categories:
        score += 3
        bonuses.append("Skills are well-organized into categories (Languages, Frameworks, Tools)")
    else:
        reasons.append("Skills not categorized — group by type (Languages:, Frameworks:, Tools:, Cloud:) for better ATS parsing")

    # No generic words (2)
    generic_count = _count_generic_skills(skills)
    if generic_count == 0:
        score += 2
        bonuses.append("No generic buzzwords — all skills are specific and technical")
    elif generic_count <= 2:
        score += 1
        penalties.append(f"{generic_count} generic skill(s) detected (e.g. 'communication', 'teamwork') — replace with specific technical skills")
    else:
        penalties.append(f"{generic_count} generic/vague skills found — remove soft-skill buzzwords and replace with specific technologies")

    score = max(0, min(score, 15))

    return {
        "category": "skills",
        "label": "Skills & Tools Quality",
        "score": score,
        "max": 15,
        "reasons": reasons,
        "penalties": penalties,
        "bonuses": bonuses,
        "sub_scores": {
            "skills_listed":    min(5, len(skills) // 2),
            "tools_tech":       min(5, tech_count),
            "categorization":   3 if has_categories else 0,
            "no_generic":       2 if generic_count == 0 else (1 if generic_count <= 2 else 0),
        },
    }


# ══════════════════════════════════════════════════════════════════════════
#  CATEGORY 4 — CONTENT STRENGTH / IMPACT (20 pts)
# ══════════════════════════════════════════════════════════════════════════

def score_content_strength(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sub-scores:
      Quantified results (numbers)  10
      Achievements mentioned         5
      Contribution clarity           5
    """
    raw_text = parsed.get("raw_text", "")
    sections = parsed.get("sections", {})
    exp_text = sections.get("experience", raw_text)

    score   = 0
    reasons = []
    penalties = []
    bonuses = []

    # Quantified results (10) — most important category
    metrics = _find_numbers_in_text(exp_text)
    unique_metrics = list(dict.fromkeys(str(m).strip() for m in metrics))

    if len(unique_metrics) >= 5:
        score += 10
        bonuses.append(f"Excellent quantification — {len(unique_metrics)} measurable results found (%, numbers, metrics)")
    elif len(unique_metrics) >= 3:
        score += 7
        reasons.append(f"Only {len(unique_metrics)} quantified results found — add more metrics such as %, $ amounts, user counts, or time saved")
    elif len(unique_metrics) >= 1:
        score += 3
        penalties.append("Very few numbers in experience — quantify your impact: e.g. 'reduced load time by 40%' or 'served 10,000 users'")
    else:
        penalties.append("No measurable achievements found — this is a critical gap; add specific numbers, percentages, or dollar values to every role")

    # Achievements mentioned (5)
    achievement_keywords = [
        "award", "recognition", "promoted", "exceeded", "top performer",
        "best", "first", "pioneer", "led", "launched", "spearheaded",
    ]
    achievement_count = sum(
        1 for kw in achievement_keywords
        if re.search(rf"\b{re.escape(kw)}\b", raw_text, re.IGNORECASE)
    )
    if achievement_count >= 3:
        score += 5
        bonuses.append("Strong achievement language detected — promotions, awards, or key contributions mentioned")
    elif achievement_count >= 1:
        score += 2
        reasons.append("Few achievements highlighted — add specific awards, promotions, or recognition you received")
    else:
        reasons.append("No achievements or standout contributions mentioned — go beyond listing duties; show what you accomplished")

    # Contribution clarity (5) — can reader tell WHAT you did and WHY it mattered?
    contribution_patterns = [
        r"\b(which|that|resulting in|leading to|enabling|allowing|helping)\b",
        r"\bso that\b",
        r"\bby\b.{5,30}\bby\b",    # "by doing X" constructs
    ]
    contribution_count = sum(
        len(re.findall(p, exp_text, re.IGNORECASE))
        for p in contribution_patterns
    )
    if contribution_count >= 4:
        score += 5
        bonuses.append("Clear outcome/impact context throughout — bullets explain what you did AND why it mattered")
    elif contribution_count >= 2:
        score += 3
        reasons.append("Contribution context is thin — for each bullet, explain the outcome or business impact of your work")
    else:
        reasons.append("Bullets describe tasks only, not outcomes — add impact context: e.g. 'resulting in 20% cost reduction' or 'enabling team to ship 2x faster'")

    score = max(0, min(score, 20))

    return {
        "category": "content",
        "label": "Content Strength & Impact",
        "score": score,
        "max": 20,
        "reasons": reasons,
        "penalties": penalties,
        "bonuses": bonuses,
        "sample_metrics": unique_metrics[:5],
        "sub_scores": {
            "quantified_results":  min(10, len(unique_metrics) * 2),
            "achievements":        min(5, achievement_count * 1),
            "contribution_clarity": min(5, contribution_count),
        },
    }


# ══════════════════════════════════════════════════════════════════════════
#  CATEGORY 5 — READABILITY & FORMATTING (15 pts)
# ══════════════════════════════════════════════════════════════════════════

def score_readability(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sub-scores:
      Grammar (heuristic)   5
      Bullet structure       3
      Concise writing        3
      No repetition          2
      Proper spacing         2
    """
    raw_text = parsed.get("raw_text", "")

    score   = 0
    reasons = []
    penalties = []
    bonuses = []

    # Grammar heuristic (5) — basic formatting checks
    grammar_issues = 0
    if re.search(r"  +", raw_text):                grammar_issues += 1  # double spaces
    if raw_text.count("(") != raw_text.count(")"):  grammar_issues += 1  # unmatched parens
    if re.search(r"[,\.]{2,}", raw_text):           grammar_issues += 1  # double punctuation
    if re.search(r"\bi\b", raw_text):               grammar_issues += 1  # lowercase 'i'
    # Fix #4: only flag ALL-CAPS as an issue when it appears 4+ times in running text
    # (section headings like EXPERIENCE, EDUCATION are legitimate; flagging GOOGLE/AWS is a false positive)
    excessive_caps = re.findall(r"\b[A-Z]{5,}\b", raw_text)
    if len(excessive_caps) > 4:
        grammar_issues += 1

    grammar_score = max(0, 5 - grammar_issues)
    score += grammar_score
    if grammar_issues == 0:
        bonuses.append("No grammar or formatting issues detected — clean presentation")
    elif grammar_issues >= 2:
        reasons.append(f"{grammar_issues} formatting issues detected — check for double spaces, unmatched parentheses, and punctuation")

    # Bullet structure (3)
    bullet_count = _count_bullets(raw_text)
    if bullet_count >= 8:
        score += 3
        bonuses.append(f"Excellent bullet structure — {bullet_count} well-formatted bullets across the resume")
    elif bullet_count >= 4:
        score += 2
        reasons.append(f"Only {bullet_count} bullet points — format more content as bullets (aim for 8+)")
    elif bullet_count >= 1:
        score += 1
        reasons.append("Minimal bullet usage — long paragraphs are harder for ATS to parse; convert to bullet points")
    else:
        reasons.append("No bullet points found — paragraphs are ATS-unfriendly; use bullet format throughout")

    # Concise writing (3) — average sentence length
    avg_len = _avg_sentence_length(raw_text)
    if avg_len <= 20:
        score += 3
        bonuses.append("Concise, scannable writing style — average sentence length is within the ideal range")
    elif avg_len <= 30:
        score += 2
        reasons.append("Some sentences are long — trim bullets to under 20 words each for better readability")
    else:
        score += 0
        penalties.append("Sentences/bullets are too long on average — be more concise; each bullet should be one clear action + outcome")

    # No repetition (2)
    if not _has_repeated_phrases(raw_text, threshold=4):
        score += 2
        bonuses.append("Good vocabulary variety — no repeated phrases detected")
    else:
        penalties.append("Repeated phrases detected — diversify word choice to avoid sounding formulaic")

    # Proper spacing / structure (2) — section headings detectable
    section_heading_count = len(re.findall(
        r"^(experience|education|skills|summary|projects|certifications|awards)\s*$",
        raw_text, re.IGNORECASE | re.MULTILINE
    ))
    if section_heading_count >= 3:
        score += 2
        bonuses.append(f"Well-structured section headings — {section_heading_count} standard sections clearly separated")
    else:
        reasons.append("Section headings may not be clearly separated — place each heading (Experience, Education, Skills) on its own line")

    score = max(0, min(score, 15))

    return {
        "category": "readability",
        "label": "Readability & Formatting",
        "score": score,
        "max": 15,
        "reasons": reasons,
        "penalties": penalties,
        "bonuses": bonuses,
        "sub_scores": {
            "grammar":       grammar_score,
            "bullet_structure": min(3, bullet_count // 3),
            "concise":       3 if avg_len <= 20 else (2 if avg_len <= 30 else 0),
            "no_repetition": 2 if not _has_repeated_phrases(raw_text) else 0,
            "spacing":       2 if section_heading_count >= 3 else 0,
        },
    }


# ══════════════════════════════════════════════════════════════════════════
#  FINAL AGGREGATION
# ══════════════════════════════════════════════════════════════════════════

def run_rule_based_scoring(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run all 5 category scorers and return aggregated result.
    Returns dict with individual category results + total rule score.
    """
    structure   = score_structure(parsed)
    experience  = score_experience_quality(parsed)
    skills      = score_skills_quality(parsed)
    content     = score_content_strength(parsed)
    readability = score_readability(parsed)

    categories = [structure, experience, skills, content, readability]
    rule_total = sum(c["score"] for c in categories)

    # Flat breakdown for response
    breakdown = {
        "structure":   structure["score"],
        "experience":  experience["score"],
        "skills":      skills["score"],
        "content":     content["score"],
        "readability": readability["score"],
    }

    # All reasons combined (labelled by category)
    all_reasons = []
    all_penalties = []
    for cat in categories:
        for r in cat.get("reasons", []):
            all_reasons.append(f"[{cat['label']}] {r}")
        for p in cat.get("penalties", []):
            all_penalties.append(f"[{cat['label']}] {p}")

    return {
        "rule_score":   rule_total,           # 0–100
        "breakdown":    breakdown,
        "categories":   categories,           # full detail per category
        "all_reasons":  all_reasons,
        "all_penalties": all_penalties,
    }


def apply_hybrid_formula(rule_score: float, llm_score: float) -> float:
    """Final Score = Rule × 0.7 + LLM × 0.3"""
    final = (rule_score * 0.7) + (llm_score * 0.3)
    return round(min(100.0, max(0.0, final)), 1)


def score_to_grade(score: float) -> str:
    if score >= 85: return "A"
    if score >= 70: return "B"
    if score >= 55: return "C"
    if score >= 40: return "D"
    return "F"
