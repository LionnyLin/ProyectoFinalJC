# Elaborado por:
# DANIEL ESTEBAN BORRE CARO - 0222510016
# LIONNY LIN LI - 0222510050
# MARIA ALEJANDRA RAMOS NAIZIR - 0222510006

"""Generador puro en Python de reportes y documentos técnicos en Word (.docx).

Cumple estrictamente:
- Diseño continuo a dos columnas en todo el documento (incluidos Bibliografía y Anexos A-D).
- Ecuaciones nativas Word OMML centradas y escaladas a 8.5 pt (sin bloques multilínea).
- Tablas con encabezados y celdas exclusivamente en texto plano (cero OMML y cero '$').
- Figuras Python/Matplotlib dimensionadas a una columna (3.5 x 2.8 in).
- Cero dependencias de Pandoc en tiempo de ejecución.
"""

from datetime import datetime
import os
import tempfile
from typing import Iterable, List, Optional, Sequence

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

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

PLUM_HEX = "3B153A"
ZEBRA_HEX = "F6EEF6"
BORDER_HEX = "C9B3C8"
TEXT_DARK = RGBColor(0x1E, 0x1B, 0x24)
PLUM_RGB = RGBColor(0x3B, 0x15, 0x3A)
MUTED_RGB = RGBColor(0x5A, 0x4A, 0x59)


def _configure_two_column_document() -> Document:
    """Crea un Document configurado en hoja Carta con diseño continuo a dos columnas."""
    doc = Document()

    sec = doc.sections[0]
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11.0)
    sec.top_margin = Inches(0.60)
    sec.bottom_margin = Inches(0.60)
    sec.left_margin = Inches(0.55)
    sec.right_margin = Inches(0.55)

    sect_pr = sec._sectPr
    cols = sect_pr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        sect_pr.append(cols)
    cols.set(qn("w:num"), "2")
    cols.set(qn("w:space"), "432")  # 0.30 in -> ancho por columna = 3.55 in
    cols.set(qn("w:equalWidth"), "1")

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(9.0)
    normal.font.color.rgb = TEXT_DARK
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(3.5)
    normal.paragraph_format.line_spacing = 1.08

    return doc


