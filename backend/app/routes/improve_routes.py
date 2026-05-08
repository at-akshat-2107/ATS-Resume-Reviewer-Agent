from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.agents.improvement_agent import run_improvement_agent
from app.agents.rewriter_agent import run_rewriter_agent
from app.database import get_resume_by_id, save_improvement
from app.models.request_models import ImproveResumeRequest
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/improve", tags=["Resume Improvement"])


@router.post("/suggest", summary="Get improvement suggestions for a resume")
async def suggest_improvements(request: ImproveResumeRequest):
    """
    Analyze resume against JD and return improvement suggestions.
    Does NOT rewrite the resume — suggestions only.
    """
    resume = get_resume_by_id(request.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    parsed_json = resume.get("parsed_json", {})
    if not parsed_json:
        raise HTTPException(status_code=422, detail="Resume has no parsed data")

    try:
        result = run_improvement_agent(parsed_json, request.job_description)
    except Exception as e:
        logger.error(f"Improvement analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

    return JSONResponse(
        content={
            "resume_id": request.resume_id,
            **result,
        }
    )


@router.post("/rewrite", summary="Rewrite resume content aligned with JD")
async def rewrite_resume(request: ImproveResumeRequest):
    """
    Rewrite resume sections to better align with the job description.

    STRICT POLICY:
    - Does NOT add fake experience
    - Does NOT hallucinate skills or achievements
    - Only improves wording, keyword density, and clarity
    """
    resume = get_resume_by_id(request.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    parsed_json = resume.get("parsed_json", {})
    if not parsed_json:
        raise HTTPException(status_code=422, detail="Resume has no parsed data")

    try:
        result = run_rewriter_agent(parsed_json, request.job_description)
    except Exception as e:
        logger.error(f"Rewriting failed: {e}")
        raise HTTPException(status_code=500, detail=f"Rewriting failed: {str(e)}")

    # Save improvement record
    improvement_id = save_improvement(
        resume_id=request.resume_id,
        suggestions=[],
        rewritten_content=result,
    )

    return JSONResponse(
        content={
            "improvement_id": improvement_id,
            "resume_id": request.resume_id,
            **result,
        }
    )


@router.post("/full", summary="Full improvement pipeline: suggest + rewrite")
async def full_improvement(request: ImproveResumeRequest):
    """
    Run both Improvement Agent and Rewriter Agent in sequence.
    Returns suggestions AND rewritten content in one call.
    """
    resume = get_resume_by_id(request.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    parsed_json = resume.get("parsed_json", {})
    if not parsed_json:
        raise HTTPException(status_code=422, detail="Resume has no parsed data")

    try:
        suggestions = run_improvement_agent(parsed_json, request.job_description)
        rewritten = run_rewriter_agent(parsed_json, request.job_description)
    except Exception as e:
        logger.error(f"Full improvement pipeline failed: {e}")
        raise HTTPException(status_code=500, detail=f"Improvement failed: {str(e)}")

    improvement_id = save_improvement(
        resume_id=request.resume_id,
        suggestions=suggestions.get("suggestions", []),
        rewritten_content=rewritten,
    )

    return JSONResponse(
        content={
            "improvement_id": improvement_id,
            "resume_id": request.resume_id,
            "suggestions": suggestions,
            "rewritten": rewritten,
        }
    )
