import sys
import threading
from modules.tts import speak
from typing import Any
from PySide6.QtCore import QObject, Qt, Signal
from modules.state import State
from modules.freq_actions import Actions
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ui.log import LogUI


class ActionsUI(QObject):
    atis_message = Signal(str)

    def __init__(self, layout: QVBoxLayout, log_ui: LogUI, freq_type: str, state: State, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.layout = layout
        self.log_ui = log_ui
        self.freq_type = freq_type
        self.atis_message.connect(self.log_ui.append_log, Qt.ConnectionType.QueuedConnection)
        self.actions = Actions(freq_type, state, on_atis=self.atis_message.emit)
        self.actions_list = self.actions.get_actions()

        self.padding = QFrame()
        self.padding.setFrameShape(QFrame.Shape.NoFrame)
        self.padding.setFixedSize(400, 370)
        self.padding.setMidLineWidth(0)

        padding_layout = QVBoxLayout(self.padding)
        padding_layout.setContentsMargins(0, 0, 0, 0)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.scroll_content = QWidget()
        self.buttons_layout = QVBoxLayout(self.scroll_content)
        self.buttons_layout.setContentsMargins(8, 8, 8, 8)
        self.buttons_layout.setSpacing(6)
        self.buttons_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.scroll_area.setWidget(self.scroll_content)
        padding_layout.addWidget(self.scroll_area)
        self.layout.addWidget(self.padding)

        self.display_actions()

    def update_freq_type(self, freq_type: str, frequency: str | None = None) -> None:
        self.freq_type = freq_type if freq_type is not None else "ATIS"
        self.actions.change_freq(self.freq_type, frequency)
        self.actions_list = self.actions.get_actions()
        self.display_actions()
        print(f"ActionsUI freq_type updated to: {self.freq_type}")

    def close(self) -> None:
        self.actions._stop_atis()

    def _clear_action_buttons(self) -> None:
        for i in reversed(range(self.buttons_layout.count())):
            item = self.buttons_layout.itemAt(i)
            if item is None:
                continue
            widget = item.widget()
            if widget is not None:
                self.buttons_layout.removeWidget(widget)
                widget.deleteLater()

    def display_actions(self) -> None:
        self._clear_action_buttons()
        for action_name, action_command in self.actions_list.items():
            action_button = QPushButton(action_name)
            action_button.setMinimumHeight(36)
            action_button.clicked.connect(lambda checked=False, cmd=action_command: self._on_action_clicked(cmd))
            self.buttons_layout.addWidget(action_button)

    def _on_action_clicked(self, action_command: Any) -> None:
        result = self.actions.execute_action(action_command)
        self.log_ui.append_log(f"Action triggered: {result}")
        if isinstance(result, str):
            threading.Thread(target=self.actions.play_dialogue,
                             args=(action_command, result, self.atis_message.emit), daemon=True).start()