"""Generador de PDF editorial para ``GUIA_SUSTENTACION.md``.

Convierte ``GUIA_SUSTENTACION.md`` a HTML5 con ecuaciones MathML nativas
mediante Pandoc, aplica la paleta oficial del proyecto (``src/gui/theme.py``)
y renderiza ``docs/GUIA_SUSTENTACION.pdf`` usando Chrome/Edge headless.
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Sequence


ROOT = Path(__file__).resolve().parent.parent
SRC_MD = ROOT / "GUIA_SUSTENTACION.md"
OUT_PDF = ROOT / "docs" / "GUIA_SUSTENTACION.pdf"

PANDOC_CANDIDATES = [
    Path(os.environ.get("LOCALAPPDATA", "")) / "Pandoc" / "pandoc.exe",
    Path("pandoc"),
]
BROWSER_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]


CSS_TEMPLATE = """
@page {
  size: letter;
  margin: 18mm 16mm 18mm 16mm;
  @top-left {
    content: "GUÍA MAESTRA DE SUSTENTACIÓN · CIUDAD BICENTENARIO";
    font-family: "Consolas", monospace;
    font-size: 7.5pt;
    color: #5A6570;
    letter-spacing: 0.4px;
  }
  @top-right {
    content: "ESTRUCTURAS DE DATOS · 2D + 3D";
    font-family: "Consolas", monospace;
    font-size: 7.5pt;
    color: #6D8196;
  }
  @bottom-left {
    content: "Simulador Hidráulico de Red de Alcantarillado · PTAR Punta Canoa (Nodo 31)";
    font-family: "Segoe UI", sans-serif;
    font-size: 7.8pt;
    color: #5A6570;
  }
  @bottom-right {
    content: "Pág. " counter(page) " / " counter(pages);
    font-family: "Consolas", monospace;
    font-size: 8pt;
    font-weight: 700;
    color: #495B6E;
  }
}

@page :first {
  margin-top: 12mm;
  @top-left { content: none; }
  @top-right { content: none; }
}

* {
  box-sizing: border-box;
}

body {
  font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
  font-size: 9.6pt;
  line-height: 1.48;
  color: #2B3036;
  background: #FFFFFF;
  margin: 0;
  padding: 0;
}

/* Portada editorial superior */
.hero-cover {
  background: #2D3238;
  color: #FFFFE3;
  border-radius: 6px;
  padding: 20px 24px 18px 24px;
  border-left: 6px solid #8FA9C2;
  margin-bottom: 14px;
}

.hero-eyebrow {
  font-family: "Consolas", monospace;
  font-size: 8pt;
  font-weight: 700;
  color: #8FA9C2;
  letter-spacing: 1px;
  text-transform: uppercase;
  margin-bottom: 6px;
}

.hero-title {
  font-family: "Bahnschrift", "Segoe UI Semibold", sans-serif;
  font-size: 20pt;
  font-weight: 700;
  color: #FFFFE3;
  line-height: 1.15;
  margin: 0 0 6px 0;
}

.hero-sub {
  font-size: 10pt;
  color: #EFEFD2;
  margin: 0 0 12px 0;
  line-height: 1.4;
}

.hero-meta {
  display: grid;
  grid-template-columns: 1.35fr 1fr;
  gap: 8px 14px;
  border-top: 1px solid #556270;
  padding-top: 10px;
  font-size: 8.5pt;
}

.hero-meta-label {
  font-family: "Consolas", monospace;
  font-size: 7.3pt;
  color: #8FA9C2;
  text-transform: uppercase;
  display: block;
  margin-bottom: 2px;
}

.hero-meta-val {
  color: #FFFFE3;
  font-weight: 600;
}

.kpi-strip {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  margin-bottom: 14px;
}

.kpi-box {
  background: #F9F9EA;
  border: 1px solid #CBCBCB;
  border-top: 3px solid #6D8196;
  border-radius: 4px;
  padding: 7px 10px;
}

.kpi-num {
  font-family: "Bahnschrift", "Segoe UI", sans-serif;
  font-size: 13pt;
  font-weight: 700;
  color: #2D3238;
  line-height: 1.1;
}

.kpi-lbl {
  font-size: 7.6pt;
  color: #5A6570;
  margin-top: 2px;
}

/* Tabla de contenido */
#TOC {
  background: #F9F9EA;
  border: 1px solid #CBCBCB;
  border-left: 4px solid #4A4A4A;
  border-radius: 4px;
  padding: 10px 16px;
  margin-bottom: 16px;
  break-inside: avoid;
}

