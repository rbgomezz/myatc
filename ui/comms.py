import sys
from typing import Any
from PySide6.QtCore import QObject, Qt, Signal
from modules.state import State
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QPushButton,
    QTextEdit,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)


class commUI(QObject):
    talk_toggled = Signal(int, bool)
    switch_freq = Signal(int, str)

    def __init__(
        self,
        layout: QHBoxLayout,
        num: int,
        state: State,
        expand: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.state = state
        # Frecuencias
        self.curr = "000.000"
        self.stby = "123.321"
        self.commnum = num
        # Si está activo o no
        self.talk_active = False

        self.padding = QFrame()
        self.padding.setFrameShape(QFrame.Shape.Box)
        self.padding.setFixedHeight(100)
        if not expand:
            self.padding.setFixedWidth(290)
        self.padding.setMidLineWidth(0)

        self.padding_layout = QHBoxLayout(self.padding)
        self.padding_layout.setContentsMargins(12, 8, 12, 8)
        self.padding_layout.setSpacing(12)

        # Columna izquierda: título + botones centrados verticalmente
        btn_container = QWidget()
        btn_container.setFixedWidth(110)
        btn_layout = QVBoxLayout(btn_container)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        btn_layout.setSpacing(6)
        btn_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        title = QLabel(f"VHF {self.commnum}")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_layout.addWidget(title)

    
        self.switchfrq = QPushButton("Switch")
        self.switchfrq.clicked.connect(self.on_switchfreq)
        btn_layout.addWidget(self.switchfrq)
        if self.state.settings.ncomms == 2:
            self.switchtalk = QPushButton("Talk" if self.talk_active else "Listen")
            self.switchtalk.clicked.connect(self.on_talk_to)
            btn_layout.addWidget(self.switchtalk)

        # Zona derecha: frecuencias simétricas
        self.l_curr = QLabel(self.curr)
        self.l_curr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.l_stby = QLabel(self.stby)
        self.l_stby.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.padding_layout.addWidget(btn_container)
        self.padding_layout.addWidget(self.l_curr, stretch=1)
        self.padding_layout.addWidget(self.l_stby, stretch=1)

        if expand:
            layout.addWidget(self.padding, stretch=1)
        else:
            layout.addWidget(self.padding)

    def on_switchfreq(self):
        self.curr, self.stby = self.stby, self.curr
        self.l_curr.setText(self.curr)
        self.l_stby.setText(self.stby)
        print(self.state.comms[self.commnum].swap())
        self.switch_freq.emit(self.commnum, self.curr)
        print(self.curr, self.stby)

    def on_talk_to(self):
        if self.state.settings.ncomms == 2:
            self.talk_active = not self.talk_active
            self.talk_toggled.emit(self.commnum, self.talk_active)

    def talk_to(self, talk):
        if self.state.settings.ncomms == 2:
            if talk:
                print(f"Talking to {self.commnum}")
                self.talk_active = True
                self.padding.setFrameShadow(QFrame.Shadow.Plain)
                self.padding.setLineWidth(4)
                self.switchtalk.setText("Active")
            else:
                self.talk_active = False
                self.padding.setLineWidth(1)
                self.switchtalk.setText("Listening")

    def set_freq(self, freq: str):
        self.stby = freq
        self.l_stby.setText(self.stby)
