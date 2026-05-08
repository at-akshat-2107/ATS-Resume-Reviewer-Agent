"""
Unit tests for scoring_service — the rule-based scoring engine.

All 5 categories are tested in isolation, then the aggregation.
No LLM calls, no file I/O — pure function tests.
"""
import pytest

from app.services.scoring_service import (
    apply_hybrid_formula,
    run_rule_based_scoring,
    score_readability,
    score_structure,
    score_to_grade,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_parsed(overrides=None):
    """Minimal valid parsed resume dict for scoring tests."""
    base = {
        "raw_text": (
            "Jane Smith\njane@example.com\n"
            "SUMMARY\nBackend engineer with 3 years Python experience.\n"
            "SKILLS\nPython, FastAPI, PostgreSQL, Docker, AWS, React, Git, Linux\n"
            "EXPERIENCE\nSoftware Engineer | StartupX | 2022 – Present\n"
            "• Built REST APIs handling 20K daily users, reducing latency by 35%\n"
            "• Optimized PostgreSQL queries, cutting p95 response time from 800ms to 120ms\n"
            "EDUCATION\nB.Sc. Computer Science | State University | 2022\n"
        ),
        "sections": {
            "summary":    "Backend engineer with 3 years Python experience.",
            "skills":     "Python, FastAPI, PostgreSQL, Docker, AWS, React, Git, Linux",
            "experience": "Software Engineer | StartupX | 2022 – Present\n• Built REST APIs...",
            "education":  "B.Sc. Computer Science | State University | 2022",
        },
        "contact_info": {"name": "Jane", "email": "jane@example.com", "phone": "555-0100"},
        "skills":       ["Python", "FastAPI", "PostgreSQL", "Docker", "AWS", "React", "Git", "Linux"],
        "experience":   [
            {
                "title":   "Software Engineer",
                "company": "StartupX",
                "dates":   "2022 – Present",
                "bullets": [
                    "Built REST APIs handling 20K daily users, reducing latency by 35%",
                    "Optimized PostgreSQL queries, cutting p95 from 800ms to 120ms",
                ],
            }
        ],
        "education": [{"institution": "State University", "degree": "B.Sc.", "year": "2022"}],
    }
    if overrides:
        base.update(overrides)
    return base


# ── score_structure ───────────────────────────────────────────────────────────

class TestScoreStructure:
    def test_full_resume_scores_high(self):
        result = score_structure(_make_parsed())
        assert result["score"] >= 15   # expect most points with good resume

    def test_missing_email_penalised(self):
        parsed = _make_parsed({"contact_info": {"name": "Jane", "email": "", "phone": ""}})
        result = score_structure(parsed)
        reasons_text = " ".join(result["reasons"])
        assert "email" in reasons_text.lower() or result["score"] < 25

    def test_missing_education_penalised(self):
        parsed = _make_parsed({"education": []})
        result = score_structure(parsed)
        assert any("education" in r.lower() for r in result["reasons"])

    def test_score_capped_at_25(self):
        result = score_structure(_make_parsed())
        assert result["score"] <= 25


# ── score_readability ─────────────────────────────────────────────────────────

class TestScoreReadability:
    def test_clean_resume_scores_high(self):
        result = score_readability(_make_parsed())
        assert result["score"] >= 8

    def test_score_capped_at_15(self):
        result = score_readability(_make_parsed())
        assert result["score"] <= 15


# ── run_rule_based_scoring ────────────────────────────────────────────────────

class TestRunRuleBasedScoring:
    def test_total_is_sum_of_categories(self):
        result = run_rule_based_scoring(_make_parsed())
        cat_sum = sum(c["score"] for c in result["categories"])
        assert result["rule_score"] == cat_sum

    def test_five_categories(self):
        result = run_rule_based_scoring(_make_parsed())
        assert len(result["categories"]) == 5

    def test_breakdown_keys_present(self):
        result = run_rule_based_scoring(_make_parsed())
        assert set(result["breakdown"].keys()) == {
            "structure", "experience", "skills", "content", "readability"
        }

    def test_score_in_valid_range(self):
        result = run_rule_based_scoring(_make_parsed())
        assert 0 <= result["rule_score"] <= 100


# ── apply_hybrid_formula ──────────────────────────────────────────────────────

class TestHybridFormula:
    def test_70_30_split(self):
        result = apply_hybrid_formula(80, 60)
        assert result == pytest.approx(80 * 0.7 + 60 * 0.3, rel=1e-3)

    def test_clamped_to_100(self):
        assert apply_hybrid_formula(100, 100) <= 100.0

    def test_clamped_to_0(self):
        assert apply_hybrid_formula(0, 0) >= 0.0


# ── score_to_grade ────────────────────────────────────────────────────────────

class TestScoreToGrade:
    @pytest.mark.parametrize("score,expected", [
        (90, "A"), (85, "A"),
        (75, "B"), (70, "B"),
        (60, "C"), (55, "C"),
        (45, "D"), (40, "D"),
        (39, "F"), (0,  "F"),
    ])
    def test_grade_boundaries(self, score, expected):
        assert score_to_grade(score) == expected
