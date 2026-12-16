"""Schneebericht Bregenzerwald Tourismus: Hauptquelle Damüls, Reserve Warth."""

import re
from datetime import timedelta

from bs4 import BeautifulSoup

from ..werte import schnee_block, von_gesamt, zaehler_block
from ..zeit import deutsches_datum, wochentag_zu_datum

NAME = "Bregenzerwald Schneebericht"
QUELLE = "Bregenzerwald Tourismus"
URL = "https://www.bregenzerwald.at/berichte/schneebericht/"
GEBIETE = {"Skigebiet Damüls-Mellau-Faschina": "damuels-mellau-faschina",
           "Skigebiet Warth-Schröcken": "warth-schroecken"}


def abrufe(stamm):
    return [(URL, "bregenzerwald.html")]


def bloecke(html: str) -> dict[str, dict]:
    """{Überschrift: {'zeit': '15.12.2026 17:03 Uhr', 'felder': {Label: [Werte]}}}"""
    seite = BeautifulSoup(html, "html.parser")
    ergebnis = {}
    for artikel in seite.select("article.blog-overview__item--report"):
        titel = artikel.select_one(".blog-overview__title")
        if titel is None:
            continue
        zeit = artikel.select_one('span[id^="Date-"]')
        felder: dict[str, list[str]] = {}
        for item in artikel.select(".ReportItem"):
            label, wert = item.find("label"), item.find("span")
            if label and wert:
                felder.setdefault(label.get_text(strip=True).rstrip(":"), []).append(wert.get_text(strip=True))
        ergebnis[titel.get_text(" ", strip=True)] = {
            "zeit": zeit.get_text(strip=True) if zeit else None, "felder": felder}
    return ergebnis


def _letzter_schneefall(text: str | None, bezug):
    """'Vor 2 Tagen', 'Gestern', 'Heute', 'Montag' oder ein Datum."""
    if not text:
        return None
    t = text.strip().lower()
    m = re.match(r"vor (\d+) tag", t)
    if m:
        return bezug - timedelta(days=int(m.group(1)))
    d = deutsches_datum(text)
    if d:
        return d.date()
    return wochentag_zu_datum(t, bezug)


def lesen(texte, stamm, abgerufen):
    alle = bloecke(texte["bregenzerwald.html"])
    ergebnis = {}
    for titel, gebiet_id in GEBIETE.items():
        # Überschrift kann Zusätze haben, z. B. "Skigebiet Warth-Schröcken Ski Arlberg"
        b = next((v for k, v in alle.items() if k.startswith(titel)), None)
        if b is None:
            continue
        f = b["felder"]
        erst = lambda k: (f.get(k) or [None])[0]  # noqa: E731
        gemeldet = deutsches_datum(b["zeit"].replace("Uhr", "")) if b["zeit"] else None
        bezug = (gemeldet or abgerufen).date()
        letzter_text = erst("Letzter Schneefall")
        letzter = _letzter_schneefall(letzter_text, bezug)
        neuschnee = erst("Neuschnee Berg")
        block = schnee_block(
            berg=erst("Schneehöhe Berg"), tal=erst("Schneehöhe Tal"),
            neuschnee=neuschnee, letzter_schneefall=letzter,
            zustand=None if (erst("Schneezustand") or "").lower() == "keine meldung" else erst("Schneezustand"),
            quelle=QUELLE, url=URL, gemeldet=gemeldet, abgerufen=abgerufen,
            bezugstag=abgerufen.date())
        if letzter_text and letzter is None and letzter_text.lower() != "keine meldung":
            block["hinweise"].append(f"letzter Schneefall '{letzter_text}' nicht lesbar")
        if block["berg_cm"] is None and block["tal_cm"] is None:
            continue
        ergebnis[gebiet_id] = {"schnee": block}
        offen, gesamt = von_gesamt(erst("Lifte geöffnet"))
        if offen is not None:
            ergebnis[gebiet_id]["lifte"] = zaehler_block(
                offen=offen, gesamt=gesamt, quelle=QUELLE, url=URL, gemeldet=gemeldet,
                abgerufen=abgerufen,
                hinweis="mit Faschina" if gebiet_id == "damuels-mellau-faschina" else None)
    if not ergebnis:
        raise ValueError("weder Damüls noch Warth im Schneebericht gefunden, Seite hat sich verändert")
    return ergebnis
