"""Esquemas Pydantic para validación de notificaciones entrantes y salientes."""

from typing import Literal

from pydantic import BaseModel, Field


class NotificacionEntrada(BaseModel):
    """Payload de entrada para crear una notificación.

    Campos:
        source: origen de la notificación (ej. "monitoring", "mi-app").
        title: título breve del evento.
        message: cuerpo del mensaje (máximo 4000 caracteres).
        severity: nivel de severidad (info, warning, critical, success).
        include_header: indica si se incluye la cabecera estándar en Telegram.
        message_html: indica si el cuerpo del mensaje ya viene formateado en HTML de Telegram.
    """

    source: str = Field(
        ..., min_length=1, max_length=100,
        description="Origen de la notificación",
    )
    title: str = Field(
        ..., min_length=1, max_length=200,
        description="Título de la notificación",
    )
    message: str = Field(
        ..., min_length=1, max_length=4000,
        description="Cuerpo del mensaje",
    )
    severity: Literal["info", "warning", "critical", "success"] = Field(
        default="info",
        description="Nivel: info, warning, critical, success",
    )
    include_header: bool = Field(
        default=True,
        description="Incluir cabecera estándar (título, origen y nivel) en Telegram",
    )
    message_html: bool = Field(
        default=False,
        description="Si es True, permite etiquetas HTML de Telegram en el cuerpo sin escapar",
    )


class NotificacionRespuesta(BaseModel):
    """Respuesta devuelta tras crear una notificación."""

    status: str
    id: int

    model_config = {"from_attributes": True}
