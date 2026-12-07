# Guía Maestra de Sustentación — Simulador de Red de Alcantarillado (Ciudad Bicentenario)

Manual completo para sustentar el proyecto final ante el docente, alineado directamente con los requisitos, la escala de colores, las estructuras obligatorias y la rúbrica de evaluación de [`GuiaDocente.md`](GuiaDocente.md).

---

## 0. Mapa de Cumplimiento vs. `GuiaDocente.md`

### 0.1 Cobertura de Requisitos Funcionales (`RF01–RF12`)

| Requisito | Qué pide `GuiaDocente.md` | Cómo se implementó en este proyecto | Módulo / Evidencia |
| :--- | :--- | :--- | :--- |
| **RF01** | Carga de información | Carga dual validada desde `DataSetBicentenario.xlsx` y carpeta `data/csv/` (más exportación reversible a CSV). | [`src/io/data_loader.py`](src/io/data_loader.py) |
| **RF02** | Construcción del grafo | Grafo dirigido propio (`DirectedGraph`): **46 vértices** (8 fuentes, 37 pozos, 1 sumidero `31`) y **59 aristas** (`P1–P59`, `19,163.57 m`), validado como DAG sin ciclos. | [`src/data_structures/graph.py`](src/data_structures/graph.py) |
| **RF03** | Visualización | Lienzo cartográfico 2D interactivo (`NetworkCanvas`) con coordenadas de red y conmutación directa a **Vista 3D Nativa** (`Basin3DWidget`). | [`src/gui/canvas/`](src/gui/canvas/network_canvas.py), [`src/gui/view3d/`](src/gui/view3d/basin_3d_widget.py) |
| **RF04** | Selección de escenario | 5 escenarios oficiales (`Tiempo seco` a `Lluvia extrema`) + escenario extra `Demanda calibrada (% F_max)`. | [`src/gui/panels/controls_panel.py`](src/gui/panels/controls_panel.py) |
| **RF05** | Configuración temporal | Duración simulación (`90 min`), duración lluvia (`60 min`), paso $\Delta t$ (`1.0 min`), ingreso pluvial, $Q_{\text{san}}$ y tope físico (`120%`). | [`SimulationConfig`](src/simulation/models.py) |
| **RF06** | Ejecución temporal | Motor discreto con sub-pasos continuos ($\le 10\;\text{s}$) y agenda `PriorityQueue` de tiempos de tránsito $t_i = L_i / V_i$. | [`src/simulation/engine.py`](src/simulation/engine.py) |
| **RF07** | Escala de colores | Escala exacta de 5 bandas: `0–25%` (`#22c55e`), `>25–50%` (`#eab308`), `>50–75%` (`#f97316`), `>75–100%` (`#ef4444`), `>100%` (`#991b1b`). | [`src/algorithms/analysis.py`](src/algorithms/analysis.py), [`src/gui/theme.py`](src/gui/theme.py) |
| **RF08** | Consulta | Búsqueda $O(1)$ y por subcadena/alias (`ptar`, `punta canoa`), tooltips 2D/3D, `InspectorPanel` y gráficas temporales del tramo. | [`src/algorithms/queries.py`](src/algorithms/queries.py), [`src/gui/panels/inspector_panel.py`](src/gui/panels/inspector_panel.py) |
| **RF09** | Control temporal | Iniciar, pausar, reanudar, reiniciar (`Inicio`), paso `-1` / `+1`, selector de velocidad (`1x–10x`) y barra deslizante para consultar instantes pasados (`LinkedList`). | [`src/gui/panels/center_panel.py`](src/gui/panels/center_panel.py) |
| **RF10** | Tuberías críticas | Pestaña `Tuberías Críticas` ordenada por `PriorityQueue` (`rank_critical_pipes`) con filtros excluyentes y modos `Pico Máximo` / `Minutos en Sobrecarga`. | [`src/gui/panels/critical_panel.py`](src/gui/panels/critical_panel.py) |
| **RF11** | Comparación | Pestaña `Comparación` ejecutando los 5 escenarios en segundo plano con tabla completa y gráficas comparativas. | [`src/simulation/comparison.py`](src/simulation/comparison.py), [`src/gui/panels/comparison_panel.py`](src/gui/panels/comparison_panel.py) |
| **RF12** | Reporte | Exportación desde GUI y CLI a Markdown + CSV (`--report`), Word 2 columnas con OMML (`--report-docx`) y Documento Técnico completo (`--technical-docx`). | [`src/simulation/reporter.py`](src/simulation/reporter.py), [`src/simulation/docx_exporter.py`](src/simulation/docx_exporter.py) |

### 0.2 Cobertura de la Rúbrica y Niveles de Desempeño (`GuiaDocente.md`, Sec. 14)

