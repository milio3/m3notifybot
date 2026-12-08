"""Plantilla visual monocroma en formato lista para el resumen diario de OpusDCA."""

from pydantic import BaseModel, Field
from PIL import Image, ImageDraw

from app.services.images.base import (
    SIN_VALOR,
    cargar_fuente,
    exportar_png,
    fecha_hora_madrid,
    fmt_pct,
    fmt_usdc,
    formatear_es,
    medir_texto,
)

ANCHO_LIENZO = 480
MARGEN_X = 24
X_DER = ANCHO_LIENZO - MARGEN_X  # 456 px

FONDO = "#B4BAC4"
CABECERA_FONDO = "#111214"
CABECERA_TEXTO = "#F4F6F9"
CABECERA_META = "#AEB6C2"
AMARILLO_SIM = "#F2C94C"

NEGRO = "#111214"
GRIS_TEXTO = "#2D333C"

VERDE = "#074E2B"
ROJO = "#8F1822"


class DatosOpusDCAResumen(BaseModel):
    """Datos estructurados para generar la tarjeta de resumen diario de OpusDCA."""

    modo: str = Field(..., min_length=1, max_length=32)
    simbolo: str = Field(..., min_length=1, max_length=32)
    precio_actual: float = Field(..., ge=0)
    sesion_activa: bool = True
    sesion_codigo: str | None = Field(default=None, max_length=40)
    capa_activa: str | None = Field(default=None, max_length=16)
    wap_usdc: float | None = Field(default=None, ge=0)
    proximo_tp_usdc: float | None = Field(default=None, ge=0)
    proximo_tp_capa: str | None = Field(default=None, max_length=24)
    proximo_tp_distancia_pct: float | None = None
    pnl_realizado_usdc: float | None = None
    pnl_variacion_usdc: float | None = None
    pnl_variacion_desde: str | None = Field(default=None, max_length=32)
    pnl_flotante_usdc: float | None = None
    pnl_flotante_pct: float | None = None
    fecha_hora: str | None = Field(default=None, max_length=32)


def _color_pnl(valor: float | None) -> str:
    if valor is None:
        return NEGRO
    redondeado = round(float(valor), 2)
    if redondeado > 0:
        return VERDE
    if redondeado < 0:
        return ROJO
    return NEGRO


def _dibujar_segmentos(
    draw: ImageDraw.ImageDraw,
    x_inicio: int,
    y_baseline: int,
    segmentos: list[tuple[str, object, str, int]],
) -> None:
    """Dibuja varios fragmentos de texto en línea por baseline con separación opcional."""
    cursor_x = x_inicio
    for texto, fuente, color, gap_despues in segmentos:
        if not texto:
            continue
        draw.text((cursor_x, y_baseline), texto, font=fuente, fill=color, anchor="ls")
        ancho, _ = medir_texto(draw, texto, fuente)
        cursor_x += ancho + gap_despues


def _dibujar_cabecera(draw: ImageDraw.ImageDraw, datos: DatosOpusDCAResumen) -> int:
    alto_cab = 84
    draw.rectangle((0, 0, ANCHO_LIENZO, alto_cab), fill=CABECERA_FONDO)

    f_marca = cargar_fuente("bold", 28)
    f_sim = cargar_fuente("bold", 17)
    f_meta = cargar_fuente("mono", 17)

    modo = datos.modo.strip().upper()
    segmentos_titulo = [("OPUSDCA", f_marca, CABECERA_TEXTO, 14)]
    if "REAL" not in modo:
        segmentos_titulo.append((modo, f_sim, AMARILLO_SIM, 0))
    _dibujar_segmentos(draw, MARGEN_X, 42, segmentos_titulo)

    fecha_texto = datos.fecha_hora or fecha_hora_madrid()
    linea_meta = f"{datos.simbolo.strip().upper()} · {fecha_texto}"
    draw.text((MARGEN_X, 54), linea_meta, font=f_meta, fill=CABECERA_META, anchor="la")
    return alto_cab


