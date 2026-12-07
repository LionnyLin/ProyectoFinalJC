# Elaborado por:
# DANIEL ESTEBAN BORRE CARO - 0222510016
# LIONNY LIN LI - 0222510050
# MARIA ALEJANDRA RAMOS NAIZIR - 0222510006

"""Generador de PDF editorial para ``GUIA_SUSTENTACION.md``.

Convierte ``GUIA_SUSTENTACION.md`` a HTML5 con ecuaciones MathML nativas
mediante Pandoc, aplica la paleta oficial del proyecto (``src/gui/theme.py``)
y renderiza ``docs/GUIA_SUSTENTACION.pdf`` usando Chrome/Edge headless.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


ROOT = Path(__file__).resolve().parent.parent
SRC_MD = ROOT / "GUIA_SUSTENTACION.md"
OUT_PDF = ROOT / "docs" / "GUIA_SUSTENTACION.pdf"

BROWSER_PATH_NAMES = (
    "google-chrome-stable",
    "google-chrome",
    "chromium",
    "chromium-browser",
    "microsoft-edge",
    "microsoft-edge-stable",
    "msedge",
    "chrome",
)
BROWSER_FALLBACK_PATHS = (
    # Windows
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    # macOS
    Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
)


FONTS_DIR = ROOT / "assets" / "fonts"
FONT_FACE_FILES = (
    ("Inter", 400, "Inter-Regular.ttf"),
    ("Inter", 500, "Inter-Medium.ttf"),
    ("Inter", 600, "Inter-SemiBold.ttf"),
    ("Inter", 700, "Inter-Bold.ttf"),
)
SANS_STACK = '"Inter", "Segoe UI", "Liberation Sans", "Helvetica Neue", Arial, sans-serif'
MONO_STACK = '"JetBrains Mono", "JetBrainsMono NF", "Consolas", "DejaVu Sans Mono", "Liberation Mono", monospace'
MATH_STACK = '"Cambria Math", "STIX Two Math", "Latin Modern Math", "DejaVu Math TeX Gyre", math, serif'


def _font_face_css(fonts_dir: Path = FONTS_DIR) -> str:
    """@font-face solo para los archivos Inter que existen realmente en assets/fonts/."""
    rules = []
    for family, weight, filename in FONT_FACE_FILES:
        path = fonts_dir / filename
        if path.is_file():
            rules.append(
                f'@font-face {{ font-family: "{family}"; font-weight: {weight}; font-style: normal; '
                f'src: local("{family}"), url("{path.as_uri()}") format("truetype"); }}'
            )
    return "\n".join(rules)


CSS_TEMPLATE = """
/*FONT_FACES*/

@page {
  size: letter;
  margin: 23mm 16mm 22mm 16mm;
  @top-left {
    content: "GUÍA MAESTRA DE SUSTENTACIÓN · CIUDAD BICENTENARIO";
    font-family: /*SANS*/;
    font-size: 7pt;
    font-weight: 600;
    color: #5A6570;
    letter-spacing: 0.5px;
    border-bottom: 0.6pt solid #CBCBCB;
    padding-bottom: 3pt;
    vertical-align: bottom;
  }
  @top-right {
    content: "ESTRUCTURAS DE DATOS · 2D + 3D";
    font-family: /*SANS*/;
    font-size: 7pt;
    font-weight: 600;
    color: #495B6E;
    letter-spacing: 0.5px;
    border-bottom: 0.6pt solid #CBCBCB;
    padding-bottom: 3pt;
    vertical-align: bottom;
  }
  @bottom-left {
    content: "Simulador Hidráulico de Red de Alcantarillado · PTAR Punta Canoa (Nodo 31)";
    font-family: /*SANS*/;
    font-size: 7.2pt;
    color: #5A6570;
    border-top: 0.8pt solid #6D8196;
    padding-top: 3pt;
    vertical-align: top;
  }
  @bottom-right {
    content: "Pág. " counter(page) " / " counter(pages);
    font-family: /*SANS*/;
    font-size: 7.6pt;
    font-weight: 700;
    color: #495B6E;
    border-top: 0.8pt solid #6D8196;
    padding-top: 3pt;
    vertical-align: top;
  }
}

@page :first {
  margin-top: 12mm;
  @top-left { content: none; border: none; }
  @top-right { content: none; border: none; }
}

