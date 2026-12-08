"""Plantilla visual sobria y mobile-first para el resumen diario de OpusDCA."""

from pydantic import BaseModel, Field
from PIL import Image, ImageDraw

from app.services.images.base import (
    SIN_VALOR,
    cargar_fuente,
    dibujar_pill,
    exportar_png,
    fecha_hora_madrid,
    fmt_pct,
    fmt_usdc,
    formatear_es,
    medir_texto,
)

ANCHO_LIENZO = 720
MARGEN_X = 28
ANCHO_CONTENIDO = ANCHO_LIENZO - MARGEN_X * 2  # 664 px

# Paleta sobria alineada con la consola de OpusDCA
FONDO = "#13161B"
TARJETA = "#1A1E26"
PILL_NEUTRA = "#222731"
BORDE = "#2A303B"
DIVISOR = "#242A34"

TEXTO_PRINCIPAL = "#E4E8EE"
TEXTO_SECUNDARIO = "#8B93A1"
TEXTO_APAGADO = "#606978"

VIOLETA = "#B9A3F5"
VIOLETA_FONDO = "#231F31"
VIOLETA_BORDE = "#3D345C"

VERDE = "#82CF95"
VERDE_FONDO = "#1A2921"
VERDE_BORDE = "#2E4D3B"

ROJO = "#E87279"

AMBAR = "#E0BC75"
AMBAR_FONDO = "#292319"
AMBAR_BORDE = "#4D3F26"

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
    """Devuelve verde, rojo o neutro según el signo redondeado a 2 decimales."""
    if valor is None:
        return TEXTO_PRINCIPAL
    redondeado = round(float(valor), 2)
    if redondeado > 0:
        return VERDE
    if redondeado < 0:
        return ROJO
    return TEXTO_PRINCIPAL


def _dibujar_logo_opus(draw: ImageDraw.ImageDraw, x: int, y: int, escala: int = 4) -> int:
    """Dibuja el logotipo OPUS en píxeles y devuelve su ancho total."""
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


def _ancho_pill(
    draw: ImageDraw.ImageDraw,
    texto: str,
    fuente,
    *,
    con_punto: bool = False,
    pad_x: int = 12,
) -> int:
    ancho_texto, _ = medir_texto(draw, texto, fuente)
    extra_punto = 14 if con_punto else 0
    return pad_x * 2 + extra_punto + ancho_texto


def _dibujar_cabecera(draw: ImageDraw.ImageDraw, datos: DatosOpusDCAResumen) -> int:
    """Dibuja cabecera con logotipo, par, modo y fecha/hora; devuelve la coordenada Y del divisor."""
    ancho_logo = _dibujar_logo_opus(draw, MARGEN_X, 26, escala=4)
    f_dca = cargar_fuente("mono_bold", 16)
    f_subtitulo = cargar_fuente("semibold", 12)
    f_pill = cargar_fuente("semibold", 12)
    f_fecha = cargar_fuente("mono", 12)

    draw.text((MARGEN_X + ancho_logo + 8, 50), "DCA", font=f_dca, fill=TEXTO_PRINCIPAL, anchor="ls")
    draw.text((MARGEN_X, 60), "RESUMEN DIARIO", font=f_subtitulo, fill=TEXTO_SECUNDARIO, anchor="la")

    modo_upper = datos.modo.strip().upper()
    simbolo_upper = datos.simbolo.strip().upper()
    es_real = "REAL" in modo_upper
    punto_modo = VERDE if es_real else AMBAR
    fondo_modo = VERDE_FONDO if es_real else AMBAR_FONDO
    borde_modo = VERDE_BORDE if es_real else AMBAR_BORDE

    ancho_modo = _ancho_pill(draw, modo_upper, f_pill, con_punto=True, pad_x=11)
    ancho_simbolo = _ancho_pill(draw, simbolo_upper, f_pill, con_punto=False, pad_x=11)

    derecha = ANCHO_LIENZO - MARGEN_X
    x_modo = derecha - ancho_modo
    x_simbolo = x_modo - 8 - ancho_simbolo

    dibujar_pill(
        draw,
        x_simbolo,
        24,
        simbolo_upper,
        f_pill,
        PILL_NEUTRA,
        BORDE,
        TEXTO_PRINCIPAL,
        pad_x=11,
        pad_y=5,
    )
    dibujar_pill(
        draw,
        x_modo,
        24,
        modo_upper,
        f_pill,
        fondo_modo,
        borde_modo,
        punto_modo,
        punto_color=punto_modo,
        pad_x=11,
        pad_y=5,
    )

    fecha_texto = datos.fecha_hora or fecha_hora_madrid()
    draw.text((derecha, 60), fecha_texto, font=f_fecha, fill=TEXTO_SECUNDARIO, anchor="ra")

    y_divisor = 88
    draw.line((MARGEN_X, y_divisor, derecha, y_divisor), fill=BORDE, width=1)
    return y_divisor