def _dibujar_precio_actual(draw: ImageDraw.ImageDraw, y_inicio: int, precio: float) -> int:
    f_etiqueta = cargar_fuente("bold", 16)
    f_cifra = cargar_fuente("bold", 44)
    f_unidad = cargar_fuente("semibold", 22)

    draw.text((MARGEN_X, y_inicio + 16), "PRECIO ACTUAL", font=f_etiqueta, fill=GRIS_TEXTO, anchor="la")
    _dibujar_segmentos(
        draw,
        MARGEN_X,
        y_inicio + 78,
        [
            (formatear_es(precio, decimales=2), f_cifra, NEGRO, 8),
            ("USDC", f_unidad, GRIS_TEXTO, 0),
        ],
    )

    y_regla = y_inicio + 96
    draw.line((MARGEN_X, y_regla, X_DER, y_regla), fill=NEGRO, width=2)
    return y_regla + 2


def _dibujar_sesion(
    draw: ImageDraw.ImageDraw,
    y_inicio: int,
    datos: DatosOpusDCAResumen,
) -> int:
    f_cab = cargar_fuente("mono_bold", 17)
    f_lbl = cargar_fuente("semibold", 20)
    f_val = cargar_fuente("bold", 24)
    f_extra = cargar_fuente("semibold", 19)

    if not datos.sesion_activa:
        draw.text(
            (MARGEN_X, y_inicio + 14),
            "SESIÓN",
            font=cargar_fuente("bold", 16),
            fill=GRIS_TEXTO,
            anchor="la",
        )
        draw.text(
            (MARGEN_X, y_inicio + 42),
            "Sin sesión activa",
            font=cargar_fuente("semibold", 22),
            fill=GRIS_TEXTO,
            anchor="la",
        )
        return y_inicio + 82

    titulo_sesion = f"SESIÓN · {datos.sesion_codigo}" if datos.sesion_codigo else "SESIÓN"
    draw.text((MARGEN_X, y_inicio + 14), titulo_sesion, font=f_cab, fill=NEGRO, anchor="la")

    if not datos.capa_activa:
        _dibujar_segmentos(
            draw,
            MARGEN_X,
            y_inicio + 64,
            [
                ("Estado:", f_lbl, GRIS_TEXTO, 8),
                ("Esperando entrada", cargar_fuente("bold", 22), NEGRO, 0),
            ],
        )
        _dibujar_segmentos(
            draw,
            MARGEN_X,
            y_inicio + 100,
            [
                ("TP:", f_lbl, GRIS_TEXTO, 8),
                (SIN_VALOR, cargar_fuente("bold", 22), GRIS_TEXTO, 0),
            ],
        )
        y_regla = y_inicio + 122
        draw.line((MARGEN_X, y_regla, X_DER, y_regla), fill=NEGRO, width=2)
        return y_regla + 2

    # Lista vertical de posición abierta alineada a la izquierda
    _dibujar_segmentos(
        draw,
        MARGEN_X,
        y_inicio + 64,
        [
            ("Capa:", f_lbl, GRIS_TEXTO, 8),
            (datos.capa_activa, f_val, NEGRO, 0),
        ],
    )

    wap_txt = fmt_usdc(datos.wap_usdc, con_unidad=True) if datos.wap_usdc is not None else SIN_VALOR
    _dibujar_segmentos(
        draw,
        MARGEN_X,
        y_inicio + 102,
        [
            ("WAP:", f_lbl, GRIS_TEXTO, 8),
            (wap_txt, f_val, NEGRO, 0),
        ],
    )

    etiqueta_tp = f"TP ({datos.proximo_tp_capa}):" if datos.proximo_tp_capa else "TP:"
    if datos.proximo_tp_usdc is not None:
        segmentos_tp = [
            (etiqueta_tp, f_lbl, GRIS_TEXTO, 8),
            (fmt_usdc(datos.proximo_tp_usdc, con_unidad=True), f_val, NEGRO, 8),
        ]
        if datos.proximo_tp_distancia_pct is not None:
            segmentos_tp.append(
                (f"({fmt_pct(datos.proximo_tp_distancia_pct, con_signo=True)})", f_extra, GRIS_TEXTO, 0)
            )
    else:
        segmentos_tp = [(etiqueta_tp, f_lbl, GRIS_TEXTO, 8), (SIN_VALOR, f_val, GRIS_TEXTO, 0)]
    _dibujar_segmentos(draw, MARGEN_X, y_inicio + 140, segmentos_tp)

    y_regla = y_inicio + 164
    draw.line((MARGEN_X, y_regla, X_DER, y_regla), fill=NEGRO, width=2)
    return y_regla + 2