def _add_heading_1(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(10.5)
    r.font.color.rgb = PLUM_RGB
    # Línea inferior sutil bajo el título de sección
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="2" w:color="{PLUM_HEX}"/></w:pBdr>')
    pPr.append(pBdr)


def _add_heading_2(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(9.5)
    r.font.color.rgb = PLUM_RGB


def _add_body(doc: Document, text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.size = Pt(9.0)
    r = p.add_run(text)
    r.font.size = Pt(9.0)


def _add_bullet(doc: Document, text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.size = Pt(8.8)
    r = p.add_run(text)
    r.font.size = Pt(8.8)


def _sanitize_plain_cell(val: object) -> str:
    """Garantiza texto plano puro sin delimitadores LaTeX '$' en celdas de tabla."""
    return str(val).replace("$", "").strip()


def _set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def _set_cell_margins(cell, top: int = 40, bottom: int = 40, left: int = 60, right: int = 60) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        "</w:tcMar>"
    )
    tc_pr.append(tc_mar)


def _set_table_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{PLUM_HEX}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{PLUM_HEX}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        "</w:tblBorders>"
    )
    tbl_pr.append(borders)


def _add_plain_table(
    doc: Document,
    headers: Sequence[str],
    rows: Iterable[Sequence[object]],
    col_widths_in: Sequence[float],
    font_pt: float = 7.2,
) -> None:
    """Agrega una tabla compacta de una columna con encabezados exclusivamente en texto plano."""
    rows_list = list(rows)
    table = doc.add_table(rows=1 + len(rows_list), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _set_table_borders(table)

    # Encabezados en texto plano
    hdr_cells = table.rows[0].cells
    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    tr_pr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

    for idx, h_text in enumerate(headers):
        cell = hdr_cells[idx]
        cell.width = Inches(col_widths_in[idx])
        _set_cell_shading(cell, PLUM_HEX)
        _set_cell_margins(cell)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(_sanitize_plain_cell(h_text))
        run.bold = True
        run.font.size = Pt(font_pt)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_vals in enumerate(rows_list, start=1):
        cells = table.rows[r_idx].cells
        for c_idx, val in enumerate(row_vals):
            cell = cells[c_idx]
            cell.width = Inches(col_widths_in[c_idx])
            if r_idx % 2 == 0:
                _set_cell_shading(cell, ZEBRA_HEX)
            _set_cell_margins(cell)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(_sanitize_plain_cell(val))
            run.font.size = Pt(font_pt)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(3)


def _add_single_column_figure(doc: Document, img_path: str, caption: str) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(img_path, width=Inches(3.45))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(4)
    r = p_cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(7.8)
    r.font.color.rgb = MUTED_RGB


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

    # Título en flujo continuo de dos columnas
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_after = Pt(2)
    rt = p_title.add_run("Reporte Técnico de Simulación — Red de Alcantarillado Ciudad Bicentenario")
    rt.bold = True
    rt.font.size = Pt(12.5)
    rt.font.color.rgb = PLUM_RGB

    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_after = Pt(5)
    rm = p_meta.add_run(
        f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')} | "
        f"Descarga final: PTAR Punta Canoa (nodo {', '.join(dataset.graph.sink_ids())})"
    )
    rm.font.size = Pt(8.0)
    rm.font.color.rgb = MUTED_RGB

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
    add_omml_equation(doc, "rational", "1")
    add_omml_equation(doc, "inflow", "2")
    add_omml_equation(doc, "ford_fulkerson", "3")
    add_omml_equation(doc, "admitted_flow", "4")
    add_omml_equation(doc, "system_utilization", "5")
    add_omml_equation(doc, "velocity", "6")
    add_omml_equation(doc, "transit", "7")
    add_omml_equation(doc, "utilization", "8")
    add_omml_equation(doc, "mass_balance", "9")

    ff_res, est_rows = estimate_fmax_scenarios(dataset, cfg)
    cap_txt = f"{cfg.max_physical_utilization_pct:.0f}%" if cfg.max_physical_utilization_pct is not None else "Sin tope"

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
        col_widths_in=(0.42, 0.44, 0.44, 0.48, 0.48, 0.56, 0.63),
        font_pt=6.4,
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
        col_widths_in=(0.24, 0.36, 0.54, 0.45, 0.45, 0.62, 0.79),
        font_pt=6.7,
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

    # Encabezado del documento técnico (flujo continuo a 2 columnas)
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_after = Pt(2)
    rt = p_title.add_run(
        "Simulación y Visualización del Comportamiento del Flujo en la Red de Alcantarillado de Ciudad Bicentenario"
    )
    rt.bold = True
    rt.font.size = Pt(12.5)
    rt.font.color.rgb = PLUM_RGB

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_after = Pt(2)
    rs = p_sub.add_run(
        "Universidad de Cartagena · Ingeniería de Sistemas · Asignatura: Estructuras de Datos · Docente: Juan Carlos García Ojeda"
    )
    rs.italic = True
    rs.font.size = Pt(8.2)
    rs.font.color.rgb = MUTED_RGB

    p_auth = doc.add_paragraph()
    p_auth.paragraph_format.space_after = Pt(5)
    ra = p_auth.add_run(
        "Autores: Lionny Lin Li · María Alejandra Ramos Naizir · Daniel Esteban Borre Caro · Caso: Ciudad Bicentenario (PTAR Punta Canoa)"
    )
    ra.font.size = Pt(7.8)
    ra.font.color.rgb = MUTED_RGB

    _add_heading_1(doc, "Resumen")
    _add_body(
        doc,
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
        col_widths_in=(0.95, 1.05, 1.45),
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
    add_omml_equation(doc, "rational", "1")
    _add_body(
        doc,
        "El caudal efectivo generado por las fuentes aplica por defecto el 100 % del Método Racional "
        "(f_ing = 1.0 y Q_san = 0.0 m³/s, con presets de calibración a F_max y sensibilidad en interfaz):",
    )
    add_omml_equation(doc, "inflow", "2")
    _add_body(
        doc,
        "Sobre la red de capacidades de Manning, el algoritmo de Ford-Fulkerson determina el flujo máximo "
        "del sistema F_max = 0.35915 m³/s (corte mínimo: P28, P3, P43, P53); cada fuente admite localmente "
        "hasta (U_tope/100)·Q_max,fuente (0.59427 m³/s en conjunto al 120 %) mientras el porcentaje de uso "
        "del sistema respecto a F_max y el de cada tubería se acotan al tope físico U_tope antes de rebosar:",
    )
    add_omml_equation(doc, "ford_fulkerson", "3")
    add_omml_equation(doc, "admitted_flow", "4")
    add_omml_equation(doc, "system_utilization", "5")
    _add_body(
        doc,
        "Las capacidades máximas suministradas provienen de Manning a tubo lleno, a partir de las cuales "
        "se calculan la velocidad de referencia y el tiempo de tránsito continuo por tubería:",
    )
    add_omml_equation(doc, "manning", "6")
    add_omml_equation(doc, "velocity", "7")
    add_omml_equation(doc, "transit", "8")
    _add_body(
        doc,
        "Con integración en sub-pasos continuos (<= 10 s) y cola de prioridad de eventos (_TransitEvent), "
        "se evalúa el porcentaje de utilización recalculado y acotado al tope físico de rebose:",
    )
    add_omml_equation(doc, "utilization", "9")
    _add_body(
        doc,
        "Cuando la demanda supera el tope físico (120 % por defecto), no ingresa más agua al sistema, el "
        "porcentaje de uso se estabiliza en el tope y el volumen excedente pasa a rebose superficial en vía "
        "con conservación exacta de masa (P57 = 12\" según DataSetBicentenario.xlsx):",
    )
    add_omml_equation(doc, "mass_balance", "10")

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

    ff_res_tech, est_rows_tech = estimate_fmax_scenarios(dataset, base_res.config)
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
        col_widths_in=(0.42, 0.44, 0.44, 0.42, 0.42, 0.56, 0.72),
        font_pt=6.4,
    )

    fig_dir = os.path.join(os.path.dirname(os.path.abspath(out_path)), "figuras")
    fig_paths = generate_single_column_figures(base_res, comparisons, fig_dir)
    fig4_tech = generate_max_flow_figure(ff_res_tech, est_rows_tech, fig_dir)
    _add_single_column_figure(doc, fig_paths[0], "Figura 25. Hidrograma de entrada, admisión acotada y descarga en PTAR 31 (Escenario 3).")
    _add_single_column_figure(doc, fig_paths[1], "Figura 26. Utilización temporal de las cinco tuberías más exigidas con tope físico (Escenario 3).")
    _add_single_column_figure(doc, fig_paths[2], "Figura 27. Comparativo de tuberías críticas y sobrecargadas entre los 5 escenarios.")
    _add_single_column_figure(doc, fig4_tech, "Figura 28. Curva de estimación por % de F_max (Ford-Fulkerson) y meseta al tope 120 %.")

    _add_heading_1(doc, "7. Datos, Reportes CLI y Validación (56 Pruebas)")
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
        "Batería automatizada de 56 pruebas unitarias en tests/ cubriendo estructuras de datos, cargador, algoritmos (BFS/DFS/Ford-Fulkerson), motor hidráulico (invariancia Δt, tope 120% por rebose, recesión de charcos, masa ~10^-10 m³), vista 3D, DOCX y GUI.",
        "Suite de 56 pruebas unitarias: ",
    )
    _add_screenshot_if_exists(
        doc,
        "04_3_tests_suite.png",
        "Figura 31. Ejecución completa de la suite de 56 pruebas unitarias con unittest (OK).",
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
        col_widths_in=(0.42, 0.68, 0.42, 0.60, 0.68, 0.60),
        font_pt=6.6,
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
