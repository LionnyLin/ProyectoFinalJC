# Documentación Técnica y Auditoría del Sistema — Simulador Hidráulico Ciudad Bicentenario

Documento técnico generado mediante auditoría directa del código fuente (`main.py`, `src/`, `tests/`) y los conjuntos de datos (`data/csv/`, `data/DataSetBicentenario.xlsx`) del repositorio.

---

## 1. Arquitectura General del Sistema y Flujo de Datos

El proyecto implementa un **simulador hidráulico discreto de red de alcantarillado pluvial-sanitario** modelado como un **Grafo Acíclico Dirigido (DAG)** que drena hacia la **PTAR Punta Canoa (Nodo 31)**. Toda la lógica algorítmica fundamental (grafo, listas enlazadas, colas, pilas, tablas hash y colas de prioridad) está implementada con estructuras de datos propias en `src/data_structures/`.

### 1.1 Estructura de Carpetas y Módulos

| Directorio / Archivo | Responsabilidad Principal | Componentes Clave |
| :--- | :--- | :--- |
| [main.py](main.py) | Punto de entrada CLI y GUI | `main()` (`--data`, `--report`, `--report-docx`, `--technical-docx`) |
| `src/data_structures/` | Estructuras de datos propias (sin `collections` ni `heapq`) | `HashTable`, `LinkedList`, `Queue`, `Stack`, `PriorityQueue`, `DirectedGraph` |
| `src/io/` | Ingesta, validación topológica/hidráulica y exportación | `load_dataset()`, `load_from_excel()`, `load_from_csv_dir()`, `export_to_csv_dir()` |
| `src/algorithms/` | Recorridos, flujo máximo, consultas y análisis | `bfs()`, `dfs()`, `ford_fulkerson_max_flow()`, `topological_sort()`, `classify_utilization()`, `rank_critical_pipes()`, `compute_source_attribution()` |
| `src/simulation/` | Motor hidráulico discreto, estimador `F_max`, comparación y reportes | `SewerSimulationEngine`, `SimulationConfig`, `PipeIntervention`, `estimate_fmax_scenarios()`, `compare_all_scenarios()`, `generate_markdown_report()`, `generate_docx_report()`, `generate_technical_document_docx()` |
| `src/gui/` | Interfaz gráfica modular **PySide6 + Matplotlib** (`4` capas) | `BicentenarioSewerApp`, `AppState`, `AsyncTaskRunner`, `TopBar`, `ControlsPanel`, `CenterPanel`, `InspectorPanel`, `CriticalPipesPanel`, `TemporalChartsPanel`, `ComparisonPanel`, `MaxFlowPanel`, `GuidedTourCard`, `canvas/` (`NetworkCanvas`, `CanvasLayoutEngine`, `CanvasRenderer`), `view3d/` (`Basin3DWidget`, `PipeInspector3DWidget`, `elevation`, `projection`), `theme`, `icons`, `widgets` |
| `data/` | Conjunto de datos oficial (Excel y CSV equivalentes) | `DataSetBicentenario.xlsx`, `data/csv/*.csv` |
| `tests/` | Suite de **57 pruebas unitarias** e integración GUI/DOCX/3D | `test_data_structures.py`, `test_loader.py`, `test_algorithms.py`, `test_simulation.py`, `test_gui.py`, `test_view3d.py`, `test_docx_exporter.py` |

### 1.2 Estructuras de Datos Propias (`src/data_structures/`)

1. **`HashTable[K, V]` (`src/data_structures/hash_table.py`):**
   - Implementada mediante **encadenamiento separado** (`List[List[_Entry[K, V]]]`), con capacidad inicial `DEFAULT_CAPACITY = 16` (mínimo `4`) y factor de carga máximo `LOAD_FACTOR_THRESHOLD = 0.75`.
   - Función hash determinista en rango no negativo: `(hash(key) & 0x7FFFFFFF) % capacity`. Al superar el umbral de carga, ejecuta `_rehash()` duplicando la capacidad (`capacity * 2`).
   - Operaciones `put`, `get`, `remove`, `contains` en $O(1)$ amortizado. Se utiliza para indexar nodos, aristas, listas de adyacencia y conjuntos de visitados en recorridos y en Ford-Fulkerson.
2. **`LinkedList[T]` y `DoublyLinkedNode[T]` (`src/data_structures/linked_list.py`):**
   - Lista doblemente enlazada con punteros `_head`, `_tail` y contador `_size` (`DoublyLinkedNode` usa `__slots__ = ("data", "prev", "next")`).
   - Inserción y extracción en ambos extremos (`append`, `prepend`, `pop_front`, `pop_back`) en $O(1)$; acceso indexado `get_at` optimizado por mitad más cercana en $O(n)$; iteración bidireccional `iter_forward()` / `iter_backward()`.
   - Almacena listas de adyacencia en `DirectedGraph` y el historial completo de instantáneas `self.history` en `SewerSimulationEngine`.
3. **`Queue[T]` (`src/data_structures/queue.py`) y `Stack[T]` (`src/data_structures/stack.py`):**
   - `Queue` encapsula `LinkedList` con `enqueue` $\to$ `append` y `dequeue` $\to$ `pop_front` (FIFO en $O(1)$), empleada en `bfs()`, `ford_fulkerson_max_flow()`, `topological_sort()` (Kahn) y `find_isolated_from_sinks()`.
   - `Stack` encapsula `LinkedList` con `push` $\to$ `append` y `pop` $\to$ `pop_back` (LIFO en $O(1)$), empleada en `dfs()`, `dfs_anim_frames()` y reconstrucción de caminos.
4. **`PriorityQueue[T]` (`src/data_structures/priority_queue.py`):**
   - **Min-heap binario** respaldado por lista dinámica de tuplas `(priority, _seq, item)`, donde `_seq` garantiza estabilidad FIFO ante empates de prioridad. `push` y `pop` ejecutan en $O(\log n)$ mediante `_sift_up` y `_sift_down`.
   - Se utiliza en dos puntos críticos: (a) cola de eventos de tránsito hidráulico `_TransitEvent` ordenada por `arrival_time_s` en `SewerSimulationEngine.run`, y (b) ordenamiento de tuberías críticas en `rank_critical_pipes`.
