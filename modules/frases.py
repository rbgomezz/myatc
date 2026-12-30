from collections import defaultdict

PILOT_PHRASES = {
    "radio_check": {
        "ES": "comprobación de radio en {freq}.",
        "EN": "radio check on {freq}.",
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
    "request_fp": {
        "ES": "{callsign}, solicitamos plan de vuelo desde {dep} hasta {arr}. ",
        "EN": "{callsign}, requesting flight plan from {dep} to {arr}. ",
    },
    "request_ifr_clearance": {
            "ES": "{callsign}, solicitamos autorización IFR",
            "EN": "{callsign}, requesting IFR clearance. ",
        },
    "fp_not_loaded": {
        "ES": "Olvidé el plan de vuelo?.",
        "EN": "Did I forget to file the flight plan?."
    }
}


# Respuestas asociadas a las claves de PILOT_PHRASES.
ATC_RESPONSES = {
    "radio_check": {
        "ES": "Le recibo alto y claro.",
        "EN": "Reading you loud and clear.",
    },
    "request_flight_following": {
        "ES": "{callsign}, recibido, mantenga escucha.",
        "EN": "{callsign}, roger, standby.",
    },
    "request_fp": {
        "ES": "{callsign}, plan de vuelo activado de {dep} hasta {arr}. ",
        "EN": "{callsign}, flight plan filed from {dep} to {arr}. ",
    },
    "request_ifr_clearance": {
        "ES": "{callsign}, autorizado a {arr} según plan, altitud de transición {trans_altitude}, squawk {squawk}.",
        "EN": "{callsign}, cleared to {arr} as filed, initial climb {trans_altitude}, squawk {squawk}.",
    },
    "fp_not_loaded": {
        "ES": "Aeronave, no dispone de ningún plan de vuelo cargado.",
        "EN": "Aircraft, there's no flight plan filed for you."
    }
}


def atc_response(key: str, lang: str = "ES", **data) -> str | None:
    entry = ATC_RESPONSES.get(key)
    if entry is None:
        return None
    template = entry.get(lang.upper(), entry["EN"])
    return template.format_map(defaultdict(lambda: "", data))


def phrase(key: str, lang: str = "ES", **data) -> str:
    print(data)
    entry = PILOT_PHRASES.get(key)
    if entry is None:
        print(f"{key} no registrada")
        return key

    lang_norm = str(lang).upper()
    template = entry.get(lang_norm) or entry.get("EN") or next(iter(entry.values()))
    safe_data = defaultdict(lambda: "", data)
    return template.format_map(safe_data)


def readback(response: str, callsign: str) -> str:
    """Repite la respuesta con el indicativo al final."""
    text = response.strip()
    if callsign:
        if text.lower().startswith(callsign.lower()):
            text = text[len(callsign):].lstrip(" ,.:")
        text = text.rstrip(" .")
        return f"{text}, {callsign}."
    return text