* { box-sizing: border-box; }

html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }

body {
  font-family: /*SANS*/;
  font-size: 9.4pt;
  line-height: 1.5;
  color: #2B3036;
  background: #FFFFFF;
  margin: 0;
  padding: 0;
  orphans: 3;
  widows: 3;
  overflow-wrap: break-word;
  font-feature-settings: "tnum" 0, "cv11" 1;
}

/* ── Portada editorial ── */
.hero-cover {
  background: #2D3238;
  color: #FFFFE3;
  border-radius: 5px;
  padding: 22px 26px 18px 26px;
  border-left: 7px solid #6D8196;
  margin-bottom: 0;
  break-inside: avoid;
}

.hero-eyebrow {
  font-size: 7.6pt;
  font-weight: 700;
  color: #8FA9C2;
  letter-spacing: 1.4px;
  text-transform: uppercase;
  margin-bottom: 9px;
}

.hero-title {
  font-size: 21pt;
  font-weight: 700;
  color: #FFFFE3;
  line-height: 1.16;
  letter-spacing: -0.3px;
  margin: 0 0 8px 0;
  background: none;
  border: none;
  padding: 0;
}

.hero-sub {
  font-size: 9.6pt;
  color: #EFEFD2;
  margin: 0 0 14px 0;
  line-height: 1.5;
  max-width: 155mm;
}

.hero-sub code {
  background: rgba(255, 255, 227, 0.12);
  border-color: rgba(255, 255, 227, 0.22);
  color: #FFFFE3;
}

.hero-meta {
  display: grid;
  grid-template-columns: 1.3fr 1fr;
  gap: 9px 18px;
  border-top: 1px solid #556270;
  padding-top: 11px;
  font-size: 8.4pt;
}

.hero-meta-label {
  font-size: 6.8pt;
  font-weight: 700;
  letter-spacing: 0.9px;
  color: #8FA9C2;
  text-transform: uppercase;
  display: block;
  margin-bottom: 2px;
}

.hero-meta-val { color: #FFFFE3; font-weight: 500; }

/* Barra de la escala oficial RF07 (firma visual de la aplicación) */
.rf07-bar {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  margin: 0 0 14px 0;
  border-radius: 0 0 4px 4px;
  overflow: hidden;
  break-inside: avoid;
}

.rf07-bar span {
  font-size: 6.6pt;
  font-weight: 700;
  letter-spacing: 0.3px;
  text-align: center;
  padding: 3px 2px 3px 2px;
  color: #FFFFFF;
}

.rf07-bar span:nth-child(2) { color: #2D3238; }

.kpi-strip {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  margin-bottom: 15px;
  break-inside: avoid;
}

.kpi-box {
  background: #F9F9EA;
  border: 1px solid #CBCBCB;
  border-top: 3px solid #6D8196;
  border-radius: 4px;
  padding: 8px 10px 7px 10px;
}

.kpi-box.ok { border-top-color: #22C55E; }

.kpi-num {
  font-size: 13pt;
  font-weight: 700;
  color: #2D3238;
  line-height: 1.12;
  letter-spacing: -0.2px;
}

.kpi-lbl {
  font-size: 7.2pt;
  color: #5A6570;
  margin-top: 3px;
  line-height: 1.3;
}

/* ── Tabla de contenido en 2 columnas ── */
#TOC {
  break-after: page;
  page-break-after: always;
  background: #F9F9EA;
  border: 1px solid #CBCBCB;
  border-left: 4px solid #4A4A4A;
  border-radius: 4px;
  padding: 11px 18px 8px 18px;
  margin-bottom: 18px;
  break-inside: avoid;
}

#TOC::before {
  content: "CONTENIDO DE LA GUÍA";
  display: block;
  font-size: 7.8pt;
  font-weight: 700;
  color: #495B6E;
  letter-spacing: 1.1px;
  margin-bottom: 7px;
}

#TOC > ul {
  margin: 0;
  padding-left: 0;
  list-style: none;
  columns: 2;
  column-gap: 26px;
  column-rule: 1px solid #DCDCCB;
}