5. **`DirectedGraph`, `ManholeNode` y `PipeEdge` (`src/data_structures/graph.py`):**
   - `ManholeNode`: `node_id`, `node_type` (`"manhole" | "source" | "sink"`), coordenadas normalizadas `(x, y)` y `label`.
   - `PipeEdge`: `pipe_id`, `from_node`, `to_node`, `diameter_in`, `diameter_m`, `manning_n`, `slope`, `q_max_m3s`, `length_m`, `note`. Propiedades calculadas:
     $$A_i = \frac{\pi D_i^2}{4}, \qquad V_i = \frac{Q_{\max,i}}{A_i}, \qquad t_i = \frac{L_i}{V_i}\;[\text{s}], \qquad t_{i,\min} = \frac{t_i}{60}$$
   - `DirectedGraph`: mantiene `_nodes`, `_pipes`, listas de adyacencia directa `_adj` e inversa `_radj` (ambas `HashTable[str, LinkedList[PipeEdge]]`), más tablas de fuentes `_sources`, sumideros `_sinks` y listas de orden de inserción `_node_order`, `_pipe_order`. Al agregar una tubería (`add_pipe`), crea automáticamente nodos faltantes como `"manhole"`.

### 1.3 Carga de Datos y Validación (`src/io/data_loader.py`)

`load_dataset(path)` detecta automáticamente si `path` es un directorio (invoca `load_from_csv_dir`) o un archivo `.xlsx` (invoca `load_from_excel` mediante `openpyxl` en modo `data_only=True`).

- **Archivos CSV requeridos en `data/csv/`:**
  - `sources.csv`: 8 nodos fuente (`1, 6, 9, 17, 18, 19, 20, 27`).
  - `sinks.csv`: 1 nodo sumidero (`31`).
  - `pipes.csv`: 59 tuberías (`P1` a `P59`), con longitud total de red de `19,163.57 m`, pendiente uniforme $S = 0.01\;\text{m/m}$ y rugosidad $n = 0.015$. Diámetros comerciales presentes: `8"` ($0.2032\;\text{m}$, $Q_{\max}=0.02965436\;\text{m}^3/\text{s}$), `10"` ($0.254\;\text{m}$, $0.05376693$), `12"` ($0.3048\;\text{m}$, $0.08743095$), `14"` ($0.3556\;\text{m}$, $0.13188335$), `16"` ($0.4064\;\text{m}$, $0.18829343$) y `20"` ($0.508\;\text{m}$, $0.34139870$). Se conserva `P57 = 12"` (`0.08743 m³/s`) tal como aparece en `DataSetBicentenario.xlsx` (el Anexo 2 gráfico del enunciado rotula `0.19`).
  - `drainage_basin.csv`: `runoff_coefficient_c = 0.75`, `area_ha = 388.0`.
  - `precipitation_scenarios.csv`: 5 escenarios (`1: Dry weather 0.0 mm/h`, `2: Light rain 10.0 mm/h`, `3: Moderate rain 30.0 mm/h`, `4: Heavy rain 60.0 mm/h`, `5: Extreme rain 100.0 mm/h`).
  - `node_coords.csv` (opcional): coordenadas normalizadas $(x, y) \in [0, 1]^2$ y etiquetas para los 46 nodos. Si falta, `_assign_missing_coordinates` ubica los nodos automáticamente por capas topológicas mediante algoritmo de Kahn.
- **Carga desde Excel (`DataSetBicentenario.xlsx`):** lee las hojas `Source(s)`, `Sink(s)`, `Pipe(s)`, `Drainage Basin`, `Precipitation Scenarios` (y opcionalmente `Node Coords`). Si `Qmax` falta o es $\le 0$, aplica la fórmula de Manning de respaldo:
  $$Q_{\max} = \frac{1}{n} \cdot A \cdot \left(\frac{D}{4}\right)^{2/3} \cdot S^{1/2}$$
- **Reglas de validación (`_validate_dataset`):** exige al menos 1 tubería, $\ge 1$ fuente, $\ge 1$ sumidero, intersección vacía entre fuentes y sumideros, $0 < C \le 1$, $A > 0$, parámetros geométricos/hidráulicos $> 0$, al menos 1 escenario, y verifica mediante `topological_sort(graph)` que la red sea un **DAG libre de ciclos** (lanza `DataLoadError` si detecta ciclos).

### 1.4 Flujo de Datos Entre Componentes

```text
data/DataSetBicentenario.xlsx  o  data/csv/*.csv
        │
        ▼  src/io/data_loader.py :: load_dataset()
NetworkDataset (DirectedGraph[46 nodos, 59 aristas] + DrainageBasin + 5 PrecipitationScenario)
        │
        ├──► src/algorithms/traversals.py, max_flow.py & queries.py
        │       ├── topological_sort()        ──► Orden de propagación en el motor
        │       ├── bfs / dfs / anim          ──► Recorridos y StructureStrip (Queue/Stack) en GUI y 3D
        │       ├── ford_fulkerson_max_flow() ──► F_max = 0.35915 m³/s y Corte Mín. (P28, P3, P43, P53)
        │       └── trace_up/downstream       ──► Aislamiento de cuenca & find_isolated_from_sinks()
        │
        ├──► src/simulation/engine.py :: SewerSimulationEngine.run(SimulationConfig)
        │       ├── Usa PriorityQueue (_TransitEvent) para retardo cinemático L/V
        │       ├── Almacena LinkedList de TimeStepSnapshot en engine.history
        │       └── Produce SimulationResult (snapshots[0..N], picos, minutos >100%, active_surface_ponding_m3)
        │               │
        │               ├──► src/simulation/comparison.py :: compare_all_scenarios() (5 escenarios)
        │               ├──► src/simulation/max_flow_estimator.py :: estimate_fmax_scenarios()
        │               ├──► src/simulation/reporter.py / docx_exporter.py (.md/.csv / .docx + OMML)
        │               └──► src/gui/app.py :: BicentenarioSewerApp (PySide6)
        │                       ├── CenterPanel: NetworkCanvas (2D) <-> Basin3DWidget (3D)
        │                       ├── InspectorPanel: Ficha, Intervenciones, PipeInspector3DWidget, Fuentes
        │                       ├── CriticalPipesPanel: rank_critical_pipes() con filtros excluyentes
        │                       ├── TemporalChartsPanel & ComparisonPanel (Matplotlib backend_qtagg)
        │                       └── MaxFlowPanel: tabla y curva de saturación Ford-Fulkerson
```

