"""
POST /api/v1/analysis/score
────────────────────────────
Main ATS analysis endpoint.

Accepts:
  • file            — PDF resume (multipart/form-data)
  • job_description — optional job description text

Runs the full 5-agent pipeline via ATSPipeline.
Returns AnalysisResponse (typed Pydantic model → auto-documented in /docs).

Error handling:
  • FileValidationError → 422
  • PipelineError       → 500
  • All exceptions are caught and re-raised as HTTP errors with structured bodies.
"""
import uuid
from pathlib import Path

import fitz  # PyMuPDF — PDF integrity check
from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse

from app.core.config import Settings
from app.core.dependencies import get_pipeline, get_repository, get_settings_dep
from app.core.exceptions import ATSError, FileValidationError, PipelineError
from app.core.logging import get_logger
from app.infrastructure.database.repository import AnalysisRepository
from app.pipeline.models import AnalysisResponse, PipelineRequest
from app.pipeline.orchestrator import ATSPipeline

logger = get_logger(__name__)
router = APIRouter()

_ALLOWED_EXT  = {".pdf"}
_ALLOWED_MIME = {"application/pdf"}


# ── File validators ───────────────────────────────────────────────────────────

def _validate_file(
    filename: str,
    content_type: str,
    content: bytes,
    max_bytes: int,
) -> None:
    """Run all file validation checks. Raises FileValidationError on any failure."""
    if Path(filename).suffix.lower() not in _ALLOWED_EXT:
        raise FileValidationError("Only PDF files are accepted")
    if content_type not in _ALLOWED_MIME:
        raise FileValidationError("Only PDF files are accepted")
    if not content:
        raise FileValidationError("Uploaded file is empty")
    if len(content) > max_bytes:
        mb = max_bytes // (1024 * 1024)
        raise FileValidationError(f"File exceeds {mb} MB limit")
    if not content.startswith(b"%PDF-"):
        raise FileValidationError("Invalid PDF: missing header signature")


def _validate_pdf_readable(file_path: Path) -> None:
    """Verify the PDF can be opened (catches encrypted / corrupted files)."""
    try:
        doc = fitz.open(str(file_path))
        if doc.page_count == 0:
            raise FileValidationError("PDF has no readable pages")
        doc.close()
    except FileValidationError:
        raise
    except Exception as exc:
        raise FileValidationError(f"PDF could not be parsed: {exc}") from exc


# ── Endpoint ──────────────────────────────────────────────────────────────────

@router.post(
    "/analysis/score",
    summary       = "Analyse resume (+ optional JD) — full 5-agent pipeline",
    response_model = AnalysisResponse,
    responses = {
        200: {"description": "Analysis complete"},
        422: {"description": "File validation failed"},
        500: {"description": "Pipeline error"},
    },
)
async def analyse_resume(
    request:         Request,
    file:            UploadFile       = File(..., description="PDF resume, max 5 MB"),
    job_description: str              = Form("", description="Optional job description for keyword analysis"),
    pipeline:        ATSPipeline      = Depends(get_pipeline),
    repo:            AnalysisRepository = Depends(get_repository),
    settings:        Settings         = Depends(get_settings_dep),
) -> JSONResponse:
    """
    Full 5-agent ATS analysis in a single call.

    **Pipeline:**
    1. Parser Agent       — extract & structure PDF text
    2. JD Analyzer Agent  — parse job requirements *(JD only)*
    3. Gap Analysis Agent — resume vs JD comparison *(JD only)*
    4. ATS Scorer Agent   — hybrid rule (70%) + LLM (30%) scoring
    5. Improvement Agent  — actionable suggestions

    **Returns:** Score, grade, XAI breakdown, suggestions, keyword coverage (when JD provided)
    """
    request_id = getattr(request.state, "request_id", uuid.uuid4().hex[:12])
    file_path: Path | None = None

    try:
        # ── 1. Read & validate ────────────────────────────────────────────────
        content = await file.read()
        _validate_file(
            filename     = file.filename or "",
            content_type = file.content_type or "",
            content      = content,
            max_bytes    = settings.max_file_size_bytes,
        )

        # ── 2. Persist temp file ──────────────────────────────────────────────
        file_path = settings.upload_dir / f"{uuid.uuid4().hex}.pdf"
        file_path.write_bytes(content)

        _validate_pdf_readable(file_path)

        # ── 3. Run pipeline ───────────────────────────────────────────────────
        pipeline_req = PipelineRequest(
            resume_path     = str(file_path),
            job_description = job_description,
            request_id      = request_id,
        )
        result = pipeline.run(pipeline_req)

        # ── 4. Persist to DB ──────────────────────────────────────────────────
        try:
            resume_id = repo.save_analysis(
                result    = result,
                file_name = file.filename or file_path.name,
                file_path = str(file_path),
            )
            result.resume_id = resume_id
        except Exception as db_exc:
            # Non-fatal — log and continue; don't fail the response
            logger.warning(f"[{request_id}] DB persist failed (non-fatal): {db_exc}")

        # ── 5. Build & return response ────────────────────────────────────────
        response = AnalysisResponse.from_pipeline_result(result)
        return JSONResponse(content=response.model_dump())

    except FileValidationError as exc:
        logger.warning(f"[{request_id}] File validation: {exc.message}")
        return JSONResponse(
            status_code = exc.http_status,
            content     = {"error": exc.error_code, "detail": exc.message},
        )
    except PipelineError as exc:
        logger.error(f"[{request_id}] Pipeline error: {exc.message}", exc_info=True)
        return JSONResponse(
            status_code = exc.http_status,
            content     = {"error": exc.error_code, "detail": exc.message},
        )
    except ATSError as exc:
        return JSONResponse(
            status_code = exc.http_status,
            content     = {"error": exc.error_code, "detail": exc.message},
        )
    except Exception as exc:
        logger.error(f"[{request_id}] Unexpected error: {exc!r}", exc_info=True)
        return JSONResponse(
            status_code = 500,
            content     = {"error": "INTERNAL_ERROR", "detail": "An unexpected error occurred"},
        )
    finally:
        # Always clean up temp PDF
        if file_path and file_path.exists():
            try:
                file_path.unlink()
            except Exception:
                pass
