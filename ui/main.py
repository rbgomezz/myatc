import math
from PySide6.QtCore import QPoint, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QMainWindow,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.actions import ActionsUI
from ui.comms import commUI
from ui.log import LogUI
from ui.settings import SettingsWindow
from modules.airfrequencies import nearby

# Se actualiza con las frecuencias cercanas al avión.
AVAILABLE_FREQS = []


def obtener_tipo_por_frecuencia(frecuencia: str, datos=AVAILABLE_FREQS, por_defecto=None) -> str | None:
    resultado = next((fila[3] for fila in datos if fila[0] == frecuencia), por_defecto)
    print(resultado)
    return resultado


def crear_icono_engranaje(size: int = 18, color: str = "#d8dee9") -> QIcon:
    icon = QIcon()
    for dpr in (1, 2):
        px_size = size * dpr
        pixmap = QPixmap(px_size, px_size)
        pixmap.fill(Qt.GlobalColor.transparent)
        pixmap.setDevicePixelRatio(dpr)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        center = QPoint(size // 2, size // 2)
        outer_r = size * 0.42
        inner_r = size * 0.30
        hole_r = size * 0.14
        teeth = 8

        pen = QPen(QColor(color), max(1.2, size * 0.08))
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        for i in range(teeth):
            angle = (2 * math.pi * i) / teeth
            p1 = QPoint(
                int(center.x() + math.cos(angle) * inner_r),
                int(center.y() + math.sin(angle) * inner_r),
            )
            p2 = QPoint(
                int(center.x() + math.cos(angle) * outer_r),
                int(center.y() + math.sin(angle) * outer_r),
            )
            painter.drawLine(p1, p2)

        painter.drawEllipse(
            QRectF(center.x() - inner_r, center.y() - inner_r, inner_r * 2, inner_r * 2)
        )
        painter.drawEllipse(
            QRectF(center.x() - hole_r, center.y() - hole_r, hole_r * 2, hole_r * 2)
        )
        painter.end()

        icon.addPixmap(pixmap)
    return icon


class MainWindow(QMainWindow):
    def __init__(self, state):
        super().__init__()
        self.state = state
        self.setWindowTitle("My ATC")
        self.talking_to = 1
        self.setFixedSize(QSize(1040, 600))

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        root_layout = QVBoxLayout(central_widget)
        root_layout.setContentsMargins(20, 10, 20, 16)
        root_layout.setSpacing(0)

        main_row = QHBoxLayout()
        main_row.setContentsMargins(0, 0, 0, 0)
        main_row.setSpacing(10)

        left_panel = QWidget()
        left_panel.setFixedWidth(400)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)

        right_panel = QWidget()
        right_panel.setFixedWidth(600)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)

        main_row.addWidget(left_panel)
        main_row.addWidget(right_panel)
        root_layout.addLayout(main_row)

        # 1. Tabla frecuencias
        self.tablafreq = QTableWidget(0, 4)
        self.tablafreq.setHorizontalHeaderLabels(["Frecuencia", "Nombre", "Distancia", "Tipo"])
        self.tablafreq.setFixedSize(QSize(600, 260))
        self.tablafreq.verticalHeader().setVisible(False)
        self.tablafreq.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tablafreq.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tablafreq.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tablafreq.cellClicked.connect(self._on_freq_row_clicked)
        header = self.tablafreq.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        right_layout.addWidget(self.tablafreq)

        # 2. Comms en horizontal
        hlayout = QHBoxLayout()
        hlayout.setContentsMargins(0, 0, 0, 0)
        hlayout.setSpacing(0)
        self.comm1: commUI | None = None
        self.comm2: commUI | None = None

        if self.state.settings.ncomms == 2:
            self.comm1 = commUI(hlayout, 1, state=self.state, expand=False)
            hlayout.addStretch(1)
            self.comm2 = commUI(hlayout, 2, state=self.state, expand=False)
            self.comm1.talk_to(True)

            self.comm1.talk_toggled.connect(self._on_comm_talk_toggled)
            self.comm2.talk_toggled.connect(self._on_comm_talk_toggled)
            self.comm1.switch_freq.connect(self.set_freq_actions)
            self.comm2.switch_freq.connect(self.set_freq_actions)
        elif self.state.settings.ncomms == 1:
            self.comm1 = commUI(hlayout, 1, state=self.state, expand=True)
            self.comm1.talk_to(True)
            self.comm1.talk_toggled.connect(self._on_comm_talk_toggled)
            self.comm1.switch_freq.connect(self.set_freq_actions)

        self.state.comms[1].talking = True

        right_layout.addLayout(hlayout)

        # 3. Registro comms justo debajo de los comms (con spacing=10 de right_layout)
        self.logs = LogUI()
        right_layout.addWidget(self.logs)

        # Acciones en columna izquierda
        self.actions_ui = ActionsUI(left_layout, self.logs, "", self.state)
        left_layout.addStretch(1)

        # 4. Boton ajustes alineado con la base de la columna derecha
        self.settings_btn = QPushButton()
        self.settings_btn.setIcon(crear_icono_engranaje(18))
        self.settings_btn.setIconSize(QSize(18, 18))
        self.settings_btn.setFixedSize(QSize(36, 36))
        self.settings_btn.setToolTip("Ajustes")
        self.settings_btn.clicked.connect(self._on_settings_clicked)
        bottom_buttons = QHBoxLayout()
        bottom_buttons.addWidget(self.settings_btn)
        self.readback_btn = QPushButton("Colación")
        self.readback_btn.setMinimumHeight(36)
        self.readback_btn.hide()
        self.readback_btn.clicked.connect(self.actions_ui.perform_readback)
        self.actions_ui.readback_ready.connect(self.readback_btn.setVisible)
        bottom_buttons.addWidget(self.readback_btn)
        bottom_buttons.addStretch()
        left_layout.addLayout(bottom_buttons)

        self.init_freqs()
        self.logs.append_log("Bienvenido al simulador de ATC. Seleccione una frecuencia para comenzar.")

    def init_freqs(self):
        self.refresh_frequencies()

    def refresh_frequencies(self):
        data = self.state.xp_data
        rows = nearby(data.latitude, data.longitude, data.altitude_msl_m, data.altitude_agl_m)
        if rows == AVAILABLE_FREQS:
            return
        selected = self.tablafreq.currentRow()
        item = self.tablafreq.item(selected, 0) if selected >= 0 else None
        selected_freq = item.text() if item else None
        AVAILABLE_FREQS[:] = rows
        self.tablafreq.setRowCount(0)
        for row in rows:
            self.add_freq(row)
        if selected_freq:
            for index, row in enumerate(rows):
                if row[0] == selected_freq:
                    self.tablafreq.selectRow(index)
                    break

    def _on_freq_row_clicked(self, row: int, column: int) -> None:
        item_freq = self.tablafreq.item(row, 0)
        freq = item_freq.text() if item_freq is not None else ""
        self.set_freq(freq)

    def set_freq_actions(self, comm_num: int, freq: str):
        self.actions_ui.update_freq_type(obtener_tipo_por_frecuencia(freq) or "ATIS", freq)
        print(self.actions_ui.freq_type, "freq_type updated")
        self.actions_ui.display_actions()

    def add_freq(self, datos):
        fila = self.tablafreq.rowCount()
        self.tablafreq.insertRow(fila)
        for columna, valor in enumerate(datos):
            self.tablafreq.setItem(fila, columna, QTableWidgetItem(str(valor)))

    def set_freq(self, freq):
        if self.talking_to == 1 and self.comm1 is not None:
            self.comm1.set_freq(freq)
            self.state.comms[1].stby = freq
        elif self.talking_to == 2 and self.comm2 is not None:
            self.comm2.set_freq(freq)
            self.state.comms[2].stby = freq

    def _on_comm_talk_toggled(self, comm_num: int, active: bool):
        if self.state.settings.ncomms == 2:
            if not active:
                return
            if comm_num == 1:
                if self.comm2 is not None:
                    self.comm2.talk_to(False)
                if self.comm1 is not None:
                    self.comm1.talk_to(True)
                self.talking_to = 1
                self.state.comms[1].talking = True
                self.state.comms[1].listening = False
                self.state.comms[2].talking = False
                self.state.comms[2].listening = True
                print(self.state.curr_freq(), "TEST")
                self.actions_ui.update_freq_type(obtener_tipo_por_frecuencia(self.state.curr_freq()) or "ATIS", self.state.curr_freq())
            elif comm_num == 2:
                if self.comm1 is not None:
                    self.comm1.talk_to(False)
                if self.comm2 is not None:
                    self.comm2.talk_to(True)
                self.talking_to = 2
                self.state.comms[2].talking = True
                self.state.comms[2].listening = False
                self.state.comms[1].talking = False
                self.state.comms[1].listening = True
                print(self.state.curr_freq(), "TEST")
                self.actions_ui.update_freq_type(obtener_tipo_por_frecuencia(self.state.curr_freq()) or "ATIS", self.state.curr_freq())

    def _on_settings_clicked(self):
        self.settings_window = SettingsWindow(self.state)
        self.settings_window.show()