- **Representación por grafos y estructuras propias (20 %):** Todas las estructuras (`DirectedGraph`, `LinkedList`, `Queue`, `PriorityQueue`, `Stack`, `HashTable`) implementadas **desde cero** en [`src/data_structures/`](src/data_structures/__init__.py) sin delegar en `NetworkX`, `collections.deque` ni `heapq`.
- **BFS, DFS y consultas (15 %):** `bfs()`, `dfs()`, `topological_sort()` (Kahn), trazado aguas arriba/abajo, animación paso a paso con visor vivo de `Queue`/`Stack`, y además **Ford-Fulkerson (Edmonds-Karp)** y atribución de fuentes.
- **Simulación temporal y caudales (25 %):** Método Racional, Manning, tránsito no instantáneo en `PriorityQueue`, sub-pasos continuos invariantes a $\Delta t$, pozos finitos (`4.0 m³`), rebose superficial y conservación exacta de masa ($\sim 10^{-9}\;\text{m}^3$).
- **Utilización y sobrecargas (15 %):** Porcentaje $O_i(t)$, escala oficial de 5 colores, persistencia de sobrecarga (`pipe_overloaded_minutes`), ranking con `PriorityQueue`, tope físico configurable (`120%`) y razón de demanda sin recorte.
- **Interfaz gráfica y colores (10 %):** Interfaz modular **PySide6 + Matplotlib** con mapa 2D avanzado, gráficas embebidas y **Visualización Hidráulica 3D Nativa** (`src/gui/view3d/`).
- **Pruebas y validación (10 %):** **57 pruebas unitarias** automatizadas (`tests/`), todas pasando (`OK`).
- **Documentación y sustentación (5 %):** Documentación técnica, reportes `.docx` con OMML, capturas actualizadas y esta guía.
- **Nivel Avanzado (hasta 5.0):** El proyecto cumple explícitamente los ejemplos de nivel 5.0 mencionados en la guía (`distribución elaborada del flujo`, `cola de prioridad`, `almacenamiento temporal en pozos`, `tratamiento avanzado de tiempos de tránsito`, `visualización avanzada [2D + 3D nativo]` y `validación de conservación de masa`).

---

## Parte I — Funcionamiento Básico del Sistema (Fundamentos Obligatorios)

Esta sección explica todo lo que debe quedar **100 % sólido** antes de pasar a las funciones avanzadas: cómo se representa la red, cómo entra y se reparte el agua, cómo viaja en el tiempo y qué algoritmos actúan.

### 1. Representación de la Red y Estructuras de Datos Propias (`src/data_structures/`)

**Idea clave para decir al docente:** *"Ninguna estructura central de grafos o colas fue delegada a librerías externas; todo está construido desde cero en `src/data_structures/`."*

1. **`HashTable[K, V]` (`hash_table.py`):**
   - Implementada con **encadenamiento separado** (cubetas de listas).
   - Factor de carga máximo $\alpha = 0.75$ (capacidad inicial `16`; al superarse hace `_rehash()` al doble).
   - **Complejidad:** $O(1)$ promedio en `put`, `get`, `contains`, `remove`.
   - **Uso:** Indexa nodos y tuberías por ID en `DirectedGraph`, almacena los diccionarios de visitados/padres en `BFS`, `DFS` y `Ford-Fulkerson`.
2. **`LinkedList[T]` (`linked_list.py`):**
   - **Lista doblemente enlazada** con nodos `DoublyLinkedNode` (`__slots__ = ("data", "prev", "next")`), punteros `_head`, `_tail` y tamaño `_size`.
   - **Complejidad:** $O(1)$ en `append`, `prepend`, `pop_front`, `pop_back`; $O(n)$ en `get_at(i)` optimizado desde el extremo más cercano.
   - **Uso:** (a) **Listas de adyacencia** directa `_adj` e inversa `_radj` dentro de `DirectedGraph`, (b) respaldo interno de `Queue` y `Stack`, y (c) **historial temporal** `self.history` de `TimeStepSnapshot` en el motor de simulación (cumpliendo la tabla de la Sección 8 de la guía).
3. **`Queue[T]` (`queue.py`):**
   - Cola FIFO sobre `LinkedList` (`enqueue` = `append`, `dequeue` = `pop_front` en $O(1)$).
   - **Uso:** `bfs()`, `bfs_anim_frames()`, `topological_sort()` (Kahn), `find_isolated_from_sinks()` y búsqueda de caminos aumentantes en `ford_fulkerson_max_flow()`.
4. **`Stack[T]` (`stack.py`):**
   - Pila LIFO sobre `LinkedList` (`push` = `append`, `pop` = `pop_back` en $O(1)$).
   - **Uso:** `dfs()` iterativo (evitando desbordamiento de recursión en Python), `dfs_anim_frames()` y reconstrucción de caminos hacia la PTAR `31`.
5. **`PriorityQueue[T]` (`priority_queue.py`):**
   - **Min-Heap binario** propio sobre arreglo dinámico con tuplas `(priority, _seq, item)` donde `_seq` desempata de manera FIFO estable.
   - **Complejidad:** $O(\log n)$ en `push`/`pop`, $O(1)$ en `peek`.
   - **Uso:** (a) Cola global de eventos de tránsito `_TransitEvent(arrival_time_s)` en `SewerSimulationEngine.run()`, y (b) `rank_critical_pipes()` ordenando por `(-utilization_pct, -demand_ratio_pct)`.
6. **`DirectedGraph`, `ManholeNode` y `PipeEdge` (`graph.py`):**
   - Vértices (`ManholeNode`): `46` en total $\to$ `8` fuentes (`1, 6, 9, 17, 18, 19, 20, 27`), `37` pozos intermedios y `1` sumidero (`31`, PTAR Punta Canoa).
   - Aristas (`PipeEdge`): `59` tuberías dirigidas (`P1–P59`, `19,163.57 m` totales) con diámetro (`8"–20"`), rugosidad Manning (`n = 0.015`), pendiente (`S = 0.01 m/m`), longitud $L_i$ y capacidad $Q_{\max,i}$ suministrada en el dataset.
   - Adyacencia directa (`_adj`) para avanzar aguas abajo y adyacencia inversa (`_radj`) para trazado aguas arriba y detección de subredes desconectadas.

### 2. Carga de Datos y Validaciones (`src/io/data_loader.py`)

