"""
API v1 router — aggregates all v1 endpoint modules.

Adding a new feature:
  1. Create app/api/v1/endpoints/my_feature.py
  2. Import its router here and call include_router()
"""
from fastapi import APIRouter

from app.api.v1.endpoints.analysis import router as analysis_router

# Future endpoints are wired here:
# from app.api.v1.endpoints.improve import router as improve_router
# from app.api.v1.endpoints.resume  import router as resume_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(analysis_router, tags=["Analysis"])
