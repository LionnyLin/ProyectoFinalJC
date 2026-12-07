# Simulador de Red de Alcantarillado — Ciudad Bicentenario (Cartagena)

**Universidad de Cartagena — Ingeniería de Sistemas** · Asignatura: *Estructuras de Datos* · Docente: Juan Carlos García Ojeda · Autores: Lionny Lin Li, María Alejandra Ramos Naizir, Daniel Esteban Borre Caro

Aplicación de escritorio en Python (**PySide6 + Matplotlib**) para la representación, simulación temporal y visualización cartográfica **2D y 3D** del flujo en la red de alcantarillado del Macroproyecto Ciudad Bicentenario hasta el punto de descarga en la PTAR de Punta Canoa (Nodo `31`).

![Vista general 2D del simulador](docs/screenshots/00_vista_general.png)

### Vista Hidráulica 3D Nativa (Elemento Sobresaliente)

![Vista 3D de la cuenca hidráulica](docs/screenshots/03_6a_vista_3d_cuenca.png)

## Características Principales

- **Estructuras de datos implementadas desde cero** (`src/data_structures/`): `DirectedGraph`, `LinkedList` (listas de adyacencia e historial temporal), `Queue`, `PriorityQueue` (Min-Heap para eventos de tránsito y ranking), `Stack` y `HashTable`.
- **Algoritmos propios** (`src/algorithms/`): `BFS`, `DFS` iterativo con reconstrucción de caminos, **Ford-Fulkerson (Edmonds-Karp)** para flujo máximo del sistema ($F_{\max} = 0.35915\;\text{m}^3/\text{s}$) y corte mínimo (`P28, P3, P43, P53`), ordenamiento topológico de Kahn, búsqueda con alias PTAR, trazado aguas arriba/abajo, trazabilidad por fuente (`compute_source_attribution`) y clasificación de criticidad según la escala oficial de 5 colores (`0–25%`, `>25–50%`, `>50–75%`, `>75–100%`, `>100%`).
- **Carga dual validada** (`src/io/`): Lectura desde `data/DataSetBicentenario.xlsx` y desde archivos CSV normalizados en `data/csv/`, con exportación reversible y validación de DAG libre de ciclos.
- **Motor temporal conservativo de masa** (`src/simulation/`): Método racional ($Q = 0.00278 \cdot C \cdot I \cdot A$), velocidades de Manning, tiempos de tránsito $t_i = L_i / V_i$ con sub-pasos continuos ($\le 10\;\text{s}$), reparto configurable en fuentes (`Por capacidad` o `Uniforme (1/8)` equivalente a `~48.5 ha`/fuente), admisión local acotada al tope físico (`120%` = `0.59427 m³/s` en conjunto) con `% de uso` respecto a $F_{\max}$, almacenamiento finito en pozos (`4.0 m³`), rebose superficial con recesión transitoria de charcos (`active_surface_ponding_m3`, $\tau = 18.0\;\text{min}$), intervenciones en vivo (`PipeIntervention`) y escenario extra `% F_max`.
- **Visualización Hidráulica 3D Nativa sobre `QPainter`** (`src/gui/view3d/`): Sin dependencias OpenGL externas; incluye inferencia altimétrica por Bellman-Ford inverso + IDW (`elevation.py`), malla de rasante $10\times 10$ con *hillshading* y *Z-sorting*, cámara orbital (`yaw`/`pitch`/zoom/paneo), fustes 3D de pozos, tanque PTAR Punta Canoa, columnas piezométricas y línea HGL, partículas direccionales tipo flecha rellena en 2D y 3D, charcos con recesión post-tormenta, resaltado 3D de BFS/DFS/corte mínimo y visor 3D de corte longitudinal por tramo en el Inspector.
- **Interfaz gráfica modular** (`src/gui/`): Conmutación **`2D | 3D`**, 3 modos cartográficos (`Instantáneo O(t)`, `Pico Máximo`, `Minutos en Sobrecarga`), reproductor temporal, 5 pestañas analíticas (`Inspector`, `Tuberías Críticas`, `Evolución`, `Comparación`, `Flujo Máx.`), Tour Guiado de 4 hallazgos y generación de reportes Word `.docx` a dos columnas con ecuaciones OMML nativas sin Pandoc.

## Requisitos

- Python 3.11+
- `PySide6`, `openpyxl`, `matplotlib`, `python-docx`, `lxml`, `Pillow` (instalables con `pip install -r requirements.txt`)

*(Nota: la exportación a Word `.docx` con ecuaciones OMML nativas funciona 100 % en Python puro sin requerir Pandoc, y el módulo 3D funciona sobre `QPainter` puro sin drivers OpenGL adicionales).*

## Preparación rápida (un comando)

En Windows, `setup.bat` detecta o crea automáticamente el entorno virtual `.venv` (descargando e instalando Python 3.12 si no está disponible), instala y verifica las dependencias de `requirements.txt` dejando una marca rápida `.venv\.deps_ok` para arranques posteriores inmediatos, e **inicia la interfaz gráfica automáticamente**:
```bat
setup.bat
```
Opción para pruebas:
- `setup.bat --test`: Verifica/prepara el ambiente (aprovechando el acceso rápido `.deps_ok` si ya está listo) y ejecuta la suite de **57 pruebas unitarias**.

