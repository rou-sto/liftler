"""Messwerte der Lawinenwarndienst-Stationen (avalanche.report).

Achtung: Die IDs der Stationen in der Datei passen am 16.12.2026 nicht mehr zu den IDs in
data/gebiete.json. Gesucht wird deshalb über den genauen Namen, die ID ist nur Zusatz.
"""

import json
import math

from ..werte import GEMESSEN
from ..zeit import aus_utc, iso

NAME = "Messstationen"
URL = "https://static.avalanche.report/eaws_weather_stations/linea.geojson"
QUELLE = "avalanche.report, Lawinenwarndienste (CC BY 4.0)"
MAX_ABSTAND_KM = 3


def abrufe(stamm):
    return [(URL, "stationen.geojson")]


def _abstand_km(lat1, lon1, lat2, lon2):
    dx = (lon2 - lon1) * 111.3 * math.cos(math.radians((lat1 + lat2) / 2))
    dy = (lat2 - lat1) * 111.3
    return math.hypot(dx, dy)


def _cm(m):
    return None if m is None else round(m * 100)


def _messung(station, feature, abgerufen):
    p = feature["properties"]
    lon, lat = feature["geometry"]["coordinates"][:2]
    hinweise = []
    schnee = _cm(p.get("HS"))
    temp = p.get("TA")
    # Falle Kriegerhorn: HS 0 ohne andere Messgrößen heißt Sensor ausgefallen
    if schnee == 0 and temp is None and p.get("HSD_24") is None:
        hinweise.append("Schneehöhe 0 ohne weitere Messwerte, vermutlich Sensorausfall; verworfen")
        schnee = None
    abstand = _abstand_km(station["lat"], station["lon"], lat, lon)
    if abstand > MAX_ABSTAND_KM:
        hinweise.append(f"Station liegt {abstand:.1f} km vom erwarteten Ort, bitte prüfen")
    return {
        "station": station["name"],
        "station_id": feature.get("id"),
        "hoehe_m": station["hoehe_m"],
        "schnee_cm": schnee,
        "veraenderung_24h_cm": _cm(p.get("HSD_24")),
        "veraenderung_72h_cm": _cm(p.get("HSD_72")),
        "temperatur_c": None if temp is None else round(temp - 273.15, 1),
        "wind_kmh": None if p.get("VW") is None else round(p["VW"] * 3.6, 1),
        "boeen_kmh": None if p.get("VW_MAX") is None else round(p["VW_MAX"] * 3.6, 1),
        "gemessen": iso(aus_utc(p["date"])) if p.get("date") else None,
        "art": GEMESSEN,
        "quelle": QUELLE,
        "abgerufen": iso(abgerufen),
        "hinweise": hinweise,
    }


def lesen(texte, stamm, abgerufen):
    daten = json.loads(texte["stationen.geojson"])
    nach_name = {}
    for f in daten["features"]:
        name = f["properties"].get("name")
        if name and f["properties"].get("microRegionID", "").startswith("AT-08"):
            nach_name.setdefault(name, f)
    ergebnis = {}
    for gebiet in stamm["gebiete"]:
        messungen = []
        for station in gebiet["stationen"]:
            feature = nach_name.get(station["name"])
            if feature is None:
                messungen.append({"station": station["name"], "fehlt": True,
                                  "hinweise": ["Station nicht in der Datei gefunden"]})
                continue
            messungen.append(_messung(station, feature, abgerufen))
        ergebnis[gebiet["id"]] = {"messungen": messungen}
    return ergebnis
