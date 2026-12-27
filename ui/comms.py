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
    def __init__(self, layout: QHBoxLayout, num: int, state: State, parent: QWidget | None = None) -> None:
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
        self.padding.setFixedSize(290,100)
        self.padding.setMidLineWidth(0)
        self.padding_layout = QHBoxLayout(self.padding)
        btn_layout = QVBoxLayout()
        title = QLabel(f"VHF {self.commnum}")
        self.l_curr = QLabel(self.curr)
        self.l_stby = QLabel(self.stby)
        
        self.switchfrq = QPushButton("Switch")
        self.switchtalk = QPushButton("Talk" if self.talk_active else "Listen")

        self.switchfrq.clicked.connect(self.on_switchfreq)
        self.switchtalk.clicked.connect(self.on_talk_to)

        self.padding_layout.addLayout(btn_layout)
        self.padding_layout.addSpacing(30)
        self.padding_layout.addWidget(self.l_curr)
        self.padding_layout.addWidget(self.l_stby)
        btn_layout.addWidget(title)
        btn_layout.addWidget(self.switchfrq)
        btn_layout.addWidget(self.switchtalk)
        layout.addWidget(self.padding, alignment=Qt.AlignmentFlag.AlignRight)
        layout.addSpacing(20)

    def on_switchfreq(self):
        self.curr, self.stby = self.stby, self.curr
        self.l_curr.setText(self.curr)
        self.l_stby.setText(self.stby)
        print(self.state.comms[self.commnum].swap())
        self.switch_freq.emit(self.commnum, self.curr)
        print(self.curr, self.stby)

    def on_talk_to(self):
        self.talk_active = not self.talk_active
        self.talk_toggled.emit(self.commnum, self.talk_active)

    def talk_to(self, talk):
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


