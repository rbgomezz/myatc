from PySide6.QtCore import QSize
from PySide6.QtWidgets import QSizePolicy, QTextEdit, QVBoxLayout, QWidget


class LogUI(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.log_comms = QTextEdit(self)
        self.log_comms.setReadOnly(True)
        self.log_comms.document().setMaximumBlockCount(500)
        self.log_comms.setFixedSize(QSize(600, 200))
        layout.addWidget(self.log_comms)

        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def append_log(self, message: str):
        self.log_comms.append(message)
