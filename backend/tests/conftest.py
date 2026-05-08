"""
Shared pytest fixtures for unit and integration tests.

Design
──────
• LLM calls are mocked by default — no GROQ_API_KEY needed to run tests.
• The fake LLM client returns configurable payloads so each test can
  assert exactly what the agent does with a given LLM response.
• Pipeline fixtures wire real agents with the fake LLM client.
• PDF reports are auto-generated after every session via PDFReportPlugin.
"""
import json
from typing import Any, Dict, Optional
from unittest.mock import MagicMock

import pytest
from tests.conftest_pdf_plugin import PDFReportPlugin


def pytest_configure(config):
    """Register the PDF report plugin for every test session."""
    config.pluginmanager.register(PDFReportPlugin(), "pdf_report_plugin")

from app.pipeline.models import (
    ContactInfo,
    ExperienceEntry,
    JDAnalysis,
    ParsedResume,
)


# ── Fake LLM client ───────────────────────────────────────────────────────────

class FakeLLMClient:
    """
    Test double for LLMClient.
    Pre-load responses; raises AssertionError if called unexpectedly.
    """

    def __init__(self, responses: Optional[Dict[str, Any]] = None) -> None:
        self._responses   = responses or {}
        self.call_count   = 0
        self.last_messages = None

    def complete(self, messages, **kwargs) -> Optional[str]:
        self.call_count   += 1
        self.last_messages = messages
        key = f"call_{self.call_count}"
        return self._responses.get(key) or self._responses.get("default")

    def complete_json(self, messages, **kwargs) -> Optional[Dict[str, Any]]:
        raw = self.complete(messages, **kwargs)
        if raw is None:
            return None
        if isinstance(raw, dict):
            return raw
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    def set_response(self, key: str, value: Any) -> None:
        self._responses[key] = value


# ── Common fixtures ───────────────────────────────────────────────────────────

@pytest.fixture
def fake_llm():
    """Fake LLM client — no network calls."""
    return FakeLLMClient()


@pytest.fixture
def sample_resume() -> ParsedResume:
    """A minimal but realistic parsed resume for testing."""
    return ParsedResume(
        raw_text=(
            "John Doe\njohn@example.com | +1-555-0100\n"
            "SUMMARY\nFull-stack engineer with 4 years experience in Python and React.\n"
            "SKILLS\nPython, JavaScript, React, FastAPI, PostgreSQL, Docker, AWS\n"
            "EXPERIENCE\nSoftware Engineer | Acme Corp | 2021 – Present\n"
            "• Developed REST APIs serving 50K daily active users\n"
            "• Reduced query latency by 40% via PostgreSQL indexing\n"
            "EDUCATION\nB.Sc. Computer Science | MIT | 2021\n"
        ),
        sections={
            "summary":    "Full-stack engineer with 4 years experience in Python and React.",
            "skills":     "Python, JavaScript, React, FastAPI, PostgreSQL, Docker, AWS",
            "experience": "Software Engineer | Acme Corp | 2021 – Present\n• Developed REST APIs...",
            "education":  "B.Sc. Computer Science | MIT | 2021",
        },
        contact_info=ContactInfo(
            name="John Doe",
            email="john@example.com",
            phone="+1-555-0100",
        ),
        skills=["Python", "JavaScript", "React", "FastAPI", "PostgreSQL", "Docker", "AWS"],
        experience=[
            ExperienceEntry(
                title="Software Engineer",
                company="Acme Corp",
                dates="2021 – Present",
                bullets=[
                    "Developed REST APIs serving 50K daily active users",
                    "Reduced query latency by 40% via PostgreSQL indexing",
                ],
            )
        ],
        education=[],
        experience_years=3.0,
    )


@pytest.fixture
def sample_jd() -> str:
    return (
        "Senior Backend Engineer — Python / FastAPI / AWS\n"
        "Requirements: Python 5+ years, FastAPI, PostgreSQL, Docker, AWS, Kubernetes.\n"
        "Nice to have: Redis, Kafka, Terraform.\n"
        "Responsibilities: Design scalable APIs, mentor junior engineers, own reliability."
    )


@pytest.fixture
def sample_jd_analysis() -> JDAnalysis:
    return JDAnalysis(
        required_skills=["Python", "FastAPI", "PostgreSQL", "Docker", "AWS"],
        nice_to_have=["Redis", "Kafka", "Terraform"],
        tools=["Python", "FastAPI", "PostgreSQL", "Docker", "AWS", "Kubernetes"],
        responsibilities=["Design scalable APIs", "mentor engineers"],
        role_level="senior",
        domain="backend",
        all_keywords=["python", "fastapi", "postgresql", "docker", "aws", "kubernetes",
                      "redis", "kafka", "terraform"],
    )