def _dibujar_importe_hero(
    draw: ImageDraw.ImageDraw,
    x: int,
    y_baseline: int,
    cifra: str,
    color_cifra: str,
    *,
    unidad: str = "USDC",
) -> None:
    """Dibuja un importe grande con su unidad alineada exactamente por línea base."""
    f_cifra = cargar_fuente("bold", 34)
    f_unidad = cargar_fuente("regular", 16)
    draw.text((x, y_baseline), cifra, font=f_cifra, fill=color_cifra, anchor="ls")
    ancho_cifra, _ = medir_texto(draw, cifra, f_cifra)
    draw.text(
        (x + ancho_cifra + 7, y_baseline),
        unidad,
        font=f_unidad,
        fill=TEXTO_SECUNDARIO,
        anchor="ls",
    )


def _dibujar_hero_sesion(
    draw: ImageDraw.ImageDraw,
    y_inicio: int,
    datos: DatosOpusDCAResumen,
) -> int:
    """Dibuja las dos fichas principales (Precio actual y PnL realizado) y devuelve la Y final."""
    alto = 142
    gap = 16
    ancho_ficha = (ANCHO_CONTENIDO - gap) // 2  # 324 px
    x_izq = MARGEN_X
    x_der = MARGEN_X + ancho_ficha + gap

    f_etiqueta = cargar_fuente("semibold", 12)
    f_codigo = cargar_fuente("mono", 12)
    f_pill = cargar_fuente("semibold", 12)
    f_detalle = cargar_fuente("regular", 13)

    # Ficha izquierda: Precio actual + estado de capa
    draw.rounded_rectangle(
        (x_izq, y_inicio, x_izq + ancho_ficha, y_inicio + alto),
        radius=10,
        fill=TARJETA,
        outline=BORDE,
        width=1,
    )
    draw.text((x_izq + 18, y_inicio + 18), "PRECIO ACTUAL", font=f_etiqueta, fill=TEXTO_SECUNDARIO, anchor="la")
    if datos.sesion_codigo:
        draw.text(
            (x_izq + ancho_ficha - 18, y_inicio + 18),
            datos.sesion_codigo,
            font=f_codigo,
            fill=TEXTO_APAGADO,
            anchor="ra",
        )

    _dibujar_importe_hero(
        draw,
        x_izq + 18,
        y_inicio + 84,
        formatear_es(datos.precio_actual, decimales=2),
        TEXTO_PRINCIPAL,
    )

    if datos.capa_activa:
        dibujar_pill(
            draw,
            x_izq + 18,
            y_inicio + 100,
            f"CAPA ACTIVA · {datos.capa_activa}",
            f_pill,
            VIOLETA_FONDO,
            VIOLETA_BORDE,
            VIOLETA,
            punto_color=VIOLETA,
            pad_x=10,
            pad_y=5,
        )
    else:
        dibujar_pill(
            draw,
            x_izq + 18,
            y_inicio + 100,
            "ESPERANDO ENTRADA",
            f_pill,
            AMBAR_FONDO,
            AMBAR_BORDE,
            AMBAR,
            punto_color=AMBAR,
            pad_x=10,
            pad_y=5,
        )

    # Ficha derecha: PnL realizado de la sesión
    draw.rounded_rectangle(
        (x_der, y_inicio, x_der + ancho_ficha, y_inicio + alto),
        radius=10,
        fill=TARJETA,
        outline=BORDE,
        width=1,
    )
    draw.text((x_der + 18, y_inicio + 18), "PNL REALIZADO", font=f_etiqueta, fill=TEXTO_SECUNDARIO, anchor="la")
    draw.text(
        (x_der + ancho_ficha - 18, y_inicio + 18),
        "SESIÓN",
        font=f_etiqueta,
        fill=TEXTO_APAGADO,
        anchor="ra",
    )

    pnl = datos.pnl_realizado_usdc
    cifra_pnl = formatear_es(pnl, decimales=2, con_signo=True) if pnl is not None else SIN_VALOR
    _dibujar_importe_hero(
        draw,
        x_der + 18,
        y_inicio + 84,
        cifra_pnl,
        _color_pnl(pnl),
        unidad="USDC" if pnl is not None else "",
    )

    if datos.pnl_variacion_usdc is not None and datos.pnl_variacion_desde:
        var_texto = (
            f"{fmt_usdc(datos.pnl_variacion_usdc, con_signo=True, con_unidad=True)} "
            f"desde {datos.pnl_variacion_desde}"
        )
        draw.text(
            (x_der + 18, y_inicio + 106),
            var_texto,
            font=f_detalle,
            fill=_color_pnl(datos.pnl_variacion_usdc),
            anchor="la",
        )
    else:
        draw.text(
            (x_der + 18, y_inicio + 106),
            "Acumulado de la sesión",
            font=f_detalle,
            fill=TEXTO_SECUNDARIO,
            anchor="la",
        )

    return y_inicio + alto


