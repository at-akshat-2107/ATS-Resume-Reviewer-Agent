"""
FastAPI dependency injection — everything the route handlers need.

All expensive objects (LLM client, pipeline, repository) are created
once per process via module-level singletons, then injected by FastAPI's
Depends() mechanism.  This guarantees:

  • Zero overhead on hot paths (no constructor per request)
  • Testability: swap implementations in test fixtures
  • No hidden global state in agents / services

Usage:
    @router.post("/score")
    async def score(
        pipeline: ATSPipeline              = Depends(get_pipeline),
        repo:     AnalysisRepository       = Depends(get_repository),
        settings: Settings                 = Depends(get_settings_dep),
    ):
        ...
"""
from functools import lru_cache

from app.agents.brd_ats_agent import BRDATSScorerAgent
from app.agents.gap_analysis_agent import GapAnalysisAgent
from app.agents.improvement_agent import ImprovementAgent
from app.agents.jd_analyzer_agent import JDAnalyzerAgent
from app.agents.parser_agent import ParserAgent
from app.core.config import Settings, get_settings
from app.infrastructure.database.repository import AnalysisRepository
from app.infrastructure.llm.client import LLMClient
from app.pipeline.orchestrator import ATSPipeline


@lru_cache(maxsize=1)
def get_llm_client() -> LLMClient:
    """
    Shared LLM client — created once, reused across all requests.
    lru_cache(1) turns this into a process-level singleton.
    """
    cfg = get_settings()
    return LLMClient(
        api_key     = cfg.groq_api_key,
        model       = cfg.llm_model,
        temperature = cfg.llm_temperature,
        max_tokens  = cfg.llm_max_tokens,
        max_retries = cfg.llm_max_retries,
    )


@lru_cache(maxsize=1)
def get_pipeline() -> ATSPipeline:
    """
    Fully-wired pipeline — agents share the single LLM client.
    Created once at first call, reused for the process lifetime.
    """
    llm = get_llm_client()
    return ATSPipeline(
        parser       = ParserAgent(),           # no LLM needed
        jd_analyzer  = JDAnalyzerAgent(llm),
        gap_analyzer = GapAnalysisAgent(),      # no LLM needed
        scorer       = BRDATSScorerAgent(llm),
        improver     = ImprovementAgent(llm),
    )


@lru_cache(maxsize=1)
def get_repository() -> AnalysisRepository:
    """SQLite repository — one connection manager per process."""
    cfg = get_settings()
    # Extract path from sqlite:///./path style URL
    db_path = cfg.database_url.replace("sqlite:///", "").replace("sqlite://", "")
    return AnalysisRepository(db_path)


# FastAPI-compatible Depends callables
# (lru_cache functions work directly as Depends targets,
#  but these aliases make intent explicit)

def get_settings_dep() -> Settings:
    return get_settings()
