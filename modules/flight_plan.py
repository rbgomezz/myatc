"""Consulta y parseo del último plan de vuelo generado en SimBrief."""
from dataclasses import dataclass, field
import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from modules.settings import load_settings, settings

FETCH_URL = "https://www.simbrief.com/api/xml.fetcher.php"


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        # En algunos JSON de SimBrief un array de un elemento se serializa como {"0": {...}}
        keys = sorted(value.keys(), key=lambda k: int(k) if str(k).isdigit() else str(k))
        return [value[k] for k in keys]
    return []


def _str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    return str(value).strip()


def _int(value: Any, default: int | None = None) -> int | None:
    if value is None or value == "":
        return default
    try:
        return int(float(str(value).strip()))
    except (ValueError, TypeError):
        return default


def _float(value: Any, default: float | None = None) -> float | None:
    if value is None or value == "":
        return default
    try:
        return float(str(value).strip())
    except (ValueError, TypeError):
        return default


@dataclass(frozen=True)
class AirportPoint:
    icao: str
    iata: str
    name: str
    runway: str
    elevation_ft: int | None
    latitude: float | None
    longitude: float | None
    metar: str
    taf: str
    atis: str
    plan_rwy: str = ""
    trans_alt: int | None = None
    trans_level: int | None = None


@dataclass(frozen=True)
class Waypoint:
    ident: str
    name: str
    type: str
    via_airway: str
    altitude_ft: int | None
    track_true: float | None
    track_mag: float | None
    groundspeed_kts: int | None
    distance_nm: float | None
    distance_remaining_nm: float | None
    ete_sec: int | None
    time_total_sec: int | None
    fuel_planned_kg: float | None
    fuel_remaining_kg: float | None
    wind_dir: int | None
    wind_spd: int | None
    oat_c: int | None
    latitude: float | None
    longitude: float | None
    is_sid_star: bool


@dataclass(frozen=True)
class FuelSummary:
    unit: str
    taxi_kg: float | None
    enroute_burn_kg: float | None
    contingency_kg: float | None
    reserve_kg: float | None
    alternate_kg: float | None
    extra_kg: float | None
    min_takeoff_kg: float | None
    plan_takeoff_kg: float | None
    plan_ramp_kg: float | None
    plan_landing_kg: float | None


@dataclass(frozen=True)
class WeightSummary:
    unit: str
    passengers: int | None
    baggage_kg: float | None
    payload_kg: float | None
    est_dry_operating_kg: float | None
    est_zero_fuel_kg: float | None
    max_zero_fuel_kg: float | None
    est_takeoff_kg: float | None
    max_takeoff_kg: float | None
    est_landing_kg: float | None
    max_landing_kg: float | None


@dataclass(frozen=True)
class TimesSummary:
    est_out_utc: str
    est_off_utc: str
    est_on_utc: str
    est_in_utc: str
    est_block_sec: int | None
    est_time_enroute_sec: int | None
    sched_out_utc: str
    sched_in_utc: str


def get_flight_plan(config: settings | None = None) -> dict:
    """Devuelve el OFP de SimBrief como diccionario JSON."""
    config = config or load_settings()
    pilot_id = config.simbrief_id.strip()
    if not pilot_id.isdigit():
        raise ValueError("Configura un Pilot ID numérico de SimBrief en ajustes.")

    query = urlencode({"userid": pilot_id, "json": "v2", "client": "MyATC"})
    try:
        with urlopen(f"{FETCH_URL}?{query}", timeout=15) as response:
            data = json.load(response)
    except HTTPError as exc:
        raise RuntimeError(
            f"SimBrief devolvió HTTP {exc.code}. Comprueba el ID y que exista un plan generado."
        ) from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError("No se pudo conectar con SimBrief.") from exc
    except (ValueError, UnicodeError) as exc:
        raise RuntimeError("SimBrief devolvió una respuesta JSON inválida.") from exc

    if not isinstance(data, dict):
        raise RuntimeError("Formato de plan de vuelo inesperado.")
    if str(data.get("fetch", {}).get("status", "")).lower().startswith("error"):
        raise RuntimeError(str(data["fetch"]["status"]))
    return data


