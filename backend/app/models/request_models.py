from pydantic import BaseModel, Field
from typing import Optional


class ATSScoreRequest(BaseModel):
    resume_id: int = Field(..., description="ID of the uploaded resume")
    job_description: Optional[str] = Field(None, description="Optional JD for targeted scoring")


class ImproveResumeRequest(BaseModel):
    resume_id: int = Field(..., description="ID of the uploaded resume")
    job_description: str = Field(..., description="Job description to align resume with")


class ResumeUploadResponse(BaseModel):
    resume_id: int
    file_name: str
    message: str
