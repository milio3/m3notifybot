"""Tests para notificaciones, seguridad del token, formateo HTML e integridad SQLite."""

import asyncio
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from sqlalchemy import text

from app.core.config import settings
from app.models.notification import NotificacionDB
from app.schemas.notification import NotificacionEntrada
from app.services.telegram import TelegramError, enviar_notificacion
from app.utils.formatter import TELEGRAM_MAX_LENGTH, formatear_notificacion

NOTIFICACION_VALIDA = {
    "source": "test",
    "title": "Título de prueba",
    "message": "Mensaje de prueba para verificar el endpoint.",
    "severity": "info",
}

CABECERAS_VALIDAS = {"X-API-Key": "clave-test"}
CABECERAS_INVALIDAS = {"X-API-Key": "clave-incorrecta"}


def test_api_key_incorrecta_retorna_401(client):
    """Una API key incorrecta debe devolver 401 Unauthorized."""
    respuesta = client.post(
        "/api/v1/notifications",
        json=NOTIFICACION_VALIDA,
        headers=CABECERAS_INVALIDAS,
    )
    assert respuesta.status_code == 401


def test_payload_invalido_retorna_422(client):
    """Un payload sin campos obligatorios debe devolver 422."""
    respuesta = client.post(
        "/api/v1/notifications",
        json={"source": "test"},
        headers=CABECERAS_VALIDAS,
    )
    assert respuesta.status_code == 422


@patch(
    "app.api.v1.notifications.enviar_notificacion",
    new_callable=AsyncMock,
)
def test_notificacion_correcta_retorna_202(mock_telegram, client, db_session):
    """Una notificación válida con Telegram OK debe devolver 202 y marcar entregada=True."""
    mock_telegram.return_value = None

    respuesta = client.post(
        "/api/v1/notifications",
        json=NOTIFICACION_VALIDA,
        headers=CABECERAS_VALIDAS,
    )
    assert respuesta.status_code == 202
    datos = respuesta.json()
    assert datos["status"] == "accepted"
    assert "id" in datos
    mock_telegram.assert_called_once()

    registro = db_session.get(NotificacionDB, datos["id"])
    assert registro is not None
    assert registro.entregada is True
    assert registro.error is None


@patch(
    "app.api.v1.notifications.enviar_notificacion",
    new_callable=AsyncMock,
)
def test_telegram_caido_retorna_502(mock_telegram, client, db_session):
    """Si Telegram falla, debe devolver 502 y registrar el error con entregada=False."""
    mock_telegram.side_effect = TelegramError("Error simulado")

    respuesta = client.post(
        "/api/v1/notifications",
        json=NOTIFICACION_VALIDA,
        headers=CABECERAS_VALIDAS,
    )
    assert respuesta.status_code == 502

    registro = db_session.query(NotificacionDB).order_by(NotificacionDB.id.desc()).first()
    assert registro is not None
    assert registro.entregada is False
    assert registro.error == "Error simulado"


def test_severidad_invalida_retorna_422(client):
    """Una severidad fuera del literal permitido debe devolver 422."""
    payload = {**NOTIFICACION_VALIDA, "severity": "invalida"}
    respuesta = client.post(
        "/api/v1/notifications",
        json=payload,
        headers=CABECERAS_VALIDAS,
    )
    assert respuesta.status_code == 422


def test_formato_html_escapa_caracteres_especiales():
    """El formateador debe escapar caracteres HTML para evitar fallos en Telegram."""
    noti = NotificacionEntrada(
        source="app<1>",
        title="Alerta: CPU > 90% & RAM > 80%",
        message="Detalles: <script>alert('xss')</script>",
        severity="critical",
    )
    resultado = formatear_notificacion(noti)

    assert "<script>" not in resultado
    assert "&lt;script&gt;" in resultado
    assert "&gt; 90%" in resultado
    assert "&amp; RAM" in resultado
    assert "<b>Alerta: CPU &gt; 90% &amp; RAM &gt; 80%</b>" in resultado


def test_formato_sin_cabecera_devuelve_solo_mensaje_escapado():
    """Con include_header=False omite cabecera y mantiene el escape HTML."""
    noti = NotificacionEntrada(
        source="steamtrack",
        title="Alerta de Precio: Test",
        message="Artículo: A < B & C > D",
        severity="success",
        include_header=False,
    )
    resultado = formatear_notificacion(noti)

    assert "Origen:" not in resultado
    assert "Nivel:" not in resultado
    assert "Alerta de Precio: Test" not in resultado
    assert resultado == "Artículo: A &lt; B &amp; C &gt; D"


def test_formato_sin_cabecera_con_html_permite_etiquetas():
    """Con include_header=False y message_html=True conserva etiquetas HTML de Telegram."""
    noti = NotificacionEntrada(
        source="steamtrack",
        title="Alerta de Precio: Test",
        message="🟢 Alerta de precio en <b>SteamTracker</b>\n💰 Precio actual: 0,06 €",
        severity="success",
        include_header=False,
        message_html=True,
    )
    resultado = formatear_notificacion(noti)

    assert "Origen:" not in resultado
    assert "Nivel:" not in resultado
    assert "<b>SteamTracker</b>" in resultado
    assert resultado == "🟢 Alerta de precio en <b>SteamTracker</b>\n💰 Precio actual: 0,06 €"