---

## 2. Análisis Exhaustivo de la Interfaz Gráfica PySide6 (UI/UX)

La interfaz de escritorio está implementada en **PySide6 + Matplotlib (`backend_qtagg`)** bajo una arquitectura modular de 4 capas (`src/gui/`):
- **Capa 1 (`state.py`, `workers.py`):** `AppState` centraliza estado de simulación, selección, intervenciones, modo cartográfico (`instant | peak | overload_minutes`), modo de vista (`2d | 3d`) y tour guiado; `AsyncTaskRunner` ejecuta la comparación de 5 escenarios, las estimaciones Ford-Fulkerson y la exportación `.docx` en hilos `threading.Thread` entregando resultados vía `Qt.QueuedConnection` sin bloquear la UI.
- **Capa 2 (`theme.py`, `icons.py`, `widgets.py`, `mpl_canvas.py`):** tokens cromáticos y QSS unificados, iconografía vectorizada supermuestreada en Pillow, widgets reutilizables (`StyledButton`, `SectionCard`, `SegmentedControl`, `KpiCard`, `StructureStrip`, `LoadingOverlay`, `PauseOnOpenComboBox`, `ResponsiveFigureCanvas`).
- **Capa 3 (`canvas/`, `view3d/`, `panels/`):** subsistema cartográfico 2D (`NetworkCanvas`, `CanvasLayoutEngine`, `CanvasRenderer`), subsistema 3D nativo (`Basin3DWidget`, `PipeInspector3DWidget`, `elevation.py`, `projection.py`) y 9 módulos de paneles especializados.
- **Capa 4 (`app.py`):** `BicentenarioSewerApp` (`QMainWindow`) orquesta señales, atajos de teclado, barra de estado, responsividad y sincronización 2D↔3D.

> **Catálogo visual unificado:** Las 28 capturas de pantalla viñeta por viñeta (incluyendo las 3 capturas del módulo 3D) están en `docs/screenshots/` (regenerables con `python scripts/capture_doc_screenshots.py`) e incrustadas en el entregable maestro a dos columnas [`docs/DOCUMENTO_TECNICO.docx`](docs/DOCUMENTO_TECNICO.docx).

### 2.1 Sistema Visual, Tipografía, DPI e Iconografía (`theme.py`, `icons.py`)

- **Paleta cromática fija (`src/gui/theme.py`):**
  - `SHELL_BG = "#4A4A4A"` (Grafito): `TopBar`, barra de estado y encabezados oscuros.
  - `DOCK_BG = "#CBCBCB"` (Plata Mineral): muelle de los paneles izquierdo y derecho, barra de modo cartográfico.
  - `CANVAS_BG = "#FFFFE3"` / `PAPER_BG = "#FFFFE3"` (Vitela / Marfil): fondo del lienzo 2D/3D, tarjetas, gráficas e inspector.
  - `ACCENT_PRIMARY = "#6D8196"` (Azul Pizarra): filetes, botones primarios, selección y focos activos.
- **Tipografía adaptativa:** carga las fuentes `Inter` incluidas en `assets/fonts/` (con respaldo `Segoe UI Variable Text`, `Segoe UI`, `DejaVu Sans`) y `Consolas` / `Cascadia Mono` / `DejaVu Sans Mono` para telemetría numérica.
- **Manejo de DPI (`app.py`):** `enable_dpi_awareness()` activa DPI awareness en Windows; `_resolve_dpi_scale()` consulta `logicalDotsPerInch() / 96.0` acotado en `[1.0, 3.0]` y fija `_mpl_dpi = min(116, max(96, round(96 * min(1.20, dpi_scale))))`.
- **Iconos (`src/gui/icons.py`):** `build_icon_set()` dibuja primitivas Pillow (`ImageDraw`) con supermuestreo `SUPERSAMPLE = 3` (`LANCZOS`) para marca, reproducción, búsqueda, sliders, gráficas, enfoque, tour guiado y flechas de controles.

### 2.2 Disposición General y Adaptabilidad Responsiva (`TopBar`, `QSplitter`, `app.py`)

La ventana principal (`BicentenarioSewerApp`, mínimo `780×540`) se organiza en tres franjas globales:
1. **`TopBar` (`src/gui/panels/top_bar.py`):** fondo `#4A4A4A`, filete inferior `#6D8196` de `3 px`. Incluye insignia, título, subtítulo, botones toggle `Controles` y `Análisis`, `Tour Guiado · Esc. N`, menú `Archivo y Modelo` (o botones individuales `Cargar Excel`, `Cargar CSV`, `Exportar CSV`, `Supuestos` cuando `width >= 1660`) y `Generar Reporte`.
2. **`QSplitter` horizontal (`main_splitter`):** divide `controls_panel` (izquierda), `center_panel` (centro) y `right_panel` (derecha).
3. **Barra de estado inferior (`StatusBarFrame`):** muestra `lbl_status` a la izquierda y `lbl_shortcuts_hint` (`Espacio: Reproducir/Pausar · ←/→: Paso · Ctrl+F: Buscar · Esc: Limpiar`) a la derecha (oculto cuando `width < 980`).

