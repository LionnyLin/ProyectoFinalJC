# Elaborado por:
# DANIEL ESTEBAN BORRE CARO - 0222510016
# LIONNY LIN LI - 0222510050
# MARIA ALEJANDRA RAMOS NAIZIR - 0222510006

"""Generador puro en Python de reportes y documentos técnicos en Word (.docx).

Identidad visual: *Lámina Cartográfica de Archivo Hidráulico* (``src/gui/theme.py``):
grafito/carbón para cabeceras, vitela cálida para tarjetas y filas alternas, plata
mineral para filetes finos y azul pizarra como acento institucional.

Cumple estrictamente:
- Diseño continuo a dos columnas en todo el documento (incluidos Bibliografía y Anexos A-D).
- Ecuaciones nativas Word OMML centradas y escaladas a 8.5 pt (sin bloques multilínea).
- Tablas (incluidas tarjetas y banners) con texto plano exclusivamente (cero OMML y cero '$').
- Figuras Python/Matplotlib dimensionadas a una columna (3.5 x 2.8 in).
- Encabezado y pie discretos con numeración automática ``Pág. X / Y`` (campos PAGE/NUMPAGES).
- Cero dependencias de Pandoc en tiempo de ejecución.
"""

from datetime import datetime
import os
import re
import tempfile
from typing import Iterable, List, Optional, Sequence, Tuple

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor, Twips

from src.algorithms.analysis import rank_critical_pipes
from src.io.data_loader import NetworkDataset
from .charts_export import generate_max_flow_figure, generate_single_column_figures
from .comparison import ScenarioSummary
from .max_flow_estimator import estimate_fmax_scenarios
from .models import SimulationResult, resolve_pipe_hydraulics
from .omml_equations import M_NS, add_omml_equation


def _pipe_sort_key(pipe) -> tuple:
    pid = pipe.pipe_id
    if len(pid) > 1 and pid[1:].isdigit():
        return (0, int(pid[1:]), pid)
    return (1, 0, pid)


# ── Paleta oficial "Lámina Cartográfica de Archivo Hidráulico" (src/gui/theme.py) ──
CHARCOAL_HEX = "2D3238"      # cabeceras / banner
GRAPHITE_HEX = "4A4A4A"      # PALETTE_GRAPHITE
SLATE_HEX = "6D8196"         # PALETTE_SLATE (acento institucional)
SLATE_DEEP_HEX = "495B6E"    # ACCENT_TEXT_ON_LIGHT
SLATE_LIGHT_HEX = "8FA9C2"   # pizarra claro sobre oscuro
IVORY_HEX = "FFFFE3"         # PALETTE_IVORY
VELLUM_HEX = "F9F9EA"        # vitela clara
SUBTLE_HEX = "F2F2D5"        # PAPER_SUBTLE
SILVER_HEX = "CBCBCB"        # PALETTE_SILVER
INK_HEX = "2B3036"           # tinta de cuerpo
MUTED_HEX = "5A6570"         # INK_MUTED
# Escala oficial RF07
RF07_HEX = ("22C55E", "EAB308", "F97316", "EF4444", "991B1B")

# Alias retrocompatibles
ZEBRA_HEX = VELLUM_HEX
BORDER_HEX = SILVER_HEX


def _rgb(hex_str: str) -> RGBColor:
    return RGBColor.from_string(hex_str.upper())


TEXT_DARK = _rgb(INK_HEX)
CHARCOAL_RGB = _rgb(CHARCOAL_HEX)
SLATE_DEEP_RGB = _rgb(SLATE_DEEP_HEX)
SLATE_LIGHT_RGB = _rgb(SLATE_LIGHT_HEX)
IVORY_RGB = _rgb(IVORY_HEX)
MUTED_RGB = _rgb(MUTED_HEX)

BODY_FONT = "Calibri"
COLUMN_WIDTH_IN = 3.55          # (8.5 - 2*0.55 - 0.30) / 2
FIGURE_WIDTH_IN = 3.36

TEST_COUNT = 57
AUTHORS = "Lionny Lin Li · María Alejandra Ramos Naizir · Daniel Esteban Borre Caro"
DOCENTE = "Juan Carlos García Ojeda"

# ── Utilidades XML con orden de esquema OOXML ──
_PPR_ORDER = (
    "pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers "
    "pBdr shd tabs suppressAutoHyphens kinsoku wordWrap overflowPunct topLinePunct autoSpaceDE "
    "autoSpaceDN bidi adjustRightInd snapToGrid spacing ind contextualSpacing mirrorIndents "
    "suppressOverlap jc textDirection textAlignment textboxTightWrap outlineLvl divId cnfStyle "
    "rPr sectPr pPrChange"
).split()
_RPR_ORDER = (
    "rStyle rFonts b bCs i iCs caps smallCaps strike dstrike outline shadow emboss imprint noProof "
    "snapToGrid vanish webHidden color spacing w kern position sz szCs highlight u effect bdr shd "
    "fitText vertAlign rtl cs em lang eastAsianLayout specVanish oMath"
).split()
_TCPR_ORDER = (
    "cnfStyle tcW gridSpan hMerge vMerge tcBorders shd noWrap tcMar textDirection tcFitText "
    "vAlign hideMark"
).split()
_TBLPR_ORDER = (
    "tblStyle tblpPr tblOverlap bidiVisual tblStyleRowBandSize tblStyleColBandSize tblW jc "
    "tblCellSpacing tblInd tblBorders shd tblLayout tblCellMar tblLook"
).split()


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _set_child(parent, child, order: Sequence[str]) -> None:
    """Inserta ``child`` en ``parent`` respetando el orden de esquema y reemplazando duplicados."""
    name = _local(child.tag)
    for existing in list(parent):
        if _local(existing.tag) == name:
            parent.remove(existing)
    idx = order.index(name) if name in order else len(order)
    for pos, existing in enumerate(list(parent)):
        ename = _local(existing.tag)
        if ename in order and order.index(ename) > idx:
            parent.insert(pos, child)
            return
    parent.append(child)


def _para_borders(p, **sides: Optional[Tuple[str, int, int]]) -> None:
    """Bordes de párrafo: lado=(color_hex, sz_octavos_pt, space_pt)."""
    inner = ""
    for side in ("top", "left", "bottom", "right"):
        spec = sides.get(side)
        if spec:
            color, sz, space = spec
            inner += f'<w:{side} w:val="single" w:sz="{sz}" w:space="{space}" w:color="{color}"/>'
    if inner:
        _set_child(p._p.get_or_add_pPr(), parse_xml(f'<w:pBdr {nsdecls("w")}>{inner}</w:pBdr>'), _PPR_ORDER)


def _para_shading(p, fill_hex: str) -> None:
    _set_child(
        p._p.get_or_add_pPr(),
        parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>'),
        _PPR_ORDER,
    )


def _style_run(run, size: float, color: Optional[RGBColor] = None, bold: bool = False,
               italic: bool = False, font: str = BODY_FONT, spacing_pt: Optional[float] = None) -> None:
    run.font.name = font
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    if spacing_pt is not None:
        _set_child(
            run._r.get_or_add_rPr(),
            parse_xml(f'<w:spacing {nsdecls("w")} w:val="{int(spacing_pt * 20)}"/>'),
            _RPR_ORDER,
        )


def _configure_two_column_document() -> Document:
    """Crea un Document en hoja Carta, diseño continuo a dos columnas, encabezado/pie y estilos."""
    doc = Document()

    sec = doc.sections[0]
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11.0)
    sec.top_margin = Inches(0.72)
    sec.bottom_margin = Inches(0.70)
    sec.left_margin = Inches(0.55)
    sec.right_margin = Inches(0.55)
    sec.header_distance = Inches(0.34)
    sec.footer_distance = Inches(0.32)

    sect_pr = sec._sectPr
    cols = sect_pr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        sect_pr.append(cols)
    cols.set(qn("w:num"), "2")
    cols.set(qn("w:space"), "432")  # 0.30 in -> ancho por columna = 3.55 in
    cols.set(qn("w:equalWidth"), "1")

    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(9.0)
    normal.font.color.rgb = TEXT_DARK
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(3.5)
    normal.paragraph_format.line_spacing = 1.10
    normal.paragraph_format.widow_control = True
    _set_child(
        normal.element.get_or_add_rPr(),
        parse_xml(f'<w:lang {nsdecls("w")} w:val="es-CO" w:eastAsia="es-CO"/>'),
        _RPR_ORDER,
    )

    for style_name in ("Heading 1", "Heading 2"):
        st = doc.styles[style_name]
        st.font.name = BODY_FONT
        st.font.bold = True
        st.font.color.rgb = CHARCOAL_RGB if style_name == "Heading 1" else SLATE_DEEP_RGB
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.keep_together = True
        st.paragraph_format.space_after = Pt(3)
        rf = st.element.rPr.find(qn("w:rFonts"))
        if rf is not None:
            for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
                rf.attrib.pop(qn(f"w:{attr}"), None)

    return doc


