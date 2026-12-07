# Documento Técnico — Simulación y Visualización del Flujo en la Red de Alcantarillado de Ciudad Bicentenario

**Institución y Programa:** Universidad de Cartagena — Ingeniería de Sistemas  
**Asignatura:** Estructuras de Datos  
**Docente:** Juan Carlos García Ojeda  
**Autores:** Lionny Lin Li, María Alejandra Ramos Naizir, Daniel Esteban Borre Caro  
**Caso de estudio:** Macroproyecto Ciudad Bicentenario, Cartagena de Indias (Descarga final: PTAR Punta Canoa, Nodo `31`)  
**Lenguaje y GUI:** Python 3.11+ + PySide6 + Matplotlib (`QPainter` 2D/3D nativo)

---

## 1. Introducción

El presente documento describe el diseño, las estructuras de datos, los algoritmos, el motor de simulación temporal y la visualización cartográfica 2D y 3D desarrollados para analizar el comportamiento hidráulico simplificado de la red de alcantarillado de Ciudad Bicentenario ante cinco escenarios de precipitación (`Dry weather`, `Light rain`, `Moderate rain`, `Heavy rain`, `Extreme rain`) y un modo extra parametrizado por porcentaje de capacidad máxima del sistema (`% F_max`).

La red suministrada en `DataSetBicentenario.xlsx` (y exportada a `data/csv/`) está conformada por **46 vértices** (8 alcantarillas fuente, 37 pozos de inspección intermedios y 1 sumidero terminal en la PTAR de Punta Canoa, nodo `31`) conectados mediante **59 tuberías dirigidas** (`P1` a `P59`) que suman una longitud total de **19,163.57 m** (19.16 km).

---

## 2. Arquitectura del Software

El proyecto sigue una arquitectura modular desacoplada por responsabilidades:

- `src/data_structures/`: Implementaciones propias (desde cero, sin `collections` ni `heapq`) de las seis estructuras de datos obligatorias (`HashTable`, `LinkedList`, `Queue`, `PriorityQueue`, `Stack`, `DirectedGraph`).
- `src/algorithms/`: Algoritmos de recorrido (`bfs`, `dfs`, `topological_sort`), flujo máximo y corte mínimo (`ford_fulkerson_max_flow`), búsqueda y trazado (`find_node`, `find_pipe`, `search_entities`, `trace_downstream`, `trace_upstream`, `find_isolated_from_sinks`, `compute_source_attribution`), y clasificación/ranking de criticidad (`classify_utilization`, `classify_overload_persistence`, `rank_critical_pipes`).
- `src/io/`: Carga y validación estricta de datos desde Excel (`.xlsx`) y carpetas CSV (`data_loader.py`).
- `src/simulation/`: Motor discreto-temporal conservativo de masa (`engine.py`), modelos e intervenciones (`models.py`), estimador por `% de F_max` (`max_flow_estimator.py`), comparador multiescenario (`comparison.py`), figuras a una columna (`charts_export.py`) y generadores de reportes Markdown/CSV (`reporter.py`) y Word `.docx` con ecuaciones OMML (`docx_exporter.py`, `omml_equations.py`).
- `src/gui/`: Aplicación de escritorio modular en **PySide6 + Matplotlib** dividida en 4 capas:
  - Estado y trabajadores asíncronos: `state.py`, `workers.py`.
  - Sistema visual y componentes: `theme.py`, `icons.py`, `widgets.py`, `mpl_canvas.py`.
  - Lienzo cartográfico 2D (`canvas/`: `network_canvas.py`, `layout.py`, `renderer.py`) y **Visualización Hidráulica 3D Nativa** (`view3d/`: `basin_3d_widget.py`, `pipe_inspector_3d.py`, `elevation.py`, `projection.py`).
  - Paneles especializados (`panels/`: `top_bar.py`, `controls_panel.py`, `center_panel.py`, `inspector_panel.py`, `critical_panel.py`, `charts_panel.py`, `comparison_panel.py`, `max_flow_panel.py`, `tour_overlay.py`) y orquestador principal (`app.py`).
- `tests/`: Suite de **57 pruebas unitarias** automatizadas con `unittest`.

---

## 3. Estructuras de Datos Implementadas

Todas las estructuras centrales fueron implementadas sin delegar lógica de grafos ni colecciones avanzadas a librerías externas:

