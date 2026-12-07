# Elaborado por:
# DANIEL ESTEBAN BORRE CARO - 0222510016
# LIONNY LIN LI - 0222510050
# MARIA ALEJANDRA RAMOS NAIZIR - 0222510006

"""Generador de presentación detallada de sustentación (40 diapositivas 16:9).

Sigue la estructura editorial de portada + índice general + 6 mini-portadas
de sección con su propio índice interno + láminas técnicas detalladas, usando
la paleta oficial del proyecto (Lámina Cartográfica de Archivo Hidráulico de
``src/gui/theme.py`` + escala de 5 colores ``RF07``) y sintetizando toda la
información verificada de ``GUIA_SUSTENTACION.md`` y ``DOCUMENTACION.md``.

Salida: ``docs/Sustentacion_Ciudad_Bicentenario.pptx``
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional, Sequence, Tuple

from PIL import Image

try:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.oxml import parse_xml
    from pptx.oxml.ns import nsdecls
    from pptx.util import Inches, Pt
except ImportError as exc:
    raise ImportError(
        "Falta la dependencia 'python-pptx'. Instálala con: pip install python-pptx"
    ) from exc


ROOT = Path(__file__).resolve().parent.parent
SCREENSHOTS = ROOT / "docs" / "screenshots"
FIGURES = ROOT / "docs" / "figuras"
OUT_PPTX = ROOT / "docs" / "Sustentacion_Ciudad_Bicentenario.pptx"

REQUIRED_SCREENSHOTS = (
    "00_vista_general.png",
    "01_1_subpasos_transit.png",
    "01_2_almacenamiento_rebose.png",
    "01_3a_intervencion_mapa.png",
    "01_3b_antes_despues.png",
    "01_4_reglas_gui.png",
    "02_1a_bfs_queue.png",
    "02_1b_dfs_stack.png",
    "02_2_aguas_arriba_aislar.png",
    "02_3_nodos_desconectados.png",
    "02_4_composicion_fuentes.png",
    "02_5_persistencia_sobrecarga.png",
    "02_6_ford_fulkerson_estimacion.png",
    "03_1a_modo_instantaneo.png",
    "03_1b_modo_pico.png",
    "03_1c_modo_sobrecarga.png",
    "03_2_canvas_zoom_rebose.png",
    "03_3a_hidrograma_twinx.png",
    "03_3b_perfil_longitudinal.png",
    "03_4_recorrido_guiado.png",
    "03_5a_comparacion_escenarios.png",
    "03_5b_ui_compacta.png",
    "03_6a_vista_3d_cuenca.png",
    "03_6b_vista_3d_algoritmos.png",
    "03_6c_visor_3d_tramo.png",
    "04_1_carga_export_csv.png",
    "04_2_cli_reportes.png",
    "04_3_tests_suite.png",
)
REQUIRED_FIGURES = (
    "fig1_hidrograma_ptar.png",
    "fig2_top5_utilizacion.png",
    "fig3_comparacion_escenarios.png",
    "fig4_estimacion_ford_fulkerson.png",
)

TOTAL_SLIDES = 40
SLIDE_W = 13.333
SLIDE_H = 7.5

# =============================================================================
# Paleta del Proyecto — Lámina Cartográfica de Archivo Hidráulico
# =============================================================================
DARK_BG = RGBColor(0x2D, 0x32, 0x38)
DARK_CARD = RGBColor(0x39, 0x40, 0x48)
DARK_CARD_ALT = RGBColor(0x4A, 0x4A, 0x4A)
DARK_BORDER = RGBColor(0x55, 0x62, 0x70)
DARK_WATERMARK = RGBColor(0x3B, 0x43, 0x4D)
IVORY = RGBColor(0xFF, 0xFF, 0xE3)
IVORY_SOFT = RGBColor(0xEF, 0xEF, 0xD2)
SILVER = RGBColor(0xCB, 0xCB, 0xCB)
SLATE_BRIGHT = RGBColor(0x8F, 0xA9, 0xC2)

LIGHT_BG = RGBColor(0xF9, 0xF9, 0xEA)
PAPER_SUBTLE = RGBColor(0xF2, 0xF2, 0xD5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GRAPHITE = RGBColor(0x4A, 0x4A, 0x4A)
INK_DARK = RGBColor(0x2B, 0x30, 0x36)
INK_BODY = RGBColor(0x3D, 0x44, 0x4C)
INK_MUTED = RGBColor(0x5A, 0x65, 0x70)
SLATE = RGBColor(0x6D, 0x81, 0x96)
SLATE_DARK = RGBColor(0x49, 0x5B, 0x6E)
SLATE_SOFT = RGBColor(0xE4, 0xE8, 0xDF)
BORDER_LIGHT = RGBColor(0xCB, 0xCB, 0xCB)

# Escala oficial de 5 colores de utilización hidráulica (RF07)
UTIL_GREEN = RGBColor(0x22, 0xC5, 0x5E)
UTIL_YELLOW = RGBColor(0xEA, 0xB3, 0x08)
UTIL_ORANGE = RGBColor(0xF9, 0x73, 0x16)
UTIL_RED = RGBColor(0xEF, 0x44, 0x44)
UTIL_DEEP_RED = RGBColor(0x99, 0x1B, 0x1B)

# Tipografías nativas Windows
FONT_DISPLAY = "Bahnschrift SemiBold"
FONT_BODY = "Segoe UI"
FONT_BODY_SEMI = "Segoe UI Semibold"
FONT_MONO = "Consolas"


# =============================================================================
# Helpers gráficos y de maquetación
# =============================================================================
def _rgb_hex(c: RGBColor) -> str:
    return f"{c[0]:02X}{c[1]:02X}{c[2]:02X}"


def set_slide_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: Optional[RGBColor] = None,
    line: Optional[RGBColor] = None,
    line_pt: float = 0.75,
    rounded: bool = False,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        try:
            shp.adjustments[0] = 0.18
        except Exception:
            pass
    if fill is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    else:
        shp.fill.background()
    if line is not None:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_pt)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_circle_badge(
    slide,
    x: float,
    y: float,
    diameter: float,
    text: str,
    fill: RGBColor,
    border: RGBColor,
    text_color: RGBColor,
    size: float = 11.0,
) -> None:
    shp = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(diameter), Inches(diameter)
    )
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = border
    shp.line.width = Pt(1.5)
    shp.shadow.inherit = False
    tf = shp.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = FONT_DISPLAY
    r.font.size = Pt(size)
    r.font.color.rgb = text_color


def _append_math_runs(
    p,
    text: str,
    font: str,
    size: float,
    color: RGBColor,
    bold: bool = False,
    italic: bool = False,
) -> None:
    """Agrega runs soportando subíndices ``_{...}`` y superíndices ``^{...}`` reales."""
    i = 0
    n = len(text)
    buf: list[str] = []

    def _flush(val: str, baseline: Optional[str] = None, scale: float = 1.0) -> None:
        if not val:
            return
        run = p.add_run()
        run.text = val
        run.font.name = font
        run.font.size = Pt(size * scale)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
        if baseline is not None:
            rPr = run._r.get_or_add_rPr()
            rPr.set("baseline", baseline)

    while i < n:
        if text[i] in ("^", "_") and i + 1 < n and text[i + 1] == "{":
            end = text.find("}", i + 2)
            if end != -1:
                _flush("".join(buf))
                buf.clear()
                script_txt = text[i + 2 : end]
                baseline = "32000" if text[i] == "^" else "-24000"
                _flush(script_txt, baseline=baseline, scale=0.76)
                i = end + 1
                continue
        buf.append(text[i])
        i += 1
    _flush("".join(buf))


def add_textbox(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str = "",
    font: str = FONT_BODY,
    size: float = 11,
    color: RGBColor = INK_BODY,
    bold: bool = False,
    italic: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.15,
    margin: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin[0])
    tf.margin_right = Inches(margin[1])
    tf.margin_top = Inches(margin[2])
    tf.margin_bottom = Inches(margin[3])
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    _append_math_runs(p, text, font, size, color, bold=bold, italic=italic)
    return tb


def add_rich_paragraphs(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    paragraphs: Sequence[dict],
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    margin: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin[0])
    tf.margin_right = Inches(margin[1])
    tf.margin_top = Inches(margin[2])
    tf.margin_bottom = Inches(margin[3])

    for idx, pspec in enumerate(paragraphs):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = pspec.get("align", PP_ALIGN.LEFT)
        p.line_spacing = pspec.get("line_spacing", 1.15)
        if "space_after" in pspec:
            p.space_after = Pt(pspec["space_after"])
        if "space_before" in pspec:
            p.space_before = Pt(pspec["space_before"])
        for rspec in pspec["runs"]:
            txt, fnt, sz, col, bld = rspec
            _append_math_runs(p, txt, fnt, sz, col, bold=bld)
    return tb


def add_chrome(
    slide,
    eyebrow: str,
    slide_num: int,
    footer_text: str,
    dark: bool = False,
) -> None:
    set_slide_bg(slide, DARK_BG if dark else LIGHT_BG)
    eyebrow_col = SLATE_BRIGHT if dark else SLATE_DARK
    counter_col = SILVER if dark else INK_MUTED
    rule_col = DARK_BORDER if dark else BORDER_LIGHT
    foot_col = SILVER if dark else INK_MUTED

    add_textbox(
        slide,
        0.55,
        0.24,
        9.40,
        0.24,
        eyebrow,
        font=FONT_MONO,
        size=9.5,
        color=eyebrow_col,
        bold=True,
    )
    add_textbox(
        slide,
        11.20,
        0.24,
        1.58,
        0.24,
        f"{slide_num:02d} / {TOTAL_SLIDES:02d}",
        font=FONT_MONO,
        size=9.5,
        color=counter_col,
        align=PP_ALIGN.RIGHT,
    )
    add_rect(slide, 0.55, 0.54, 12.23, 0.012, fill=rule_col)
    add_textbox(
        slide,
        0.55,
        7.12,
        12.23,
        0.24,
        footer_text,
        font=FONT_BODY,
        size=9,
        color=foot_col,
    )


def add_slide_title(slide, title: str, dark: bool = False, y: float = 0.64, size: float = 23) -> None:
    add_textbox(
        slide,
        0.55,
        y,
        12.23,
        0.48,
        title,
        font=FONT_DISPLAY,
        size=size,
        color=IVORY if dark else INK_DARK,
        bold=False,
    )


def add_card(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: RGBColor,
    border: Optional[RGBColor] = None,
    accent_left: Optional[RGBColor] = None,
    accent_top: Optional[RGBColor] = None,
    rounded: bool = False,
    accent_thickness: float = 0.06,
):
    card = add_rect(slide, x, y, w, h, fill=fill, line=border, line_pt=0.75, rounded=rounded)
    if accent_left is not None:
        add_rect(slide, x, y, accent_thickness, h, fill=accent_left)
    if accent_top is not None:
        add_rect(slide, x, y, w, accent_thickness, fill=accent_top)
    return card


def add_pill(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    fill: RGBColor,
    text_color: RGBColor,
    border: Optional[RGBColor] = None,
    font: str = FONT_MONO,
    size: float = 8.5,
    bold: bool = True,
):
    add_rect(slide, x, y, w, h, fill=fill, line=border, line_pt=0.65, rounded=True)
    add_textbox(
        slide,
        x + 0.04,
        y + 0.01,
        w - 0.08,
        h - 0.02,
        text,
        font=font,
        size=size,
        color=text_color,
        bold=bold,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )


def _format_asset_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _validate_required_assets() -> None:
    """Verifica que existan todas las capturas y figuras requeridas antes de armar el PPTX."""
    missing_shots = [SCREENSHOTS / name for name in REQUIRED_SCREENSHOTS if not (SCREENSHOTS / name).is_file()]
    missing_figs = [FIGURES / name for name in REQUIRED_FIGURES if not (FIGURES / name).is_file()]
    if not missing_shots and not missing_figs:
        return

    parts: list[str] = ["Faltan imágenes requeridas para generar la presentación:"]
    if missing_shots:
        shot_list = ", ".join(_format_asset_path(p) for p in missing_shots)
        parts.append(
            f"- Capturas faltantes ({len(missing_shots)}): {shot_list}\n"
            "  Regenéralas con: python scripts/capture_doc_screenshots.py"
        )
    if missing_figs:
        fig_list = ", ".join(_format_asset_path(p) for p in missing_figs)
        parts.append(
            f"- Figuras faltantes ({len(missing_figs)}): {fig_list}\n"
            "  Regenéralas con: python -m src.simulation.charts_export"
        )
    raise FileNotFoundError("\n".join(parts))


def add_picture_fit(
    slide,
    img_path: Path,
    x: float,
    y: float,
    max_w: float,
    max_h: float,
    border_color: Optional[RGBColor] = None,
    bg_fill: Optional[RGBColor] = None,
    pad: float = 0.07,
    caption: Optional[str] = None,
    dark: bool = False,
):
    if not img_path.is_file():
        hint = (
            "python -m src.simulation.charts_export"
            if img_path.parent == FIGURES
            else "python scripts/capture_doc_screenshots.py"
        )
        raise FileNotFoundError(
            f"No se encontró la imagen requerida: {img_path}. Regenérala con: {hint}"
        )
    if bg_fill is not None or border_color is not None:
        add_rect(slide, x, y, max_w, max_h, fill=bg_fill, line=border_color, line_pt=0.75)

    cap_h = 0.28 if caption else 0.0
    inner_x = x + pad
    inner_y = y + pad
    inner_w = max_w - 2 * pad
    inner_h = max_h - 2 * pad - cap_h

    with Image.open(img_path) as im:
        iw, ih = im.size

    scale = min(inner_w / iw, inner_h / ih)
    draw_w = iw * scale
    draw_h = ih * scale
    px = inner_x + (inner_w - draw_w) / 2.0
    py = inner_y + (inner_h - draw_h) / 2.0

    slide.shapes.add_picture(str(img_path), Inches(px), Inches(py), Inches(draw_w), Inches(draw_h))

    if caption:
        add_textbox(
            slide,
            x + pad,
            y + max_h - cap_h - 0.02,
            max_w - 2 * pad,
            cap_h,
            caption,
            font=FONT_BODY,
            size=8.5,
            color=SILVER if dark else INK_MUTED,
            align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE,
        )


def _set_cell_border(cell, bottom_hex: str, bottom_w: str = "6350") -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        old = tc_pr.find(f"{{{tc_pr.nsmap['a']}}}{tag.split(':')[1]}")
        if old is not None:
            tc_pr.remove(old)
    no_ln = lambda name: parse_xml(f'<a:{name} {nsdecls("a")} w="0"><a:noFill/></a:{name}>')
    tc_pr.append(no_ln("lnL"))
    tc_pr.append(no_ln("lnR"))
    tc_pr.append(no_ln("lnT"))
    tc_pr.append(
        parse_xml(
            f'<a:lnB {nsdecls("a")} w="{bottom_w}" cap="flat" cmpd="sng" algn="ctr">'
            f'<a:solidFill><a:srgbClr val="{bottom_hex}"/></a:solidFill>'
            f"</a:lnB>"
        )
    )


def add_table_styled(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    col_widths: Sequence[float],
    dark: bool = False,
    font_size: float = 9.0,
    mono_cols: Sequence[int] = (),
    aligns: Optional[Sequence[PP_ALIGN]] = None,
    row_height_header: float = 0.36,
):
    n_rows = len(rows) + 1
    n_cols = len(headers)
    tbl_shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shape.table
    tbl.first_row = False
    tbl.horz_banding = False

    for c_idx, cw in enumerate(col_widths):
        tbl.columns[c_idx].width = Inches(cw)

    body_row_h = max(0.30, (h - row_height_header) / max(1, len(rows)))
    tbl.rows[0].height = Inches(row_height_header)
    for r_idx in range(1, n_rows):
        tbl.rows[r_idx].height = Inches(body_row_h)

    hdr_fill = DARK_CARD_ALT if dark else GRAPHITE
    hdr_txt = IVORY
    row_a = DARK_CARD if dark else WHITE
    row_b = DARK_BG if dark else PAPER_SUBTLE
    txt_col = IVORY_SOFT if dark else INK_BODY
    txt_mono_col = SLATE_BRIGHT if dark else SLATE_DARK
    border_hex = _rgb_hex(DARK_BORDER if dark else BORDER_LIGHT)

    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = hdr_fill
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.03)
        cell.margin_bottom = Inches(0.03)
        _set_cell_border(cell, _rgb_hex(SLATE_BRIGHT if dark else SLATE), "12700")
        p = cell.text_frame.paragraphs[0]
        p.alignment = aligns[c_idx] if aligns else PP_ALIGN.LEFT
        _append_math_runs(p, h_text, FONT_MONO, 8.3, hdr_txt, bold=True)

    for r_idx, row in enumerate(rows, start=1):
        fill_c = row_a if r_idx % 2 == 1 else row_b
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = fill_c
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            _set_cell_border(cell, border_hex, "6350")
            p = cell.text_frame.paragraphs[0]
            p.alignment = aligns[c_idx] if aligns else PP_ALIGN.LEFT
            p.line_spacing = 1.12
            is_mono = c_idx in mono_cols
            cell_font = FONT_MONO if is_mono else FONT_BODY
            cell_color = txt_mono_col if is_mono else (IVORY if (dark and c_idx == 0) else txt_col)
            _append_math_runs(p, val, cell_font, font_size, cell_color, bold=(c_idx == 0))
    return tbl_shape


def add_section_divider(
    prs: Presentation,
    sec_num: int,
    doc_ref: str,
    title: str,
    subtitle: str,
    items: Sequence[Tuple[str, str]],
    slide_num: int,
) -> None:
    """Mini-portada de sección con su propio índice interno (1 o 2 columnas)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(
        slide,
        f"SECCIÓN {sec_num:02d} · {doc_ref}",
        slide_num,
        "Ciudad Bicentenario · Simulador Hidráulico de Red de Alcantarillado (2D + 3D)",
        dark=True,
    )

    add_textbox(
        slide,
        9.45,
        0.98,
        3.40,
        2.30,
        f"{sec_num:02d}",
        font=FONT_DISPLAY,
        size=132,
        color=DARK_WATERMARK,
        align=PP_ALIGN.RIGHT,
    )

    add_rect(slide, 0.58, 1.18, 0.10, 2.28, fill=SLATE_BRIGHT)
    add_textbox(
        slide,
        0.92,
        1.16,
        8.60,
        1.30,
        title,
        font=FONT_DISPLAY,
        size=33,
        color=IVORY,
        line_spacing=1.08,
    )
    add_textbox(
        slide,
        0.92,
        2.56,
        8.80,
        0.90,
        subtitle,
        font=FONT_BODY,
        size=14,
        color=SILVER,
        line_spacing=1.20,
    )

    add_rect(slide, 0.55, 3.82, 12.23, 0.012, fill=DARK_BORDER)
    add_textbox(
        slide,
        0.55,
        4.04,
        8.0,
        0.26,
        "ÍNDICE DE ESTA SECCIÓN",
        font=FONT_MONO,
        size=9.5,
        color=SLATE_BRIGHT,
        bold=True,
    )

    if len(items) <= 4:
        y_pos = 4.46
        for sl_tag, label in items:
            add_rect(slide, 0.58, y_pos + 0.09, 0.12, 0.12, fill=SLATE_BRIGHT)
            add_rich_paragraphs(
                slide,
                0.84,
                y_pos,
                11.8,
                0.38,
                [{"runs": [(sl_tag + "  ", FONT_MONO, 10.5, SLATE_BRIGHT, True), (label, FONT_BODY, 12.5, IVORY_SOFT, False)]}],
            )
            y_pos += 0.50
    else:
        half = (len(items) + 1) // 2
        for idx, (sl_tag, label) in enumerate(items):
            col = 0 if idx < half else 1
            row = idx if idx < half else idx - half
            ix = 0.58 if col == 0 else 6.72
            iy = 4.44 + row * 0.48
            add_rect(slide, ix, iy + 0.09, 0.11, 0.11, fill=SLATE_BRIGHT)
            add_rich_paragraphs(
                slide,
                ix + 0.24,
                iy,
                5.75,
                0.38,
                [{"runs": [(sl_tag + "  ", FONT_MONO, 9.5, SLATE_BRIGHT, True), (label, FONT_BODY, 11.2, IVORY_SOFT, False)]}],
            )