- `load_dataset(path)` soporta tanto `data/DataSetBicentenario.xlsx` como la carpeta `data/csv/` (y permite exportar entre ambos con `export_to_csv_dir()`).
- Si alguna tubería en un dataset externo no trajera `Qmax`, aplica la fórmula de Manning de respaldo:
  $$Q_{\max} = \frac{1}{n}\,A\,\left(\frac{D}{4}\right)^{2/3}\,S^{1/2}$$
- **Validaciones (`_validate_dataset`):** exige $\ge 1$ fuente, $\ge 1$ sumidero, que ninguna fuente sea sumidero a la vez, $0 < C \le 1$, $A > 0$, parámetros hidráulicos positivos, y ejecuta `topological_sort(graph)` para confirmar que la red es un **DAG sin ciclos** (`46/46` nodos ordenados).
- **Nota de auditoría (`P57`):** el código respeta exactamente `P57 = 12"` (`Qmax = 0.08743 m³/s`) tal como está en `DataSetBicentenario.xlsx` (el Anexo 2 gráfico del enunciado rotulaba `0.19`).

### 3. Distribución de Agua, Modos de Operación y Motor Hidráulico (`src/simulation/`)

#### Paso A — Generación del caudal por lluvia (Método Racional)
Para la cuenca de Ciudad Bicentenario ($C = 0.75$, $A = 388.0\;\text{ha}$) y la intensidad $I(t)$ del escenario activo (hietograma uniforme durante `storm_duration_min = 60 min`, `0` entre `60` y `90 min`):
$$Q_{\text{racional}}(t) = 0.00278 \cdot C \cdot I(t) \cdot A$$
Por ejemplo, en **Escenario 3 (`30 mm/h`)**: $Q_{\text{racional}} = 0.00278 \times 0.75 \times 30 \times 388 = \mathbf{24.2694\;\text{m}^3/\text{s}}$.
- `ingress_factor` ($f_{\text{ing}}$): por defecto **`1.0` (`100%`)**, fiel a la guía; ajustable en controles o mediante calibración.
- `dry_weather_flow_per_source_m3s` ($Q_{\text{san}}$): **`0.0 m³/s`** por defecto; configurable si se quiere analizar aporte sanitario en tiempo seco.

#### Paso B — Cómo se distribuye el agua en los 8 nodos fuente (`source_distribution`)
El usuario/docente puede elegir dos modos desde el panel izquierdo (`Reparto fuentes`):
1. **`"capacity"` (*Por capacidad*, valor por defecto):** reparte el caudal pluvial proporcionalmente a la capacidad instalada de las tuberías salientes de cada fuente:
   $$w_s = \frac{\sum_{e \in \text{out}(s)} Q_{\max,e}}{\sum_{s' \in S} \sum_{e \in \text{out}(s')} Q_{\max,e}}$$
   *Justificación técnica:* en Ciudad Bicentenario hay fuentes con salida de `8"` (`0.02965 m³/s`, ej. nodos `17, 19, 20`) y fuentes con salida de `10"`, `12"` o `14"` (`0.18565 m³/s` en el nodo `9`, que tiene `P12` + `P13`). Repartir por capacidad refleja áreas tributarias acordes a la infraestructura diseñada.
2. **`"equal"` (*Uniforme `1/8`*):** divide el caudal en partes iguales entre las 8 fuentes ($w_s = 1/8 = 12.5\%$).
   *Equivalencia con la recomendación del área:* como el área total es `388.0 ha` y hay `8` fuentes, asignar $1/8$ a cada fuente es **matemáticamente idéntico** a dividir el área en $388.0 / 8 = \mathbf{48.5\;\text{ha}}$ por nodo fuente ($Q_s = 0.00278 \cdot C \cdot I \cdot 48.5$).

#### Paso C — Cómo se distribuye en bifurcaciones (`split_rule`)
En nodos con más de una tubería de salida (por ejemplo, el nodo `6` hacia `P4` y `P5`, o el nodo `9` hacia `P12` y `P13`):
1. **`"proportional"` (*Proporcional*, defecto):** divide el volumen disponible en proporción a la capacidad efectiva $Q_{\max,\text{ef},e}$ de cada tubería saliente.
2. **`"equal"` (*Equitativa*):** divide por partes iguales ($1/k$).

#### Paso D — Tránsito temporal y sub-pasos continuos (sin teletransporte)
1. Con $Q_{\max,i}$ y diámetro $D_i$ se calcula la velocidad de referencia a tubo lleno $V_i = \frac{Q_{\max,i}}{\pi D_i^2 / 4}$ (en esta red $V_i \in [0.914, 1.684]\;\text{m/s}$) y el tiempo de tránsito:
   $$t_i = \frac{L_i}{V_i} \in [0.81,\; 18.05]\;\text{min}$$
2. Internamente el motor subdivide cada minuto en sub-pasos hidráulicos $\Delta t_{\text{sim}} \le \min(\Delta t_{\text{usuario}}, 10\;\text{s}, 0.25\,t_{\min})$.
3. Todo volumen que entra a una tubería $i$ en el sub-paso $t_{\text{sub}}$ **no aparece instantáneamente en el nodo destino**: se inserta como `_TransitEvent` en la **`PriorityQueue`** con clave `arrival_time_s` $= t_{\text{sub}} + t_i$. En cada nodo, en orden topológico (`topological_sort`), primero se extraen de la `PriorityQueue` los paquetes cuya hora de llegada ya venció.
   *Efecto demostrable:* en $t = 1\;\text{min}$ el caudal en la PTAR `31` es `0.0 m³/s` porque el agua aún está viajando por la red; además, cambiar $\Delta t$ de reporte (`0.5 min`, `1.0 min`, `2.0 min`) mantiene invariante la descarga acumulada.