| Estructura | Archivo | Implementación | Aplicación en el Proyecto | Complejidad |
|---|---|---|---|---|
| **Grafo Dirigido** | `src/data_structures/graph.py` | Vértices (`ManholeNode`) y aristas (`PipeEdge`) con adyacencia directa e inversa | Modelado topológico e hidráulico de alcantarillas, pozos y tuberías | $O(V + E)$ espacio |
| **Lista de Adyacencia** | `src/data_structures/linked_list.py` | Lista doblemente enlazada usada por cada nodo en `_adj` y `_radj` | Almacenamiento de tuberías salientes y entrantes por vértice | $O(1)$ inserción |
| **Cola (FIFO)** | `src/data_structures/queue.py` | Cola respaldada por `LinkedList` propia | Recorrido BFS, trazado aguas arriba/abajo, Edmonds-Karp y ordenamiento topológico | $O(1)$ enqueue/dequeue |
| **Cola de Prioridad** | `src/data_structures/priority_queue.py` | Min-Heap binario propio con desempate FIFO determinista | Programación de llegadas por tiempo de tránsito $t_i$ y ranking de tuberías críticas | $O(\log n)$ push/pop |
| **Pila (LIFO)** | `src/data_structures/stack.py` | Pila respaldada por `LinkedList` propia | Recorrido DFS iterativo y reconstrucción de caminos hacia el nodo `31` | $O(1)$ push/pop |
| **Tabla Hash** | `src/data_structures/hash_table.py` | Encadenamiento separado con rehash dinámico ($\alpha > 0.75$) | Consulta instantánea de nodos/tuberías por ID y registro de visitados/estado | $O(1)$ promedio |
| **Lista Enlazada** | `src/data_structures/linked_list.py` | Lista doblemente enlazada | Historial completo de instantáneas `TimeStepSnapshot` para consulta temporal | $O(1)$ append, iteración bidireccional |

---

## 4. Algoritmos Implementados

1. **BFS (`src/algorithms/traversals.py`)**: Explora la red por niveles de saltos desde un nodo origen usando `Queue` y `HashTable`. Reconstruye el camino más corto en saltos mediante `Stack` y genera fotogramas animados (`bfs_anim_frames`).
2. **DFS (`src/algorithms/traversals.py`)**: Explora en profundidad de forma iterativa usando `Stack`, evitando desbordamientos de pila y reconstruyendo rutas dirigidas hasta la PTAR `31` (`dfs_anim_frames`).
3. **Ordenamiento Topológico de Kahn (`src/algorithms/traversals.py`)**: Verifica que la red es un Grafo Acíclico Dirigido (DAG: `46/46` nodos ordenados sin ciclos) y define el orden determinista de propagación en cada sub-paso hidráulico.
4. **Flujo Máximo y Corte Mínimo — Ford-Fulkerson / Edmonds-Karp (`src/algorithms/max_flow.py`)**: Conecta las 8 fuentes desde una súper-fuente virtual y los sumideros hacia un súper-sumidero, encontrando caminos aumentantes con `Queue` propia. Determina $F_{\max} = 0.35915\;\text{m}^3/\text{s}$ y el corte mínimo (`P28, P3, P43, P53`).
5. **Búsqueda, Trazado y Trazabilidad (`src/algorithms/queries.py`)**: Consultas exactas $O(1)$ por identificador y filtrado por subcadenas (incluyendo alias `"ptar"`, `"punta canoa"` hacia el nodo `31`), trazado aguas arriba/abajo, detección de nodos aislados ante cierres (`find_isolated_from_sinks`) y atribución porcentual de fuentes (`compute_source_attribution`).
6. **Clasificación y Ranking (`src/algorithms/analysis.py`)**: Implementa la escala oficial de cinco colores de la Sección 7, clasifica persistencia de sobrecarga y ordena las tuberías mediante `PriorityQueue` propia.

---

## 5. Modelo de Simulación Temporal y Supuestos

### 5.1 Estimación de Caudal de Entrada (Método Racional) y Distribución en Fuentes
Para una cuenca con coeficiente de escorrentía $C = 0.75$ y área $A = 388\;\text{ha}$:

$$Q_{\text{racional}}(t) = 0.00278 \cdot C \cdot I(t) \cdot A$$

El caudal pluvial se distribuye entre los 8 nodos fuente (`1, 6, 9, 17, 18, 19, 20, 27`) mediante selector configurable:
- **`"capacity"` (*Por capacidad*, predeterminado):** pondera por la capacidad instalada de salida de cada nodo fuente, evitando castigar artificialmente cabeceras de `8"`.
- **`"equal"` (*Uniforme `1/8`*):** asigna `1/8` del caudal a cada fuente, lo cual equivale exactamente a dividir el área de la cuenca en `388.0 / 8 = 48.5 ha` por nodo fuente.

