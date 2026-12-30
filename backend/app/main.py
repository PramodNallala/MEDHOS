from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.platform_security import router as platform_security_router
from app.api.platform_security_risk import router as platform_security_risk_router
from app.api.platform_security_incidents import router as platform_security_incidents_router
from app.api.platform_security_evidence import router as platform_security_evidence_router
from app.api.platform_recovery import router as platform_recovery_router
from app.api.platform_health import router as platform_health_router
from app.api.platform_users import router as platform_users_router
from app.api.platform_institutions import router as platform_institutions_router
from app.api.audit import router as audit_router, platform_router as platform_audit_router
from app.api.student_dashboard import router as student_dashboard_router
from app.api.institutions import router as institutions_router
from app.api.academic_structure import router as academic_structure_router
from app.api.student_enrollment import router as student_enrollment_router
from app.api.staff_invitations import router as staff_invitations_router
from app.api.academic_staff import router as academic_staff_router
from app.api.timetable import router as timetable_router
from app.api.staff_dashboard import router as staff_dashboard_router
from app.api.attendance import router as attendance_router
from app.api.attendance_corrections import router as attendance_corrections_router
from app.core.config import settings

if settings.app_env == "production" and settings.secret_key == "medhos-development-secret-change-before-production":
    raise RuntimeError("Set a unique MEDHOS secret key before production deployment")

app = FastAPI(
    title="MEDHOS API",
    description="API for the MEDHOS AI-Native University Operating System.",
    version="0.1.0",
)

# Development defaults. Restrict this list before production deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(audit_router, prefix=settings.api_v1_prefix)
app.include_router(platform_audit_router, prefix=settings.api_v1_prefix)
app.include_router(platform_security_router, prefix=settings.api_v1_prefix)
app.include_router(platform_security_risk_router, prefix=settings.api_v1_prefix)
app.include_router(platform_security_incidents_router, prefix=settings.api_v1_prefix)
app.include_router(platform_security_evidence_router, prefix=settings.api_v1_prefix)
app.include_router(platform_recovery_router, prefix=settings.api_v1_prefix)
app.include_router(platform_health_router, prefix=settings.api_v1_prefix)
app.include_router(platform_users_router, prefix=settings.api_v1_prefix)
app.include_router(platform_institutions_router, prefix=settings.api_v1_prefix)
app.include_router(student_dashboard_router, prefix=settings.api_v1_prefix)
app.include_router(institutions_router, prefix=settings.api_v1_prefix)
app.include_router(academic_structure_router, prefix=settings.api_v1_prefix)
app.include_router(student_enrollment_router, prefix=settings.api_v1_prefix)
app.include_router(staff_invitations_router, prefix=settings.api_v1_prefix)
app.include_router(academic_staff_router, prefix=settings.api_v1_prefix)
app.include_router(timetable_router, prefix=settings.api_v1_prefix)
app.include_router(staff_dashboard_router, prefix=settings.api_v1_prefix)
app.include_router(attendance_router, prefix=settings.api_v1_prefix)
app.include_router(attendance_corrections_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    return {"name": "MEDHOS API", "version": "0.1.0", "status": "running"}


@app.get("/health", tags=["system"])
async def health_check() -> dict[str, str]:
    return {"status": "healthy"}
