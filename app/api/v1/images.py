"""Endpoints de consulta y previsualización de plantillas visuales."""

import asyncio

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.security import verificar_api_key
from app.schemas.notification import PrevisualizacionImagenEntrada
from app.services.images.registry import (
    DatosPlantillaInvalidosError,
    PlantillaNoEncontradaError,
    generar_imagen_plantilla,
    listar_plantillas,
)

router = APIRouter(
    prefix="/api/v1/images",
    tags=["Imágenes"],
    dependencies=[Depends(verificar_api_key)],
)


@router.get("/templates", status_code=status.HTTP_200_OK)
def obtener_plantillas():
    """Devuelve el catálogo de plantillas de imagen disponibles."""
    return {"templates": listar_plantillas()}


@router.post(
    "/preview",
    status_code=status.HTTP_200_OK,
    responses={200: {"content": {"image/png": {}}}},
)
async def previsualizar_imagen(solicitud: PrevisualizacionImagenEntrada):
    """Genera y devuelve la imagen PNG en memoria sin enviarla a Telegram."""
    try:
        imagen_png, _ = await asyncio.to_thread(
            generar_imagen_plantilla,
            solicitud.template,
            solicitud.template_data,
        )
    except (PlantillaNoEncontradaError, DatosPlantillaInvalidosError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    return Response(content=imagen_png, media_type="image/png")
