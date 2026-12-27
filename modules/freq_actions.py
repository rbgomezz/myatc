import time
import threading

FREQ_TYPES = {
    "ATIS": "ATIS",
    "Delivery": "DEL",
    "Ground": "GND",
    "Tower": "TWR",
    "Approach": "APP",
    "Center": "CTR",
    "Emergency": "EMG",
}


class Actions:
    def __init__(self, freq_type):
        self.freq_type = None
        self.curr_actions = {}
        self.auto_actions = {}
        self._lock = threading.Lock()
        self._atis_thread = None
        self._atis_stop = None
        self.change_freq(freq_type)

    def _read_atis(self, stop_event: threading.Event, tid: int | None):
        print(f"[ATIS {tid}] iniciado", flush=True)
        while not stop_event.is_set():
            print(f"[ATIS {tid}] Playing ATIS", flush=True)
            triggered = stop_event.wait(timeout=3.0)
            print(f"[ATIS {tid}] wait() -> triggered={triggered}", flush=True)
            if triggered:
                break
        print(f"[ATIS {tid}] detenido limpiamente", flush=True)


    def _stop_atis(self):
        thread = self._atis_thread
        event = self._atis_stop
        self._atis_thread = None
        self._atis_stop = None

        if thread is not None and event is not None:
            print(f"[MAIN] disparando event.set() para hilo {thread.ident}", flush=True)
            event.set()
            thread.join(timeout=5)
            print(f"[MAIN] is_alive() tras join = {thread.is_alive()}", flush=True)

    def _set_actions_for_freq(self, freq_type):
        self.curr_actions = {}
        if freq_type == "DLY" or freq_type == "DEL":
            self.curr_actions = {
                "Radio check": "radio_check",
                "Cargar plan de vuelo": "request_fp",
                "Solicitar autorización IFR": "request_ifr_clearance",
                "Solicitar autorización VFR": "request_vfr_clearance",
            }
        elif freq_type == "GND":
            self.curr_actions = {
                "Solicitar GPU": "request_gpu",
                "Solicitar pasillo": "request_jetway",
                "Solicitar escalera": "request_ladder",
                "Solicitar catering": "request_catering",
                "Solicitar carga": "request_weight",
                "Solicitar carga de combustible": "request_fuel",
                "Solicitar rodaje a pista": "request_taxi",
                "Solicitar rodaje a puerta de embarque": "request_taxi_gate",
                "Solicitar rodaje a parking": "request_taxi_parking",
                "Solicitar retroceso": "request_pushback",
            }
        elif freq_type == "TWR":
            self.curr_actions = {
                "Solicitar entrada a pista": "request_runway_entry",
                "Solicitar autorización de despegue": "request_takeoff_clearance",
                "Cancelar despegue": "cancel_takeoff",
                "Solicitar autorización de aterrizaje": "request_landing_clearance",
                "Go Around": "go_around",
                "Solicitar rodaje": "request_taxi",
            }
        elif freq_type == "APP":
            self.curr_actions = {
                "Solicitar ascenso": "request_ascend_to",
                "Solicitar descenso": "request_descend_to",
                "Solicitar aproximación": "request_approach",
                "Solicitar otra pista": "request_rwy_change",
            }
        elif freq_type == "OCC":
            self.curr_actions = {
                "Tráfico a la vista": "traffic_in_sight",
                "Solicitar desvío": "request_divert",
                "Solicitar descenso": "request_descent",
                "MAY DAY": "may_day",
                "PAN PAN": "pan_pan",
            }

    def change_freq(self, freq_type):
        with self._lock:
            self.freq_type = freq_type
            self._set_actions_for_freq(freq_type)

            if freq_type == "ATIS":
                if self._atis_thread is None or not self._atis_thread.is_alive():
                    stop_event = threading.Event()

                    def runner():
                        tid = threading.get_ident()
                        self._read_atis(stop_event, tid)

                    thread = threading.Thread(target=runner, daemon=True)
                    self._atis_stop = stop_event
                    self._atis_thread = thread
                    thread.start()
            else:
                self._stop_atis()

    def execute_action(self, action: str):
        with self._lock:
            if action in self.curr_actions:
                label, command = action, self.curr_actions[action]
            else:
                match = next(
                    ((k, v) for k, v in self.curr_actions.items() if v == action),
                    None,
                )
                if match is None:
                    print(f"Action '{action}' not found for frequency type '{self.freq_type}'")
                    return
                label, command = match

        print(f"Executing action: {label} ({command})")
        # aquí mandas `command`



    def get_actions(self):
        return self.curr_actions


if __name__ == "__main__":
    test = Actions("ATIS")
    time.sleep(4)
    test.change_freq("DLY")
    time.sleep(1)
    print("Frecuencia actual:", test.freq_type, flush=True)
    print("Acciones:", test.get_actions(), flush=True)
