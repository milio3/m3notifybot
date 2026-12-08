"""Utilidades base para el renderizado PNG en memoria con Pillow."""

import io
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

EstiloFuente = Literal["regular", "semibold", "bold", "mono", "mono_bold"]
Fuente = ImageFont.FreeTypeFont | ImageFont.ImageFont

ZONA_MADRID = ZoneInfo("Europe/Madrid")
SIN_VALOR = "--"

_DIR_FUENTES_APP = Path(__file__).resolve().parents[2] / "assets" / "fonts"

_RUTAS_FUENTES: dict[EstiloFuente, tuple[str, ...]] = {
    "regular": (
        str(_DIR_FUENTES_APP / "Inter-Regular.ttf"),
        str(_DIR_FUENTES_APP / "DejaVuSans.ttf"),
        r"C:\Windows\Fonts\segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ),
    "semibold": (
        str(_DIR_FUENTES_APP / "Inter-SemiBold.ttf"),
        str(_DIR_FUENTES_APP / "DejaVuSans-Bold.ttf"),
        r"C:\Windows\Fonts\seguisb.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ),
    "bold": (
        str(_DIR_FUENTES_APP / "Inter-Bold.ttf"),
        str(_DIR_FUENTES_APP / "DejaVuSans-Bold.ttf"),
        r"C:\Windows\Fonts\segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ),
    "mono": (
        str(_DIR_FUENTES_APP / "JetBrainsMono-Regular.ttf"),
        str(_DIR_FUENTES_APP / "DejaVuSansMono.ttf"),
        r"C:\Windows\Fonts\consola.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ),
    "mono_bold": (
        str(_DIR_FUENTES_APP / "JetBrainsMono-Bold.ttf"),
        str(_DIR_FUENTES_APP / "DejaVuSansMono-Bold.ttf"),
        r"C:\Windows\Fonts\consolab.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    ),
}


@lru_cache(maxsize=64)
def cargar_fuente(estilo: EstiloFuente, tamano: int) -> Fuente:
    """Carga una fuente TrueType multiplataforma con caché en memoria."""
    for ruta in _RUTAS_FUENTES[estilo]:
        if Path(ruta).is_file():
            try:
                return ImageFont.truetype(ruta, size=tamano)
            except OSError:
                continue
    return ImageFont.load_default(size=tamano)


def formatear_es(valor: float, decimales: int = 2, con_signo: bool = False) -> str:
    """Formatea un número en formato español (miles con punto, decimales con coma)."""
    numero = round(float(valor), decimales)
    entero, _, fraccion = f"{abs(numero):,.{decimales}f}".partition(".")
    cuerpo = entero.replace(",", ".") + (f",{fraccion}" if decimales > 0 else "")
    if numero < 0:
        return f"-{cuerpo}"
    if con_signo and numero > 0:
        return f"+{cuerpo}"
    return cuerpo


def fmt_usdc(valor: float, con_signo: bool = False, con_unidad: bool = False) -> str:
    """Formatea un importe en USDC con 2 decimales."""
    cifra = formatear_es(valor, decimales=2, con_signo=con_signo)
    return f"{cifra} USDC" if con_unidad else cifra


def fmt_pct(valor: float, con_signo: bool = False) -> str:
    """Formatea un porcentaje en español con espacio antes del símbolo."""
    return f"{formatear_es(valor, decimales=2, con_signo=con_signo)} %"


def fecha_hora_madrid(ahora: datetime | None = None) -> str:
    """Devuelve 'dd/mm · HH:MM' en zona horaria Europe/Madrid."""
    momento = ahora.astimezone(ZONA_MADRID) if ahora else datetime.now(ZONA_MADRID)
    return momento.strftime("%d/%m · %H:%M")


def medir_texto(draw: ImageDraw.ImageDraw, texto: str, fuente: Fuente) -> tuple[int, int]:
    """Calcula ancho y alto visuales reales de un texto con la fuente indicada."""
    izquierda, arriba, derecha, abajo = draw.textbbox((0, 0), texto, font=fuente)
    return int(derecha - izquierda), int(abajo - arriba)


def dibujar_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    texto: str,
    fuente: Fuente,
    fondo: str,
    borde: str,
    color_texto: str,
    *,
    punto_color: str | None = None,
    pad_x: int = 12,
    pad_y: int = 6,
    radio: int = 6,
) -> int:
    """Dibuja una etiqueta sobria redondeada y devuelve su ancho total en píxeles."""
    izquierda, arriba, derecha, abajo = draw.textbbox((0, 0), texto, font=fuente)
    ancho_texto = int(derecha - izquierda)
    alto_texto = int(abajo - arriba)

    tamano_punto = 7 if punto_color else 0
    hueco_punto = 7 if punto_color else 0
    ancho_total = pad_x * 2 + tamano_punto + hueco_punto + ancho_texto
    alto_total = max(24, alto_texto + pad_y * 2)

    draw.rounded_rectangle(
        (x, y, x + ancho_total, y + alto_total),
        radius=radio,
        fill=fondo,
        outline=borde,
        width=1,
    )

    cursor_x = x + pad_x
    centro_y = y + alto_total / 2
    if punto_color:
        r = tamano_punto / 2
        draw.ellipse(
            (cursor_x, centro_y - r, cursor_x + tamano_punto, centro_y + r),
            fill=punto_color,
        )
        cursor_x += tamano_punto + hueco_punto

    texto_y = y + (alto_total - alto_texto) / 2 - arriba
    draw.text((cursor_x - izquierda, texto_y), texto, font=fuente, fill=color_texto)
    return ancho_total


def exportar_png(imagen: Image.Image) -> bytes:
    """Serializa la imagen Pillow en memoria como PNG optimizado."""
    buffer = io.BytesIO()
    imagen.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()