def _dibujar_ledger_posicion(
    draw: ImageDraw.ImageDraw,
    y_inicio: int,
    datos: DatosOpusDCAResumen,
) -> int:
    """Dibuja la tarjeta con WAP, próximo TP y PnL flotante; devuelve la Y final."""
    alto_fila = 56
    alto_total = alto_fila * 3
    x_izq = MARGEN_X
    x_der = ANCHO_LIENZO - MARGEN_X

    draw.rounded_rectangle(
        (x_izq, y_inicio, x_der, y_inicio + alto_total),
        radius=10,
        fill=TARJETA,
        outline=BORDE,
        width=1,
    )
    draw.line((x_izq + 18, y_inicio + alto_fila, x_der - 18, y_inicio + alto_fila), fill=DIVISOR, width=1)
    draw.line(
        (x_izq + 18, y_inicio + alto_fila * 2, x_der - 18, y_inicio + alto_fila * 2),
        fill=DIVISOR,
        width=1,
    )

    f_label = cargar_fuente("regular", 15)
    f_sub = cargar_fuente("regular", 14)
    f_valor = cargar_fuente("semibold", 20)
    f_extra = cargar_fuente("regular", 15)
    f_extra_semi = cargar_fuente("semibold", 15)

    # Fila 1: Entrada media (WAP)
    cy1 = y_inicio + alto_fila // 2
    draw.text((x_izq + 20, cy1), "Entrada media (WAP)", font=f_label, fill=TEXTO_SECUNDARIO, anchor="lm")
    wap_texto = fmt_usdc(datos.wap_usdc, con_unidad=True) if datos.wap_usdc is not None else SIN_VALOR
    draw.text((x_der - 20, cy1), wap_texto, font=f_valor, fill=TEXTO_PRINCIPAL, anchor="rm")

    # Fila 2: Próximo TP
    cy2 = y_inicio + alto_fila + alto_fila // 2
    draw.text((x_izq + 20, cy2), "Próximo TP", font=f_label, fill=TEXTO_SECUNDARIO, anchor="lm")
    if datos.proximo_tp_capa:
        ancho_lbl, _ = medir_texto(draw, "Próximo TP", f_label)
        draw.text(
            (x_izq + 20 + ancho_lbl + 8, cy2),
            f"({datos.proximo_tp_capa})",
            font=f_sub,
            fill=TEXTO_APAGADO,
            anchor="lm",
        )

    if datos.proximo_tp_usdc is not None:
        tp_texto = fmt_usdc(datos.proximo_tp_usdc, con_unidad=True)
        if datos.proximo_tp_distancia_pct is not None:
            dist_texto = fmt_pct(datos.proximo_tp_distancia_pct, con_signo=True)
            ancho_dist, _ = medir_texto(draw, dist_texto, f_extra)
            draw.text((x_der - 20, cy2), dist_texto, font=f_extra, fill=TEXTO_SECUNDARIO, anchor="rm")
            draw.text(
                (x_der - 20 - ancho_dist - 10, cy2),
                tp_texto,
                font=f_valor,
                fill=VIOLETA,
                anchor="rm",
            )
        else:
            draw.text((x_der - 20, cy2), tp_texto, font=f_valor, fill=VIOLETA, anchor="rm")
    else:
        draw.text((x_der - 20, cy2), SIN_VALOR, font=f_valor, fill=TEXTO_APAGADO, anchor="rm")

    # Fila 3: PnL flotante
    cy3 = y_inicio + alto_fila * 2 + alto_fila // 2
    draw.text((x_izq + 20, cy3), "PnL flotante", font=f_label, fill=TEXTO_SECUNDARIO, anchor="lm")
    if datos.pnl_flotante_usdc is not None:
        color_flotante = _color_pnl(datos.pnl_flotante_usdc)
        flot_texto = fmt_usdc(datos.pnl_flotante_usdc, con_signo=True, con_unidad=True)
        if datos.pnl_flotante_pct is not None:
            pct_texto = f"({fmt_pct(datos.pnl_flotante_pct, con_signo=True)})"
            ancho_pct, _ = medir_texto(draw, pct_texto, f_extra_semi)
            draw.text((x_der - 20, cy3), pct_texto, font=f_extra_semi, fill=color_flotante, anchor="rm")
            draw.text(
                (x_der - 20 - ancho_pct - 8, cy3),
                flot_texto,
                font=f_valor,
                fill=color_flotante,
                anchor="rm",
            )
        else:
            draw.text((x_der - 20, cy3), flot_texto, font=f_valor, fill=color_flotante, anchor="rm")
    else:
        draw.text((x_der - 20, cy3), SIN_VALOR, font=f_valor, fill=TEXTO_APAGADO, anchor="rm")

    return y_inicio + alto_total