La interfaz ofrece el perfil oficial `Lluvia real (100%)` ($f_{\text{ing}} = 1.0$, $Q_{\text{san}} = 0.0$), calibración analítica `Calibrar a F_max` ($f_{\text{ing}} \approx 1.48\%$ para igualar $F_{\max}$ en Escenario 3), caudal sanitario opcional y el escenario extra `Demanda calibrada (% F_max)`.

### 5.2 Tiempos de Tránsito y Cola de Prioridad
Cada tubería $i$ utiliza la capacidad precalculada $Q_{\max,i}$ (Manning) para obtener su velocidad de referencia a tubo lleno:

$$V_i = \frac{Q_{\max,i}}{\pi D_i^2 / 4}, \qquad t_i = \frac{L_i}{V_i}$$

En la red de Ciudad Bicentenario, $V_i \in [0.914, 1.684]\;\text{m/s}$ y $t_i \in [0.81, 18.05]\;\text{min}$. Internamente el motor integra con sub-pasos continuos $\Delta t_{\text{sim}} \le \min(\Delta t_{\text{usuario}}, 10\;\text{s}, 0.25\,t_{\min})$ y agenda cada paquete de flujo en una `PriorityQueue` global ordenada por `arrival_time_s`, evitando el teletransporte del agua y garantizando invariancia ante cambios de $\Delta t$.

### 5.3 Tope Físico (120 %), Pozos Finitos, Recesión de Charcos y Conservación de Masa
- En bifurcaciones con múltiples salidas, el caudal se reparte de forma **proporcional a $Q_{\max,\text{ef}}$** (`proportional`, predeterminado) o **equitativa** (`equal`).
- Cada fuente admite localmente hasta $(U_{\text{tope}}/100)\cdot Q_{\max,\text{fuente}}$ (`0.59427 m³/s` combinados al tope predeterminado de `120%`), mientras el uso del sistema $U_{\text{sis}}(t)$ se evalúa respecto a $F_{\max} = 0.35915\;\text{m}^3/\text{s}$ y tanto $U_{\text{sis}}(t)$ como $O_i(t)$ se estabilizan al alcanzar `120%`. El caudal conducido aguas abajo se acota físicamente a $Q_{\max,\text{ef},i}$ y la relación sin recorte se conserva en `demand_ratio_pct`.
- Cada pozo tiene capacidad finita $V_{\text{pozo,max}} = 4.0\;\text{m}^3$; al superarse, el excedente pasa a **rebose superficial acumulado** (`surface_flooding_m3`), cerrando la conservación exacta de masa en todo instante $t$ (error $\sim 10^{-9}\;\text{m}^3$):

$$V_{\text{inyectado}}(t) = V_{\text{PTAR}}(t) + V_{\text{pozos}}(t) + V_{\text{tránsito}}(t) + V_{\text{rebose}}(t)$$

- Adicionalmente, cada nodo registra la lámina superficial transitoria `active_surface_ponding_m3`, que decae progresivamente tras cesar la lluvia ($\tau = 18.0\;\text{min}$) para representar el drenaje y escurrimiento visual en 2D/3D sin alterar la auditoría exacta de `surface_flooding_m3`.

---

## 6. Visualización Cartográfica 2D y Módulo 3D Nativo (`src/gui/view3d/`)

La interfaz PySide6 ofrece conmutación directa **`2D | 3D`** compartiendo telemetría KPI, modos de mapa (`Instantáneo O(t)`, `Pico Máximo`, `Minutos en Sobrecarga`) y reproductor temporal:
- **Inferencia altimétrica (`elevation.py`):** al no existir cotas topográficas en el Excel, aplica **Bellman-Ford inverso multi-sumidero** ($z = 0$ en PTAR `31`, guardia automática `%` vs `m/m`), interpolación espacial **IDW** ($k = 3$) para componentes desconectados, cálculo de rasante de referencia y malla de $10\times 10$ celdas con *hillshading* direccional y *Z-sorting* por pintor.
- **Escena 3D orbital (`Basin3DWidget`):** rotación `(yaw, pitch)`, zoom y paneo; controles `Suelo (0%/45%/100%)` y `Escala Z (1x/3x/5x)`; fustes verticales de pozos, tanque PTAR Punta Canoa, columnas piezométricas, línea de gradiente hidráulico (HGL), partículas 3D direccionales tipo flecha rellena animadas según velocidad de Manning, charcos superficiales con recesión post-tormenta, picking bidireccional 2D↔3D y resaltado 3D de BFS/DFS/Corte Mínimo.
- **Visor 3D de tramo (`PipeInspector3DWidget`):** corte longitudinal inclinado dentro del Inspector mostrando la lámina de agua, obstrucciones parciales y el tapón físico con represamiento aguas arriba en cierres al `100 %`.

