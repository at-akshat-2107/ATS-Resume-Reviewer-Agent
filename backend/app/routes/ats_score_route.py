"""
POST /ats-score — Full 5-agent ATS pipeline in a single call.

Agent flow:
  1. Parser Agent          — extract & structure resume text
  2. JD Analyzer Agent     — parse job description requirements  (only when JD provided)
  3. Gap Analysis Agent    — compare resume vs JD keywords       (only when JD provided)
  4. ATS Scorer Agent      — hybrid rule-based + LLM scoring
  5. Improvement Agent     — actionable suggestions
"""
import io
import uuid
from pathlib import Path

import fitz  # PyMuPDF
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.agents.ats_agent import run_ats_agent
from app.agents.gap_analysis_agent import run_gap_analysis_agent
from app.agents.improvement_agent import run_improvement_agent
from app.agents.jd_analyzer_agent import run_jd_analyzer_agent
from app.agents.parser_agent import run_parser_agent
from app.database import save_ats_result, save_improvement, save_resume
from app.utils.logger import get_logger
from config.settings import UPLOAD_DIR

logger = get_logger(__name__)

router = APIRouter(tags=["ATS Score"])

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_MIME  = {"application/pdf"}
ALLOWED_EXT   = {".pdf"}


# ── Validators ────────────────────────────────────────────────────────────────

def _validate_extension(filename: str) -> None:
    if Path(filename).suffix.lower() not in ALLOWED_EXT:
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")


def _validate_mime(content_type: str) -> None:
    if content_type not in ALLOWED_MIME:
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")


def _validate_size(content: bytes) -> None:
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File size exceeds 5 MB limit")


def _validate_not_empty(content: bytes) -> None:
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")


def _validate_pdf_header(content: bytes) -> None:
    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400, detail="Invalid PDF file: corrupted or wrong format"
        )


def _validate_pdf_parseable(file_path: str) -> None:
    try:
        doc = fitz.open(file_path)
        if doc.page_count == 0:
            raise HTTPException(status_code=400, detail="PDF has no readable pages")
        doc.close()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=400, detail="Invalid PDF: could not parse file content"
        )


# ── Response builder ──────────────────────────────────────────────────────────

def _build_response(
    ats_result: dict,
    improvement_result: dict,
    gap_data: dict,
    jd_data: dict,
    resume_id: int,
) -> dict:
    """
    Merge all agent outputs into the final API response.

    Fields:
      score, rule_score, llm_score, grade
      breakdown, categories
      reasons, strengths, weaknesses
      structured_suggestions, suggestions (legacy)
      keyword_match_rate, matched_keywords, missing_keywords  ← real data when JD provided
      jd_role_level, jd_domain                               ← from JD analyzer
      weak_areas                                              ← from gap analysis
      resume_id
    """
    breakdown = ats_result.get("breakdown", {})

    # XAI reasons
    reasons = list(ats_result.get("reasons", []))

    # Suggestions: improvement agent first, then ATS top_suggestions (deduped)
    suggestions: list = []
    for s in improvement_result.get("suggestions", []):
        text = s.get("suggestion", "")
        if text and text not in suggestions:
            suggestions.append(text)
    for s in ats_result.get("top_suggestions", []):
        if s and s not in suggestions:
            suggestions.append(s)

    structured_suggestions = ats_result.get("structured_suggestions", [])

    # Keyword data: use gap analysis when JD was provided
    has_jd = bool(jd_data.get("all_keywords"))
    matched_keywords = gap_data.get("matched_keywords", []) if has_jd else []
    missing_keywords = gap_data.get("missing_keywords", []) if has_jd else []
    match_rate       = gap_data.get("match_rate", 0.0)      if has_jd else 0.0

    return {
        "resume_id":              resume_id,
        "score":                  ats_result.get("overall_score", 0),
        "rule_score":             ats_result.get("rule_score", 0),
        "llm_score":              ats_result.get("llm_score"),
        "llm_available":          ats_result.get("llm_available", False),
        "grade":                  ats_result.get("grade", "C"),
        "breakdown":              breakdown,
        "categories":             ats_result.get("categories", []),
        "reasons":                reasons[:10],
        "strengths":              ats_result.get("strengths", []),
        "weaknesses":             ats_result.get("weaknesses", []),
        "structured_suggestions": structured_suggestions,
        "suggestions":            suggestions[:8],
        # Keyword / gap data
        "keyword_match_rate":     match_rate,
        "matched_keywords":       matched_keywords,
        "missing_keywords":       missing_keywords,
        "weak_areas":             gap_data.get("weak_areas", []) if has_jd else [],
        "keyword_score":          gap_data.get("keyword_score", 0.0) if has_jd else 0.0,
        # JD meta
        "jd_role_level":          jd_data.get("role_level", ""),
        "jd_domain":              jd_data.get("domain", ""),
        "jd_required_skills":     jd_data.get("required_skills", []),
        "jd_nice_to_have":        jd_data.get("nice_to_have", []),
        # Improvement feedback
        "overall_feedback":       improvement_result.get("overall_feedback", ""),
    }


