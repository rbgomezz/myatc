import time
import threading
from modules.tts import VOICES, country_at, voices_for_country
from modules.settings import load_settings
from modules.live_receiver import XPData
from modules.flight_plan import get_flight_plan, flight_plan

import random

# Códigos reservados/especiales habituales (emergencia, VFR/IFR genéricos, militar, nacionales)
RESERVED_SQUAWKS: set[str] = {
    # Universales / especiales
    "0000",  # No discreto / fallo / interceptación según región
    "1000",  # Mode S / no discreto ICAO / IFR Canadá
    "1200",  # VFR EE. UU./Canadá
    "1202",  # Planeadores VFR (EE. UU./Canadá)
    "1255",  # Incendios (EE. UU.)
    "1277",  # SAR VFR (EE. UU.)
    "2000",  # Entrada sin código / IFR no controlado
    "4000",  # Militar / áreas restringidas (EE. UU.)
    "7000",  # VFR conspicuity (Europa/Reino Unido)
    "7400",  # Pérdida de enlace UAS
    "7500",  # Interferencia ilícita / secuestro
    "7600",  # Fallo de comunicaciones
    "7700",  # Emergencia general
    "7777",  # Interceptación militar (EE. UU.)
    # Ejemplos nacionales/operativos frecuentes (p. ej. UK/DE)
    "0020", "0021", "0022", "0023", "0024", "0025", "0030", "0032", "0033",
    "7001", "7002", "7003", "7004", "7005", "7006", "7007", "7010",
}

def gen_squawk(
    *,
    exclude: set[str] | None = None,
    allow_non_discrete: bool = False,
    octal_only: bool = True,
) -> str:
    """Devuelve un código squawk de 4 caracteres evitando reservados."""
    blocked = set(RESERVED_SQUAWKS)
    if exclude:
        blocked.update(exclude)

    digits = "01234567" if octal_only else "0123456789"
    while True:
        code = "".join(random.choice(digits) for _ in range(4))
        if code in blocked:
            continue
        if not allow_non_discrete and code.endswith("00"):
            continue
        return code

class Comm:
    def __init__(self, commid: int = 1):
        self.commid = commid
        self.curr = "000.000"
        self.stby = "123.321"
        self.listening = False
        self.talking = False

    def swap(self):
        self.curr, self.stby = self.stby, self.curr
        return self.curr, self.stby, f"From state {self.commid}"

class Log:
    def __init__(self, entity: str, message: str):
        self.entity = entity
        self.message = message

class State:
    def __init__(self, xp_data: XPData):
        self.xp_data = xp_data
        self.comms = {1: Comm(1), 2: Comm(2)}
        self.freqs = []
        self.logs = []
        self.settings = load_settings()
        # Pares (frecuencia, id de voz). Una voz queda reservada por frecuencia.
        self.frequency_voices: list[tuple[str, str]] = []
        self._voice_lock = threading.Lock()

        self.flight_phase = "" # preflight, taxi, take-off, climb, cruise, descent, approach, landing, arrival
        self._phase_sample: tuple[float, float] | None = None
        self.flying = True
        self.callsign = "Aircraft"
        self.flight_plan = None
        self.flight_plan_loaded = False
        self.squawk = "0000"

    def load_fp(self):
        self.flight_plan = flight_plan(get_flight_plan(self.settings))
        self.callsign = self.flight_plan.callsign
        self.squawk = gen_squawk()
        self.flight_plan_loaded = True
        print(self.squawk)
        return isinstance(self.flight_plan, flight_plan)
    
    def pilot_home_voice(self):
        selected = self.settings.pilot_voice
        if any(v["id"] == selected for v in VOICES):
            return selected
        return next((v["id"] for v in VOICES
                     if v["language"].upper() == self.settings.pilot_lang), None)

    def pilot_voice(self):
        # La voz del piloto permanece fija aunque cambie el idioma de la frase.
        return self.pilot_home_voice()

    def pilot_language(self):
        voice = self.pilot_voice()
        home = next((v for v in VOICES if v["id"] == voice), None)
        country = country_at(self.xp_data.latitude, self.xp_data.longitude)
        if home and country == home["country"]:
            return home["language"].upper()
        return "EN"

    def voice_for_frequency(self, frequency: str):
        # La primera asignación se conserva durante toda la sesión.
        with self._voice_lock:
            existing = next((v for f, v in self.frequency_voices if f == frequency), None)
            if existing is not None:
                return existing

        country = country_at(self.xp_data.latitude, self.xp_data.longitude)
        local = voices_for_country(country) if country else []
        # Primero el idioma preferido del país, después inglés si se agotan las voces.
        if local:
            language = local[0]["language"]
            local = [v for v in local if v["language"] == language]
        candidates = local + [v for v in VOICES if v["language"] == "en" and v not in local]
        allowed = {v["id"] for v in candidates}
        with self._voice_lock:
            # Otra consulta pudo asignar la voz mientras se buscaba el país.
            existing = next((v for f, v in self.frequency_voices if f == frequency), None)
            if existing is not None:
                return existing
            used = {v for _, v in self.frequency_voices}
            pilot = self.pilot_voice()
            voice = next((v["id"] for v in candidates if v["id"] not in used and v["id"] != pilot), None)
            if voice:
                self.frequency_voices.append((frequency, voice))
            return voice

    def update_flight_phase(self):
        """Estimate the flight phase from AGL, groundspeed and altitude trend."""
        agl = self.xp_data.altitude_agl_m
        altitude = self.xp_data.altitude_msl_m
        speed = self.xp_data.groundspeed_mps
        if not isinstance(agl, (int, float)) or not isinstance(altitude, (int, float)) or not isinstance(speed, (int, float)):
            return self.flight_phase

        now = time.monotonic()
        vertical_speed = 0.0
        if self._phase_sample is not None:
            previous_altitude, previous_time = self._phase_sample
            elapsed = now - previous_time
            if 0 < elapsed < 30:
                vertical_speed = (altitude - previous_altitude) / elapsed
        self._phase_sample = (altitude, now)
        previous_phase = self.flight_phase

        if agl <= 3:
            if previous_phase in ("climb", "cruise", "descent", "approach", "landing"):
                phase = "landing" if speed >= 35 else "arrival"
            elif speed >= 35:
                phase = "take-off"
            elif speed >= 1:
                phase = "taxi"
            elif previous_phase in ("arrival", "landing"):
                phase = "arrival"
            else:
                phase = "preflight"
        elif agl < 450 and vertical_speed < -0.8:
            phase = "approach"
        elif vertical_speed > 0.8:
            phase = "climb"
        elif vertical_speed < -0.8:
            phase = "descent"
        elif previous_phase == "approach" and agl < 450:
            phase = "approach"
        elif agl < 150 and previous_phase in ("take-off", "taxi", "preflight", "climb"):
            phase = "climb"
        else:
            phase = "cruise"

        self.flight_phase = phase
        self.flying = agl > 3
        return phase
    def add_log(self, entity: str, message: str):
        log_entry = Log(entity, message)
        self.logs.append(log_entry)

    def curr_freq(self) -> str:
        print(self.comms[1].talking, self.comms[2].talking)
        return self.comms[1].curr if self.comms[1].talking else self.comms[2].curr





