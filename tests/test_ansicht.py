"""Tests für die Umrechnung in die Seitendaten (liftler/ansicht.py)."""

import json
from pathlib import Path

from liftler import abruf, ansicht

WURZEL = Path(__file__).resolve().parent.parent
FIX = WURZEL / "tests" / "fixtures"


def _daten(tmp_path):
    (tmp_path / "gebiete.json").write_text((WURZEL / "data" / "gebiete.json").read_text(encoding="utf-8"),
                                           encoding="utf-8")
    return abruf.ausfuehren(tmp_path, offline=FIX, log=lambda *_: None)


def test_schneelage():
    assert ansicht.schneelage(130, 0) == 3
    assert ansicht.schneelage(60, 15) == 3
    assert ansicht.schneelage(90, None) == 2
    assert ansicht.schneelage(None, 5) == 2
    assert ansicht.schneelage(89, 4) == 1
    assert ansicht.schneelage(None, None) is None   # nichts bekannt: keine Stufe erfinden


def test_seite_hat_vier_tage_und_alle_gebiete(tmp_path):
    # heute plus 3 Tage; die Seite zeigt davon höchstens 3 ab heute, der vierte ist Puffer
    seite = ansicht.bauen(_daten(tmp_path))
    assert len(seite["days"]) == 4
    assert len(seite["areas"]) == 5
    for a in seite["areas"]:
        assert set(a["days"]) == {d["date"] for d in seite["days"]}
    ersten = [a["days"][seite["days"][0]["date"]]["rank"] for a in seite["areas"]]
    assert sorted(ersten) == [1, 2, 3, 4, 5]


def test_bewertung_ist_punkte_durch_zehn(tmp_path):
    daten = _daten(tmp_path)
    seite = ansicht.bauen(daten)
    tag = daten["empfehlung"]["tage"][0]
    for eintrag in tag["rangliste"]:
        a = next(x for x in seite["areas"] if x["id"] == eintrag["id"])
        assert a["days"][tag["datum"]]["score"] == round(eintrag["punkte"] / 10, 1)


def test_fehlende_werte_bleiben_leer(tmp_path):
    seite = ansicht.bauen(_daten(tmp_path))
    silvretta = next(a for a in seite["areas"] if a["id"] == "silvretta-montafon")
    tag = next(iter(silvretta["days"].values()))
    assert tag["slopes"] is None                     # Quelle nennt keinen Zustand
    assert silvretta["lifts"]["total"] is None       # Gesamtzahl fehlt in der Quelle
    assert silvretta["lifts"]["time_kind"] == "fetched"


def test_vorhergesagter_neuschnee_getrennt():
    g = {"schnee": {"neuschnee_cm": 25}, "wetter": [{"datum": "2026-12-28", "neuschnee_bis_9uhr_cm": 2.1}]}
    x = ansicht.gebiet_tag(g, {"punkte": 80, "platz": 1}, 3, "2026-12-28")
    assert (x["fresh_cm"], x["fresh_forecast_cm"]) == (27, 2)
    ohne = ansicht.gebiet_tag({"schnee": {"neuschnee_cm": 25}}, {"punkte": 80, "platz": 1}, 0, "2026-12-28")
    assert (ohne["fresh_cm"], ohne["fresh_forecast_cm"]) == (25, None)


def test_preis_mit_startzeit_oder_leer():
    p = ansicht._preis({"tag": 82.0, "halbtag": 55.0, "halbtag_ab": "12:30", "art": "dynamisch", "url": "x"})
    assert (p["day"], p["half"], p["half_from"], p["kind"]) == (82.0, 55.0, "12:30", "dynamic")
    assert ansicht._preis(None)["day"] is None


def test_keine_meldung_ist_kein_zustand():
    assert ansicht._zustand_en("Keine Meldung") is None
    assert ansicht._zustand_en("Pulver") == "powder"


def test_datei_schreiben(tmp_path):
    ziel = ansicht.schreiben(_daten(tmp_path), tmp_path / "web" / "daten.js")
    text = ziel.read_text(encoding="utf-8")
    assert text.startswith("//") and "window.LIFTLER = " in text
    json.loads(text.split("window.LIFTLER = ", 1)[1].rstrip().rstrip(";"))


def test_pisten_nach_farbe_und_flocken(tmp_path):
    seite = ansicht.bauen(_daten(tmp_path))
    for a in seite["areas"]:
        p = a["pistes"]
        assert set(p["by_color"]) == {"blue", "red", "black"}
        assert sum(f["total"] for f in p["by_color"].values()) == p["total"]
        assert sum(f["open"] for f in p["by_color"].values()) == p["open"]
        assert p["without_ski_routes"] is True
        for tag in a["days"].values():
            assert tag["flakes"] == ansicht.flocken(tag["score"])
    golm = next(a for a in seite["areas"] if a["id"] == "golm")
    assert golm["pistes"]["color_source"].startswith("feste Zuordnung")


def test_ohne_sonnenuntergang_kein_prognose_satz(tmp_path):
    # die gespeicherte Open-Meteo-Antwort vom 16.12. hat noch keine Tageswerte
    seite = ansicht.bauen(_daten(tmp_path))
    tag = next(iter(seite["areas"][0]["days"].values()))
    assert tag["forecast_text"] is None and tag["forecast_source"] is None


def test_links_aus_gebiete_json(tmp_path):
    daten = _daten(tmp_path)
    stamm = json.loads((WURZEL / "data" / "gebiete.json").read_text(encoding="utf-8"))
    seite = ansicht.bauen(daten, stamm)
    je_id = {a["id"]: a["links"] for a in seite["areas"]}
    lech = je_id["lech-zuers"]
    assert lech["website"].startswith("https://")
    assert lech["webcam"] == "https://www.foto-webcam.eu/webcam/ruefikopf/"   # der Favorit
    assert lech["entries"][0]["label"] == "Lech · Rüfikopf"
    assert all(e["maps"].startswith("https://www.google.com/maps/") for e in lech["entries"])
    assert je_id["warth-schroecken"]["map"] == "https://www.skiarlberg.at/de/warth-schroecken/live-infos/skiabfahrten"


def test_ohne_stammdaten_keine_links(tmp_path):
    seite = ansicht.bauen(_daten(tmp_path))
    for a in seite["areas"]:
        assert a["links"] == {"website": None, "map": None, "webcam": None, "webcam_title": None, "entries": []}


def test_lawine_englisch():
    lw = {"stufen": [{"stufe": 2, "bereich": "alle Höhen"}, {"stufe": 3, "bereich": "über 2000 m"}]}
    assert ansicht._lawine(lw) == "2 all elevations · 3 above 2000 m"
