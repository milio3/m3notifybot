"""Tests para los endpoints de salud (/health y /ready)."""

from app.core.config import settings
from app.core.database import obtener_sesion
from app.main import app


def test_health_retorna_200(client):
    """GET /health debe devolver 200, status ok y la versión activa."""
    respuesta = client.get("/health")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["status"] == "ok"
    assert datos["version"] == settings.VERSION


def test_ready_retorna_200(client):
    """GET /ready debe devolver 200 cuando la BD está disponible."""
    respuesta = client.get("/ready")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["status"] == "ready"
    assert datos["database"] == "connected"


def test_ready_fallo_bd_retorna_503_sin_filtrar_detalle(client):
    """Ante un fallo de BD, /ready devuelve 503 sin exponer detalles internos."""

    def _sesion_rota():
        class _SesionFallida:
            def execute(self, *_args, **_kwargs):
                raise RuntimeError("secreto_interno_sqlite")

        yield _SesionFallida()

    previo = app.dependency_overrides.get(obtener_sesion)
    app.dependency_overrides[obtener_sesion] = _sesion_rota
    try:
        respuesta = client.get("/ready")
    finally:
        if previo is not None:
            app.dependency_overrides[obtener_sesion] = previo
        else:
            app.dependency_overrides.pop(obtener_sesion, None)

    assert respuesta.status_code == 503
    datos = respuesta.json()
    assert datos == {"status": "unready", "database": "unavailable"}
    assert "secreto_interno_sqlite" not in respuesta.text