#TOC::before {
  content: "CONTENIDO DE LA GUÍA";
  display: block;
  font-family: "Consolas", monospace;
  font-size: 8.2pt;
  font-weight: 700;
  color: #495B6E;
  letter-spacing: 0.7px;
  margin-bottom: 6px;
}

#TOC > ul {
  margin: 0;
  padding-left: 16px;
  columns: 2;
  column-gap: 20px;
}

#TOC li {
  font-size: 8.5pt;
  margin-bottom: 3px;
  break-inside: avoid;
}

#TOC ul ul {
  padding-left: 12px;
  margin-top: 2px;
}

#TOC a {
  color: #2B3036;
  text-decoration: none;
}

/* Encabezados */
h1, h2, h3, h4 {
  font-family: "Bahnschrift", "Segoe UI Semibold", sans-serif;
  color: #2D3238;
  break-after: avoid;
  page-break-after: avoid;
}

h2 {
  font-size: 13.5pt;
  background: #2D3238;
  color: #FFFFE3;
  padding: 7px 12px;
  border-left: 5px solid #8FA9C2;
  border-radius: 3px;
  margin: 18px 0 10px 0;
}

h3 {
  font-size: 11.2pt;
  color: #495B6E;
  border-bottom: 1.5px solid #CBCBCB;
  padding-bottom: 3px;
  margin: 14px 0 7px 0;
}

h4 {
  font-size: 10pt;
  color: #2D3238;
  margin: 10px 0 5px 0;
}

p {
  margin: 0 0 7px 0;
  text-align: left;
}

ul, ol {
  margin: 0 0 8px 0;
  padding-left: 18px;
}

li {
  margin-bottom: 3.5px;
}

ol > li {
  break-inside: avoid;
  page-break-inside: avoid;
}

hr {
  border: none;
  border-top: 1px solid #CBCBCB;
  margin: 12px 0;
}

a {
  color: #495B6E;
  text-decoration: none;
  font-weight: 600;
}

code {
  font-family: "Consolas", monospace;
  font-size: 8.4pt;
  background: #F2F2D5;
  color: #2D3238;
  padding: 1px 4px;
  border-radius: 3px;
  border: 1px solid #E2E2C5;
}

strong {
  color: #1F2429;
}

/* Tablas editoriales */
table {
  width: 100%;
  border-collapse: collapse;
  margin: 8px 0 12px 0;
  font-size: 8.3pt;
  line-height: 1.35;
}

thead {
  display: table-header-group;
}

tr {
  break-inside: avoid;
  page-break-inside: avoid;
}

th {
  background: #4A4A4A;
  color: #FFFFE3;
  font-family: "Consolas", "Segoe UI", sans-serif;
  font-size: 7.4pt;
  font-weight: 700;
  text-align: left;
  padding: 6px 6px;
  border-bottom: 2px solid #6D8196;
}

th code {
  background: rgba(255, 255, 227, 0.14);
  color: #FFFFE3;
  border-color: rgba(255, 255, 227, 0.25);
  white-space: nowrap;
}

td {
  padding: 5px 7px;
  border-bottom: 1px solid #DCDCCB;
  vertical-align: top;
}

tbody tr:nth-child(even) {
  background: #F9F9EA;
}

/* Ecuaciones MathML */
math {
  font-family: "Cambria Math", "Segoe UI Symbol", serif;
  font-size: 10pt;
}

.math.display {
  display: block;
  background: #F9F9EA;
  border: 1px solid #CBCBCB;
  border-left: 3px solid #6D8196;
  border-radius: 3px;
  padding: 6px 10px;
  margin: 6px 0 8px 0;
  text-align: center;
  break-inside: avoid;
}