**Reglas responsivas (`_apply_responsive_layout`, `theme.py:106-108`):**
- `wide` ($\ge 1220$ px, `BREAKPOINT_MEDIUM`): los 3 paneles pueden mostrarse simultáneamente; título completo y etiquetas completas.
- `medium` ($940 \le \text{width} < 1220$ px): oculta el subtítulo, acorta el título a `"Ciudad Bicentenario"` y compacta los textos de botones/pestañas.
- `compact` ($< 940$ px, `BREAKPOINT_COMPACT`): impone **exclusividad entre `controls_panel` y `right_panel`** (abrir uno oculta automáticamente el otro) y abrevia textos de barra superior y tabla.

### 2.3 Desglose de Paneles y Controles Interactivos

#### A. Panel Izquierdo (`ControlsPanel`, `src/gui/panels/controls_panel.py`)
Posee un `SegmentedControl` superior (`Simulación` | `Recorridos`) sobre un `QScrollArea`:
- **Página `Simulación`:**
  1. **Lámina *Escenario y parámetros*:**
     - `combo_scenario` (`PauseOnOpenComboBox`, pausa automáticamente al desplegar): lista los 5 escenarios oficiales en español más `"Extra: Demanda calibrada (% F_max)"` (al seleccionarlo muestra `Objetivo (% F_max)` y oculta `Ingreso pluvial (%)` y los presets de lluvia para evitar entradas obsoletas).
     - Controles numéricos `QDoubleSpinBox` (re-simulación *debounced* a `140 ms`):
       - `Duración simulación (min)`: `0–1440`, paso `10`, default `90`.
       - `Duración lluvia (min)`: `0–1440`, paso `5`, default `60`.
       - `Paso temporal Δt (min)`: `0–60`, paso `0.5`, default `1.0`.
       - `Ingreso pluvial (%)`: `0–100`, paso `0.5`, default `100.00`.
       - `Caudal sanitario (m³/s)`: `0–10`, paso `0.001`, default `0.000`.
       - `Tope físico uso (%)`: `100–300`, paso `5`, default `120`.
     - Perfiles de carga pluvial: `Lluvia real (100%)` ($100.0\%,\; Q_{\text{san}}=0.0$) y `Calibrar a F_max` (calibración automática vía `compute_fmax_calibrated_ingress` $\approx 1.48\%$ para igualar $F_{\max}=0.35915\;\text{m}^3/\text{s}$ en Lluvia moderada).
     - Reglas configurables: `Bifurcación` (`Proporcional` | `Equitativa`) y `Reparto fuentes` (`Por capacidad` | `Uniforme (1/8)`).
     - Botón primario `Ejecutar simulación` (o `Ejecutar simulación · XX% F_max` en escenario extra).
  2. **Lámina dinámica `Escala oficial de utilización` (`sec_legend`):** muestra las 5 bandas de color y el conteo de tuberías por banda adaptado al modo (`instant`, `peak`, `overload_minutes`).

- **Página `Recorridos`:**
  1. **Lámina *Búsqueda y recorridos*:** entrada `entry_search` (`Ctrl+F`, soporta alias `"ptar"`, `"punta canoa"`, `"sumidero"` hacia el nodo `31`), selectores `combo_bfs_start` (default `"6"`) y `combo_bfs_target` (default `"31"`), botones `BFS`, `DFS`, `Limpiar`, `Animar recorrido` (`560 ms` BFS, `340 ms` DFS), `Aguas abajo`, `Aguas arriba` y `Ford-Fulkerson (F_max y Corte Mín.)` (resalta el corte mínimo y los tramos saturados en 2D y 3D con banner explicativo).
  2. **Lámina *Bitácora de recorrido*:** tira visual `StructureStrip` (`Cola (Queue)` o `Pila (Stack)` en tiempo real) y consola `txt_traversal`.

#### B. Panel Central (`CenterPanel`, `src/gui/panels/center_panel.py`)
1. **Franja de telemetría (`TelemetryHeader`):**
   - Fila superior: píldora de contexto (`t = X.X / 90 min · Escenario` o rango global `0–90 min`) y checkboxes `IDs` y `% Util.` (sincronizados en 2D y 3D).
   - Fila de **5 tarjetas `KpiCard`**:
     - En `Instantáneo O(t)`: `USO SIS. (F_MAX)`, `UTILIZACIÓN MÁX.`, `CRÍTICAS (>75–100%)`, `SOBRECARGA (>100%)`, `DESCARGA PTAR 31`.
     - En `Pico Máximo`: `PICO SIS. (F_MAX)`, `PICO MÁX. UTIL.`, `CRÍTICAS PICO (>75–100%)`, `SOBRECARGA PICO (>100%)`, `PICO DESCARGA PTAR 31`.
     - En `Minutos en Sobrecarga`: `USO SIS. (F_MAX)`, `MÁX. SOBREC. ACUM.`, `TUBERÍAS >0 min >100%`, `COLAPSO CRÓNICO (>75%)`, `VOLUMEN PTAR 31`.
2. **Barra de modo cartográfico y conmutador de vista:**
   - `seg_map_mode` (`Instantáneo O(t)`, `Pico Máximo`, `Minutos en Sobrecarga`): los modos globales congelan la lectura en todo el horizonte `0–duración` y pausan la reproducción sin perder el `current_step` previo.
   - `seg_view_mode` (**`2D` | `3D`**): cambia el `QStackedWidget` (`canvas_stack`) entre `NetworkCanvas` (índice `0`) y `Basin3DWidget` (índice `1`), compartiendo KPIs y reproductor.
3. **Lienzo 2D / Escena 3D + `GuidedTourCard`:** al activar `Tour Guiado` (`tour_overlay.py`), si el usuario estaba en `3D`, conmuta suavemente a `2D` para encuadrar cada una de las 4 paradas con `animate_focus_region()`.
4. **Reproductor temporal (`PlayerBar`):** `Inicio` (`Home`), `-1` (`←`), `Reproducir/Pausar` (`Espacio`), `+1` (`→`), velocidad (`1x: 420 ms`, `2x: 210 ms`, `5x: 85 ms`, `10x: 40 ms`), sello `Masa OK · X.XXe-XX` y `timeline_slider`.