def _dibujar_franja_sin_capas(draw: ImageDraw.ImageDraw, y_inicio: int) -> int:
    """Dibuja la franja informativa cuando la sesión espera la primera entrada."""
    alto = 56
    x_izq = MARGEN_X
    x_der = ANCHO_LIENZO - MARGEN_X
    cy = y_inicio + alto // 2

    draw.rounded_rectangle(
        (x_izq, y_inicio, x_der, y_inicio + alto),
        radius=10,
        fill=TARJETA,
        outline=BORDE,
        width=1,
    )
    f_label = cargar_fuente("regular", 15)
    f_tp = cargar_fuente("semibold", 15)
    draw.text((x_izq + 20, cy), "Estado: esperando entrada (sin capas)", font=f_label, fill=TEXTO_SECUNDARIO, anchor="lm")
    draw.text((x_der - 20, cy), f"Próximo TP  {SIN_VALOR}", font=f_tp, fill=TEXTO_APAGADO, anchor="rm")
    return y_inicio + alto


def _dibujar_tarjeta_sin_sesion(
    draw: ImageDraw.ImageDraw,
    y_inicio: int,
    datos: DatosOpusDCAResumen,
) -> int:
    """Dibuja la vista compacta cuando no hay sesión activa."""
    alto = 112
    x_izq = MARGEN_X
    x_der = ANCHO_LIENZO - MARGEN_X

    draw.rounded_rectangle(
        (x_izq, y_inicio, x_der, y_inicio + alto),
        radius=10,
        fill=TARJETA,
        outline=BORDE,
        width=1,
    )
    f_etiqueta = cargar_fuente("semibold", 12)
    f_pill = cargar_fuente("semibold", 12)
    f_aviso = cargar_fuente("regular", 14)

    draw.text((x_izq + 20, y_inicio + 20), "PRECIO ACTUAL", font=f_etiqueta, fill=TEXTO_SECUNDARIO, anchor="la")
    _dibujar_importe_hero(
        draw,
        x_izq + 20,
        y_inicio + 84,
        formatear_es(datos.precio_actual, decimales=2),
        TEXTO_PRINCIPAL,
    )

    ancho_pill = _ancho_pill(draw, "SIN SESIÓN ACTIVA", f_pill, pad_x=11)
    dibujar_pill(
        draw,
        x_der - 20 - ancho_pill,
        y_inicio + 20,
        "SIN SESIÓN ACTIVA",
        f_pill,
        PILL_NEUTRA,
        BORDE,
        TEXTO_SECUNDARIO,
        pad_x=11,
        pad_y=5,
    )
    draw.text(
        (x_der - 20, y_inicio + 66),
        "Sin sesión activa en este momento",
        font=f_aviso,
        fill=TEXTO_SECUNDARIO,
        anchor="ra",
    )
    return y_inicio + alto


def _dibujar_pie(draw: ImageDraw.ImageDraw, y_pie: int) -> None:
    """Dibuja un pie discreto con el origen y la descripción del bot."""
    f_pie = cargar_fuente("regular", 12)
    draw.text((MARGEN_X, y_pie), "m3notifybot · OpusDCA", font=f_pie, fill=TEXTO_APAGADO, anchor="la")
    draw.text(
        (ANCHO_LIENZO - MARGEN_X, y_pie),
        "Acumulación Spot en Hyperliquid",
        font=f_pie,
        fill=TEXTO_APAGADO,
        anchor="ra",
    )


def _calcular_alto_lienzo(datos: DatosOpusDCAResumen) -> int:
    """Calcula la altura exacta según el estado para no dejar espacios muertos."""
    if not datos.sesion_activa:
        return 276
    if datos.capa_activa:
        return 490
    return 378


def renderizar_opusdca_resumen(datos: DatosOpusDCAResumen) -> bytes:
    """Genera la tarjeta PNG sobria del resumen diario de OpusDCA."""
    alto = _calcular_alto_lienzo(datos)
    imagen = Image.new("RGB", (ANCHO_LIENZO, alto), color=FONDO)
    draw = ImageDraw.Draw(imagen)

    y_divisor = _dibujar_cabecera(draw, datos)
    y_contenido = y_divisor + 18

    if not datos.sesion_activa:
        y_fin = _dibujar_tarjeta_sin_sesion(draw, y_contenido, datos)
    else:
        y_hero_fin = _dibujar_hero_sesion(draw, y_contenido, datos)
        if datos.capa_activa:
            y_fin = _dibujar_ledger_posicion(draw, y_hero_fin + 16, datos)
        else:
            y_fin = _dibujar_franja_sin_capas(draw, y_hero_fin + 16)

    _dibujar_pie(draw, y_fin + 20)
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
