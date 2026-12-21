"""Wetter von Open-Meteo, Modell GeoSphere Austria (seamless). Alle Gebiete in einer Anfrage."""

import json
from collections import Counter
from datetime import datetime, timedelta

from .. import prognose
from ..werte import PROGNOSE
from ..zeit import WIEN, iso

NAME = "Open-Meteo"
QUELLE = "Open-Meteo, GeoSphere Austria (CC BY 4.0)"
GROESSEN = ["temperature_2m", "weather_code", "snowfall", "precipitation", "cloud_cover",
            "sunshine_duration", "wind_speed_10m", "wind_gusts_10m"]
SKITAG_STUNDEN = range(9, 17)  # 9:00 bis 16:00, 8 Werte
TAGE_VORAUS = 3                 # heute plus 3 Tage; die Seite zeigt davon höchstens 3 ab heute
TAGESWERTE = ["sunrise", "sunset"]
LIFTBEGINN_STANDARD = "08:30"   # wenn data/gebiete.json keinen offiziellen Liftbeginn nennt


def _url(stamm) -> str:
    g = stamm["gebiete"]
    lat = ",".join(str(x["wetterpunkt"]["lat"]) for x in g)
    lon = ",".join(str(x["wetterpunkt"]["lon"]) for x in g)
    hoehe = ",".join(str(x["wetterpunkt"]["hoehe_m"]) for x in g)
    return ("https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}&elevation={hoehe}"
            f"&hourly={','.join(GROESSEN)}&daily={','.join(TAGESWERTE)}&models=geosphere_seamless"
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


def _liftbeginn(gebiet: dict | None) -> tuple[str, bool]:
    """('08:15', True) wenn offiziell eingetragen, sonst (Standard, False)."""
    zeit = ((gebiet or {}).get("saison") or {}).get("liftbeginn")
    return (zeit, True) if zeit else (LIFTBEGINN_STANDARD, False)


def prognose_auswerten(stunden: dict, zeiten: list[datetime], taeglich: dict | None, datum,
                       abgerufen: datetime, gebiet: dict | None) -> dict:
    """Prognose-Satz mit Zeitraum. Ohne Sonnenuntergang kein Satz."""
    liftbeginn, offiziell = _liftbeginn(gebiet)
    h, m = (int(x) for x in liftbeginn.split(":"))
    beginn = datetime.combine(datum, datetime.min.time(), WIEN).replace(hour=h, minute=m)
    untergang = None
    if taeglich and "sunset" in taeglich:
        for tag, wert in zip(taeglich.get("time", []), taeglich["sunset"]):
            if tag == datum.isoformat() and wert:
                untergang = datetime.fromisoformat(wert).replace(tzinfo=WIEN)
    ergebnis = {"prognose_text": None, "prognose_von": None, "prognose_bis": None,
                "sonnenuntergang": iso(untergang), "liftbeginn": liftbeginn,
                "liftbeginn_offiziell": offiziell, "verlauf": []}
    if untergang is None:
        return ergebnis
    abschnitte = prognose.stunden_fuer_tag(stunden, zeiten, datum, beginn, untergang, abgerufen)
    if not abschnitte:
        return ergebnis
    erste = beginn.replace(hour=abschnitte[0]["stunde"], minute=0)
    nacht_start = max(abgerufen, datetime.combine(datum - timedelta(days=1), datetime.min.time(), WIEN)
                      .replace(hour=prognose.NACHT_AB_UHR))
    nacht = [stunden["snowfall"][i] for i, t in enumerate(zeiten)
             if nacht_start < t <= erste and stunden["snowfall"][i] is not None]
    boeen = [a["boeen_kmh"] for a in abschnitte if a["boeen_kmh"] is not None]
    ergebnis.update({
        "prognose_text": prognose.satz(abschnitte, sum(nacht) if nacht else None,
                                       max(boeen) if boeen else None),
        "prognose_von": iso(erste),
        "prognose_bis": iso(erste + timedelta(hours=len(abschnitte))),
        "verlauf": [{"stunde": a["stunde"], "art": prognose.einstufen(a["sonne_s"], a["schnee_cm"],
                                                                      a["regen_mm"])} for a in abschnitte],
    })
    return ergebnis


def tag_auswerten(stunden: dict, datum, abgerufen: datetime, taeglich: dict | None = None,
                  gebiet: dict | None = None) -> dict:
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
        **prognose_auswerten(stunden, zeiten, taeglich, datum, abgerufen, gebiet),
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
        taeglich = ort.get("daily")
        # nur Tage, für die die Antwort Stunden enthält (ältere Antworten haben 3 statt 4 Tage)
        vorhanden = {t[:10] for t in stunden.get("time") or []}
        ergebnis[gebiet["id"]] = {"wetter": [tag_auswerten(stunden, d, abgerufen, taeglich, gebiet)
                                             for d in tage if d.isoformat() in vorhanden]}
    return ergebnis
