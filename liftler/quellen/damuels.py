"""Lifte und Pisten Damüls-Mellau (JSON der eigenen Website, nicht dokumentiert).

Schneehöhen aus dieser Quelle werden bewusst ignoriert, sie werden nicht gepflegt.
"""

import json
from datetime import datetime

from ..werte import pisten_block, zaehler_block
from ..zeit import lokal

NAME = "Damüls-Mellau"
QUELLE = "Damüls-Mellau"
URL = ("https://www.damuels-mellau.at/SkigebieteManager/Micado.SkigebieteManager.Plugin.PropertyApi/"
       "ListProperties.api?client=http://ski.damuels-mellau.at&region=damuels-mellau&lang=de")
GEBIET = "damuels-mellau-faschina"
# Zähler je Schwierigkeit im JSON. "piste" (gesamt) enthält zusätzlich die Skirouten ("skiroute").
FARBE = {"easy-piste": "blau", "medium-piste": "rot", "difficult-piste2": "schwarz"}


def abrufe(stamm):
    return [(URL, "damuels.json")]


def lesen(texte, stamm, abgerufen):
    daten = json.loads(texte["damuels.json"])
    werte = {c.get("identifier"): c for c in daten.get("computedProperties", [])}
    if "lift" not in werte or "piste" not in werte:
        raise ValueError("Einträge 'lift' oder 'piste' fehlen, Format hat sich verändert")
    zeit = daten.get("meta", {}).get("lastUpdate")
    gemeldet = lokal(datetime.fromisoformat(zeit)).replace(microsecond=0) if zeit else None
    lift, piste = werte["lift"], werte["piste"]
    fehlend = [k for k in FARBE if k not in werte]
    if fehlend:
        raise ValueError(f"Einträge {fehlend} fehlen, Format hat sich verändert")
    farben = {farbe: {"offen": werte[k].get("countOpen", 0), "gesamt": werte[k]["count"]}
              for k, farbe in FARBE.items()}
    return {GEBIET: {
        "lifte": zaehler_block(offen=lift["countOpen"], gesamt=lift["count"], quelle=QUELLE, url=URL,
                               gemeldet=gemeldet, abgerufen=abgerufen, hinweis="ohne Faschina"),
        "pisten": pisten_block(farben, quelle=QUELLE, url=URL, gemeldet=gemeldet, abgerufen=abgerufen,
                               offen_km=piste.get("lengthOpen"), gesamt_km=piste.get("length"),
                               hinweis="ohne Faschina; Kilometer laut Quelle inklusive Skirouten"),
    }}