# =============================================================================
# Construcción de las 40 diapositivas
# =============================================================================
def build_presentation(output_path: Path = OUT_PPTX) -> Path:
    output_path = Path(output_path)
    _validate_required_assets()
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    blank = prs.slide_layouts[6]

    # -------------------------------------------------------------------------
    # SLIDE 01 · PORTADA PRINCIPAL (Dark)
    # -------------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    add_chrome(
        s1,
        "01 · PORTADA",
        1,
        "Universidad de Cartagena · Facultad de Ingeniería · Ingeniería de Sistemas · Sustentación Final",
        dark=True,
    )
    add_textbox(s1, 0.58, 1.12, 6.85, 0.90, "CIUDAD BICENTENARIO", font=FONT_DISPLAY, size=40, color=IVORY)
    add_textbox(
        s1,
        0.58,
        1.98,
        6.85,
        0.65,
        "Simulador Hidráulico de Red de Alcantarillado (2D + 3D)",
        font=FONT_BODY_SEMI,
        size=18.5,
        color=SLATE_BRIGHT,
    )
    add_rect(s1, 0.58, 2.64, 2.05, 0.055, fill=SLATE_BRIGHT)
    add_textbox(
        s1,
        0.58,
        2.92,
        6.75,
        1.10,
        "Modelado mediante grafo dirigido y estructuras de datos propias, simulación temporal conservativa de masa, análisis de flujo máximo (Ford-Fulkerson) y visualización hidráulica 3D nativa.",
        font=FONT_BODY,
        size=13,
        color=IVORY_SOFT,
        line_spacing=1.25,
    )

    kpis_s1 = [
        ("46", "Vértices DAG"),
        ("59", "Tuberías · 19.16 km"),
        ("0.359", "m³/s F_{max} (FF)"),
        ("57/57", "Pruebas OK"),
    ]
    kx = 0.58
    for val, lbl in kpis_s1:
        add_card(s1, kx, 4.34, 1.60, 0.96, fill=DARK_CARD, border=DARK_BORDER, accent_top=SLATE_BRIGHT, accent_thickness=0.04)
        add_textbox(s1, kx + 0.10, 4.44, 1.40, 0.42, val, font=FONT_DISPLAY, size=19, color=IVORY)
        add_textbox(s1, kx + 0.10, 4.90, 1.40, 0.30, lbl, font=FONT_BODY, size=9, color=SILVER)
        kx += 1.71

    add_rect(s1, 7.68, 0.96, 0.025, 4.65, fill=SLATE_BRIGHT)
    add_picture_fit(
        s1,
        SCREENSHOTS / "03_6a_vista_3d_cuenca.png",
        7.98,
        0.96,
        4.80,
        2.52,
        border_color=DARK_BORDER,
        bg_fill=DARK_CARD,
        pad=0.06,
        caption="Vista 3D Nativa · Cuenca, HGL, partículas y PTAR 31",
        dark=True,
    )
    add_rich_paragraphs(
        s1,
        7.98,
        3.62,
        4.80,
        2.05,
        [
            {"runs": [("INSTITUCIÓN Y PROGRAMA", FONT_MONO, 8.5, SLATE_BRIGHT, True)], "space_after": 1},
            {"runs": [("Universidad de Cartagena · Ingeniería de Sistemas", FONT_BODY_SEMI, 11.0, IVORY, False)], "space_after": 5},
            {"runs": [("ASIGNATURA", FONT_MONO, 8.5, SLATE_BRIGHT, True)], "space_after": 1},
            {"runs": [("Estructuras de Datos", FONT_BODY, 10.5, IVORY_SOFT, False)], "space_after": 5},
            {"runs": [("DOCENTE", FONT_MONO, 8.5, SLATE_BRIGHT, True)], "space_after": 1},
            {"runs": [("Juan Carlos García Ojeda", FONT_BODY_SEMI, 11.0, IVORY, False)], "space_after": 5},
            {"runs": [("CASO DE ESTUDIO · STACK", FONT_MONO, 8.5, SLATE_BRIGHT, True)], "space_after": 1},
            {"runs": [("Ciudad Bicentenario (PTAR 31) · Python 3.12 · PySide6 · QPainter 2D/3D", FONT_BODY, 9.8, SILVER, False)]},
        ],
    )
    add_rect(s1, 0.58, 5.82, 12.20, 0.012, fill=DARK_BORDER)
    add_textbox(s1, 0.58, 5.98, 2.2, 0.24, "AUTORES", font=FONT_MONO, size=9, color=SLATE_BRIGHT, bold=True)
    add_textbox(
        s1,
        0.58,
        6.26,
        12.20,
        0.42,
        "Lionny Lin Li  ·  María Alejandra Ramos Naizir  ·  Daniel Esteban Borre Caro",
        font=FONT_BODY_SEMI,
        size=13,
        color=IVORY,
    )

    # -------------------------------------------------------------------------
    # SLIDE 02 · ÍNDICE GENERAL DE CONTENIDOS (Light)
    # -------------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_chrome(
        s2,
        "02 · ÍNDICE DE CONTENIDOS",
        2,
        "Estructura modular de 6 capítulos con mini-portadas e índices internos por sección",
        dark=False,
    )
    add_slide_title(s2, "Agenda de Sustentación y Estructura del Proyecto", dark=False)

    agenda_items = [
        ("01", "Slides 04–06", "RF01–RF12", "Contexto, Problemática y Objetivos",
         "Caso Ciudad Bicentenario, 4 retos técnicos, pregunta problema, 4 pilares y rúbrica."),
        ("02", "Slides 08–09", "ARQUITECTURA", "Propuesta de Solución y Arquitectura",
         "5 capas desacopladas en src/, decisiones de diseño clave y progresión en 3 niveles."),
        ("03", "Slides 11–14", "6 ED · I/O", "Grafo, Dataset y Estructuras Propias",
         "Anatomía DAG, diccionario de datos, 6 estructuras desde cero y respaldo de Manning."),
        ("04", "Slides 16–23", "ALG · MOTOR", "Algoritmos y Motor Hidráulico",
         "BFS/DFS/Kahn, Ford-Fulkerson, reparto 1/8 (48.5 ha), traza Nodo 20 y control defensivo."),
        ("05", "Slides 25–34", "2D · 3D · 57T", "Resultados, Vista 2D/3D y Evidencias",
         "Comparativa E1–E5, modos 2D, módulo 3D nativo, intervenciones, DOCX OMML y 57 tests."),
        ("06", "Slides 36–40", "DEMO · Q&A", "Conclusiones, Demo y Respaldo Técnico",
         "Impacto técnico, guion cronometrado en vivo (12 min) y 10 preguntas frecuentes Q&A."),
    ]
    cw, ch = 5.95, 1.70
    gap_x, gap_y = 0.33, 0.22
    for idx, (num, rng, tag, title, desc) in enumerate(agenda_items):
        col = idx % 2
        row = idx // 2
        cx = 0.55 + col * (cw + gap_x)
        cy = 1.24 + row * (ch + gap_y)
        add_card(s2, cx, cy, cw, ch, fill=WHITE, border=BORDER_LIGHT, accent_left=SLATE, accent_thickness=0.07)
        add_textbox(s2, cx + 0.22, cy + 0.16, 0.58, 0.44, num, font=FONT_DISPLAY, size=22, color=SLATE_DARK)
        add_textbox(s2, cx + 0.82, cy + 0.22, 2.20, 0.26, rng, font=FONT_MONO, size=9.5, color=INK_MUTED)
        add_pill(s2, cx + cw - 1.56, cy + 0.16, 1.38, 0.30, tag, fill=SLATE_SOFT, text_color=SLATE_DARK, border=BORDER_LIGHT, size=8.0)
        add_textbox(s2, cx + 0.22, cy + 0.66, cw - 0.38, 0.34, title, font=FONT_BODY_SEMI, size=13.5, color=INK_DARK)
        add_textbox(s2, cx + 0.22, cy + 1.02, cw - 0.38, 0.58, desc, font=FONT_BODY, size=10, color=INK_BODY, line_spacing=1.18)

    # -------------------------------------------------------------------------
    # SLIDE 03 · MINI-PORTADA SECCIÓN 01 (Dark)
    # -------------------------------------------------------------------------
    add_section_divider(
        prs,
        1,
        "GUIA_DOCENTE · CONTEXTO Y REQUISITOS",
        "Contexto, Problemática\ny Objetivos",
        "Diagnóstico del caso de estudio de Ciudad Bicentenario, retos hidráulicos/algorítmicos y trazabilidad con RF01–RF12.",
        [
            ("Slide 04 ·", "Contexto del Caso de Estudio: Red de Ciudad Bicentenario"),
            ("Slide 05 ·", "Problemática: 4 Retos Técnicos y Pregunta Problema"),
            ("Slide 06 ·", "Objetivos del Proyecto, Cobertura RF01–RF12 y Rúbrica"),
        ],
        3,
    )

    # -------------------------------------------------------------------------
    # SLIDE 04 · CONTEXTO DEL CASO DE ESTUDIO (Light)
    # -------------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_chrome(
        s4,
        "04 · CONTEXTO DEL CASO DE ESTUDIO",
        4,
        "Fuente oficial: DataSetBicentenario.xlsx y carpeta normalizada data/csv/",
        dark=False,
    )
    add_slide_title(s4, "Contexto: Red de Alcantarillado Ciudad Bicentenario", dark=False)

    blocks_s4 = [
        ("CUENCA Y UBICACIÓN", "Macroproyecto Ciudad Bicentenario, Cartagena de Indias. Área tributaria total A = 388.0 ha y coeficiente de escorrentía C = 0.75."),
        ("TOPOLOGÍA DE LA RED", "Grafo acíclico dirigido (DAG) de 46 vértices: 8 fuentes de entrada (1, 6, 9, 17, 18, 19, 20, 27), 37 pozos intermedios y 1 sumidero."),
        ("CONDUCCIÓN Y DESCARGA", "59 tuberías dirigidas (P1–P59, 19,163.57 m totales), diámetros comerciales de 8\" a 20\", n = 0.015, S = 0.01 m/m hacia PTAR Punta Canoa (Nodo 31)."),
        ("OBJETO DE SIMULACIÓN", "Analizar 5 escenarios de precipitación (0 a 100 mm/h) en horizonte de 90 min (60 min lluvia + 30 min drenaje) identificando sobrecargas y reboses."),
    ]
    by = 1.26
    for idx, (k, v) in enumerate(blocks_s4):
        add_textbox(s4, 0.55, by, 5.10, 0.24, k, font=FONT_MONO, size=9, color=SLATE_DARK, bold=True)
        add_textbox(s4, 0.55, by + 0.25, 5.10, 0.88, v, font=FONT_BODY, size=10.8, color=INK_BODY, line_spacing=1.18)
        if idx < 3:
            add_rect(s4, 0.55, by + 1.24, 5.10, 0.012, fill=BORDER_LIGHT)
        by += 1.40

    add_picture_fit(
        s4,
        SCREENSHOTS / "00_vista_general.png",
        5.90,
        1.26,
        6.88,
        5.42,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.08,
        caption="Vista general de la aplicación PySide6 (Escenario 3, t = 35.0 min, modo Instantáneo O(t)).",
        dark=False,
    )

    # -------------------------------------------------------------------------
    # SLIDE 05 · PROBLEMÁTICA: 4 RETOS Y PREGUNTA PROBLEMA (Light — estilo ref Slide 5)
    # -------------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_chrome(
        s5,
        "05 · PROBLEMÁTICA Y PREGUNTA DE INVESTIGACIÓN",
        5,
        "Diagnóstico de los 4 retos técnicos derivados de GuiaDocente.md y el dataset oficial",
        dark=False,
    )
    add_slide_title(s5, "4 Retos Técnicos en la Simulación de la Red", dark=False)

    retos = [
        ("01", "Escorrentía pluvial vs. capacidad sanitaria",
         "Una lluvia moderada (30 mm/h sobre 388 ha) genera 24.27 m³/s, superando 67.5× el flujo máximo que soporta la red instalada (Ø 8\"–20\")."),
        ("02", "Tránsito realista sin teletransporte",
         "El agua no puede cruzar 19.16 km en un instante: requiere velocidades Manning, retardos t_{i} = L_{i}/V_{i} e invariancia al variar Δt."),
        ("03", "Rigor algorítmico sin cajas negras",
         "Prohibición expresa de delegar grafos, colas o heaps en NetworkX, deque o heapq; cada estructura y recorrido debe auditarse desde cero."),
        ("04", "Visibilidad espacial y diagnóstico de fallas",
         "El dataset carece de cotas Z topográficas y exige herramientas claras para detectar cuellos de botella, desconexiones y reboses."),
    ]
    for idx, (rnum, rtitle, rdesc) in enumerate(retos):
        col = idx % 2
        row = idx // 2
        rx = 0.55 + col * 6.32
        ry = 1.32 + row * 2.15
        add_textbox(s5, rx, ry, 0.72, 0.56, rnum, font=FONT_DISPLAY, size=28, color=SLATE)
        add_textbox(s5, rx + 0.82, ry + 0.04, 5.05, 0.34, rtitle, font=FONT_BODY_SEMI, size=13.5, color=INK_DARK)
        add_textbox(s5, rx + 0.82, ry + 0.44, 5.05, 1.32, rdesc, font=FONT_BODY, size=10.8, color=INK_BODY, line_spacing=1.22)
    add_rect(s5, 0.55, 3.34, 12.23, 0.012, fill=BORDER_LIGHT)
    add_rect(s5, 6.66, 1.30, 0.012, 4.10, fill=BORDER_LIGHT)

    add_card(s5, 0.55, 5.66, 12.23, 1.18, fill=DARK_BG, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.08)
    add_textbox(s5, 0.82, 5.78, 5.0, 0.22, "PREGUNTA PROBLEMA", font=FONT_MONO, size=9, color=SLATE_BRIGHT, bold=True)
    add_textbox(
        s5,
        0.82,
        6.04,
        11.75,
        0.68,
        "¿Cómo diseñar e implementar en Python una aplicación con estructuras de datos propias que modele, simule temporalmente con conservación exacta de masa y visualice en 2D/3D el comportamiento hidráulico de la red de Ciudad Bicentenario?",
        font=FONT_BODY_SEMI,
        size=11.5,
        color=IVORY,
        line_spacing=1.18,
    )

    # -------------------------------------------------------------------------
    # SLIDE 06 · OBJETIVOS, RF01-RF12 Y RÚBRICA (Light — estilo ref Slide 6 + RF)
    # -------------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_chrome(
        s6,
        "06 · OBJETIVOS Y COBERTURA RF01–RF12",
        6,
        "Alineación completa con GuiaDocente.md (requisitos funcionales y Nivel Avanzado 5.0)",
        dark=False,
    )
    add_slide_title(s6, "Objetivos del Proyecto, Requisitos y Rúbrica", dark=False)

    # Izquierda: Objetivo general + Pesos
    add_card(s6, 0.55, 1.24, 4.15, 5.58, fill=DARK_BG, border=DARK_BORDER)
    add_textbox(s6, 0.80, 1.46, 3.65, 0.24, "OBJETIVO GENERAL", font=FONT_MONO, size=9.5, color=SLATE_BRIGHT, bold=True)
    add_rect(s6, 0.80, 1.76, 1.35, 0.045, fill=SLATE_BRIGHT)
    add_textbox(
        s6,
        0.80,
        1.94,
        3.65,
        1.78,
        "Desarrollar una aplicación de escritorio en Python para representar, simular y visualizar el comportamiento temporal del flujo en Ciudad Bicentenario mediante grafos dirigidos y estructuras propias ante escenarios de lluvia.",
        font=FONT_BODY,
        size=11.0,
        color=IVORY_SOFT,
        line_spacing=1.22,
    )
    add_rect(s6, 0.80, 3.88, 3.65, 0.012, fill=DARK_BORDER)
    add_textbox(s6, 0.80, 4.04, 3.65, 0.24, "RÚBRICA DOCENTE (100%)", font=FONT_MONO, size=8.8, color=SLATE_BRIGHT, bold=True)
    rubric_s6 = [
        ("20%", "Grafo y 6 estructuras propias"),
        ("25%", "Simulación temporal y masa"),
        ("15%", "BFS, DFS, Kahn y consultas"),
        ("15%", "Utilización y sobrecargas"),
        ("10%", "GUI PySide6 (2D + 3D nativo)"),
        ("10%", "57 pruebas unitarias (unittest)"),
        ("05%", "Documentación y sustentación"),
    ]
    ry = 4.34
    for pct, rtxt in rubric_s6:
        add_rich_paragraphs(
            s6,
            0.80,
            ry,
            3.65,
            0.30,
            [{"runs": [(pct + " · ", FONT_MONO, 8.8, SLATE_BRIGHT, True), (rtxt, FONT_BODY, 9.2, SILVER, False)]}],
        )
        ry += 0.32

    # Derecha arriba: 4 Pilares conectados verticalmente (como Slide 6 ref)
    add_rect(s6, 5.29, 1.56, 0.03, 3.15, fill=SLATE)
    pilares = [
        ("01", "Modelar e Ingestar (RF01–RF02)", "Carga dual Excel/CSV validada, grafo dirigido DAG (46/59) y 6 estructuras desde cero."),
        ("02", "Recorrer y Analizar (RF08, RF10)", "BFS/DFS animados, Kahn, búsqueda O(1), atribución de fuentes y Ford-Fulkerson."),
        ("03", "Simular con Masa Exacta (RF04–RF07)", "Método Racional, reparto capacidad vs. 1/8 (48.5 ha), PriorityQueue y escala 5 colores."),
        ("04", "Visualizar 2D/3D y Reportar (RF03, RF09, RF11–RF12)", "Mapa 2D + Motor 3D QPainter, controles temporales, comparación E1–E5 y DOCX OMML."),
    ]
    py = 1.28
    for pnum, ptitle, pdesc in pilares:
        add_circle_badge(s6, 5.02, py + 0.06, 0.56, pnum, fill=LIGHT_BG, border=SLATE, text_color=SLATE_DARK, size=11)
        add_textbox(s6, 5.74, py, 7.04, 0.30, ptitle, font=FONT_BODY_SEMI, size=12, color=INK_DARK)
        add_textbox(s6, 5.74, py + 0.32, 7.04, 0.52, pdesc, font=FONT_BODY, size=9.8, color=INK_BODY, line_spacing=1.16)
        py += 1.05

    # Derecha abajo: Franja Nivel 5.0
    add_card(s6, 5.02, 5.66, 7.76, 1.16, fill=PAPER_SUBTLE, border=SLATE, accent_left=SLATE_DARK, accent_thickness=0.07)
    add_textbox(s6, 5.24, 5.78, 7.35, 0.24, "CRITERIOS DE NIVEL AVANZADO (5.0) CUMPLIDOS", font=FONT_MONO, size=8.8, color=SLATE_DARK, bold=True)
    add_textbox(
        s6,
        5.24,
        6.06,
        7.35,
        0.66,
        "Distribución elaborada de flujo · Cola de prioridad estable · Almacenamiento finito en pozos (4.0 m³) · Sub-pasos continuos invariantes a Δt · Visualización avanzada (2D + 3D nativo) · Balance de masa (~10⁻⁹ m³).",
        font=FONT_BODY,
        size=9.6,
        color=INK_DARK,
        line_spacing=1.18,
    )

    # -------------------------------------------------------------------------
    # SLIDE 07 · MINI-PORTADA SECCIÓN 02 (Dark)
    # -------------------------------------------------------------------------
    add_section_divider(
        prs,
        2,
        "ARQUITECTURA Y CRITERIOS DE DISEÑO",
        "Propuesta de Solución y\nArquitectura",
        "Separación estricta entre núcleo algorítmico, motor hidráulico, ingesta I/O y capa gráfica 2D/3D.",
        [
            ("Slide 08 ·", "Arquitectura Modular en 5 Capas (src/)"),
            ("Slide 09 ·", "Decisiones de Diseño Clave y Progresión del Modelo en 3 Niveles"),
        ],
        7,
    )

    # -------------------------------------------------------------------------
    # SLIDE 08 · ARQUITECTURA MODULAR EN 5 CAPAS (Dark — estilo ref Slide 8)
    # -------------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    add_chrome(
        s8,
        "08 · ARQUITECTURA MODULAR",
        8,
        "Núcleo de estructuras, algoritmos y simulación completamente desacoplado de PySide6",
        dark=True,
    )
    add_slide_title(s8, "Arquitectura Modular del Sistema en 5 Capas", dark=True)

    layers = [
        ("06", "CLASES", "src/data_structures/ · Estructuras Propias",
         "Implementación íntegra desde cero sin NetworkX, deque ni heapq.",
         ["hash_table.py", "linked_list.py", "queue.py", "stack.py", "priority_queue.py", "graph.py"]),
        ("04", "MÓDULOS", "src/algorithms/ · Algoritmos de Grafos",
         "Recorridos animados, flujo máximo, consultas O(1) y ranking.",
         ["traversals.py", "max_flow.py", "queries.py", "analysis.py"]),
        ("01", "LOADER", "src/io/ · Ingesta Dual y Validación DAG",
         "Lectura/exportación .xlsx y data/csv/ con respaldo Manning.",
         ["data_loader.py", "DataSetBicentenario.xlsx", "data/csv/ (6 CSV)"]),
        ("07", "MOTOR", "src/simulation/ · Motor Hidráulico y Reportes",
         "Simulación conservativa, comparación E1–E5 y Word OMML.",
         ["engine.py", "models.py", "max_flow_estimator.py", "comparison.py", "reporter.py", "docx_exporter.py"]),
        ("14+", "VISTAS", "src/gui/ · Interfaz PySide6, 2D y Motor 3D",
         "Lienzo cartográfico, visor 3D nativo, paneles y workers.",
         ["app.py", "canvas/", "view3d/", "panels/", "workers.py", "theme.py"]),
    ]
    ly = 1.26
    for idx, (num, unit, title, desc, pills) in enumerate(layers):
        add_textbox(s8, 0.55, ly + 0.04, 0.90, 0.52, num, font=FONT_DISPLAY, size=27, color=SLATE_BRIGHT)
        add_textbox(s8, 0.55, ly + 0.56, 0.90, 0.22, unit, font=FONT_MONO, size=7.8, color=SILVER)
        add_textbox(s8, 1.55, ly + 0.06, 4.95, 0.34, title, font=FONT_BODY_SEMI, size=12.5, color=IVORY)
        add_textbox(s8, 1.55, ly + 0.42, 4.95, 0.46, desc, font=FONT_BODY, size=10, color=SILVER, line_spacing=1.15)

        px, py = 6.72, ly + 0.06
        for pill_txt in pills:
            pw = max(1.32, min(2.45, 0.28 + len(pill_txt) * 0.088))
            if px + pw > 12.78:
                px = 6.72
                py += 0.40
            add_pill(s8, px, py, pw, 0.32, pill_txt, fill=DARK_CARD, text_color=IVORY_SOFT, border=DARK_BORDER, size=8.2, bold=False)
            px += pw + 0.12

        if idx < 4:
            add_rect(s8, 0.55, ly + 1.00, 12.23, 0.012, fill=DARK_BORDER)
        ly += 1.13

    # -------------------------------------------------------------------------
    # SLIDE 09 · DECISIONES CLAVE Y PROGRESIÓN (Light — estilo ref Slide 9)
    # -------------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    add_chrome(
        s9,
        "09 · CRITERIOS DE DISEÑO Y PROGRESIÓN",
        9,
        "Decisiones arquitectónicas justificadas para auditabilidad, portabilidad y rigor físico",
        dark=False,
    )
    add_slide_title(s9, "Decisiones de Diseño Clave y Progresión del Modelo", dark=False)

    add_textbox(s9, 0.55, 1.24, 5.60, 0.24, "DECISIONES DE DISEÑO CLAVE", font=FONT_MONO, size=9.2, color=SLATE_DARK, bold=True)
    add_rect(s9, 0.55, 1.58, 0.055, 5.10, fill=SLATE)
    decs = [
        ("Núcleo propio sin librerías de grafos",
         "Todas las estructuras (HashTable, LinkedList, Queue, Stack, PriorityQueue, DirectedGraph) operan sin NetworkX ni heapq, permitiendo auditar cada operación O(1)/O(log n)."),
        ("Sub-pasos continuos + tope físico 120%",
         "Subdividir en Δt_{sim} ≤ 10s elimina teletransporte y dependencia de Δt; acotar entradas al 120% evita utilizaciones irreales (>5,000%) derivando el exceso a rebose."),
        ("Motor 3D nativo sobre QPainter puro",
         "Sin PyOpenGL ni drivers GPU: determinista en cualquier Windows en aula, ejecutable headless en pruebas unitarias y ~1–2 ms por cuadro."),
    ]
    dy = 1.60
    for dt, dd in decs:
        add_textbox(s9, 0.78, dy, 5.35, 0.30, dt, font=FONT_BODY_SEMI, size=12, color=INK_DARK)
        add_textbox(s9, 0.78, dy + 0.34, 5.35, 1.18, dd, font=FONT_BODY, size=10.2, color=INK_BODY, line_spacing=1.2)
        dy += 1.72

    add_textbox(s9, 6.55, 1.24, 6.20, 0.24, "PROGRESIÓN DEL MODELO (DE BASE A NIVEL 5.0)", font=FONT_MONO, size=9.2, color=SLATE_DARK, bold=True)
    # Escalera de 3 peldaños ascendente (estilo Slide 9 ref)
    # Peldaño 1 (abajo-izq)
    add_card(s9, 6.55, 5.16, 3.60, 1.50, fill=PAPER_SUBTLE, border=BORDER_LIGHT)
    add_textbox(s9, 6.72, 5.36, 0.85, 0.44, "N1", font=FONT_DISPLAY, size=22, color=SLATE_DARK)
    add_textbox(s9, 7.62, 5.34, 2.40, 1.15, "Grafo DAG + Carga Dual\n46 nodos, 59 aristas, validación Kahn y respaldo Manning.", font=FONT_BODY, size=9.8, color=INK_BODY, line_spacing=1.18)

    # Conector 1->2
    add_rect(s9, 7.02, 4.18, 0.03, 0.98, fill=SLATE)
    add_rect(s9, 7.02, 4.18, 0.46, 0.03, fill=SLATE)

    # Peldaño 2 (medio)
    add_card(s9, 7.48, 3.44, 4.10, 1.50, fill=WHITE, border=BORDER_LIGHT)
    add_textbox(s9, 7.66, 3.64, 0.85, 0.44, "N2", font=FONT_DISPLAY, size=22, color=SLATE)
    add_textbox(s9, 8.56, 3.62, 2.88, 1.15, "Motor Temporal Conservativo\nPriorityQueue de tránsito, pozos de 4.0 m³, 5 bandas RF07 y balance ~10⁻⁹ m³.", font=FONT_BODY, size=9.8, color=INK_BODY, line_spacing=1.18)

    # Conector 2->3
    add_rect(s9, 7.96, 2.46, 0.03, 0.98, fill=SLATE)
    add_rect(s9, 7.96, 2.46, 0.46, 0.03, fill=SLATE)

    # Peldaño 3 (arriba-der, oscuro)
    add_card(s9, 8.42, 1.72, 4.36, 1.50, fill=DARK_BG, border=DARK_BORDER)
    add_textbox(s9, 8.60, 1.92, 0.88, 0.44, "N3", font=FONT_DISPLAY, size=22, color=SLATE_BRIGHT)
    add_textbox(s9, 9.52, 1.90, 3.12, 1.15, "Nivel Avanzado (5.0)\nFord-Fulkerson (F_{max}), Vista 3D nativa (HGL + recesión), cirugía en vivo y DOCX OMML.", font=FONT_BODY, size=9.8, color=IVORY_SOFT, line_spacing=1.18)

    # -------------------------------------------------------------------------
    # SLIDE 10 · MINI-PORTADA SECCIÓN 03 (Dark)
    # -------------------------------------------------------------------------
    add_section_divider(
        prs,
        3,
        "GRAFO, DATASET Y ESTRUCTURAS PROPIAS",
        "Grafo, Dataset y\nEstructuras de Datos",
        "Representación topológica de la red, diccionario de datos validado e implementación desde cero de las 6 estructuras.",
        [
            ("Slide 11 ·", "Anatomía del Grafo Dirigido (46 Vértices, 59 Tuberías)"),
            ("Slide 12 ·", "Diccionario del Dataset (DataSetBicentenario.xlsx / 6 CSV)"),
            ("Slide 13 ·", "Estructuras Propias (1/2): HashTable, LinkedList, Queue y Stack"),
            ("Slide 14 ·", "Estructuras Propias (2/2): PriorityQueue, DirectedGraph e Ingesta Dual"),
        ],
        10,
    )

    # -------------------------------------------------------------------------
    # SLIDE 11 · ANATOMÍA DEL GRAFO DIRIGIDO (Light)
    # -------------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    add_chrome(
        s11,
        "11 · ANATOMÍA DEL GRAFO DIRIGIDO",
        11,
        "Implementado en src/data_structures/graph.py con ManholeNode y PipeEdge",
        dark=False,
    )
    add_slide_title(s11, "Anatomía del Grafo Dirigido (DirectedGraph)", dark=False)

    add_card(s11, 0.55, 1.24, 5.45, 2.40, fill=WHITE, border=BORDER_LIGHT, accent_left=SLATE, accent_thickness=0.06)
    add_textbox(s11, 0.76, 1.36, 5.05, 0.28, "Vértices (ManholeNode · 46 en total)", font=FONT_BODY_SEMI, size=12, color=INK_DARK)
    k_s11 = [("8 Fuentes", "1, 6, 9, 17–20, 27"), ("37 Pozos", "Inspección (4.0 m³)"), ("1 Sumidero", "PTAR 31 · Punta Canoa")]
    kx = 0.76
    for big, sub in k_s11:
        add_card(s11, kx, 1.72, 1.62, 0.88, fill=PAPER_SUBTLE, border=BORDER_LIGHT)
        add_textbox(s11, kx + 0.08, 1.80, 1.46, 0.30, big, font=FONT_DISPLAY, size=13, color=SLATE_DARK)
        add_textbox(s11, kx + 0.08, 2.14, 1.46, 0.36, sub, font=FONT_BODY, size=8.5, color=INK_BODY)
        kx += 1.72
    add_textbox(
        s11,
        0.76,
        2.74,
        5.05,
        0.78,
        "Cada ManholeNode almacena node_id, node_type ('source' | 'manhole' | 'sink'), coordenadas normalizadas (x, y) ∈ [0, 1]² y label (ej. 'PTAR Punta Canoa').",
        font=FONT_BODY,
        size=9.6,
        color=INK_BODY,
        line_spacing=1.18,
    )

    add_card(s11, 0.55, 3.82, 5.45, 3.00, fill=WHITE, border=BORDER_LIGHT, accent_left=GRAPHITE, accent_thickness=0.06)
    add_textbox(s11, 0.76, 3.94, 5.05, 0.28, "Aristas (PipeEdge · 59 Tuberías) y Adyacencias", font=FONT_BODY_SEMI, size=12, color=INK_DARK)
    add_rich_paragraphs(
        s11,
        0.76,
        4.30,
        5.05,
        2.36,
        [
            {"runs": [("• Atributos hidráulicos: ", FONT_BODY_SEMI, 9.8, INK_DARK, True), ("pipe_id (P1–P59), longitud L_{i} (19,163.57 m totales), diámetro D_{i} (8\"–20\"), rugosidad n=0.015, pendiente S=0.01 m/m y Q_{max}.", FONT_BODY, 9.6, INK_BODY, False)], "space_after": 7},
            {"runs": [("• Doble lista de adyacencia: ", FONT_BODY_SEMI, 9.8, INK_DARK, True), ("_adj (directa) para avanzar aguas abajo y _radj (inversa) para trazado aguas arriba y BFS desde PTAR 31.", FONT_BODY, 9.6, INK_BODY, False)], "space_after": 7},
            {"runs": [("• Creación automática: ", FONT_BODY_SEMI, 9.8, INK_DARK, True), ("add_pipe() registra nodos intermedios faltantes como 'manhole' preservando orden de inserción.", FONT_BODY, 9.6, INK_BODY, False)]},
        ],
    )

    add_picture_fit(
        s11,
        SCREENSHOTS / "03_1a_modo_instantaneo.png",
        6.22,
        1.24,
        6.56,
        5.58,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.07,
        caption="Topología completa en lienzo 2D: 8 fuentes (grafito), 37 pozos (vitela) y PTAR 31 (pizarra).",
        dark=False,
    )

    # -------------------------------------------------------------------------
    # SLIDE 12 · DICCIONARIO DEL DATASET (Light — estilo ref Slide 13)
    # -------------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_chrome(
        s12,
        "12 · DICCIONARIO DEL DATASET Y VALIDACIONES",
        12,
        "Paridad exacta entre DataSetBicentenario.xlsx y data/csv/ verificada en tests/test_loader.py",
        dark=False,
    )
    add_slide_title(s12, "Diccionario del Dataset y Reglas de Validación (6 Hojas / CSV)", dark=False)

    add_table_styled(
        s12,
        0.55,
        1.24,
        12.23,
        4.66,
        headers=("HOJA EXCEL / CSV", "REGISTROS", "ATRIBUTOS PRINCIPALES", "REGLAS VALIDADAS EN _validate_dataset()"),
        rows=[
            ("Source(s)\nsources.csv", "8 nodos", "node_id (1, 6, 9, 17, 18, 19, 20, 27)", "≥ 1 fuente; intersección vacía con sumideros (no puede ser fuente y PTAR)."),
            ("Sink(s)\nsinks.csv", "1 nodo", "node_id (31 · PTAR Punta Canoa)", "≥ 1 sumidero; destino alcanzable mediante rutas dirigidas."),
            ("Pipe(s)\npipes.csv", "59 aristas", "id, from, to, D (in), L (m), n, S, Qmax", "≥ 1 tubería; D, L, n, S > 0; si falta Qmax aplica Manning; verifica DAG sin ciclos."),
            ("Drainage Basin\ndrainage_basin.csv", "1 cuenca", "runoff_coefficient_c = 0.75, area_ha = 388.0", "Exige 0 < C ≤ 1 y área A > 0 ha para cálculo válido por Método Racional."),
            ("Precipitation Scenarios\nprecipitation_scenarios.csv", "5 escenarios", "id (1–5), condition, intensity_mm_h (0..100)", "≥ 1 escenario; intensidades ≥ 0 mm/h traducidas al español en la GUI."),
            ("Node Coords (opc.)\nnode_coords.csv", "46 coords", "node_id, x_norm, y_norm ∈ [0, 1]²", "Redes externas sin coords calculan layout topológico automático sin heredar."),
        ],
        col_widths=(2.35, 1.18, 3.80, 4.90),
        dark=False,
        font_size=9.0,
        mono_cols=(0, 1),
    )

    add_card(s12, 0.55, 6.08, 12.23, 0.78, fill=PAPER_SUBTLE, border=SLATE, accent_left=SLATE_DARK, accent_thickness=0.07)
    add_rich_paragraphs(
        s12,
        0.78,
        6.18,
        11.80,
        0.58,
        [{
            "runs": [
                ("VERIFICACIÓN DAG + AUDITORÍA P57: ", FONT_MONO, 8.8, SLATE_DARK, True),
                ("topological_sort(graph) confirma 46/46 nodos ordenados sin ciclos (DataLoadError si hay ciclos o callejones sin salida). Se conserva fielmente P57 = 12\" (0.08743 m³/s) del Excel oficial.", FONT_BODY, 9.8, INK_DARK, False),
            ],
            "line_spacing": 1.18,
        }],
    )

    # -------------------------------------------------------------------------
    # SLIDE 13 · ESTRUCTURAS PROPIAS (1/2) (Dark — estilo ref Slide 16)
    # -------------------------------------------------------------------------
    s13 = prs.slides.add_slide(blank)
    add_chrome(
        s13,
        "13 · ESTRUCTURAS PROPIAS · PARTE 1/2",
        13,
        "Implementación íntegra en src/data_structures/ sin delegar en collections ni dict para visitados",
        dark=True,
    )
    add_slide_title(s13, "Estructuras Propias (1/2): Acceso O(1) y Colecciones Lineales", dark=True)

    add_table_styled(
        s13,
        0.55,
        1.24,
        12.23,
        4.66,
        headers=("CLASE PROPIA", "COMPLEJIDAD", "¿CÓMO ESTÁ IMPLEMENTADA?", "USO EXACTO EN EL SIMULADOR"),
        rows=[
            ("HashTable[K, V]\nhash_table.py", "O(1) prom.\nput/get/in", "Tabla hash por encadenamiento separado (cubetas); capacidad inicial 16 y _rehash() al doble cuando factor de carga α > 0.75.", "Indexa nodos y tuberías por ID en DirectedGraph; almacena visitados, padres y distancias en BFS, DFS, Kahn y Ford-Fulkerson."),
            ("LinkedList[T]\nlinked_list.py", "O(1) extremos\nO(n) get_at", "Lista doblemente enlazada con DoublyLinkedNode (__slots__ = data, prev, next), punteros _head/_tail y búsqueda desde extremo cercano.", "Listas de adyacencia directa _adj e inversa _radj; respaldo de Queue/Stack; historial temporal self.history de TimeStepSnapshot."),
            ("Queue[T]\nqueue.py", "O(1)\nenq / deq", "Cola FIFO construida sobre LinkedList propia (enqueue = append, dequeue = pop_front, peek).", "Exploración por niveles en bfs(), animación bfs_anim_frames(), Kahn topológico, find_isolated_from_sinks() y Edmonds-Karp."),
            ("Stack[T]\nstack.py", "O(1)\npush / pop", "Pila LIFO construida sobre LinkedList propia (push = append, pop = pop_back, peek).", "Recorrido dfs() iterativo (inmune a RecursionError), dfs_anim_frames() y reconstrucción de rutas hasta PTAR 31."),
        ],
        col_widths=(2.10, 1.35, 4.38, 4.40),
        dark=True,
        font_size=9.2,
        mono_cols=(0, 1),
    )

    add_card(s13, 0.55, 6.08, 12.23, 0.78, fill=DARK_CARD, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.08)
    add_rich_paragraphs(
        s13,
        0.80,
        6.20,
        11.80,
        0.54,
        [{
            "runs": [
                ("PARTE 1/2 · CERO CAJAS NEGRAS: ", FONT_MONO, 9.0, SLATE_BRIGHT, True),
                ("Incluso la agenda de historial temporal (TimeStepSnapshot) y los visitados internos de los algoritmos de grafos usan exclusivamente nuestras propias clases LinkedList, HashTable, Queue y Stack.", FONT_BODY, 10.0, IVORY_SOFT, False),
            ],
            "line_spacing": 1.18,
        }],
    )

    # -------------------------------------------------------------------------
    # SLIDE 14 · ESTRUCTURAS PROPIAS (2/2) + INGESTA DUAL (Light — estilo ref Slide 17)
    # -------------------------------------------------------------------------
    s14 = prs.slides.add_slide(blank)
    add_chrome(
        s14,
        "14 · ESTRUCTURAS PROPIAS · PARTE 2/2",
        14,
        "Min-Heap binario propio, grafo dirigido dual y respaldo hidráulico de Manning",
        dark=False,
    )
    add_slide_title(s14, "Estructuras Propias (2/2): Min-Heap, Grafo e Ingesta Dual", dark=False)

    add_table_styled(
        s14,
        0.55,
        1.24,
        12.23,
        2.15,
        headers=("CLASE PROPIA", "COMPLEJIDAD", "¿CÓMO ESTÁ IMPLEMENTADA?", "USO EXACTO EN EL SIMULADOR"),
        rows=[
            ("PriorityQueue[T]\npriority_queue.py", "O(log n) push/pop\nO(1) peek", "Min-Heap binario sobre arreglo con tuplas (priority, _seq, item) garantizando desempate FIFO determinista.", "Cola global de llegadas _TransitEvent(arrival_time_s) en engine.py y ranking de tuberías críticas."),
            ("DirectedGraph\ngraph.py", "O(V + E)\nespacio", "Agrupa _nodes, _pipes, _sources, _sinks, _adj y _radj sobre HashTable + LinkedList manteniendo orden.", "Representa los 46 nodos y 59 tramos; habilita recorridos directos/inversos y aislamiento de cuencas."),
        ],
        col_widths=(2.10, 1.45, 4.34, 4.34),
        dark=False,
        font_size=9.0,
        mono_cols=(0, 1),
    )

    add_card(s14, 0.55, 3.58, 5.75, 3.24, fill=DARK_BG, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.07)
    add_textbox(s14, 0.78, 3.74, 5.30, 0.24, "MANNING DE RESPALDO Y CARGA DUAL (src/io/data_loader.py)", font=FONT_MONO, size=8.5, color=SLATE_BRIGHT, bold=True)
    add_textbox(s14, 0.78, 4.08, 5.30, 0.44, "Q_{max} = (1 / n) · A · (D / 4)^{2/3} · S^{1/2}", font=FONT_MONO, size=14.0, color=IVORY, bold=True)
    add_rich_paragraphs(
        s14,
        0.78,
        4.62,
        5.30,
        2.06,
        [
            {"runs": [("• Carga dual: ", FONT_BODY_SEMI, 10, IVORY, True), ("load_dataset() lee indistintamente DataSetBicentenario.xlsx o carpeta data/csv/.", FONT_BODY, 10, IVORY_SOFT, False)], "space_after": 6},
            {"runs": [("• Exportación reversible: ", FONT_BODY_SEMI, 10, IVORY, True), ("export_to_csv_dir() genera los 6 archivos CSV normalizados sin pérdida de precisión.", FONT_BODY, 10, IVORY_SOFT, False)], "space_after": 6},
            {"runs": [("• Respaldo automático: ", FONT_BODY_SEMI, 10, IVORY, True), ("si un dataset externo omite Q_{max}, lo calcula por Manning (n, D, S).", FONT_BODY, 10, SILVER, False)]},
        ],
    )

    add_picture_fit(
        s14,
        SCREENSHOTS / "04_1_carga_export_csv.png",
        6.52,
        3.58,
        6.26,
        3.24,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.07,
        caption="Evidencia CLI · Carga .xlsx, validación DAG (46/59) y exportación a 6 CSV.",
        dark=False,
    )

    # -------------------------------------------------------------------------
    # SLIDE 15 · MINI-PORTADA SECCIÓN 04 (Dark)
    # -------------------------------------------------------------------------
    add_section_divider(
        prs,
        4,
        "ALGORITMOS Y MOTOR HIDRÁULICO",
        "Algoritmos de Grafos y\nMotor Hidráulico",
        "Recorridos, flujo máximo, hidrología por Método Racional, tránsito sin teletransporte y traza matemática verificada.",
        [
            ("Slide 16 ·", "BFS, DFS Iterativo y Kahn"),
            ("Slide 17 ·", "Consultas O(1) y Atribución"),
            ("Slide 18 ·", "Ford-Fulkerson y Corte Mínimo"),
            ("Slide 19 ·", "Hidrología y Reparto (48.5 ha)"),
            ("Slide 20 ·", "Tránsito Temporal y Sub-pasos"),
            ("Slide 21 ·", "5 Colores, Pozos y Masa"),
            ("Slide 22 ·", "Traza Numérica Nodo 20 → P39"),
            ("Slide 23 ·", "Control Defensivo y Casos Borde"),
        ],
        15,
    )

    # -------------------------------------------------------------------------
    # SLIDE 16 · BFS, DFS ITERATIVO Y KAHN (Light)
    # -------------------------------------------------------------------------
    s16 = prs.slides.add_slide(blank)
    add_chrome(
        s16,
        "16 · RECORRIDOS Y ORDEN TOPOLÓGICO",
        16,
        "Implementados en src/algorithms/traversals.py sobre Queue, Stack y HashTable propias",
        dark=False,
    )
    add_slide_title(s16, "Recorridos BFS, DFS Iterativo y Ordenamiento Topológico", dark=False)

    cards_s16 = [
        ("BFS · Queue (FIFO)", SLATE,
         "Explora por niveles de saltos; reconstruye la ruta mínima en saltos con Stack y anima en vivo la Cola (FRENTE → FINAL)."),
        ("DFS Iterativo · Stack (LIFO)", GRAPHITE,
         "Explora en profundidad de forma iterativa evitando desbordamiento de pila; visualiza la Pila (TOPE ↑) y el backtracking."),
        ("Orden Topológico · Kahn", SLATE_DARK,
         "Valida mediante grados de entrada y Queue que la red es un DAG sin ciclos (46/46) y fija el orden del motor."),
    ]
    cw16 = 3.91
    for idx, (ct, acc, cd) in enumerate(cards_s16):
        cx = 0.55 + idx * (cw16 + 0.25)
        add_card(s16, cx, 1.24, cw16, 1.66, fill=WHITE, border=BORDER_LIGHT, accent_top=acc, accent_thickness=0.055)
        add_textbox(s16, cx + 0.16, 1.38, cw16 - 0.32, 0.32, ct, font=FONT_BODY_SEMI, size=12, color=INK_DARK)
        add_textbox(s16, cx + 0.16, 1.74, cw16 - 0.32, 1.06, cd, font=FONT_BODY, size=9.8, color=INK_BODY, line_spacing=1.18)

    add_picture_fit(
        s16,
        SCREENSHOTS / "02_1a_bfs_queue.png",
        0.55,
        3.08,
        5.98,
        3.78,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.07,
        caption="Animación BFS paso a paso con visor vivo de la Cola (Queue).",
        dark=False,
    )
    add_picture_fit(
        s16,
        SCREENSHOTS / "02_1b_dfs_stack.png",
        6.80,
        3.08,
        5.98,
        3.78,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.07,
        caption="Animación DFS paso a paso con visor vivo de la Pila (Stack).",
        dark=False,
    )

    # -------------------------------------------------------------------------
    # SLIDE 17 · CONSULTAS O(1), AISLAMIENTO Y ATRIBUCIÓN (Light)
    # -------------------------------------------------------------------------
    s17 = prs.slides.add_slide(blank)
    add_chrome(
        s17,
        "17 · CONSULTAS Y TRAZABILIDAD DE FUENTES",
        17,
        "Operaciones analíticas en src/algorithms/queries.py y panel Inspector",
        dark=False,
    )
    add_slide_title(s17, "Consultas O(1), Aislamiento de Cuenca y Trazabilidad", dark=False)

    q_cards = [
        ("Búsqueda O(1) y Alias Semánticos",
         "find_node() y find_pipe() consultan HashTable en O(1); search_entities() soporta subcadenas y alias ('ptar', 'punta canoa' → Nodo 31)."),
        ("Trazado Bidireccional y Aislamiento",
         "trace_upstream() (_radj) y trace_downstream() (_adj); el botón 'Aislar cuenca' atenúa todo excepto la subcuenca seleccionada."),
        ("Detección de Nodos Desconectados",
         "find_isolated_from_sinks() corre BFS inverso desde PTAR 31 y marca con borde discontinuo los nodos que pierden ruta al cerrar un tramo."),
        ("Composición por Fuente Aportante",
         "compute_source_attribution() calcula qué % del caudal en cualquier pozo o tramo proviene de cada fuente (F1..F27)."),
    ]
    qy = 1.24
    for title, body in q_cards:
        add_card(s17, 0.55, qy, 4.82, 1.28, fill=WHITE, border=BORDER_LIGHT, accent_left=SLATE, accent_thickness=0.06)
        add_textbox(s17, 0.74, qy + 0.12, 4.50, 0.28, title, font=FONT_BODY_SEMI, size=11.2, color=INK_DARK)
        add_textbox(s17, 0.74, qy + 0.44, 4.50, 0.76, body, font=FONT_BODY, size=9.4, color=INK_BODY, line_spacing=1.18)
        qy += 1.43

    add_picture_fit(
        s17,
        SCREENSHOTS / "02_2_aguas_arriba_aislar.png",
        5.56,
        1.24,
        4.26,
        2.92,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Trazado Aguas arriba desde nodo K (Aislar cuenca).",
        dark=False,
    )
    add_card(s17, 5.56, 4.32, 4.26, 2.50, fill=DARK_BG, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.06)
    add_textbox(s17, 5.76, 4.46, 3.86, 0.24, "LECTURA EN NODO CONFLUENTE 30", font=FONT_MONO, size=8.5, color=SLATE_BRIGHT, bold=True)
    add_textbox(
        s17,
        5.76,
        4.78,
        3.86,
        1.88,
        "La barra apilada monocromática desglosa el aporte efectivo recibido desde las cabeceras:\n\n• F9: 36.6%  ·  F6: 24.0%  ·  F19: 12.4%\n• F18: 11.4%  ·  F20: 9.2%  ·  F17: 6.3%\n\nPermite auditar qué fuente origina la sobrecarga aguas abajo.",
        font=FONT_BODY,
        size=9.5,
        color=IVORY_SOFT,
        line_spacing=1.18,
    )
    add_picture_fit(
        s17,
        SCREENSHOTS / "02_4_composicion_fuentes.png",
        10.00,
        1.24,
        2.78,
        5.58,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Inspector · Composición por fuente.",
        dark=False,
    )

    # -------------------------------------------------------------------------
    # SLIDE 18 · FORD-FULKERSON Y CORTE MÍNIMO (Dark spotlight)
    # -------------------------------------------------------------------------
    s18 = prs.slides.add_slide(blank)
    add_chrome(
        s18,
        "18 · FLUJO MÁXIMO Y CORTE MÍNIMO",
        18,
        "Teorema Max-Flow Min-Cut en src/algorithms/max_flow.py (Edmonds-Karp)",
        dark=True,
    )
    add_slide_title(s18, "Flujo Máximo (Ford-Fulkerson) y Corte Mínimo", dark=True)

    add_card(s18, 0.55, 1.24, 4.88, 1.48, fill=DARK_CARD, border=DARK_BORDER, accent_top=UTIL_RED, accent_thickness=0.06)
    add_textbox(s18, 0.76, 1.38, 4.50, 0.24, "FLUJO MÁXIMO GLOBAL DEL SISTEMA (EDMONDS-KARP)", font=FONT_MONO, size=8.3, color=SLATE_BRIGHT, bold=True)
    add_textbox(s18, 0.76, 1.66, 2.95, 0.56, "F_{max} = 0.35915 m³/s", font=FONT_DISPLAY, size=21.5, color=IVORY)
    add_pill(s18, 3.82, 1.76, 1.42, 0.34, "359.15 L/s", fill=DARK_BG, text_color=SLATE_BRIGHT, border=DARK_BORDER, size=9.0)
    add_textbox(s18, 0.76, 2.28, 4.50, 0.34, "Súper-fuente → 8 fuentes · Súper-sumidero 31 · Queue propia", font=FONT_BODY, size=9.0, color=SILVER)

    add_card(s18, 0.55, 2.88, 4.88, 1.80, fill=DARK_CARD, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.06)
    add_textbox(s18, 0.76, 3.00, 4.50, 0.28, "Corte Mínimo (Cuello de Botella Estructural)", font=FONT_BODY_SEMI, size=11.5, color=IVORY)
    add_textbox(
        s18,
        0.76,
        3.36,
        4.50,
        0.52,
        "P28 (0.18829) + P3 (0.08743) + P43 (0.02965) + P53 (0.05377)",
        font=FONT_MONO,
        size=8.6,
        color=SLATE_BRIGHT,
        bold=True,
    )
    add_textbox(
        s18,
        0.76,
        3.86,
        4.50,
        0.72,
        "Suma exacta = 0.35915 m³/s (Max-Flow Min-Cut). Desde Recorridos se resalta el corte en 2D y 3D.",
        font=FONT_BODY,
        size=9.5,
        color=IVORY_SOFT,
        line_spacing=1.18,
    )

    add_card(s18, 0.55, 4.84, 4.88, 1.98, fill=DARK_CARD, border=DARK_BORDER, accent_left=UTIL_ORANGE, accent_thickness=0.06)
    add_textbox(s18, 0.76, 4.96, 4.50, 0.28, "Admisión Local (120%) y Modos Calibrados", font=FONT_BODY_SEMI, size=11.5, color=IVORY)
    add_rich_paragraphs(
        s18,
        0.76,
        5.30,
        4.50,
        1.42,
        [
            {"runs": [("• Tope físico 120%: ", FONT_BODY_SEMI, 9.4, IVORY, True), ("admisión máxima de 0.59427 m³/s; el exceso rebosa en rejilla.", FONT_BODY, 9.4, IVORY_SOFT, False)], "space_after": 5},
            {"runs": [("• Perfil 'Calibrar a F_{max}': ", FONT_BODY_SEMI, 9.4, SLATE_BRIGHT, True), ("ajusta ingreso pluvial (~1.48%) para igualar F_{max}.", FONT_BODY, 9.4, IVORY_SOFT, False)], "space_after": 5},
            {"runs": [("• Extra % F_{max}: ", FONT_BODY_SEMI, 9.4, SLATE_BRIGHT, True), ("evalúa 0–200% de F_{max} (doble clic simula).", FONT_BODY, 9.4, IVORY_SOFT, False)]},
        ],
    )

    add_picture_fit(
        s18,
        FIGURES / "fig4_estimacion_ford_fulkerson.png",
        5.62,
        1.24,
        4.10,
        3.56,
        border_color=DARK_BORDER,
        bg_fill=WHITE,
        pad=0.06,
        caption="Curva de saturación por % de F_{max} (meseta 120%).",
        dark=False,
    )
    add_card(s18, 5.62, 4.94, 4.10, 1.88, fill=DARK_CARD_ALT, border=DARK_BORDER, accent_left=UTIL_RED, accent_thickness=0.06)
    add_textbox(s18, 5.80, 5.06, 3.74, 0.24, "LECTURA CLAVE DE LA CURVA", font=FONT_MONO, size=8.4, color=SLATE_BRIGHT, bold=True)
    add_textbox(
        s18,
        5.80,
        5.34,
        3.74,
        1.36,
        "• A 100% F_{max} (0.359 m³/s), la red global está en límite crítico sin desborde masivo.\n• Al superar 120% F_{max}, la línea roja alcanza la meseta física y todo aporte adicional se convierte en rebose.",
        font=FONT_BODY,
        size=9.3,
        color=IVORY_SOFT,
        line_spacing=1.18,
    )
    add_picture_fit(
        s18,
        SCREENSHOTS / "02_6_ford_fulkerson_estimacion.png",
        9.90,
        1.24,
        2.88,
        5.58,
        border_color=DARK_BORDER,
        bg_fill=DARK_CARD,
        pad=0.06,
        caption="Pestaña Flujo Máx. (FF).",
        dark=True,
    )

    # -------------------------------------------------------------------------
    # SLIDE 19 · HIDROLOGÍA Y DISTRIBUCIÓN DE AGUA (Light + captura controles)
    # -------------------------------------------------------------------------
    s19 = prs.slides.add_slide(blank)
    add_chrome(
        s19,
        "19 · HIDROLOGÍA Y DISTRIBUCIÓN DE AGUA",
        19,
        "Método Racional, modos de reparto en fuentes (Capacidad vs. 1/8 = 48.5 ha) y bifurcaciones",
        dark=False,
    )
    add_slide_title(s19, "Hidrología (Método Racional) y Distribución de Agua", dark=False)

    # Flujo de 4 pasos (ancho 9.20 in a la izquierda)
    steps_s19 = [
        ("1. LLUVIA", "Q = 0.00278·C·I(t)·A", "C=0.75, A=388 ha"),
        ("2. FUENTES", "Capacidad | 1/8", "f_{ing}=100% + Q_{san}"),
        ("3. NODOS", "Proporc. | Equit.", "Según Q_{max,ef}"),
        ("4. TRÁNSITO", "Δt ≤ 10s + PQ", "t_{i} = L_{i} / V_{i}"),
    ]
    sw19 = 2.12
    for idx, (st_t, st_m, st_s) in enumerate(steps_s19):
        sx = 0.55 + idx * (sw19 + 0.24)
        add_card(s19, sx, 1.24, sw19, 1.28, fill=DARK_BG if idx == 0 else WHITE, border=DARK_BORDER if idx == 0 else BORDER_LIGHT, accent_top=SLATE_BRIGHT if idx == 0 else SLATE, accent_thickness=0.05)
        add_textbox(s19, sx + 0.12, 1.34, sw19 - 0.24, 0.22, st_t, font=FONT_MONO, size=8.0, color=SLATE_BRIGHT if idx == 0 else SLATE_DARK, bold=True)
        add_textbox(s19, sx + 0.12, 1.60, sw19 - 0.24, 0.34, st_m, font=FONT_BODY_SEMI, size=9.8, color=IVORY if idx == 0 else INK_DARK)
        add_textbox(s19, sx + 0.12, 1.98, sw19 - 0.24, 0.40, st_s, font=FONT_BODY, size=8.6, color=SILVER if idx == 0 else INK_MUTED)
        if idx < 3:
            add_textbox(s19, sx + sw19 + 0.01, 1.66, 0.22, 0.34, "→", font=FONT_DISPLAY, size=14, color=SLATE_DARK, align=PP_ALIGN.CENTER)

    # 2 tarjetas comparativas debajo (ancho 9.20 in)
    add_card(s19, 0.55, 2.70, 4.52, 4.12, fill=WHITE, border=BORDER_LIGHT, accent_left=SLATE, accent_thickness=0.06)
    add_textbox(s19, 0.74, 2.84, 4.18, 0.32, "Reparto entre 8 Fuentes", font=FONT_BODY_SEMI, size=12, color=INK_DARK)
    add_rich_paragraphs(
        s19,
        0.74,
        3.24,
        4.18,
        3.44,
        [
            {"runs": [("• 'Por capacidad' (defecto):", FONT_BODY_SEMI, 10, SLATE_DARK, True)], "space_after": 2},
            {"runs": [("Pondera por w_{s} = Σ Q_{max,sal(s)} / Σ Q_{max,fuentes}. Respeta la capacidad real de cabeceras (8\" = 0.02965 vs. 0.18565 m³/s en nodo 9).", FONT_BODY, 9.6, INK_BODY, False)], "space_after": 12},
            {"runs": [("• 'Uniforme (1/8)' · ~48.5 ha:", FONT_BODY_SEMI, 10, SLATE_DARK, True)], "space_after": 2},
            {"runs": [("Asigna w_{s} = 1/8 (12.5%) a cada fuente. Con 388.0 ha totales, equivale exactamente a dividir la cuenca en 388 / 8 = 48.5 ha por nodo fuente.", FONT_BODY, 9.6, INK_BODY, False)]},
        ],
    )

    add_card(s19, 5.24, 2.70, 4.51, 4.12, fill=WHITE, border=BORDER_LIGHT, accent_left=GRAPHITE, accent_thickness=0.06)
    add_textbox(s19, 5.43, 2.84, 4.16, 0.32, "Bifurcaciones y Parámetros", font=FONT_BODY_SEMI, size=12, color=INK_DARK)
    add_rich_paragraphs(
        s19,
        5.43,
        3.24,
        4.16,
        3.44,
        [
            {"runs": [("• Bifurcaciones (split_rule): ", FONT_BODY_SEMI, 9.8, INK_DARK, True), ("en nodos como 6 (P4, P5) o 9 (P12, P13) reparte 'Proporcional' a Q_{max,ef} (defecto) o 'Equitativa' (1/k).", FONT_BODY, 9.6, INK_BODY, False)], "space_after": 9},
            {"runs": [("• Horizonte y tormenta: ", FONT_BODY_SEMI, 9.8, INK_DARK, True), ("90 min totales (60 min lluvia + 30 min drenaje post-tormenta), paso Δt = 1.0 min.", FONT_BODY, 9.6, INK_BODY, False)], "space_after": 9},
            {"runs": [("• Perfiles e ingreso: ", FONT_BODY_SEMI, 9.8, INK_DARK, True), ("f_{ing} = 100% y Q_{san} = 0.0 m³/s (Lluvia real (100%)), o botón 'Calibrar a F_{max}' (~1.48%).", FONT_BODY, 9.6, INK_BODY, False)], "space_after": 9},
            {"runs": [("• Tope físico: ", FONT_BODY_SEMI, 9.8, INK_DARK, True), ("120% configurable.", FONT_BODY, 9.6, INK_BODY, False)]},
        ],
    )

    add_picture_fit(
        s19,
        SCREENSHOTS / "01_4_reglas_gui.png",
        9.96,
        1.24,
        2.82,
        5.58,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Panel de parámetros y perfiles.",
        dark=False,
    )

    # -------------------------------------------------------------------------
    # SLIDE 20 · TRÁNSITO TEMPORAL REALISTA Y SUB-PASOS CONTINUOS (Light)
    # -------------------------------------------------------------------------
    s20 = prs.slides.add_slide(blank)
    add_chrome(
        s20,
        "20 · TRÁNSITO TEMPORAL E INVARIANCIA Δt",
        20,
        "Cola global de llegadas PriorityQueue en src/simulation/engine.py",
        dark=False,
    )
    add_slide_title(s20, "Tránsito Temporal Realista y Sub-pasos Continuos", dark=False)

    add_card(s20, 0.55, 1.24, 6.22, 2.74, fill=WHITE, border=BORDER_LIGHT, accent_left=SLATE, accent_thickness=0.06)
    add_textbox(s20, 0.76, 1.38, 5.80, 0.28, "Velocidad Manning y Agenda PriorityQueue", font=FONT_BODY_SEMI, size=12.2, color=INK_DARK)
    add_rich_paragraphs(
        s20,
        0.76,
        1.74,
        5.80,
        2.10,
        [
            {"runs": [("1. Velocidad a tubo lleno: ", FONT_BODY_SEMI, 10, SLATE_DARK, True), ("V_{i} = Q_{max,i} / (π·D_{i}^{2}/4) ∈ [0.914, 1.684] m/s.", FONT_BODY, 10, INK_BODY, False)], "space_after": 7},
            {"runs": [("2. Tiempo de tránsito real: ", FONT_BODY_SEMI, 10, SLATE_DARK, True), ("t_{i} = L_{i} / V_{i} ∈ [0.81, 18.05] min.", FONT_BODY, 10, INK_BODY, False)], "space_after": 7},
            {"runs": [("3. Sin teletransporte: ", FONT_BODY_SEMI, 10, SLATE_DARK, True), ("todo volumen enviado se agenda como _TransitEvent en PriorityQueue con clave arrival_time_s = t_{sub} + t_{i}. En cada sub-paso (en orden topológico) solo llegan paquetes vencidos.", FONT_BODY, 9.8, INK_BODY, False)]},
        ],
    )

    add_card(s20, 0.55, 4.14, 6.22, 2.68, fill=DARK_BG, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.06)
    add_textbox(s20, 0.76, 4.28, 5.80, 0.24, "SUB-PASOS CONTINUOS E INVARIANCIA ANTE Δt", font=FONT_MONO, size=8.8, color=SLATE_BRIGHT, bold=True)
    add_textbox(
        s20,
        0.76,
        4.60,
        5.80,
        0.38,
        "Δt_{sim} ≤ min( Δt_{usuario} , 10.0 s , 0.25 · t_{min} )",
        font=FONT_MONO,
        size=11.5,
        color=IVORY,
        bold=True,
    )
    add_rich_paragraphs(
        s20,
        0.76,
        5.06,
        5.80,
        1.64,
        [
            {"runs": [("• Efecto físico en t = 1.0 min: ", FONT_BODY_SEMI, 9.8, IVORY, True), ("la descarga en PTAR 31 es 0.0 m³/s porque el agua aún viaja por los colectores.", FONT_BODY, 9.8, IVORY_SOFT, False)], "space_after": 6},
            {"runs": [("• Invariancia verificada: ", FONT_BODY_SEMI, 9.8, IVORY, True), ("cambiar el paso de reporte (0.5, 1.0 o 2.0 min) mantiene invariante el volumen acumulado en PTAR 31.", FONT_BODY, 9.8, SILVER, False)]},
        ],
    )

    add_picture_fit(
        s20,
        SCREENSHOTS / "01_1_subpasos_transit.png",
        6.98,
        1.24,
        5.80,
        5.58,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.07,
        caption="Telemetría de sub-pasos en Escenario 3 (t = 35.0 min) con volumen en tránsito y balance OK.",
        dark=False,
    )

    # -------------------------------------------------------------------------
    # SLIDE 21 · ESCALA 5 COLORES, POZOS FINITOS Y BALANCE DE MASA (Light)
    # -------------------------------------------------------------------------
    s21 = prs.slides.add_slide(blank)
    add_chrome(
        s21,
        "21 · UTILIZACIÓN, POZOS FINITOS Y CONSERVACIÓN DE MASA",
        21,
        "Escala oficial de 5 bandas (RF07), retención de 4.0 m³ y auditoría ~10⁻⁹ m³",
        dark=False,
    )
    add_slide_title(s21, "Escala Oficial (5 Colores), Pozos Finitos y Balance de Masa", dark=False)

    add_card(s21, 0.55, 1.24, 8.85, 2.74, fill=WHITE, border=BORDER_LIGHT)
    add_textbox(s21, 0.76, 1.36, 8.40, 0.28, "Escala Oficial de Utilización (classify_utilization · RF07)", font=FONT_BODY_SEMI, size=12, color=INK_DARK)
    scale_rows = [
        ("0–25 %", UTIL_GREEN, "Baja utilización", "is_critical=False"),
        (">25–50 %", UTIL_YELLOW, "Utilización moderada", "is_critical=False"),
        (">50–75 %", UTIL_ORANGE, "Utilización alta", "is_critical=False"),
        (">75–100 %", UTIL_RED, "Cercana a capacidad máxima", "is_critical=True"),
        (">100 %", UTIL_DEEP_RED, "Capacidad excedida (tope 120%)", "is_overloaded=True"),
    ]
    sy = 1.72
    for rng_txt, col_rgb, lbl_txt, flg_txt in scale_rows:
        add_rect(s21, 0.76, sy + 0.02, 0.24, 0.22, fill=col_rgb)
        add_textbox(s21, 1.12, sy - 0.01, 1.25, 0.26, rng_txt, font=FONT_MONO, size=8.8, color=INK_DARK, bold=True)
        add_textbox(s21, 2.48, sy - 0.01, 3.80, 0.26, lbl_txt, font=FONT_BODY, size=9.4, color=INK_BODY)
        add_textbox(s21, 6.42, sy - 0.01, 2.65, 0.26, flg_txt, font=FONT_MONO, size=8.4, color=SLATE_DARK)
        sy += 0.31
    add_textbox(
        s21,
        0.76,
        3.36,
        8.40,
        0.48,
        "Distinción conceptual (Guía Sec. 5.5): O_{i}(t) = (Q_{i}(t) / Q_{max,i}) · 100% mide utilización de capacidad de transporte, no porcentaje de llenado físico geométrico.",
        font=FONT_BODY,
        size=9.0,
        color=SLATE_DARK,
        italic=True,
    )

    add_card(s21, 0.55, 4.14, 8.85, 2.68, fill=WHITE, border=BORDER_LIGHT, accent_left=GRAPHITE, accent_thickness=0.06)
    add_textbox(s21, 0.76, 4.26, 8.40, 0.28, "Pozos Finitos (4.0 m³), Rebose Superficial y Conservación Exacta", font=FONT_BODY_SEMI, size=12, color=INK_DARK)
    add_textbox(
        s21,
        0.76,
        4.60,
        8.40,
        0.78,
        "Ninguna tubería conduce más de Q_{max,ef}. El exceso retenido llena cada pozo hasta 4.0 m³ y cualquier volumen adicional pasa a rebose superficial (surface_flooding_m3) sin crearse ni perderse agua.",
        font=FONT_BODY,
        size=9.8,
        color=INK_BODY,
        line_spacing=1.18,
    )
    add_card(s21, 0.76, 5.46, 8.42, 1.18, fill=DARK_BG, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.06)
    add_textbox(s21, 0.96, 5.56, 8.00, 0.22, "ECUACIÓN DE AUDITORÍA EN CADA INSTANTÁNEA", font=FONT_MONO, size=8.2, color=SLATE_BRIGHT, bold=True)
    add_textbox(s21, 0.96, 5.84, 8.00, 0.34, "Error(t) = | V_{inyectado} − (V_{PTAR} + V_{pozos} + V_{tránsito} + V_{rebose}) | ≈ 10^{-9} m^{3}", font=FONT_MONO, size=10.2, color=IVORY, bold=True)
    add_textbox(s21, 0.96, 6.24, 8.00, 0.26, "La recesión visual de charcos (active_surface_ponding_m3) usa una variable aparte para no alterar surface_flooding_m3.", font=FONT_BODY, size=8.8, color=SILVER)

    add_picture_fit(
        s21,
        SCREENSHOTS / "01_2_almacenamiento_rebose.png",
        9.62,
        1.24,
        3.16,
        5.58,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Inspector · Pozo 4.0 m³ y rebose.",
        dark=False,
    )

    # -------------------------------------------------------------------------
    # SLIDE 22 · TRAZA MATEMÁTICA VERIFICADA (Dark spotlight)
    # -------------------------------------------------------------------------
    s22 = prs.slides.add_slide(blank)
    add_chrome(
        s22,
        "22 · TRAZA MATEMÁTICA PASO A PASO",
        22,
        "Verificación numérica directa en Escenario 3 (30 mm/h) · t = 30.0 min (DOCUMENTACION.md Sec. 5)",
        dark=True,
    )
    add_slide_title(s22, "Traza Matemática Verificada: Nodo 20 → P39 (Esc. 3, t = 30 min)", dark=True)

    # Izquierda: 5 pasos del Nodo 20 -> P39
    add_card(s22, 0.55, 1.24, 6.18, 5.58, fill=DARK_CARD, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.07)
    add_textbox(s22, 0.78, 1.38, 5.75, 0.26, "NODO 20 (FUENTE) → P39 (20 → B, D=8\", L=222.21 m, Qmax=0.02965 m³/s)", font=FONT_MONO, size=8.3, color=SLATE_BRIGHT, bold=True)

    traza_steps = [
        ("1. Demanda Racional de la cuenca",
         "Q_{rac} = 0.00278 · 0.75 · 30.0 · 388.0 = 24.2694 m^{3}/s"),
        ("2. Ponderación al Nodo 20 (Por capacidad)",
         "w_{20} = 0.029654 / 0.495223 = 5.9881%  →  Q_{req,20} = 1.45327 m^{3}/s"),
        ("3. Admisión local acotada al tope 120%",
         "Admitido = 1.20 × 0.029654 = 0.035585 m^{3}/s (rejilla rebosa 1.41769 m^{3}/s)"),
        ("4. Salida y utilización en P39",
         "Conduce 0.029654 m^{3}/s · Dem. 344.81% (3.45×) → acotada a 120.00% · Tránsito 7.41 m^{3}"),
        ("5. Rebose acumulado y charco activo en t = 30 min",
         "V_{rebose,20} = 2,615.89 − 53.38 − 4.00 = 2,558.51 m^{3} · Charco activo = 1,280.99 m^{3}"),
    ]
    ty = 1.76
    for st_h, st_eq in traza_steps:
        add_textbox(s22, 0.78, ty, 5.75, 0.26, st_h, font=FONT_BODY_SEMI, size=10.2, color=IVORY)
        add_textbox(s22, 0.78, ty + 0.28, 5.75, 0.46, st_eq, font=FONT_MONO, size=8.7, color=IVORY_SOFT, line_spacing=1.18)
        if ty < 5.4:
            add_rect(s22, 0.78, ty + 0.84, 5.72, 0.01, fill=DARK_BORDER)
        ty += 0.98

    # Derecha: Tabla global del escenario en t=30
    add_textbox(s22, 6.96, 1.24, 5.82, 0.26, "RESUMEN GLOBAL VERIFICADO · ESCENARIO 3 (t = 30.0 min)", font=FONT_MONO, size=8.5, color=SLATE_BRIGHT, bold=True)
    add_table_styled(
        s22,
        6.96,
        1.56,
        5.82,
        3.92,
        headers=("MÉTRICA", "VALOR EN t = 30", "SIGNIFICADO"),
        rows=[
            ("Flujo máx. (FF)", "0.3591 m³/s", "Corte mínimo: P28, P3, P43, P53"),
            ("Uso sistema (FF)", "120.0 %", "Demanda sin tope: 6,757.5 %"),
            ("Admitido / Rejilla", "0.5943 / 23.675 m³/s", "Tope 1.20×0.49522 y exceso"),
            ("Entrada acum.", "43,684.92 m³", "24.2694 m³/s × 1,800 s"),
            ("Descarga PTAR 31", "87.94 m³", "Caudal pico estable: 0.3078 m³/s"),
            ("Pozos / Tránsito", "44.79 / 704.36 m³", "Retención en 46 pozos + 59 tubos"),
            ("Rebose superf.", "42,847.83 m³", "Suma de reboses hasta t = 30 min"),
            ("Error balance", "5.675e-10 m³", "Máx. horizonte: 1.935e-09 m³"),
        ],
        col_widths=(1.75, 1.72, 2.35),
        dark=True,
        font_size=8.6,
        mono_cols=(1,),
        row_height_header=0.34,
    )

    add_card(s22, 6.96, 5.66, 5.82, 1.16, fill=DARK_CARD_ALT, border=DARK_BORDER, accent_left=UTIL_GREEN, accent_thickness=0.07)
    add_textbox(s22, 7.16, 5.78, 5.42, 0.22, "CIERRE EXACTO DE MASA (t = 30.0 min)", font=FONT_MONO, size=8.4, color=UTIL_GREEN, bold=True)
    add_textbox(
        s22,
        7.16,
        6.06,
        5.42,
        0.64,
        "87.94475 + 44.78547 + 704.36421 + 42,847.82557 = 43,684.92000 m³\nDiferencia numérica absoluta: 0.000000000568 m³ (OK).",
        font=FONT_MONO,
        size=8.8,
        color=IVORY,
        line_spacing=1.22,
    )

    # -------------------------------------------------------------------------
    # SLIDE 23 · CONTROL DEFENSIVO Y CASOS BORDE (Light — estilo ref Slide 25)
    # -------------------------------------------------------------------------
    s23 = prs.slides.add_slide(blank)
    add_chrome(
        s23,
        "23 · CONTROL DEFENSIVO Y CASOS BORDE",
        23,
        "Manejo robusto de errores de entrada, divisiones por cero, ciclos y concurrencia UI",
        dark=False,
    )
    add_slide_title(s23, "Control Defensivo, Validaciones y Casos Borde", dark=False)

    def_cols = [
        ("INGESTA Y TOPOLOGÍA DAG", [
            ("DataLoadError", "Rutas inválidas, hojas faltantes o parámetros negativos lanzan error descriptivo."),
            ("Filas vacías en CSV", "Ignoradas limpiamente sin romper la lectura de redes externas."),
            ("Callejones y diámetros", "Rechaza nodos sin salida al sumidero e incompatibilidades geométricas."),
            ("Detección de ciclos", "topological_sort (Kahn) aborta si existen lazos dirigidos en el grafo."),
            ("Redes externas sin coords", "Genera layout topológico propio sin heredar coordenadas de Bicentenario."),
        ]),
        ("MOTOR HIDRÁULICO Y CIERRE", [
            ("Tope físico ≥ 100%", "Valida config.max_physical_utilization_pct ≥ 100 y modo de admisión válido."),
            ("Obstrucción al 100%", "Fija Q_{max,ef} = 0 y is_closed = True sin lanzar ZeroDivisionError."),
            ("Sub-paso adaptativo", "Si existe tramo muy corto, recorta Δt_{sim} ≤ 0.25·t_{min} automáticamente."),
            ("Desacople de charcos", "active_surface_ponding_m3 decae visualmente sin alterar surface_flooding_m3."),
            ("Líneas base preservadas", "previous_result se mantiene inmutable al re-simular intervenciones."),
        ]),
        ("ALTIMETRÍA 3D Y GUI ASÍNCRONA", [
            ("Guardia % vs. m/m", "elevation.py detecta pendientes en porcentaje y las normaliza a m/m."),
            ("Inmune a ciclos / islas", "Bellman-Ford inverso multi-sumidero + IDW (k=3) para nodos aislados."),
            ("Visor 3D en cierre 100%", "Dibuja tapón físico rayado: 'BLOQUEADA 100% · REPRESADA' o 'SIN DEMANDA'."),
            ("Workers en hilo aparte", "Comparación E1–E5, Ford-Fulkerson y gráficas no congelan la ventana."),
            ("Atajos protegidos", "_is_typing_widget() bloquea Espacio/flechas mientras se escribe en inputs."),
        ]),
    ]
    cw23 = 3.92
    for idx, (hdr_t, bullets) in enumerate(def_cols):
        cx = 0.55 + idx * (cw23 + 0.235)
        add_card(s23, cx, 1.24, cw23, 4.74, fill=WHITE, border=BORDER_LIGHT)
        add_rect(s23, cx, 1.24, cw23, 0.44, fill=GRAPHITE)
        add_textbox(s23, cx + 0.14, 1.32, cw23 - 0.28, 0.28, hdr_t, font=FONT_MONO, size=8.6, color=IVORY, bold=True)
        by = 1.80
        for bcode, bdesc in bullets:
            add_textbox(s23, cx + 0.14, by, cw23 - 0.28, 0.22, bcode, font=FONT_MONO, size=8.6, color=SLATE_DARK, bold=True)
            add_textbox(s23, cx + 0.14, by + 0.21, cw23 - 0.28, 0.48, bdesc, font=FONT_BODY, size=8.8, color=INK_BODY, line_spacing=1.12)
            by += 0.80

    add_card(s23, 0.55, 6.14, 12.23, 0.72, fill=DARK_BG, border=DARK_BORDER, accent_left=UTIL_GREEN, accent_thickness=0.08)
    add_rich_paragraphs(
        s23,
        0.80,
        6.26,
        11.80,
        0.48,
        [{
            "runs": [
                ("SALVAGUARDAS VERIFICADAS: ", FONT_MONO, 9.0, UTIL_GREEN, True),
                ("Cada caso borde (cierre 100%, pendiente en %, filas vacías, redes externas y balance de masa) cuenta con pruebas unitarias automatizadas en tests/.", FONT_BODY, 10.0, IVORY_SOFT, False),
            ]
        }],
    )

    # -------------------------------------------------------------------------
    # SLIDE 24 · MINI-PORTADA SECCIÓN 05 (Dark)
    # -------------------------------------------------------------------------
    add_section_divider(
        prs,
        5,
        "RESULTADOS, VISTA 2D/3D Y EVIDENCIAS",
        "Resultados, Visualización\n2D/3D y Evidencias",
        "Comparativa E1–E5, modos cartográficos 2D, motor 3D nativo, intervenciones en vivo, reportes OMML y 57 pruebas.",
        [
            ("Slide 25 ·", "Comparación Escenarios E1–E5"),
            ("Slide 26 ·", "Cuellos de Botella y Persistencia"),
            ("Slide 27 ·", "Galería 2D: 3 Modos y Zoom"),
            ("Slide 28 ·", "Vista 3D (1/2): Motor y Cotas Z"),
            ("Slide 29 ·", "Vista 3D (2/2): Escena y Visor"),
            ("Slide 30 ·", "Intervenciones Antes vs. Después"),
            ("Slide 31 ·", "Gráficas Analíticas Matplotlib"),
            ("Slide 32 ·", "Tour Guiado y UI Responsiva"),
            ("Slide 33 ·", "Reportes CLI y DOCX OMML"),
            ("Slide 34 ·", "Suite de 57 Pruebas Unitarias"),
        ],
        24,
    )

    # -------------------------------------------------------------------------
    # SLIDE 25 · COMPARACIÓN ESCENARIOS E1-E5 (Light)
    # -------------------------------------------------------------------------
    s25 = prs.slides.add_slide(blank)
    add_chrome(
        s25,
        "25 · RESULTADOS COMPARATIVOS (E1–E5)",
        25,
        "Configuración oficial: f_{ing} = 100%, tope 120%, reparto por capacidad y horizonte 90 min",
        dark=False,
    )
    add_slide_title(s25, "Comparación de los 5 Escenarios Oficiales (E1–E5)", dark=False)

    add_table_styled(
        s25,
        0.55,
        1.22,
        12.23,
        2.26,
        headers=("ESCENARIO", "INTENSIDAD", "DEMANDA RACIONAL", "USO SIST. (F_{max})", "CRÍTICAS (>75%)", "SOBREC. (>100%)", "PICO PTAR 31", "REBOSE TOTAL"),
        rows=[
            ("E1 · Tiempo seco", "0 mm/h", "0.000 m³/s", "0.0 %", "0", "0", "0.0000 m³/s", "0.00 m³"),
            ("E2 · Lluvia ligera", "10 mm/h", "8.090 m³/s", "120.0 % (tope)", "20", "18", "0.3078 m³/s", "27,886.95 m³"),
            ("E3 · Lluvia moderada", "30 mm/h", "24.269 m³/s", "120.0 % (tope)", "20", "18", "0.3078 m³/s", "86,133.51 m³"),
            ("E4 · Lluvia fuerte", "60 mm/h", "48.539 m³/s", "120.0 % (tope)", "20", "18", "0.3078 m³/s", "173,503.35 m³"),
            ("E5 · Lluvia extrema", "100 mm/h", "80.898 m³/s", "120.0 % (tope)", "20", "18", "0.3078 m³/s", "289,996.47 m³"),
        ],
        col_widths=(2.18, 1.15, 1.65, 1.55, 1.35, 1.40, 1.45, 1.50),
        dark=False,
        font_size=8.8,
        mono_cols=(1, 2, 3, 4, 5, 6, 7),
        aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.RIGHT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT],
        row_height_header=0.36,
    )

    add_picture_fit(
        s25,
        FIGURES / "fig1_hidrograma_ptar.png",
        0.55,
        3.64,
        4.32,
        3.22,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Hidrograma de entrada, admisión y descarga PTAR 31.",
        dark=False,
    )
    add_picture_fit(
        s25,
        FIGURES / "fig3_comparacion_escenarios.png",
        5.04,
        3.64,
        4.32,
        3.22,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Comparativo de tuberías críticas y sobrecargadas.",
        dark=False,
    )
    add_card(s25, 9.54, 3.64, 3.24, 3.22, fill=DARK_BG, border=DARK_BORDER, accent_top=UTIL_RED, accent_thickness=0.06)
    add_textbox(s25, 9.74, 3.82, 2.84, 0.24, "CONCLUSIÓN FÍSICA", font=FONT_MONO, size=9.0, color=SLATE_BRIGHT, bold=True)
    add_textbox(
        s25,
        9.74,
        4.14,
        2.84,
        2.56,
        "Incluso una lluvia ligera (10 mm/h sobre 388 ha) genera 8.09 m³/s: más de 22× el F_{max} de la red sanitaria (0.35915 m³/s).\n\nEn E2–E5 las cabeceras saturan al 120%, la PTAR se estabiliza en 0.3078 m³/s y el exceso rebosa en superficie.",
        font=FONT_BODY,
        size=10.0,
        color=IVORY_SOFT,
        line_spacing=1.22,
    )

    # -------------------------------------------------------------------------
    # SLIDE 26 · CUELLOS DE BOTELLA Y PERSISTENCIA (Light)
    # -------------------------------------------------------------------------
    s26 = prs.slides.add_slide(blank)
    add_chrome(
        s26,
        "26 · CUELLOS DE BOTELLA Y RANKING PRIORITYQUEUE",
        26,
        "Ranking de criticidad en src/algorithms/analysis.py (rank_critical_pipes) y pestaña Críticas",
        dark=False,
    )
    add_slide_title(s26, "Cuellos de Botella y Persistencia de Sobrecarga", dark=False)

    add_card(s26, 0.55, 1.24, 4.35, 2.66, fill=WHITE, border=BORDER_LIGHT, accent_left=UTIL_RED, accent_thickness=0.07)
    add_textbox(s26, 0.76, 1.38, 3.98, 0.28, "Tuberías Críticas Recurrentes", font=FONT_BODY_SEMI, size=12, color=INK_DARK)
    add_rich_paragraphs(
        s26,
        0.76,
        1.74,
        3.98,
        2.02,
        [
            {"runs": [("• Cabeceras 8\"–10\": ", FONT_BODY_SEMI, 9.8, INK_DARK, True), ("P31, P39, P43, P4, P5", FONT_MONO, 9.5, UTIL_DEEP_RED, True), (" reciben la inyección directa con menor diámetro instalado.", FONT_BODY, 9.6, INK_BODY, False)], "space_after": 8},
            {"runs": [("• Colectores convergentes: ", FONT_BODY_SEMI, 9.8, INK_DARK, True), ("P25, P3, P23, P28", FONT_MONO, 9.5, UTIL_DEEP_RED, True), (" acumulan múltiples ramales hacia Punta Canoa (Nodo 31).", FONT_BODY, 9.6, INK_BODY, False)]},
        ],
    )

    add_card(s26, 0.55, 4.06, 4.35, 2.76, fill=WHITE, border=BORDER_LIGHT, accent_left=SLATE, accent_thickness=0.07)
    add_textbox(s26, 0.76, 4.18, 3.98, 0.28, "Ranking con PriorityQueue y Persistencia", font=FONT_BODY_SEMI, size=12, color=INK_DARK)
    add_rich_paragraphs(
        s26,
        0.76,
        4.54,
        3.98,
        2.16,
        [
            {"runs": [("• Desempate preciso: ", FONT_BODY_SEMI, 9.8, INK_DARK, True), ("rank_critical_pipes() ordena por (-utilization_pct, -demand_ratio_pct), distinguiendo 3.45× frente a 1.43× incluso cuando ambas marcan 120%.", FONT_BODY, 9.5, INK_BODY, False)], "space_after": 8},
            {"runs": [("• Persistencia temporal: ", FONT_BODY_SEMI, 9.8, INK_DARK, True), ("pipe_overloaded_minutes acumula Δt con U > 100% para separar fallas crónicas de picos breves.", FONT_BODY, 9.5, INK_BODY, False)]},
        ],
    )

    add_picture_fit(
        s26,
        FIGURES / "fig2_top5_utilizacion.png",
        5.08,
        1.24,
        4.60,
        3.62,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Top 5 de utilización temporal (P31, P39, P43, P25, P1).",
        dark=False,
    )
    add_card(s26, 5.08, 5.02, 4.60, 1.80, fill=DARK_BG, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.06)
    add_textbox(s26, 5.28, 5.14, 4.20, 0.24, "LECTURA TEMPORAL DE FALLA", font=FONT_MONO, size=8.4, color=SLATE_BRIGHT, bold=True)
    add_textbox(
        s26,
        5.28,
        5.42,
        4.20,
        1.28,
        "Las cabeceras (P31, P39, P43) alcanzan el tope 120% desde t = 1 min y se mantienen saturadas hasta t = 60 min; el colector P25 recibe la onda aguas abajo minutos después y prolonga su descarga en recesión.",
        font=FONT_BODY,
        size=9.4,
        color=IVORY_SOFT,
        line_spacing=1.18,
    )

    add_picture_fit(
        s26,
        SCREENSHOTS / "02_5_persistencia_sobrecarga.png",
        9.86,
        1.24,
        2.92,
        5.58,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Pestaña Críticas · Minutos en sobrecarga.",
        dark=False,
    )

    # -------------------------------------------------------------------------
    # SLIDE 27 · GALERÍA 2D: 3 MODOS Y ZOOM (Light — grid 2x2 estilo ref Slide 26)
    # -------------------------------------------------------------------------
    s27 = prs.slides.add_slide(blank)
    add_chrome(
        s27,
        "27 · GALERÍA CARTOGRÁFICA 2D",
        27,
        "Los 3 modos cartográficos sincronizan exactamente la vista 2D (NetworkCanvas) y la escena 3D",
        dark=False,
    )
    add_slide_title(s27, "Galería 2D: 3 Modos Cartográficos y Zoom de Rebose", dark=False)

    gallery_2d = [
        ("MODO 1 · INSTANTÁNEO O(t) (ESC. 5, t = 45 min)", SCREENSHOTS / "03_1a_modo_instantaneo.png"),
        ("MODO 2 · PICO MÁXIMO GLOBAL (ENVOLVENTE 0–90 min)", SCREENSHOTS / "03_1b_modo_pico.png"),
        ("MODO 3 · MINUTOS EN SOBRECARGA (> 100%)", SCREENSHOTS / "03_1c_modo_sobrecarga.png"),
        ("ZOOM (185%) · ANILLOS DE REBOSE Y ANTI-COLISIÓN", SCREENSHOTS / "03_2_canvas_zoom_rebose.png"),
    ]
    gw, gh = 5.96, 2.70
    for idx, (gtitle, gimg) in enumerate(gallery_2d):
        col = idx % 2
        row = idx // 2
        gx = 0.55 + col * (gw + 0.31)
        gy = 1.24 + row * (gh + 0.20)
        add_card(s27, gx, gy, gw, gh, fill=WHITE, border=BORDER_LIGHT)
        add_rect(s27, gx, gy, gw, 0.32, fill=GRAPHITE)
        add_textbox(s27, gx + 0.12, gy + 0.04, gw - 0.24, 0.24, gtitle, font=FONT_MONO, size=8.4, color=IVORY, bold=True)
        add_picture_fit(s27, gimg, gx + 0.04, gy + 0.34, gw - 0.08, gh - 0.38, pad=0.04, dark=False)

    # -------------------------------------------------------------------------
    # SLIDE 28 · VISTA 3D (1/2): ARQUITECTURA Y COTAS Z (Dark spotlight)
    # -------------------------------------------------------------------------
    s28 = prs.slides.add_slide(blank)
    add_chrome(
        s28,
        "28 · MÓDULO 3D NATIVO (1/2) · ARQUITECTURA Y TOPOGRAFÍA",
        28,
        "Elemento sobresaliente · src/gui/view3d/ (elevation.py, projection.py, basin_3d_widget.py)",
        dark=True,
    )
    add_slide_title(s28, "Visualización Hidráulica 3D Nativa (1/2): Motor y Cotas Z", dark=True)

    add_card(s28, 0.55, 1.24, 5.05, 1.98, fill=DARK_CARD, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.06)
    add_textbox(s28, 0.78, 1.36, 4.65, 0.28, "¿Por qué QPainter 3D puro (sin OpenGL / PyVista)?", font=FONT_BODY_SEMI, size=11.8, color=IVORY)
    add_rich_paragraphs(
        s28,
        0.78,
        1.72,
        4.65,
        1.40,
        [
            {"runs": [("• Cero dependencias externas: ", FONT_BODY_SEMI, 9.8, SLATE_BRIGHT, True), ("sin PyOpenGL ni drivers GPU; corre igual en aula y en pruebas offscreen.", FONT_BODY, 9.8, IVORY_SOFT, False)], "space_after": 6},
            {"runs": [("• ~1–2 ms por frame: ", FONT_BODY_SEMI, 9.8, SLATE_BRIGHT, True), ("proyección y Z-sorting (algoritmo del pintor) sobre ~250 primitivas.", FONT_BODY, 9.8, IVORY_SOFT, False)]},
        ],
    )

    add_card(s28, 0.55, 3.38, 5.05, 3.46, fill=DARK_CARD, border=DARK_BORDER, accent_left=UTIL_ORANGE, accent_thickness=0.06)
    add_textbox(s28, 0.78, 3.50, 4.65, 0.28, "Inferencia de Cotas Z (elevation.py)", font=FONT_BODY_SEMI, size=11.8, color=IVORY)
    add_rich_paragraphs(
        s28,
        0.78,
        3.86,
        4.65,
        2.86,
        [
            {"runs": [("1. Guardia de unidades: ", FONT_BODY_SEMI, 9.8, IVORY, True), ("normaliza automáticamente pendiente en m/m (0.01) o porcentaje (1.0%).", FONT_BODY, 9.6, IVORY_SOFT, False)], "space_after": 6},
            {"runs": [("2. Bellman-Ford inverso multi-sumidero: ", FONT_BODY_SEMI, 9.8, IVORY, True), ("fija z = 0 en PTAR 31 y relaja aguas arriba z[u] = max(z[u], z[v] + S·L).", FONT_BODY, 9.6, IVORY_SOFT, False)], "space_after": 6},
            {"runs": [("3. IDW (k = 3): ", FONT_BODY_SEMI, 9.8, IVORY, True), ("asigna elevación coherente a componentes desconectados.", FONT_BODY, 9.6, IVORY_SOFT, False)], "space_after": 6},
            {"runs": [("4. Malla 10×10 + Hillshading: ", FONT_BODY_SEMI, 9.8, IVORY, True), ("sombreado Lambertiano rotulado honestamente como 'Rasante hidráulica de referencia'.", FONT_BODY, 9.6, SILVER, False)]},
        ],
    )

    add_picture_fit(
        s28,
        SCREENSHOTS / "03_6a_vista_3d_cuenca.png",
        5.82,
        1.24,
        6.96,
        5.60,
        border_color=DARK_BORDER,
        bg_fill=DARK_CARD,
        pad=0.08,
        caption="Basin3DWidget: terreno hillshading, fustes 3D, tanque PTAR 31, línea HGL, partículas y charcos.",
        dark=True,
    )

    # -------------------------------------------------------------------------
    # SLIDE 29 · VISTA 3D (2/2): ESCENA INTERACTIVA Y VISOR TRAMO (Dark spotlight)
    # -------------------------------------------------------------------------
    s29 = prs.slides.add_slide(blank)
    add_chrome(
        s29,
        "29 · MÓDULO 3D NATIVO (2/2) · HIDRÁULICA E INTERACCIÓN",
        29,
        "Conmutación instantánea 2D | 3D en barra central y corte longitudinal en InspectorPanel",
        dark=True,
    )
    add_slide_title(s29, "Visualización Hidráulica 3D Nativa (2/2): Escena y Visor de Tramo", dark=True)

    features_3d = [
        ("Cámara Orbital + HUD", "OrbitCamera (yaw/pitch), paneo, zoom, opacidad Suelo (0/45/100%) y Escala Z (1x/3x/5x)."),
        ("Hidráulica Subterránea 3D", "Cápsulas enterradas por D_{ef}, fustes de pozos, tanque cilíndrico PTAR 31 y línea HGL azul."),
        ("Partículas y Recesión", "Partículas 3D con velocidad Manning + charcos transitorios con decaimiento post-tormenta (τ = 18 min)."),
        ("Algoritmos y Picking en 3D", "Proyección directa de BFS/DFS y Corte Mínimo (CORTE) con selección bidireccional 2D/3D/tablas."),
        ("Visor 3D de Tramo (Inspector)", "Corte longitudinal rotable con lámina de agua, obstrucción y tapón físico al 100% sin div/0."),
    ]
    fy = 1.24
    for ft, fd in features_3d:
        add_card(s29, 0.55, fy, 4.65, 1.00, fill=DARK_CARD, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.06)
        add_textbox(s29, 0.76, fy + 0.10, 4.30, 0.26, ft, font=FONT_BODY_SEMI, size=11, color=IVORY)
        add_textbox(s29, 0.76, fy + 0.38, 4.30, 0.56, fd, font=FONT_BODY, size=9.2, color=SILVER, line_spacing=1.14)
        fy += 1.13

    add_picture_fit(
        s29,
        SCREENSHOTS / "03_6b_vista_3d_algoritmos.png",
        5.42,
        1.24,
        4.42,
        5.58,
        border_color=DARK_BORDER,
        bg_fill=DARK_CARD,
        pad=0.07,
        caption="Corte Mínimo (P28, P3, P43, P53) resaltado en 3D.",
        dark=True,
    )
    add_picture_fit(
        s29,
        SCREENSHOTS / "03_6c_visor_3d_tramo.png",
        10.02,
        1.24,
        2.76,
        5.58,
        border_color=DARK_BORDER,
        bg_fill=DARK_CARD,
        pad=0.07,
        caption="Visor 3D P29 (100% · REPRESADA).",
        dark=True,
    )

    # -------------------------------------------------------------------------
    # SLIDE 30 · INTERVENCIONES EN VIVO Y DESCONEXIÓN (Light — layout optimizado)
    # -------------------------------------------------------------------------
    s30 = prs.slides.add_slide(blank)
    add_chrome(
        s30,
        "30 · INTERVENCIONES EN VIVO Y DESCONEXIÓN",
        30,
        "PipeIntervention en src/simulation/models.py conserva intacto el grafo base",
        dark=False,
    )
    add_slide_title(s30, "Intervenciones en Vivo (Antes vs. Después) y Desconexión", dark=False)

    add_card(s30, 0.55, 1.24, 4.35, 5.58, fill=WHITE, border=BORDER_LIGHT, accent_left=SLATE, accent_thickness=0.07)
    add_textbox(s30, 0.76, 1.40, 3.95, 0.32, "PipeIntervention (Sin Mutar el Grafo)", font=FONT_BODY_SEMI, size=12.2, color=INK_DARK)
    add_rich_paragraphs(
        s30,
        0.76,
        1.82,
        3.95,
        4.80,
        [
            {"runs": [("1. Obstrucción (0–100%)", FONT_BODY_SEMI, 10.5, SLATE_DARK, True)], "space_after": 2},
            {"runs": [("Reduce proporcionalmente capacidad y velocidad manteniendo la topología base intacta.", FONT_BODY, 9.6, INK_BODY, False)], "space_after": 12},
            {"runs": [("2. Cambio de Diámetro (6\"–48\")", FONT_BODY_SEMI, 10.5, SLATE_DARK, True)], "space_after": 2},
            {"runs": [("Escala la hidráulica con leyes físicas de Manning: Q ∝ D^{8/3} y V ∝ D^{2/3}.", FONT_BODY, 9.6, INK_BODY, False)], "space_after": 12},
            {"runs": [("3. Cierre Total (100%) y Aislamiento", FONT_BODY_SEMI, 10.5, UTIL_DEEP_RED, True)], "space_after": 2},
            {"runs": [("Fija Q_{max,ef} = 0 sin división entre cero; el agua se represa aguas arriba y find_isolated_from_sinks() marca nodos desconectados.", FONT_BODY, 9.6, INK_BODY, False)], "space_after": 12},
            {"runs": [("4. Comparativa Antes vs. Después", FONT_BODY_SEMI, 10.5, SLATE_DARK, True)], "space_after": 2},
            {"runs": [("Conserva previous_result para superponer en rojo el hidrograma previo sobre la nueva descarga en PTAR 31.", FONT_BODY, 9.6, INK_BODY, False)]},
        ],
    )

    add_picture_fit(
        s30,
        SCREENSHOTS / "01_3a_intervencion_mapa.png",
        5.08,
        1.24,
        4.60,
        2.72,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="P29 obstruida al 80% con marcador visual en mapa.",
        dark=False,
    )
    add_picture_fit(
        s30,
        SCREENSHOTS / "02_3_nodos_desconectados.png",
        5.08,
        4.10,
        4.60,
        2.72,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Cierre 100% en P29: subgrafo aislado de PTAR 31.",
        dark=False,
    )
    add_picture_fit(
        s30,
        SCREENSHOTS / "01_3b_antes_despues.png",
        9.86,
        1.24,
        2.92,
        5.58,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Hidrograma Antes vs. Después (PTAR 31).",
        dark=False,
    )

    # -------------------------------------------------------------------------
    # SLIDE 31 · GRÁFICAS ANALÍTICAS EMBEBIDAS (Light)
    # -------------------------------------------------------------------------
    s31 = prs.slides.add_slide(blank)
    add_chrome(
        s31,
        "31 · GRÁFICAS ANALÍTICAS EMBEBIDAS (MATPLOTLIB)",
        31,
        "TemporalChartsPanel y ComparisonChartsPanel en src/gui/panels/charts_panel.py",
        dark=False,
    )
    add_slide_title(s31, "Gráficas Embebidas: Doble Eje, Symlog y Perfil Longitudinal", dark=False)

    add_picture_fit(
        s31,
        SCREENSHOTS / "03_3a_hidrograma_twinx.png",
        0.55,
        1.24,
        3.20,
        5.58,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Hidrograma twinx() y escala symlog.",
        dark=False,
    )
    add_picture_fit(
        s31,
        SCREENSHOTS / "03_3b_perfil_longitudinal.png",
        3.92,
        1.24,
        3.20,
        5.58,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Perfil longitudinal Q vs Q_{max} → PTAR 31.",
        dark=False,
    )
    add_picture_fit(
        s31,
        SCREENSHOTS / "03_5a_comparacion_escenarios.png",
        7.30,
        1.24,
        5.48,
        3.32,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.06,
        caption="Pestaña Comparación: tabla completa y curvas de los 5 escenarios.",
        dark=False,
    )
    add_card(s31, 7.30, 4.72, 5.48, 2.10, fill=DARK_BG, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.06)
    add_textbox(s31, 7.52, 4.86, 5.05, 0.24, "ARQUITECTURA VISUAL EN MATPLOTLIB", font=FONT_MONO, size=8.5, color=SLATE_BRIGHT, bold=True)
    add_rich_paragraphs(
        s31,
        7.52,
        5.16,
        5.05,
        1.54,
        [
            {"runs": [("• Doble eje twinx(): ", FONT_BODY_SEMI, 9.6, IVORY, True), ("separa Entrada/Rebose (izq.) de Descarga PTAR 31 (der.) sin aplastar escalas.", FONT_BODY, 9.4, IVORY_SOFT, False)], "space_after": 5},
            {"runs": [("• Escala symlog adaptativa: ", FONT_BODY_SEMI, 9.6, IVORY, True), ("compute_symlog_ticks() muestra detalle en 0–120% y demandas altas.", FONT_BODY, 9.4, IVORY_SOFT, False)], "space_after": 5},
            {"runs": [("• Cursor temporal rápido: ", FONT_BODY_SEMI, 9.6, IVORY, True), ("actualiza línea vertical roja en cada paso sin redibujar toda la figura.", FONT_BODY, 9.4, SILVER, False)]},
        ],
    )

    # -------------------------------------------------------------------------
    # SLIDE 32 · TOUR GUIADO, DISEÑO RESPONSIVO Y ATAJOS (Light)
    # -------------------------------------------------------------------------
    s32 = prs.slides.add_slide(blank)
    add_chrome(
        s32,
        "32 · EXPERIENCIA DE USUARIO Y DISEÑO RESPONSIVO",
        32,
        "Break-points adaptativos en src/gui/app.py y narración de hallazgos en tour_overlay.py",
        dark=False,
    )
    add_slide_title(s32, "Tour Guiado, Diseño Responsivo y Atajos de Teclado", dark=False)

    ux_cards = [
        ("Tour Guiado · 4 Hallazgos / Esc.", SLATE,
         "Narrativa adaptada a cada escenario (E1–E5) con enfoque automático de cámara sobre tramos críticos y métricas reales."),
        ("3 Breakpoints Responsivos", GRAPHITE,
         "wide (≥1220 px), medium (940–1219 px) y compact (<940 px, exclusividad automática de paneles laterales)."),
        ("6 Atajos de Teclado Protegidos", SLATE_DARK,
         "Espacio (Play/Pausa), ←/→ (Paso ±1), Home (Inicio), Ctrl+F (Buscar), Esc (Limpiar). Desactivados al escribir."),
    ]
    uw = 3.92
    for idx, (ut, uacc, ud) in enumerate(ux_cards):
        ux = 0.55 + idx * (uw + 0.235)
        add_card(s32, ux, 1.24, uw, 1.48, fill=WHITE, border=BORDER_LIGHT, accent_top=uacc, accent_thickness=0.055)
        add_textbox(s32, ux + 0.16, 1.38, uw - 0.32, 0.28, ut, font=FONT_BODY_SEMI, size=11.5, color=INK_DARK)
        add_textbox(s32, ux + 0.16, 1.70, uw - 0.32, 0.92, ud, font=FONT_BODY, size=9.4, color=INK_BODY, line_spacing=1.16)

    add_picture_fit(
        s32,
        SCREENSHOTS / "03_4_recorrido_guiado.png",
        0.55,
        2.90,
        6.50,
        3.94,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.07,
        caption="Tour Guiado activo con tarjeta flotante de hallazgos y cámara enfocada.",
        dark=False,
    )
    add_picture_fit(
        s32,
        SCREENSHOTS / "03_5b_ui_compacta.png",
        7.25,
        2.90,
        5.53,
        3.94,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.07,
        caption="Interfaz adaptada en modo compacto (900×700) con panel exclusivo.",
        dark=False,
    )

    # -------------------------------------------------------------------------
    # SLIDE 33 · REPORTES AUTOMÁTICOS CLI Y DOCX OMML (Light)
    # -------------------------------------------------------------------------
    s33 = prs.slides.add_slide(blank)
    add_chrome(
        s33,
        "33 · REPORTES AUTOMÁTICOS (MARKDOWN, CSV Y WORD OMML)",
        33,
        "Generación 100% Python sin Pandoc en src/simulation/reporter.py, docx_exporter.py y omml_equations.py",
        dark=False,
    )
    add_slide_title(s33, "Reportes Automáticos CLI y Word (.docx con Ecuaciones OMML)", dark=False)

    rep_cards = [
        ("Motor DOCX a 2 Columnas (Sin Pandoc)", SLATE,
         "Construcción nativa con python-docx y lxml: tipografía editorial, tablas con encabezados repetidos y figuras Matplotlib 3.5×2.8 in a una columna."),
        ("Ecuaciones OMML Nativas (omml_equations.py)", GRAPHITE,
         "Ecuaciones matemáticas reales de Word (8.5 pt) para Método Racional, Manning, ponderación de fuentes, balance de masa y escalamiento."),
        ("Entregables Generados (GUI y CLI)", SLATE_DARK,
         "DOCUMENTO_TECNICO.docx (32 imágenes embebidas: 28 capturas 2D/3D + 4 figuras), REPORTE_ESCENARIOS.docx, REPORTE_ESCENARIOS.md y tabla CSV."),
    ]
    ry = 1.24
    for rtitle, racc, rbody in rep_cards:
        add_card(s33, 0.55, ry, 5.45, 1.72, fill=WHITE, border=BORDER_LIGHT, accent_left=racc, accent_thickness=0.06)
        add_textbox(s33, 0.76, ry + 0.14, 5.08, 0.30, rtitle, font=FONT_BODY_SEMI, size=11.8, color=INK_DARK)
        add_textbox(s33, 0.76, ry + 0.50, 5.08, 1.08, rbody, font=FONT_BODY, size=9.8, color=INK_BODY, line_spacing=1.18)
        ry += 1.92

    add_picture_fit(
        s33,
        SCREENSHOTS / "04_2_cli_reportes.png",
        6.22,
        1.24,
        6.56,
        3.56,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.07,
        caption="Ejecución CLI generando simultáneamente Markdown, CSV y ambos .docx.",
        dark=False,
    )
    add_card(s33, 6.22, 4.96, 6.56, 1.86, fill=DARK_BG, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.06)
    add_textbox(s33, 6.44, 5.08, 6.12, 0.24, "COMANDOS CLI EN MAIN.PY", font=FONT_MONO, size=8.6, color=SLATE_BRIGHT, bold=True)
    add_textbox(
        s33,
        6.44,
        5.38,
        6.12,
        1.30,
        "python main.py                  # Lanza GUI PySide6 (2D + 3D)\npython main.py --report         # Genera Markdown + CSV\npython main.py --report-docx    # Genera REPORTE_ESCENARIOS.docx\npython main.py --technical-docx # Genera DOCUMENTO_TECNICO.docx",
        font=FONT_MONO,
        size=9.2,
        color=IVORY,
        line_spacing=1.26,
    )

    # -------------------------------------------------------------------------
    # SLIDE 34 · SUITE DE 57 PRUEBAS UNITARIAS (Light)
    # -------------------------------------------------------------------------
    s34 = prs.slides.add_slide(blank)
    add_chrome(
        s34,
        "34 · VALIDACIÓN AUTOMATIZADA (57/57 OK)",
        34,
        "Suite completa en tests/ ejecutable en modo offscreen y setup.bat con auto-instalación Python 3.12",
        dark=False,
    )
    add_slide_title(s34, "Validación Integral: Suite de 57 Pruebas Unitarias", dark=False)

    add_table_styled(
        s34,
        0.55,
        1.24,
        5.35,
        4.26,
        headers=("MÓDULO DE PRUEBA", "TESTS", "COBERTURA VERIFICADA"),
        rows=[
            ("test_data_structures.py", "5", "HashTable, LinkedList, Queue, Stack, Min-Heap, Grafo"),
            ("test_loader.py", "5", "Paridad .xlsx/CSV, filas vacías, ciclos/desconexión"),
            ("test_algorithms.py", "8", "BFS, DFS, Kahn, Ford-Fulkerson, corte mín., ranking"),
            ("test_simulation.py", "11", "Invariancia Δt, no-teletransporte, tope 120%, masa, recesión"),
            ("test_view3d.py", "6", "Bellman-Ford/IDW, guardia %, OrbitCamera, 3D offscreen"),
            ("test_docx_exporter.py", "3", "Generación DOCX, OMML, figuras 3.5×2.8 in, ticks symlog"),
            ("test_gui.py", "19", "PySide6, 3 breakpoints, Tour, FF tab, intervenciones, 3D"),
            ("TOTAL SUITE", "57", "57 / 57 OK · Sin pruebas omitidas ni relajadas"),
        ],
        col_widths=(1.95, 0.65, 2.75),
        dark=False,
        font_size=8.4,
        mono_cols=(0, 1),
        aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.LEFT],
        row_height_header=0.34,
    )

    add_card(s34, 0.55, 5.66, 5.35, 1.18, fill=DARK_BG, border=DARK_BORDER, accent_left=UTIL_GREEN, accent_thickness=0.07)
    add_textbox(s34, 0.76, 5.78, 4.95, 0.22, "REPRODUCIBILIDAD EN WINDOWS (SETUP.BAT)", font=FONT_MONO, size=8.4, color=UTIL_GREEN, bold=True)
    add_textbox(
        s34,
        0.76,
        6.04,
        4.95,
        0.68,
        "setup.bat detecta entorno o instala Python 3.12 automáticamente, instala PySide6/dependencias y ejecuta: QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v.",
        font=FONT_BODY,
        size=9.1,
        color=IVORY_SOFT,
        line_spacing=1.18,
    )

    add_picture_fit(
        s34,
        SCREENSHOTS / "04_3_tests_suite.png",
        6.12,
        1.24,
        6.66,
        5.60,
        border_color=BORDER_LIGHT,
        bg_fill=WHITE,
        pad=0.07,
        caption="Ejecución completa de las 57 pruebas unitarias en unittest (OK).",
        dark=False,
    )

    # -------------------------------------------------------------------------
    # SLIDE 35 · MINI-PORTADA SECCIÓN 06 (Dark)
    # -------------------------------------------------------------------------
    add_section_divider(
        prs,
        6,
        "CONCLUSIONES, DEMO Y RESPALDO Q&A",
        "Conclusiones, Demo en Vivo\ny Respaldo Técnico",
        "Síntesis del impacto técnico, guion cronometrado de demostración en vivo y respuestas fundamentadas ante el jurado.",
        [
            ("Slide 36 ·", "Conclusiones, Impacto Técnico y Limitación Transparente"),
            ("Slide 37 ·", "Guion Cronometrado de Demostración en Vivo (12 min)"),
            ("Slide 38 ·", "Respaldo Q&A (1/2): Estructuras, SWMM, 48.5 ha y Tope 120%"),
            ("Slide 39 ·", "Respaldo Q&A (2/2): Escala, Δt, Cotas Z y Cierre 100%"),
            ("Slide 40 ·", "Respaldo Q&A (Q9–Q10) y Cierre / Demostración en Vivo"),
        ],
        35,
    )

    # -------------------------------------------------------------------------
    # SLIDE 36 · CONCLUSIONES E IMPACTO TÉCNICO (Dark — estilo ref Slide 43)
    # -------------------------------------------------------------------------
    s36 = prs.slides.add_slide(blank)
    add_chrome(
        s36,
        "36 · CONCLUSIONES E IMPACTO TÉCNICO",
        36,
        "Síntesis de logros técnicos, rigor algorítmico y alcance transparente",
        dark=True,
    )
    add_slide_title(s36, "Conclusiones e Impacto Técnico", dark=True)

    add_textbox(s36, 0.55, 1.30, 2.35, 0.24, "DIMENSIÓN", font=FONT_MONO, size=9, color=SLATE_BRIGHT, bold=True)
    add_textbox(s36, 3.05, 1.30, 4.05, 0.24, "DESAFÍO / ALCANCE BÁSICO", font=FONT_MONO, size=9, color=SILVER, bold=True)
    add_textbox(s36, 7.75, 1.30, 5.03, 0.24, "SOLUCIÓN VERIFICADA EN EL PROYECTO", font=FONT_MONO, size=9, color=UTIL_GREEN, bold=True)
    add_rect(s36, 0.55, 1.58, 12.23, 0.015, fill=DARK_BORDER)

    conclusions = [
        ("Estructuras y Grafos", "Evitar cajas negras externas (NetworkX / heapq / deque).", "6 estructuras desde cero en src/data_structures/ + DAG Kahn (46/46)."),
        ("Hidrología y Tránsito", "Evitar teletransporte del agua y resultados dependientes de Δt.", "Sub-pasos ≤ 10s + PriorityQueue temporal + error de masa ~10⁻⁹ m³."),
        ("Capacidad del Sistema", "Escenarios E2–E5 superan 22×–225× la red sanitaria (8\"–20\").", "Ford-Fulkerson (0.35915 m³/s), corte mínimo, tope 120% y modos F_{max}."),
        ("Visualización 2D / 3D", "Comprender cotas, líneas HGL, reboses y bloqueos en aula.", "Motor QPainter 3D nativo (0 deps OpenGL) + Visor 3D de tramo + recesión."),
    ]
    cy = 1.74
    for idx, (dim, chg, sol) in enumerate(conclusions):
        add_textbox(s36, 0.55, cy + 0.12, 2.35, 0.40, dim, font=FONT_BODY_SEMI, size=13, color=IVORY)
        add_textbox(s36, 3.05, cy + 0.08, 4.05, 0.72, chg, font=FONT_BODY, size=11, color=SILVER, line_spacing=1.2)
        add_textbox(s36, 7.20, cy + 0.14, 0.45, 0.40, "→", font=FONT_DISPLAY, size=18, color=SLATE_BRIGHT, align=PP_ALIGN.CENTER)
        add_textbox(s36, 7.75, cy + 0.08, 5.03, 0.72, sol, font=FONT_BODY_SEMI, size=11.5, color=IVORY_SOFT, line_spacing=1.2)
        if idx < 3:
            add_rect(s36, 0.55, cy + 0.94, 12.23, 0.012, fill=DARK_BORDER)
        cy += 1.08

    add_card(s36, 0.55, 6.08, 12.23, 0.78, fill=DARK_CARD, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.08)
    add_rich_paragraphs(
        s36,
        0.80,
        6.18,
        11.80,
        0.58,
        [{
            "runs": [
                ("LIMITACIÓN TRANSPARENTE: ", FONT_MONO, 9.0, SLATE_BRIGHT, True),
                ("El simulador es un modelo cinemático volumétrico académico (no resuelve Saint-Venant ni lámina libre como EPA SWMM); ejecuta 90 pasos continuos en < 90 ms y garantiza trazabilidad algorítmica total.", FONT_BODY, 10.2, IVORY_SOFT, False),
            ],
            "line_spacing": 1.18,
        }],
    )

    # -------------------------------------------------------------------------
    # SLIDE 37 · GUION CRONOMETRADO DE DEMOSTRACIÓN EN VIVO (Light)
    # -------------------------------------------------------------------------
    s37 = prs.slides.add_slide(blank)
    add_chrome(
        s37,
        "37 · GUION DE DEMOSTRACIÓN EN VIVO (12 MINUTOS)",
        37,
        "Secuencia recomendada en GUIA_SUSTENTACION.md: fundamentos obligatorios → Nivel 5.0",
        dark=False,
    )
    add_slide_title(s37, "Guion Cronometrado de Demostración en Vivo (12 min)", dark=False)

    add_table_styled(
        s37,
        0.55,
        1.24,
        12.23,
        4.74,
        headers=("TIEMPO", "FASE / MÓDULO", "QUÉ HACER EN PANTALLA", "QUÉ EXPLICAR ORALMENTE AL DOCENTE"),
        rows=[
            ("00:00–01:30", "1. Grafo 2D y Estructuras", "Abrir python main.py (Esc. 3 en 2D). Mostrar barra superior, controles y leyenda 5 colores.", "Red DAG (46 nodos, 59 tramos, 19.16 km), 8 fuentes → PTAR 31, y 6 estructuras propias en src/data_structures/."),
            ("01:30–03:00", "2. BFS / DFS Animados", "Ir a Recorridos, buscar 'ptar', ejecutar Animar recorrido con BFS y luego DFS.", "Demostrar Cola (Queue FIFO) por niveles vs. Pila (Stack LIFO) + backtracking, y validación Kahn (46/46)."),
            ("03:00–04:30", "3. Simulación Temporal", "Pulsar Reproducir (Esc. 3), detener en t = 1 min y luego t = 40 min; cambiar a Uniforme (1/8).", "Método Racional, t_{i} = L_{i}/V_{i} en PriorityQueue (PTAR=0 en t=1), 1/8 = 48.5 ha/fuente, pozos 4.0 m³ y masa ~10⁻⁹."),
            ("04:30–06:00", "4. Modos y Escenarios", "Alternar Instantáneo O(t), Pico Máximo y Min. Sobrecarga; abrir Críticas y Comparación.", "Cuellos recurrentes (P31, P39, P43, P25, P3), desempate por demand_ratio y comportamiento E1–E5."),
            ("06:00–08:30", "5. Vista 3D Nativa", "Conmutar a 3D (2D | 3D): orbitar, Suelo (0/45/100%), Escala Z (1x–5x) y reproducir hasta t > 60 min.", "QPainter 3D sin OpenGL, cotas Bellman-Ford + IDW, hillshading, HGL, tanque PTAR 31 y recesión de charcos."),
            ("08:30–12:00", "6. FF, P29 100% y Tests", "Resaltar Ford-Fulkerson en 3D + tab Flujo Máx.; en P29 aplicar 100% en Visor 3D + Antes/Después + 57 tests.", "F_{max}=0.35915, corte mínimo, tapón físico 100% sin div/0, nodos aislados y 57/57 pruebas OK."),
        ],
        col_widths=(1.25, 2.05, 4.33, 4.60),
        dark=False,
        font_size=8.8,
        mono_cols=(0,),
    )

    add_card(s37, 0.55, 6.12, 12.23, 0.72, fill=PAPER_SUBTLE, border=SLATE, accent_left=SLATE_DARK, accent_thickness=0.07)
    add_rich_paragraphs(
        s37,
        0.78,
        6.24,
        11.80,
        0.48,
        [{
            "runs": [
                ("CONSEJO CLAVE EN AULA: ", FONT_MONO, 8.8, SLATE_DARK, True),
                ("Asegurar primero los fundamentos de la rúbrica (grafo propio, BFS/DFS, tiempo de tránsito y masa) en los primeros 5 minutos, y luego lucir la Vista 3D, Ford-Fulkerson e intervenciones.", FONT_BODY, 9.8, INK_DARK, False),
            ]
        }],
    )

    # -------------------------------------------------------------------------
    # SLIDE 38 · Q&A (1/2): Q1-Q4 (Dark — cuadrícula 2x2 estilo ref Slide 44)
    # -------------------------------------------------------------------------
    s38 = prs.slides.add_slide(blank)
    add_chrome(
        s38,
        "38 · RESPALDO TÉCNICO (Q&A · 1/2)",
        38,
        "Referencias rápidas: src/data_structures/, engine.py, max_flow.py y GUIA_SUSTENTACION.md",
        dark=True,
    )
    add_slide_title(s38, "Preguntas Frecuentes del Jurado (1/2): Fundamentos y Capacidad", dark=True)

    qas_1 = [
        ("Q1", "¿Usaron NetworkX, collections.deque o heapq?",
         "No. Las 6 estructuras exigidas (DirectedGraph, HashTable, LinkedList, Queue, Stack, PriorityQueue) están implementadas desde cero en src/data_structures/. Incluso bfs, dfs, Kahn y ford_fulkerson_max_flow operan directamente sobre nuestras clases. PySide6, Matplotlib, openpyxl y python-docx solo cubren GUI e I/O."),
        ("Q2", "¿Por qué no usar EPA SWMM o ecuaciones de Saint-Venant?",
         "Como indica la Sección 15 de GuiaDocente.md, el proyecto tiene enfoque académico en estructuras de datos y algoritmos (no hidrodinámica de lámina libre/presión). Nuestro tránsito cinemático por Manning t_{i} = L_{i}/V_{i} con PriorityQueue captura retardo físico, almacenamiento en pozos y balance de masa exacto."),
        ("Q3", "¿Consideraron dividir el área en ~48.5 ha por nodo fuente?",
         "Sí. En 'Reparto fuentes' ofrecemos el modo 'Uniforme (1/8)' (source_distribution='equal'), que asigna 1/8 del caudal de la cuenca (388.0 ha / 8 = 48.5 ha por fuente). Además ofrecemos por defecto 'Por capacidad', que pondera según Q_{max} saliente para respetar cabeceras de 8\" frente a 12\"–14\"."),
        ("Q4", "¿Por qué en lluvia moderada (E3) satura al 120% y todo rebosa?",
         "Porque el Método Racional sobre 388 ha con C=0.75 e I=30 mm/h produce 24.27 m³/s, mientras que la red sanitaria tiene F_{max} = 0.35915 m³/s (67.5× menor) y cabeceras de 0.4952 m³/s. Para estudiar carga parcial incluimos el perfil 'Calibrar a F_{max}' (~1.48%) y el escenario 'Extra: % F_{max}'."),
    ]
    qw, qh = 5.95, 2.66
    for idx, (qn, qt, qa) in enumerate(qas_1):
        col = idx % 2
        row = idx // 2
        qx = 0.55 + col * (qw + 0.33)
        qy = 1.24 + row * (qh + 0.22)
        add_card(s38, qx, qy, qw, qh, fill=DARK_CARD, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.06)
        add_textbox(s38, qx + 0.20, qy + 0.16, 0.62, 0.38, qn, font=FONT_DISPLAY, size=20, color=SLATE_BRIGHT)
        add_textbox(s38, qx + 0.84, qy + 0.18, qw - 1.04, 0.52, qt, font=FONT_BODY_SEMI, size=12.5, color=IVORY)
        add_textbox(s38, qx + 0.20, qy + 0.78, qw - 0.38, 1.72, qa, font=FONT_BODY, size=10.2, color=IVORY_SOFT, line_spacing=1.22)

    # -------------------------------------------------------------------------
    # SLIDE 39 · Q&A (2/2): Q5-Q8 (Dark — cuadrícula 2x2)
    # -------------------------------------------------------------------------
    s39 = prs.slides.add_slide(blank)
    add_chrome(
        s39,
        "39 · RESPALDO TÉCNICO (Q&A · 2/2)",
        39,
        "Referencias rápidas: engine.py, src/gui/view3d/elevation.py, pipe_inspector_3d.py y queries.py",
        dark=True,
    )
    add_slide_title(s39, "Preguntas Frecuentes del Jurado (2/2): Física y Motor 3D", dark=True)

    qas_2 = [
        ("Q5", "¿La escala de colores mide llenado físico o capacidad?",
         "Mide el porcentaje de utilización de la capacidad de transporte O_{i}(t) = (Q_{dem,i} / Q_{max,i}) × 100, acotado al tope físico (120%) cuando hay rebose, tal como advierte GuiaDocente.md (Sec. 5.5). El caudal conducido nunca supera Q_{max,ef} y el valor sin recorte se conserva en demand_ratio_pct."),
        ("Q6", "¿Cómo evitan teletransporte y dependencia del paso Δt?",
         "Cada tubería calcula t_{i} = L_{i}/V_{i} y agenda paquetes como _TransitEvent en la PriorityQueue global con arrival_time_s = t + t_{i} (en t=1 min a PTAR 31 llega 0.0 m³/s). Internamente se integra con sub-pasos Δt_{sim} ≤ min(Δt, 10 s, 0.25·t_{min}), garantizando invariancia ante Δt."),
        ("Q7", "¿De dónde salen las cotas Z en 3D si no hay topografía?",
         "src/gui/view3d/elevation.py infiere cotas hidráulicas de referencia mediante Bellman-Ford inverso multi-sumidero fijando z = 0 en PTAR 31 y acumulando S·L aguas arriba (e IDW para nodos desconectados). El visor rotula explícitamente 'Rasante hidráulica de referencia (planta esquemática)'."),
        ("Q8", "¿Qué pasa al obstruir una tubería al 100%?",
         "resolve_pipe_hydraulics() fija Q_{max,ef} = 0 e is_closed = True sin división entre cero: Q_{cond} = 0, el pozo aguas arriba se llena (4.0 m³) y rebosa; find_isolated_from_sinks() marca nodos desconectados y PipeInspector3DWidget dibuja un tapón físico rayado ('BLOQUEADA 100% · REPRESADA')."),
    ]
    for idx, (qn, qt, qa) in enumerate(qas_2):
        col = idx % 2
        row = idx // 2
        qx = 0.55 + col * (qw + 0.33)
        qy = 1.24 + row * (qh + 0.22)
        add_card(s39, qx, qy, qw, qh, fill=DARK_CARD, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.06)
        add_textbox(s39, qx + 0.20, qy + 0.16, 0.62, 0.38, qn, font=FONT_DISPLAY, size=20, color=SLATE_BRIGHT)
        add_textbox(s39, qx + 0.84, qy + 0.18, qw - 1.04, 0.52, qt, font=FONT_BODY_SEMI, size=12.5, color=IVORY)
        add_textbox(s39, qx + 0.20, qy + 0.78, qw - 0.38, 1.72, qa, font=FONT_BODY, size=10.2, color=IVORY_SOFT, line_spacing=1.22)

    # -------------------------------------------------------------------------
    # SLIDE 40 · Q&A (Q9-Q10) Y CIERRE / DEMOSTRACIÓN EN VIVO (Dark)
    # -------------------------------------------------------------------------
    s40 = prs.slides.add_slide(blank)
    add_chrome(
        s40,
        "40 · CIERRE Y DEMOSTRACIÓN EN VIVO",
        40,
        "Ciudad Bicentenario · Gracias por su atención · Pasamos a la demostración en vivo (python main.py)",
        dark=True,
    )
    add_slide_title(s40, "Respaldo Final (Q9–Q10) y Demostración en Vivo", dark=True)

    qas_3 = [
        ("Q9", "¿Cómo auditan masa sin alterar la recesión de charcos?",
         "Cada snapshot comprueba |V_{inyectado} − (V_{PTAR} + V_{pozos} + V_{tránsito} + V_{rebose})| con error ~10⁻⁹ m³. La recesión visual post-tormenta (τ = 18 min) usa la variable independiente active_surface_ponding_m3 sin contaminar el acumulado surface_flooding_m3."),
        ("Q10", "¿Qué cubren las 57 pruebas unitarias automatizadas?",
         "7 suites en tests/ cubren estructuras propias, carga dual .xlsx/CSV, BFS/DFS/Kahn, Ford-Fulkerson, invariancia Δt, balance de masa, renderizado 3D offscreen, ecuaciones OMML en DOCX y flujos interactivos de la GUI PySide6."),
    ]
    for idx, (qn, qt, qa) in enumerate(qas_3):
        qx = 0.55 + idx * (qw + 0.33)
        add_card(s40, qx, 1.24, qw, 2.38, fill=DARK_CARD, border=DARK_BORDER, accent_left=SLATE_BRIGHT, accent_thickness=0.06)
        add_textbox(s40, qx + 0.20, 1.40, 0.62, 0.38, qn, font=FONT_DISPLAY, size=20, color=SLATE_BRIGHT)
        add_textbox(s40, qx + 0.84, 1.42, qw - 1.04, 0.46, qt, font=FONT_BODY_SEMI, size=12.5, color=IVORY)
        add_textbox(s40, qx + 0.20, 1.98, qw - 0.38, 1.50, qa, font=FONT_BODY, size=10.2, color=IVORY_SOFT, line_spacing=1.22)

    # Gran tarjeta de cierre
    add_card(s40, 0.55, 3.86, 12.23, 2.98, fill=DARK_CARD_ALT, border=SLATE_BRIGHT, accent_top=SLATE_BRIGHT, accent_thickness=0.06)
    add_textbox(s40, 0.85, 4.10, 11.60, 0.26, "CIERRE DE PRESENTACIÓN", font=FONT_MONO, size=9.5, color=SLATE_BRIGHT, bold=True)
    add_textbox(
        s40,
        0.85,
        4.42,
        11.60,
        0.62,
        "Listo para Demostración en Vivo en la Aplicación",
        font=FONT_DISPLAY,
        size=28,
        color=IVORY,
    )
    add_textbox(
        s40,
        0.85,
        5.08,
        11.60,
        0.54,
        "Ejecución en tiempo real: grafo 2D, animación BFS/DFS, simulación Escenario 3, Visualización 3D Nativa, Corte Mínimo de Ford-Fulkerson y cirugía en P29.",
        font=FONT_BODY,
        size=12,
        color=IVORY_SOFT,
    )
    close_pills = [
        ("python main.py", DARK_BG, IVORY),
        ("46 Nodos · 59 Tramos", DARK_BG, SLATE_BRIGHT),
        ("F_{max} = 0.35915 m³/s", DARK_BG, SLATE_BRIGHT),
        ("57 / 57 Pruebas OK", DARK_BG, UTIL_GREEN),
    ]
    px = 0.85
    for ptxt, pfill, pcol in close_pills:
        pw = 2.65
        add_pill(s40, px, 5.88, pw, 0.44, ptxt, fill=pfill, text_color=pcol, border=DARK_BORDER, size=9.5)
        px += pw + 0.28

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    return output_path


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Genera la presentación de sustentación en PowerPoint (.pptx)."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUT_PPTX,
        help=f"Ruta del archivo .pptx de salida (por defecto: {OUT_PPTX}).",
    )
    args = parser.parse_args(argv)
    out = build_presentation(output_path=args.output)
    print(f"Presentación generada: {out} ({TOTAL_SLIDES} diapositivas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
