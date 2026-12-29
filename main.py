import json
import sys
from PySide6.QtCore import QTimer, QUrl
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply
from PySide6.QtWidgets import QApplication
from ui.main import MainWindow
from modules.state import State
from modules.live_receiver import BRIDGE_URL, XPData

if __name__ == "__main__":
    app = QApplication(sys.argv)
    state = State(XPData.from_payload({}))
    network = QNetworkAccessManager(app)
    timer = QTimer(app)
    timer.setInterval(5000)
    pending = None

    def receive_data(reply):
        global pending
        try:
            if reply.error() == QNetworkReply.NetworkError.NoError:
                payload = json.loads(bytes(reply.readAll()))
                if isinstance(payload, dict):
                    state.xp_data = XPData.from_payload(payload)
                    state.update_flight_phase()
                    window.refresh_frequencies()
        except (ValueError, TypeError):
            pass
        finally:
            pending = None
            reply.deleteLater()

    def update_xp_data():
        global pending
        if pending is not None:
            return
        request = QNetworkRequest(QUrl(BRIDGE_URL))
        request.setTransferTimeout(3000)
        pending = network.get(request)
        pending.finished.connect(lambda reply=pending: receive_data(reply))

    timer.timeout.connect(update_xp_data)
    window = MainWindow(state)
    window.show()
    update_xp_data()
    timer.start()
    sys.exit(app.exec())



