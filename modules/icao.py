"""Identificación del aeropuerto y pronunciación ICAO."""
import re
import sqlite3

from modules.airfrequencies import DB, distance_nm

ICAO_WORDS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (
    "Alfa", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf", "Hotel",
    "India", "Juliett", "Kilo", "Lima", "Mike", "November", "Oscar", "Papa",
    "Quebec", "Romeo", "Sierra", "Tango", "Uniform", "Victor", "Whiskey",
    "X-ray", "Yankee", "Zulu",
)))
ICAO_WORDS.update(dict(zip("0123456789", (
    "Zero", "One", "Two", "Tree", "Fower", "Fife", "Six", "Seven", "Eight", "Niner",
))))


def spell_icao(icao: str) -> str:
    return " ".join(ICAO_WORDS[c] for c in icao.upper() if c in ICAO_WORDS)


def atis_airport(lat, lon, frequency: str) -> str | None:
    if not DB.exists() or not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
        return None
    with sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True) as db:
        rows = db.execute(
            "SELECT DISTINCT id, lat, lon FROM airports WHERE role='ATIS' AND freq=? AND lat BETWEEN ? AND ?",
            (frequency, lat - 0.6, lat + 0.6),
        ).fetchall()
    candidates = [(distance_nm(lat, lon, a, b), ident) for ident, a, b in rows
                  if re.fullmatch(r"[A-Z]{4}", ident)]
    if not candidates:
        return None
    distance, ident = min(candidates)
    return ident if distance <= 35 else None
