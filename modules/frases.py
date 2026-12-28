from collections import defaultdict

PILOT_PHRASES = {
    "radio_check": {
        "ES": "{callsign}, comprobación de radio en {freq}, le recibo.",
        "EN": "{callsign}, radio check on {freq}, reading you.",
    },
    "request_flight_following": {
        "ES": "{callsign}, solicito seguimiento de vuelo a {dest} a {alt}.",
        "EN": "{callsign}, request flight following to {dest} at {alt}.",
    },
}


def phrase(key: str, lang: str = "ES", **data) -> str:
    entry = PILOT_PHRASES.get(key)
    if entry is None:
        print(f"{key} no registrada")
        return key

    lang_norm = str(lang).upper()
    template = entry.get(lang_norm) or entry.get("ES") or next(iter(entry.values()))
    safe_data = defaultdict(lambda: "", data)
    return template.format_map(safe_data)