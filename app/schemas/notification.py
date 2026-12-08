"""Esquemas Pydantic para validación de notificaciones y previsualización de imágenes."""

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class NotificacionEntrada(BaseModel):
    """Payload de entrada para crear una notificación."""

    source: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Origen de la notificación",
    )
    title: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Título de la notificación",
    )
    message: str = Field(
        ...,
        min_length=1,
        max_length=4000,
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
    template: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        description="Identificador opcional de plantilla visual (sendPhoto)",
    )
    template_data: dict[str, Any] | None = Field(
        default=None,
        description="Datos estructurados requeridos cuando se especifica template",
    )

    @model_validator(mode="after")
    def validar_pareja_plantilla(self) -> "NotificacionEntrada":
        """Exige informar conjuntamente template y template_data."""
        if (self.template is None) != (self.template_data is None):
            raise ValueError(
                "Los campos 'template' y 'template_data' deben enviarse juntos"
            )
        return self


class NotificacionRespuesta(BaseModel):
    """Respuesta devuelta tras crear una notificación."""

    status: str
    id: int

    model_config = {"from_attributes": True}


class PrevisualizacionImagenEntrada(BaseModel):
    """Payload para generar una previsualización PNG sin enviarla a Telegram."""

    template: str = Field(..., min_length=1, max_length=64)
    template_data: dict[str, Any]
