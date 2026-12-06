# Elaborado por:
# DANIEL ESTEBAN BORRE CARO - 0222510016
# LIONNY LIN LI - 0222510050
# MARIA ALEJANDRA RAMOS NAIZIR - 0222510006

"""Panel derecho — Pestaña Tuberías Críticas (filtros excluyentes y tabla reactiva)."""

from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QFont, QFontMetrics
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHeaderView,
    QLabel,
    QRadioButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.algorithms import rank_critical_pipes
from src.io.data_loader import NetworkDataset
from src.simulation import SimulationResult, TimeStepSnapshot
from .. import theme
from ..widgets import make_separator


class CriticalPipesPanel(QWidget):
    """Tabla ordenada de tuberías con filtros excluyentes de utilización."""

    filterChanged = Signal(str)
    pipeSelected = Signal(str)
    pipeActivated = Signal(str)

    def __init__(
        self,
        ui_font: str = "Segoe UI",
        mono_font: str = "Consolas",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._ui_font = ui_font
        self._mono_font = mono_font
        self._suppress_select: bool = False
        self._filter_two_row: Optional[bool] = None
        self._row_pipe_ids: List[str] = []
        self._pipe_row_map: Dict[str, int] = {}

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self._filter_bar = QFrame(self)
        self._filter_bar.setObjectName("FilterBar")
        self._fb_lay = QGridLayout(self._filter_bar)
        self._fb_lay.setContentsMargins(8, 5, 8, 5)
        self._fb_lay.setHorizontalSpacing(8)
        self._fb_lay.setVerticalSpacing(4)

        self._btn_group = QButtonGroup(self)
        self._radios: Dict[str, QRadioButton] = {}
        self._radio_order: List[str] = ["all", "rest", "critical", "overloaded"]
        for text, val in [
            ("Todas", "all"),
            ("Resto (≤75%)", "rest"),
            ("Críticas (>75–100%)", "critical"),
            ("Sobrec. (>100%)", "overloaded"),
        ]:
            rb = QRadioButton(text, self._filter_bar)
            rb.setCursor(Qt.CursorShape.PointingHandCursor)
            rb.setChecked(val == "all")
            rb.toggled.connect(lambda checked, v=val: self._on_radio_toggled(v, checked))
            self._btn_group.addButton(rb)
            self._radios[val] = rb

        self.lbl_crit_count = QLabel("", self._filter_bar)
        self.lbl_crit_count.setFont(QFont(mono_font, 8, QFont.Weight.Bold))
        self.lbl_crit_count.setStyleSheet(f"color: {theme.INK_MUTED}; background: transparent;")
        self._apply_filter_layout(400)
        lay.addWidget(self._filter_bar)
        lay.addWidget(make_separator("h", theme.DOCK_BORDER, 1, self))

        table_wrap = QWidget(self)
        tw_lay = QVBoxLayout(table_wrap)
        tw_lay.setContentsMargins(0, 0, 0, 0)
        tw_lay.setSpacing(0)

        self.table = QTableWidget(0, 7, table_wrap)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(24)
        self.table.setShowGrid(False)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.setWordWrap(False)

        hdr_fm = QFontMetrics(QFont(ui_font, 8, QFont.Weight.Bold))
        cell_fm = QFontMetrics(QFont(mono_font, 8))
        self._col_specs: List[Tuple[str, int]] = [
            ("#", max(hdr_fm.horizontalAdvance("#") + 14, cell_fm.horizontalAdvance("99") + 14)),
            ("Tub.", max(hdr_fm.horizontalAdvance("Tub.") + 14, cell_fm.horizontalAdvance("P59") + 14)),
            ("Tramo", max(hdr_fm.horizontalAdvance("Tramo") + 14, cell_fm.horizontalAdvance("25→26") + 14)),
            ("Q (m³/s)", max(hdr_fm.horizontalAdvance("Q (m³/s)") + 14, cell_fm.horizontalAdvance("0.0000") + 14)),
            ("Qmax", max(hdr_fm.horizontalAdvance("Qmax") + 14, cell_fm.horizontalAdvance("0.0000") + 14)),
            ("% Util", max(hdr_fm.horizontalAdvance("% Util") + 14, cell_fm.horizontalAdvance("120.0% (14.2×)") + 14)),
            ("Estado", max(hdr_fm.horizontalAdvance("Estado") + 14, cell_fm.horizontalAdvance("Rebose (tope)") + 16)),
        ]
        self.table.setHorizontalHeaderLabels([h for h, _ in self._col_specs])
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        hdr.setStretchLastSection(True)
        self.table.installEventFilter(self)

        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        self.table.cellDoubleClicked.connect(self._on_double_click)
        tw_lay.addWidget(self.table, 1)

        self.lbl_empty = QLabel("", table_wrap)
        self.lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_empty.setWordWrap(True)
        self.lbl_empty.setFont(QFont(ui_font, 9))
        self.lbl_empty.setStyleSheet(
            f"background-color: {theme.PAPER_BG}; color: {theme.INK_MUTED}; padding: 16px;"
        )
        self.lbl_empty.setVisible(False)
        tw_lay.addWidget(self.lbl_empty, 1)

        lay.addWidget(table_wrap, 1)
        self._resize_columns()

    def _on_radio_toggled(self, value: str, checked: bool) -> None:
        if checked:
            self.filterChanged.emit(value)

    def current_filter(self) -> str:
        for val, rb in self._radios.items():
            if rb.isChecked():
                return val
        return "all"

    def set_filter(self, flt: str) -> None:
        rb = self._radios.get(flt)
        if rb is not None:
            rb.setChecked(True)

    def _on_selection_changed(self) -> None:
        if self._suppress_select:
            return
        pid = self.selected_pipe_id()
        if pid is not None:
            self.pipeSelected.emit(pid)

    def _on_double_click(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._row_pipe_ids):
            self.pipeActivated.emit(self._row_pipe_ids[row])

    def selected_pipe_id(self) -> Optional[str]:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return None
        row = rows[0].row()
        if 0 <= row < len(self._row_pipe_ids):
            return self._row_pipe_ids[row]
        return None

    def select_pipe(self, pipe_id: Optional[str], *, scroll_into_view: bool = True) -> None:
        self._suppress_select = True
        try:
            if pipe_id is None or pipe_id not in self._pipe_row_map:
                self.table.clearSelection()
                return
            row = self._pipe_row_map[pipe_id]
            if self.selected_pipe_id() != pipe_id:
                self.table.selectRow(row)
            if scroll_into_view:
                item = self.table.item(row, 0)
                if item is not None:
                    self.table.scrollToItem(item)
        finally:
            self._suppress_select = False

    def clear_selection(self) -> None:
        self.select_pipe(None)

    def row_pipe_ids(self) -> List[str]:
        return list(self._row_pipe_ids)

    def row_utilization_text(self, pipe_id: str) -> str:
        row = self._pipe_row_map.get(pipe_id)
        if row is None:
            return ""
        item = self.table.item(row, 5)
        return item.text() if item is not None else ""

    def refresh(
        self,
        *,
        dataset: Optional[NetworkDataset],
        result: Optional[SimulationResult],
        snap: Optional[TimeStepSnapshot],
        selected_pipe_id: Optional[str],
        is_playing: bool,
    ) -> None:
        self._suppress_select = True
        try:
            if dataset is None or result is None or snap is None:
                self.table.setRowCount(0)
                self._row_pipe_ids.clear()
                self._pipe_row_map.clear()
                self.lbl_crit_count.setText("")
                self.lbl_empty.setVisible(False)
                self.table.setVisible(True)
                return

            flows = {pid: ps.flow_m3s for pid, ps in snap.pipe_states.items()}
            utils = {pid: ps.utilization_pct for pid, ps in snap.pipe_states.items()}
            demands = {pid: ps.demand_ratio_pct for pid, ps in snap.pipe_states.items()}
            excesses = {pid: ps.excess_flow_m3s for pid, ps in snap.pipe_states.items()}
            qmax_overrides = {
                pid: ps.effective_q_max_m3s
                for pid, ps in snap.pipe_states.items()
                if ps.effective_q_max_m3s is not None
            }

            flt = self.current_filter()
            if flt == "rest":
                min_u, max_u, exc_min = 0.0, 75.0, False
            elif flt == "critical":
                min_u, max_u, exc_min = 75.0, 100.0, True
            elif flt == "overloaded":
                min_u, max_u, exc_min = 100.0, None, True
            else:
                min_u, max_u, exc_min = 0.0, None, False

            ranked = rank_critical_pipes(
                dataset.graph,
                flows,
                utils,
                min_utilization_pct=min_u,
                max_utilization_pct=max_u,
                exclusive_min=exc_min,
                pipe_qmax_overrides=qmax_overrides,
                pipe_demand_ratios_pct=demands,
                pipe_excess_flows_m3s=excesses,
            )
            self.lbl_crit_count.setText(f"{len(ranked)} reg.")

            short_estado = {
                "Baja utilización": "Baja",
                "Utilización moderada": "Moderada",
                "Utilización alta": "Alta",
                "Cercana a la capacidad máxima": "Cercana máx.",
                "Capacidad excedida": "Cap. excedida",
            }
            wide_estado = {
                "Baja utilización": "Baja util.",
                "Utilización moderada": "Moderada",
                "Utilización alta": "Alta",
                "Cercana a la capacidad máxima": "Cercana máx.",
                "Capacidad excedida": "Cap. excedida",
            }
            desired_ids = [rec.pipe_id for rec in ranked]

            def _row_cells(rec):
                if rec.q_max_m3s <= 1e-12:
                    estado_txt = "Cerrada 100%"
                    util_txt = "0.0%"
                else:
                    is_capped = rec.demand_ratio_pct > rec.utilization_pct + 0.5
                    if is_capped:
                        estado_txt = "Rebose (tope)"
                        util_txt = (
                            f"{rec.utilization_pct:.1f}% ({rec.demand_ratio_pct / 100.0:.1f}×)"
                        )
                    else:
                        estado_txt = wide_estado.get(rec.category.label, rec.category.label)
                        util_txt = (
                            f"{rec.utilization_pct:.1f}% ({rec.demand_ratio_pct / 100.0:.1f}×)"
                            if rec.utilization_pct > 100.5
                            else f"{rec.utilization_pct:.1f}%"
                        )
                return (
                    str(rec.rank),
                    rec.pipe_id,
                    f"{rec.from_node}→{rec.to_node}",
                    f"{rec.flow_m3s:.4f}",
                    f"{rec.q_max_m3s:.4f}",
                    util_txt,
                    estado_txt,
                )

            aligns = (
                Qt.AlignmentFlag.AlignCenter,
                Qt.AlignmentFlag.AlignCenter,
                Qt.AlignmentFlag.AlignCenter,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            )

            if self._row_pipe_ids != desired_ids:
                self.table.setRowCount(len(ranked))
                self._row_pipe_ids = desired_ids
                self._pipe_row_map = {pid: i for i, pid in enumerate(desired_ids)}
                for row_i, rec in enumerate(ranked):
                    vals = _row_cells(rec)
                    for col_i, (val, align) in enumerate(zip(vals, aligns)):
                        item = QTableWidgetItem(val)
                        item.setTextAlignment(align)
                        if col_i == 0:
                            item.setData(Qt.ItemDataRole.UserRole, rec.pipe_id)
                        self.table.setItem(row_i, col_i, item)
            else:
                for row_i, rec in enumerate(ranked):
                    vals = _row_cells(rec)
                    for col_i, val in enumerate(vals):
                        item = self.table.item(row_i, col_i)
                        if item is not None and item.text() != val:
                            item.setText(val)

            if not ranked:
                if flt == "overloaded":
                    msg = "Ninguna tubería supera el 100% en este instante."
                elif flt == "critical":
                    msg = "Ninguna tubería está en >75–100% en este instante."
                elif flt == "rest":
                    msg = "Ninguna tubería está en ≤75% en este instante."
                else:
                    msg = "Sin tuberías para mostrar."
                self.lbl_empty.setText(msg)
                self.table.setVisible(False)
                self.lbl_empty.setVisible(True)
            else:
                self.lbl_empty.setVisible(False)
                self.table.setVisible(True)
                if selected_pipe_id and selected_pipe_id in self._pipe_row_map:
                    row = self._pipe_row_map[selected_pipe_id]
                    if self.selected_pipe_id() != selected_pipe_id:
                        self.table.selectRow(row)
                    if not is_playing:
                        item = self.table.item(row, 0)
                        if item is not None:
                            self.table.scrollToItem(item)
        finally:
            self._suppress_select = False

    def _apply_filter_layout(self, width: int) -> None:
        radios_w = sum(self._radios[k].sizeHint().width() for k in self._radio_order)
        cnt_w = max(56, self.lbl_crit_count.sizeHint().width())
        single_row_min = radios_w + cnt_w + 16 + 8 * 4 + 8
        two_row = width < single_row_min
        if two_row == self._filter_two_row:
            return
        self._filter_two_row = two_row
        while self._fb_lay.count():
            self._fb_lay.takeAt(0)
        for col in range(6):
            self._fb_lay.setColumnStretch(col, 0)
        if not two_row:
            for idx, key in enumerate(self._radio_order):
                self._fb_lay.addWidget(self._radios[key], 0, idx, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            self._fb_lay.setColumnStretch(4, 1)
            self._fb_lay.addWidget(self.lbl_crit_count, 0, 5, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        else:
            coords = [(0, 0), (0, 1), (1, 0), (1, 1)]
            for idx, key in enumerate(self._radio_order):
                r, c = coords[idx]
                self._fb_lay.addWidget(self._radios[key], r, c, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            self._fb_lay.setColumnStretch(2, 1)
            self._fb_lay.addWidget(
                self.lbl_crit_count, 0, 3, 2, 1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if obj is self.table and event.type() == QEvent.Type.Resize:
            self._resize_columns()
        return super().eventFilter(obj, event)

    def _resize_columns(self) -> None:
        avail_w = max(200, self.table.viewport().width())
        total_min = sum(min_w for _, min_w in self._col_specs)
        extra = max(0, avail_w - total_min)
        for col_i, (_, min_w) in enumerate(self._col_specs):
            share = int(extra * (min_w / total_min)) if extra > 0 else 0
            self.table.setColumnWidth(col_i, min_w + share)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_filter_layout(self.width())
        self._resize_columns()