#### Paso E — Utilización, escala de 5 colores, pozos finitos y conservación de masa
- **Distinción conceptual exigida por `GuiaDocente.md` (Sec. 5.5):** $O_i(t) = \frac{Q_i(t)}{Q_{\max,i}} \times 100$ mide **utilización de la capacidad de transporte**, no porcentaje de llenado físico geométrico de la sección transversal (que requeriría resolver flujo a lámina libre).
- **Escala oficial de 5 colores (`classify_utilization`):**
  - `0–25 %`: Verde (`#22c55e`) — Baja utilización
  - `>25–50 %`: Amarillo (`#eab308`) — Utilización moderada
  - `>50–75 %`: Naranja (`#f97316`) — Utilización alta
  - `>75–100 %`: Rojo (`#ef4444`) — Cercana a capacidad máxima (`is_critical=True`)
  - `>100 %`: Rojo oscuro (`#991b1b`) — Capacidad excedida (`is_critical=True`, `is_overloaded=True`)
- **Conducción acotada, pozos finitos y rebose:** ninguna tubería puede transportar aguas abajo más de su $Q_{\max,\text{ef},i}$. El exceso que no alcanza a salir queda retenido en el pozo hasta `max_manhole_storage_m3 = 4.0 m³`; al llenarse el pozo, todo volumen adicional pasa a **rebose superficial** (`surface_flooding_m3`) sin desaparecer del sistema.
- **Auditoría exacta de conservación de masa:** en cada instantánea se verifica:
  $$\text{Error}(t) = \left|\; V_{\text{inyectado}}(t) - \Bigl(V_{\text{PTAR}}(t) + V_{\text{pozos}}(t) + V_{\text{tránsito}}(t) + V_{\text{rebose}}(t)\Bigr) \;\right| \sim 10^{-9}\;\text{m}^3$$

### 4. Algoritmos de Grafos y Análisis (`src/algorithms/`)

1. **`bfs(graph, start, target)` (`traversals.py`):** explora por niveles usando `Queue` y `HashTable`; reconstruye la ruta mínima en saltos usando `Stack`. En GUI genera animación paso a paso mostrando en vivo el contenido de la **Cola (`FRENTE → FINAL`)**.
2. **`dfs(graph, start, target)` (`traversals.py`):** explora en profundidad de forma iterativa con `Stack`; en GUI muestra en vivo la **Pila (`TOPE ↑`)** y las aristas de retroceso (*backtracking*).
3. **`topological_sort(graph)` (`traversals.py`):** algoritmo de Kahn con `Queue` y grados de entrada; valida que la red es acíclica (`46/46` nodos) y ordena el barrido del motor.
4. **`search_entities`, `trace_upstream`, `trace_downstream`, `find_isolated_from_sinks` (`queries.py`):** búsquedas $O(1)$ (incluyendo alias `"ptar"`, `"punta canoa"` $\to$ `31`), trazado de subcuencas aportantes o rutas de descarga, y BFS inverso desde `31` para detectar qué nodos/tramos quedan desconectados si se cierra una tubería al `100 %`.
5. **`classify_utilization`, `classify_overload_persistence`, `rank_critical_pipes` (`analysis.py`):** clasifican los 5 niveles y ordenan las tuberías usando `PriorityQueue`.

### 5. Resultados Clave de los 5 Escenarios (`E1–E5`)

| Escenario | Intensidad | Demanda Racional | Uso Sist. ($F_{\max}$) | Críticas (`>75–100%`) | Sobrec. (`>100%`) | Pico PTAR `31` | Rebose Total |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **E1 · Tiempo seco** | `0 mm/h` | `0.000 m³/s` | `0.0 %` | `0` | `0` | `0.0000 m³/s` | `0.00 m³` |
| **E2 · Lluvia ligera** | `10 mm/h` | `8.090 m³/s` | `120.0 %` (tope) | `20` | `18` | `0.3078 m³/s` | `27,886.95 m³` |
| **E3 · Lluvia moderada** | `30 mm/h` | `24.269 m³/s` | `120.0 %` (tope) | `20` | `18` | `0.3078 m³/s` | `86,133.51 m³` |
| **E4 · Lluvia fuerte** | `60 mm/h` | `48.539 m³/s` | `120.0 %` (tope) | `20` | `18` | `0.3078 m³/s` | `173,503.35 m³` |
| **E5 · Lluvia extrema** | `100 mm/h` | `80.898 m³/s` | `120.0 %` (tope) | `20` | `18` | `0.3078 m³/s` | `289,996.47 m³` |

**Conclusión física para exponer:** Incluso una lluvia ligera (`10 mm/h` sobre `388 ha`) genera `8.09 m³/s`, más de `22×` el flujo máximo que la red puede llevar hasta Punta Canoa (`0.35915 m³/s`). Por ello, en **E2–E5** las cabeceras de `8"`–`10"` (`P31, P39, P43, P4, P5`) y los colectores convergentes (`P25, P3, P23, P28`) se saturan al tope físico (`120 %`), estabilizando la descarga en `PTAR 31` en `0.3078 m³/s` mientras la diferencia se traduce en rebose superficial en vía.

---

## Parte II — Sustentación de la Vista (2D y 3D) y Features Extras (Nivel Avanzado 5.0)

### 1. Visualización Hidráulica 3D Nativa — Elemento Sobresaliente (`src/gui/view3d/`)

