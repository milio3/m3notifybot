"""Formateador de notificaciones para Telegram."""

import html
import re

from app.schemas.notification import NotificacionEntrada

TELEGRAM_MAX_LENGTH = 4096

_ICONOS_SEVERIDAD: dict[str, str] = {
    "info": "🔵",
    "warning": "🟠",
    "critical": "🔴",
    "success": "🟢",
}


def _truncar_html_escapado(texto: str, limite: int) -> str:
    """Recorta texto HTML escapado sin superar el límite ni partir entidades."""
    if len(texto) <= limite:
        return texto
    if limite <= 1:
        return "…"[:limite]

    recorte = texto[: limite - 1]
    # Evitar cortar una entidad HTML a medias (ej. '&amp' -> '&am')
    recorte = re.sub(r"&[a-zA-Z0-9#]*$", "", recorte).rstrip()
    return f"{recorte}…"


def formatear_notificacion(
    notificacion: NotificacionEntrada,
    *,
    forzar_escape: bool = False,
) -> str:
    """Convierte una notificación en texto HTML seguro para Telegram (<= 4096 chars)."""
    cabecera = ""
    if notificacion.include_header:
        icono = _ICONOS_SEVERIDAD.get(notificacion.severity, "🔔")
        titulo_escapado = html.escape(notificacion.title, quote=False)
        origen_escapado = html.escape(notificacion.source, quote=False)
        severidad_escapada = html.escape(notificacion.severity, quote=False)
        cabecera = (
            f"{icono} <b>{titulo_escapado}</b>\n\n"
            f"<b>Origen:</b> {origen_escapado}\n"
            f"<b>Nivel:</b> {severidad_escapada}\n\n"
        )

    usar_html = notificacion.message_html and not forzar_escape
    if usar_html and len(cabecera) + len(notificacion.message) <= TELEGRAM_MAX_LENGTH:
        return f"{cabecera}{notificacion.message}"

    cuerpo_escapado = html.escape(notificacion.message, quote=False)
    limite_cuerpo = max(0, TELEGRAM_MAX_LENGTH - len(cabecera))
    cuerpo_final = _truncar_html_escapado(cuerpo_escapado, limite_cuerpo)
    return f"{cabecera}{cuerpo_final}"
