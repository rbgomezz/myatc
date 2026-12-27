import sys
from PySide6.QtWidgets import QApplication
from ui.main import MainWindow
from modules.comms import commMod
from modules.state import State

if __name__ == "__main__":
    app = QApplication(sys.argv)
    state = State()
    window = MainWindow(state)
    window.show()
    sys.exit(app.exec())