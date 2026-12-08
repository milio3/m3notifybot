"""Plantilla visual editorial sobria para el resumen diario de OpusDCA."""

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

ANCHO_LIENZO = 640
ESPINA = 4
MARGEN_IZQ = 32
MARGEN_DER = 28
X_DER = ANCHO_LIENZO - MARGEN_DER  # 612 px

# Paleta editorial mate (sin cajas ni brillos web)
FONDO = "#0F1217"
BANDA_SESION = "#161B23"
BORDE_BANDA = "#242B36"
DIVISOR = "#222934"

TEXTO_PRINCIPAL = "#EDF1F6"
TEXTO_SECUNDARIO = "#8E97A6"
TEXTO_APAGADO = "#5F6878"

VIOLETA = "#B9A3F5"
ESPINA_COLOR = "#9B84E8"
VERDE = "#7FCF94"
ROJO = "#E6737A"
AMBAR = "#DEB970"

# Rejilla exacta de glifos pixel-art de OpusDCA (6 filas)
_GLIFOS_OPUS: tuple[tuple[str, ...], ...] = (
    ("####", "#..#", "#..#", "#..#", "#..#", "####"),  # O
    ("####", "#..#", "#..#", "####", "#...", "#..."),  # P
    ("#..#", "#..#", "#..#", "#..#", "#..#", ".##."),  # U
    ("####", "#...", "####", "...#", "...#", "####"),  # S
)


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
        return TEXTO_PRINCIPAL
    redondeado = round(float(valor), 2)
    if redondeado > 0:
        return VERDE
    if redondeado < 0:
        return ROJO
    return TEXTO_PRINCIPAL


def _dibujar_logo_opus(draw: ImageDraw.ImageDraw, x: int, y: int, escala: int = 4) -> int:
    cursor_x = x
    for idx, glifo in enumerate(_GLIFOS_OPUS):
        if idx > 0:
            cursor_x += escala
        for fila_idx, fila in enumerate(glifo):
            for col_idx, celda in enumerate(fila):
                if celda == "#":
                    px = cursor_x + col_idx * escala
                    py = y + fila_idx * escala
                    draw.rectangle((px, py, px + escala - 1, py + escala - 1), fill=VIOLETA)
        cursor_x += len(glifo[0]) * escala
    return cursor_x - x


def _dibujar_cabecera(draw: ImageDraw.ImageDraw, datos: DatosOpusDCAResumen) -> int:
    ancho_logo = _dibujar_logo_opus(draw, MARGEN_IZQ, 22, escala=4)
    f_dca = cargar_fuente("mono_bold", 16)
    f_sub = cargar_fuente("regular", 13)
    f_modo = cargar_fuente("bold", 13)
    f_fecha = cargar_fuente("mono", 13)

    draw.text((MARGEN_IZQ + ancho_logo + 8, 46), "DCA", font=f_dca, fill=TEXTO_PRINCIPAL, anchor="ls")
    simbolo = datos.simbolo.strip().upper()
    draw.text(
        (MARGEN_IZQ, 56),
        f"Resumen diario · {simbolo}",
        font=f_sub,
        fill=TEXTO_SECUNDARIO,
        anchor="la",
    )

    modo = datos.modo.strip().upper()
    color_modo = VERDE if "REAL" in modo else AMBAR
    ancho_modo, alto_modo = medir_texto(draw, modo, f_modo)
    draw.text((X_DER, 24), modo, font=f_modo, fill=color_modo, anchor="ra")
    punto_x = X_DER - ancho_modo - 13
    punto_cy = 24 + alto_modo / 2 + 1
    draw.ellipse((punto_x, punto_cy - 3, punto_x + 6, punto_cy + 3), fill=color_modo)

    fecha_texto = datos.fecha_hora or fecha_hora_madrid()
    draw.text((X_DER, 56), fecha_texto, font=f_fecha, fill=TEXTO_SECUNDARIO, anchor="ra")

    y_divisor = 86
    draw.line((MARGEN_IZQ, y_divisor, X_DER, y_divisor), fill=BORDE_BANDA, width=1)
    return y_divisor


def _dibujar_importe_con_unidad(
    draw: ImageDraw.ImageDraw,
    x: int,
    y_baseline: int,
    cifra: str,
    color_cifra: str,
    tamano_cifra: int,
    tamano_unidad: int,
    *,
    unidad: str = "USDC",
) -> None:
    f_cifra = cargar_fuente("bold", tamano_cifra)
    f_unidad = cargar_fuente("regular", tamano_unidad)
    draw.text((x, y_baseline), cifra, font=f_cifra, fill=color_cifra, anchor="ls")
    if unidad:
        ancho_cifra, _ = medir_texto(draw, cifra, f_cifra)
        draw.text(
            (x + ancho_cifra + 8, y_baseline),
            unidad,
            font=f_unidad,
            fill=TEXTO_SECUNDARIO,
            anchor="ls",
        )


