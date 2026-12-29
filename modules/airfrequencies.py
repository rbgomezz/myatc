"""Índice local de frecuencias a partir de los datos instalados de X-Plane."""
import json
import math
import sqlite3
from pathlib import Path

XPLANE = Path(r"I:\X-Plane 12")
DB = Path(__file__).resolve().parent.parent / "frequencies.sqlite"
APT = XPLANE / "Global Scenery/Global Airports/Earth nav data/apt.dat"
DEFAULT_ATC = XPLANE / "Resources/default scenery/1200 atc data/Earth nav data/atc.dat"
CUSTOM_ATC = XPLANE / "Custom Data/1200 atc data/Earth nav data/atc.dat"
ATC = CUSTOM_ATC if CUSTOM_ATC.exists() else DEFAULT_ATC
ROLES = {"del": "DEL", "gnd": "GND", "twr": "TWR", "tracon": "APP", "ctr": "OCC"}
APT_ROLES = {0: "ATIS", 1: "UNICOM", 2: "DEL", 3: "GND", 4: "TWR", 5: "APP", 6: "DEP"}



def legacy_channel(value):
    # FREQ y registros antiguos usan centésimas truncadas para canales de 25 kHz.
    khz = int(value) * 10
    if khz % 25 == 20:
        khz += 5
    return f"{khz / 1000:.3f}"

def build():
    db = sqlite3.connect(DB)
    db.executescript("""
        DROP TABLE IF EXISTS airports; DROP TABLE IF EXISTS sectors;
        CREATE TABLE airports(id TEXT, name TEXT, lat REAL, lon REAL, freq TEXT, role TEXT);
        CREATE INDEX airport_lat ON airports(lat);
        CREATE TABLE sectors(name TEXT, role TEXT, freq TEXT, low REAL, high REAL,
                             minlat REAL, maxlat REAL, points TEXT);
        CREATE INDEX sector_lat ON sectors(minlat, maxlat);
    """)
    airport_rows = []
    airport = {}

    def flush_airport():
        if "lat" not in airport or "lon" not in airport:
            return
        freqs = airport.get("new") or airport.get("old", [])
        for freq, role in freqs:
            airport_rows.append((airport["id"], airport["name"], airport["lat"], airport["lon"], freq, role))

    with APT.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.strip().split(maxsplit=4)
            if not parts:
                continue
            code = parts[0]
            if code in ("1", "16", "17") and len(parts) == 5:
                flush_airport()
                airport = {"id": parts[4].split(maxsplit=1)[0], "name": parts[4].split(maxsplit=1)[-1],
                           "new": [], "old": []}
            elif code == "1302" and len(parts) >= 3:
                try:
                    if parts[1] == "datum_lat":
                        airport["lat"] = float(parts[2])
                    elif parts[1] == "datum_lon":
                        airport["lon"] = float(parts[2])
                except ValueError:
                    pass
            elif airport and code.isdigit() and len(parts) >= 2:
                n = int(code)
                if 1050 <= n <= 1056:
                    airport["new"].append((f"{int(parts[1])/1000:.3f}", APT_ROLES[n-1050]))
                elif 50 <= n <= 56:
                    airport["old"].append((legacy_channel(parts[1]), APT_ROLES[n-50]))
        flush_airport()
    sectors = []
    controller = {}
    polygon = None
    with ATC.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.strip().split()
            if not parts:
                continue
            code, args = parts[0], parts[1:]
            if code == "CONTROLLER":
                controller = {"freq": [], "polys": []}
            elif code in ("NAME", "ROLE", "ICAO", "FACILITY_ID") and args:
                controller[code] = " ".join(args)
            elif code in ("FREQ", "CHAN") and args:
                controller["freq"].append(legacy_channel(args[0]) if code == "FREQ" else f"{int(args[0])/1000:.3f}")
            elif code == "AIRSPACE_POLYGON_BEGIN" and len(args) >= 2:
                polygon = [float(args[0]), float(args[1]), []]
            elif code == "POINT" and polygon is not None and len(args) >= 2:
                polygon[2].append((float(args[0]), float(args[1])))
            elif code == "AIRSPACE_POLYGON_END" and polygon is not None:
                controller["polys"].append(polygon)
                polygon = None
            elif code == "CONTROLLER_END":
                role = ROLES.get(controller.get("ROLE"))
                if role in ("OCC", "APP"):
                    for low, high, points in controller.get("polys", []):
                        if len(points) < 3:
                            continue
                        for freq in controller["freq"]:
                            sectors.append((controller.get("NAME", ""), role, freq, low, high,
                                            min(p[0] for p in points), max(p[0] for p in points),
                                            json.dumps(points)))
                elif role in ("TWR", "GND", "DEL"):
                    ident = controller.get("ICAO") or controller.get("FACILITY_ID")
                    if ident:
                        # El controlador definido prevalece sobre el de apt.dat.
                        airport_rows = [r for r in airport_rows if not (r[0] == ident and r[5] == role)]
                        location = next((r for r in airport_rows if r[0] == ident), None)
                        if location:
                            airport_rows.extend((ident, location[1], location[2], location[3], freq, role)
                                                for freq in controller["freq"])
    db.executemany("INSERT INTO airports VALUES (?,?,?,?,?,?)", airport_rows)
    db.executemany("INSERT INTO sectors VALUES (?,?,?,?,?,?,?,?)", sectors)
    db.commit()
    print(f"Índice creado: {len(airport_rows)} frecuencias de aeropuerto, {len(sectors)} sector/frecuencia")
    db.close()