#### C. Panel Derecho (`right_tabs`, `QTabWidget` con 5 pestañas)
1. **`Inspector` (`InspectorPanel`):** barra contextual (`Centrar`, `Aislar cuenca`, toggles `Aguas arriba`/`Aguas abajo`), tarjeta `Intervención en vivo` (obstrucción `0–100%`, diámetro `6"–48"`, botones `Aplicar y re-simular`, `Restaurar tramo`, `Restaurar red`), **tarjeta colapsable `Visor 3D de tramo` (`PipeInspector3DWidget`)**, tarjeta `Composición por Fuente Aportante` (`compute_source_attribution()`) y ficha técnica detallada `txt_inspector`.
2. **`Tuberías Críticas` (`CriticalPipesPanel`):** 4 radiobuttons (`Todas`, `Resto (≤75%)`, `Críticas (>75–100%)`, `Sobrec. (>100%)`) y tabla reactiva alimentada por `rank_critical_pipes()`.
3. **`Evolución` (`TemporalChartsPanel`):** hidrograma con doble eje `twinx()`, línea discontinua `Antes (PTAR)` en intervenciones, escala `symlog` (`compute_symlog_ticks`) y perfil longitudinal `Q vs Qmax` hasta PTAR `31`.
4. **`Comparación` (`ComparisonPanel`):** recálculo asíncrono de los 5 escenarios, tabla completa de 8 columnas (incluyendo `Rebose (m³)`) y `ComparisonChartsPanel` (barras excluyentes + curvas PTAR `31`).
5. **`Flujo Máx.` (`MaxFlowPanel`):** resume $F_{\max} = 0.35915\;\text{m}^3/\text{s}$ y el corte mínimo (`P28, P3, P43, P53`), tabla de estimaciones `0%–200%` de $F_{\max}$ (doble clic simula ese `% F_max` en el escenario extra) y gráfica de saturación con meseta en el tope físico (`120%`).

### 2.4 Renderizado 2D (`src/gui/canvas/`)

El subsistema 2D está separado en `NetworkCanvas` (eventos e interacción), `CanvasLayoutEngine` (geometría, proyección y colocación anti-colisión de etiquetas/placas) y `CanvasRenderer` (pintado sobre `QPainter`):
- **Zoom y paneo:** zoom centrado en el cursor en rango `[0.55, 4.5]`, arrastre panorámico, doble clic `reset_view()`, barra flotante `+ / − / ⟲` y tooltip contextual.
- **Animación y telemetría:** interpolación suave de colores, partículas direccionales tipo flecha rellena según velocidad efectiva de Manning, halos de sobrecarga (`#FCA5A5`), anillos concéntricos de almacenamiento/rebose (`surface_flooding_m3` / `active_surface_ponding_m3`), marcadores de obstrucción/cambio de diámetro (`[OBST XX%]`, `[ØXX"]`) y tramos aislados de PTAR `31`.

---

## 3. Modos de Operación, Escenarios y Consideraciones del Modelo

### 3.1 Modos de Simulación y Operación Existentes en el Código

1. **Escenarios de precipitación (`data/csv/precipitation_scenarios.csv`):**

| ID | Condición (Dataset) | Nombre UI (ES) | Intensidad $I$ (mm/h) | Comportamiento Típico (Config. por Defecto) |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `Dry weather` | Tiempo seco | `0.0` | Sin lluvia ni $Q_{\text{san}}$ por defecto ($0.000\;\text{m}^3/\text{s}$); toda la red en `0.0 %`. |
| 2 | `Light rain` | Lluvia ligera | `10.0` | Saturación de fuentes y cuellos (`20` críticas `>75%`, `18` sobrecargadas `>100%` al `120%`). |
| 3 | `Moderate rain` | Lluvia moderada | `30.0` | Escenario base CLI/GUI; demanda racional $6,757.5\%$ de $F_{\max}$, tope `120%` y alto rebose en fuentes. |
| 4 | `Heavy rain` | Lluvia fuerte | `60.0` | Presurización máxima en el tope `120%` (`173,503 m³` rebosados). |
| 5 | `Extreme rain` | Lluvia extrema | `100.0` | Misma conducción interna limitada por tope `120%`, con `289,996 m³` de rebose superficial. |

2. **Modos de distribución entre nodos fuente (`SimulationConfig.source_distribution`, `engine.py`):**
   - **`"capacity"` (*Por capacidad*, valor por defecto):** reparte el caudal pluvial efectivo proporcionalmente a la capacidad instalada de salida de cada nodo fuente:
     $$w_s = \frac{\sum_{e \in \text{out}(s)} Q_{\max,e}}{\sum_{s' \in S} \sum_{e \in \text{out}(s')} Q_{\max,e}}$$
   - **`"equal"` (*Uniforme `1/8`*):** reparte el caudal pluvial en partes iguales entre todas las fuentes activas ($w_s = 1 / |S|$, con $|S| = 8 \implies 12.5\%$ cada una), **equivalente exactamente a dividir el área total de la cuenca (`388.0 ha`) entre los 8 nodos fuente (`~48.5 ha` por nodo)**.
3. **Modos de admisión en entradas (`SimulationConfig.admission_mode`, `engine.py`):**
   - **`"source_local"` (predeterminado):** cada fuente admite hasta $(U_{\text{tope}}/100)\cdot Q_{\max,\text{fuente}}$ (`0.59427 m³/s` en conjunto al `120%`), permitiendo que todas las tuberías de cabecera alcancen el tope físico mientras el excedente rebosa en rejilla.
   - **`"system_fmax"`:** limita la admisión agregada directamente a $(U_{\text{tope}}/100)\cdot F_{\max}$.
