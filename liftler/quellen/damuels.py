"""Lifte und Pisten Damüls-Mellau (JSON der eigenen Website, nicht dokumentiert).

Schneehöhen aus dieser Quelle werden bewusst ignoriert, sie werden nicht gepflegt.
"""

import json
from datetime import datetime

from ..werte import zaehler_block
from ..zeit import lokal

NAME = "Damüls-Mellau"
QUELLE = "Damüls-Mellau"
URL = ("https://www.damuels-mellau.at/SkigebieteManager/Micado.SkigebieteManager.Plugin.PropertyApi/"
       "ListProperties.api?client=http://ski.damuels-mellau.at&region=damuels-mellau&lang=de")
GEBIET = "damuels-mellau-faschina"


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
    return {GEBIET: {
        "lifte": zaehler_block(offen=lift["countOpen"], gesamt=lift["count"], quelle=QUELLE, url=URL,
                               gemeldet=gemeldet, abgerufen=abgerufen, hinweis="ohne Faschina"),
        "pisten": zaehler_block(offen=piste["countOpen"], gesamt=piste["count"], quelle=QUELLE, url=URL,
                                gemeldet=gemeldet, abgerufen=abgerufen,
                                offen_km=piste.get("lengthOpen"), gesamt_km=piste.get("length"),
                                hinweis="ohne Faschina"),
    }}