#TOC li { font-size: 8.3pt; margin-bottom: 3.5px; break-inside: avoid; line-height: 1.35; }
#TOC ul ul { padding-left: 11px; margin-top: 2px; list-style: none; }
#TOC ul ul li { font-size: 7.9pt; color: #5A6570; margin-bottom: 1.5px; }
#TOC > ul > li > a { font-weight: 600; }
#TOC a { color: #2B3036; text-decoration: none; font-weight: 500; }

/* ── Encabezados ── */
h1, h2, h3, h4 {
  color: #2D3238;
  break-after: avoid;
  page-break-after: avoid;
  break-inside: avoid;
  line-height: 1.25;
}

h2 {
  font-size: 13pt;
  font-weight: 700;
  background: #2D3238;
  color: #FFFFE3;
  padding: 8px 14px;
  border-left: 6px solid #6D8196;
  border-radius: 3px;
  margin: 22px 0 11px 0;
  letter-spacing: -0.1px;
}

h3 {
  font-size: 11pt;
  font-weight: 700;
  color: #495B6E;
  border-bottom: 1.5px solid #6D8196;
  padding-bottom: 3px;
  margin: 17px 0 8px 0;
}

h4 {
  font-size: 9.6pt;
  font-weight: 700;
  color: #2D3238;
  margin: 12px 0 5px 0;
  padding-left: 8px;
  border-left: 3px solid #6D8196;
}

p {
  margin: 0 0 7px 0;
  text-align: left;
  hyphens: manual;
}

