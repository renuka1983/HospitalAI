"""
Hospital Analytics Platform – FastAPI Application
Integrates all 14 clinical intelligence modules behind a unified REST API.
"""

import asyncio
import os
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from config.settings import settings

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"
from src.api.routes_auth import router as auth_router
from src.api.routes_admin import router as admin_router
from src.api.routes_connections import router as connections_router
from src.api.routes_mapping import router as mapping_router
from src.api.routes_ai import router as ai_router
from src.api.routes_ml import router as ml_router
from src.api.routes_patients import router as patients_router
from src.api.routes_diagnosis import router as diagnosis_router
from src.api.routes_clustering import router as clustering_router
from src.api.routes_recommendations import router as recommendations_router
from src.api.routes_monitoring import router as monitoring_router
from src.api.routes_operations import router as operations_router
from src.api.routes_quality import router as quality_router
from src.api.routes_financial import router as financial_router
from src.api.routes_infection import router as infection_router
from src.api.routes_analytics import router as analytics_router
from src.api.routes_engagement import router as engagement_router
from src.api.routes_telehealth import router as telehealth_router
from src.api.routes_workforce import router as workforce_router
from src.api.routes_population import router as population_router
from src.api.routes_integration import router as integration_router
from src.api.routes_clinical_records import router as clinical_records_router
from src.services.database import init_db, close_db
from src.services.clustering_runtime import start_clustering_scheduler, stop_clustering_scheduler
from src.services.event_bus import prediction_event_bus
from src.services.ml_platform import bootstrap_prediction_cycles, build_actuals_and_compare, initialize_ml_metadata, train_all_tasks
from src.services.synthetic_data import seed_synthetic_platform_data

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
    bootstrap_task = None
    try:
        await init_db()
    except Exception:
        pass  # DB is optional for demo
    # Bootstrap deterministic longitudinal dataset and ML platform metadata.
    seed_synthetic_platform_data(patient_count=1000, seed=20260224)
    initialize_ml_metadata()

    async def _ml_bootstrap_background():
        try:
            await asyncio.to_thread(train_all_tasks)
            await asyncio.to_thread(bootstrap_prediction_cycles, 1000)
            await asyncio.to_thread(build_actuals_and_compare)
        except Exception as exc:
            logger.warning("Background ML bootstrap failed: %s", exc)

    # Do not block API startup/login while ML bootstrap runs.
    bootstrap_task = asyncio.create_task(_ml_bootstrap_background(), name="ml-bootstrap-background")
    await start_clustering_scheduler()
    await prediction_event_bus.start()
    yield
    if bootstrap_task and not bootstrap_task.done():
        bootstrap_task.cancel()
        try:
            await bootstrap_task
        except asyncio.CancelledError:
            pass
    await prediction_event_bus.stop()
    await stop_clustering_scheduler()
    await close_db()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Comprehensive hospital analytics covering clinical intelligence, "
                "operational efficiency, quality, finance, and population health.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Route registration ────────────────────────────────────────────────
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Auth"])
app.include_router(admin_router, prefix="/api/v1/admin", tags=["Admin"])
app.include_router(connections_router, prefix="/api/v1/connections", tags=["Data Connections"])
app.include_router(mapping_router, prefix="/api/v1/mappings", tags=["Data Mappings"])
app.include_router(ai_router, prefix="/api/v1/ai", tags=["AI Insights"])
app.include_router(ml_router, prefix="/api/v1/ml", tags=["ML Platform"])
app.include_router(patients_router, prefix="/api/v1/patients", tags=["Patients"])
app.include_router(diagnosis_router, prefix="/api/v1/diagnosis", tags=["1 – Diagnosis Prediction"])
app.include_router(clustering_router, prefix="/api/v1/clustering", tags=["2 – Patient Clustering"])
app.include_router(recommendations_router, prefix="/api/v1/recommendations", tags=["3 – Clinical Recommendations"])
app.include_router(monitoring_router, prefix="/api/v1/monitoring", tags=["4 – Patient Monitoring"])
app.include_router(operations_router, prefix="/api/v1/operations", tags=["5 – Operational Efficiency"])
app.include_router(quality_router, prefix="/api/v1/quality", tags=["6 – Quality & Compliance"])
app.include_router(financial_router, prefix="/api/v1/financial", tags=["7 – Revenue Cycle"])
app.include_router(infection_router, prefix="/api/v1/infection-control", tags=["8 – Infection Control"])
app.include_router(analytics_router, prefix="/api/v1/analytics", tags=["9 – Advanced Analytics"])
app.include_router(engagement_router, prefix="/api/v1/engagement", tags=["10 – Patient Engagement"])
app.include_router(telehealth_router, prefix="/api/v1/telehealth", tags=["11 – Telehealth"])
app.include_router(workforce_router, prefix="/api/v1/workforce", tags=["12 – Workforce"])
app.include_router(population_router, prefix="/api/v1/population-health", tags=["13 – Population Health"])
app.include_router(integration_router, prefix="/api/v1/integration", tags=["14 – Data Integration"])
app.include_router(clinical_records_router, prefix="/api/v1/clinical-records", tags=["15 – Patient Intake & Diagnostics"])


@app.get("/health", tags=["System"])
async def health_check():
    return {
        "status": "healthy",
        "version": settings.app_version,
        "modules_loaded": 16,
    }


# ── Serve React frontend in production ────────────────────────────────
if FRONTEND_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="static")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(request: Request, full_path: str):
        file = FRONTEND_DIR / full_path
        if file.is_file():
            return FileResponse(str(file))
        return FileResponse(str(FRONTEND_DIR / "index.html"))
