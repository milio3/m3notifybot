"""Cliente asíncrono para la API de Telegram Bot."""

import logging
from typing import Any

import httpx

from app.core.config import settings
from app.schemas.notification import NotificacionEntrada
from app.utils.formatter import formatear_notificacion

logger = logging.getLogger(__name__)

TELEGRAM_CAPTION_MAX_LENGTH = 1024

_http_client: httpx.AsyncClient | None = None


def obtener_cliente_http() -> httpx.AsyncClient:
    """Obtiene o inicializa el cliente HTTP reutilizable con connection pooling."""
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(timeout=settings.HTTP_TIMEOUT_SECONDS)
    return _http_client


async def cerrar_cliente_http() -> None:
    """Cierra las conexiones del cliente HTTP persistente al detener el servicio."""
    global _http_client
    if _http_client is not None and not _http_client.is_closed:
        await _http_client.aclose()
        _http_client = None


class TelegramError(Exception):
    """Error al comunicarse con la API de Telegram."""


def _sanear_texto(texto: str) -> str:
    """Oculta el token del bot en cualquier mensaje destinado a logs o BD."""
    token = settings.TELEGRAM_BOT_TOKEN
    if token and token in texto:
        return texto.replace(token, "[REDACTED]")
    return texto


def _url_metodo(metodo: str) -> str:
    return f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/{metodo}"


async def _ejecutar_post_telegram(
    http_client: httpx.AsyncClient,
    metodo: str,
    **kwargs: Any,
) -> httpx.Response:
    """Ejecuta una llamada POST contra Telegram traduciendo errores de red sin filtrar la URL."""
    try:
        return await http_client.post(_url_metodo(metodo), **kwargs)
    except httpx.RequestError as exc:
        logger.error(
            "Error de conexión al comunicar con Telegram (%s): %s",
            metodo,
            _sanear_texto(f"{type(exc).__name__}: {exc}"),
        )
        raise TelegramError(
            f"Fallo de red o timeout al comunicar con Telegram: {type(exc).__name__}"
        ) from exc


async def enviar_notificacion(
    notificacion: NotificacionEntrada,
    client: httpx.AsyncClient | None = None,
) -> None:
    """Envía una notificación formateada como texto HTML al chat de Telegram."""
    http_client = client or obtener_cliente_http()
    texto = formatear_notificacion(notificacion)
    payload = {
        "chat_id": settings.TELEGRAM_CHAT_ID,
        "text": texto,
        "parse_mode": "HTML",
    }

    response = await _ejecutar_post_telegram(http_client, "sendMessage", json=payload)

    if (
        response.is_error
        and response.status_code == 400
        and notificacion.message_html
        and "parse entities" in response.text.lower()
    ):
        logger.warning(
            "Telegram rechazó el HTML de la notificación; reintentando con texto escapado"
        )
        payload_escapado = {
            "chat_id": settings.TELEGRAM_CHAT_ID,
            "text": formatear_notificacion(notificacion, forzar_escape=True),
            "parse_mode": "HTML",
        }
        response = await _ejecutar_post_telegram(
            http_client, "sendMessage", json=payload_escapado
        )

    if response.is_error:
        logger.error(
            "Error al enviar a Telegram: %s %s",
            response.status_code,
            _sanear_texto(response.text),
        )
        raise TelegramError(f"Error en la API de Telegram: {response.status_code}")

    logger.info(
        "Notificación enviada a Telegram — origen=%s severidad=%s",
        notificacion.source,
        notificacion.severity,
    )


async def enviar_foto(
    imagen_png: bytes,
    caption: str | None = None,
    *,
    nombre_archivo: str = "notificacion.png",
    client: httpx.AsyncClient | None = None,
) -> None:
    """Envía una imagen PNG al chat de Telegram mediante sendPhoto."""
    http_client = client or obtener_cliente_http()
    datos: dict[str, Any] = {"chat_id": str(settings.TELEGRAM_CHAT_ID)}
    if caption:
        datos["caption"] = caption[:TELEGRAM_CAPTION_MAX_LENGTH]

    archivos = {"photo": (nombre_archivo, imagen_png, "image/png")}
    response = await _ejecutar_post_telegram(
        http_client,
        "sendPhoto",
        data=datos,
        files=archivos,
    )

    if response.is_error:
        logger.error(
            "Error al enviar imagen a Telegram: %s %s",
            response.status_code,
            _sanear_texto(response.text),
        )
        raise TelegramError(f"Error en la API de Telegram: {response.status_code}")

    logger.info("Imagen enviada a Telegram (%s, %s bytes)", nombre_archivo, len(imagen_png))