# ── Encabezado y pie de página ──
def _add_field(paragraph, instr: str, placeholder: str, size: float, color: RGBColor, bold: bool = True) -> None:
    def _fld(kind: str):
        r = paragraph.add_run()
        _style_run(r, size, color, bold=bold)
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), kind)
        r._r.append(fc)
        return r

    _fld("begin")
    r_instr = paragraph.add_run()
    _style_run(r_instr, size, color, bold=bold)
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    r_instr._r.append(it)
    _fld("separate")
    r_val = paragraph.add_run(placeholder)
    _style_run(r_val, size, color, bold=bold)
    _fld("end")


def _prepare_hf_paragraph(p) -> None:
    ts = p.paragraph_format.tab_stops
    ts.add_tab_stop(Twips(4680), WD_TAB_ALIGNMENT.CLEAR)
    ts.add_tab_stop(Twips(9360), WD_TAB_ALIGNMENT.CLEAR)
    ts.add_tab_stop(Inches(7.40), WD_TAB_ALIGNMENT.RIGHT)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)


def _configure_header_footer(doc: Document, short_title: str) -> None:
    """Encabezado/pie discretos (ocultos en la portada) con filete fino y 'Pág. X / Y'."""
    sec = doc.sections[0]
    sec.different_first_page_header_footer = True

    # La primera página queda limpia (portada editorial)
    sec.first_page_header.is_linked_to_previous = False
    sec.first_page_footer.is_linked_to_previous = False

    hp = sec.header.paragraphs[0]
    hp.text = ""
    _prepare_hf_paragraph(hp)
    _para_borders(hp, bottom=(SILVER_HEX, 4, 3))
    r = hp.add_run(short_title.upper())
    _style_run(r, 6.8, MUTED_RGB, bold=True, spacing_pt=0.5)
    hp.add_run("\t")
    r2 = hp.add_run("Ciudad Bicentenario · PTAR Punta Canoa")
    _style_run(r2, 6.8, SLATE_DEEP_RGB)

    fp = sec.footer.paragraphs[0]
    fp.text = ""
    _prepare_hf_paragraph(fp)
    _para_borders(fp, top=(SLATE_HEX, 6, 3))
    r3 = fp.add_run("Universidad de Cartagena · Ingeniería de Sistemas · Estructuras de Datos")
    _style_run(r3, 6.8, MUTED_RGB)
    fp.add_run("\t")
    r4 = fp.add_run("Pág. ")
    _style_run(r4, 7.2, SLATE_DEEP_RGB, bold=True)
    _add_field(fp, "PAGE", "1", 7.2, SLATE_DEEP_RGB)
    r5 = fp.add_run(" / ")
    _style_run(r5, 7.2, SLATE_DEEP_RGB, bold=True)
    _add_field(fp, "NUMPAGES", "1", 7.2, SLATE_DEEP_RGB)


def _set_core_properties(doc: Document, title: str, subject: str) -> None:
    cp = doc.core_properties
    cp.title = title
    cp.subject = subject
    cp.author = AUTHORS.replace(" · ", "; ")
    cp.keywords = "Ciudad Bicentenario; alcantarillado; Ford-Fulkerson; grafos; simulación"
    cp.language = "es-CO"
    cp.comments = "Universidad de Cartagena · Ingeniería de Sistemas · Estructuras de Datos"


# ── Títulos y texto ──
def _add_heading_1(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="Heading 1")
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.keep_together = True
    r = p.add_run(text)
    _style_run(r, 11.0, CHARCOAL_RGB, bold=True)
    _para_borders(p, bottom=(SLATE_HEX, 10, 2))


def _add_heading_2(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="Heading 2")
    p.paragraph_format.space_before = Pt(7)
    p.paragraph_format.space_after = Pt(2.5)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.keep_together = True
    r = p.add_run(text)
    _style_run(r, 9.6, SLATE_DEEP_RGB, bold=True)


def _add_body(doc: Document, text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT  # sin justificar: evita "ríos" con rutas e identificadores largos
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        _style_run(rb, 9.0, SLATE_DEEP_RGB, bold=True)
    r = p.add_run(text)
    _style_run(r, 9.0, TEXT_DARK)


def _add_bullet(doc: Document, text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2.2)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        _style_run(rb, 8.8, SLATE_DEEP_RGB, bold=True)
    r = p.add_run(text)
    _style_run(r, 8.8, TEXT_DARK)


def _add_equation(doc: Document, key: str, number: str) -> None:
    """Ecuación OMML nativa (8.5 pt, centrada) sobre un bloque de vitela con filete pizarra."""
    p = add_omml_equation(doc, key, number)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_together = True
    _para_borders(p, left=(SLATE_HEX, 18, 4))
    _para_shading(p, VELLUM_HEX)
    for run in p.runs:  # numeración "(n)" en pizarra profundo
        run.font.color.rgb = SLATE_DEEP_RGB
        run.bold = True


# ── Tablas ──
def _sanitize_plain_cell(val: object) -> str:
    """Garantiza texto plano puro sin delimitadores LaTeX '$' en celdas de tabla."""
    return str(val).replace("$", "").strip()


def _set_cell_shading(cell, fill_hex: str) -> None:
    _set_child(
        cell._tc.get_or_add_tcPr(),
        parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>'),
        _TCPR_ORDER,
    )


def _set_cell_margins(cell, top: int = 50, bottom: int = 50, left: int = 80, right: int = 80) -> None:
    _set_child(
        cell._tc.get_or_add_tcPr(),
        parse_xml(
            f'<w:tcMar {nsdecls("w")}>'
            f'<w:top w:w="{top}" w:type="dxa"/>'
            f'<w:left w:w="{left}" w:type="dxa"/>'
            f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
            f'<w:right w:w="{right}" w:type="dxa"/>'
            "</w:tcMar>"
        ),
        _TCPR_ORDER,
    )


def _set_cell_borders(cell, **sides: Optional[Tuple[str, int]]) -> None:
    """Bordes de celda: lado=(color_hex, sz) o lado=None para 'nil'."""
    inner = ""
    for side in ("top", "left", "bottom", "right"):
        if side in sides:
            spec = sides[side]
            if spec is None:
                inner += f'<w:{side} w:val="nil"/>'
            else:
                inner += f'<w:{side} w:val="single" w:sz="{spec[1]}" w:space="0" w:color="{spec[0]}"/>'
    _set_child(cell._tc.get_or_add_tcPr(), parse_xml(f'<w:tcBorders {nsdecls("w")}>{inner}</w:tcBorders>'), _TCPR_ORDER)


def _set_cell_valign(cell, val: str = "center") -> None:
    _set_child(cell._tc.get_or_add_tcPr(), parse_xml(f'<w:vAlign {nsdecls("w")} w:val="{val}"/>'), _TCPR_ORDER)


def _set_table_borders(table, inside_v: Optional[Tuple[str, int]] = None) -> None:
    iv = (
        f'<w:insideV w:val="single" w:sz="{inside_v[1]}" w:space="0" w:color="{inside_v[0]}"/>'
        if inside_v
        else '<w:insideV w:val="nil"/>'
    )
    _set_child(
        table._tbl.tblPr,
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="8" w:space="0" w:color="{CHARCOAL_HEX}"/>'
            '<w:left w:val="nil"/>'
            f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{CHARCOAL_HEX}"/>'
            '<w:right w:val="nil"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{SILVER_HEX}"/>'
            f"{iv}"
            "</w:tblBorders>"
        ),
        _TBLPR_ORDER,
    )


def _fix_table_geometry(table, col_widths_in: Sequence[float]) -> None:
    """Ancho fijo exacto (tblW + tblGrid + tcW) y tabla alineada al borde de columna."""
    total_dxa = int(round(sum(col_widths_in) * 1440))
    tbl_pr = table._tbl.tblPr
    _set_child(tbl_pr, parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'), _TBLPR_ORDER)
    _set_child(tbl_pr, parse_xml(f'<w:tblInd {nsdecls("w")} w:w="0" w:type="dxa"/>'), _TBLPR_ORDER)
    _set_child(tbl_pr, parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'), _TBLPR_ORDER)
    for idx, w_in in enumerate(col_widths_in):
        table.columns[idx].width = Inches(w_in)
        for cell in table.columns[idx].cells:
            cell.width = Inches(w_in)


def _row_flags(row, header: bool = False, cant_split: bool = True) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    if cant_split:
        tr_pr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    if header:
        tr_pr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))


_NUMERIC_RE = re.compile(r"^[-+]?[\d.,]+(?:[eE][-+]?\d+)?\s*%?$")


def _is_numeric_text(text: str) -> bool:
    return bool(_NUMERIC_RE.match(text.strip())) if text.strip() else False


_FMAX_STATE_HEX = {
    "Sin flujo": None,
    "Carga baja": RF07_HEX[0],
    "Carga moderada": RF07_HEX[1],
    "Carga alta": RF07_HEX[2],
    "Cercano / cuello local": RF07_HEX[3],
    "Sobrecarga parcial": RF07_HEX[4],
    "Rebose total (tope)": RF07_HEX[4],
}


def _fmax_state_hex(state_label: str) -> Optional[str]:
    """Color oficial RF07 asociado a la etiqueta de estado del estimador por % de F_max."""
    return _FMAX_STATE_HEX.get(state_label)