4. **Reglas de reparto en nodos de bifurcación (`SimulationConfig.split_rule`):**
   - **`"proportional"` (*Proporcional*, valor por defecto):** divide proporcionalmente a $Q_{\max,\text{ef},e}$ de cada salida.
   - **`"equal"` (*Equitativa*):** divide por igual ($w_e = 1/k$).
5. **Perfil temporal de lluvia:** bloque **uniforme** constante, $I_{\text{ef}}(t) = I_{\text{media}}$ para $0 < t \le t_{\text{lluvia}}$ y $0$ para $t > t_{\text{lluvia}}$.
6. **Perfiles de carga pluvial y escenario extra `% F_max`:** `Lluvia real (100%)`, `Calibrar a F_max` ($\approx 1.48\%$ ingreso) y `Extra: Demanda calibrada (% F_max)`.
7. **Modos cartográficos:** `"instant"`, `"peak"` y `"overload_minutes"` (tanto en 2D como en 3D).
8. **Intervenciones en vivo (`PipeIntervention`) y modos CLI:** obstrucción `0–100%`, cambio de diámetro comercial y exportación `--report`, `--report-docx`, `--technical-docx`.

### 3.2 Supuestos y Consideraciones Hidráulicas del Motor

Implementados en `src/simulation/models.py` y `src/simulation/engine.py`:
1. **Hidrología por Método Racional agregado:** convierte lluvia sobre la cuenca ($C=0.75$, $A=388.0\;\text{ha}$) mediante $0.00278 \cdot C \cdot I(t) \cdot A$ con `ingress_factor = 1.0` por defecto.
2. **Caudal sanitario base ($Q_{\text{san}}$):** `0.0 m³/s` por fuente por defecto (configurable para tiempo seco).
3. **Flujo uniforme por paso (Manning):** no resuelve las ecuaciones completas de Saint-Venant (inercia, remanso ni lámina libre presurizada, a diferencia de simuladores como EPA SWMM).
4. **Tránsito cinemático continuo mediante sub-pasos internos:** $\Delta t_{\text{sim}} \le \min(\Delta t_{\text{usuario}},\; 10\;\text{s},\; 0.25 \cdot t_{\min,\text{red}})$ y agenda en `PriorityQueue` por `arrival_time_s`, garantizando invariancia ante $\Delta t$.
5. **Orden topológico:** barrido nodal en cada sub-paso según `topological_sort(graph)`.
6. **Pozos finitos, rebose acumulado y recesión transitoria:** capacidad de pozo `max_manhole_storage_m3 = 4.0 m³`; el exceso pasa a `surface_flooding_m3` (conservado en el balance global de masa) y alimenta `active_surface_ponding_m3`, que decae post-tormenta con constante $\tau = 18.0\;\text{min}$ (`ponding_decay = exp(-dt / 18.0)` menos `0.25 * dt` cuando cesa el derrame) para representar el escurrimiento visual de charcos en 2D y 3D.
7. **Horizonte por defecto:** `duration_min = 90.0 min`, `storm_duration_min = 60.0 min`, `dt_min = 1.0 min` (`91` instantáneas).

---

## 4. Lógica Matemática del Manejo de Porcentajes de Uso y Clasificación

### 4.1 Capacidad Hidráulica Máxima ($Q_{\max}$) e Intervenciones

Cuando $Q_{\max}$ se calcula desde cero (`src/io/data_loader.py`), se usa Manning a tubo lleno ($R_h = D_i / 4$, $A_i = \pi D_i^2 / 4$):
$$Q_{\max,i} = \frac{1}{n_i}\,A_i\,\left(\frac{D_i}{4}\right)^{2/3}\,S_i^{1/2}$$

Ante una `PipeIntervention(pipe_id, obstruction_pct, diameter_in_override)`, `resolve_pipe_hydraulics()` (`src/simulation/models.py:39-62`) escala capacidades y velocidades según Manning ($Q \propto D^{8/3}$ y $V \propto D^{2/3}$):
$$\text{scale}_D = \frac{D_{\text{ef},i}}{D_{i}}, \qquad Q_{\text{diam},i} = Q_{\max,i} \cdot \text{scale}_D^{8/3}, \qquad V_{\text{ef},i} = V_i \cdot \text{scale}_D^{2/3}$$
$$f_{\text{apertura},i} = \max\!\left(0.0,\; 1.0 - \frac{p_{\text{obst},i}}{100}\right), \qquad Q_{\max,\text{ef},i} = Q_{\text{diam},i} \cdot f_{\text{apertura},i}, \qquad t_{\text{trans},\text{ef},i} = \frac{L_i}{V_{\text{ef},i}}$$

### 4.2 Porcentaje de Utilización Acotado, Caudal Conducido y Flujo Máximo ($F_{\max}$)

1. **Volúmenes y caudales en el tramo $i = (u \to v)$:**
   - Volumen demandado: $V_{\text{dem},i} = V_{\text{disp},u} \cdot w_i$.
   - Capacidad del sub-paso: $V_{\text{cap},i} = Q_{\max,\text{ef},i} \cdot \Delta t_{\text{sim}}$.
   - Volumen conducido: $V_{\text{env},i} = \min(V_{\text{dem},i}, V_{\text{cap},i})$; exceso retenido aguas arriba: $V_{\text{exc},i} = \max(0, V_{\text{dem},i} - V_{\text{cap},i})$.
   - Caudal conducido: $Q_{\text{cond},i}(t) = V_{\text{env},i} / \Delta t_{\text{sim}} \le Q_{\max,\text{ef},i}$.
   - Caudal de demanda total sobre el tramo:
     $$Q_{\text{dem},i}(t) = \max\!\left(\frac{V_{\text{dem},i}}{\Delta t_{\text{sim}}},\; Q_{\text{cond},i}(t),\; \frac{V_{\text{tránsito},i}}{t_{\text{trans},\text{ef},i}}\right)$$