# ── Endpoint ──────────────────────────────────────────────────────────────────

@router.post("/ats-score", summary="Upload PDF (+ optional JD) and get full ATS analysis")
async def ats_score(
    file: UploadFile = File(...),
    job_description: str = Form(""),
):
    """
    Full 5-agent ATS pipeline in a single API call.

    **Agents run:**
    1. Parser Agent          — PDF → structured JSON
    2. JD Analyzer Agent     — extract role requirements        (if JD provided)
    3. Gap Analysis Agent    — resume vs JD keyword comparison  (if JD provided)
    4. ATS Scorer Agent      — hybrid rule-based (70%) + LLM (30%) scoring
    5. Improvement Agent     — generate actionable suggestions

    **Security validations:**
    MIME type · file extension · 5 MB size limit · empty file · PDF magic bytes · PDF parse check
    """
    has_jd = bool(job_description and job_description.strip())

    logger.info(
        f"[/ats-score] Received: {file.filename} | "
        f"content_type={file.content_type} | has_jd={has_jd}"
    )

    # ── 1. Validate file ──────────────────────────────────────────────────────
    _validate_extension(file.filename or "")
    _validate_mime(file.content_type or "")

    content = await file.read()

    _validate_not_empty(content)
    _validate_size(content)
    _validate_pdf_header(content)

    # Save to disk for parsing
    unique_name = f"{uuid.uuid4().hex}.pdf"
    file_path   = UPLOAD_DIR / unique_name
    file_path.write_bytes(content)
    logger.info(f"[/ats-score] Saved to: {file_path}")

    try:
        _validate_pdf_parseable(str(file_path))

        # ── 2. Agent 1: Parser ────────────────────────────────────────────────
        logger.info("[/ats-score] Agent 1: Parser")
        parsed = run_parser_agent(str(file_path))

        # ── 3. Agents 2 & 3: JD Analyzer + Gap Analysis (JD mode only) ──────
        if has_jd:
            logger.info("[/ats-score] Agent 2: JD Analyzer")
            jd_data = run_jd_analyzer_agent(job_description)

            logger.info("[/ats-score] Agent 3: Gap Analysis")
            gap_data = run_gap_analysis_agent(parsed, jd_data)
        else:
            jd_data  = {}
            gap_data = {}

        # ── 4. Agent 4: ATS Scorer ────────────────────────────────────────────
        logger.info("[/ats-score] Agent 4: ATS Scorer")
        ats_result = run_ats_agent(parsed, job_description=job_description or None)

        # ── 5. Agent 5: Improvement ───────────────────────────────────────────
        logger.info("[/ats-score] Agent 5: Improvement Agent")
        improvement_result = run_improvement_agent(
            parsed,
            job_description=job_description or "",
            gap_data=gap_data if has_jd else None,
        )

        # ── 6. Persist to DB ──────────────────────────────────────────────────
        resume_id = save_resume(
            file_name=file.filename or unique_name,
            file_path=str(file_path),
            parsed_json=parsed,
        )
        save_ats_result(
            resume_id=resume_id,
            score=ats_result["overall_score"],
            grade=ats_result.get("grade", "C"),
            breakdown=ats_result["breakdown"],
            reasons={
                "strengths":  ats_result.get("strengths", []),
                "weaknesses": ats_result.get("weaknesses", []),
            },
        )
        save_improvement(
            resume_id=resume_id,
            suggestions=improvement_result.get("suggestions", []),
            rewritten_content={
                "jd_data":  jd_data,
                "gap_data": gap_data,
            },
        )

        # ── 7. Build & return response ────────────────────────────────────────
        response = _build_response(
            ats_result, improvement_result, gap_data, jd_data, resume_id
        )
        logger.info(
            f"[/ats-score] Done — score={response['score']} grade={response['grade']} "
            f"match_rate={response['keyword_match_rate']}%"
        )
        return JSONResponse(content=response)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[/ats-score] Pipeline error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500, detail="Internal server error while processing resume"
        )
    finally:
        # Always clean up temp file
        try:
            if file_path.exists():
                file_path.unlink()
                logger.debug(f"[/ats-score] Cleaned up: {file_path}")
        except Exception as cleanup_err:
            logger.warning(f"[/ats-score] Could not delete temp file: {cleanup_err}")
