"""Kurzer Prognose-Satz für den Skitag (englisch, höchstens MAX_ZEICHEN Zeichen).

Regelbasiert aus den stündlichen Open-Meteo-Werten von Liftbeginn bis Sonnenuntergang.
Nichts wird geschätzt: Fehlen Werte, gibt es keinen Satz (None).

Open-Meteo liefert Sonnenscheindauer, Schneefall und Niederschlag als Summe der
vorangehenden Stunde. Der Wert mit Zeitstempel 10:00 beschreibt also 9 bis 10 Uhr.
"""

from datetime import datetime, timedelta

MAX_ZEICHEN = 70

# Einstufung je Stunde (Schwellen sind Startwerte, siehe docs/app.md)
SONNE_AB_S = 45 * 60        # ab 45 Minuten Sonne in der Stunde: sonnig
TEILS_AB_S = 15 * 60        # ab 15 Minuten: teils sonnig
SCHNEE_AB_CM = 0.3          # Schneefall pro Stunde
REGEN_AB_MM = 0.3           # Niederschlag pro Stunde, der nicht als Schnee fällt
BOEEN_AB_KMH = 35           # gleiche Schwelle wie die Warnung in ansicht.py
NACHT_AB_UHR = 17           # Neuschnee "overnight": ab 17 Uhr am Vortag bis Liftbeginn
NACHT_AB_CM = 1

WORT = {"sun": "sunny", "partly": "partly cloudy", "cloud": "cloudy", "snow": "snow", "rain": "rain"}
AEHNLICH = {"sun": "partly", "cloud": "partly", "partly": None}


def einstufen(sonne_s, schnee_cm, regen_mm) -> str | None:
    if sonne_s is None:
        return None
    if (schnee_cm or 0) >= SCHNEE_AB_CM:
        return "snow"
    if (regen_mm or 0) - (schnee_cm or 0) * 0.7 >= REGEN_AB_MM:
        return "rain"
    if sonne_s >= SONNE_AB_S:
        return "sun"
    if sonne_s >= TEILS_AB_S:
        return "partly"
    return "cloud"


def uhr(stunde: int) -> str:
    if stunde == 12:
        return "noon"
    return f"{stunde % 12 or 12} {'am' if stunde < 12 else 'pm'}"


def _abschnitte(stunden: list[tuple[int, str]]) -> list[list]:
    """[(Stunde, Art), ...] -> [[Art, erste Stunde, Anzahl], ...]"""
    teile = []
    for stunde, art in stunden:
        if teile and teile[-1][0] == art:
            teile[-1][2] += 1
        else:
            teile.append([art, stunde, 1])
    return teile


def _glaetten(teile: list[list]) -> list[list]:
    """Einzelne Stunden zwischen zwei Abschnitten dem längeren Nachbarn zuschlagen."""
    teile = [t[:] for t in teile]
    while len(teile) > 2:
        kurz = [i for i, t in enumerate(teile) if t[2] == 1]
        if not kurz:
            break
        i = kurz[0]
        if i == 0:
            ziel = 1
        elif i == len(teile) - 1:
            ziel = i - 1
        else:
            ziel = i - 1 if teile[i - 1][2] >= teile[i + 1][2] else i + 1
        if ziel < i:
            teile[ziel][2] += 1
        else:
            teile[ziel][1] = teile[i][1]
            teile[ziel][2] += 1
        del teile[i]
        # gleiche Nachbarn zusammenlegen
        zusammen = []
        for t in teile:
            if zusammen and zusammen[-1][0] == t[0]:
                zusammen[-1][2] += t[2]
            else:
                zusammen.append(t)
        teile = zusammen
    return teile


def _gross(text: str) -> str:
    return text[:1].upper() + text[1:]


