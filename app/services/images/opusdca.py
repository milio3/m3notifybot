"""Plantilla visual sobria en 4 bloques para el resumen diario de OpusDCA."""

from pydantic import BaseModel, Field
from PIL import Image, ImageDraw, ImageFilter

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

S = 2  # Supersampling 2x para iconos y curvas antialiasadas
ANCHO_LIENZO = 720

# Paleta sobria (tonos rebajados, sin neones estridentes)
FONDO_EXTERIOR = "#080B0E"
MARCO_FONDO = "#0E1318"
MARCO_BORDE = "#22312D"

TARJETA_FONDO = "#131A20"
TARJETA_BORDE = "#253632"

PNL_POS_FONDO = "#121E1A"
PNL_POS_BORDE = "#2D5946"
PNL_NEG_FONDO = "#1E1417"
PNL_NEG_BORDE = "#592D32"

ESMERALDA = "#55B082"
ESMERALDA_SUAVE = "#3D8762"
ROJO_SOBRIO = "#C95F66"
ROJO_SUAVE = "#9A444A"
DORADO_SIM = "#D8B65C"

TEXTO_PRINCIPAL = "#EEF2F6"
TEXTO_SECUNDARIO = "#8E9DA9"
TEXTO_APAGADO = "#6A7986"
ICONO_CLARO = "#C5D0D9"
DIVISOR = "#212D2B"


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


def _f(estilo, tamano: int):
    return cargar_fuente(estilo, tamano * S)


def _hex_rgba(color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    c = color.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha)


def _color_pnl(valor: float | None) -> str:
    if valor is None:
        return TEXTO_PRINCIPAL
    redondeado = round(float(valor), 2)
    if redondeado > 0:
        return ESMERALDA
    if redondeado < 0:
        return ROJO_SOBRIO
    return TEXTO_PRINCIPAL


def _estilo_tarjeta_pnl(valor: float | None) -> tuple[str, str]:
    if valor is None:
        return TARJETA_FONDO, TARJETA_BORDE
    redondeado = round(float(valor), 2)
    if redondeado > 0:
        return PNL_POS_FONDO, PNL_POS_BORDE
    if redondeado < 0:
        return PNL_NEG_FONDO, PNL_NEG_BORDE
    return TARJETA_FONDO, TARJETA_BORDE


