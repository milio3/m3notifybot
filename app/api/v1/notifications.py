"""Endpoint de recepción de notificaciones."""

import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import obtener_sesion
from app.core.security import verificar_api_key
from app.models.notification import NotificacionDB
from app.schemas.notification import NotificacionEntrada, NotificacionRespuesta
from app.services.telegram import TelegramError, enviar_notificacion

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
    registro_id = await asyncio.to_thread(_crear_registro, db, notificacion)

    logger.info(
        "Notificación recibida id=%s origen=%s severidad=%s",
        registro_id,
        notificacion.source,
        notificacion.severity,
    )

    try:
        await enviar_notificacion(notificacion)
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
