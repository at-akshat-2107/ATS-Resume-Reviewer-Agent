"""
Unit tests for pipeline Pydantic models.

Validates that the typed models correctly construct, reject invalid data,
and that AnalysisResponse.from_pipeline_result() assembles the API payload.
"""
import pytest
from pydantic import ValidationError

from app.pipeline.models import (
    AnalysisResponse,
    ATSScore,
    GapAnalysis,
    ImprovementResult,
    JDAnalysis,
    PipelineRequest,
    PipelineResult,
    ScoreBreakdown,
)


# ── PipelineRequest ───────────────────────────────────────────────────────────

class TestPipelineRequest:
    def test_has_jd_true_when_jd_provided(self):
        req = PipelineRequest(resume_path="/tmp/a.pdf", job_description="Python developer", request_id="x")
        assert req.has_jd is True

    def test_has_jd_false_when_empty(self):
        req = PipelineRequest(resume_path="/tmp/a.pdf", job_description="   ", request_id="x")
        assert req.has_jd is False

    def test_has_jd_false_when_absent(self):
        req = PipelineRequest(resume_path="/tmp/a.pdf", request_id="x")
        assert req.has_jd is False


# ── JDAnalysis ────────────────────────────────────────────────────────────────

class TestJDAnalysis:
    def test_empty_factory(self):
        jd = JDAnalysis.empty()
        assert jd.required_skills == []
        assert jd.all_keywords == []
        assert jd.role_level == "not_specified"

    def test_valid_construction(self):
        jd = JDAnalysis(
            required_skills=["Python", "FastAPI"],
            role_level="senior",
            domain="backend",
        )
        assert jd.role_level == "senior"


# ── GapAnalysis ───────────────────────────────────────────────────────────────

class TestGapAnalysis:
    def test_empty_factory(self):
        gap = GapAnalysis.empty()
        assert gap.match_rate == 0.0
        assert gap.keyword_score == 0.0

    def test_valid_data(self):
        gap = GapAnalysis(
            matched_keywords=["python", "aws"],
            missing_keywords=["kubernetes"],
            match_rate=66.7,
            keyword_score=70.0,
        )
        assert len(gap.matched_keywords) == 2


# ── AnalysisResponse.from_pipeline_result ────────────────────────────────────

class TestAnalysisResponse:
    def _make_result(self) -> PipelineResult:
        score = ATSScore(
            overall_score=75.0,
            rule_score=72.0,
            llm_score=82.0,
            llm_available=True,
            grade="B",
            breakdown=ScoreBreakdown(
                structure=20, experience=18, skills=12, content=14, readability=10
            ),
        )
        improvement = ImprovementResult(overall_feedback="Good resume overall.")
        return PipelineResult(
            request_id="test-123",
            ats_score=score,
            improvement=improvement,
        )

    def test_basic_fields(self):
        result   = self._make_result()
        response = AnalysisResponse.from_pipeline_result(result)
        assert response.score == 75.0
        assert response.grade == "B"
        assert response.request_id == "test-123"

    def test_empty_gap_when_no_jd(self):
        result   = self._make_result()
        response = AnalysisResponse.from_pipeline_result(result)
        assert response.matched_keywords == []
        assert response.keyword_match_rate == 0.0
        assert response.jd_role_level == "not_specified"

    def test_gap_data_populated_when_present(self):
        result = self._make_result()
        result.gap_analysis = GapAnalysis(
            matched_keywords=["python"],
            missing_keywords=["kubernetes"],
            match_rate=50.0,
            keyword_score=55.0,
        )
        result.jd_analysis = JDAnalysis(role_level="senior", domain="backend")
        response = AnalysisResponse.from_pipeline_result(result)
        assert response.keyword_match_rate == 50.0
        assert response.jd_role_level == "senior"
        assert "kubernetes" in response.missing_keywords
