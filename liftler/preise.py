"""Aktuelle Ticketpreise (Erwachsene) von den offiziellen Seiten der fünf Gebiete.

Jedes Gebiet ist eine eigene Quelle, damit ein Ausfall die anderen nicht berührt. Anders als bei
Schnee oder Wetter wird nie ein alter Preis weiterverwendet (Entscheidung Rouven 25.12.2026):
Fehlt der aktuelle Preis, gibt es für den Tag keinen Eintrag und die Seite zeigt "Price n/a".
"""

import json
import re
from datetime import date, timedelta

from bs4 import BeautifulSoup

from .zeit import aus_utc, iso

TAGE = (0, 1, 2, 3)  # heute bis überübermorgen, wie beim Wetter
MIN_EUR, MAX_EUR = 15, 200  # außerhalb davon wurde sicher das Falsche gelesen
MONATE = {m: i for i, m in enumerate(
    ["januar", "februar", "märz", "april", "mai", "juni", "juli", "august", "september",
     "oktober", "november", "dezember"], start=1)}


def betrag(text) -> float:
    """'€ 79,50' oder '82.00' -> Zahl. Wirft eine Ausnahme, wenn kein glaubhafter Preis dasteht."""
    m = re.search(r"\d+(?:[.,]\d{1,2})?", str(text))
    wert = float(m.group(0).replace(",", ".")) if m else None
    if wert is None or not MIN_EUR <= wert <= MAX_EUR:
        raise ValueError(f"kein glaubhafter Preis: {text!r}")
    return wert


def _text(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True))


class Preisquelle:
    """Verhält sich wie ein Modul aus liftler/quellen: NAME, abrufe(), lesen()."""

    def __init__(self, gebiet: str, name: str, seite: str, adressen: list, leser, dynamisch=False):
        self.__name__ = f"preise_{gebiet}"
        self.NAME = f"Ticketpreise {name}"
        self.gebiet, self.name, self.seite = gebiet, name, seite
        self.adressen, self.leser, self.dynamisch = adressen, leser, dynamisch

    def abrufe(self, stamm):
        return self.adressen

    def lesen(self, texte, stamm, abgerufen):
        tage = [abgerufen.date() + timedelta(days=n) for n in TAGE]
        preise = self.leser(texte, tage)  # {tag: {"tag", "halbtag", "halbtag_ab"}}
        return {self.gebiet: {"tickets": [{
            "datum": tag.isoformat(), "waehrung": "EUR", "person": "Erwachsene",
            "art": "dynamisch" if self.dynamisch else "fix",
            "tag": p.get("tag"), "halbtag": p.get("halbtag"),
            "halbtag_ab": p.get("halbtag_ab") if p.get("halbtag") is not None else None,
            "quelle": self.name, "url": self.seite, "abgerufen": iso(abgerufen),
        } for tag, p in sorted(preise.items())]}}


# ---------- Warth-Schröcken: je Saisonabschnitt eine Überschrift mit Zeitraum und eine Tabelle ----------

def _warth(texte, tage):
    seite = BeautifulSoup(texte["preise_warth.html"], "html.parser")
    zeitraeume = []
    for titel in seite.find_all(["h2", "h3", "h4"]):
        # "Hauptsaison gültig von 19.12.2026 - 02.04.2027." (das erste Jahr fehlt manchmal)
        m = re.search(r"gültig von (\d+)\.(\d+)\.?(\d{4})?\s*[-–]\s*(\d+)\.(\d+)\.(\d{4})", _text(titel))
        tabelle = titel.find_next("table") if m else None
        if tabelle is None:
            continue
        zeilen = [[_text(z) for z in tr.find_all(["td", "th"])] for tr in tabelle.find_all("tr")]
        if "Erwachsene" not in zeilen[0]:
            continue
        spalte = zeilen[0].index("Erwachsene")
        werte = {z[0]: z[spalte] for z in zeilen[1:] if len(z) > spalte}
        t1, m1, j1, t2, m2, j2 = m.groups()
        bis = date(int(j2), int(m2), int(t2))
        von = date(int(j1 or j2), int(m1), int(t1))
        zeitraeume.append((von, bis, {"tag": betrag(werte["1 Tag"]),
                                      "halbtag": betrag(werte["ab 12:00 Uhr"]), "halbtag_ab": "12:00"}))
    if not zeitraeume:
        raise ValueError("keine Preistabelle mit Zeitraum gefunden, Seite hat sich verändert")
    return {t: p for t in tage for von, bis, p in zeitraeume if von <= t <= bis}


