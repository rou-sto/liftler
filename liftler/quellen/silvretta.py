"""Silvretta Montafon: Kurzwerte als JSON der eigenen Website (nicht dokumentiert).

Die Uhrzeit "Stand" läuft mit der Abrufzeit mit und ist keine Meldezeit. Sie wird ignoriert.
Neuschnee und letzter Schneefall sind in diesem JSON nicht enthalten.
"""

import json

from ..werte import schnee_block, zaehler_block

NAME = "Silvretta Montafon"
QUELLE = "Silvretta Montafon"
URL = "https://www.silvretta-montafon.at/api/vue/liveinfo/de/content_area"
GEBIET = "silvretta-montafon"


def abrufe(stamm):
    return [(URL, "silvretta.json")]


def lesen(texte, stamm, abgerufen):
    daten = json.loads(texte["silvretta.json"])
    schnee = daten.get("snowConditions") or {}
    if "mountain" not in schnee:
        raise ValueError("Schneehöhen fehlen, Format hat sich verändert")
    block = schnee_block(berg=schnee.get("mountain"), tal=schnee.get("valley"), neuschnee=None,
                         letzter_schneefall=None, zustand=None, quelle=QUELLE, url=URL,
                         gemeldet=None, abgerufen=abgerufen)
    block["hinweise"].append("Quelle nennt keinen Neuschnee, keinen Schneezustand und keine Meldezeit")
    lifte = daten.get("facilities", {}).get("val")
    km = daten.get("slopes", {}).get("val")
    return {GEBIET: {
        "schnee": block,
        "lifte": zaehler_block(offen=lifte, gesamt=None, quelle=QUELLE, url=URL, gemeldet=None,
                               abgerufen=abgerufen, hinweis="Gesamtzahl nicht in der Quelle"),
        "pisten": zaehler_block(offen=None, gesamt=None, quelle=QUELLE, url=URL, gemeldet=None,
                                abgerufen=abgerufen, offen_km=km, gesamt_km=None,
                                hinweis="nur offene Kilometer in der Quelle"),
    }}
