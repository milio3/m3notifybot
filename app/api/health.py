"""Endpoints de control de salud del servicio (/health y /ready)."""

import logging

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import obtener_sesion

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Salud"])


@router.get("/health", status_code=status.HTTP_200_OK)
def health_check():
    """Comprobación de vitalidad (liveness)."""
    return {"status": "ok", "version": settings.VERSION}


@router.get("/ready", status_code=status.HTTP_200_OK)
def ready_check(db: Session = Depends(obtener_sesion)):
    """Comprobación de disponibilidad (readiness) verificando acceso a la BD."""
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    except Exception as exc:
        logger.error("Comprobación /ready fallida: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unready", "database": "unavailable"},
        )