La vista 3D es el rasgo diferenciador de ingeniería del proyecto. Se accede instantáneamente desde el conmutador **`2D | 3D`** en la barra cartográfica central (y mediante la tarjeta colapsable **`Visor 3D de tramo`** en el Inspector).

#### ¿Por qué `QPainter` 3D nativo y no OpenGL / PyVista / PyQtGraph?
- **Cero dependencias adicionales:** [requirements.txt](requirements.txt) no requiere `PyOpenGL` ni drivers GPU dedicados; corre de forma determinista en cualquier portátil Windows en el aula de sustentación y pasa la suite `offscreen` de pruebas unitarias.
- **Rendimiento óptimo:** con 46 nodos, 59 aristas y 100 celdas de terreno (~250 primitivas por frame), proyectar y ordenar por profundidad (*Z-sorting*) toma ~1–2 ms por frame.

#### ¿Cómo se obtienen las cotas `Z` si el Excel no trae topografía? ([`elevation.py`](src/gui/view3d/elevation.py))
- `data/csv/node_coords.csv` solo define coordenadas esquemáticas $(x, y) \in [0, 1]^2$; no existen elevaciones topográficas en el enunciado.
- Para reconstruir cotas físicamente coherentes sin inventar terreno arbitrario:
  1. **Guardia de unidades de pendiente:** detecta si `slope` viene en `m/m` (`0.01`) o en porcentaje (`1.0%`) y normaliza automáticamente.
  2. **Bellman-Ford inverso multi-sumidero:** fija `z = 0.0` en todos los sumideros (`31`) y relaja aguas arriba por cada arista $(u \to v)$ como $z[u] = \max(z[u], z[v] + S_{uv} \cdot L_{uv})$, garantizando pendiente descendente hacia Punta Canoa e inmunidad frente a ciclos.
  3. **Interpolación IDW (`k = 3`):** asigna elevación coherente a cualquier componente desconectado.
  4. **Rasante hidráulica de referencia:** ubica la superficie del suelo a $z_{\text{suelo},i} = z_i + \max(1.5, 1.5 \cdot D_{\max,i})$ sobre cada pozo y genera una malla $10 \times 10$ con **sombreado direccional Lambertiano (*hillshading*)** para *Z-sorting* por algoritmo del pintor.
  5. **Transparencia académica:** el visor muestra explícitamente la etiqueta `"Rasante hidráulica de referencia (planta esquemática)"` para aclarar que es una cota inferida de $S \cdot L$, no un levantamiento GIS.

#### Qué explicar en `Basin3DWidget` ([`basin_3d_widget.py`](src/gui/view3d/basin_3d_widget.py))
1. **Cámara orbital completa (`OrbitCamera`, [`projection.py`](src/gui/view3d/projection.py)):** arrastrar con clic izquierdo orbita `(yaw, pitch)`, `Shift`/clic derecho desplaza (paneo), rueda hace zoom, y `Resetear cámara` restaura la vista.
2. **Controles HUD de escena:**
   - `Suelo: 0% / 45% / 100%`: alterna transparencia de la malla de rasante para inspeccionar tuberías enterradas frente al terreno superficial.
   - `Escala Z: 1x / 3x / 5x`: exagera el relieve vertical para distinguir pendientes suaves (`1%`) y alturas piezométricas.
3. **Elementos hidráulicos tridimensionales:**
   - **Tuberías enterradas en cápsula 3D:** diámetro proporcional a $D_{\text{ef}}$, color según la escala oficial de 5 colores y marca `✕` en tramos bloqueados.
   - **Fustes de pozos 3D y tanque PTAR `31`:** pozos verticales con tapa en rasante, rejillas en las 8 fuentes y tanque cilíndrico verde-azulado en el sumidero `31`.
   - **Columnas piezométricas y línea HGL:** columnas verticales de carga dentro de cada pozo que suben por encima de la rasante cuando hay rebose activo, enlazadas por la **línea de gradiente hidráulico (HGL)** punteada azul.
   - **Partículas 3D de flujo:** durante la reproducción en modo `Instantáneo O(t)`, partículas direccionales tipo flecha rellena viajan por cada tubería con velocidad proporcional a la velocidad efectiva de Manning.
   - **Charcos superficiales con recesión (`active_surface_ponding_m3`):** en lluvia activa crecen y pulsan sobre la rasante; al terminar la tormenta (`t > 60 min`), **disminuyen gradualmente** por decaimiento exponencial ($\tau = 18.0\;\text{min}$) sin alterar el acumulado `surface_flooding_m3` del balance de masa.
4. **Picking bidireccional y algoritmos en 3D:**
   - Clic sobre cualquier pozo o tubería en 3D selecciona la entidad en 2D, `Inspector` y tabla de `Tuberías Críticas`.
   - Los recorridos **BFS/DFS** animados y el **Corte Mínimo de Ford-Fulkerson** (`P28, P3, P43, P53` con insignias `CORTE`) se proyectan directamente sobre la escena 3D.

#### Qué explicar en `PipeInspector3DWidget` ([`pipe_inspector_3d.py`](src/gui/view3d/pipe_inspector_3d.py))
- Tarjeta colapsable en `InspectorPanel` con **corte longitudinal isométrico** del tramo seleccionado y su pozo aguas arriba (rotable arrastrando, doble clic resetea).
- Muestra la pendiente real, el nivel en el pozo aguas arriba, la lámina de agua $\rho = \min(1, U/100)$ y depósitos de obstrucción parcial.
- **Caso borde de ingeniería (cierre `100 %`):** cuando $Q_{\max,\text{ef}} \le 10^{-12}$, nunca divide entre cero; dibuja un **tapón/compuerta física rayada**, evaluando si existe demanda o volumen retenido aguas arriba para mostrar **`BLOQUEADA 100% · REPRESADA`** (aguas arriba llena en rojo y aguas abajo seca) o **`SIN DEMANDA`** en tiempo seco.

