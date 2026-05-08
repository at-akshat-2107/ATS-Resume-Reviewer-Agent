"""
Basic unit tests for agents (no LLM calls — use mocks).
Run: pytest backend/tests/ -v
"""
import pytest
from app.services.keyword_service import (
    extract_keywords_from_jd,
    match_keywords,
    keyword_match_rate,
    detect_weak_verbs,
    detect_strong_verbs,
)
from app.services.scoring_service import (
    score_contact_section,
    score_summary_section,
    score_to_grade,
    calculate_overall_score,
)
from app.utils.text_cleaner import (
    clean_text,
    extract_emails,
    extract_phones,
    tokenize,
)


# ── text_cleaner ─────────────────────────────────────────────────────────────

def test_clean_text_removes_extra_whitespace():
    raw = "Hello    World\n\n\n\nFoo"
    cleaned = clean_text(raw)
    assert "    " not in cleaned
    assert cleaned.count("\n") <= 2


def test_extract_emails():
    text = "Contact: john.doe@example.com or admin@company.org"
    emails = extract_emails(text)
    assert "john.doe@example.com" in emails
    assert "admin@company.org" in emails


def test_extract_phones():
    text = "Call me at 555-123-4567 or +1 800 555 1234"
    phones = extract_phones(text)
    assert len(phones) >= 1


def test_tokenize():
    tokens = tokenize("Python FastAPI React TypeScript")
    assert "python" in tokens
    assert "fastapi" in tokens


# ── keyword_service ──────────────────────────────────────────────────────────

def test_extract_keywords_from_jd():
    jd = "We need a Python developer with experience in FastAPI, Docker, and PostgreSQL."
    keywords = extract_keywords_from_jd(jd)
    assert "python" in keywords
    assert "docker" in keywords


def test_match_keywords():
    resume = "I have experience with Python, Docker, and React."
    jd_kws = ["python", "docker", "kubernetes", "react"]
    matched, missing = match_keywords(resume, jd_kws)
    assert "python" in matched
    assert "kubernetes" in missing


def test_keyword_match_rate():
    matched = ["python", "docker"]
    total = ["python", "docker", "kubernetes"]
    rate = keyword_match_rate(matched, total)
    assert rate == pytest.approx(66.7, abs=0.1)


def test_detect_weak_verbs():
    text = "I helped the team and assisted with tasks."
    weak = detect_weak_verbs(text)
    assert "helped" in weak or "assisted" in weak


def test_detect_strong_verbs():
    text = "Led a team of 5 engineers. Built and deployed microservices."
    strong = detect_strong_verbs(text)
    assert "led" in strong or "built" in strong


# ── scoring_service ───────────────────────────────────────────────────────────

def test_score_contact_complete():
    contact = {
        "email": "test@example.com",
        "phone": "555-1234",
        "linkedin": "linkedin.com/in/test",
        "github": "github.com/test",
    }
    result = score_contact_section(contact)
    assert result["score"] == 100


def test_score_contact_missing_email():
    contact = {"email": None, "phone": "555-1234", "linkedin": None, "github": None}
    result = score_contact_section(contact)
    assert result["score"] < 100


def test_score_summary_empty():
    result = score_summary_section("")
    assert result["score"] == 0


def test_score_summary_good():
    summary = "Experienced Python developer with 5+ years building scalable APIs. Led teams of 8 engineers. Optimized system performance by 40%."
    result = score_summary_section(summary)
    assert result["score"] >= 60


def test_score_to_grade():
    assert score_to_grade(90) == "A"
    assert score_to_grade(75) == "B"
    assert score_to_grade(60) == "C"
    assert score_to_grade(45) == "D"
    assert score_to_grade(20) == "F"


def test_calculate_overall_score():
    sections = [
        {"section": "Contact Information", "score": 100, "max_score": 100},
        {"section": "Professional Summary", "score": 80, "max_score": 100},
        {"section": "Skills", "score": 70, "max_score": 100},
        {"section": "Work Experience", "score": 60, "max_score": 100},
        {"section": "Education", "score": 90, "max_score": 100},
    ]
    score = calculate_overall_score(sections)
    assert 0 <= score <= 100