def _dibujar_icono_barras(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    """Icono de 3 barras ascendentes en esmeralda sobrio."""
    barras = ((0, 22, 9, 42), (14, 12, 23, 42), (28, 0, 37, 42))
    for x0, y0, x1, y1 in barras:
        draw.rounded_rectangle(
            ((x + x0) * S, (y + y0) * S, (x + x1) * S, (y + y1) * S),
            radius=3 * S,
            fill=_hex_rgba(ESMERALDA),
        )


def _dibujar_icono_calendario(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    """Icono minimalista de calendario (18x18 lógicos)."""
    col = _hex_rgba(TEXTO_SECUNDARIO)
    draw.rounded_rectangle(
        (x * S, (y + 2) * S, (x + 18) * S, (y + 18) * S),
        radius=3 * S,
        outline=col,
        width=int(1.6 * S),
    )
    draw.line(((x + 1) * S, (y + 7) * S, (x + 17) * S, (y + 7) * S), fill=col, width=int(1.4 * S))
    draw.line(((x + 5) * S, y * S, (x + 5) * S, (y + 4) * S), fill=col, width=int(1.6 * S))
    draw.line(((x + 13) * S, y * S, (x + 13) * S, (y + 4) * S), fill=col, width=int(1.6 * S))
    for px in (5, 9, 13):
        for py in (10, 14):
            draw.ellipse(
                ((x + px - 1) * S, (y + py - 1) * S, (x + px + 1) * S, (y + py + 1) * S),
                fill=col,
            )


def _dibujar_icono_tendencia(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    color: str = ESMERALDA,
    *,
    bajista: bool = False,
) -> None:
    """Trazo de tendencia alcista o bajista con punta de flecha."""
    col = _hex_rgba(color)
    if bajista:
        pts = [
            (x * S, y * S),
            ((x + 8) * S, (y + 8) * S),
            ((x + 14) * S, (y + 3) * S),
            ((x + 25) * S, (y + 14) * S),
        ]
        draw.line(pts, fill=col, width=int(2.4 * S), joint="curve")
        draw.line(((x + 19) * S, (y + 14) * S, (x + 25) * S, (y + 14) * S), fill=col, width=int(2.4 * S))
        draw.line(((x + 25) * S, (y + 8) * S, (x + 25) * S, (y + 14) * S), fill=col, width=int(2.4 * S))
        return

    pts = [
        (x * S, (y + 14) * S),
        ((x + 8) * S, (y + 6) * S),
        ((x + 14) * S, (y + 11) * S),
        ((x + 25) * S, y * S),
    ]
    draw.line(pts, fill=col, width=int(2.4 * S), joint="curve")
    draw.line(((x + 19) * S, y * S, (x + 25) * S, y * S), fill=col, width=int(2.4 * S))
    draw.line(((x + 25) * S, y * S, (x + 25) * S, (y + 6) * S), fill=col, width=int(2.4 * S))


def _dibujar_icono_capas(draw: ImageDraw.ImageDraw, cx: int, y: int) -> None:
    """Tres rombos apilados centrados horizontalmente en cx."""
    col_top = _hex_rgba(ICONO_CLARO)
    col_line = _hex_rgba(TEXTO_SECUNDARIO)
    w, h = 15 * S, 6 * S
    cx_s = cx * S
    cy_s = (y + 7) * S
    draw.polygon(
        [(cx_s, cy_s - h), (cx_s + w, cy_s), (cx_s, cy_s + h), (cx_s - w, cy_s)],
        fill=col_top,
    )
    for offset in (6 * S, 12 * S):
        draw.line(
            [(cx_s - w, cy_s + offset), (cx_s, cy_s + h + offset), (cx_s + w, cy_s + offset)],
            fill=col_line,
            width=int(2.0 * S),
            joint="curve",
        )


def _dibujar_icono_monitor(draw: ImageDraw.ImageDraw, cx: int, y: int) -> None:
    """Icono de terminal/monitor centrado en cx."""
    col = _hex_rgba(ICONO_CLARO)
    draw.rounded_rectangle(
        ((cx - 14) * S, y * S, (cx + 14) * S, (y + 19) * S),
        radius=3 * S,
        outline=col,
        width=int(2.0 * S),
    )
    draw.line((cx * S, (y + 19) * S, cx * S, (y + 24) * S), fill=col, width=int(2.0 * S))
    draw.line(((cx - 7) * S, (y + 24) * S, (cx + 7) * S, (y + 24) * S), fill=col, width=int(2.0 * S))


def _dibujar_icono_check(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: str) -> None:
    """Círculo fino con marca de verificación."""
    col = _hex_rgba(color)
    r = 12 * S
    draw.ellipse((cx * S - r, cy * S - r, cx * S + r, cy * S + r), outline=col, width=int(1.8 * S))
    draw.line(
        [
            ((cx - 5) * S, cy * S),
            ((cx - 1) * S, (cy + 4) * S),
            ((cx + 6) * S, (cy - 4) * S),
        ],
        fill=col,
        width=int(2.0 * S),
        joint="curve",
    )


def _dibujar_sparkline_fondo(
    imagen: Image.Image,
    y_base: int,
    *,
    bajista: bool = False,
) -> None:
    """Dibuja una curva financiera tenue bajo el bloque de precio sin brillo estridente."""
    capa = Image.new("RGBA", imagen.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)

    if bajista:
        puntos_rel = [
            (376, 140),
            (410, 152),
            (444, 146),
            (478, 174),
            (514, 168),
            (550, 196),
            (584, 188),
            (620, 214),
            (650, 206),
            (678, 226),
        ]
        color_curva = ROJO_SUAVE
    else:
        puntos_rel = [
            (376, 224),
            (410, 212),
            (444, 218),
            (478, 194),
            (514, 198),
            (550, 170),
            (584, 178),
            (620, 152),
            (650, 158),
            (678, 136),
        ]
        color_curva = ESMERALDA_SUAVE

    pts = [(px * S, py * S) for px, py in puntos_rel]
    poligono = pts + [(678 * S, y_base * S), (376 * S, y_base * S)]

    d.polygon(poligono, fill=_hex_rgba(color_curva, 18))
    d.line(pts, fill=_hex_rgba(color_curva, 115), width=int(2.4 * S), joint="curve")
    imagen.alpha_composite(capa)


def _dibujar_cabecera(draw: ImageDraw.ImageDraw, datos: DatosOpusDCAResumen) -> int:
    _dibujar_icono_barras(draw, 42, 42)
    draw.line((92 * S, 42 * S, 92 * S, 86 * S), fill=_hex_rgba(DIVISOR), width=int(1.5 * S))

    f_marca = _f("bold", 34)
    f_sub = _f("bold", 14)
    f_fecha = _f("mono", 16)

    draw.text((106 * S, 37 * S), "OPUSDCA", font=f_marca, fill=_hex_rgba(TEXTO_PRINCIPAL), anchor="la")

    modo = datos.modo.strip().upper()
    simbolo = datos.simbolo.strip().upper()
    if "REAL" not in modo:
        subtitulo = " ".join(modo)
        color_sub = DORADO_SIM
    else:
        subtitulo = simbolo
        color_sub = TEXTO_SECUNDARIO
    draw.text((107 * S, 76 * S), subtitulo, font=f_sub, fill=_hex_rgba(color_sub), anchor="la")

    # Cápsula fecha/hora a la derecha
    fecha_txt = datos.fecha_hora or fecha_hora_madrid()
    w_f, h_f = medir_texto(draw, fecha_txt, f_fecha)
    pad_x = 14 * S
    icono_w = 18 * S
    gap = 10 * S
    cap_w = pad_x * 2 + icono_w + gap + w_f
    cap_h = 38 * S
    x_der = 678 * S
    x_izq = x_der - cap_w
    y_top = 44 * S

    draw.rounded_rectangle(
        (x_izq, y_top, x_der, y_top + cap_h),
        radius=19 * S,
        fill=_hex_rgba(TARJETA_FONDO),
        outline=_hex_rgba(TARJETA_BORDE),
        width=int(1.4 * S),
    )
    _dibujar_icono_calendario(draw, int(x_izq / S) + 14, int(y_top / S) + 10)
    draw.text(
        (x_izq + pad_x + icono_w + gap, y_top + cap_h / 2),
        fecha_txt,
        font=f_fecha,
        fill=_hex_rgba(TEXTO_PRINCIPAL),
        anchor="lm",
    )

    y_div = 114
    draw.line((42 * S, y_div * S, 678 * S, y_div * S), fill=_hex_rgba(DIVISOR), width=int(1.2 * S))
    return y_div


def _es_escenario_negativo(datos: DatosOpusDCAResumen) -> bool:
    return (
        datos.sesion_activa
        and datos.pnl_flotante_usdc is not None
        and round(float(datos.pnl_flotante_usdc), 2) < 0
    )


def _dibujar_hero_precio(
    imagen: Image.Image,
    draw: ImageDraw.ImageDraw,
    y_div_cab: int,
    datos: DatosOpusDCAResumen,
) -> int:
    y_div_fin = 304
    en_negativo = _es_escenario_negativo(datos)
    _dibujar_sparkline_fondo(imagen, y_div_fin, bajista=en_negativo)
    draw = ImageDraw.Draw(imagen)

    color_tend = ROJO_SOBRIO if en_negativo else ESMERALDA
    color_acento_div = ROJO_SUAVE if en_negativo else ESMERALDA_SUAVE
    _dibujar_icono_tendencia(draw, 42, 144, color_tend, bajista=en_negativo)
    f_lbl = _f("bold", 20)
    f_par = _f("semibold", 15)
    draw.text((78 * S, 142 * S), "PRECIO ACTUAL", font=f_lbl, fill=_hex_rgba("#C5D0D9"), anchor="la")
    w_lbl, _ = medir_texto(draw, "PRECIO ACTUAL", f_lbl)
    draw.text(
        (78 * S + w_lbl + 12 * S, 146 * S),
        f"· {datos.simbolo.strip().upper()}",
        font=f_par,
        fill=_hex_rgba(TEXTO_APAGADO),
        anchor="la",
    )

    # Cifra protagonista
    f_precio = _f("bold", 78)
    f_unidad = _f("semibold", 26)
    cifra = formatear_es(datos.precio_actual, decimales=2)
    y_base = 266 * S
    draw.text((42 * S, y_base), cifra, font=f_precio, fill=_hex_rgba(TEXTO_PRINCIPAL), anchor="ls")
    w_precio, _ = medir_texto(draw, cifra, f_precio)
    draw.text(
        (42 * S + w_precio + 12 * S, y_base),
        "USDC",
        font=f_unidad,
        fill=_hex_rgba(TEXTO_SECUNDARIO),
        anchor="ls",
    )

    # Cápsula derecha (distancia a TP o símbolo del par)
    tri_abajo = False
    if datos.sesion_activa and datos.capa_activa and datos.proximo_tp_distancia_pct is not None:
        dist_val = round(float(datos.proximo_tp_distancia_pct), 2)
        txt_badge = fmt_pct(datos.proximo_tp_distancia_pct, con_signo=True)
        if dist_val < 0:
            color_badge, fondo_badge, borde_badge = ROJO_SOBRIO, PNL_NEG_FONDO, PNL_NEG_BORDE
            tri_abajo = True
        else:
            color_badge, fondo_badge, borde_badge = ESMERALDA, PNL_POS_FONDO, PNL_POS_BORDE
        con_triangulo = True
    else:
        txt_badge = datos.simbolo.strip().upper()
        color_badge = TEXTO_SECUNDARIO
        fondo_badge = TARJETA_FONDO
        borde_badge = TARJETA_BORDE
        con_triangulo = False

    f_badge = _f("bold", 19)
    w_b, _ = medir_texto(draw, txt_badge, f_badge)
    pad_x = 16 * S
    tri_w = 18 * S if con_triangulo else 0
    badge_w = pad_x * 2 + tri_w + w_b
    badge_h = 42 * S
    bx_der = 678 * S
    bx_izq = bx_der - badge_w
    by_top = 222 * S

    draw.rounded_rectangle(
        (bx_izq, by_top, bx_der, by_top + badge_h),
        radius=21 * S,
        fill=_hex_rgba(fondo_badge),
        outline=_hex_rgba(borde_badge),
        width=int(1.5 * S),
    )
    if con_triangulo:
        tx = bx_izq + pad_x
        cy = by_top + badge_h / 2
        if tri_abajo:
            pts_tri = [(tx, cy - 4 * S), (tx + 11 * S, cy - 4 * S), (tx + 5.5 * S, cy + 5 * S)]
        else:
            pts_tri = [(tx, cy + 5 * S), (tx + 11 * S, cy + 5 * S), (tx + 5.5 * S, cy - 5 * S)]
        draw.polygon(pts_tri, fill=_hex_rgba(color_badge))
    draw.text(
        (bx_izq + pad_x + tri_w, by_top + badge_h / 2),
        txt_badge,
        font=f_badge,
        fill=_hex_rgba(color_badge),
        anchor="lm",
    )

    draw.line((42 * S, y_div_fin * S, 678 * S, y_div_fin * S), fill=_hex_rgba(DIVISOR), width=int(1.5 * S))
    draw.line((42 * S, y_div_fin * S, 240 * S, y_div_fin * S), fill=_hex_rgba(color_acento_div, 150), width=int(1.8 * S))
    return y_div_fin


def _dibujar_tarjeta_sesion(
    draw: ImageDraw.ImageDraw,
    y_inicio: int,
    datos: DatosOpusDCAResumen,
) -> int:
    if not datos.sesion_activa:
        alto = 116
        y_fin = y_inicio + alto
        draw.rounded_rectangle(
            (42 * S, y_inicio * S, 678 * S, y_fin * S),
            radius=18 * S,
            fill=_hex_rgba(TARJETA_FONDO),
            outline=_hex_rgba(TARJETA_BORDE),
            width=int(1.5 * S),
        )
        _dibujar_icono_monitor(draw, 360, y_inicio + 18)
        draw.text((360 * S, (y_inicio + 54) * S), "SESIÓN", font=_f("bold", 16), fill=_hex_rgba(TEXTO_SECUNDARIO), anchor="ma")
        draw.text(
            (360 * S, (y_inicio + 80) * S),
            "Sin sesión activa en este momento",
            font=_f("semibold", 20),
            fill=_hex_rgba("#C5D0D9"),
            anchor="ma",
        )
        return y_fin

    alto = 180
    y_fin = y_inicio + alto
    draw.rounded_rectangle(
        (42 * S, y_inicio * S, 678 * S, y_fin * S),
        radius=18 * S,
        fill=_hex_rgba(TARJETA_FONDO),
        outline=_hex_rgba(TARJETA_BORDE),
        width=int(1.5 * S),
    )

    x_split = 308
    draw.line(
        (x_split * S, (y_inicio + 26) * S, x_split * S, (y_fin - 26) * S),
        fill=_hex_rgba(DIVISOR),
        width=int(1.5 * S),
    )

    cx_izq = (42 + x_split) // 2  # 175
    cx_der = (x_split + 678) // 2  # 493

    f_hdr = _f("bold", 17)
    f_capa = _f("bold", 40)
    f_sesion = _f("bold", 29)
    f_sub = _f("regular", 19)
    f_sub_b = _f("bold", 19)

    # Columna izquierda: CAPA + TP
    _dibujar_icono_capas(draw, cx_izq, y_inicio + 20)
    draw.text((cx_izq * S, (y_inicio + 58) * S), "CAPA", font=f_hdr, fill=_hex_rgba(TEXTO_SECUNDARIO), anchor="ma")

    if datos.capa_activa:
        draw.text((cx_izq * S, (y_inicio + 86) * S), datos.capa_activa, font=f_capa, fill=_hex_rgba(TEXTO_PRINCIPAL), anchor="ma")
        if datos.proximo_tp_usdc is not None:
            tp_num = fmt_usdc(datos.proximo_tp_usdc, con_unidad=False)
            p1, p2, p3 = "(TP: ", tp_num, " USDC)"
            w1, _ = medir_texto(draw, p1, f_sub)
            w2, _ = medir_texto(draw, p2, f_sub_b)
            w3, _ = medir_texto(draw, p3, f_sub)
            x0 = cx_izq * S - (w1 + w2 + w3) / 2
            yb = (y_inicio + 154) * S
            draw.text((x0, yb), p1, font=f_sub, fill=_hex_rgba("#B4C0CB"), anchor="ls")
            draw.text((x0 + w1, yb), p2, font=f_sub_b, fill=_hex_rgba(ESMERALDA), anchor="ls")
            draw.text((x0 + w1 + w2, yb), p3, font=f_sub, fill=_hex_rgba("#B4C0CB"), anchor="ls")
        else:
            draw.text((cx_izq * S, (y_inicio + 154) * S), "(TP: --)", font=f_sub, fill=_hex_rgba(TEXTO_APAGADO), anchor="ms")
    else:
        draw.text((cx_izq * S, (y_inicio + 86) * S), "—", font=f_capa, fill=_hex_rgba(TEXTO_SECUNDARIO), anchor="ma")
        draw.text((cx_izq * S, (y_inicio + 154) * S), "(Esperando entrada)", font=f_sub, fill=_hex_rgba(TEXTO_SECUNDARIO), anchor="ms")

    # Columna derecha: SESIÓN + WAP
    _dibujar_icono_monitor(draw, cx_der, y_inicio + 20)
    draw.text((cx_der * S, (y_inicio + 58) * S), "SESIÓN", font=f_hdr, fill=_hex_rgba(TEXTO_SECUNDARIO), anchor="ma")
    codigo = datos.sesion_codigo or "—"
    draw.text((cx_der * S, (y_inicio + 92) * S), codigo, font=f_sesion, fill=_hex_rgba(TEXTO_PRINCIPAL), anchor="ma")

    if datos.capa_activa and datos.wap_usdc is not None:
        wap_txt = f"(WAP: {fmt_usdc(datos.wap_usdc, con_unidad=True)})"
        draw.text((cx_der * S, (y_inicio + 154) * S), wap_txt, font=f_sub, fill=_hex_rgba("#9AA8B4"), anchor="ms")
    elif not datos.capa_activa:
        draw.text((cx_der * S, (y_inicio + 154) * S), "(Sin capas activas)", font=f_sub, fill=_hex_rgba(TEXTO_APAGADO), anchor="ms")

    return y_fin


def _dibujar_tarjetas_pnl(
    draw: ImageDraw.ImageDraw,
    y_inicio: int,
    datos: DatosOpusDCAResumen,
) -> int:
    tiene_flotante = bool(datos.capa_activa and datos.pnl_flotante_usdc is not None)
    alto = 204 if tiene_flotante else 188
    y_fin = y_inicio + alto

    pnl = datos.pnl_realizado_usdc
    color_pnl = _color_pnl(pnl)
    fondo_izq, borde_izq = _estilo_tarjeta_pnl(pnl)

    x_izq_0 = 42
    x_izq_1 = 390 if tiene_flotante else 678

    draw.rounded_rectangle(
        (x_izq_0 * S, y_inicio * S, x_izq_1 * S, y_fin * S),
        radius=18 * S,
        fill=_hex_rgba(fondo_izq),
        outline=_hex_rgba(borde_izq),
        width=int(1.6 * S),
    )

    _dibujar_icono_check(draw, x_izq_0 + 34, y_inicio + 36, color_pnl)
    draw.text(
        ((x_izq_0 + 58) * S, (y_inicio + 36) * S),
        "PNL REALIZADO",
        font=_f("bold", 19),
        fill=_hex_rgba(TEXTO_PRINCIPAL),
        anchor="lm",
    )

    cifra_pnl = formatear_es(pnl, decimales=2, con_signo=True) if pnl is not None else SIN_VALOR
    f_pnl = _f("bold", 44)
    f_unit = _f("bold", 22)
    y_pnl = (y_inicio + 120) * S
    draw.text(((x_izq_0 + 24) * S, y_pnl), cifra_pnl, font=f_pnl, fill=_hex_rgba(color_pnl), anchor="ls")
    if pnl is not None:
        w_p, _ = medir_texto(draw, cifra_pnl, f_pnl)
        draw.text(((x_izq_0 + 24) * S + w_p + 10 * S, y_pnl), "USDC", font=f_unit, fill=_hex_rgba(color_pnl), anchor="ls")

    if datos.pnl_variacion_usdc is not None and datos.pnl_variacion_desde:
        f_var_b = _f("bold", 18)
        f_var = _f("regular", 18)
        v_txt = fmt_usdc(datos.pnl_variacion_usdc, con_signo=True, con_unidad=True)
        col_v = _color_pnl(datos.pnl_variacion_usdc)
        y_var = (y_inicio + 162) * S
        draw.text(((x_izq_0 + 24) * S, y_var), v_txt, font=f_var_b, fill=_hex_rgba(col_v), anchor="ls")
        w_v, _ = medir_texto(draw, v_txt, f_var_b)
        draw.text(
            ((x_izq_0 + 24) * S + w_v + 8 * S, y_var),
            f"·  {datos.pnl_variacion_desde}",
            font=f_var,
            fill=_hex_rgba("#9AA8B4"),
            anchor="ls",
        )
    else:
        draw.text(
            ((x_izq_0 + 24) * S, (y_inicio + 146) * S),
            "Acumulado de la sesión",
            font=_f("regular", 17),
            fill=_hex_rgba(TEXTO_SECUNDARIO),
            anchor="la",
        )

    if not tiene_flotante:
        return y_fin

    # Tarjeta derecha: PNL FLOTANTE
    x_der_0, x_der_1 = 408, 678
    cx_der = (x_der_0 + x_der_1) // 2
    col_flot = _color_pnl(datos.pnl_flotante_usdc)
    fondo_der, borde_der = _estilo_tarjeta_pnl(datos.pnl_flotante_usdc)
    flot_neg = round(float(datos.pnl_flotante_usdc), 2) < 0

    draw.rounded_rectangle(
        (x_der_0 * S, y_inicio * S, x_der_1 * S, y_fin * S),
        radius=18 * S,
        fill=_hex_rgba(fondo_der),
        outline=_hex_rgba(borde_der),
        width=int(1.6 * S),
    )
    _dibujar_icono_tendencia(draw, x_der_0 + 24, y_inicio + 29, col_flot, bajista=flot_neg)
    draw.text(
        ((x_der_0 + 60) * S, (y_inicio + 36) * S),
        "PNL FLOTANTE",
        font=_f("bold", 19),
        fill=_hex_rgba(TEXTO_PRINCIPAL),
        anchor="lm",
    )

    flot_txt = fmt_usdc(datos.pnl_flotante_usdc, con_signo=True, con_unidad=True)
    draw.text((cx_der * S, (y_inicio + 114) * S), flot_txt, font=_f("bold", 32), fill=_hex_rgba(col_flot), anchor="ms")

    if datos.pnl_flotante_pct is not None:
        pct_txt = f"({fmt_pct(datos.pnl_flotante_pct, con_signo=True)})"
        col_pct = _color_pnl(datos.pnl_flotante_pct)
        draw.text((cx_der * S, (y_inicio + 162) * S), pct_txt, font=_f("bold", 25), fill=_hex_rgba(col_pct), anchor="ms")

    return y_fin


def _calcular_alto_lienzo(datos: DatosOpusDCAResumen) -> int:
    if not datos.sesion_activa:
        return 476
    if datos.capa_activa and datos.pnl_flotante_usdc is not None:
        return 784
    if datos.capa_activa:
        return 768
    return 750


def renderizar_opusdca_resumen(datos: DatosOpusDCAResumen) -> bytes:
    """Genera la tarjeta PNG sobria en 4 bloques con iconos vectoriales."""
    alto = _calcular_alto_lienzo(datos)
    lienzo = Image.new("RGBA", (ANCHO_LIENZO * S, alto * S), _hex_rgba(FONDO_EXTERIOR))

    # Marco principal exterior con brillo ambiental muy contenido
    draw_marco = ImageDraw.Draw(lienzo)
    draw_marco.rounded_rectangle(
        (16 * S, 16 * S, 704 * S, (alto - 16) * S),
        radius=24 * S,
        fill=_hex_rgba(MARCO_FONDO),
        outline=_hex_rgba(MARCO_BORDE),
        width=int(1.6 * S),
    )

    # Tinte ambiental muy sutil en el borde superior izquierdo del bloque de precio
    glow = Image.new("RGBA", lienzo.size, (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    color_glow = ROJO_SUAVE if _es_escenario_negativo(datos) else ESMERALDA_SUAVE
    dg.ellipse((24 * S, 118 * S, 260 * S, 310 * S), fill=_hex_rgba(color_glow, 20))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=36 * S))
    lienzo.alpha_composite(glow)

    draw = ImageDraw.Draw(lienzo)
    _dibujar_cabecera(draw, datos)
    y_hero = _dibujar_hero_precio(lienzo, draw, 114, datos)
    draw = ImageDraw.Draw(lienzo)
    y_sesion = _dibujar_tarjeta_sesion(draw, y_hero + 22, datos)

    if datos.sesion_activa:
        _dibujar_tarjetas_pnl(draw, y_sesion + 20, datos)

    # Reducir 2x -> 1x con LANCZOS y aplanar a RGB
    reducida = lienzo.resize((ANCHO_LIENZO, alto), Image.Resampling.LANCZOS)
    fondo_final = Image.new("RGB", (ANCHO_LIENZO, alto), FONDO_EXTERIOR)
    fondo_final.paste(reducida, mask=reducida.split()[3])
    return exportar_png(fondo_final)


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