def distance_nm(lat1, lon1, lat2, lon2):
    a, b = math.radians(lat1), math.radians(lat2)
    dlat, dlon = b-a, math.radians(lon2-lon1)
    h = math.sin(dlat/2)**2 + math.cos(a)*math.cos(b)*math.sin(dlon/2)**2
    return 3440.065 * 2 * math.asin(min(1, math.sqrt(h)))


def inside(lat, lon, points):
    # Mantiene continuo el polígono al cruzar el antimeridiano.
    if not points:
        return False
    pts = [points[0]]
    for y, x in points[1:]:
        previous = pts[-1][1]
        pts.append((y, previous + (x - previous + 180) % 360 - 180))
    x0 = pts[0][1]
    test_lon = x0 + (lon - x0 + 180) % 360 - 180
    hit = False
    for (y1, x1), (y2, x2) in zip(pts, pts[1:] + pts[:1]):
        if (y1 > lat) != (y2 > lat) and test_lon < (x2-x1)*(lat-y1)/(y2-y1)+x1:
            hit = not hit
    return hit


def nearby(lat, lon, altitude_m, agl_m=None):
    if not DB.exists() or lat is None or lon is None:
        return []
    feet = max(0, (agl_m or 0) * 3.28084)
    horizon = 1.23 * (math.sqrt(feet) + 10)
    db = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    rows = []
    try:
        # Radios máximos aproximados por servicio, en millas náuticas.
        limits = {"ATIS": 60, "UNICOM": 15, "DEL": 5, "GND": 5, "TWR": 25, "APP": 60, "DEP": 60}
        for ident, name, alat, alon, freq, role in db.execute(
                "SELECT * FROM airports WHERE lat BETWEEN ? AND ?", (lat-1.1, lat+1.1)):
            dist = distance_nm(lat, lon, alat, alon)
            limit = limits.get(role, 15)
            if role in ("GND", "DEL", "UNICOM"):
                limit = min(limit, 5 if feet < 1000 else 0)
            else:
                limit = min(limit, horizon)
            if dist <= limit:
                rows.append((freq, f"{ident} {name} {role}", f"{dist:.1f} NM", role, dist))
        altitude_ft = (altitude_m or 0) * 3.28084
        polygon_cache = {}
        for name, role, freq, low, high, points in db.execute(
                "SELECT name,role,freq,low,high,points FROM sectors WHERE minlat <= ? AND maxlat >= ?",
                (lat, lat)):
            if not low <= altitude_ft <= high:
                continue
            if points not in polygon_cache:
                polygon_cache[points] = inside(lat, lon, json.loads(points))
            if polygon_cache[points]:
                rows.append((freq, name, "Sector", role, 10000))
    finally:
        db.close()
    return [r[:4] for r in sorted(set(rows), key=lambda r: (r[4], r[1], r[0]))]


if __name__ == "__main__":
    build()