def _add_plain_table(
    doc: Document,
    headers: Sequence[str],
    rows: Iterable[Sequence[object]],
    col_widths_in: Sequence[float],
    font_pt: float = 7.2,
    keep_together: Optional[bool] = None,
    state_col: Optional[int] = None,
    state_hex: Optional[Sequence[Optional[str]]] = None,
) -> None:
    """Tabla editorial compacta: cabecera grafito, filas vitela alternas y texto plano exclusivo."""
    rows_list = [[_sanitize_plain_cell(v) for v in r] for r in rows]
    ncols = len(headers)
    table = doc.add_table(rows=1 + len(rows_list), cols=ncols)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    _set_table_borders(table)
    _fix_table_geometry(table, col_widths_in)
    if keep_together is None:
        keep_together = len(rows_list) <= 16

    center_first = bool(rows_list) and max(len(r[0]) for r in rows_list) <= 6
    numeric_cols = {
        c for c in range(1, ncols)
        if rows_list and all(_is_numeric_text(r[c]) for r in rows_list)
    }

    _row_flags(table.rows[0], header=True)
    for idx, h_text in enumerate(headers):
        cell = table.rows[0].cells[idx]
        _set_cell_shading(cell, CHARCOAL_HEX)
        _set_cell_margins(cell, top=55, bottom=55)
        _set_cell_borders(cell, bottom=(SLATE_HEX, 12))
        _set_cell_valign(cell, "center")
        p = cell.paragraphs[0]
        if idx == 0:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center_first else WD_ALIGN_PARAGRAPH.LEFT
        elif idx in numeric_cols:
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(_sanitize_plain_cell(h_text))
        _style_run(run, font_pt, IVORY_RGB, bold=True)

    last = len(rows_list)
    for r_idx, row_vals in enumerate(rows_list, start=1):
        _row_flags(table.rows[r_idx])
        cells = table.rows[r_idx].cells
        for c_idx, val in enumerate(row_vals):
            cell = cells[c_idx]
            if r_idx % 2 == 0:
                _set_cell_shading(cell, VELLUM_HEX)
            _set_cell_margins(cell)
            _set_cell_valign(cell, "center")
            p = cell.paragraphs[0]
            if c_idx == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center_first else WD_ALIGN_PARAGRAPH.LEFT
            elif c_idx in numeric_cols:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            if keep_together and r_idx < last:
                p.paragraph_format.keep_with_next = True
            if state_col is not None and c_idx == state_col and state_hex is not None:
                col_hex = state_hex[r_idx - 1]
                if col_hex:
                    mk = p.add_run("● ")
                    _style_run(mk, font_pt, _rgb(col_hex))
            run = p.add_run(val)
            _style_run(run, font_pt, TEXT_DARK, bold=(c_idx == 0))

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(3)
    for r in spacer.runs:
        r.font.size = Pt(4)


def _new_card_table(doc: Document, col_widths_in: Sequence[float], rows: int = 1):
    table = doc.add_table(rows=rows, cols=len(col_widths_in))
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    _fix_table_geometry(table, col_widths_in)
    _set_child(
        table._tbl.tblPr,
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="nil"/><w:left w:val="nil"/><w:bottom w:val="nil"/>'
            '<w:right w:val="nil"/><w:insideH w:val="nil"/><w:insideV w:val="nil"/>'
            "</w:tblBorders>"
        ),
        _TBLPR_ORDER,
    )
    return table


def _tight_spacer(doc: Document, after_pt: float = 4.0) -> None:
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = Pt(after_pt)
    r = sp.add_run("")
    r.font.size = Pt(2)


def _cell_text(cell, text: str, size: float, color: RGBColor, bold: bool = False,
               italic: bool = False, align=WD_ALIGN_PARAGRAPH.LEFT, first: bool = True,
               after_pt: float = 0.0, spacing_pt: Optional[float] = None, keep_next: bool = False):
    p = cell.paragraphs[0] if first else cell.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(after_pt)
    p.paragraph_format.keep_with_next = keep_next
    r = p.add_run(_sanitize_plain_cell(text))
    _style_run(r, size, color, bold=bold, italic=italic, spacing_pt=spacing_pt)
    return p


def _add_title_banner(
    doc: Document,
    eyebrow: str,
    title: str,
    subtitle: str,
    meta_rows: Sequence[Tuple[str, str]],
    kpis: Sequence[Tuple[str, str]] = (),
) -> None:
    """Cabecera editorial: banner grafito con franja pizarra, tira de metadatos y tarjetas KPI."""
    stripe_w = 0.10
    table = _new_card_table(doc, (stripe_w, COLUMN_WIDTH_IN - stripe_w))
    _row_flags(table.rows[0])
    stripe, body = table.rows[0].cells
    _set_cell_shading(stripe, SLATE_HEX)
    _set_cell_shading(body, CHARCOAL_HEX)
    _set_cell_margins(stripe, 0, 0, 0, 0)
    _set_cell_margins(body, top=150, bottom=140, left=170, right=150)
    _cell_text(body, eyebrow, 6.6, SLATE_LIGHT_RGB, bold=True, after_pt=4, spacing_pt=0.7, keep_next=True)
    _cell_text(body, title, 13.0, IVORY_RGB, bold=True, first=False, after_pt=4, keep_next=True)
    _cell_text(body, subtitle, 7.8, _rgb("EFEFD2"), first=False, after_pt=0)

    if meta_rows:
        table_m = _new_card_table(doc, (stripe_w * 0.6, 0.78, COLUMN_WIDTH_IN - stripe_w * 0.6 - 0.78), rows=len(meta_rows))
        for i, (label, value) in enumerate(meta_rows):
            row = table_m.rows[i]
            _row_flags(row)
            c0, c1, c2 = row.cells
            for c in (c0, c1, c2):
                _set_cell_shading(c, VELLUM_HEX)
                _set_cell_valign(c, "center")
                _set_cell_borders(c, bottom=(SILVER_HEX, 4) if i < len(meta_rows) - 1 else (SLATE_HEX, 8))
            _set_cell_borders(c0, left=None, bottom=(SILVER_HEX, 4) if i < len(meta_rows) - 1 else (SLATE_HEX, 8))
            _set_cell_shading(c0, SLATE_HEX)
            _set_cell_margins(c0, 0, 0, 0, 0)
            _set_cell_margins(c1, top=40, bottom=40, left=110, right=40)
            _set_cell_margins(c2, top=40, bottom=40, left=40, right=80)
            _cell_text(c1, label.upper(), 6.2, SLATE_DEEP_RGB, bold=True, spacing_pt=0.4)
            _cell_text(c2, value, 7.6, TEXT_DARK)
    _tight_spacer(doc, 5.0)

    if kpis:
        _add_kpi_cards(doc, kpis)


def _add_kpi_cards(doc: Document, kpis: Sequence[Tuple[str, str]]) -> None:
    """Tarjetas KPI en vitela con filete superior pizarra (tabla de texto plano)."""
    n = len(kpis)
    table = _new_card_table(doc, [COLUMN_WIDTH_IN / n] * n)
    _set_child(
        table._tbl.tblPr,
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="nil"/><w:left w:val="nil"/><w:bottom w:val="nil"/><w:right w:val="nil"/>'
            '<w:insideH w:val="nil"/>'
            '<w:insideV w:val="single" w:sz="24" w:space="0" w:color="FFFFFF"/>'
            "</w:tblBorders>"
        ),
        _TBLPR_ORDER,
    )
    _row_flags(table.rows[0])
    for idx, (value, label) in enumerate(kpis):
        cell = table.rows[0].cells[idx]
        _set_cell_shading(cell, VELLUM_HEX)
        _set_cell_margins(cell, top=70, bottom=70, left=90, right=60)
        _set_cell_borders(cell, top=(SLATE_HEX, 18), bottom=(SILVER_HEX, 4))
        _cell_text(cell, value, 11.0, CHARCOAL_RGB, bold=True, after_pt=1)
        _cell_text(cell, label, 6.4, MUTED_RGB, first=False)
    _tight_spacer(doc, 6.0)


def _add_callout(doc: Document, title: str, text: str, allow_split: bool = True) -> None:
    """Tarjeta de vitela con filete izquierdo pizarra para resúmenes y mensajes clave."""
    table = _new_card_table(doc, (COLUMN_WIDTH_IN,))
    if not allow_split:
        _row_flags(table.rows[0])
    cell = table.rows[0].cells[0]
    _set_cell_shading(cell, VELLUM_HEX)
    _set_cell_margins(cell, top=90, bottom=90, left=150, right=120)
    _set_cell_borders(cell, left=(SLATE_HEX, 30), top=(SILVER_HEX, 4), bottom=(SILVER_HEX, 4), right=(SILVER_HEX, 4))
    _cell_text(cell, title.upper(), 6.8, SLATE_DEEP_RGB, bold=True, after_pt=2.5, spacing_pt=0.6, keep_next=True)
    _cell_text(cell, text, 8.6, TEXT_DARK, first=False)
    _tight_spacer(doc, 5.0)


# ── Figuras ──
_CAPTION_RE = re.compile(r"^(Figura\s+[\w]+\.)\s*(.*)$", re.DOTALL)


