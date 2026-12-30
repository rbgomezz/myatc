import time
import threading
from modules.state import State
from modules.icao import atis_airport, spell_icao
from modules.frases import phrase, atc_response
from modules.tts import speak, stop_audio, voice_language, localized_weather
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
    def __init__(self, freq_type, state: State, on_atis=None):
        self.frequency = ""
        self.freq_type = None
        self.curr_actions = {}
        self.auto_actions = {}
        self._lock = threading.Lock()
        self._atis_thread = None
        self._atis_stop = None
        self.state = state
        self.on_atis = on_atis
        self.change_freq(freq_type)
        self.act_data = {}
        

    def _read_atis(self, stop_event: threading.Event, tid: int | None):
        while not stop_event.is_set():
            data = self.state.xp_data
            voice = self.state.voice_for_frequency(self.frequency or self.state.curr_freq())
            language = voice_language(voice)
            lang = "ES" if language == "es" else "EN"

            def number(value, suffix):
                return f"{value:.0f}{suffix}" if isinstance(value, (int, float)) else "—"

            wind = number(data.wind_speed_kt, " kt")
            direction = number(data.wind_direction_deg, "°")
            visibility = number(data.visibility_km, " km")
            temperature = number(data.temperature_c, " °C")
            runway = data.runway_condition or "—"
            if lang != "EN":
                runway = {"dry": "seca", "wet": "mojada", "puddles": "con charcos",
                          "snow": "con nieve", "ice": "con hielo",
                          "snow_ice": "con nieve y hielo"}.get(runway, runway)
            airport = atis_airport(data.latitude, data.longitude, self.frequency)
            spoken_icao = spell_icao(airport) if airport else ""
            message = phrase("read_atis", lang, icao=spoken_icao, direction=direction, wind=wind,
                             visibility=visibility, temperature=temperature, runway=runway)
            if language not in ("es", "en"):
                message = localized_weather(language, direction, wind, visibility, temperature)
                if spoken_icao:
                    message = f"{spoken_icao}. {message}"
            if self.on_atis is not None:
                self.on_atis(message)
            speak(message, voice, stop_event)
            if stop_event.wait(timeout=3.0):
                break

    def _stop_atis(self):
        thread = self._atis_thread
        event = self._atis_stop
        self._atis_thread = None
        self._atis_stop = None

        if thread is not None and event is not None:
            event.set()
            stop_audio()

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

    def change_freq(self, freq_type, frequency=None):
        if frequency:
            # La búsqueda geográfica puede tardar la primera vez.
            threading.Thread(target=self.state.voice_for_frequency, args=(frequency,), daemon=True).start()
        with self._lock:
            if frequency is not None:
                self.frequency = frequency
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
                    return None
                label, command = match

        self.act_data = {}
        print(f"Executing action: {label} ({command})")
        from modules.frases import PILOT_PHRASES

        if command == "request_fp":
            if self.state.load_fp() and self.state.flight_plan is not None:
                self.summary = self.state.flight_plan.to_summary()
                self.act_data = {
                    "callsign": self.state.callsign,
                    "dep": spell_icao(self.summary.get("origin")),
                    "arr": spell_icao(self.summary.get("destination")),
                }
                return {
                    "action": phrase(command, self.state.pilot_language(), **self.act_data),
                    "_command": command,
                }
            command = "fp_not_loaded"
            self.act_data = {}
            return {
                "action": phrase(command, self.state.pilot_language(), **self.act_data),
                "_command": command,
            }

        if command == "request_ifr_clearance":
            if self.state.flight_plan is not None:
                summary = getattr(self, "summary", None) or self.state.flight_plan.to_summary()
                self.summary = summary
                self.act_data = {
                    "callsign": self.state.callsign,
                    "dep": spell_icao(summary.get("origin")),
                    "arr": spell_icao(summary.get("destination")),
                    "trans_altitude": summary.get("transition_altitude_ft"),
                    "squawk": getattr(self.state, "squawk", ""),
                }
                return {
                    "action": phrase(command, self.state.pilot_language(), **self.act_data),
                    "_command": command,
                }
            command = "fp_not_loaded"
            self.act_data = {}
            return {
                "action": phrase(command, self.state.pilot_language(), **self.act_data),
                "_command": command,
            }

        if command in PILOT_PHRASES:
            return {
                "action": phrase(
                    command,
                    self.state.pilot_language(),
                    callsign=self.state.callsign,
                    freq=self.frequency or self.state.curr_freq(),
                ),
                "_command": command,
            }

        return None

    def play_dialogue(self, command, pilot_message, on_response, on_finished):
        # on_finished se emite después de que termine el proceso de audio ATC.
        try:
            from modules.tts import voice_language
            frequency = self.frequency or self.state.curr_freq()
            voice = self.state.voice_for_frequency(frequency)
            lang = "ES" if voice_language(voice) == "es" else "EN"
            response = atc_response(command, lang, **self.act_data)
            stop = threading.Event()
            speak(pilot_message.get("action", "") if isinstance(pilot_message, dict) else pilot_message, self.state.pilot_voice(), stop)
            if response and voice:
                callsign = self.state.callsign
                if callsign and not response.lower().startswith(callsign.lower()):
                    response = f"{callsign}, {response}"
                on_response(response)
                speak(response, voice, stop, radio=True)
                on_finished(response)
                return
        except Exception as exc:
            print(f"Error en el diálogo: {exc}")
        on_finished(None)

    def get_actions(self):
        return self.curr_actions