def _dibujar_precio_actual(draw: ImageDraw.ImageDraw, y_inicio: int, precio: float) -> int:
    """Zona 1: Precio actual aislado y protagonista."""
    f_etiqueta = cargar_fuente("semibold", 12)
    draw.text((MARGEN_IZQ, y_inicio + 18), "PRECIO ACTUAL", font=f_etiqueta, fill=TEXTO_SECUNDARIO, anchor="la")
    _dibujar_importe_con_unidad(
        draw,
        MARGEN_IZQ,
        y_inicio + 76,
        formatear_es(precio, decimales=2),
        TEXTO_PRINCIPAL,
        42,
        18,
    )
    return y_inicio + 96


def _dibujar_banda_sesion(
    draw: ImageDraw.ImageDraw,
    y_inicio: int,
    datos: DatosOpusDCAResumen,
) -> int:
    """Zona 2: Banda tonal continua con sesión, capa activa, WAP y próximo TP."""
    if not datos.sesion_activa:
        alto = 82
    elif datos.capa_activa:
        alto = 192
    else:
        alto = 112

    y_fin = y_inicio + alto
    draw.rectangle((ESPINA, y_inicio, ANCHO_LIENZO, y_fin), fill=BANDA_SESION)
    draw.line((ESPINA, y_inicio, ANCHO_LIENZO, y_inicio), fill=BORDE_BANDA, width=1)
    draw.line((ESPINA, y_fin, ANCHO_LIENZO, y_fin), fill=BORDE_BANDA, width=1)

    f_etiqueta = cargar_fuente("semibold", 12)
    f_codigo = cargar_fuente("mono_bold", 15)

    draw.text((MARGEN_IZQ, y_inicio + 20), "SESIÓN", font=f_etiqueta, fill=TEXTO_SECUNDARIO, anchor="la")

    if not datos.sesion_activa:
        f_aviso = cargar_fuente("regular", 16)
        draw.text(
            (MARGEN_IZQ, y_inicio + 46),
            "Sin sesión activa en este momento",
            font=f_aviso,
            fill=TEXTO_SECUNDARIO,
            anchor="la",
        )
        return y_fin

    if datos.sesion_codigo:
        draw.text((X_DER, y_inicio + 18), datos.sesion_codigo, font=f_codigo, fill=TEXTO_PRINCIPAL, anchor="ra")

    if not datos.capa_activa:
        f_estado = cargar_fuente("semibold", 18)
        f_sub = cargar_fuente("regular", 15)
        draw.text((MARGEN_IZQ, y_inicio + 64), "Esperando entrada", font=f_estado, fill=AMBAR, anchor="la")
        ancho_est, _ = medir_texto(draw, "Esperando entrada", f_estado)
        draw.text(
            (MARGEN_IZQ + ancho_est + 6, y_inicio + 66),
            "· sin capas",
            font=f_sub,
            fill=TEXTO_SECUNDARIO,
            anchor="la",
        )
        draw.text((X_DER, y_inicio + 66), f"Próximo TP  {SIN_VALOR}", font=f_sub, fill=TEXTO_APAGADO, anchor="ra")
        return y_fin

    # Posición abierta: Capa activa + WAP + Próximo TP
    f_sublabel = cargar_fuente("regular", 13)
    f_capa = cargar_fuente("bold", 28)
    f_wap = cargar_fuente("semibold", 24)
    f_tp_label = cargar_fuente("regular", 15)
    f_tp_capa = cargar_fuente("regular", 14)
    f_tp_valor = cargar_fuente("semibold", 21)
    f_tp_dist = cargar_fuente("regular", 15)

    draw.text((MARGEN_IZQ, y_inicio + 54), "Capa activa", font=f_sublabel, fill=TEXTO_SECUNDARIO, anchor="la")
    draw.text((MARGEN_IZQ, y_inicio + 76), datos.capa_activa, font=f_capa, fill=VIOLETA, anchor="la")

    x_col2 = 330
    draw.text((x_col2, y_inicio + 54), "Entrada media (WAP)", font=f_sublabel, fill=TEXTO_SECUNDARIO, anchor="la")
    wap_texto = fmt_usdc(datos.wap_usdc, con_unidad=True) if datos.wap_usdc is not None else SIN_VALOR
    draw.text((x_col2, y_inicio + 78), wap_texto, font=f_wap, fill=TEXTO_PRINCIPAL, anchor="la")

    y_sep = y_inicio + 130
    draw.line((MARGEN_IZQ, y_sep, X_DER, y_sep), fill=DIVISOR, width=1)

    cy_tp = y_inicio + 161
    draw.text((MARGEN_IZQ, cy_tp), "Próximo TP", font=f_tp_label, fill=TEXTO_SECUNDARIO, anchor="lm")
    if datos.proximo_tp_capa:
        ancho_lbl, _ = medir_texto(draw, "Próximo TP", f_tp_label)
        draw.text(
            (MARGEN_IZQ + ancho_lbl + 8, cy_tp),
            f"({datos.proximo_tp_capa})",
            font=f_tp_capa,
            fill=TEXTO_APAGADO,
            anchor="lm",
        )

    if datos.proximo_tp_usdc is not None:
        tp_texto = fmt_usdc(datos.proximo_tp_usdc, con_unidad=True)
        if datos.proximo_tp_distancia_pct is not None:
            dist_texto = fmt_pct(datos.proximo_tp_distancia_pct, con_signo=True)
            ancho_dist, _ = medir_texto(draw, dist_texto, f_tp_dist)
            draw.text((X_DER, cy_tp), dist_texto, font=f_tp_dist, fill=TEXTO_SECUNDARIO, anchor="rm")
            draw.text(
                (X_DER - ancho_dist - 10, cy_tp),
                tp_texto,
                font=f_tp_valor,
                fill=VIOLETA,
                anchor="rm",
            )
        else:
            draw.text((X_DER, cy_tp), tp_texto, font=f_tp_valor, fill=VIOLETA, anchor="rm")
    else:
        draw.text((X_DER, cy_tp), SIN_VALOR, font=f_tp_valor, fill=TEXTO_APAGADO, anchor="rm")

    return y_fin