2. **Tope físico $U_{\text{tope}}$ (`120 %` por defecto) y Ford-Fulkerson:**
   - `ford_fulkerson_max_flow()` determina $F_{\max} = 0.35915\;\text{m}^3/\text{s}$ y su corte mínimo (`P28, P3, P43, P53`).
   - En tubo cerrado (`eff_q_max <= 1e-12`): `is_closed = True`, $Q_{\text{cond},i} = 0$, $O_i(t) = 0.0\%$ y `is_overloaded = False`.
   - En tubo abierto:
     $$U_{\text{sis}}(t) = \min\!\left(U_{\text{tope}},\; \frac{Q_{\text{req}}(t)}{F_{\max}} \times 100\right), \qquad O_i(t) = \min\!\left(U_{\text{tope}},\; \frac{Q_{\text{dem},i}(t)}{Q_{\max,\text{ef},i}} \times 100\right)$$
   - `demand_ratio_pct` y `system_demand_ratio_pct` conservan la relación sin recorte para auditoría técnica y desempate en `rank_critical_pipes()`.
3. **Máximos y persistencia (`engine.py`):** `peak_pipe_utilization[pid]`, `peak_pipe_demand_ratio[pid]` y `pipe_overloaded_minutes[pid]` (acumula $+\Delta t_{\min}$ por cada paso $k \ge 1$ con $O_i(t_k) > 100\%$).

### 4.3 Umbrales Exactos de Clasificación Visual y Estadística

Definidos en `src/algorithms/analysis.py` (`classify_utilization`) y `src/gui/theme.py` (`COLOR_SCALE_LEGEND`):

| Banda | Rango de $U_i(t)$ (%) | Etiqueta Oficial | Color Hex | Flags booleanos |
| :---: | :--- | :--- | :---: | :--- |
| 0 | $0\% \le U \le 25\%$ | Baja utilización | `#22c55e` | `is_critical=False`, `is_overloaded=False` |
| 1 | $25\% < U \le 50\%$ | Utilización moderada | `#eab308` | `is_critical=False`, `is_overloaded=False` |
| 2 | $50\% < U \le 75\%$ | Utilización alta | `#f97316` | `is_critical=False`, `is_overloaded=False` |
| 3 | $75\% < U \le 100\%$ | Cercana a capacidad máxima | `#ef4444` | **`is_critical=True`**, `is_overloaded=False` |
| 4 | $U > 100\%$ | Capacidad excedida | `#991b1b` | **`is_critical=True`**, **`is_overloaded=True`** |

- Conjuntos separados: `near_capacity_pipe_ids` ($75\% < U \le 100\%$), `overloaded_pipe_ids` ($U > 100\%$) y su unión acumulada `ever_critical_pipes`.
- Ranking `rank_critical_pipes()` usa `PriorityQueue` con clave `(-utilization_pct, -demand_ratio_pct)`.

---

## 5. Procedimiento Matemático Paso a Paso de las Salidas del Inspector y Resumen

Referencia numérica exacta verificada contra `SewerSimulationEngine` en **Escenario 3 — Lluvia moderada ($I = 30\;\text{mm/h}$)** en **$t = 30.0\;\text{min}$** con configuración por defecto (`duration_min=90.0`, `storm_duration_min=60.0`, `dt_min=1.0`, `ingress_factor=1.0`, `Q_san=0.0 m³/s`, `source_distribution="capacity"`, `split_rule="proportional"`, `V_max=4.0 m³`, `max_physical_utilization_pct=120.0`, `admission_mode="source_local"`).

### 5.1 Cálculo en Nodos (Referencia: `NODO 20 (FUENTE)` en $t = 30.0\;\text{min}$)

