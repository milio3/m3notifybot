"""Registro extensible de plantillas de imagen por aplicación."""

from dataclasses import dataclass
from typing import Any, Callable

from pydantic import BaseModel, ValidationError

from app.services.images.opusdca import (
    DatosOpusDCAResumen,
    construir_caption_opusdca,
    renderizar_opusdca_resumen,
)


class PlantillaNoEncontradaError(KeyError):
    """La plantilla solicitada no existe en el registro."""


class DatosPlantillaInvalidosError(ValueError):
    """Los datos enviados no cumplen el esquema de la plantilla."""


@dataclass(frozen=True)
class PlantillaImagen:
    """Definición de una plantilla visual registrada."""

    esquema: type[BaseModel]
    renderizar: Callable[[Any], bytes]
    caption: Callable[[Any], str]


PLANTILLAS_IMAGEN: dict[str, PlantillaImagen] = {
    "opusdca_resumen": PlantillaImagen(
        esquema=DatosOpusDCAResumen,
        renderizar=renderizar_opusdca_resumen,
        caption=construir_caption_opusdca,
    ),
}


def listar_plantillas() -> list[str]:
    """Devuelve los identificadores de plantillas registradas en orden alfabético."""
    return sorted(PLANTILLAS_IMAGEN.keys())


def validar_plantilla(nombre: str, datos: dict[str, Any]) -> tuple[PlantillaImagen, BaseModel]:
    """Valida que la plantilla exista y que los datos cumplan su esquema Pydantic."""
    plantilla = PLANTILLAS_IMAGEN.get(nombre)
    if plantilla is None:
        raise PlantillaNoEncontradaError(f"Plantilla desconocida: {nombre}")
    try:
        modelo = plantilla.esquema.model_validate(datos)
    except ValidationError as exc:
        raise DatosPlantillaInvalidosError(str(exc)) from exc
    return plantilla, modelo


def generar_imagen_plantilla(nombre: str, datos: dict[str, Any]) -> tuple[bytes, str]:
    """Valida los datos y renderiza la imagen PNG junto a su caption breve."""
    plantilla, modelo = validar_plantilla(nombre, datos)
    return plantilla.renderizar(modelo), plantilla.caption(modelo)
