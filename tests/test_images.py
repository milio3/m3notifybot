"""Tests para la generación de imágenes PNG, previsualización y envío por sendPhoto."""

import asyncio
import io
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from PIL import Image

from app.core.config import settings
from app.models.notification import NotificacionDB
from app.services.images.registry import generar_imagen_plantilla
from app.services.telegram import TelegramError, enviar_foto

CABECERAS_VALIDAS = {"X-API-Key": "clave-test"}

DATOS_POSICION_ABIERTA = {
    "modo": "SIMULACIÓN",
    "simbolo": "HYPE/USDC",
    "precio_actual": 40.00,
    "sesion_activa": True,
    "sesion_codigo": "SES-HYPE-001",
    "capa_activa": "L2",
    "total_capas": 6,
    "pnl_realizado_usdc": 4.71,
    "pnl_variacion_usdc": 3.21,
    "pnl_variacion_desde": "ayer 08:00",
    "pnl_flotante_usdc": 1.15,
    "pnl_flotante_pct": 1.39,
    "fecha_hora": "08/12 · 08:00",
}

DATOS_ESPERANDO_ENTRADA = {
    "modo": "REAL",
    "simbolo": "HYPE/USDC",
    "precio_actual": 41.25,
    "sesion_activa": True,
    "sesion_codigo": "SES-HYPE-002",
    "capa_activa": None,
    "total_capas": 6,
    "pnl_realizado_usdc": -2.40,
    "pnl_variacion_usdc": -1.10,
    "pnl_variacion_desde": "ayer 08:00",
    "fecha_hora": "08/12 · 08:00",
}

DATOS_SIN_SESION = {
    "modo": "SIMULACIÓN",
    "simbolo": "HYPE/USDC",
    "precio_actual": 38.75,
    "sesion_activa": False,
    "fecha_hora": "08/12 · 08:00",
}


DATOS_VALORES_NEGATIVOS = {
    "modo": "SIMULACIÓN",
    "simbolo": "HYPE/USDC",
    "precio_actual": 37.80,
    "sesion_activa": True,
    "sesion_codigo": "SES-HYPE-003",
    "capa_activa": "L6",
    "total_capas": 6,
    "pnl_realizado_usdc": -6.85,
    "pnl_variacion_usdc": -2.40,
    "pnl_variacion_desde": "ayer 08:00",
    "pnl_flotante_usdc": -18.45,
    "pnl_flotante_pct": -3.82,
    "fecha_hora": "08/12 · 14:30",
}


@pytest.mark.parametrize(
    ("datos", "texto_caption"),
    [
        (DATOS_POSICION_ABIERTA, "L2/6 · PnL +4,71 USDC"),
        (DATOS_ESPERANDO_ENTRADA, "Esperando entrada · PnL -2,40 USDC"),
        (DATOS_SIN_SESION, "Sin sesión activa"),
        (DATOS_VALORES_NEGATIVOS, "L6/6 · PnL -6,85 USDC"),
    ],
)
def test_renderizado_opusdca_estados_validos(datos, texto_caption):
    """Los 3 estados de OpusDCA generan un PNG válido de 720 px de ancho y caption acorde."""
    png_bytes, caption = generar_imagen_plantilla("opusdca_resumen", datos)

    assert png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    with Image.open(io.BytesIO(png_bytes)) as img:
        assert img.format == "PNG"
        assert img.width == 720
        assert 440 <= img.height <= 820

    assert texto_caption in caption


def test_deteccion_ultima_capa_opusdca():
    """Detecta si la capa activa ha alcanzado el máximo de capas configurado."""
    from app.services.images.opusdca import _es_ultima_capa

    assert _es_ultima_capa("L6", 6) is True
    assert _es_ultima_capa("L7", 6) is True
    assert _es_ultima_capa("L2", 6) is False
    assert _es_ultima_capa(None, 6) is False
    assert _es_ultima_capa("L2", None) is False


def test_listar_plantillas_requiere_api_key_y_devuelve_catalogo(client):
    """GET /api/v1/images/templates exige X-API-Key y lista opusdca_resumen."""
    sin_auth = client.get("/api/v1/images/templates", headers={"X-API-Key": "incorrecta"})
    assert sin_auth.status_code == 401

    sin_cabecera = client.get("/api/v1/images/templates")
    assert sin_cabecera.status_code == 422

    respuesta = client.get("/api/v1/images/templates", headers=CABECERAS_VALIDAS)
    assert respuesta.status_code == 200
    assert "opusdca_resumen" in respuesta.json()["templates"]