class flight_plan:
    def __init__(self, data: dict[str, Any]):
        self.data: dict[str, Any] = _dict(data)

        params = _dict(self.data.get("params"))
        general = _dict(self.data.get("general"))
        aircraft = _dict(self.data.get("aircraft"))
        origin = _dict(self.data.get("origin"))
        destination = _dict(self.data.get("destination"))
        alternate = _dict(self.data.get("alternate"))
        fuel = _dict(self.data.get("fuel"))
        weights = _dict(self.data.get("weights"))
        times = _dict(self.data.get("times"))
        atc = _dict(self.data.get("atc"))
        weather = _dict(self.data.get("weather"))
        navlog_raw = _list(self.data.get("navlog"))

        # Identificación y ATC
        self.ofp_id: str = _str(params.get("request_id"))
        self.units: str = _str(params.get("units"), "kgs").lower()
        self.airline: str = _str(general.get("icao_airline"))
        self.flight_number: str = _str(general.get("flight_number"))
        self.callsign: str = _str(atc.get("callsign")) or f"{self.airline}{self.flight_number}"
        self.flight_rules: str = _str(general.get("flight_rules"))
        self.cruise_altitude_ft: int | None = _int(general.get("initial_altitude"))
        self.cruise_mach: float | None = _float(general.get("cruise_mach"))
        self.route: str = _str(general.get("route"))
        self.sid: str = _str(general.get("sid_ident"))
        self.star: str = _str(general.get("star_ident"))
        self.atc_flight_plan: str = _str(atc.get("flightplan_text"))
        self.remarks: dict[str, str] = {
            "raw": _str(atc.get("initial_rmk")),
            "nav": _str(atc.get("nav_rmk")),
            "selcal": _str(atc.get("selcal")),
        }

        # Aeronave
        self.aircraft: dict[str, Any] = {
            "icao": _str(aircraft.get("icaocode") or general.get("icao_aircraft")),
            "name": _str(aircraft.get("name")),
            "registration": _str(aircraft.get("reg")),
            "selcal": _str(aircraft.get("selcal")),
            "max_passengers": _int(aircraft.get("maxpax")),
        }

        # Aeropuertos (tupla para acceso posicional o desempaquetado si se desea)
        self.origin: AirportPoint = self._parse_airport(origin)
        self.destination: AirportPoint = self._parse_airport(destination)
        self.alternate: AirportPoint = self._parse_airport(alternate)
        self.airports: tuple[AirportPoint, AirportPoint, AirportPoint] = (
            self.origin,
            self.destination,
            self.alternate,
        )

        # Combustible, pesos y tiempos
        self.fuel: FuelSummary = FuelSummary(
            unit=self.units,
            taxi_kg=_float(fuel.get("taxi")),
            enroute_burn_kg=_float(fuel.get("enroute_burn")),
            contingency_kg=_float(fuel.get("contingency")),
            reserve_kg=_float(fuel.get("reserve")),
            alternate_kg=_float(fuel.get("alternate_burn")),
            extra_kg=_float(fuel.get("extra")),
            min_takeoff_kg=_float(fuel.get("min_takeoff")),
            plan_takeoff_kg=_float(fuel.get("plan_takeoff")),
            plan_ramp_kg=_float(fuel.get("plan_ramp")),
            plan_landing_kg=_float(fuel.get("plan_landing")),
        )
        self.weights: WeightSummary = WeightSummary(
            unit=self.units,
            passengers=_int(weights.get("pax_count")),
            baggage_kg=_float(weights.get("bag_count")),
            payload_kg=_float(weights.get("payload")),
            est_dry_operating_kg=_float(weights.get("oew")),
            est_zero_fuel_kg=_float(weights.get("est_zfw")),
            max_zero_fuel_kg=_float(weights.get("max_zfw")),
            est_takeoff_kg=_float(weights.get("est_tow")),
            max_takeoff_kg=_float(weights.get("max_tow")),
            est_landing_kg=_float(weights.get("est_ldw")),
            max_landing_kg=_float(weights.get("max_ldw")),
        )
        self.times: TimesSummary = TimesSummary(
            est_out_utc=_str(times.get("est_out")),
            est_off_utc=_str(times.get("est_off")),
            est_on_utc=_str(times.get("est_on")),
            est_in_utc=_str(times.get("est_in")),
            est_block_sec=_int(times.get("est_block")),
            est_time_enroute_sec=_int(times.get("est_time_enroute")),
            sched_out_utc=_str(times.get("sched_out")),
            sched_in_utc=_str(times.get("sched_in")),
        )

        # Navlog e índices rápidos por identificador
        self.navlog: list[Waypoint] = [self._parse_waypoint(item) for item in navlog_raw]
        self.waypoints_by_ident: dict[str, list[Waypoint]] = {}
        for wp in self.navlog:
            if wp.ident:
                self.waypoints_by_ident.setdefault(wp.ident, []).append(wp)

        # Meteo adicional y enlaces
        self.weather: dict[str, Any] = {
            "metar_raw": _str(weather.get("metar")),
            "taf_raw": _str(weather.get("taf")),
            "avg_wind_dir": _int(general.get("avg_wind_dir")),
            "avg_wind_spd": _int(general.get("avg_wind_spd")),
            "avg_temp_c": _int(general.get("avg_temp_c")),
        }
        self.links: dict[str, str] = {
            k: _str(v) for k, v in _dict(self.data.get("links")).items() if _str(v)
        }

    @staticmethod
    def _parse_airport(raw: dict[str, Any]) -> AirportPoint:
        return AirportPoint(
            icao=_str(raw.get("icao_code")),
            iata=_str(raw.get("iata_code")),
            name=_str(raw.get("name")),
            runway=_str(raw.get("plan_rwy")),
            elevation_ft=_int(raw.get("elevation")),
            latitude=_float(raw.get("pos_lat")),
            longitude=_float(raw.get("pos_long")),
            metar=_str(raw.get("metar")),
            taf=_str(raw.get("taf")),
            atis=_str(raw.get("atis")),
            plan_rwy=_str(raw.get("plan_rwy")),
            trans_alt=_int(raw.get("trans_alt")),
            trans_level=_int(raw.get("trans_level")),
        )

    @staticmethod
    def _parse_waypoint(raw: dict[str, Any]) -> Waypoint:
        fix = _dict(raw)
        is_sid_star = _str(fix.get("is_sid_star")).lower() in ("1", "true", "yes")
        return Waypoint(
            ident=_str(fix.get("ident")),
            name=_str(fix.get("name")),
            type=_str(fix.get("type")),
            via_airway=_str(fix.get("via_airway")),
            altitude_ft=_int(fix.get("altitude_feet")),
            track_true=_float(fix.get("true_course")),
            track_mag=_float(fix.get("mag_course")),
            groundspeed_kts=_int(fix.get("groundspeed")),
            distance_nm=_float(fix.get("distance")),
            distance_remaining_nm=_float(fix.get("dist_remain")),
            ete_sec=_int(fix.get("time_leg")),
            time_total_sec=_int(fix.get("time_total")),
            fuel_planned_kg=_float(fix.get("fuel_plan_onboard")),
            fuel_remaining_kg=_float(fix.get("req_fuel_onboard")),
            wind_dir=_int(fix.get("wind_dir")),
            wind_spd=_int(fix.get("wind_spd")),
            oat_c=_int(fix.get("oat")),
            latitude=_float(fix.get("pos_lat")),
            longitude=_float(fix.get("pos_long")),
            is_sid_star=is_sid_star,
        )

    def next_waypoint(self, lat: float | None, lon: float | None) -> Waypoint | None:
        """Devuelve el waypoint del navlog más cercano por distancia euclídea simple."""
        if lat is None or lon is None:
            return None
        candidates: list[tuple[float, float, Waypoint]] = [
            (wp.latitude, wp.longitude, wp)
            for wp in self.navlog
            if wp.latitude is not None and wp.longitude is not None
        ]
        if not candidates:
            return None
        _, _, nearest = min(
            candidates,
            key=lambda item: (item[0] - lat) ** 2 + (item[1] - lon) ** 2,
        )
        return nearest



    def to_summary(self, phase: str = "") -> dict[str, Any]:
        """Resumen compacto útil para logs o prompts del ATC."""
        is_arrival = phase.lower() in ("descent", "approach", "landing", "arrival")
        current_airport = self.destination if is_arrival else self.origin
        departure_runway = self.origin.plan_rwy or self.origin.runway or None
        return {
            "callsign": self.callsign,
            "aircraft": self.aircraft["icao"],
            "origin": self.origin.icao,
            "destination": self.destination.icao,
            "alternate": self.alternate.icao,
            "cruise_fl": round(self.cruise_altitude_ft / 100) if self.cruise_altitude_ft else None,
            "sid": self.sid,
            "star": self.star,
            "waypoints": len(self.navlog),
            "transition_altitude_ft": current_airport.trans_alt,
            "transition_level": current_airport.trans_level,
            "departure_runway": departure_runway,
        }