def _kern(teile: list[list], schnee_je_teil: list[float]) -> list[str]:
    """Mögliche Sätze für den Tagesverlauf, vom genauesten zum kürzesten."""
    def wort(i, mit_menge):
        w = WORT[teile[i][0]]
        if mit_menge and teile[i][0] == "snow" and schnee_je_teil[i] >= 1:
            w += f" ({round(schnee_je_teil[i])} cm)"
        return w

    saetze = []
    for menge in (True, False):
        if len(teile) == 1:
            saetze.append(f"{_gross(wort(0, menge))} all day.")
        elif len(teile) == 2:
            saetze.append(f"{_gross(wort(0, menge))} until {uhr(teile[1][1])}, "
                          f"then {wort(1, menge)} till sunset.")
            saetze.append(f"{_gross(wort(0, menge))} until {uhr(teile[1][1])}, then {wort(1, menge)}.")
        elif len(teile) == 3:
            saetze.append(f"{_gross(wort(0, menge))} until {uhr(teile[1][1])}, {wort(1, menge)} "
                          f"until {uhr(teile[2][1])}, then {wort(2, menge)}.")
    arten = {t[0] for t in teile}
    if "snow" in arten:
        saetze.append("Snow showers on and off.")
    elif "rain" in arten:
        saetze.append("Showers on and off.")
    else:
        saetze.append("Mix of sun and cloud.")
    return saetze


def satz(stunden: list[dict], nacht_schnee_cm: float | None, boeen_max_kmh: float | None) -> str | None:
    """stunden: [{"stunde": 9, "sonne_s": …, "schnee_cm": …, "regen_mm": …}, ...] in Reihenfolge."""
    eingestuft = [(s["stunde"], einstufen(s.get("sonne_s"), s.get("schnee_cm"), s.get("regen_mm")))
                  for s in stunden]
    if len(eingestuft) < 2 or any(a is None for _, a in eingestuft):
        return None
    teile = _glaetten(_abschnitte(eingestuft))
    schnee_je_teil = []
    for art, erste, anzahl in teile:
        schnee_je_teil.append(sum(s.get("schnee_cm") or 0 for s in stunden
                                  if erste <= s["stunde"] < erste + anzahl))

    vorne = []
    if nacht_schnee_cm is not None and nacht_schnee_cm >= NACHT_AB_CM:
        vorne.append(f"{round(nacht_schnee_cm)} cm overnight. ")
    vorne.append("")
    hinten = [""]
    if boeen_max_kmh is not None and boeen_max_kmh >= BOEEN_AB_KMH:
        hinten.insert(0, f" Gusts {round(boeen_max_kmh)} km/h.")

    # genauester Satz, der passt: erst wird der Tagesverlauf kürzer, dann fallen die Böen,
    # zuletzt der Neuschnee-Vorsatz weg
    for v in vorne:
        for h in hinten:
            for k in _kern(teile, schnee_je_teil):
                text = v + k + h
                if len(text) <= MAX_ZEICHEN:
                    return text
    return None


def stunden_fuer_tag(stunden: dict, zeiten: list[datetime], datum, beginn: datetime,
                     ende: datetime, nicht_vor: datetime) -> list[dict]:
    """Stunden-Abschnitte [Start, Start + 1 h) von Liftbeginn bis Sonnenuntergang.

    Der erste Abschnitt beginnt zur vollen Stunde vor dem Liftbeginn (8:15 -> 8 Uhr), der
    letzte endet spätestens eine halbe Stunde nach Sonnenuntergang. Schon vergangene Stunden
    (vor `nicht_vor`) fallen weg.
    """
    index = {t: i for i, t in enumerate(zeiten)}
    start = beginn.replace(minute=0, second=0, microsecond=0)
    ergebnis = []
    while start + timedelta(hours=1) <= ende + timedelta(minutes=30):
        i = index.get(start + timedelta(hours=1))
        if start.date() == datum and start + timedelta(hours=1) > nicht_vor and i is not None:
            ergebnis.append({"stunde": start.hour, "sonne_s": stunden["sunshine_duration"][i],
                             "schnee_cm": stunden["snowfall"][i], "regen_mm": stunden["precipitation"][i],
                             "boeen_kmh": stunden["wind_gusts_10m"][i]})
        start += timedelta(hours=1)
    return ergebnis
