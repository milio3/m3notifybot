"""Plantilla visual monocroma compacta para el resumen diario de OpusDCA."""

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

ANCHO_LIENZO = 600
MARGEN_X = 26
X_DER = ANCHO_LIENZO - MARGEN_X  # 574 px

# Paleta monocroma sobria con fondo gris piedra mate
FONDO = "#DCE0E6"
CABECERA_FONDO = "#111214"
CABECERA_TEXTO = "#F4F6F9"
CABECERA_META = "#AEB6C2"

NEGRO = "#111214"
GRIS_TEXTO = "#4A515C"
LINEA_FINA = "#BCC2CC"

VERDE = "#0C6B3D"
ROJO = "#B5232E"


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


def _dibujar_importe_izq(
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
    f_unidad = cargar_fuente("semibold", tamano_unidad)
    draw.text((x, y_baseline), cifra, font=f_cifra, fill=color_cifra, anchor="ls")
    if unidad:
        ancho_cifra, _ = medir_texto(draw, cifra, f_cifra)
        draw.text(
            (x + ancho_cifra + 7, y_baseline),
            unidad,
            font=f_unidad,
            fill=GRIS_TEXTO,
            anchor="ls",
        )


def _dibujar_importe_der(
    draw: ImageDraw.ImageDraw,
    x_der: int,
    y_baseline: int,
    cifra: str,
    color_cifra: str,
    tamano_cifra: int,
    tamano_unidad: int,
    *,
    unidad: str = "USDC",
    color_unidad: str = GRIS_TEXTO,
) -> None:
    f_cifra = cargar_fuente("bold", tamano_cifra)
    f_unidad = cargar_fuente("semibold", tamano_unidad)
    if unidad:
        ancho_unidad, _ = medir_texto(draw, unidad, f_unidad)
        draw.text((x_der, y_baseline), unidad, font=f_unidad, fill=color_unidad, anchor="rs")
        draw.text(
            (x_der - ancho_unidad - 7, y_baseline),
            cifra,
            font=f_cifra,
            fill=color_cifra,
            anchor="rs",
        )
    else:
        draw.text((x_der, y_baseline), cifra, font=f_cifra, fill=color_cifra, anchor="rs")


def _dibujar_etiqueta_negra(
    draw: ImageDraw.ImageDraw,
    x_der: int,
    y: int,
    texto: str,
) -> None:
    f_etiqueta = cargar_fuente("bold", 14)
    l, t, r, b = draw.textbbox((0, 0), texto, font=f_etiqueta)
    ancho_t = int(r - l)
    alto_t = int(b - t)
    pad_x, pad_y = 10, 4
    ancho_total = ancho_t + pad_x * 2
    alto_total = max(24, alto_t + pad_y * 2)
    x_izq = x_der - ancho_total
    draw.rounded_rectangle(
        (x_izq, y, x_der, y + alto_total),
        radius=3,
        fill=NEGRO,
    )
    texto_y = y + (alto_total - alto_t) / 2 - t
    draw.text((x_izq + pad_x - l, texto_y), texto, font=f_etiqueta, fill=CABECERA_TEXTO)


def _dibujar_cabecera(draw: ImageDraw.ImageDraw, datos: DatosOpusDCAResumen) -> int:
    alto_cab = 62
    draw.rectangle((0, 0, ANCHO_LIENZO, alto_cab), fill=CABECERA_FONDO)

    f_marca = cargar_fuente("bold", 22)
    f_par = cargar_fuente("mono", 14)
    f_modo = cargar_fuente("bold", 13)
    f_fecha = cargar_fuente("mono", 13)

    draw.text((MARGEN_X, 13), "OPUSDCA", font=f_marca, fill=CABECERA_TEXTO, anchor="la")
    draw.text((MARGEN_X, 39), datos.simbolo.strip().upper(), font=f_par, fill=CABECERA_META, anchor="la")

    draw.text((X_DER, 15), datos.modo.strip().upper(), font=f_modo, fill=CABECERA_TEXTO, anchor="ra")
    fecha_texto = datos.fecha_hora or fecha_hora_madrid()
    draw.text((X_DER, 39), fecha_texto, font=f_fecha, fill=CABECERA_META, anchor="ra")
    return alto_cab


def _dibujar_precio_actual(draw: ImageDraw.ImageDraw, y_inicio: int, precio: float) -> int:
    alto = 74
    f_etiqueta = cargar_fuente("bold", 15)
    draw.text(
        (MARGEN_X, y_inicio + alto // 2),
        "PRECIO ACTUAL",
        font=f_etiqueta,
        fill=GRIS_TEXTO,
        anchor="lm",
    )
    _dibujar_importe_der(
        draw,
        X_DER,
        y_inicio + 52,
        formatear_es(precio, decimales=2),
        NEGRO,
        44,
        18,
    )
    y_regla = y_inicio + alto
    draw.line((MARGEN_X, y_regla, X_DER, y_regla), fill=NEGRO, width=2)
    return y_regla + 2


def _dibujar_sesion(
    draw: ImageDraw.ImageDraw,
    y_inicio: int,
    datos: DatosOpusDCAResumen,
) -> int:
    if not datos.sesion_activa:
        alto = 66
        cy = y_inicio + alto // 2
        draw.text(
            (MARGEN_X, cy),
            "Sin sesión activa",
            font=cargar_fuente("semibold", 19),
            fill=GRIS_TEXTO,
            anchor="lm",
        )
        draw.text(
            (X_DER, cy),
            "SIN SESIÓN",
            font=cargar_fuente("bold", 13),
            fill=GRIS_TEXTO,
            anchor="rm",
        )
        return y_inicio + alto

    f_codigo = cargar_fuente("mono_bold", 17)
    codigo = datos.sesion_codigo or "SESIÓN"

    if not datos.capa_activa:
        alto = 86
        draw.text((MARGEN_X, y_inicio + 14), codigo, font=f_codigo, fill=NEGRO, anchor="la")
        _dibujar_etiqueta_negra(draw, X_DER, y_inicio + 12, "SIN CAPAS")
        draw.text(
            (MARGEN_X, y_inicio + 52),
            "Esperando entrada",
            font=cargar_fuente("semibold", 18),
            fill=NEGRO,
            anchor="la",
        )
        draw.text(
            (X_DER, y_inicio + 54),
            f"TP {SIN_VALOR}",
            font=cargar_fuente("mono", 16),
            fill=GRIS_TEXTO,
            anchor="ra",
        )
        y_regla = y_inicio + alto
        draw.line((MARGEN_X, y_regla, X_DER, y_regla), fill=NEGRO, width=2)
        return y_regla + 2

    # Posición abierta: cabecera compacta + 2 columnas (WAP | TP)
    alto = 126
    draw.text((MARGEN_X, y_inicio + 14), codigo, font=f_codigo, fill=NEGRO, anchor="la")
    _dibujar_etiqueta_negra(draw, X_DER, y_inicio + 12, f"CAPA {datos.capa_activa}")

    x_divisor = 290
    draw.line((x_divisor, y_inicio + 50, x_divisor, y_inicio + 110), fill=LINEA_FINA, width=1)

    f_col_lbl = cargar_fuente("bold", 14)
    f_tp_pct = cargar_fuente("semibold", 15)

    # Columna izquierda: WAP
    draw.text((MARGEN_X, y_inicio + 52), "WAP", font=f_col_lbl, fill=GRIS_TEXTO, anchor="la")
    if datos.wap_usdc is not None:
        _dibujar_importe_izq(
            draw,
            MARGEN_X,
            y_inicio + 106,
            formatear_es(datos.wap_usdc, decimales=2),
            NEGRO,
            30,
            15,
        )
    else:
        draw.text((MARGEN_X, y_inicio + 106), SIN_VALOR, font=cargar_fuente("bold", 30), fill=GRIS_TEXTO, anchor="ls")

    # Columna derecha: TP compacto + distancia %
    etiqueta_tp = f"TP · {datos.proximo_tp_capa}" if datos.proximo_tp_capa else "PRÓX. TP"
    if datos.proximo_tp_distancia_pct is not None:
        dist_txt = fmt_pct(datos.proximo_tp_distancia_pct, con_signo=True)
        w_dist, _ = medir_texto(draw, dist_txt, f_tp_pct)
        draw.text((X_DER, y_inicio + 51), dist_txt, font=f_tp_pct, fill=NEGRO, anchor="ra")
        draw.text((X_DER - w_dist - 10, y_inicio + 52), etiqueta_tp, font=f_col_lbl, fill=GRIS_TEXTO, anchor="ra")
    else:
        draw.text((X_DER, y_inicio + 52), etiqueta_tp, font=f_col_lbl, fill=GRIS_TEXTO, anchor="ra")

    if datos.proximo_tp_usdc is not None:
        _dibujar_importe_der(
            draw,
            X_DER,
            y_inicio + 106,
            formatear_es(datos.proximo_tp_usdc, decimales=2),
            NEGRO,
            30,
            15,
        )
    else:
        draw.text((X_DER, y_inicio + 106), SIN_VALOR, font=cargar_fuente("bold", 30), fill=GRIS_TEXTO, anchor="rs")

    y_regla = y_inicio + alto
    draw.line((MARGEN_X, y_regla, X_DER, y_regla), fill=NEGRO, width=2)
    return y_regla + 2


def _dibujar_pnl(
    draw: ImageDraw.ImageDraw,
    y_inicio: int,
    datos: DatosOpusDCAResumen,
) -> int:
    f_etiqueta = cargar_fuente("bold", 14)
    f_var_num = cargar_fuente("bold", 16)
    f_var_txt = cargar_fuente("regular", 15)

    draw.text((MARGEN_X, y_inicio + 14), "PNL REALIZADO", font=f_etiqueta, fill=GRIS_TEXTO, anchor="la")

    pnl = datos.pnl_realizado_usdc
    cifra_pnl = formatear_es(pnl, decimales=2, con_signo=True) if pnl is not None else SIN_VALOR
    _dibujar_importe_izq(
        draw,
        MARGEN_X,
        y_inicio + 72,
        cifra_pnl,
        _color_pnl(pnl),
        38,
        16,
        unidad="USDC" if pnl is not None else "",
    )

    if datos.pnl_variacion_usdc is not None and datos.pnl_variacion_desde:
        var_cifra = fmt_usdc(datos.pnl_variacion_usdc, con_signo=True, con_unidad=True)
        draw.text(
            (MARGEN_X, y_inicio + 84),
            var_cifra,
            font=f_var_num,
            fill=_color_pnl(datos.pnl_variacion_usdc),
            anchor="la",
        )
        w_var, _ = medir_texto(draw, var_cifra, f_var_num)
        draw.text(
            (MARGEN_X + w_var + 6, y_inicio + 85),
            f"· {datos.pnl_variacion_desde}",
            font=f_var_txt,
            fill=GRIS_TEXTO,
            anchor="la",
        )
    else:
        draw.text(
            (MARGEN_X, y_inicio + 85),
            "Acumulado sesión",
            font=f_var_txt,
            fill=GRIS_TEXTO,
            anchor="la",
        )

    if datos.capa_activa and datos.pnl_flotante_usdc is not None:
        color_flot = _color_pnl(datos.pnl_flotante_usdc)
        draw.text((X_DER, y_inicio + 14), "FLOTANTE", font=f_etiqueta, fill=GRIS_TEXTO, anchor="ra")
        _dibujar_importe_der(
            draw,
            X_DER,
            y_inicio + 72,
            formatear_es(datos.pnl_flotante_usdc, decimales=2, con_signo=True),
            color_flot,
            26,
            14,
            color_unidad=color_flot,
        )
        if datos.pnl_flotante_pct is not None:
            draw.text(
                (X_DER, y_inicio + 84),
                fmt_pct(datos.pnl_flotante_pct, con_signo=True),
                font=cargar_fuente("semibold", 16),
                fill=color_flot,
                anchor="ra",
            )

    return y_inicio + 116


def _calcular_alto_lienzo(datos: DatosOpusDCAResumen) -> int:
    if not datos.sesion_activa:
        return 204
    if datos.capa_activa:
        return 382
    return 342


def renderizar_opusdca_resumen(datos: DatosOpusDCAResumen) -> bytes:
    """Genera la tarjeta PNG monocroma compacta del resumen diario de OpusDCA."""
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
