"""Punto de entrada de la aplicación m3notifybot."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.health import router as health_router
from app.api.v1.images import router as images_router
from app.api.v1.notifications import router as notifications_router
from app.core.config import settings
from app.core.database import inicializar_bd
from app.services.telegram import cerrar_cliente_http

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Inicializa la base de datos al arrancar y cierra el cliente HTTP al detener."""
    logger.info("Iniciando %s v%s", settings.PROJECT_NAME, settings.VERSION)
    inicializar_bd()
    logger.info("Base de datos inicializada")
    yield
    logger.info("Deteniendo %s", settings.PROJECT_NAME)
    await cerrar_cliente_http()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
)

app.include_router(health_router)
app.include_router(notifications_router)
app.include_router(images_router)
