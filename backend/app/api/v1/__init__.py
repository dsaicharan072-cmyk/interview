from fastapi import APIRouter
from app.api.v1.admin import router as admin_router
from app.api.v1.auth import router as auth_router
from app.api.v1.faculty import router as faculty_router
from app.api.v1.health import router as health_router
from app.api.v1.interviews import router as interviews_router
from app.api.v1.student import router as student_router

api_v1_router = APIRouter()

api_v1_router.include_router(health_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(faculty_router)
api_v1_router.include_router(student_router, prefix="/students")
api_v1_router.include_router(student_router, prefix="/student")
api_v1_router.include_router(interviews_router, prefix="/interviews")
api_v1_router.include_router(interviews_router, prefix="/sessions")

__all__ = ["api_v1_router"]
