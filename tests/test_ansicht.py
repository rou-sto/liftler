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


def test_seite_hat_drei_tage_und_alle_gebiete(tmp_path):
    seite = ansicht.bauen(_daten(tmp_path))
    assert len(seite["days"]) == 3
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
    assert tag["price"]["kind"] == "dynamic"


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
