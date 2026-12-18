"""Silvretta Montafon: Kurzwerte als JSON der eigenen Website (nicht dokumentiert) und die
Liftinfo-Seite mit jeder Piste und ihrem Schwierigkeitsgrad.

Die Uhrzeit "Stand" läuft auf beiden Seiten mit der Abrufzeit mit und ist keine Meldezeit.
Sie wird ignoriert. Neuschnee und letzter Schneefall sind im JSON nicht enthalten.
"""

import json
import re

from bs4 import BeautifulSoup

from ..werte import farben_zaehlen, pisten_block, schnee_block, zaehler_block

NAME = "Silvretta Montafon"
QUELLE = "Silvretta Montafon"
URL = "https://www.silvretta-montafon.at/api/vue/liveinfo/de/content_area"
LIFTINFO = "https://www.silvretta-montafon.at/de/info-service/lift-info"
GEBIET = "silvretta-montafon"
FARBE = {"is-easy": "blau", "is-medium": "rot", "is-hard": "schwarz"}
# Skirouten tragen ein "R" vor der Nummer (R1, R20, R1e …); Snowpark ist keine Piste
KEINE_PISTE = re.compile(r"^(R\d|snowpark|funpark)", re.IGNORECASE)


def abrufe(stamm):
    return [(URL, "silvretta.json"), (LIFTINFO, "silvretta_liftinfo.html")]


def pisten_nach_farbe(html: str) -> list[tuple[str, bool]]:
    """[(farbe, offen?), ...] aus allen Tabellen mit der Spalte "Piste"."""
    seite = BeautifulSoup(html, "html.parser")
    eintraege = []
    for tabelle in seite.select("table.table--facilities"):
        kopf = tabelle.select_one("thead th")
        if kopf is None or kopf.get_text(strip=True) != "Piste":
            continue
        for zeile in tabelle.select("tbody tr"):
            name = zeile.find("td").get_text(" ", strip=True)
            schwierig = zeile.select_one(".difficulty")
            status = zeile.select_one(".state-with-icon")
            if not name or KEINE_PISTE.match(name) or schwierig is None or status is None:
                continue
            farbe = next((FARBE[k] for k in schwierig.get("class", []) if k in FARBE), None)
            if farbe is None:
                continue
            eintraege.append((farbe, "is-open" in status.get("class", [])))
    if not eintraege:
        raise ValueError("keine Pisten in der Liftinfo gefunden, Seite hat sich verändert")
    return eintraege


def lesen(texte, stamm, abgerufen):
    ergebnis = {}
    km = None
    if "silvretta.json" in texte:
        daten = json.loads(texte["silvretta.json"])
        schnee = daten.get("snowConditions") or {}
        if "mountain" not in schnee:
            raise ValueError("Schneehöhen fehlen, Format hat sich verändert")
        block = schnee_block(berg=schnee.get("mountain"), tal=schnee.get("valley"), neuschnee=None,
                             letzter_schneefall=None, zustand=None, quelle=QUELLE, url=URL,
                             gemeldet=None, abgerufen=abgerufen)
        block["hinweise"].append("Quelle nennt keinen Neuschnee, keinen Schneezustand und keine Meldezeit")
        ergebnis["schnee"] = block
        ergebnis["lifte"] = zaehler_block(offen=daten.get("facilities", {}).get("val"), gesamt=None,
                                          quelle=QUELLE, url=URL, gemeldet=None, abgerufen=abgerufen,
                                          hinweis="Gesamtzahl nicht in der Quelle")
        km = daten.get("slopes", {}).get("val")
        ergebnis["pisten"] = zaehler_block(offen=None, gesamt=None, quelle=QUELLE, url=URL, gemeldet=None,
                                           abgerufen=abgerufen, offen_km=km, gesamt_km=None,
                                           hinweis="nur offene Kilometer in der Quelle")
    if "silvretta_liftinfo.html" in texte:
        hinweis = "ohne Skirouten (R…) und Snowpark"
        if km is not None:
            hinweis += f"; offene Kilometer aus {URL}"
        ergebnis["pisten"] = pisten_block(
            farben_zaehlen(pisten_nach_farbe(texte["silvretta_liftinfo.html"])), quelle=QUELLE,
            url=LIFTINFO, gemeldet=None, abgerufen=abgerufen, offen_km=km, gesamt_km=None,
            hinweis=hinweis)
    return {GEBIET: ergebnis}
