"""Lifte und Pisten Ski Arlberg (vollständige Listen der Partnerseiten)."""

import re

from bs4 import BeautifulSoup

from ..werte import farben_zaehlen, meldezeit_pruefen, pisten_block, zaehler_block
from ..zeit import deutsches_datum

NAME = "Ski Arlberg Lifte und Pisten"
QUELLE = "Ski Arlberg"
LIFTE = ("https://www.skiarlberg.at/en/_affiliates-en/affiliate-cable-cars-lifts-skiarlberg-warth-schroecken",
         "arlberg_lifte.html")
PISTEN = ("https://www.skiarlberg.at/en/_affiliates-en/affiliate-ski-runs-skiarlberg-lechzuers",
          "arlberg_pisten.html")
REGIONEN = {"Warth-Schröcken": "warth-schroecken", "Lech – Oberlech – Zürs": "lech-zuers"}
# Schwierigkeit laut Klasse live-info-table__difficulty--…; "route" (Skiroute) zählt nicht
FARBE = {"easy": "blau", "medium": "rot", "hard": "schwarz"}


def abrufe(stamm):
    return [LIFTE, PISTEN]


def zaehlen(html: str):
    """Liefert ({Region: (offen, gesamt)}, Zeitangabe der Seite)."""
    seite = BeautifulSoup(html, "html.parser")
    zeit = _zeit(seite)
    je_region = {}
    for tabelle in seite.select("table"):
        ueberschrift = tabelle.find_previous(["h1", "h2", "h3", "h4"])
        if ueberschrift is None:
            continue
        status = [td.get_text(strip=True).lower()
                  for td in tabelle.select('td[headers="liveInfoTable-state"]')]
        if status:
            je_region[ueberschrift.get_text(strip=True)] = (status.count("open"), len(status))
    return je_region, zeit


def _zeit(seite):
    m = re.search(r"Status quo from (\d{2}\.\d{2}\.\d{4} \d{2}:\d{2})", seite.get_text(" "))
    return deutsches_datum(m.group(1)) if m else None


def pisten_nach_farbe(html: str):
    """Liefert ({Region: [(farbe, offen?), ...]}, Zeitangabe der Seite). Skirouten fallen weg."""
    seite = BeautifulSoup(html, "html.parser")
    je_region = {}
    for tabelle in seite.select("table"):
        ueberschrift = tabelle.find_previous(["h1", "h2", "h3", "h4"])
        if ueberschrift is None:
            continue
        eintraege = []
        for zeile in tabelle.select("tbody tr"):
            status = zeile.select_one('td[headers="liveInfoTable-state"]')
            art = zeile.select_one('td[headers="liveInfoTable-type"]')
            schwierig = zeile.select_one(".live-info-table__difficulty")
            if status is None or schwierig is None:
                continue
            if art is not None and art.get_text(strip=True).lower() != "slope":
                continue  # Skirouten
            stufe = next((k.rsplit("--", 1)[1] for k in schwierig.get("class", [])
                          if k.startswith("live-info-table__difficulty--")), None)
            if stufe not in FARBE:
                continue
            eintraege.append((FARBE[stufe], status.get_text(strip=True).lower() == "open"))
        if eintraege:
            je_region[ueberschrift.get_text(strip=True)] = eintraege
    return je_region, _zeit(seite)


def lesen(texte, stamm, abgerufen):
    ergebnis: dict[str, dict] = {}
    for block, (url, datei) in (("lifte", LIFTE), ("pisten", PISTEN)):
        if datei not in texte:
            continue
        je_region, zeit = (zaehlen if block == "lifte" else pisten_nach_farbe)(texte[datei])
        gemeldet, hinweis = meldezeit_pruefen(zeit, abgerufen)
        gefunden = False
        for region, gebiet_id in REGIONEN.items():
            if region not in je_region:
                continue
            gefunden = True
            if block == "lifte":
                offen, gesamt = je_region[region]
                wert = zaehler_block(offen=offen, gesamt=gesamt, quelle=QUELLE, url=url,
                                     gemeldet=gemeldet, abgerufen=abgerufen, hinweis=hinweis)
            else:
                wert = pisten_block(farben_zaehlen(je_region[region]), quelle=QUELLE, url=url,
                                    gemeldet=gemeldet, abgerufen=abgerufen, hinweis=hinweis)
            ergebnis.setdefault(gebiet_id, {})[block] = wert
        if not gefunden:
            raise ValueError(f"keine Tabelle für Warth oder Lech auf {url}, Seite hat sich verändert")
    return ergebnis
