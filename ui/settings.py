import math
from PySide6.QtCore import QLocale, QPoint, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QCheckBox,
    QFormLayout,
    QLineEdit,
    QSpinBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from modules.state import State
from modules.tts import VOICES


def crear_icono_disquete(size: int = 18, color: str = "#d8dee9") -> QIcon:
    icon = QIcon()
    for dpr in (1, 2):
        px_size = size * dpr
        pixmap = QPixmap(px_size, px_size)
        pixmap.fill(Qt.GlobalColor.transparent)
        pixmap.setDevicePixelRatio(dpr)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        pen = QPen(QColor(color), max(1.2, size * 0.08))
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        margin = size * 0.16
        side = size - margin * 2
        cut = size * 0.16

        # Cuerpo del disquete con esquina recortada arriba a la derecha
        body = [
            QPoint(int(margin), int(margin)),
            QPoint(int(margin + side - cut), int(margin)),
            QPoint(int(margin + side), int(margin + cut)),
            QPoint(int(margin + side), int(margin + side)),
            QPoint(int(margin), int(margin + side)),
        ]
        painter.drawPolygon(body)

        # Ranura superior (metÃ¡lica)
        painter.drawRect(
            QRectF(margin + side * 0.22, margin + 1, side * 0.45, side * 0.28)
        )
        # Etiqueta inferior
        painter.drawRect(
            QRectF(margin + side * 0.18, margin + side * 0.56, side * 0.64, side * 0.44)
        )

        painter.end()
        icon.addPixmap(pixmap)
    return icon


class SettingsWindow(QMainWindow):
    def __init__(self, state):
        super().__init__()
        self.state = state
        self.setWindowTitle("Configuración")
        self.setMinimumSize(480, 300)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)

        # Campos alineados y con una altura uniforme.
        form = QFormLayout()
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(12)
        self.simbrief_id_input = QLineEdit(self.state.settings.simbrief_id)
        self.ncomms_input = QSpinBox()
        self.ncomms_input.setRange(1, 2)
        self.ncomms_input.setValue(self.state.settings.ncomms)
        self.language_combo = QComboBox()
        names = {"ES": "Español", "EN": "Inglés"}
        for code in sorted({v["language"].upper() for v in VOICES} | {"ES", "EN"}):
            name = names.get(code) or QLocale(code.lower()).nativeLanguageName() or code
            self.language_combo.addItem(f"{name} ({code})", code)
        index = self.language_combo.findData(self.state.settings.pilot_lang)
        self.language_combo.setCurrentIndex(max(0, index))
        self.voice_combo = QComboBox()
        self.language_combo.currentIndexChanged.connect(self._refresh_voices)
        self._refresh_voices()

        for label, widget in (("SimBrief ID", self.simbrief_id_input),
                              ("Número de VHF", self.ncomms_input),
                              ("Idioma del piloto", self.language_combo),
                              ("Voz del piloto", self.voice_combo)):
            widget.setMinimumHeight(34)
            form.addRow(label, widget)
        self.manual_readback = QCheckBox("Colación manual")
        self.manual_readback.setChecked(self.state.settings.manual_readback)
        form.addRow("Comunicaciones", self.manual_readback)
        layout.addLayout(form)
        layout.addStretch()

        buttons = QHBoxLayout()
        buttons.addStretch()
        close_btn = QPushButton("Cerrar")
        close_btn.setMinimumSize(90, 34)
        close_btn.clicked.connect(self.close)
        self.save_btn = QPushButton("Guardar")
        self.save_btn.setMinimumSize(100, 34)
        self.save_btn.setIcon(crear_icono_disquete(18))
        self.save_btn.clicked.connect(self._on_save_clicked)
        buttons.addWidget(close_btn)
        buttons.addWidget(self.save_btn)
        layout.addLayout(buttons)

    def _refresh_voices(self, *args):
        self.voice_combo.clear()
        language = self.language_combo.currentData()
        for voice in VOICES:
            if voice["language"].upper() == language:
                self.voice_combo.addItem(voice["id"])
        index = self.voice_combo.findText(self.state.settings.pilot_voice)
        if index >= 0:
            self.voice_combo.setCurrentIndex(index)

    def _on_save_clicked(self):
        old_voice = self.state.pilot_home_voice()
        self.state.settings.save_settings(
            self.simbrief_id_input.text().strip(),
            self.ncomms_input.value(),
            pilot_lang=self.language_combo.currentData(),
            pilot_voice=self.voice_combo.currentText(),
            manual_readback=self.manual_readback.isChecked(),
        )
        if old_voice != self.state.pilot_home_voice():
            with self.state._voice_lock:
                self.state.frequency_voices.clear()
        self.close()