---

## 7. Resultados, Evidencia Visual y Validación (57 Pruebas)

Con los parámetros oficiales por defecto (simulación `90 min`, lluvia uniforme `60 min`, $\Delta t = 1\;\text{min}$, $f_{\text{ing}} = 100\%$, reparto por capacidad instalada en fuentes, $Q_{\text{san}} = 0.0\;\text{m}^3/\text{s}$, tope `120%`), los reportes completos se generan automáticamente en [`REPORTE_ESCENARIOS.md`](REPORTE_ESCENARIOS.md), [`REPORTE_ESCENARIOS.docx`](REPORTE_ESCENARIOS.docx), `REPORTE_ESCENARIOS_tuberias.csv` y el entregable maestro a dos columnas [`DOCUMENTO_TECNICO.docx`](DOCUMENTO_TECNICO.docx).

### 7.1 Evidencia Visual (`docs/screenshots/`)

- **Vista general 2D:** `00_vista_general.png`.
- **Motor hidráulico (sub-pasos, rebose `4.0 m³`, intervenciones `Antes vs. Después`, reglas):** `01_1_subpasos_transit.png`, `01_2_almacenamiento_rebose.png`, `01_3a_intervencion_mapa.png`, `01_3b_antes_despues.png`, `01_4_reglas_gui.png`.
- **Algoritmos (BFS `Queue`, DFS `Stack`, `Aislar cuenca`, nodos desconectados, fuentes `F1..F27`, persistencia, Ford-Fulkerson):** `02_1a_bfs_queue.png`, `02_1b_dfs_stack.png`, `02_2_aguas_arriba_aislar.png`, `02_3_nodos_desconectados.png`, `02_4_composicion_fuentes.png`, `02_5_persistencia_sobrecarga.png`, `02_6_ford_fulkerson_estimacion.png`.
- **GUI cartográfica 2D y 3D (3 modos, zoom + rebose, `twinx()` + perfil longitudinal, Tour Guiado, comparación, modo compacto y módulo 3D):** `03_1a_modo_instantaneo.png`, `03_1b_modo_pico.png`, `03_1c_modo_sobrecarga.png`, `03_2_canvas_zoom_rebose.png`, `03_3a_hidrograma_twinx.png`, `03_3b_perfil_longitudinal.png`, `03_4_recorrido_guiado.png`, `03_5a_comparacion_escenarios.png`, `03_5b_ui_compacta.png`, `03_6a_vista_3d_cuenca.png`, `03_6b_vista_3d_algoritmos.png`, `03_6c_visor_3d_tramo.png`.
- **CLI, exportación CSV y 57 pruebas unitarias:** `04_1_carga_export_csv.png`, `04_2_cli_reportes.png`, `04_3_tests_suite.png`.

### 7.2 Cobertura de Pruebas

La suite automatizada (`python -m unittest discover -s tests -v`) ejecuta **57 pruebas** verificando estructuras propias, cargador Excel/CSV, algoritmos (`BFS`, `DFS`, Ford-Fulkerson, trazado, atribución), motor hidráulico (invariancia $\Delta t$, tope `120%` por rebose, recesión de charcos, masa $\sim 10^{-9}\;\text{m}^3$), vista 3D (`Basin3DWidget`, `PipeInspector3DWidget`, `elevation.py`), exportador DOCX y comportamiento interactivo completo de la GUI PySide6.

---

## 8. Conclusiones y Limitaciones

- La representación mediante grafo dirigido propio permite integrar recorridos clásicos (`BFS`/`DFS`) y flujo máximo (`Ford-Fulkerson`) con un motor temporal discreto que ejecuta 90 pasos en menos de 90 ms.
- Los tramos iniciales de diámetro `8"` (`P31`, `P39`, `P43`, `P4`, `P5`) y las conexiones convergentes (`P25`, `P3`, `P28`) concentran los primeros cuellos de botella y el rebose superficial al incrementarse la intensidad de lluvia, limitando el flujo máximo global del sistema a $F_{\max} = 0.35915\;\text{m}^3/\text{s}$.
- **Limitaciones:** El modelo no resuelve las ecuaciones hidrodinámicas completas de Saint-Venant ni calcula tirantes libres en red presurizada (a diferencia de herramientas profesionales como EPA SWMM); las elevaciones del visor 3D corresponden a una rasante hidráulica inferida de planta esquemática, y el almacenamiento finito en pozos más el rebose superficial constituyen una abstracción volumétrica académica para garantizar conservación de masa y realismo conceptual.