def _add_single_column_figure(doc: Document, img_path: str, caption: str) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(5)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.paragraph_format.keep_together = True
    _para_borders(
        p_img,
        top=(SILVER_HEX, 4, 2), left=(SILVER_HEX, 4, 2), bottom=(SILVER_HEX, 4, 2), right=(SILVER_HEX, 4, 2),
    )
    p_img.add_run().add_picture(img_path, width=Inches(FIGURE_WIDTH_IN))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_cap.paragraph_format.space_before = Pt(1)
    p_cap.paragraph_format.space_after = Pt(6)
    p_cap.paragraph_format.keep_together = True
    p_cap.paragraph_format.left_indent = Inches(0.04)
    m = _CAPTION_RE.match(caption)
    if m:
        r_lbl = p_cap.add_run(m.group(1) + " ")
        _style_run(r_lbl, 7.8, SLATE_DEEP_RGB, bold=True)
        r_txt = p_cap.add_run(m.group(2))
        _style_run(r_txt, 7.8, MUTED_RGB, italic=True)
    else:
        r = p_cap.add_run(caption)
        _style_run(r, 7.8, MUTED_RGB, italic=True)


def _validate_docx_compliance(doc: Document) -> None:
    """Verifica que el documento cumpla 2 columnas continuas y tablas en texto plano."""
    for sec in doc.sections:
        cols = sec._sectPr.find(qn("w:cols"))
        if cols is None or cols.get(qn("w:num")) != "2":
            raise ValueError("Se violó la maquetación continua a dos columnas.")
    for tbl in doc.tables:
        if tbl._tbl.findall(f".//{{{M_NS}}}oMath"):
            raise ValueError("Se detectó una ecuación OMML dentro de una tabla.")
        for row in tbl.rows:
            for cell in row.cells:
                if "$" in cell.text:
                    raise ValueError(f"Se detectó delimitador '$' en celda de tabla: {cell.text}")


def generate_docx_report(
    dataset: NetworkDataset,
    current_result: SimulationResult,
    comparisons: Optional[List[ScenarioSummary]] = None,
    out_path: str = "reporte_simulacion.docx",
) -> str:
    """Genera un reporte Word (.docx) en español a dos columnas sin depender de Pandoc."""
    doc = _configure_two_column_document()
    cfg = current_result.config
    n_nodes, n_pipes, n_src, n_snk, total_len = dataset.graph.summary()
    comps = comparisons or []

    ff_res, est_rows = estimate_fmax_scenarios(dataset, cfg)
    cap_txt = f"{cfg.max_physical_utilization_pct:.0f}%" if cfg.max_physical_utilization_pct is not None else "Sin tope"

    _set_core_properties(
        doc,
        "Reporte Técnico de Simulación — Red de Alcantarillado Ciudad Bicentenario",
        "Reporte de simulación hidráulica y flujo máximo (Ford-Fulkerson)",
    )
    _configure_header_footer(doc, "Reporte de Simulación · Red de Alcantarillado")
    _add_title_banner(
        doc,
        eyebrow="UNIVERSIDAD DE CARTAGENA · REPORTE DE SIMULACIÓN",
        title="Reporte Técnico de Simulación — Red de Alcantarillado Ciudad Bicentenario",
        subtitle=(
            f"Escenario {cfg.scenario_id} · {cfg.scenario_name} · {cfg.intensity_mm_h:.1f} mm/h · "
            f"{cfg.duration_min:.0f} min de simulación"
        ),
        meta_rows=[
            ("Institución", "Universidad de Cartagena · Ingeniería de Sistemas"),
            ("Asignatura", "Estructuras de Datos"),
            ("Docente", DOCENTE),
            ("Autores", AUTHORS),
            ("Generado", datetime.now().strftime("%Y-%m-%d %H:%M")),
            ("Descarga final", f"PTAR Punta Canoa (nodo {', '.join(dataset.graph.sink_ids())})"),
        ],
        kpis=[
            (f"{ff_res.max_flow_m3s:.4f}", "F_max (m³/s) · Ford-Fulkerson"),
            (f"{current_result.peak_system_utilization_pct:.1f}%", f"Uso pico del sistema · tope {cap_txt}"),
            (f"{current_result.total_surface_flooding_m3:,.0f}", "Rebose superficial total (m³)"),
        ],
    )
    _add_callout(
        doc,
        "Lectura rápida",
        f"Con {n_nodes} vértices y {n_pipes} tuberías, el escenario {cfg.scenario_id} ({cfg.scenario_name}) "
        f"descarga {current_result.total_sink_discharge_m3:,.1f} m³ en la PTAR con un pico de "
        f"{current_result.peak_sink_discharge_m3s:.4f} m³/s; "
        f"{len(current_result.ever_overloaded_pipes)} tuberías superan el 100 % de su capacidad y el "
        f"error máximo de balance de masa es {current_result.max_mass_balance_error_m3:.1e} m³.",
    )

    _add_heading_1(doc, "1. Parámetros y Supuestos del Escenario")
    _add_bullet(
        doc,
        f"{n_nodes} vértices ({n_src} fuentes, {n_snk} sumidero) y {n_pipes} tuberías ({total_len:,.2f} m).",
        "Topología: ",
    )
    _add_bullet(
        doc,
        f"Escenario {cfg.scenario_id} — {cfg.scenario_name} ({cfg.intensity_mm_h:.1f} mm/h), "
        f"duración {cfg.duration_min:.0f} min (lluvia {cfg.storm_duration_min:.0f} min, paso {cfg.dt_min:.1f} min).",
        "Evento evaluado: ",
    )
    _add_bullet(
        doc,
        f"C = {dataset.basin.runoff_coefficient_c}, A = {dataset.basin.area_ha} ha, "
        f"factor de ingreso = {cfg.ingress_factor * 100:.1f}%, reparto fuentes = {cfg.source_distribution}, "
        f"caudal sanitario = {cfg.dry_weather_flow_per_source_m3s:.4f} m³/s/fuente.",
        "Cuenca y aportes: ",
    )
    interventions = cfg.interventions or {}
    if interventions:
        int_desc = ", ".join(
            f"{pid} (obst. {inv.obstruction_pct:.0f}%"
            + (f", D={inv.diameter_in_override:.0f} in" if inv.diameter_in_override is not None else "")
            + ")"
            for pid, inv in sorted(interventions.items())
        )
        _add_bullet(doc, int_desc, "Intervenciones activas: ")

    _add_heading_1(doc, "2. Ecuaciones del Modelo Hidráulico y Ford-Fulkerson")
    _add_body(doc, "Cada expresión se formula de manera independiente en formato OMML nativo a 8.5 pt:")
    for key, num in (
        ("rational", "1"), ("inflow", "2"), ("ford_fulkerson", "3"), ("admitted_flow", "4"),
        ("system_utilization", "5"), ("velocity", "6"), ("transit", "7"), ("utilization", "8"),
        ("mass_balance", "9"),
    ):
        _add_equation(doc, key, num)

    _add_heading_1(doc, "3. Resultados Globales y Conservación de Masa")
    _add_plain_table(
        doc,
        headers=("Indicador del sistema", "Valor obtenido"),
        rows=[
            ("Flujo máximo F_max (m3/s)", f"{current_result.system_max_flow_m3s:.5f}"),
            ("Corte mínimo (Ford-Fulkerson)", ", ".join(ff_res.min_cut_pipes) or "Ninguno"),
            ("Uso pico sistema (% F_max)", f"{current_result.peak_system_utilization_pct:.1f}% (tope {cap_txt})"),
            ("Volumen generado Racional (m3)", f"{current_result.total_inflow_m3:,.3f}"),
            ("Volumen admitido en red (m3)", f"{current_result.total_admitted_inflow_m3:,.3f}"),
            ("Rebose en entradas por tope (m3)", f"{current_result.total_inlet_overflow_m3:,.3f}"),
            ("Volumen descargado PTAR 31 (m3)", f"{current_result.total_sink_discharge_m3:,.3f}"),
            ("Caudal pico en PTAR 31 (m3/s)", f"{current_result.peak_sink_discharge_m3s:.4f}"),
            ("Volumen remanente pozos/tránsito (m3)", f"{current_result.final_residual_m3:,.3f}"),
            ("Rebose superficial total en vía (m3)", f"{current_result.total_surface_flooding_m3:,.3f}"),
            ("Error máximo balance de masa (m3)", f"{current_result.max_mass_balance_error_m3:.3e}"),
            ("Tuberías críticas (>75–100 %)", str(len(current_result.ever_near_capacity_pipes))),
            ("Tuberías sobrecargadas (>100 %)", str(len(current_result.ever_overloaded_pipes))),
        ],
        col_widths_in=(2.25, 1.15),
    )

    # Figuras 3.5 x 2.8 in
    _add_heading_1(doc, "4. Evolución Temporal, Saturación y Comparación Gráfica")
    with tempfile.TemporaryDirectory() as tmpdir:
        comp_for_fig = comps or [
            ScenarioSummary(
                scenario_id=cfg.scenario_id,
                condition=cfg.scenario_name,
                intensity_mm_h=cfg.intensity_mm_h,
                max_utilization_pct=max(current_result.peak_pipe_utilization.values(), default=0.0),
                most_critical_pipe="-",
                num_critical_pipes=len(current_result.ever_critical_pipes),
                num_overloaded_pipes=len(current_result.ever_overloaded_pipes),
                peak_sink_discharge_m3s=current_result.peak_sink_discharge_m3s,
                total_inflow_m3=current_result.total_inflow_m3,
                total_sink_discharge_m3=current_result.total_sink_discharge_m3,
                max_stored_surcharge_m3=max((s.total_manhole_storage_m3 for s in current_result.snapshots), default=0.0),
                mass_balance_error_m3=current_result.max_mass_balance_error_m3,
                result=current_result,
                max_demand_ratio_pct=max(current_result.peak_pipe_demand_ratio.values(), default=0.0),
                total_surface_flooding_m3=current_result.total_surface_flooding_m3,
                num_near_capacity_pipes=len(current_result.ever_near_capacity_pipes),
                system_max_flow_m3s=current_result.system_max_flow_m3s,
                peak_system_utilization_pct=current_result.peak_system_utilization_pct,
                peak_system_demand_ratio_pct=current_result.peak_system_demand_ratio_pct,
                total_admitted_inflow_m3=current_result.total_admitted_inflow_m3,
                total_inlet_overflow_m3=current_result.total_inlet_overflow_m3,
            )
        ]
        fig_paths = generate_single_column_figures(current_result, comp_for_fig, tmpdir)
        fig4_path = generate_max_flow_figure(ff_res, est_rows, tmpdir)
        _add_single_column_figure(doc, fig_paths[0], "Figura 1. Balance temporal de entrada, admisión y descarga en PTAR Punta Canoa.")
        _add_single_column_figure(doc, fig_paths[1], "Figura 2. Evolución porcentual de las cinco tuberías más exigidas con tope físico.")
        if len(comp_for_fig) > 1:
            _add_single_column_figure(doc, fig_paths[2], "Figura 3. Comparación de tuberías críticas y sobrecargadas por escenario.")
        _add_single_column_figure(doc, fig4_path, "Figura 4. Curva de saturación por % de F_max (Ford-Fulkerson) y meseta de rebose.")

    _add_heading_1(doc, "5. Estimaciones y Simulaciones por % de F_max (Ford-Fulkerson)")
    _add_plain_table(
        doc,
        headers=("% Fmax", "Q req", "Q adm", "Uso Sis.", "Máx Tub.", "Rebose m3", "Estado"),
        rows=[
            (
                f"{r.target_fmax_pct:.0f}%",
                f"{r.requested_flow_m3s:.4f}",
                f"{r.admitted_flow_m3s:.4f}",
                f"{r.system_utilization_pct:.1f}%",
                f"{r.max_pipe_utilization_pct:.1f}%",
                f"{r.total_surface_flooding_m3:,.1f}",
                r.state_label,
            )
            for r in est_rows
        ],
        col_widths_in=(0.42, 0.44, 0.44, 0.48, 0.48, 0.56, 0.69),
        font_pt=6.4,
        state_col=6,
        state_hex=[_fmax_state_hex(r.state_label) for r in est_rows],
    )

    _add_heading_1(doc, "6. Top 20 Tuberías por Utilización Pico")
    eff_qmax_map = {
        p.pipe_id: resolve_pipe_hydraulics(p, interventions.get(p.pipe_id))[0]
        for p in dataset.graph.pipes()
    }
    ranked = rank_critical_pipes(
        dataset.graph,
        current_result.peak_pipe_flow,
        current_result.peak_pipe_utilization,
        pipe_qmax_overrides=eff_qmax_map,
        pipe_demand_ratios_pct=current_result.peak_pipe_demand_ratio,
        pipe_excess_flows_m3s={
            pid: max(0.0, current_result.peak_pipe_demand_flow.get(pid, 0.0) - eff_qmax_map[pid])
            for pid in eff_qmax_map
        },
    )
    _add_plain_table(
        doc,
        headers=("#", "Tub.", "Tramo", "Q cond.", "Q max", "Util (%)", "Estado"),
        rows=[
            (
                r.rank,
                r.pipe_id,
                f"{r.from_node}->{r.to_node}",
                f"{r.flow_m3s:.4f}",
                f"{r.q_max_m3s:.4f}",
                f"{r.utilization_pct:.1f}%",
                r.category.label,
            )
            for r in ranked[:20]
        ],
        col_widths_in=(0.24, 0.36, 0.52, 0.44, 0.44, 0.52, 0.99),
        font_pt=6.4,
        keep_together=False,
        state_col=6,
        state_hex=[RF07_HEX[r.category.tier_index] for r in ranked[:20]],
    )

    if comps:
        _add_heading_1(doc, "7. Comparación Multiescenario")
        _add_plain_table(
            doc,
            headers=("Esc.", "mm/h", "Sis%", "Tub%", "Crít.", ">100", "Rebose m3"),
            rows=[
                (
                    f"E{s.scenario_id}",
                    f"{s.intensity_mm_h:.0f}",
                    f"{s.peak_system_utilization_pct:.1f}%",
                    f"{s.max_utilization_pct:.1f}%",
                    s.most_critical_pipe,
                    s.num_overloaded_pipes,
                    f"{s.total_surface_flooding_m3:,.1f}",
                )
                for s in comps
            ],
            col_widths_in=(0.32, 0.38, 0.44, 0.44, 0.40, 0.38, 1.04),
            font_pt=6.8,
        )

    _validate_docx_compliance(doc)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    doc.save(out_path)
    return os.path.abspath(out_path)