Una vez preparado, también puedes ejecutar el programa directamente con:
```bat
.venv\Scripts\python.exe main.py
```

## Ejecución

### Interfaz Gráfica (GUI)
```bash
python main.py
```

### Generación de Reportes y Documento Técnico (CLI)
```bash
python main.py --report-docx docs/REPORTE_ESCENARIOS.docx
python main.py --technical-docx docs/DOCUMENTO_TECNICO.docx
python main.py --report docs/REPORTE_ESCENARIOS.md
```

### Figuras Matplotlib a una columna (`3.5 × 2.8 in`)
```bash
python -m src.simulation.charts_export
```

### Pruebas Unitarias y Capturas de Documentación
```bash
python -m unittest discover -s tests -v
python scripts/capture_doc_screenshots.py
```

## Documentación y Guía de Sustentación

- [`GUIA_SUSTENTACION.md`](GUIA_SUSTENTACION.md) y [`docs/GUIA_SUSTENTACION.pdf`](docs/GUIA_SUSTENTACION.pdf): Guía completa paso a paso (en Markdown y versión PDF compilada) para sustentar el funcionamiento básico obligatorio (distribución de agua, modos, estructuras y algoritmos) y las funcionalidades sobresalientes (vista 3D, Ford-Fulkerson, intervenciones en vivo y guion de demo).
- [`docs/Sustentacion_Ciudad_Bicentenario.pptx`](docs/Sustentacion_Ciudad_Bicentenario.pptx) y [`docs/Sustentacion_Ciudad_Bicentenario.pdf`](docs/Sustentacion_Ciudad_Bicentenario.pdf): Presentación visual de sustentación en diapositivas (PowerPoint y PDF).
- [`DOCUMENTACION.md`](DOCUMENTACION.md): Auditoría técnica detallada del código fuente, arquitectura PySide6, formulaciones matemáticas y módulo 3D.
- [`GuiaDocente.md`](GuiaDocente.md): Documento base de requisitos y rúbrica de la asignatura.
- [`docs/DOCUMENTO_TECNICO.docx`](docs/DOCUMENTO_TECNICO.docx) y [`docs/REPORTE_ESCENARIOS.docx`](docs/REPORTE_ESCENARIOS.docx): Entregables formales en Word a dos columnas con ecuaciones OMML y capturas integradas.

## Estructura del Proyecto

- `main.py`: Punto de entrada (GUI y modos CLI `--report`, `--report-docx`, `--technical-docx`).
- `setup.bat`: Script de Windows para detectar/instalar Python, crear o reutilizar `.venv` con marca rápida `.deps_ok`, instalar dependencias e iniciar la GUI automáticamente (o ejecutar las 57 pruebas con `--test`).
- `requirements.txt`: Dependencias portables para ejecución en otro equipo.
- `data/`: Dataset oficial `DataSetBicentenario.xlsx` y su versión equivalente en `csv/`.
- `src/data_structures/`: Estructuras de datos obligatorias propias (`DirectedGraph`, `HashTable`, `LinkedList`, `Queue`, `Stack`, `PriorityQueue`).
- `src/algorithms/`: `BFS`, `DFS`, Ford-Fulkerson (Edmonds-Karp), ordenamiento topológico, consultas, trazabilidad y análisis de criticidad.
- `src/io/`: Cargadores y validadores Excel/CSV.
- `src/simulation/`: Motor de simulación, estimador por `% F_max`, comparación, figuras `3.5 × 2.8 in` y exportador Word `.docx` (OMML `8.5 pt`) sin Pandoc.
- `src/gui/`: Interfaz gráfica modular en **PySide6 + Matplotlib** (`state.py`, `theme.py`, `icons.py`, `widgets.py`, `workers.py`, `canvas/`, `panels/`, `view3d/` y `app.py`) con sistema visual **Lámina Cartográfica de Archivo Hidráulico** (`#4A4A4A`, `#CBCBCB`, `#FFFFE3` y `#6D8196`).
- `docs/`: Documento técnico Word (`DOCUMENTO_TECNICO.docx`), Markdown (`DOCUMENTO_TECNICO.md`), reportes de escenarios, guía compilada (`GUIA_SUSTENTACION.pdf`), presentación (`Sustentacion_Ciudad_Bicentenario.pptx` y `.pdf`), figuras y capturas (`screenshots/`).
- `scripts/`: Herramientas reproducibles de documentación: capturas de pantalla (`capture_doc_screenshots.py`), compilador de guía a PDF (`build_guia_pdf.py`) y generador de diapositivas (`build_sustentacion_pptx.py`). *(Estos scripts de generación usan dependencias opcionales —`pandoc` + Chrome/Chromium/Edge para PDF y `python-pptx` para PPTX— que no se requieren para ejecutar el simulador).*
- `assets/`: Fuentes tipográficas (`Inter`) utilizadas por la interfaz.
- `tests/`: Suite de 57 pruebas unitarias (`unittest`).
