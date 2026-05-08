"""
Application exception hierarchy.

Every domain-specific error inherits from ATSError so callers can
catch the full family with a single except clause when needed, while
still being able to target specific failure modes precisely.

    ATSError
    ├── FileValidationError   — bad upload (wrong type, too large, corrupted)
    ├── PDFParseError         — text could not be extracted from the PDF
    ├── LLMError              — Groq API failure after all retries
    │   └── LLMRateLimitError — specifically rate-limited
    ├── AgentError            — any agent failed during pipeline run
    │   ├── ParserError
    │   ├── JDAnalyzerError
    │   ├── GapAnalysisError
    │   ├── ScorerError
    │   ├── ImprovementError
    │   └── RewriterError
    ├── PipelineError         — orchestrator-level failure
    └── DatabaseError         — repository / persistence failure
"""
from http import HTTPStatus


class ATSError(Exception):
    """Base exception for all application errors."""

    http_status: int = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code: str = "ATS_ERROR"

    def __init__(self, message: str, detail: str | None = None):
        super().__init__(message)
        self.message = message
        self.detail = detail or message


# ── File / PDF ────────────────────────────────────────────────────────────────

class FileValidationError(ATSError):
    """Raised when the uploaded file fails any validation check."""
    http_status = HTTPStatus.UNPROCESSABLE_ENTITY
    error_code = "FILE_VALIDATION_ERROR"


class PDFParseError(ATSError):
    """Raised when text cannot be extracted from a (valid) PDF."""
    http_status = HTTPStatus.UNPROCESSABLE_ENTITY
    error_code = "PDF_PARSE_ERROR"


# ── LLM ──────────────────────────────────────────────────────────────────────

class LLMError(ATSError):
    """LLM call failed permanently (after retries)."""
    http_status = HTTPStatus.SERVICE_UNAVAILABLE
    error_code = "LLM_ERROR"


class LLMRateLimitError(LLMError):
    """LLM provider rate limit exhausted."""
    error_code = "LLM_RATE_LIMIT"


# ── Agents ────────────────────────────────────────────────────────────────────

class AgentError(ATSError):
    """An agent in the pipeline raised an unrecoverable error."""
    http_status = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code = "AGENT_ERROR"


class ParserError(AgentError):
    error_code = "PARSER_ERROR"


class JDAnalyzerError(AgentError):
    error_code = "JD_ANALYZER_ERROR"


class GapAnalysisError(AgentError):
    error_code = "GAP_ANALYSIS_ERROR"


class ScorerError(AgentError):
    error_code = "SCORER_ERROR"


class ImprovementError(AgentError):
    error_code = "IMPROVEMENT_ERROR"


class RewriterError(AgentError):
    error_code = "REWRITER_ERROR"


# ── Orchestration ─────────────────────────────────────────────────────────────

class PipelineError(ATSError):
    """Orchestrator-level failure wrapping an underlying agent error."""
    http_status = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code = "PIPELINE_ERROR"


# ── Persistence ───────────────────────────────────────────────────────────────

class DatabaseError(ATSError):
    """Repository / persistence operation failed."""
    http_status = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code = "DATABASE_ERROR"
