import os
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from config.settings import ALLOWED_EXTENSIONS, MAX_FILE_SIZE_MB, UPLOAD_DIR
from app.agents.parser_agent import run_parser_agent
from app.models.request_models import ResumeUploadResponse
from app.services.pdf_service import validate_pdf
from app.utils.logger import get_logger
from app.database import save_resume, get_resume_by_id

logger = get_logger(__name__)
router = APIRouter(prefix="/resume", tags=["Resume"])


@router.post("/upload", response_model=ResumeUploadResponse, summary="Upload a PDF resume")
async def upload_resume(file: UploadFile = File(...)):
    """
    Upload a PDF resume file.
    - Validates file type and size
    - Extracts and parses the resume
    - Saves to database
    - Returns resume_id for subsequent calls
    """
    # Validate extension
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    # Read content
    content = await file.read()

    # Validate size
    size_mb = len(content) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=413,
            detail=f"File size {size_mb:.1f}MB exceeds limit of {MAX_FILE_SIZE_MB}MB",
        )

    # Save file
    unique_name = f"{uuid.uuid4().hex}{ext}"
    file_path = UPLOAD_DIR / unique_name
    file_path.write_bytes(content)

    # Validate PDF header
    if not validate_pdf(str(file_path)):
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Uploaded file is not a valid PDF")

    # Parse resume
    try:
        parsed = run_parser_agent(str(file_path))
    except Exception as e:
        file_path.unlink(missing_ok=True)
        logger.error(f"Parsing failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to parse resume PDF")

    # Save to DB
    resume_id = save_resume(
        file_name=file.filename,
        file_path=str(file_path),
        parsed_json=parsed,
    )

    logger.info(f"Resume uploaded: id={resume_id}, file={file.filename}")
    return ResumeUploadResponse(
        resume_id=resume_id,
        file_name=file.filename,
        message="Resume uploaded and parsed successfully",
    )


@router.get("/{resume_id}", summary="Get parsed resume by ID")
async def get_resume(resume_id: int):
    """Retrieve parsed resume data by ID."""
    resume = get_resume_by_id(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return JSONResponse(content=resume)
