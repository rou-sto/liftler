"""Schneebericht Ski Arlberg für Warth-Schröcken und Lech-Zürs."""

from bs4 import BeautifulSoup

from ..werte import schnee_block
from ..zeit import wochentag_zu_datum

NAME = "Ski Arlberg Schneebericht"
QUELLE = "Ski Arlberg"
SEITEN = {
    "warth-schroecken": ("https://www.skiarlberg.at/de/warth-schroecken/live-infos/schnee-lawinenwarnbericht",
                         "arlberg_warth.html"),
    "lech-zuers": ("https://www.skiarlberg.at/de/lech-zuers/live-infos/schnee-lawinenwarnbericht",
                   "arlberg_lech.html"),
}


def abrufe(stamm):
    return list(SEITEN.values())


def felder(html: str) -> dict[str, str]:
    """{'Tal': '100 cm', 'Berg': '115 cm', 'Letzter Schneefall': 'Montag', ...}"""
    seite = BeautifulSoup(html, "html.parser")
    werte = {}
    for item in seite.select(".snow-report .snow-report-box__item"):
        teile = item.find_all("div", recursive=False)
        info = item.select_one(".snow-report-box__item-info")
        if not teile or info is None:
            continue
        werte[teile[0].get_text(strip=True)] = info.get_text(" ", strip=True)
    return werte


def lesen(texte, stamm, abgerufen):
    ergebnis = {}
    for gebiet_id, (url, datei) in SEITEN.items():
        if datei not in texte:
            continue
        f = felder(texte[datei])
        if "Berg" not in f or "Tal" not in f:
            raise ValueError(f"Schneehöhen auf {url} nicht gefunden, Seite hat sich verändert")
        letzter = wochentag_zu_datum(f.get("Letzter Schneefall", ""), abgerufen.date())
        block = schnee_block(
            berg=f.get("Berg"), tal=f.get("Tal"), neuschnee=f.get("Neuschnee"),
            letzter_schneefall=letzter, zustand=f.get("Beschaffenheit"),
            quelle=QUELLE, url=url, gemeldet=None, abgerufen=abgerufen)
        if f.get("Letzter Schneefall") and letzter is None:
            block["hinweise"].append(f"letzter Schneefall '{f['Letzter Schneefall']}' nicht lesbar")
        ergebnis[gebiet_id] = {"schnee": block}
    return ergebnis