---

### 2. Flujo Máximo (Ford-Fulkerson), Corte Mínimo y Tope Físico (`120 %`)

- **Algoritmo:** `ford_fulkerson_max_flow()` ([`src/algorithms/max_flow.py`](src/algorithms/max_flow.py)) implementa **Edmonds-Karp** (Ford-Fulkerson con caminos aumentantes más cortos vía `Queue` propia) creando una súper-fuente virtual hacia las 8 fuentes y un súper-sumidero desde `31`.
- **Resultado sobre la red oficial:**
  - **Flujo Máximo del Sistema:** $F_{\max} = \mathbf{0.35915\;\text{m}^3/\text{s}}$.
  - **Corte Mínimo (Cuello de Botella Global):** **`P28, P3, P43, P53`**, cuya suma de capacidades es exactamente `0.18829 + 0.08743 + 0.02965 + 0.05377 = 0.35915 m³/s` (teorema Max-Flow Min-Cut verificado).
- **Admisión local y meseta al `120 %` (`source_local`):** cada fuente admite hasta $1.20 \cdot Q_{\max,\text{fuente}}$ (`0.59427 m³/s` combinados), de modo que las tuberías fuente también muestren su saturación al `120 %`, mientras el uso global del sistema $U_{\text{sis}}(t)$ se refiere a $F_{\max}$ y al alcanzar el tope (`120 %`) deja de entrar más agua y el exceso rebosa en rejilla.
- **Herramientas dedicadas en la GUI:**
  - Botón `Ford-Fulkerson (F_max y Corte Mín.)` en `Recorridos`: resalta el corte mínimo y los tramos saturados tanto en 2D como en 3D.
  - Pestaña **`Flujo Máx.`** (`MaxFlowPanel`): evalúa de `0%` a `200%` de $F_{\max}$ mostrando la meseta de saturación al `120 %`; hacer doble clic en cualquier fila simula ese nivel exacto.
  - Perfil **`Calibrar a F_max`**: calibra el ingreso pluvial de Lluvia moderada al `~1.48 %` para igualar $F_{\max}$.
  - **`Extra: Demanda calibrada (% F_max)`**: escenario adicional en el combo para inyectar cualquier `%` objetivo de $F_{\max}$ directamente.

---

### 3. Vista Cartográfica 2D Avanzada (`src/gui/canvas/`)

- **3 Modos de Lectura Cartográfica (compartidos con 3D):**
  1. `Instantáneo O(t)`: fotografía minuto a minuto de $O_i(t)$, partículas direccionales tipo flecha rellena según velocidad de Manning y anillos de rebose.
  2. `Pico Máximo`: vista diagnóstica global congelada sobre todo el horizonte (`0–duración`) con el peor estado alcanzado por cada tramo sin depender del slider.
  3. `Minutos en Sobrecarga`: persistencia acumulada de minutos con $U_i > 100\%$ (`classify_overload_persistence`).
- **Inteligencia visual en 2D:** grosores proporcionales al diámetro (`8"` a `20"`), halos rojos en sobrecarga, anillos concéntricos logarítmicos de almacenamiento/rebose, placas `Fuente` / `PTAR Punta Canoa · 31` y etiquetas colocadas con detección anti-colisión.
- **Aislamiento de cuenca y desconexión:** `Aislar cuenca` atenúa todo excepto `trace_upstream ∪ trace_downstream` de la entidad elegida; al cerrar un tramo al `100 %`, `find_isolated_from_sinks()` marca en línea discontinua los nodos que pierden ruta hacia la PTAR `31`.

---

### 4. Otras Features Extras de Alto Valor

1. **Intervenciones en vivo (`PipeIntervention`, `InspectorPanel`):**
   - Obstrucción parcial/total (`0–100 %`) y cambio de diámetro comercial (`6"–48"`) sin mutar el grafo original.
   - Recalcula hidráulica por leyes de escala de Manning ($Q \propto D^{8/3}$, $V \propto D^{2/3}$) y conserva `previous_result` para graficar **`Antes vs. Después`** en el hidrograma de `PTAR 31`.
2. **Composición por Fuente Aportante (`compute_source_attribution`):**
   - Barra apilada en el Inspector mostrando qué porcentaje del caudal que pasa por cualquier pozo o tubería proviene de cada una de las 8 fuentes (`F1..F27`).
3. **Gráficas embebidas profesionales (`TemporalChartsPanel` & `ComparisonChartsPanel`):**
   - Hidrograma con doble eje `twinx()` (Entrada/Rebose vs. Descarga PTAR `31`) y cursor temporal rojo optimizado.
   - Curva de utilización en escala **`symlog` adaptativa** (`compute_symlog_ticks`) y **Perfil longitudinal `Q vs Qmax`** a lo largo de la ruta hasta `PTAR 31`.
4. **Animación paso a paso de BFS y DFS con `StructureStrip`:**
   - Visualización didáctica en vivo de los elementos entrando/saliendo de `Cola (Queue)` o `Pila (Stack)` sincronizada con el grafo 2D/3D.
5. **Tour Guiado (`Tour Guiado · Esc. N`, `tour_overlay.py`):**
   - Presentación en 4 paradas temporales adaptadas a cada escenario con enfoque automático de cámara y métricas reales.