Para `NODO 20 (FUENTE)` (salida `P39`: $20 \to B$, $D=8" = 0.2032\;\text{m}$, $L=222.21\;\text{m}$, $Q_{\max}=0.02965436\;\text{m}^3/\text{s}$, $V=0.91443\;\text{m/s}$, $t_{\text{trans}}=243.00\;\text{s} \approx 4.05\;\text{min}$):

1. **Demanda pluvial del Método Racional en la cuenca:**
   $$Q_{\text{racional}} = 0.00278 \cdot 0.75 \cdot 30.0 \cdot 388.0 = 24.2694\;\text{m}^3/\text{s}$$
2. **Ponderación hacia el Nodo 20 (`source_distribution = "capacity"`):**
   $$C_{\text{total, fuentes}} = 0.49522283\;\text{m}^3/\text{s}, \qquad w_{20} = \frac{0.02965436}{0.49522283} = 0.0598808344\;(5.9881\%)$$
   $$Q_{\text{req},20} = 24.2694 \cdot w_{20} = 1.45327192\;\text{m}^3/\text{s}$$
3. **Admisión local acotada al tope físico `120 %` (`source_local`):**
   - El Nodo 20 admite como máximo $(120/100) \cdot Q_{\max,P39} = 1.20 \times 0.02965436 = \mathbf{0.03558523\;\text{m}^3/\text{s}}$ (`inflow_m3s`).
   - La diferencia $1.45327192 - 0.03558523 = 1.41768669\;\text{m}^3/\text{s}$ rebosa directamente en rejilla hacia superficie (`inlet_overflow`), mientras que los `0.03558523 - 0.02965436 = 0.00593087 m³/s` excedentes sobre $Q_{\max,P39}$ llenaron primero el pozo hasta `4.000 m³` y luego suman al rebose superficial (`flooding_rate_m3s = 1.42362 m³/s`).
4. **Caudal de salida y utilización en `P39`:**
   - Salida física conducida: $Q_{\text{out},20} = Q_{\text{cond},P39} = \mathbf{0.02965436\;\text{m}^3/\text{s}}$.
   - Demanda sobre `P39` (admitido en el paso + `4.000 m³` retenidos en pozo disponibles en el minuto): $0.03558523 + 4.000/60 = 0.10225189\;\text{m}^3/\text{s}$ $\implies$ razón de demanda `344.81%` (`3.45×`), acotada por el tope físico a **`utilization_pct = 120.00%`**, con **`7.4136 m³`** en tránsito sobre `P39`.
5. **Rebose acumulado y charco activo en el Nodo 20 ($t = 30.0\;\text{min}$):**
   - Volumen solicitado acumulado: $1.45327192 \times 1800 = 2,615.8895\;\text{m}^3$; enviado a `P39`: $53.3778\;\text{m}^3$; almacenado en pozo: `4.0000 m³`:
     $$V_{\text{rebose},20}(30.0) = 2,615.8895 - 53.3778 - 4.0000 = \mathbf{2,558.51\;\text{m}^3}$$
   - Lámina superficial transitoria con decaimiento exponencial ($\tau = 18.0\;\text{min}$): `active_surface_ponding_m3 = 1,280.99 m³`.

### 5.2 Cálculo del Resumen del Escenario (Escenario 3 en $t = 30.0\;\text{min}$)

| Métrica del Resumen | Valor exacto (Esc. 3, $t=30$) | Origen en código | Definición |
| :--- | :--- | :--- | :--- |
| `Flujo máx. (FF)` | `0.3591 m³/s` | `result.system_max_flow_m3s` | $F_{\max} = 0.35915\;\text{m}^3/\text{s}$; corte mínimo: `P28, P3, P43, P53`. |
| `Uso sistema (FF)` | `120.0% (Dem. 6757.5%)` | `snap.system_utilization_pct` | $\min(120,\; 24.2694 / 0.35915 \times 100)$. |
| `Admitido / Reb.` | `0.5943 / 23.6751 m³/s` | `snap.admitted_inflow_m3s`, `inlet_overflow_m3s` | Tope local combinado $1.20 \times 0.49522 = 0.59427\;\text{m}^3/\text{s}$ y exceso en rejilla. |
| `Entrada acum.` | `43,684.92 m³` | `snap.cumulative_inflow_m3` | $24.2694\;\text{m}^3/\text{s} \times 1800\;\text{s}$. |
| `Descarga PTAR 31` | `87.94 m³ (pico 0.3078 m³/s)` | `snap.cumulative_sink_discharge_m3`, `result.peak_sink_discharge_m3s` | Volumen evacuado hasta $t=30$ y caudal pico global en `31`. |
| `Pozos / Tránsito` | `44.79 / 704.36 m³` | `snap.total_manhole_storage_m3`, `total_pipe_transit_m3` | Retención en los `46` pozos y agua viajando en las `59` tuberías. |
| `Rebose superf.` | `42,847.83 m³` | `snap.total_surface_flooding_m3` | Rebose acumulado total en todos los nodos hasta $t=30$. |
| `Error balance` | `5.675e-10 m³` (máx `1.935e-09 m³`) | `snap.mass_balance_error_m3`, `result.max_mass_balance_error_m3` | $|43,684.92 - (87.9447 + 44.7855 + 704.3642 + 42,847.8256)|$. |
| `Críticas / Sobrec.` | `20` / `18` tuberías (unión `21`) | `result.ever_near_capacity_pipes`, `ever_overloaded_pipes` | Bandas `>75–100%` y `>100%` en todo el horizonte `[0, 90] min`. |

---

## 6. Módulo de Visualización Hidráulica 3D Nativa (`src/gui/view3d/`)

Implementado integralmente sobre `QPainter` (`PySide6` puro) sin dependencias OpenGL externas:

- **Inferencia altimétrica (`elevation.py`):** `compute_network_elevations()` normaliza pendientes (guardia automática `%` vs `m/m`), ejecuta **Bellman-Ford inverso multi-sumidero** (`z = 0` en todos los sumideros, inmune a ciclos), interpola componentes desconectados con **IDW** ($k = 3$), calcula la rasante hidráulica de referencia $z_{\text{suelo},i} = z_i + \max(1.5, 1.5 \cdot D_{\max,i})$ (etiquetada explícitamente como planta esquemática) y subdivide la superficie en una malla de $10 \times 10$ celdas para *Z-sorting*.
- **Cámara y primitivas 3D (`projection.py`):** `OrbitCamera` proyecta `(x, y, z)` con rotación orbital `(yaw, pitch)`, zoom y paneo; primitivas sombreadas para cápsulas de tuberías (`draw_capsule_3d`), cilindros piezométricos (`draw_vertical_cylinder_3d`), elipses proyectadas (`draw_projected_ellipse_3d`) y quads de terreno (`draw_terrain_quad`).
- **Escena 3D de cuenca (`basin_3d_widget.py`):** `Basin3DWidget` integra:
  - Malla de terreno con sombreado direccional Lambertiano (*hillshading*) y controles flotantes `Resetear cámara`, `Suelo: 0%/45%/100%` y `Escala Z: 1x/3x/5x`.
  - Fustes verticales de pozos 3D hasta la rasante, rejillas en fuentes, tapas en pozos y **tanque cilíndrico para la PTAR Punta Canoa (`Nodo 31`)**.
  - Columnas piezométricas dinámicas, **línea de gradiente hidráulico (HGL)** punteada entre nodos con carga activa, **partículas 3D direccionales tipo flecha rellena** animadas según velocidad de Manning y **charcos superficiales transitorios** gobernados por `active_surface_ponding_m3` en modo `instant` (o máximos globales en `peak` / `overload_minutes`).
  - Picking bidireccional 2D↔3D, tooltips y proyección directa en 3D de animaciones **BFS/DFS** y **Corte Mínimo de Ford-Fulkerson** (con insignias `{pid} CORTE`).
- **Visor 3D de tramo (`pipe_inspector_3d.py`):** `PipeInspector3DWidget` incrustado en tarjeta colapsable de `InspectorPanel` muestra corte longitudinal inclinado del tramo y su pozo aguas arriba, lámina $\rho = \min(1, U/100)$, depósitos de obstrucción parcial y el caso borde de **obstrucción al 100 %** (`is_closed` / `eff_q_max <= 1e-12`) con tapón físico rayado, represamiento aguas arriba (`BLOQUEADA 100% · REPRESADA`) o estado seco (`SIN DEMANDA`) sin división entre cero.
