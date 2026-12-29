import json
import time
from urllib.error import URLError
from urllib.request import urlopen

BRIDGE_URL = "http://127.0.0.1:8765/"


def get_live_data() -> dict:
    with urlopen(BRIDGE_URL, timeout=3) as response:
        return json.load(response)
    
class XPData:
    def __init__(self, pos: dict, weather: dict):
        self.pos = pos
        self.weather = weather

        self.latitude = pos.get("latitude")
        self.longitude = pos.get("longitude")
        self.altitude_msl_m = pos.get("altitude_msl_m")
        self.altitude_agl_m = pos.get("altitude_agl_m")
        self.heading_true_deg = pos.get("heading_true_deg")
        self.heading_mag_deg = pos.get("heading_mag_deg")
        self.groundspeed_mps = pos.get("groundspeed_mps")

        self.temperature_c = weather.get("temperature_c")
        self.wind_speed_kt = weather.get("wind_speed_kt")
        self.wind_direction_deg = weather.get("wind_direction_deg")
        self.wind_source = weather.get("wind_source")
        self.pressure_pa = weather.get("pressure_pa")
        self.visibility_km = weather.get("visibility_km")
        self.runway_friction = weather.get("runway_friction")
        self.runway_condition = weather.get("runway_condition")

    @classmethod
    def from_payload(cls, data: dict):
        return cls(data.get("position") or {}, data.get("weather") or {})
