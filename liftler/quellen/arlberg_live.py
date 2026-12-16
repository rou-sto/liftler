"""Lifte und Pisten Ski Arlberg (vollständige Listen der Partnerseiten)."""

import re

from bs4 import BeautifulSoup

from ..werte import meldezeit_pruefen, zaehler_block
from ..zeit import deutsches_datum

NAME = "Ski Arlberg Lifte und Pisten"
QUELLE = "Ski Arlberg"
LIFTE = ("https://www.skiarlberg.at/en/_affiliates-en/affiliate-cable-cars-lifts-skiarlberg-warth-schroecken",
         "arlberg_lifte.html")
PISTEN = ("https://www.skiarlberg.at/en/_affiliates-en/affiliate-ski-runs-skiarlberg-lechzuers",
          "arlberg_pisten.html")
REGIONEN = {"Warth-Schröcken": "warth-schroecken", "Lech – Oberlech – Zürs": "lech-zuers"}


def abrufe(stamm):
    return [LIFTE, PISTEN]


def zaehlen(html: str):
    """Liefert ({Region: (offen, gesamt)}, Zeitangabe der Seite)."""
    seite = BeautifulSoup(html, "html.parser")
    m = re.search(r"Status quo from (\d{2}\.\d{2}\.\d{4} \d{2}:\d{2})", seite.get_text(" "))
    zeit = deutsches_datum(m.group(1)) if m else None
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


def lesen(texte, stamm, abgerufen):
    ergebnis: dict[str, dict] = {}
    for block, (url, datei) in (("lifte", LIFTE), ("pisten", PISTEN)):
        if datei not in texte:
            continue
        je_region, zeit = zaehlen(texte[datei])
        gemeldet, hinweis = meldezeit_pruefen(zeit, abgerufen)
        gefunden = False
        for region, gebiet_id in REGIONEN.items():
            if region not in je_region:
                continue
            gefunden = True
            offen, gesamt = je_region[region]
            ergebnis.setdefault(gebiet_id, {})[block] = zaehler_block(
                offen=offen, gesamt=gesamt, quelle=QUELLE, url=url,
                gemeldet=gemeldet, abgerufen=abgerufen, hinweis=hinweis)
        if not gefunden:
            raise ValueError(f"keine Tabelle für Warth oder Lech auf {url}, Seite hat sich verändert")
    return ergebnis
