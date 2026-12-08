"""Endpoint de recepción de notificaciones."""

import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import obtener_sesion
from app.core.security import verificar_api_key
from app.models.notification import NotificacionDB
from app.schemas.notification import NotificacionEntrada, NotificacionRespuesta
from app.services.images.registry import (
    DatosPlantillaInvalidosError,
    PlantillaNoEncontradaError,
    generar_imagen_plantilla,
    validar_plantilla,
)
from app.services.telegram import TelegramError, enviar_foto, enviar_notificacion

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1",
    tags=["Notificaciones"],
    dependencies=[Depends(verificar_api_key)],
)


def _crear_registro(db: Session, notificacion: NotificacionEntrada) -> int:
    """Persiste la notificación inicial liberando la transacción antes de llamar a Telegram."""
    registro = NotificacionDB(
        source=notificacion.source,
        title=notificacion.title,
        message=notificacion.message,
        severity=notificacion.severity,
        entregada=False,
    )
    db.add(registro)
    db.commit()
    db.refresh(registro)
    return registro.id


def _actualizar_entrega(
    db: Session,
    registro_id: int,
    *,
    entregada: bool,
    error: str | None = None,
) -> None:
    """Actualiza el estado de entrega de una notificación ya persistida."""
    registro = db.get(NotificacionDB, registro_id)
    if registro is None:
        return
    registro.entregada = entregada
    registro.error = error
    db.commit()


async def _despachar_telegram(notificacion: NotificacionEntrada) -> None:
    """Envía la notificación por imagen si usa plantilla, con fallback a texto plano/HTML."""
    if notificacion.template is None or notificacion.template_data is None:
        await enviar_notificacion(notificacion)
        return

    try:
        imagen_png, caption = await asyncio.to_thread(
            generar_imagen_plantilla,
            notificacion.template,
            notificacion.template_data,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Error renderizando plantilla '%s'; enviando respaldo en texto: %s",
            notificacion.template,
            exc,
        )
        await enviar_notificacion(notificacion)
        return

    await enviar_foto(
        imagen_png,
        caption=caption,
        nombre_archivo=f"{notificacion.template}.png",
    )


@router.post(
    "/notifications",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=NotificacionRespuesta,
)
async def crear_notificacion(
    notificacion: NotificacionEntrada,
    db: Session = Depends(obtener_sesion),
):
    """Recibe una notificación, la persiste en SQLite y la envía a Telegram."""
    if notificacion.template is not None and notificacion.template_data is not None:
        try:
            validar_plantilla(notificacion.template, notificacion.template_data)
        except (PlantillaNoEncontradaError, DatosPlantillaInvalidosError) as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=str(exc),
            ) from exc

    registro_id = await asyncio.to_thread(_crear_registro, db, notificacion)

    logger.info(
        "Notificación recibida id=%s origen=%s severidad=%s plantilla=%s",
        registro_id,
        notificacion.source,
        notificacion.severity,
        notificacion.template or "texto",
    )

    try:
        await _despachar_telegram(notificacion)
    except TelegramError as exc:
        await asyncio.to_thread(
            _actualizar_entrega,
            db,
            registro_id,
            entregada=False,
            error=str(exc),
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="No se pudo entregar la notificación a Telegram",
        )

    await asyncio.to_thread(_actualizar_entrega, db, registro_id, entregada=True)
    return NotificacionRespuesta(status="accepted", id=registro_id)
