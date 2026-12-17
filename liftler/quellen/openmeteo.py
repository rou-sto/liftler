"""Wetter von Open-Meteo, Modell GeoSphere Austria (seamless). Alle Gebiete in einer Anfrage."""

import json
from collections import Counter
from datetime import datetime, timedelta

from ..werte import PROGNOSE
from ..zeit import WIEN, iso

NAME = "Open-Meteo"
QUELLE = "Open-Meteo, GeoSphere Austria (CC BY 4.0)"
GROESSEN = ["temperature_2m", "weather_code", "snowfall", "precipitation", "cloud_cover",
            "sunshine_duration", "wind_speed_10m", "wind_gusts_10m"]
SKITAG_STUNDEN = range(9, 17)  # 9:00 bis 16:00, 8 Werte
TAGE_VORAUS = 2                 # heute, morgen und übermorgen


def _url(stamm) -> str:
    g = stamm["gebiete"]
    lat = ",".join(str(x["wetterpunkt"]["lat"]) for x in g)
    lon = ",".join(str(x["wetterpunkt"]["lon"]) for x in g)
    hoehe = ",".join(str(x["wetterpunkt"]["hoehe_m"]) for x in g)
    return ("https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}&elevation={hoehe}"
            f"&hourly={','.join(GROESSEN)}&models=geosphere_seamless"
            f"&timezone=Europe/Vienna&forecast_days={TAGE_VORAUS + 1}")


def abrufe(stamm):
    return [(_url(stamm), "openmeteo.json")]


def _haeufigster(codes):
    """Häufigster Wettercode; bei Gleichstand der 'schlechtere' (höhere)."""
    if not codes:
        return None
    zaehl = Counter(codes)
    return max(zaehl, key=lambda c: (zaehl[c], c))


def symbol(sonne_h, schnee_cm, regen_mm) -> str | None:
    """Einfaches Wettersymbol für den Skitag.

    Bewusst aus den Sonnenstunden und nicht aus dem Wettercode: Bei Hochnebel im Tal meldet
    der Code "bedeckt", während es am Berg darüber sonnig ist.
    """
    if sonne_h is None:
        return None
    if (schnee_cm or 0) >= 1:
        return "Schneefall"
    if (regen_mm or 0) - (schnee_cm or 0) * 0.7 >= 1:
        return "Regen"
    if sonne_h >= 5:
        return "sonnig"
    if sonne_h >= 2:
        return "teils sonnig"
    return "bewölkt"


def tag_auswerten(stunden: dict, datum, abgerufen: datetime) -> dict:
    zeiten = [datetime.fromisoformat(t).replace(tzinfo=WIEN) for t in stunden["time"]]

    def werte(groesse, auswahl):
        return [stunden[groesse][i] for i in auswahl if stunden[groesse][i] is not None]

    tag = [i for i, t in enumerate(zeiten) if t.date() == datum and t.hour in SKITAG_STUNDEN]
    # Schneefall von jetzt bis zum Skitag 9 Uhr: Neuschnee, der am Morgen liegt
    start = datetime.combine(datum, datetime.min.time(), WIEN).replace(hour=9)
    davor = [i for i, t in enumerate(zeiten) if abgerufen <= t < start]

    temp = werte("temperature_2m", tag)
    codes = [int(c) for c in werte("weather_code", tag)]
    sonne = werte("sunshine_duration", tag)
    schnee_tag = werte("snowfall", tag)
    regen_tag = werte("precipitation", tag)
    boeen = werte("wind_gusts_10m", tag)
    wind = werte("wind_speed_10m", tag)
    schnee_davor = werte("snowfall", davor)

    sonne_h = sum(sonne) / 3600 if sonne else None
    schnee_cm = sum(schnee_tag) if schnee_tag else None
    regen_mm = sum(regen_tag) if regen_tag else None

    def r(x, n=1):
        return None if x is None else round(x, n)

    return {
        "datum": datum.isoformat(),
        "stunden": "09-16",
        "stunden_mit_daten": len(temp),
        "temp_min_c": r(min(temp)) if temp else None,
        "temp_max_c": r(max(temp)) if temp else None,
        "sonne_h": r(sonne_h),
        "schneefall_tag_cm": r(schnee_cm),
        "niederschlag_tag_mm": r(regen_mm),
        "neuschnee_bis_9uhr_cm": r(sum(schnee_davor)) if schnee_davor else 0.0,
        "wind_max_kmh": r(max(wind)) if wind else None,
        "boeen_max_kmh": r(max(boeen)) if boeen else None,
        "symbol": symbol(sonne_h, schnee_cm, regen_mm),
        "wetter_code": _haeufigster(codes),
        "wetter_codes": codes,
        "art": PROGNOSE,
        "quelle": QUELLE,
        "abgerufen": iso(abgerufen),
        "veraltet": False,
    }


def lesen(texte, stamm, abgerufen):
    daten = json.loads(texte["openmeteo.json"])
    if isinstance(daten, dict):
        if daten.get("error"):
            raise ValueError(f"Open-Meteo meldet Fehler: {daten.get('reason')}")
        daten = [daten]
    gebiete = stamm["gebiete"]
    if len(daten) != len(gebiete):
        raise ValueError(f"{len(daten)} Orte erhalten, {len(gebiete)} erwartet")
    heute = abgerufen.date()
    tage = [heute + timedelta(days=n) for n in range(0, TAGE_VORAUS + 1)]
    ergebnis = {}
    for gebiet, ort in zip(gebiete, daten):
        stunden = ort["hourly"]
        fehlend = [g for g in GROESSEN if g not in stunden]
        if fehlend:
            raise ValueError(f"Größen fehlen: {fehlend}")
        ergebnis[gebiet["id"]] = {"wetter": [tag_auswerten(stunden, d, abgerufen) for d in tage]}
    return ergebnis