def test_previsualizar_imagen_devuelve_png_y_valida_errores(client):
    """POST /api/v1/images/preview devuelve image/png o 422 ante plantilla/datos inválidos."""
    ok = client.post(
        "/api/v1/images/preview",
        json={"template": "opusdca_resumen", "template_data": DATOS_POSICION_ABIERTA},
        headers=CABECERAS_VALIDAS,
    )
    assert ok.status_code == 200
    assert ok.headers["content-type"] == "image/png"
    assert ok.content.startswith(b"\x89PNG\r\n\x1a\n")

    desconocida = client.post(
        "/api/v1/images/preview",
        json={"template": "inexistente", "template_data": {}},
        headers=CABECERAS_VALIDAS,
    )
    assert desconocida.status_code == 422

    invalida = client.post(
        "/api/v1/images/preview",
        json={"template": "opusdca_resumen", "template_data": {"modo": "REAL"}},
        headers=CABECERAS_VALIDAS,
    )
    assert invalida.status_code == 422


@patch("app.api.v1.notifications.enviar_foto", new_callable=AsyncMock)
def test_notificacion_con_plantilla_envia_foto_y_persiste(mock_foto, client, db_session):
    """POST /api/v1/notifications con template válido invoca enviar_foto y guarda entregada=True."""
    mock_foto.return_value = None
    payload = {
        "source": "opusdca",
        "title": "Resumen diario",
        "message": "Resumen diario OpusDCA",
        "severity": "info",
        "template": "opusdca_resumen",
        "template_data": DATOS_POSICION_ABIERTA,
    }
    respuesta = client.post("/api/v1/notifications", json=payload, headers=CABECERAS_VALIDAS)

    assert respuesta.status_code == 202
    mock_foto.assert_called_once()
    png_enviado = mock_foto.call_args.args[0]
    assert png_enviado.startswith(b"\x89PNG\r\n\x1a\n")
    assert "L2/6 · PnL +4,71 USDC" in mock_foto.call_args.kwargs["caption"]

    registro = db_session.get(NotificacionDB, respuesta.json()["id"])
    assert registro is not None
    assert registro.entregada is True


def test_notificacion_con_plantilla_incompleta_o_invalida_retorna_422_sin_persistir(
    client, db_session
):
    """Si falta template_data o la plantilla no existe, devuelve 422 sin crear registro en BD."""
    sin_datos = client.post(
        "/api/v1/notifications",
        json={
            "source": "opusdca",
            "title": "Resumen",
            "message": "Texto",
            "template": "opusdca_resumen",
        },
        headers=CABECERAS_VALIDAS,
    )
    assert sin_datos.status_code == 422

    inexistente = client.post(
        "/api/v1/notifications",
        json={
            "source": "opusdca",
            "title": "Resumen",
            "message": "Texto",
            "template": "no_existe",
            "template_data": {},
        },
        headers=CABECERAS_VALIDAS,
    )
    assert inexistente.status_code == 422
    assert db_session.query(NotificacionDB).count() == 0


@patch("app.api.v1.notifications.enviar_notificacion", new_callable=AsyncMock)
@patch("app.api.v1.notifications.generar_imagen_plantilla", side_effect=RuntimeError("fallo Pillow"))
def test_notificacion_hace_fallback_a_texto_si_falla_renderizado(
    _mock_render, mock_texto, client
):
    """Si falla la generación de imagen en tiempo de ejecución, cae a enviar_notificacion."""
    payload = {
        "source": "opusdca",
        "title": "Resumen diario",
        "message": "Respaldo en texto",
        "severity": "info",
        "template": "opusdca_resumen",
        "template_data": DATOS_SIN_SESION,
    }
    respuesta = client.post("/api/v1/notifications", json=payload, headers=CABECERAS_VALIDAS)

    assert respuesta.status_code == 202
    mock_texto.assert_called_once()


def test_enviar_foto_multipart_y_no_filtra_token():
    """enviar_foto usa sendPhoto multipart y oculta el token ante errores de red."""
    resp_ok = httpx.Response(200, json={"ok": True, "result": {"message_id": 1}})
    cliente_ok = AsyncMock(spec=httpx.AsyncClient)
    cliente_ok.post = AsyncMock(return_value=resp_ok)

    asyncio.run(enviar_foto(b"\x89PNG\r\n\x1a\nfake", caption="Prueba", client=cliente_ok))
    assert "/sendPhoto" in cliente_ok.post.call_args.args[0]
    assert cliente_ok.post.call_args.kwargs["data"]["caption"] == "Prueba"
    assert "photo" in cliente_ok.post.call_args.kwargs["files"]

    token = settings.TELEGRAM_BOT_TOKEN
    cliente_error = AsyncMock(spec=httpx.AsyncClient)
    cliente_error.post = AsyncMock(
        side_effect=httpx.ConnectError(f"Error hacia https://api.telegram.org/bot{token}/sendPhoto")
    )
    with pytest.raises(TelegramError) as exc_info:
        asyncio.run(enviar_foto(b"\x89PNG\r\n\x1a\nfake", client=cliente_error))

    assert token not in str(exc_info.value)