6. **Diseño Responsivo, Atajos y Reportes Word Automáticos sin Pandoc:**
   - 3 breakpoints responsivos (`wide ≥ 1220`, `medium 940–1219`, `compact < 940` con exclusividad de paneles laterales).
   - Atajos: `Espacio` (Reproducir/Pausar), `←`/`→` (Paso), `Home` (Inicio), `Ctrl+F` (Buscar), `Esc` (Limpiar).
   - Generación 100 % Python de `.docx` a dos columnas con ecuaciones **OMML nativas** (`8.5 pt`) y figuras Matplotlib `3.5 × 2.8 in` desde GUI y CLI (`--report-docx`, `--technical-docx`).

---

## Parte III — Guion de Demostración en Vivo y Banco de Preguntas

### 1. Guion Sugerido de Demo (10–12 minutos)

| Minuto | Qué hacer en pantalla | Qué explicar oralmente al docente |
| :---: | :--- | :--- |
| **0:00–1:30** | Abrir `python main.py` (Esc. 3 en 2D). Mostrar barra superior, controles y leyenda. | Presentar el grafo (`46` nodos, `59` tuberías, `19.16 km`), las 8 fuentes y la descarga en `PTAR 31`, señalando que las 6 estructuras están implementadas desde cero en `src/data_structures/`. |
| **1:30–3:00** | Ir a `Recorridos`: buscar `"ptar"`, ejecutar `Animar recorrido` con **BFS** y luego **DFS** (mostrar `Cola` vs `Pila`). | Demostrar funcionamiento real de `Queue` (niveles) y `Stack` (profundidad + backtracking), más validación DAG de Kahn (`46/46`). |
| **3:00–4:30** | Volver a `Simulación`: pulsar `Reproducir` en Esc. 3 (`t = 0 → 40 min`). Mostrar `t = 1 min` (PTAR en `0`), luego `t = 40 min`, y cambiar `Reparto fuentes` a `Uniforme (1/8)` vs `Por capacidad`. | Explicar Método Racional, tiempo de tránsito $t_i = L_i/V_i$ en `PriorityQueue`, escala de 5 colores, pozos finitos (`4.0 m³`), rebose y error de masa $\sim 10^{-9}\;\text{m}^3$. |
| **4:30–6:00** | Cambiar entre `Instantáneo O(t)`, `Pico Máximo` y `Minutos en Sobrecarga`. Abrir `Tuberías Críticas` y `Comparación`. | Mostrar cuellos de botella (`P31, P39, P43, P25, P3`) y comparación de los 5 escenarios (`E1–E5`) hasta Punta Canoa. |
| **6:00–8:30** | **Cambiar al modo `3D` (`2D \| 3D`).** Orbitar la cuenca, alternar `Suelo (0%/45%/100%)` y `Escala Z (1x/3x/5x)`, pulsar `Reproducir` para ver partículas 3D y recesión de charcos tras `t = 60 min`. | Explicar el motor `QPainter` 3D nativo (cero dependencias OpenGL), inferencia de cotas por Bellman-Ford inverso + IDW, hillshading, HGL, tanque PTAR 31 y charcos transitorios. |
| **8:30–10:00** | En `Recorridos` pulsar `Ford-Fulkerson (F_max y Corte Mín.)` viéndolo en **3D** y abrir la pestaña **`Flujo Máx.`**. | Explicar $F_{\max} = 0.35915\;\text{m}^3/\text{s}$, corte mínimo (`P28, P3, P43, P53`), tope físico `120%` y probar un `% F_max` o `Calibrar a F_max`. |
| **10:00–11:30** | Seleccionar `P29`, expandir **`Visor 3D de tramo`**, aplicar **`100%` obstrucción** (o cambio a `36"`) y abrir `Evolución` (`Antes vs. Después`). | Mostrar tapón físico + represamiento en 3D, detección automática de nodos desconectados (`find_isolated_from_sinks`) y trazabilidad por fuentes. |
| **11:30–12:00** | Mostrar `pytest`/`unittest` (`57/57 OK`) o el `.docx` técnico generado. | Cerrar destacando pruebas unitarias, reproducibilidad en `setup.bat` y rigor del balance de masa. |

---

### 2. Preguntas Frecuentes del Docente (y Cómo Responderlas con Precisión)

1. **"¿Usaron `NetworkX` o librerías externas para el grafo, colas o heap?"**  
   *Respuesta:* No. Todas las estructuras exigidas (`DirectedGraph`, `HashTable`, `LinkedList`, `Queue`, `Stack`, `PriorityQueue`) están implementadas desde cero en `src/data_structures/`. Incluso los recorridos (`bfs`, `dfs`, `topological_sort`) y `ford_fulkerson_max_flow` operan directamente sobre nuestra `HashTable`, `Queue`, `Stack` y `LinkedList`. Las librerías externas se limitan exclusivamente a GUI (`PySide6`), gráficas (`matplotlib`), lectura Excel (`openpyxl`) e informes (`python-docx`, `lxml`, `Pillow`).

2. **"¿Por qué el modelo no usa EPA SWMM ni resuelve las ecuaciones de Saint-Venant?"**  
   *Respuesta:* Como establece la Sección 15 de `GuiaDocente.md`, el alcance es académico y orientado a estructuras de datos y algoritmos (no un simulador hidrodinámico profesional de lámina libre/presión como SWMM). Nuestro motor modela tránsito cinemático por Manning $t_i = L_i / V_i$ con sub-pasos continuos y `PriorityQueue`, lo cual captura retardo físico, convergencias, almacenamiento en pozos y conservación de masa sin necesitar un solver de ecuaciones diferenciales parciales.

