import math
from PySide6.QtCore import QPoint, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from modules.state import State
from modules.tts import VOICES, COUNTRIES_BY_LANGUAGE, voices_for_country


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
        self.setWindowTitle("ConfiguraciÃ³n")
        self.setFixedSize(QSize(600, 400))

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(10)

        simb_button_layout = QHBoxLayout()
        self.simbrief_id_text = QLabel("SimBrief ID:")
        self.simbrief_id_input = QTextEdit()
        self.simbrief_id_input.setPlainText(
            self.state.settings.simbrief_id
            if isinstance(self.state.settings.simbrief_id, str)
            else ""
        )
        self.simbrief_id_input.setMaximumSize(QSize(90, 30))

        ncomms_button_layout = QHBoxLayout()
        self.ncomms_text = QLabel("NÃºmero de VHF:")
        self.ncomms_input = QTextEdit()
        self.ncomms_input.setPlainText(
            str(self.state.settings.ncomms)
            if isinstance(self.state.settings.ncomms, int)
            else ""
        )
        self.ncomms_input.setMaximumSize(QSize(90, 30))

        pilot_lang_layout = QHBoxLayout()
        self.pilot_lang_text = QLabel("Idioma nativo del piloto:")
        self.pilot_lang_combo = QComboBox()
        self.pilot_lang_combo.addItems(["ES", "EN"])
        current_lang = getattr(self.state.settings, "pilot_lang", "ES")
        idx = self.pilot_lang_combo.findText(str(current_lang).upper())
        self.pilot_lang_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.pilot_lang_combo.setMaximumSize(QSize(90, 30))

        # El catálogo se amplía al añadir modelos a voice_catalog.json.
        self.nationality_combo = QComboBox()
        countries = {v["country"] for v in VOICES}
        for codes in COUNTRIES_BY_LANGUAGE.values():
            countries.update(codes.split())
        self.nationality_combo.addItems(sorted(countries))
        self.nationality_combo.setCurrentText(self.state.settings.pilot_nationality)
        self.voice_combo = QComboBox()
        self._refresh_voices()
        self.nationality_combo.currentTextChanged.connect(self._refresh_voices)
        voice_layout = QHBoxLayout()
        voice_layout.addWidget(QLabel("Nacionalidad del piloto"))
        voice_layout.addWidget(self.nationality_combo)
        voice_layout.addWidget(QLabel("Voz"))
        voice_layout.addWidget(self.voice_combo)

        simb_button_layout.addStretch(1)
        simb_button_layout.addWidget(self.simbrief_id_text)
        simb_button_layout.addWidget(self.simbrief_id_input)
        simb_button_layout.addStretch(1)

        ncomms_button_layout.addStretch(1)
        ncomms_button_layout.addWidget(self.ncomms_text)
        ncomms_button_layout.addWidget(self.ncomms_input)
        ncomms_button_layout.addStretch(1)

        pilot_lang_layout.addStretch(1)
        pilot_lang_layout.addWidget(self.pilot_lang_text)
        pilot_lang_layout.addWidget(self.pilot_lang_combo)
        pilot_lang_layout.addStretch(1)

        main_layout.addLayout(simb_button_layout)
        main_layout.addLayout(ncomms_button_layout)
        main_layout.addLayout(pilot_lang_layout)
        main_layout.addLayout(voice_layout)

        main_layout.addStretch(1)

        save_layout = QHBoxLayout()
        self.save_btn = QPushButton("Guardar")
        self.save_btn.setIcon(crear_icono_disquete(18))
        self.save_btn.setIconSize(QSize(18, 18))
        self.save_btn.clicked.connect(self._on_save_clicked)

        save_layout.addStretch(1)
        save_layout.addWidget(self.save_btn)
        main_layout.addLayout(save_layout)

    def _refresh_voices(self):
        self.voice_combo.clear()
        for voice in voices_for_country(self.nationality_combo.currentText()):
            self.voice_combo.addItem(voice["id"])
        selected = self.voice_combo.findText(self.state.settings.pilot_voice)
        if selected >= 0:
            self.voice_combo.setCurrentIndex(selected)

    def _on_save_clicked(self) -> None:
        simbrief_id = self.simbrief_id_input.toPlainText().strip()
        raw_ncomms = self.ncomms_input.toPlainText().strip()
        pilot_lang = self.pilot_lang_combo.currentText()

        try:
            ncomms = int(raw_ncomms)
        except ValueError:
            ncomms = self.state.settings.ncomms

        with self.state._voice_lock:
            self.state.frequency_voices.clear()
        self.state.settings.simbrief_id = simbrief_id
        self.state.settings.ncomms = ncomms
        self.state.settings.pilot_lang = pilot_lang

        if hasattr(self.state.settings, "save_settings"):
            try:
                self.state.settings.save_settings(simbrief_id, ncomms, pilot_lang,
                                                  self.nationality_combo.currentText(), self.voice_combo.currentText())
            except TypeError:
                self.state.settings.save_settings(simbrief_id, ncomms)