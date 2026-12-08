"""Dependencias de autenticación para los endpoints de la API."""

import secrets

from fastapi import Header, HTTPException, status

from app.core.config import settings


def verificar_api_key(
    x_api_key: str = Header(..., description="Clave API de autenticación"),
) -> None:
    """Valida la cabecera X-API-Key usando comparación en tiempo constante."""
    if not secrets.compare_digest(x_api_key, settings.NOTIFICATION_API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clave API inválida",
        )