3. **"En el enunciado se recomienda dividir el área total entre los nodos fuente (`~48.5 ha` por fuente). ¿Lo consideraron?"**  
   *Respuesta:* Sí. En el parámetro `Reparto fuentes` (`source_distribution`) ofrecemos el modo **`Uniforme (1/8)`** (`"equal"`), que asigna $1/8$ del caudal de la cuenca (`388.0 ha / 8 = 48.5 ha`) a cada una de las 8 fuentes. Además implementamos como modo por defecto **`Por capacidad`** (`"capacity"`), que pondera según la capacidad $Q_{\max}$ saliente de cada fuente para no sobredimensionar la carga sobre cabeceras de `8"` frente a nodos con salidas de `12"`–`14"`. Podemos alternar ambos en vivo y comparar el resultado.

4. **"¿Por qué con lluvia moderada (`30 mm/h`) todas las fuentes rebosan y la utilización llega al tope `120%`?"**  
   *Respuesta:* Porque el Método Racional sobre `388 ha` con $C = 0.75$ y `30 mm/h` produce `24.27 m³/s`, mientras que la capacidad instalada de la red sanitaria (`Ø 8"–20"`) tiene un flujo máximo global de Ford-Fulkerson de apenas **`0.35915 m³/s`** (`67.5×` menor) y una capacidad combinada en cabeceras de `0.4952 m³/s`. Al aplicar el `100 %` del ingreso pluvial de la guía, la red entra rápidamente en saturación y el exceso rebosa en superficie conservando la masa exacta. Para analizar el comportamiento bajo carga parcial o en el punto exacto de $F_{\max}$, incluimos el botón **`Calibrar a F_max`** (`~1.48%`) y el escenario **`Extra: Demanda calibrada (% F_max)`**.

5. **"¿La escala de colores mide qué tan lleno está el tubo físicamente o la capacidad de transporte?"**  
   *Respuesta:* Mide el porcentaje de utilización de la capacidad máxima de transporte $O_i(t) = (Q_{\text{dem},i}(t) / Q_{\max,i}) \times 100$, acotado al tope físico (`120%`) cuando hay rebose, tal como advierte la Sección 5.5 de la guía docente. El caudal conducido aguas abajo nunca excede $Q_{\max,i}$, y el índice sin recorte se conserva en `demand_ratio_pct` para desempates en el ranking.

6. **"¿Cómo garantizan que el agua no se 'teletransporte' ni cambie el resultado al cambiar $\Delta t$?"**  
   *Respuesta:* Primero, cada tramo calcula $t_i = L_i / V_i$ y todo paquete enviado se agenda en la `PriorityQueue` global con clave `arrival_time_s = t_actual + t_i` (por eso en $t = 1\;\text{min}$ a PTAR `31` llega `0.0 m³/s`). Segundo, internamente el motor integra con sub-pasos $\Delta t_{\text{sim}} \le \min(\Delta t, 10\;\text{s}, 0.25\,t_{\min})$, lo que hace que la descarga total en `31` sea invariante respecto al $\Delta t$ elegido por el usuario (verificado en `tests/test_simulation.py`).

7. **"¿De dónde salen las elevaciones `Z` de la vista 3D si `DataSetBicentenario.xlsx` no trae cotas topográficas?"**  
   *Respuesta:* El módulo `src/gui/view3d/elevation.py` infiere cotas hidráulicas de referencia mediante **Bellman-Ford inverso multi-sumidero** fijando `z = 0` en la PTAR `31` y acumulando $S \cdot L$ aguas arriba (e IDW para nodos desconectados). Por rigor técnico, el HUD del visor 3D lo rotula explícitamente como *"Rasante hidráulica de referencia (planta esquemática)"* y no como topografía GIS real.

8. **"¿Qué ocurre en el modelo cuando obstruyen una tubería al `100 %`?"**  
   *Respuesta:* `resolve_pipe_hydraulics()` deja $Q_{\max,\text{ef}} = 0$ y marca `is_closed = True`. En el motor no ocurre división entre cero: $Q_{\text{cond}} = 0$, $O_i = 0\%$, el agua retenida llena el pozo aguas arriba (`4.0 m³`) y rebosa en superficie. Además, `find_isolated_from_sinks()` ejecuta BFS inverso desde `31` para resaltar los nodos aislados, y `PipeInspector3DWidget` dibuja el tapón físico con represamiento aguas arriba (`BLOQUEADA 100% · REPRESADA`).

9. **"¿Cómo auditan que no se pierda ni se cree agua en la simulación?"**  
   *Respuesta:* En cada instante $t_k$ el motor comprueba `V_inyectado - (V_PTAR + V_pozos + V_tránsito + V_rebose)`. El error máximo absoluto en todos los escenarios es del orden de $10^{-9}\;\text{m}^3$ (precisión de punto flotante). La recesión visual de charcos (`active_surface_ponding_m3`) usa una variable separada para no contaminar `surface_flooding_m3`.

10. **"¿Qué pruebas automatizadas validan todo esto?"**  
    *Respuesta:* La suite en `tests/` tiene **57 pruebas unitarias** (`test_data_structures.py`, `test_loader.py`, `test_algorithms.py`, `test_simulation.py`, `test_view3d.py`, `test_docx_exporter.py`, `test_gui.py`) que verifican estructuras propias, carga dual, recorridos, Ford-Fulkerson, invariancia $\Delta t$, balance de masa, renderizado 3D `offscreen`, reglas OMML de Word y flujos interactivos de la GUI PySide6.