# ---------- Damüls-Mellau: JSON der eigenen Preisseite, ganze Saison ein Preis ----------

def _damuels(texte, tage):
    for element in json.loads(texte["preise_damuels.json"])["elements"]:
        if "tageskarte" not in (element.get("text") or "").lower():
            continue
        zeilen = [[_text(BeautifulSoup(z.get("text") or "", "html.parser")) for z in tr.get("items", [])]
                  for tr in element["textcontent"]["items"]]
        spalte = zeilen[0].index("Erwachsen")
        werte = {z[0]: z[spalte] for z in zeilen[1:] if len(z) > spalte}
        preis = {"tag": betrag(werte["1 Tag"]), "halbtag": betrag(werte["Tageskarte ab 12:00 Uhr"]),
                 "halbtag_ab": "12:00"}
        return {t: preis for t in tage}
    raise ValueError("Tabelle 'Tageskarte' nicht gefunden, Format hat sich verändert")


# ---------- Lech-Zürs (Ski Arlberg): je Saisonabschnitt ein aufklappbarer Bereich ----------

def _lech(texte, tage):
    seite = BeautifulSoup(texte["preise_arlberg.html"], "html.parser")
    ergebnis, gefunden = {}, False
    for bereich in seite.select(".accordion-item"):
        detail = bereich.select_one(".accordion-button__detail")
        # "2. Dezember 2026 bis 18. Dezember 2026 ¹ und 3. April 2027 bis 18. April 2027 ¹"
        daten = [date(int(j), MONATE[m.lower()], int(t)) for t, m, j in
                 re.findall(r"(\d+)\. (\w+) (\d{4})", _text(detail) if detail else "")
                 if m.lower() in MONATE]
        werte = {}
        for karte in bereich.select(".skipass-teaser"):
            titel = _text(karte.select_one(".skipass-teaser__title"))
            for zeile in karte.select(".skipass-teaser__detail-item"):
                preis = zeile.select_one(".skipass-teaser__price")
                if preis and _text(zeile.select_one(".skipass-teaser__person")).startswith("Erwachsene"):
                    werte.setdefault(re.sub(r"[\s¹²³⁴⁵]+$", "", titel), _text(preis))
        if not daten or len(daten) % 2 or "1 Tag" not in werte or "1/2 Tag ab 12 Uhr" not in werte:
            continue
        gefunden = True
        preis = {"tag": betrag(werte["1 Tag"]), "halbtag": betrag(werte["1/2 Tag ab 12 Uhr"]),
                 "halbtag_ab": "12:00"}
        for von, bis in zip(daten[::2], daten[1::2]):
            ergebnis.update({t: preis for t in tage if von <= t <= bis})
    if not gefunden:
        raise ValueError("keine Skipasspreise mit Zeitraum gefunden, Seite hat sich verändert")
    return ergebnis


# ---------- Silvretta und Golm: Preis je Skitag aus dem Ticketshop ----------

def _tag_und_halbtag(tage, tag_text, halbtag_text, tag_leser, halbtag_leser, halbtag_ab):
    """Lässt sich eine der beiden Seiten nicht laden (Text None), bleibt der Preis der anderen nutzbar."""
    ganz = tag_leser(tag_text) if tag_text else {}
    halb = halbtag_leser(halbtag_text) if halbtag_text else {}
    return {t: {"tag": ganz.get(t), "halbtag": halb.get(t), "halbtag_ab": halbtag_ab}
            for t in tage if t in ganz or t in halb}


