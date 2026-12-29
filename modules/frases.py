from collections import defaultdict

PILOT_PHRASES = {
    "radio_check": {
        "ES": "{callsign}, comprobación de radio en {freq}.",
        "EN": "{callsign}, radio check on {freq}.",
    },
    "request_flight_following": {
        "ES": "{callsign}, solicito seguimiento de vuelo a {dest} a {alt}.",
        "EN": "{callsign}, request flight following to {dest} at {alt}.",
    },
    "read_atis": {
        "ES": "ATIS {icao}. Viento {direction} a {wind}. Visibilidad {visibility}. "
              "Temperatura {temperature}. Estado de pista {runway}.",
        "EN": "ATIS {icao}. Wind {direction} at {wind}. Visibility {visibility}. "
              "Temperature {temperature}. Runway condition {runway}.",
    },
}


# Respuestas asociadas a las claves de PILOT_PHRASES.
ATC_RESPONSES = {
    "radio_check": {
        "ES": "{callsign}, le recibo cinco de cinco.",
        "EN": "{callsign}, reading you five by five.",
    },
    "request_flight_following": {
        "ES": "{callsign}, recibido, mantenga escucha.",
        "EN": "{callsign}, roger, standby.",
    },
}


def atc_response(key: str, lang: str = "ES", **data) -> str | None:
    entry = ATC_RESPONSES.get(key)
    if entry is None:
        return None
    template = entry.get(lang.upper(), entry["EN"])
    return template.format_map(defaultdict(lambda: "", data))


def phrase(key: str, lang: str = "ES", **data) -> str:
    entry = PILOT_PHRASES.get(key)
    if entry is None:
        print(f"{key} no registrada")
        return key

    lang_norm = str(lang).upper()
    template = entry.get(lang_norm) or entry.get("EN") or next(iter(entry.values()))
    safe_data = defaultdict(lambda: "", data)
    return template.format_map(safe_data)