def test_formato_limita_4096_caracteres_sin_partir_entidades_html():
    """Un mensaje largo con caracteres escapados no debe superar 4096 chars ni partir entidades."""
    noti = NotificacionEntrada(
        source="monitor-largo",
        title="Título suficientemente largo " * 5,
        message="&" * 4000,
        severity="warning",
    )
    resultado = formatear_notificacion(noti)

    assert len(resultado) <= TELEGRAM_MAX_LENGTH
    assert resultado.endswith("…")
    assert not resultado[:-1].endswith(("&", "&a", "&am", "&amp"[:3]))
    # Todo carácter antes de '…' pertenece a entidades completas '&amp;'
    cuerpo = resultado.split("\n\n", 2)[-1][:-1]
    assert cuerpo.replace("&amp;", "") == ""


def test_formato_html_que_desborda_4096_se_escapa_y_trunca():
    """Si message_html=True supera 4096 chars con cabecera, se escapa y trunca de forma segura."""
    noti = NotificacionEntrada(
        source="monitor-largo",
        title="Cabecera suficientemente larga para superar el límite total " * 2,
        message="<b>" + ("X" * 3993) + "</b>",
        severity="info",
        include_header=True,
        message_html=True,
    )
    resultado = formatear_notificacion(noti)

    assert len(resultado) <= TELEGRAM_MAX_LENGTH
    assert resultado.endswith("…")
    assert "&lt;b&gt;" in resultado


def test_error_red_telegram_no_filtra_token(client, db_session):
    """Ante un httpx.ConnectError con URL en el mensaje, ni TelegramError ni la BD filtran el token."""
    token = settings.TELEGRAM_BOT_TOKEN
    url_con_token = f"https://api.telegram.org/bot{token}/sendMessage"
    noti = NotificacionEntrada(**NOTIFICACION_VALIDA)

    async def _simular_fallo_red(*_args, **_kwargs):
        raise httpx.ConnectError(f"Error conectando a {url_con_token}")

    cliente_mock = AsyncMock(spec=httpx.AsyncClient)
    cliente_mock.post = AsyncMock(side_effect=_simular_fallo_red)

    with pytest.raises(TelegramError) as exc_info:
        asyncio.run(enviar_notificacion(noti, client=cliente_mock))

    assert token not in str(exc_info.value)

    with patch(
        "app.services.telegram.obtener_cliente_http",
        return_value=cliente_mock,
    ):
        respuesta = client.post(
            "/api/v1/notifications",
            json=NOTIFICACION_VALIDA,
            headers=CABECERAS_VALIDAS,
        )

    assert respuesta.status_code == 502
    assert token not in respuesta.text
    registro = db_session.query(NotificacionDB).order_by(NotificacionDB.id.desc()).first()
    assert registro is not None
    assert registro.entregada is False
    assert registro.error is not None
    assert token not in registro.error


def test_fallback_html_malformado_reintenta_escapado():
    """Si Telegram responde 400 por parse entities con message_html=True, reintenta escapando HTML."""
    noti = NotificacionEntrada(
        source="app",
        title="Prueba",
        message="<b>Etiqueta sin cerrar",
        severity="info",
        include_header=False,
        message_html=True,
    )
    resp_400 = httpx.Response(
        400,
        text='{"ok":false,"error_code":400,"description":"Bad Request: can\'t parse entities"}',
    )
    resp_200 = httpx.Response(200, json={"ok": True, "result": {"message_id": 1}})

    cliente_mock = AsyncMock(spec=httpx.AsyncClient)
    cliente_mock.post = AsyncMock(side_effect=[resp_400, resp_200])

    asyncio.run(enviar_notificacion(noti, client=cliente_mock))

    assert cliente_mock.post.call_count == 2
    primer_texto = cliente_mock.post.call_args_list[0].kwargs["json"]["text"]
    segundo_texto = cliente_mock.post.call_args_list[1].kwargs["json"]["text"]
    assert primer_texto == "<b>Etiqueta sin cerrar"
    assert segundo_texto == "&lt;b&gt;Etiqueta sin cerrar"


def test_integridad_sqlite_pragmas_e_indice(db_session):
    """Verifica foreign_keys=ON, busy_timeout=10000 e índice en creada_en."""
    fk = db_session.execute(text("PRAGMA foreign_keys;")).scalar()
    timeout = db_session.execute(text("PRAGMA busy_timeout;")).scalar()
    indices = db_session.execute(
        text("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='notificaciones'")
    ).scalars().all()

    assert fk == 1
    assert timeout == 10000
    assert "ix_notificaciones_source" in indices
    assert "ix_notificaciones_creada_en" in indices