def _add_screenshot_if_exists(doc: Document, filename: str, caption: str) -> None:
    """Incrusta un screenshot de docs/screenshots/ ajustado a una columna (3.45 in)."""
    shots_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "docs", "screenshots")
    )
    img_path = os.path.join(shots_dir, filename)
    if os.path.isfile(img_path):
        _add_single_column_figure(doc, img_path, caption)


def generate_technical_document_docx(
    dataset: NetworkDataset,
    comparisons: List[ScenarioSummary],
    out_path: str = "docs/DOCUMENTO_TECNICO.docx",
) -> str:
    """Genera el Documento Técnico definitivo en Word (.docx) a dos columnas con capturas y Anexos A-D."""
    doc = _configure_two_column_document()
    if not comparisons:
        from .comparison import compare_all_scenarios
        from .models import SimulationConfig

        comparisons = compare_all_scenarios(
            dataset,
            SimulationConfig(scenario_id=3, scenario_name="Moderate rain", intensity_mm_h=30.0),
        )
    base_res = comparisons[2].result if len(comparisons) > 2 else comparisons[0].result
    n_nodes, n_pipes, n_src, n_snk, total_len = dataset.graph.summary()

    ff_res_tech, est_rows_tech = estimate_fmax_scenarios(dataset, base_res.config)

    _set_core_properties(
        doc,
        "Simulación y Visualización del Comportamiento del Flujo en la Red de Alcantarillado de Ciudad Bicentenario",
        "Documento técnico del proyecto final de Estructuras de Datos",
    )
    _configure_header_footer(doc, "Documento Técnico · Ciudad Bicentenario")
    _add_title_banner(
        doc,
        eyebrow="UNIVERSIDAD DE CARTAGENA · DOCUMENTO TÉCNICO",
        title="Simulación y Visualización del Comportamiento del Flujo en la Red de Alcantarillado de Ciudad Bicentenario",
        subtitle="Proyecto final · Grafos dirigidos, Ford-Fulkerson y simulación hidráulica discreto-temporal 2D + 3D",
        meta_rows=[
            ("Institución", "Universidad de Cartagena · Ingeniería de Sistemas"),
            ("Asignatura", "Estructuras de Datos"),
            ("Docente", DOCENTE),
            ("Autores", AUTHORS),
            ("Caso de estudio", "Ciudad Bicentenario (PTAR Punta Canoa, nodo 31)"),
        ],
        kpis=[
            (f"{n_nodes} · {n_pipes}", "Vértices · tuberías del grafo"),
            (f"{ff_res_tech.max_flow_m3s:.5f}", "F_max (m³/s) · Ford-Fulkerson"),
            (f"{TEST_COUNT} / {TEST_COUNT}", "Pruebas unitarias OK"),
        ],
    )

    _add_callout(
        doc,
        "Resumen",
        "Este trabajo presenta el diseño e implementación en Python de una aplicación de escritorio "
        "para modelar, simular en el tiempo y visualizar mediante escala de colores el comportamiento "
        "de la red de alcantarillado del Macroproyecto Ciudad Bicentenario hasta su descarga en la PTAR "
        "de Punta Canoa (nodo 31). La red se representa mediante un grafo dirigido propio de 46 vértices "
        "y 59 aristas (19,163.57 m) sin delegar las estructuras obligatorias en librerías externas. "
        "El motor discreto-temporal gestiona sub-pasos continuos con una cola de prioridad Min-Heap, "
        "almacena el historial completo en una lista doblemente enlazada, modela pozos finitos (4.0 m³) "
        "con rebose superficial y recesión transitoria de charcos (τ = 18.0 min), y conserva exactamente "
        "la masa (~10^-9 m³), incorporando visualización hidráulica 3D nativa sobre QPainter (cuenca orbital "
        "y corte longitudinal por tramo), intervenciones en vivo, trazabilidad por fuente, recorrido guiado "
        "y generación automática de reportes.",
    )

    _add_heading_1(doc, "1. Introducción y Cobertura de Requisitos")
    _add_body(
        doc,
        "El crecimiento urbano de Ciudad Bicentenario en Cartagena de Indias exige analizar cómo "
        "responden sus colectores ante diferentes intensidades de lluvia y eventuales ingresos pluviales. "
        "Desde el enfoque de Estructuras de Datos, el sistema constituye un grafo acíclico dirigido (DAG) "
        "donde las alcantarillas fuente aportan caudal hacia pozos de inspección intermedios y confluyen "
        "en un único sumidero terminal (PTAR 31).",
    )
    _add_body(
        doc,
        f"A partir de los datos suministrados en DataSetBicentenario.xlsx (y paridad en CSV), la red comprende {n_nodes} "
        f"vértices ({n_src} fuentes: {', '.join(dataset.graph.source_ids())}; {n_nodes - n_src - n_snk} pozos; y {n_snk} sumidero: "
        f"nodo {', '.join(dataset.graph.sink_ids())}) y {n_pipes} tuberías con diámetros entre 8 y 20 pulgadas, "
        "cubriendo integralmente los requisitos RF01–RF12 de la guía y las capacidades de Nivel Avanzado (5.0).",
    )
    _add_screenshot_if_exists(
        doc,
        "00_vista_general.png",
        "Figura 1. Vista general de la interfaz en operación activa (Escenario 3, t = 35.0 min, modo Instantáneo).",
    )

    _add_heading_1(doc, "2. Arquitectura Modular y Estructuras de Datos")
    _add_body(
        doc,
        "El sistema se organiza en paquetes desacoplados: src/data_structures/ (estructuras propias), "
        "src/io/ (ingesta dual Excel/CSV y exportación), src/algorithms/ (recorridos BFS/DFS, flujo máximo Ford-Fulkerson, trazado y análisis), "
        "src/simulation/ (motor hidráulico, estimador por % de F_max, comparación y exportadores) y src/gui/ (interfaz PySide6 modular: "
        "state.py, theme.py, icons.py, widgets.py, workers.py, canvas/, view3d/ [Basin3DWidget, PipeInspector3DWidget, "
        "elevation.py, projection.py] y panels/: top_bar, controls_panel, center_panel, "
        "inspector_panel, critical_panel, charts_panel, comparison_panel, max_flow_panel y tour_overlay).",
    )
    _add_plain_table(
        doc,
        headers=("Estructura", "Implementación", "Uso en el sistema"),
        rows=[
            ("Grafo Dirigido", "DirectedGraph", "Topología de 46 nodos y 59 tuberías"),
            ("Lista Adyacencia", "LinkedList doble", "Conexiones salientes y entrantes"),
            ("Cola FIFO", "Queue sobre lista", "BFS, trazado y orden topológico"),
            ("Cola Prioridad", "Min-Heap binario", "Eventos de tránsito y ranking crítico"),
            ("Pila LIFO", "Stack sobre lista", "DFS iterativo y caminos a PTAR 31"),
            ("Tabla Hash", "Encadenamiento", "Consultas O(1) por ID y visitados"),
            ("Lista Enlazada", "LinkedList doble", "Historial temporal de instantáneas"),
        ],
        col_widths_in=(0.98, 1.12, 1.45),
        font_pt=7.2,
    )

    _add_heading_1(doc, "3. Algoritmos y Análisis Avanzado de Red")
    _add_bullet(
        doc,
        "Recorrido en amplitud (Queue + HashTable) con animación paso a paso y visor en vivo de la Cola (FRENTE -> FINAL).",
        "BFS animado con Queue: ",
    )
    _add_screenshot_if_exists(
        doc,
        "02_1a_bfs_queue.png",
        "Figura 2. Animación BFS paso a paso con visor en vivo de la Cola (Queue) y ruta resaltada.",
    )
    _add_bullet(
        doc,
        "Recorrido en profundidad iterativo (Stack) con visor en vivo de la Pila y seguimiento de backtracking.",
        "DFS animado con Stack: ",
    )
    _add_screenshot_if_exists(
        doc,
        "02_1b_dfs_stack.png",
        "Figura 3. Animación DFS paso a paso con visor en vivo de la Pila (Stack) y backtracking.",
    )
    _add_bullet(
        doc,
        "Algoritmo de Kahn que confirma la ausencia de ciclos (46/46 nodos) y ordena la propagación topológica.",
        "Orden Topológico (DAG): ",
    )
    _add_bullet(
        doc,
        "Trazado dirigido aguas arriba/abajo y modo Aislar cuenca para enfocar la subcuenca tributaria de cualquier nodo o tramo.",
        "Trazado y aislamiento de cuenca: ",
    )
    _add_screenshot_if_exists(
        doc,
        "02_2_aguas_arriba_aislar.png",
        "Figura 4. Trazado Aguas arriba desde el nodo K con Aislar cuenca activado.",
    )
    _add_bullet(
        doc,
        "Al obstruir una tubería al 100 %, find_isolated_from_sinks() ejecuta BFS inverso desde la PTAR 31 para marcar vértices y tramos desconectados.",
        "Detección de nodos desconectados: ",
    )
    _add_screenshot_if_exists(
        doc,
        "02_3_nodos_desconectados.png",
        "Figura 5. Cierre total (100 %) de P29 en t = 40.0 min identificando el subgrafo aislado de PTAR 31.",
    )
    _add_bullet(
        doc,
        "compute_source_attribution() calcula el aporte porcentual de las 8 fuentes (F1..F27) en cualquier nodo o tubería, visualizado como barra apilada en el Inspector.",
        "Composición por fuente aportante: ",
    )
    _add_screenshot_if_exists(
        doc,
        "02_4_composicion_fuentes.png",
        "Figura 6. Barra apilada de composición porcentual por fuente aportante en el nodo confluente 30.",
    )
    _add_bullet(
        doc,
        "classify_overload_persistence() cuantifica los minutos acumulados con utilización > 100 % y rank_critical_pipes() ordena el listado en Tuberías Críticas.",
        "Persistencia de sobrecarga y ranking: ",
    )
    _add_screenshot_if_exists(
        doc,
        "02_5_persistencia_sobrecarga.png",
        "Figura 7. Pestaña Críticas mostrando tramos ordenados y minutos acumulados en sobrecarga (Escenario 5).",
    )
    _add_bullet(
        doc,
        "ford_fulkerson_max_flow() (Edmonds-Karp con Queue, HashTable, LinkedList y Stack) calcula el flujo máximo del sistema (F_max = 0.35915 m³/s) y su corte mínimo (P28, P3, P43, P53), evaluando el % de uso del sistema frente a F_max hasta el tope físico (120 %).",
        "Flujo Máximo Ford-Fulkerson y estimaciones por % de F_max: ",
    )
    _add_screenshot_if_exists(
        doc,
        "02_6_ford_fulkerson_estimacion.png",
        "Figura 7b. Pestaña Flujo Máx. (FF) con corte mínimo, tabla de estimaciones y curva de saturación con meseta en 120 %.",
    )

    _add_heading_1(doc, "4. Modelo Matemático y Motor Hidráulico Avanzado")
    _add_body(
        doc,
        f"Para la cuenca de drenaje (C = {dataset.basin.runoff_coefficient_c}, A = {dataset.basin.area_ha} ha), "
        "el aporte pluvial teórico se estima con el Método Racional:",
    )
    _add_equation(doc, "rational", "1")
    _add_body(
        doc,
        "El caudal efectivo generado por las fuentes aplica por defecto el 100 % del Método Racional "
        "(f_ing = 1.0 y Q_san = 0.0 m³/s, con presets de calibración a F_max y sensibilidad en interfaz):",
    )
    _add_equation(doc, "inflow", "2")
    _add_body(
        doc,
        "Sobre la red de capacidades de Manning, el algoritmo de Ford-Fulkerson determina el flujo máximo "
        "del sistema F_max = 0.35915 m³/s (corte mínimo: P28, P3, P43, P53); cada fuente admite localmente "
        "hasta (U_tope/100)·Q_max,fuente (0.59427 m³/s en conjunto al 120 %) mientras el porcentaje de uso "
        "del sistema respecto a F_max y el de cada tubería se acotan al tope físico U_tope antes de rebosar:",
    )
    _add_equation(doc, "ford_fulkerson", "3")
    _add_equation(doc, "admitted_flow", "4")
    _add_equation(doc, "system_utilization", "5")
    _add_body(
        doc,
        "Las capacidades máximas suministradas provienen de Manning a tubo lleno, a partir de las cuales "
        "se calculan la velocidad de referencia y el tiempo de tránsito continuo por tubería:",
    )
    _add_equation(doc, "manning", "6")
    _add_equation(doc, "velocity", "7")
    _add_equation(doc, "transit", "8")
    _add_body(
        doc,
        "Con integración en sub-pasos continuos (<= 10 s) y cola de prioridad de eventos (_TransitEvent), "
        "se evalúa el porcentaje de utilización recalculado y acotado al tope físico de rebose:",
    )
    _add_equation(doc, "utilization", "9")
    _add_body(
        doc,
        "Cuando la demanda supera el tope físico (120 % por defecto), no ingresa más agua al sistema, el "
        "porcentaje de uso se estabiliza en el tope y el volumen excedente pasa a rebose superficial en vía "
        "con conservación exacta de masa (P57 = 12\" según DataSetBicentenario.xlsx):",
    )
    _add_equation(doc, "mass_balance", "10")

    _add_bullet(
        doc,
        "La PriorityQueue de eventos de tránsito evita el teletransporte del agua en tramos cortos y garantiza 0.0000 % de variación al cambiar el paso de reporte Δt.",
        "Sub-pasos continuos con PriorityQueue: ",
    )
    _add_screenshot_if_exists(
        doc,
        "01_1_subpasos_transit.png",
        "Figura 8. Telemetría continua en t = 35.0 min (Escenario 3) con balance de masa exacto.",
    )
    _add_bullet(
        doc,
        "Cada pozo retiene hasta 4.0 m³ antes de derivar el excedente a surface_flooding_m3 manteniendo error de balance ~10^-9 m³.",
        "Almacenamiento finito en pozos + rebose: ",
    )
    _add_screenshot_if_exists(
        doc,
        "01_2_almacenamiento_rebose.png",
        "Figura 9. Inspector en Escenario 5 (t = 45.0 min) mostrando pozo lleno (4.000 m³) y rebose superficial.",
    )
    _add_bullet(
        doc,
        "PipeIntervention permite obstruir (0–100 %) o cambiar el diámetro comercial (6\"–48\") recalculando Manning (Q ~ D^(8/3), V ~ D^(2/3)) y comparando hidrograma Antes vs. Después.",
        "Intervenciones en vivo (PipeIntervention): ",
    )
    _add_screenshot_if_exists(
        doc,
        "01_3a_intervencion_mapa.png",
        "Figura 10. Tubería P29 intervenida al 80 % de obstrucción en t = 40.0 min con marcador visual en el plano.",
    )
    _add_screenshot_if_exists(
        doc,
        "01_3b_antes_despues.png",
        "Figura 11. Hidrograma comparativo Antes vs. Después tras la intervención en vivo sobre P29.",
    )
    _add_bullet(
        doc,
        "Permite alternar en vivo bifurcación (Proporcional / Equitativa), reparto entre fuentes (Por capacidad / Uniforme 1/8), perfiles de carga pluvial (Lluvia real (100%) y Calibrar a F_max) y el escenario extra Demanda calibrada (% F_max).",
        "Reglas configurables desde la GUI: ",
    )
    _add_screenshot_if_exists(
        doc,
        "01_4_reglas_gui.png",
        "Figura 12. Panel de controles con reglas configurables y calibración automática Calibrar a F_max activos.",
    )

    _add_heading_1(doc, "5. Interfaz Gráfica y Visualización Cartográfica")
    _add_bullet(
        doc,
        "Vistas Instantáneo O(t), Pico Máximo y Minutos en Sobrecarga (0–duración total) sin esperar al final de la animación.",
        "3 Modos cartográficos: ",
    )
    _add_screenshot_if_exists(
        doc,
        "03_1a_modo_instantaneo.png",
        "Figura 13. Modo cartográfico Instantáneo O(t) en Escenario 5 (t = 45.0 min).",
    )
    _add_screenshot_if_exists(
        doc,
        "03_1b_modo_pico.png",
        "Figura 14. Modo cartográfico Pico Máximo (envolvente global 0–90 min).",
    )
    _add_screenshot_if_exists(
        doc,
        "03_1c_modo_sobrecarga.png",
        "Figura 15. Modo cartográfico Minutos en Sobrecarga (> 100 %).",
    )
    _add_bullet(
        doc,
        "Pulsos de flujo proporcionales a la velocidad de Manning, anillos concéntricos de almacenamiento/rebose (_draw_flood_rings), zoom en cursor, paneo, tooltips, placas sin colisión y layout topológico automático.",
        "Lienzo NetworkCanvas avanzado: ",
    )
    _add_screenshot_if_exists(
        doc,
        "03_2_canvas_zoom_rebose.png",
        "Figura 16. Detalle con zoom (185 %) en t = 45.0 min mostrando anillos concéntricos de rebose y etiquetas sin colisión.",
    )
    _add_bullet(
        doc,
        "TemporalChartsPanel ofrece hidrograma con doble eje Y twinx() (Entrada/Rebose vs. PTAR 31), escala symlog adaptativa, blitting en cursores y perfil longitudinal Q vs Qmax hasta PTAR 31.",
        "Gráficas avanzadas (charts_panel.py): ",
    )
    _add_screenshot_if_exists(
        doc,
        "03_3a_hidrograma_twinx.png",
        "Figura 17. Hidrograma con doble eje Y (twinx) y gráfico de utilización en escala symlog.",
    )
    _add_screenshot_if_exists(
        doc,
        "03_3b_perfil_longitudinal.png",
        "Figura 18. Perfil longitudinal Q vs Qmax hasta la PTAR Punta Canoa (Nodo 31).",
    )
    _add_bullet(
        doc,
        "Presentación interactiva en 4 paradas por escenario con cámara enfocada automáticamente y métricas reales de los snapshots.",
        "Recorrido Guiado (Guía Esc. N · 4 Hallazgos): ",
    )
    _add_screenshot_if_exists(
        doc,
        "03_4_recorrido_guiado.png",
        "Figura 19. Recorrido Guiado activo con tarjeta flotante de hallazgos y enfoque automático de cámara.",
    )
    _add_bullet(
        doc,
        "Adaptación automática en 3 tamaños (wide/medium/compact), comparativa global de 5 escenarios, atajos de teclado (Espacio, Flechas, Home, Ctrl+F, Esc) y diálogo de supuestos.",
        "UI responsiva, comparación y atajos: ",
    )
    _add_screenshot_if_exists(
        doc,
        "03_5a_comparacion_escenarios.png",
        "Figura 20. Pestaña Comparación con tabla completa y curvas comparativas de los 5 escenarios.",
    )
    _add_screenshot_if_exists(
        doc,
        "03_5b_ui_compacta.png",
        "Figura 21. Interfaz adaptada en modo compacto (900x700) con exclusividad de paneles laterales.",
    )

    _add_heading_2(doc, "5.1 Visualización Hidráulica 3D Nativa (src/gui/view3d/)")
    _add_body(
        doc,
        "Como componente sobresaliente de visualización, la aplicación incorpora un motor 3D orbital nativo "
        "implementado en QPainter puro sobre PySide6 (sin dependencias OpenGL externas), determinista en "
        "cualquier equipo Windows y validado en modo headless. Al no contar con levantamiento topográfico en "
        "el Excel, elevation.py infiere las cotas de solera mediante Bellman-Ford inverso multi-sumidero "
        "(z = 0 en PTAR 31, guardia automática % vs m/m e IDW k=3 para nodos aislados) y construye una malla "
        "de 10x10 celdas con sombreado direccional (hillshading) y Z-sorting por pintor.",
    )
    _add_bullet(
        doc,
        "Basin3DWidget integra cámara orbital (yaw, pitch, zoom, paneo), controles de opacidad de suelo (0%/45%/100%) y Escala Z (1x/3x/5x), fustes verticales de pozos 3D, tanque cilíndrico de la PTAR Punta Canoa, columnas piezométricas, línea de gradiente hidráulico (HGL), partículas 3D de flujo según velocidad de Manning y charcos superficiales con recesión post-tormenta (active_surface_ponding_m3, τ = 18.0 min).",
        "Escena 3D orbital de cuenca (2D | 3D): ",
    )
    _add_screenshot_if_exists(
        doc,
        "03_6a_vista_3d_cuenca.png",
        "Figura 22. Vista 3D de la cuenca (Escenario 3, t = 40.0 min) con hillshading, pozos 3D, línea piezométrica HGL, partículas de flujo, charcos y tanque PTAR 31.",
    )
    _add_bullet(
        doc,
        "Picking bidireccional 2D<->3D y proyección directa en el espacio tridimensional de los recorridos BFS/DFS animados y del corte mínimo de Ford-Fulkerson (P28, P3, P43, P53).",
        "Algoritmos y corte mínimo en 3D: ",
    )
    _add_screenshot_if_exists(
        doc,
        "03_6b_vista_3d_algoritmos.png",
        "Figura 23. Resaltado en 3D del corte mínimo de Ford-Fulkerson (P28, P3, P43, P53) y rutas saturadas hacia PTAR 31.",
    )
    _add_bullet(
        doc,
        "PipeInspector3DWidget incrustado en el Inspector muestra el corte longitudinal inclinado del tramo seleccionado, la lámina de agua proporcional a la utilización, depósitos de obstrucción parcial y el tapón físico con represamiento aguas arriba ante un cierre del 100 %.",
        "Visor 3D de corte longitudinal por tramo: ",
    )
    _add_screenshot_if_exists(
        doc,
        "03_6c_visor_3d_tramo.png",
        "Figura 24. Visor 3D de tramo en el Inspector mostrando cierre al 100 % de P29 con tapón físico y represamiento aguas arriba.",
    )

    _add_heading_1(doc, "6. Resultados, Estimaciones F_max y Comparación Multiescenario")
    _add_body(
        doc,
        "La simulación ejecutada durante 90 min (lluvia uniforme de 60 min, paso de 1 min, f_ing = 100 %, "
        "admisión local por fuente hasta tope = 120 % (0.59427 m³/s) con referencia Ford-Fulkerson F_max = 0.35915 m³/s, "
        "reparto por capacidad y Q_san = 0.0 m³/s) evidencia la estabilización al 120 % en fuentes y cuellos de E2–E5:",
    )
    _add_plain_table(
        doc,
        headers=("Esc.", "Condición", "mm/h", "Sis%", "Tub%", "Crít.", ">100", "PTAR"),
        rows=[
            (
                f"E{s.scenario_id}",
                s.condition,
                f"{s.intensity_mm_h:.0f}",
                f"{s.peak_system_utilization_pct:.1f}",
                f"{s.max_utilization_pct:.1f}",
                s.most_critical_pipe,
                s.num_overloaded_pipes,
                f"{s.peak_sink_discharge_m3s:.3f}",
            )
            for s in comparisons
        ],
        col_widths_in=(0.28, 0.72, 0.34, 0.38, 0.40, 0.36, 0.36, 0.44),
        font_pt=6.6,
    )

    _add_body(
        doc,
        "Adicionalmente, la estimación parametrizada respecto a F_max muestra el tránsito desde carga parcial "
        "hasta la meseta plana del 120 % donde deja de ingresar agua y todo incremento rebosa en superficie:",
    )
    _add_plain_table(
        doc,
        headers=("% Fmax", "Q req", "Q adm", "Sis%", "Tub%", "Rebose m3", "Estado"),
        rows=[
            (
                f"{r.target_fmax_pct:.0f}%",
                f"{r.requested_flow_m3s:.4f}",
                f"{r.admitted_flow_m3s:.4f}",
                f"{r.system_utilization_pct:.1f}%",
                f"{r.max_pipe_utilization_pct:.1f}%",
                f"{r.total_surface_flooding_m3:,.1f}",
                r.state_label,
            )
            for r in est_rows_tech
        ],
        col_widths_in=(0.42, 0.44, 0.44, 0.42, 0.42, 0.56, 0.78),
        font_pt=6.4,
        state_col=6,
        state_hex=[_fmax_state_hex(r.state_label) for r in est_rows_tech],
    )

    fig_dir = os.path.join(os.path.dirname(os.path.abspath(out_path)), "figuras")
    fig_paths = generate_single_column_figures(base_res, comparisons, fig_dir)
    fig4_tech = generate_max_flow_figure(ff_res_tech, est_rows_tech, fig_dir)
    _add_single_column_figure(doc, fig_paths[0], "Figura 25. Hidrograma de entrada, admisión acotada y descarga en PTAR 31 (Escenario 3).")
    _add_single_column_figure(doc, fig_paths[1], "Figura 26. Utilización temporal de las cinco tuberías más exigidas con tope físico (Escenario 3).")
    _add_single_column_figure(doc, fig_paths[2], "Figura 27. Comparativo de tuberías críticas y sobrecargadas entre los 5 escenarios.")
    _add_single_column_figure(doc, fig4_tech, "Figura 28. Curva de estimación por % de F_max (Ford-Fulkerson) y meseta al tope 120 %.")

    _add_heading_1(doc, "7. Datos, Reportes CLI y Validación (57 Pruebas)")
    _add_bullet(
        doc,
        "Carga validada desde Excel (.xlsx) y carpetas CSV con exportación completa mediante export_to_csv_dir().",
        "Carga dual .xlsx + .csv y exportación: ",
    )
    _add_screenshot_if_exists(
        doc,
        "04_1_carga_export_csv.png",
        "Figura 29. Evidencia de carga dual y exportación a archivos CSV normalizados.",
    )
    _add_bullet(
        doc,
        "Modos --report (Markdown + _tuberias.csv), --report-docx y --technical-docx en Word a dos columnas con OMML nativo sin Pandoc.",
        "Generación automática por CLI (main.py): ",
    )
    _add_screenshot_if_exists(
        doc,
        "04_2_cli_reportes.png",
        "Figura 30. Ejecución CLI de main.py generando reportes Markdown, CSV y DOCX nativos.",
    )
    _add_bullet(
        doc,
        "Batería automatizada de 57 pruebas unitarias en tests/ cubriendo estructuras de datos, cargador, algoritmos (BFS/DFS/Ford-Fulkerson), motor hidráulico (invariancia Δt, tope 120% por rebose, recesión de charcos, masa ~10^-10 m³), vista 3D, DOCX y GUI.",
        "Suite de 57 pruebas unitarias: ",
    )
    _add_screenshot_if_exists(
        doc,
        "04_3_tests_suite.png",
        "Figura 31. Ejecución completa de la suite de 57 pruebas unitarias con unittest (OK).",
    )

    _add_heading_1(doc, "8. Conclusiones, Limitaciones y Bibliografía")
    _add_bullet(doc, "El algoritmo Ford-Fulkerson fija el flujo máximo en F_max = 0.35915 m³/s (corte mínimo: P28, P3, P43, P53); al superar el tope de rebose (120 %), no entra más agua y el % de uso deja de crecer.")
    _add_bullet(doc, "Con admisión local al 120 % en entradas (0.59427 m³/s) y reparto por capacidad, los 10 tramos fuente y los cuellos internos (P25, P3, P23, P28) alcanzan el tope de saturación estabilizando la PTAR en 0.3078 m³/s.")
    _add_bullet(doc, "La arquitectura propia sin librerías externas de grafos permite auditar cada operación y ejecutar 90 pasos con sub-pasos continuos en menos de 90 ms.")
    _add_bullet(doc, "Limitación: el modelo no resuelve ecuaciones hidrodinámicas de Saint-Venant ni lámina libre; representa una abstracción volumétrica académica.")
    _add_bullet(doc, "Universidad de Cartagena — Ingeniería de Sistemas (Docente: Juan Carlos García Ojeda). Guía del Proyecto Final: Simulación y visualización del comportamiento del flujo en la red de alcantarillado de Ciudad Bicentenario. 2026.", "Ref. 1: ")
    _add_bullet(doc, "Fundación Mario Santo Domingo & UTB. Plano M-07B Infraestructura de Servicios Públicos — Red Alcantarillado Macroproyecto Ciudad del Bicentenario. 2012.", "Ref. 2: ")
    _add_bullet(doc, "Cormen, T. H., Leiserson, C. E., Rivest, R. L., & Stein, C. Introduction to Algorithms (4th ed.). MIT Press, 2022.", "Ref. 3: ")
    _add_bullet(doc, "Chow, V. T., Maidment, D. R., & Mays, L. W. Hidrología Aplicada. McGraw-Hill.", "Ref. 4: ")

    _add_heading_1(doc, "Anexo A. Complejidad de Estructuras Propias")
    _add_plain_table(
        doc,
        headers=("Componente", "Operación clave", "Complejidad"),
        rows=[
            ("HashTable", "put / get / contains", "O(1) promedio"),
            ("LinkedList", "append / prepend / pop", "O(1)"),
            ("Queue / Stack", "enqueue / dequeue / push", "O(1)"),
            ("PriorityQueue", "push / pop evento", "O(log n)"),
            ("BFS / DFS", "Recorrido completo", "O(V + E)"),
        ],
        col_widths_in=(1.05, 1.45, 0.90),
        font_pt=7.0,
    )

    _add_heading_1(doc, "Anexo B. Inventario de Tuberías (P1–P59)")
    _add_plain_table(
        doc,
        headers=("Tub.", "Tramo", "D(in)", "L(m)", "Qmax", "t(min)"),
        rows=[
            (
                p.pipe_id,
                f"{p.from_node}->{p.to_node}",
                f"{p.diameter_in:.0f}",
                f"{p.length_m:.1f}",
                f"{p.q_max_m3s:.4f}",
                f"{p.transit_time_min:.2f}",
            )
            for p in sorted(dataset.graph.pipes(), key=_pipe_sort_key)
        ],
        col_widths_in=(0.42, 0.70, 0.46, 0.60, 0.66, 0.62),
        font_pt=6.6,
        keep_together=False,
    )

    _add_heading_1(doc, "Anexo C. Resultados Detallados por Escenario")
    _add_plain_table(
        doc,
        headers=("Esc.", "Iny.(m3)", "PTAR(m3)", "Reb.(m3)", "Err.Masa"),
        rows=[
            (
                f"E{s.scenario_id}",
                f"{s.total_inflow_m3:,.1f}",
                f"{s.total_sink_discharge_m3:,.1f}",
                f"{s.total_surface_flooding_m3:,.1f}",
                f"{s.mass_balance_error_m3:.2e}",
            )
            for s in comparisons
        ],
        col_widths_in=(0.42, 0.76, 0.76, 0.76, 0.70),
        font_pt=6.8,
    )

    _add_heading_1(doc, "Anexo D. Evidencias de Validación y Ejecución")
    _add_body(
        doc,
        "Comandos reproducibles en cualquier equipo con Python 3.11+ y dependencias de requirements.txt: "
        "(1) python main.py para abrir la interfaz gráfica interactiva; "
        "(2) python -m unittest discover -s tests -v para ejecutar la batería de pruebas; "
        "(3) python main.py --technical-docx docs/DOCUMENTO_TECNICO.docx para regenerar este entregable.",
    )

    _validate_docx_compliance(doc)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    doc.save(out_path)
    return os.path.abspath(out_path)
