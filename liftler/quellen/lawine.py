"""Lawinenstufe Vorarlberg (Lawinenwarndienst, CAAML-JSON)."""

import json

from ..zeit import aus_utc, iso

NAME = "Lawinenwarndienst"
URL = "https://static.at-08.lawinen-warnung.eu/bulletins/latest/AT-08_de_CAAMLv6.json"
QUELLE = "Lawinenwarndienst Vorarlberg"
STUFEN = {"low": 1, "moderate": 2, "considerable": 3, "high": 4, "very_high": 5}


def abrufe(stamm):
    return [(URL, "lawine.json")]


def _bereich(hoehe: dict | None) -> str:
    if not hoehe:
        return "alle Höhen"
    if "upperBound" in hoehe:
        return f"unter {hoehe['upperBound']} m"
    if "lowerBound" in hoehe:
        return f"über {hoehe['lowerBound']} m"
    return "alle Höhen"


def lesen(texte, stamm, abgerufen):
    daten = json.loads(texte["lawine.json"])
    je_region = {}
    for b in daten["bulletins"]:
        for r in b["regions"]:
            je_region[r["regionID"]] = b
    ergebnis = {}
    for gebiet in stamm["gebiete"]:
        stufen: dict[tuple, int] = {}
        gueltig = None
        for region in gebiet["lawinenregionen"]:
            b = je_region.get(region)
            if b is None:
                continue
            gueltig = b["validTime"]
            for d in b.get("dangerRatings", []):
                stufe = STUFEN.get(d.get("mainValue"))
                if stufe is None:
                    continue
                schluessel = (_bereich(d.get("elevation")), d.get("validTimePeriod", "all_day"))
                # mehrere Regionen je Gebiet: die höhere Stufe zählt
                stufen[schluessel] = max(stufe, stufen.get(schluessel, 0))
        if not stufen:
            continue
        # "alle Höhen" aus einer Region und Höhenbänder aus einer anderen: in die Bänder einrechnen
        baender = [k for k in stufen if k[0] != "alle Höhen"]
        for k in [k for k in stufen if k[0] == "alle Höhen"]:
            if baender:
                for b in baender:
                    if b[1] == k[1]:
                        stufen[b] = max(stufen[b], stufen[k])
                del stufen[k]
        ergebnis[gebiet["id"]] = {"lawine": {
            "stufen": [{"stufe": s, "bereich": b, **({"tageszeit": t} if t != "all_day" else {})}
                       for (b, t), s in sorted(stufen.items())],
            "gueltig_von": iso(aus_utc(gueltig["startTime"])) if gueltig else None,
            "gueltig_bis": iso(aus_utc(gueltig["endTime"])) if gueltig else None,
            "quelle": QUELLE,
            "abgerufen": iso(abgerufen),
            "veraltet": False,
        }}
    return ergebnis
