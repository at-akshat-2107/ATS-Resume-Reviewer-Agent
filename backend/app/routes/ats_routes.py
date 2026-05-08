from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.agents.ats_agent import run_ats_agent
from app.database import get_resume_by_id, save_ats_result, get_ats_result_by_resume
from app.models.request_models import ATSScoreRequest
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/ats", tags=["ATS Scoring"])


@router.post("/score", summary="Run ATS scoring on a resume")
async def score_resume(request: ATSScoreRequest):
    """
    Calculate ATS score for an uploaded resume.

    - Runs rule-based scoring across all sections
    - Calls LLaMA 3.3 for qualitative evaluation (XAI)
    - Returns score, breakdown, reasons, and suggestions

    If job_description is provided, scoring is JD-targeted.
    """
    # Fetch parsed resume
    resume = get_resume_by_id(request.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    parsed_json = resume.get("parsed_json", {})
    if not parsed_json:
        raise HTTPException(status_code=422, detail="Resume has no parsed data")

    try:
        result = run_ats_agent(parsed_json, request.job_description)
    except Exception as e:
        logger.error(f"ATS scoring failed: {e}")
        raise HTTPException(status_code=500, detail=f"ATS scoring failed: {str(e)}")

    # Persist result
    ats_id = save_ats_result(
        resume_id=request.resume_id,
        score=result["overall_score"],
        breakdown=result["breakdown"],
        reasons={
            "strengths": result["strengths"],
            "weaknesses": result["weaknesses"],
            "llm_reasoning": result.get("llm_reasoning", ""),
        },
    )

    return JSONResponse(
        content={
            "ats_result_id": ats_id,
            "resume_id": request.resume_id,
            **result,
        }
    )


@router.get("/{resume_id}/latest", summary="Get latest ATS result for a resume")
async def get_ats_result(resume_id: int):
    """Retrieve the most recent ATS score for a resume."""
    result = get_ats_result_by_resume(resume_id)
    if not result:
        raise HTTPException(status_code=404, detail="No ATS result found for this resume")
    return JSONResponse(content=result)