/* Swatches de colores oficiales RF07 */
.swatch {
  display: inline-block;
  width: 9px;
  height: 9px;
  border-radius: 2px;
  margin-right: 4px;
  vertical-align: middle;
  border: 1px solid rgba(0, 0, 0, 0.25);
}
"""


def _find_tool(candidates: Sequence[Path], name: str) -> Path:
    for p in candidates:
        if p.name == "pandoc" or p.exists():
            if p.name == "pandoc":
                return p
            if p.is_file():
                return p
    raise FileNotFoundError(f"No se encontró {name} en las rutas esperadas.")


def _preprocess_markdown(raw_md: str) -> str:
    lines = raw_md.splitlines()
    # Quitar el título H1 inicial y su bajada inmediata para sustituirlos por la portada HTML
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
        while lines and (not lines[0].strip() or lines[0].startswith("Manual completo")):
            lines.pop(0)
        if lines and lines[0].strip() == "---":
            lines.pop(0)
    return "\n".join(lines)


def _postprocess_html(body_html: str) -> str:
    # Agregar muestra visual de color junto a los códigos hex de la escala RF07
    for hex_code in ("#22c55e", "#eab308", "#f97316", "#ef4444", "#991b1b"):
        body_html = body_html.replace(
            f"<code>{hex_code}</code>",
            f'<span class="swatch" style="background:{hex_code};"></span><code>{hex_code}</code>',
        )
    return body_html


def build_pdf(out_pdf: Path = OUT_PDF) -> Path:
    pandoc_exe = _find_tool(PANDOC_CANDIDATES, "pandoc")
    browser_exe = _find_tool(BROWSER_CANDIDATES, "Chrome/Edge")

    raw_md = SRC_MD.read_text(encoding="utf-8")
    clean_md = _preprocess_markdown(raw_md)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        md_file = tmp / "guia_clean.md"
        frag_file = tmp / "guia_frag.html"
        full_html = tmp / "guia_full.html"
        md_file.write_text(clean_md, encoding="utf-8")

        subprocess.run(
            [
                str(pandoc_exe),
                str(md_file),
                "-f",
                "gfm+tex_math_dollars",
                "-t",
                "html5",
                "--mathml",
                "--toc",
                "--toc-depth=2",
                "-o",
                str(frag_file),
            ],
            check=True,
        )

        frag_html = _postprocess_html(frag_file.read_text(encoding="utf-8"))

        doc_html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8" />
<title>Guía Maestra de Sustentación — Ciudad Bicentenario</title>
<style>{CSS_TEMPLATE}</style>
</head>
<body>
  <div class="hero-cover">
    <div class="hero-eyebrow">Universidad de Cartagena · Ingeniería de Sistemas · Estructuras de Datos</div>
    <h1 class="hero-title">Guía Maestra de Sustentación — Simulador de Red de Alcantarillado (Ciudad Bicentenario)</h1>
    <p class="hero-sub">Manual técnico y operativo para sustentar el sistema completo ante el docente, alineado 1:1 con los requisitos funcionales (RF01–RF12), estructuras obligatorias y criterios de Nivel Avanzado (5.0) de <code>GuiaDocente.md</code>.</p>
    <div class="hero-meta">
      <div>
        <span class="hero-meta-label">Autores</span>
        <span class="hero-meta-val">Lionny Lin Li · María Alejandra Ramos Naizir · Daniel Esteban Borre Caro</span>
      </div>
      <div>
        <span class="hero-meta-label">Docente</span>
        <span class="hero-meta-val">Juan Carlos García Ojeda</span>
      </div>
      <div>
        <span class="hero-meta-label">Caso de Estudio</span>
        <span class="hero-meta-val">Ciudad Bicentenario, Cartagena · PTAR Punta Canoa (Nodo 31)</span>
      </div>
      <div>
        <span class="hero-meta-label">Stack Técnico</span>
        <span class="hero-meta-val">Python 3.12 · PySide6 · Matplotlib · QPainter 2D/3D</span>
      </div>
    </div>
  </div>

  <div class="kpi-strip">
    <div class="kpi-box"><div class="kpi-num">46 / 59</div><div class="kpi-lbl">Vértices DAG · Tuberías (19.16 km)</div></div>
    <div class="kpi-box"><div class="kpi-num">6 Clases</div><div class="kpi-lbl">Estructuras desde cero (sin NetworkX)</div></div>
    <div class="kpi-box"><div class="kpi-num">0.35915 m³/s</div><div class="kpi-lbl">F_max Ford-Fulkerson · Tope 120%</div></div>
    <div class="kpi-box"><div class="kpi-num">56 / 56 OK</div><div class="kpi-lbl">Pruebas unitarias · Error masa ~10⁻⁹ m³</div></div>
  </div>

  {frag_html}
</body>
</html>
"""
        full_html.write_text(doc_html, encoding="utf-8")

        out_pdf.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                str(browser_exe),
                "--headless",
                "--disable-gpu",
                "--no-sandbox",
                "--no-pdf-header-footer",
                f"--print-to-pdf={out_pdf}",
                full_html.as_uri(),
            ],
            check=True,
        )

    return out_pdf


if __name__ == "__main__":
    pdf = build_pdf()
    print(f"PDF generado: {pdf} ({pdf.stat().st_size} bytes)")
