import time
import threading
from modules.state import State
from modules.frases import phrase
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
    def __init__(self, freq_type, state: State):
        self.freq_type = None
        self.curr_actions = {}
        self.auto_actions = {}
        self._lock = threading.Lock()
        self._atis_thread = None
        self._atis_stop = None
        self.state = state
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
        phase = self.state.flight_phase
        flying = self.state.flying

        # preflight, taxi, take-off, climb, cruise, descent, approach, landing, arrival

        # DELIVERY
        if freq_type == "DLY" or freq_type == "DEL" and not flying:
            self.curr_actions = {
                "Radio check": "radio_check",
                "Cargar plan de vuelo": "request_fp",
                "Solicitar autorización IFR": "request_ifr_clearance",
                "Solicitar autorización VFR": "request_vfr_clearance",
            }
        elif freq_type == "DLY" or freq_type == "DEL" and flying:
            self.curr_actions = {
                "Radio check": "radio_check",
                "Solicitar seguimiento de vuelo": "request_flight_following",
            }

        # GROUND    
        elif freq_type == "GND" and phase == "preflight":
            self.curr_actions = {
                "Solicitar GPU": "request_gpu",
                "Solicitar pasillo": "request_jetway",
                "Solicitar escalera": "request_ladder",
                "Solicitar catering": "request_catering",
                "Solicitar carga": "request_weight",
                "Solicitar carga de combustible": "request_fuel",
                "Solicitar rodaje a pista": "request_taxi",
                "Solicitar retroceso": "request_pushback",
            }
        elif freq_type == "GND" and phase == "taxi":
            self.curr_actions = {
                "Solicitar rodaje a puerta de embarque": "request_taxi_gate",
                "Solicitar rodaje a parking": "request_taxi_parking",
            }
        elif freq_type == "GND" and phase == "arrival":
            self.curr_actions = {
                "Solicitar rodaje a puerta de embarque": "request_taxi_gate",
                "Solicitar rodaje a parking": "request_taxi_parking",
            }

        # TOWER
        elif freq_type == "TWR" and phase == "taxi":
            self.curr_actions = {
                "Solicitar entrada a pista": "request_runway_entry",
            }
        elif freq_type == "TWR" and phase == "take-off":
            self.curr_actions = {
                "Solicitar autorización de despegue": "request_takeoff_clearance",
                "Cancelar despegue": "cancel_takeoff",
            }
        elif freq_type == "TWR" and phase == "approach":
            self.curr_actions = {
                "Solicitar autorización de aterrizaje": "request_landing_clearance",
                "Go Around": "go_around",
            }

        # APPROACH    
        elif freq_type == "APP" and phase == "climb":
            self.curr_actions = {
                "Solicitar ascenso a TOC": "request_ascend_to",
            }
        elif freq_type == "APP" and phase == "approach":
            self.curr_actions = {
                "Solicitar aproximación": "request_approach",
                "Solicitar otra pista": "request_rwy_change",
            }


        # OCC / CC
        elif freq_type == "OCC" and phase == "climb" or phase == "cruise":
            self.curr_actions = {
                "Tráfico a la vista": "traffic_in_sight",
                "Solicitar desvío": "request_divert",
                "MAY DAY": "may_day",
                "PAN PAN": "pan_pan",
            }
        elif freq_type == "OCC" and phase == "descent":
            self.curr_actions = {
                "Tráfico a la vista": "traffic_in_sight",
                "Solicitar desvío": "request_divert",
                "Solicitar descenso": "request_descent",
                "MAY DAY": "may_day",
                "PAN PAN": "pan_pan",
            }
        else:
            self.curr_actions = {}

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
        if command == "radio_check":
            return phrase(command, self.state.settings.pilot_lang, callsign=self.state.callsign, freq=self.state.curr_freq())
            
        # aquí mandas `command`



    def get_actions(self):
        return self.curr_actions