def _silvretta_kalender(text):
    daten = json.loads(text)
    if daten.get("basePersonType") != "Erwachsener":
        raise ValueError("Kalender nennt keinen Erwachsenenpreis, Format hat sich verändert")
    # Tage ohne Verkauf (vergangen, meist auch der laufende Tag) haben einen leeren Preis
    return {date.fromisoformat(d["date"][:10]): betrag(d["price"])
            for d in daten["dates"] if d.get("price") and not d.get("isDisabled")}


def _silvretta(texte, tage):
    return _tag_und_halbtag(tage, texte.get("preise_silvretta_tag.json"),
                            texte.get("preise_silvretta_halbtag.json"),
                            _silvretta_kalender, _silvretta_kalender, "12:30")


GOLM_EINTRAG = re.compile(r'"value":\{"from":"([^"]+)","to":"([^"]+)"\},"label":"[^"]*",'
                          r'"isAvailable":(true|false),"price":\{"minPrice":(\d+),')


def _golm_kalender(dauer):
    def lesen(text):
        # Die Preise stecken als eingebettetes JSON in Cent im Seitentext, für einen Erwachsenen
        # und die voreingestellte Dauer. Ist etwas anderes voreingestellt, gelten sie nicht.
        text = text.replace('\\"', '"')
        if f'"attributes":{{"duration":"{dauer}"}}' not in text or '"options":[{"label":"Erwachsen"' not in text:
            raise ValueError(f"Voreinstellung 'Erwachsen, {dauer}' nicht gefunden, Seite hat sich verändert")
        eintraege = GOLM_EINTRAG.findall(text)
        if not eintraege:
            raise ValueError("keine Preise im Kalender gefunden, Seite hat sich verändert")
        ergebnis = {}
        for von, bis, frei, cent in eintraege:
            tag = aus_utc(von).date()
            if frei == "true" and aus_utc(bis).date() == tag:  # sonst Mehrtageskarte
                ergebnis[tag] = betrag(int(cent) / 100)
        return ergebnis
    return lesen


def _golm(texte, tage):
    return _tag_und_halbtag(tage, texte.get("preise_golm_tag.html"), texte.get("preise_golm_halbtag.html"),
                            _golm_kalender("1d"), _golm_kalender("11_30"), "11:30")


_WARTH = "https://www.warth-schroecken.at/de/winter/preise-tarife/tickets-warth-schroecken.html"
_DAMUELS = ("https://www.damuels-mellau.at/SkigebieteManager/Micado.SkigebieteManager.Plugin.RateApi/"
            "GetRateTableJSON.api?lang=de&client=http://ski.damuels-mellau.at/&region=damuels-mellau"
            "&rate=Tageskarte")
_ARLBERG = "https://www.skiarlberg.at/de/tickets-saisonzeiten/preise-tickets-winter"
_SILVRETTA = "https://www.silvretta-montafon.at/de/shop/"
_GOLM = "https://shop.gsl-tourismus.at/products/"

QUELLEN = [
    Preisquelle("warth-schroecken", "Warth-Schröcken", _WARTH, [(_WARTH, "preise_warth.html")], _warth),
    Preisquelle("damuels-mellau-faschina", "Damüls-Mellau",
                "https://www.damuels-mellau.at/de/skipass-bis-2-5-tage.html",
                [(_DAMUELS, "preise_damuels.json")], _damuels),
    Preisquelle("silvretta-montafon", "Silvretta Montafon", _SILVRETTA + "1-tag-silvretta-montafon_t_633722",
                [(_SILVRETTA + "ticket/calendar/633722/dates", "preise_silvretta_tag.json"),
                 (_SILVRETTA + "ticket/calendar/28591/dates", "preise_silvretta_halbtag.json")],
                _silvretta, dynamisch=True),
    Preisquelle("golm", "Golm", _GOLM + "ski-online",
                [(_GOLM + "ski-online", "preise_golm_tag.html"),
                 (_GOLM + "ski-half-day", "preise_golm_halbtag.html")], _golm, dynamisch=True),
    Preisquelle("lech-zuers", "Ski Arlberg", _ARLBERG, [(_ARLBERG, "preise_arlberg.html")], _lech),
]