def _dibujar_zona_pnl(
    draw: ImageDraw.ImageDraw,
    y_inicio: int,
    datos: DatosOpusDCAResumen,
) -> int:
    """Zona 3: PnL realizado, diferencia respecto a ayer y PnL flotante."""
    f_etiqueta = cargar_fuente("semibold", 12)
    f_detalle = cargar_fuente("regular", 14)
    f_detalle_semi = cargar_fuente("semibold", 14)
    f_flotante = cargar_fuente("semibold", 22)
    f_flotante_pct = cargar_fuente("regular", 15)

    draw.text((MARGEN_IZQ, y_inicio + 20), "PNL REALIZADO", font=f_etiqueta, fill=TEXTO_SECUNDARIO, anchor="la")

    pnl = datos.pnl_realizado_usdc
    cifra_pnl = formatear_es(pnl, decimales=2, con_signo=True) if pnl is not None else SIN_VALOR
    _dibujar_importe_con_unidad(
        draw,
        MARGEN_IZQ,
        y_inicio + 76,
        cifra_pnl,
        _color_pnl(pnl),
        32,
        16,
        unidad="USDC" if pnl is not None else "",
    )

    if datos.pnl_variacion_usdc is not None and datos.pnl_variacion_desde:
        var_cifra = fmt_usdc(datos.pnl_variacion_usdc, con_signo=True, con_unidad=True)
        draw.text(
            (MARGEN_IZQ, y_inicio + 92),
            var_cifra,
            font=f_detalle_semi,
            fill=_color_pnl(datos.pnl_variacion_usdc),
            anchor="la",
        )
        ancho_var, _ = medir_texto(draw, var_cifra, f_detalle_semi)
        draw.text(
            (MARGEN_IZQ + ancho_var + 6, y_inicio + 92),
            f"desde {datos.pnl_variacion_desde}",
            font=f_detalle,
            fill=TEXTO_SECUNDARIO,
            anchor="la",
        )
    else:
        draw.text(
            (MARGEN_IZQ, y_inicio + 92),
            "Acumulado de la sesión",
            font=f_detalle,
            fill=TEXTO_SECUNDARIO,
            anchor="la",
        )

    if datos.capa_activa and datos.pnl_flotante_usdc is not None:
        color_flot = _color_pnl(datos.pnl_flotante_usdc)
        draw.text((X_DER, y_inicio + 20), "PNL FLOTANTE", font=f_etiqueta, fill=TEXTO_SECUNDARIO, anchor="ra")
        draw.text(
            (X_DER, y_inicio + 76),
            fmt_usdc(datos.pnl_flotante_usdc, con_signo=True, con_unidad=True),
            font=f_flotante,
            fill=color_flot,
            anchor="rs",
        )
        if datos.pnl_flotante_pct is not None:
            draw.text(
                (X_DER, y_inicio + 92),
                fmt_pct(datos.pnl_flotante_pct, con_signo=True),
                font=f_flotante_pct,
                fill=color_flot,
                anchor="ra",
            )

    return y_inicio + 128


def _calcular_alto_lienzo(datos: DatosOpusDCAResumen) -> int:
    if not datos.sesion_activa:
        return 264
    if datos.capa_activa:
        return 502
    return 422


def renderizar_opusdca_resumen(datos: DatosOpusDCAResumen) -> bytes:
    """Genera la tarjeta PNG editorial sobria del resumen diario de OpusDCA."""
    alto = _calcular_alto_lienzo(datos)
    imagen = Image.new("RGB", (ANCHO_LIENZO, alto), color=FONDO)
    draw = ImageDraw.Draw(imagen)

    # Espina lateral arquitectónica
    draw.rectangle((0, 0, ESPINA - 1, alto), fill=ESPINA_COLOR)

    y = _dibujar_cabecera(draw, datos)
    y = _dibujar_precio_actual(draw, y, datos.precio_actual)
    y = _dibujar_banda_sesion(draw, y, datos)

    if datos.sesion_activa:
        _dibujar_zona_pnl(draw, y, datos)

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