def _dibujar_pnl(
    draw: ImageDraw.ImageDraw,
    y_inicio: int,
    datos: DatosOpusDCAResumen,
) -> int:
    f_etiqueta = cargar_fuente("bold", 16)
    f_pnl = cargar_fuente("bold", 42)
    f_unidad = cargar_fuente("semibold", 22)
    f_var_num = cargar_fuente("bold", 20)
    f_var_txt = cargar_fuente("regular", 19)
    f_lbl = cargar_fuente("semibold", 20)
    f_flot = cargar_fuente("bold", 22)
    f_flot_pct = cargar_fuente("semibold", 19)

    draw.text((MARGEN_X, y_inicio + 16), "PNL REALIZADO", font=f_etiqueta, fill=GRIS_TEXTO, anchor="la")

    pnl = datos.pnl_realizado_usdc
    cifra_pnl = formatear_es(pnl, decimales=2, con_signo=True) if pnl is not None else SIN_VALOR
    segmentos_pnl = [(cifra_pnl, f_pnl, _color_pnl(pnl), 8)]
    if pnl is not None:
        segmentos_pnl.append(("USDC", f_unidad, GRIS_TEXTO, 0))
    _dibujar_segmentos(draw, MARGEN_X, y_inicio + 78, segmentos_pnl)

    if datos.pnl_variacion_usdc is not None and datos.pnl_variacion_desde:
        _dibujar_segmentos(
            draw,
            MARGEN_X,
            y_inicio + 106,
            [
                (
                    fmt_usdc(datos.pnl_variacion_usdc, con_signo=True, con_unidad=True),
                    f_var_num,
                    _color_pnl(datos.pnl_variacion_usdc),
                    6,
                ),
                (f"· {datos.pnl_variacion_desde}", f_var_txt, GRIS_TEXTO, 0),
            ],
        )
    else:
        draw.text((MARGEN_X, y_inicio + 106), "Acumulado de la sesión", font=f_var_txt, fill=GRIS_TEXTO, anchor="ls")

    if datos.capa_activa and datos.pnl_flotante_usdc is not None:
        color_flot = _color_pnl(datos.pnl_flotante_usdc)
        segmentos_flot = [
            ("Flotante:", f_lbl, GRIS_TEXTO, 8),
            (fmt_usdc(datos.pnl_flotante_usdc, con_signo=True, con_unidad=True), f_flot, color_flot, 8),
        ]
        if datos.pnl_flotante_pct is not None:
            segmentos_flot.append(
                (f"({fmt_pct(datos.pnl_flotante_pct, con_signo=True)})", f_flot_pct, color_flot, 0)
            )
        _dibujar_segmentos(draw, MARGEN_X, y_inicio + 140, segmentos_flot)
        return y_inicio + 160

    return y_inicio + 128


def _calcular_alto_lienzo(datos: DatosOpusDCAResumen) -> int:
    if not datos.sesion_activa:
        return 264
    if datos.capa_activa:
        return 508 if datos.pnl_flotante_usdc is not None else 476
    return 434


def renderizar_opusdca_resumen(datos: DatosOpusDCAResumen) -> bytes:
    """Genera la tarjeta PNG en formato lista vertical optimizada para móvil."""
    alto = _calcular_alto_lienzo(datos)
    imagen = Image.new("RGB", (ANCHO_LIENZO, alto), color=FONDO)
    draw = ImageDraw.Draw(imagen)

    y = _dibujar_cabecera(draw, datos)
    y = _dibujar_precio_actual(draw, y, datos.precio_actual)
    y = _dibujar_sesion(draw, y, datos)

    if datos.sesion_activa:
        _dibujar_pnl(draw, y, datos)

    return exportar_png(imagen)


def construir_caption_opusdca(datos: DatosOpusDCAResumen) -> str:
    """Construye un caption breve para previsualizar la alerta en notificaciones push."""
    precio = fmt_usdc(datos.precio_actual, con_unidad=True)
    if not datos.sesion_activa:
        return f"OpusDCA · {datos.simbolo} · {precio} · Sin sesión activa"

    estado = datos.capa_activa or "Esperando entrada"
    if datos.pnl_realizado_usdc is not None:
        pnl = fmt_usdc(datos.pnl_realizado_usdc, con_signo=True, con_unidad=True)
        return f"OpusDCA · {datos.simbolo} · {precio} · {estado} · PnL {pnl}"
    return f"OpusDCA · {datos.simbolo} · {precio} · {estado}"
