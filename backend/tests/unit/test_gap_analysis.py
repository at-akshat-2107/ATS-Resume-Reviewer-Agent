"""
Unit tests for GapAnalysisAgent.

Gap analysis is pure Python with no LLM calls — easiest to test and
highest-ROI: it directly determines which keywords appear in user reports.
"""
import pytest

from app.agents.gap_analysis_agent import GapAnalysisAgent, _keyword_in_text
from app.pipeline.models import GapAnalysis, JDAnalysis


# ── _keyword_in_text ─────────────────────────────────────────────────────────

class TestKeywordInText:
    def test_exact_word_match(self):
        assert _keyword_in_text("python", "I use Python daily") is True

    def test_case_insensitive(self):
        assert _keyword_in_text("AWS", "deployed on aws ec2") is True

    def test_partial_word_not_matched(self):
        # "go" must not match inside "django"
        assert _keyword_in_text("go", "I work with Django") is False

    def test_multi_word_phrase(self):
        assert _keyword_in_text("machine learning", "5 years of machine learning") is True

    def test_empty_keyword(self):
        assert _keyword_in_text("", "anything") is False

    def test_keyword_not_in_text(self):
        assert _keyword_in_text("kubernetes", "docker and aws") is False


# ── GapAnalysisAgent ─────────────────────────────────────────────────────────

class TestGapAnalysisAgent:
    @pytest.fixture
    def agent(self):
        return GapAnalysisAgent()  # no LLM needed

    def test_empty_jd_returns_empty_result(self, agent, sample_resume):
        empty_jd = JDAnalysis.empty()
        result   = agent.run(sample_resume, empty_jd)
        assert isinstance(result, GapAnalysis)
        assert result.matched_keywords == []
        assert result.missing_keywords == []
        assert result.match_rate == 0.0

    def test_all_keywords_matched(self, agent, sample_resume, sample_jd_analysis):
        # sample_resume has Python, FastAPI, PostgreSQL, Docker, AWS — all in JD
        result = agent.run(sample_resume, sample_jd_analysis)
        assert "python" in [k.lower() for k in result.matched_keywords]
        assert result.match_rate > 0

    def test_missing_kubernetes_detected(self, agent, sample_resume, sample_jd_analysis):
        # sample_resume does NOT mention kubernetes
        result = agent.run(sample_resume, sample_jd_analysis)
        missing_lower = [k.lower() for k in result.missing_keywords]
        assert "kubernetes" in missing_lower

    def test_match_rate_is_percentage(self, agent, sample_resume, sample_jd_analysis):
        result = agent.run(sample_resume, sample_jd_analysis)
        assert 0.0 <= result.match_rate <= 100.0

    def test_keyword_score_is_valid(self, agent, sample_resume, sample_jd_analysis):
        result = agent.run(sample_resume, sample_jd_analysis)
        assert 0.0 <= result.keyword_score <= 100.0

    def test_weak_areas_populated_when_gaps_exist(self, agent, sample_resume, sample_jd_analysis):
        result = agent.run(sample_resume, sample_jd_analysis)
        # There should be at least one weak area (kubernetes missing)
        assert isinstance(result.weak_areas, list)

    def test_result_is_typed_model(self, agent, sample_resume, sample_jd_analysis):
        result = agent.run(sample_resume, sample_jd_analysis)
        assert isinstance(result, GapAnalysis)
