"""
ATSPipeline — coordinates all 5 agents in sequence.

Responsibilities
────────────────
• Execute agents in the correct order
• Pass typed Pydantic models between agents (no raw dicts)
• Short-circuit agents 2 & 3 when no JD is provided
• Capture wall-clock time for the entire run
• Surface a single PipelineError wrapping any agent failure

Agents run in this order:
  1. ParserAgent        — always
  2. JDAnalyzerAgent    — only when has_jd
  3. GapAnalysisAgent   — only when has_jd
  4. ATSScorerAgent     — always
  5. ImprovementAgent   — always
"""
import time
from typing import Protocol

from app.core.exceptions import PipelineError
from app.core.logging import get_logger
from app.pipeline.models import (
    GapAnalysis,
    ImprovementResult,
    JDAnalysis,
    ATSScore,
    ParsedResume,
    PipelineRequest,
    PipelineResult,
)

logger = get_logger(__name__)


# ── Agent Protocols ───────────────────────────────────────────────────────────
# Using Protocol instead of ABC lets us inject fakes/mocks in tests
# without the agents needing to know about the protocol.

class IParserAgent(Protocol):
    def run(self, file_path: str) -> ParsedResume: ...

class IJDAnalyzerAgent(Protocol):
    def run(self, job_description: str) -> JDAnalysis: ...

class IGapAnalysisAgent(Protocol):
    def run(self, resume: ParsedResume, jd: JDAnalysis) -> GapAnalysis: ...

class IATSScorerAgent(Protocol):
    def run(self, resume: ParsedResume, gap_analysis: "GapAnalysis | None" = None) -> ATSScore: ...

class IImprovementAgent(Protocol):
    def run(
        self,
        resume: ParsedResume,
        job_description: str,
        gap_analysis: GapAnalysis | None,
    ) -> ImprovementResult: ...


# ── Pipeline ──────────────────────────────────────────────────────────────────

class ATSPipeline:
    """
    Stateless pipeline orchestrator.
    One instance per process, shared across all requests via DI.
    """

    def __init__(
        self,
        parser:       IParserAgent,
        jd_analyzer:  IJDAnalyzerAgent,
        gap_analyzer: IGapAnalysisAgent,
        scorer:       IATSScorerAgent,
        improver:     IImprovementAgent,
    ) -> None:
        self._parser      = parser
        self._jd_analyzer = jd_analyzer
        self._gap_analyzer = gap_analyzer
        self._scorer      = scorer
        self._improver    = improver

    def run(self, request: PipelineRequest) -> PipelineResult:
        """
        Execute the full pipeline and return a typed PipelineResult.
        Raises PipelineError on any unrecoverable agent failure.
        """
        t0  = time.perf_counter()
        rid = request.request_id
        logger.info(f"[Pipeline:{rid}] start | has_jd={request.has_jd}")

        try:
            # ── Agent 1: Parse ────────────────────────────────────────────────
            logger.info(f"[Pipeline:{rid}] Agent 1 — Parser")
            parsed: ParsedResume = self._parser.run(request.resume_path)

            # ── Agents 2 & 3: JD + Gap (conditional) ─────────────────────────
            jd_analysis:  JDAnalysis  | None = None
            gap_analysis: GapAnalysis | None = None

            if request.has_jd:
                logger.info(f"[Pipeline:{rid}] Agent 2 — JD Analyzer")
                jd_analysis = self._jd_analyzer.run(request.job_description)

                logger.info(f"[Pipeline:{rid}] Agent 3 — Gap Analysis")
                gap_analysis = self._gap_analyzer.run(parsed, jd_analysis)

            # ── Agent 4: Score ────────────────────────────────────────────────
            logger.info(f"[Pipeline:{rid}] Agent 4 — BRD ATS Scorer")
            ats_score: ATSScore = self._scorer.run(parsed, gap_analysis)

            # ── Agent 5: Improve ──────────────────────────────────────────────
            logger.info(f"[Pipeline:{rid}] Agent 5 — Improvement Agent")
            improvement: ImprovementResult = self._improver.run(
                parsed,
                job_description=request.job_description,
                gap_analysis=gap_analysis,
            )

            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            logger.info(
                f"[Pipeline:{rid}] complete | "
                f"score={ats_score.overall_score} grade={ats_score.grade} | "
                f"{elapsed_ms}ms"
            )

            return PipelineResult(
                request_id         = rid,
                ats_score          = ats_score,
                improvement        = improvement,
                jd_analysis        = jd_analysis,
                gap_analysis       = gap_analysis,
                processing_time_ms = elapsed_ms,
            )

        except PipelineError:
            raise
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            logger.error(
                f"[Pipeline:{rid}] FAILED after {elapsed_ms}ms: {exc!r}",
                exc_info=True,
            )
            raise PipelineError(f"Pipeline failed: {exc}") from exc