ul, ol { margin: 0 0 9px 0; padding-left: 19px; }
li { margin-bottom: 3.5px; }
li > ul, li > ol { margin-top: 3px; margin-bottom: 3px; }
li::marker { color: #6D8196; font-weight: 700; }
ol > li { break-inside: avoid; page-break-inside: avoid; }

hr { border: none; border-top: 1px solid #CBCBCB; margin: 14px 0; }

a { color: #495B6E; text-decoration: none; font-weight: 600; }

code {
  font-family: /*MONO*/;
  font-size: 7.9pt;
  background: #F2F2D5;
  color: #2D3238;
  padding: 1px 4px;
  border-radius: 3px;
  border: 1px solid #E2E2C5;
  overflow-wrap: break-word;
}

pre {
  background: #F9F9EA;
  border: 1px solid #CBCBCB;
  border-left: 3px solid #6D8196;
  border-radius: 3px;
  padding: 8px 10px;
  font-size: 8pt;
  break-inside: avoid;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

pre code { background: none; border: none; padding: 0; }

strong { color: #1F2429; font-weight: 700; }
em { color: #3D444C; }

/* ── Callouts (Idea clave / Nota / Qué decir / Conclusión) ── */
.callout {
  background: #F9F9EA;
  border: 1px solid #CBCBCB;
  border-left: 4px solid #6D8196;
  border-radius: 3px;
  padding: 8px 12px 3px 12px;
  margin: 8px 0 11px 0;
  break-inside: avoid;
  page-break-inside: avoid;
}

.callout p { margin: 0 0 5px 0; }
.callout strong:first-child { color: #495B6E; letter-spacing: 0.1px; }
.callout-nota { border-left-color: #CA8A04; background: #FDFBEC; }
.callout-nota strong:first-child { color: #8A5A00; }
.callout-decir { border-left-color: #2D3238; background: #F2F2D5; }
.callout-decir strong:first-child { color: #2D3238; }
.callout-conclusion { border-left-color: #495B6E; background: #E4E8DF; border-color: #CBD3CC; }
.callout-conclusion strong:first-child { color: #2D3238; }

/* ── Tablas editoriales ── */
table {
  width: 100%;
  max-width: 100%;
  border-collapse: collapse;
  margin: 9px 0 14px 0;
  font-size: 8pt;
  line-height: 1.38;
  border-top: 2px solid #2D3238;
  border-bottom: 2px solid #2D3238;
  overflow-wrap: break-word;
  word-break: normal;
}

thead { display: table-header-group; }
tr { break-inside: avoid; page-break-inside: avoid; }

th {
  background: #2D3238;
  color: #FFFFE3;
  font-size: 7.2pt;
  font-weight: 700;
  letter-spacing: 0.4px;
  text-transform: uppercase;
  text-align: left;
  padding: 6px 8px;
  border-bottom: 2px solid #6D8196;
  vertical-align: bottom;
  overflow-wrap: normal;
  word-break: normal;
}

th code {
  background: rgba(255, 255, 227, 0.14);
  color: #FFFFE3;
  border-color: rgba(255, 255, 227, 0.25);
  white-space: nowrap;
  text-transform: none;
  letter-spacing: 0;
  font-size: 6.8pt;
}

td {
  padding: 6px 8px;
  border-bottom: 1px solid #DCDCCB;
  vertical-align: top;
}

td code { font-size: 7.4pt; padding: 0 3px; }
tbody tr:nth-child(even) { background: #F9F9EA; }
tbody tr:last-child td { border-bottom: none; }

/* Badges de requisitos RF01–RF12 */
.rf-badge {
  display: inline-block;
  font-size: 7.4pt;
  font-weight: 700;
  letter-spacing: 0.4px;
  color: #FFFFE3;
  background: #495B6E;
  border-radius: 3px;
  padding: 2px 6px;
  white-space: nowrap;
  line-height: 1.3;
}

td:first-child .rf-badge { min-width: 38px; text-align: center; }

/* Ecuaciones MathML */
math {
  font-family: /*MATH*/;
  font-size: 10.2pt;
}

math[display="block"], .math.display {
  display: block math;
  background: #F9F9EA;
  border: 1px solid #CBCBCB;
  border-left: 3px solid #6D8196;
  border-radius: 3px;
  padding: 7px 12px;
  margin: 7px 0 10px 0;
  text-align: center;
  break-inside: avoid;
  overflow: hidden;
  line-height: 1.7;
  font-size: 11pt;
}

.math.inline { white-space: nowrap; }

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


def _build_css() -> str:
    return (
        CSS_TEMPLATE.replace("/*FONT_FACES*/", _font_face_css())
        .replace("/*SANS*/", SANS_STACK)
        .replace("/*MONO*/", MONO_STACK)
        .replace("/*MATH*/", MATH_STACK)
    )


# Plantilla mínima de Pandoc: emite la tabla de contenido (#TOC) y el cuerpo, sin <html>/<head>.
PANDOC_FRAGMENT_TEMPLATE = (
    '$if(toc)$<nav id="TOC" role="doc-toc">\n$table-of-contents$\n</nav>$endif$\n$body$\n'
)

# Permite cortes de línea limpios en rutas y identificadores largos dentro de <code>.
_CODE_RE = re.compile(r"<code>([^<]{16,})</code>")


def _soften_code_breaks(body_html: str) -> str:
    def _repl(m: "re.Match[str]") -> str:
        txt = m.group(1).replace("/", "/<wbr>").replace("_", "_<wbr>")
        return f"<code>{txt}</code>"

    return _CODE_RE.sub(_repl, body_html)


def _resolve_env_binary(env_vars: tuple[str, ...], name: str) -> Optional[Path]:
    for var in env_vars:
        raw = os.environ.get(var, "").strip()
        if not raw:
            continue
        candidate = Path(raw).expanduser()
        if candidate.is_file():
            return candidate
        resolved = shutil.which(raw)
        if resolved:
            return Path(resolved)
        raise FileNotFoundError(
            f"La variable de entorno {var}={raw!r} no apunta a un ejecutable válido de {name}."
        )
    return None


def _find_pandoc() -> Path:
    env_bin = _resolve_env_binary(("PANDOC_BIN",), "pandoc")
    if env_bin is not None:
        return env_bin

    resolved = shutil.which("pandoc")
    if resolved:
        return Path(resolved)

    local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
    if local_app_data:
        win_pandoc = Path(local_app_data) / "Pandoc" / "pandoc.exe"
        if win_pandoc.is_file():
            return win_pandoc

    raise FileNotFoundError(
        "No se encontró 'pandoc' en el PATH ni en %LOCALAPPDATA%\\Pandoc\\pandoc.exe. "
        "Instala Pandoc o define la variable de entorno PANDOC_BIN."
    )


def _find_browser() -> Path:
    env_bin = _resolve_env_binary(("BROWSER_BIN", "CHROME_BIN"), "Chrome/Chromium/Edge")
    if env_bin is not None:
        return env_bin

    for cmd in BROWSER_PATH_NAMES:
        resolved = shutil.which(cmd)
        if resolved:
            return Path(resolved)

    for candidate in BROWSER_FALLBACK_PATHS:
        if candidate.is_file():
            return candidate

    raise FileNotFoundError(
        "No se encontró un navegador compatible con modo headless (Chrome, Chromium o Edge) "
        "en el PATH ni en las rutas conocidas de Windows/macOS. "
        "Instala uno o define BROWSER_BIN / CHROME_BIN."
    )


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


CALLOUT_KINDS = (
    ("Idea clave", "idea"),
    ("Nota", "nota"),
    ("Qué decir", "decir"),
    ("Conclusión", "conclusion"),
)
_CALLOUT_RE = re.compile(
    r"<p>(<strong>(?:" + "|".join(re.escape(k) for k, _ in CALLOUT_KINDS) + r")[^<]*</strong>.*?)</p>",
    re.DOTALL,
)


def _wrap_callouts(body_html: str) -> str:
    """Envuelve párrafos que abren con **Idea clave…**, **Nota…**, **Qué decir…** o **Conclusión…**."""

    def _repl(match: "re.Match[str]") -> str:
        inner = match.group(1)
        kind = "idea"
        for prefix, name in CALLOUT_KINDS:
            if inner.startswith(f"<strong>{prefix}"):
                kind = name
                break
        return f'<aside class="callout callout-{kind}"><p>{inner}</p></aside>'

    return _CALLOUT_RE.sub(_repl, body_html)


def _postprocess_html(body_html: str) -> str:
    # Muestra visual de color junto a los códigos hex de la escala RF07
    for hex_code in ("#22c55e", "#eab308", "#f97316", "#ef4444", "#991b1b"):
        body_html = body_html.replace(
            f"<code>{hex_code}</code>",
            f'<span class="swatch" style="background:{hex_code};"></span><code>{hex_code}</code>',
        )
    # Badges RF01–RF12 (solo códigos individuales en negrita, p. ej. celdas de la tabla de cobertura)
    body_html = re.sub(r"<strong>(RF(?:0[1-9]|1[0-2]))</strong>", r'<span class="rf-badge">\1</span>', body_html)
    return _wrap_callouts(_soften_code_breaks(body_html))


def build_pdf(out_pdf: Path = OUT_PDF) -> Path:
    out_pdf = Path(out_pdf).expanduser().resolve()
    pandoc_exe = _find_pandoc()
    browser_exe = _find_browser()

    raw_md = SRC_MD.read_text(encoding="utf-8")
    clean_md = _preprocess_markdown(raw_md)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        md_file = tmp / "guia_clean.md"
        frag_file = tmp / "guia_frag.html"
        full_html = tmp / "guia_full.html"
        md_file.write_text(clean_md, encoding="utf-8")
        tpl_file = tmp / "fragment.html5"
        tpl_file.write_text(PANDOC_FRAGMENT_TEMPLATE, encoding="utf-8")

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
                "--toc-depth=3",
                "--standalone",
                f"--template={tpl_file}",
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
<style>{_build_css()}</style>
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
  <div class="rf07-bar" aria-label="Escala oficial RF07">
    <span style="background:#22C55E;">0–25 %</span>
    <span style="background:#EAB308;">&gt;25–50 %</span>
    <span style="background:#F97316;">&gt;50–75 %</span>
    <span style="background:#EF4444;">&gt;75–100 %</span>
    <span style="background:#991B1B;">&gt;100 %</span>
  </div>

  <div class="kpi-strip">
    <div class="kpi-box"><div class="kpi-num">46 / 59</div><div class="kpi-lbl">Vértices DAG · Tuberías (19.16 km)</div></div>
    <div class="kpi-box"><div class="kpi-num">6 Clases</div><div class="kpi-lbl">Estructuras desde cero (sin NetworkX)</div></div>
    <div class="kpi-box"><div class="kpi-num">0.35915 m³/s</div><div class="kpi-lbl">F_max Ford-Fulkerson · Tope 120%</div></div>
    <div class="kpi-box ok"><div class="kpi-num">57 / 57 OK</div><div class="kpi-lbl">Pruebas unitarias · Error masa ~10⁻⁹ m³</div></div>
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


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Genera el PDF editorial de la Guía Maestra de Sustentación."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUT_PDF,
        help=f"Ruta del archivo PDF de salida (por defecto: {OUT_PDF}).",
    )
    args = parser.parse_args(argv)
    pdf = build_pdf(out_pdf=args.output)
    print(f"PDF generado: {pdf} ({pdf.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
