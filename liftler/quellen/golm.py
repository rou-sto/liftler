"""Golm: Schnee, Lifte und Pisten von golm.at/de/aktuelles. Die Seite nennt keine Meldezeit."""

import re

from bs4 import BeautifulSoup

from ..werte import schnee_block, zaehler_block
from ..zeit import deutsches_datum

NAME = "Golm"
QUELLE = "Golm"
URL = "https://www.golm.at/de/aktuelles"
GEBIET = "golm"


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

    zaehler = {"Lifte": [0, 0], "Pisten": [0, 0]}
    for bereich in seite.select(".area--opening-status"):
        details = bereich.find_parent("details")
        titel = details.find("summary").get_text(" ", strip=True) if details and details.find("summary") else ""
        art = next((k for k in zaehler if titel.startswith(k)), None)
        if art is None:
            continue
        for status in bereich.select(".item .item--status"):
            zaehler[art][1] += 1
            if "item--status--open" in status.get("class", []):
                zaehler[art][0] += 1
    if not zaehler["Lifte"][1]:
        raise ValueError("keine Lifte gefunden, Seite hat sich verändert")

    return {GEBIET: {
        "schnee": schnee_block(berg=berg, tal=tal, neuschnee=neuschnee, letzter_schneefall=letzter.date()
                               if letzter else None, zustand=None, quelle=QUELLE, url=URL,
                               gemeldet=None, abgerufen=abgerufen),
        "lifte": zaehler_block(offen=zaehler["Lifte"][0], gesamt=zaehler["Lifte"][1], quelle=QUELLE,
                               url=URL, gemeldet=None, abgerufen=abgerufen),
        "pisten": zaehler_block(offen=zaehler["Pisten"][0], gesamt=zaehler["Pisten"][1], quelle=QUELLE,
                                url=URL, gemeldet=None, abgerufen=abgerufen,
                                hinweis="zählt Pisten, Skirouten und Übungshänge"),
    }}
