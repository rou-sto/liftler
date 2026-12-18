"""Golm: Schnee, Lifte und Pisten von golm.at/de/aktuelles. Die Seite nennt keine Meldezeit."""

import re

from bs4 import BeautifulSoup

from ..werte import farben_zaehlen, pisten_block, schnee_block, zaehler_block
from ..zeit import deutsches_datum

NAME = "Golm"
QUELLE = "Golm"
URL = "https://www.golm.at/de/aktuelles"
GEBIET = "golm"

# golm.at nennt in der Pistenliste keine Farben. Feste Zuordnung nach dem offiziellen
# Winterfolder 2026/27 (Pistenplan auf Seite 2, abgelesen am 18.12.2026). Piste 10 (Diabolo)
# nennt golm.at/de/skifahren auch im Text "die schwarze Piste". Die beiden Übungshänge haben
# keine Nummer und sind im Plan blau eingezeichnet. Skirouten (21 bis 25) zählen nicht.
FARBEN_QUELLE = ("feste Zuordnung nach Winterfolder Golm 2026/27, Seite 2: "
                 "https://www.golm.at/gsl/pdfs/gsl/prospekte/golm-winter.pdf")
PISTENFARBE = {1: "blau", 2: "blau", 3: "rot", 4: "blau", 5: "blau", 6: "rot", 7: "rot", 8: "rot",
               9: "rot", 10: "schwarz"}


def abrufe(stamm):
    return [(URL, "golm.html")]


def lesen(texte, stamm, abgerufen):
    seite = BeautifulSoup(texte["golm.html"], "html.parser")
    text = re.sub(r"\s+", " ", seite.get_text(" "))

    # Kopfleiste: "Berg: 70 cm Tal: 10 cm" (beschriftet, daher sicherer als der Fließtext)
    m = re.search(r"Berg:\s*(\d+)\s*cm\s*Tal:\s*(\d+)\s*cm", text)
    if not m:
        raise ValueError("Schneehöhen 'Berg: … Tal: …' nicht gefunden, Seite hat sich verändert")
    berg, tal = int(m.group(1)), int(m.group(2))

    info = {}
    for el in seite.select(".winter-report--snow-info"):
        teile = [t.get_text(strip=True) for t in el.find_all(["span", "strong"])]
        if len(teile) >= 2:
            info[teile[0]] = teile[1]
    neuschnee = info.get("Neuschnee am Berg")
    letzter_text = info.get("Letzer Schneefall") or info.get("Letzter Schneefall")
    letzter = deutsches_datum(letzter_text) if letzter_text else None

    zaehler = {"Lifte": [0, 0]}
    pisten, unbekannt = [], []
    for bereich in seite.select(".area--opening-status"):
        details = bereich.find_parent("details")
        titel = details.find("summary").get_text(" ", strip=True) if details and details.find("summary") else ""
        if titel.startswith("Lifte"):
            for status in bereich.select(".item .item--status"):
                zaehler["Lifte"][1] += 1
                if "item--status--open" in status.get("class", []):
                    zaehler["Lifte"][0] += 1
        elif titel.startswith("Pisten"):
            for item in bereich.select(".item"):
                name_el, status = item.select_one(".item--name"), item.select_one(".item--status")
                if name_el is None or status is None:
                    continue
                name = name_el.get_text(" ", strip=True)
                if "skiroute" in name.lower():
                    continue
                nummer = re.match(r"(\d+)\b", name)
                if nummer and int(nummer.group(1)) in PISTENFARBE:
                    farbe = PISTENFARBE[int(nummer.group(1))]
                elif name.lower().startswith("übungshang"):
                    farbe = "blau"
                else:
                    unbekannt.append(name)
                    continue
                pisten.append((farbe, "item--status--open" in status.get("class", [])))
    if not zaehler["Lifte"][1]:
        raise ValueError("keine Lifte gefunden, Seite hat sich verändert")

    return {GEBIET: {
        "schnee": schnee_block(berg=berg, tal=tal, neuschnee=neuschnee, letzter_schneefall=letzter.date()
                               if letzter else None, zustand=None, quelle=QUELLE, url=URL,
                               gemeldet=None, abgerufen=abgerufen),
        "lifte": zaehler_block(offen=zaehler["Lifte"][0], gesamt=zaehler["Lifte"][1], quelle=QUELLE,
                               url=URL, gemeldet=None, abgerufen=abgerufen),
        "pisten": None if not pisten else pisten_block(
            farben_zaehlen(pisten), quelle=QUELLE, url=URL, gemeldet=None, abgerufen=abgerufen,
            farben_quelle=FARBEN_QUELLE,
            hinweis="ohne Skirouten, Übungshänge als blau" + (
                f"; nicht zugeordnet und nicht gezählt: {', '.join(unbekannt)}" if unbekannt else "")),
    }}
