from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exception_handlers import http_exception_handler
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.core.config import settings
from app.core.proteccion import proteger
from app.services.scheduler import start_scheduler, shutdown_scheduler

# Routers
from app.api.v1.auth import router as auth_router
from app.api.v1.programs import router as programs_router
from app.api.v1.courses import router as courses_router
from app.api.v1.applicants import router as applicants_router
from app.api.v1.enrollments import router as enrollments_router
from app.api.v1.evidences import router as evidences_router
from app.api.v1.evaluations import router as evaluations_router
from app.api.v1.tutors import router as tutors_router
from app.api.v1.followups import router as followups_router
from app.api.v1.risks import router as risks_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.reports import router as reports_router
from app.api.v1.audit import router as audit_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.board import router as board_router
from app.api.v1.groups import router as groups_router
from app.api.v1.profile import router as profile_router
from app.api.v1.documents import router as documents_router
from app.api.v1.configuration import router as configuration_router
from app.api.v1.users import router as users_router
from app.api.v1.materials import router as materials_router
from app.api.v1.certificates import router as certificates_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Inicio: encender scheduler en segundo plano
    start_scheduler()
    yield
    # Parada: apagar scheduler
    shutdown_scheduler()

_con_docs = settings.MOSTRAR_DOCS or settings.ENVIRONMENT == "development"
app = FastAPI(
    docs_url="/docs" if _con_docs else None,
    redoc_url=None,
    openapi_url="/openapi.json" if _con_docs else None,
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="API REST del Sistema de Gestión de Cursos Preparatorios para Programas de Maestría - UIDE",
    lifespan=lifespan
)

# CORS Middleware (Soporte para cookies y solicitudes cruzadas)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.ORIGENES_PERMITIDOS.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)
# Encabezados de seguridad, HTTPS obligatorio (si se activa) y límite de peticiones por IP
app.middleware("http")(proteger)

# Seguridad: cada respuesta 403 (acceso denegado) queda en la bitácora para el administrador
@app.exception_handler(StarletteHTTPException)
async def registrar_accesos_denegados(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 403:
        from app.services.seguridad import acceso_denegado
        try:
            await run_in_threadpool(acceso_denegado, request, exc.detail)
        except Exception:
            pass
    return await http_exception_handler(request, exc)

# Registrar Routers
api_v1_prefix = "/api/v1"
app.include_router(auth_router, prefix=api_v1_prefix)
app.include_router(programs_router, prefix=api_v1_prefix)
app.include_router(courses_router, prefix=api_v1_prefix)
app.include_router(applicants_router, prefix=api_v1_prefix)
app.include_router(enrollments_router, prefix=api_v1_prefix)
app.include_router(evidences_router, prefix=api_v1_prefix)
app.include_router(evaluations_router, prefix=api_v1_prefix)
app.include_router(tutors_router, prefix=api_v1_prefix)
app.include_router(followups_router, prefix=api_v1_prefix)
app.include_router(risks_router, prefix=api_v1_prefix)
app.include_router(dashboard_router, prefix=api_v1_prefix)
app.include_router(reports_router, prefix=api_v1_prefix)
app.include_router(audit_router, prefix=api_v1_prefix)
app.include_router(profile_router, prefix=api_v1_prefix)
app.include_router(documents_router, prefix=api_v1_prefix)
app.include_router(configuration_router, prefix=api_v1_prefix)
app.include_router(users_router, prefix=api_v1_prefix)
app.include_router(materials_router, prefix=api_v1_prefix)
app.include_router(certificates_router, prefix=api_v1_prefix)
app.include_router(notifications_router, prefix=api_v1_prefix)
app.include_router(board_router, prefix=api_v1_prefix)
app.include_router(groups_router, prefix=api_v1_prefix)

@app.get("/")
def root():
    return {
        "sistema": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "institucion": "Universidad Internacional del Ecuador (UIDE)",
        "estado": "Operativo",
        "docs": "/docs"
    }

@app.get("/api/v1/health")
def health_check():
    return {"status": "healthy", "database": "connected", "scheduler": "running"}
