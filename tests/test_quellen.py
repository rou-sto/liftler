"""Tests mit gespeicherten Antworten vom 16.12.2026 gegen 1:45 Uhr. Kein Internet nötig.

Start: python -m pytest
"""

import json
from datetime import date, datetime
from pathlib import Path

import pytest

from liftler import abruf, preise
from liftler.quellen import (arlberg_live, arlberg_schnee, bregenzerwald, damuels, golm, lawine,
                             openmeteo, silvretta, stationen)
from liftler.werte import schnee_block
from liftler.zeit import WIEN

WURZEL = Path(__file__).resolve().parent.parent
FIX = WURZEL / "tests" / "fixtures"
STAMM = json.loads((WURZEL / "data" / "gebiete.json").read_text(encoding="utf-8"))
ABRUF = datetime(2026, 12, 16, 1, 45, tzinfo=WIEN)


def texte(modul):
    return {datei: (FIX / datei).read_text(encoding="utf-8") for _, datei in modul.abrufe(STAMM)}


def test_arlberg_schnee():
    d = arlberg_schnee.lesen(texte(arlberg_schnee), STAMM, ABRUF)
    warth = d["warth-schroecken"]["schnee"]
    assert (warth["berg_cm"], warth["tal_cm"], warth["zustand"]) == (115, 100, "Pulver")
    assert warth["letzter_schneefall"] == "2026-12-14"   # "Montag"
    assert warth["neuschnee_cm"] is None                 # 5 cm, aber zwei Tage alt
    lech = d["lech-zuers"]["schnee"]
    assert (lech["berg_cm"], lech["tal_cm"], lech["neuschnee_cm"]) == (160, 60, 0)


def test_arlberg_live_zukunftszeit_ist_keine_meldezeit():
    d = arlberg_live.lesen(texte(arlberg_live), STAMM, ABRUF)
    assert (d["warth-schroecken"]["lifte"]["offen"], d["warth-schroecken"]["lifte"]["gesamt"]) == (14, 15)
    # Pisten ohne Skirouten: Lech 21+11+0 von 25+26+1
    lech = d["lech-zuers"]["pisten"]
    assert (lech["offen"], lech["gesamt"]) == (32, 52)
    assert lech["farben"] == {"blau": {"offen": 21, "gesamt": 25}, "rot": {"offen": 11, "gesamt": 26},
                              "schwarz": {"offen": 0, "gesamt": 1}}
    warth = d["warth-schroecken"]["pisten"]
    assert warth["farben"]["schwarz"] == {"offen": 3, "gesamt": 11}
    assert (warth["offen"], warth["gesamt"]) == (23, 37)   # eine Piste mit Status "Unknown" zählt nicht als offen
    # Seite sagt "16.12.2026 16:15", abgerufen wurde um 1:45 Uhr
    assert d["lech-zuers"]["lifte"]["gemeldet"] is None
    assert "Plan-Uhrzeit" in d["lech-zuers"]["lifte"]["hinweis"]


def test_bregenzerwald():
    d = bregenzerwald.lesen(texte(bregenzerwald), STAMM, ABRUF)
    s = d["damuels-mellau-faschina"]["schnee"]
    assert (s["berg_cm"], s["tal_cm"], s["zustand"]) == (80, 50, "griffig")
    assert s["gemeldet"] == "2026-12-15T17:03:00+01:00"
    assert s["letzter_schneefall"] == "2026-12-13"       # "Vor 2 Tagen" ab 15.12.
    assert s["neuschnee_cm"] is None                     # "Keine Meldung"
    assert d["damuels-mellau-faschina"]["lifte"]["offen"] == 17
    assert d["warth-schroecken"]["schnee"]["berg_cm"] == 115


def test_damuels():
    d = damuels.lesen(texte(damuels), STAMM, ABRUF)["damuels-mellau-faschina"]
    assert (d["lifte"]["offen"], d["lifte"]["gesamt"]) == (17, 21)
    assert (d["pisten"]["offen_km"], d["pisten"]["gesamt_km"]) == (51, 98)
    # 52 Einträge "piste" minus 9 Skirouten
    assert (d["pisten"]["offen"], d["pisten"]["gesamt"]) == (27, 43)
    assert d["pisten"]["farben"] == {"blau": {"offen": 13, "gesamt": 19}, "rot": {"offen": 13, "gesamt": 20},
                                     "schwarz": {"offen": 1, "gesamt": 4}}
    assert d["lifte"]["gemeldet"] == "2026-12-15T17:00:37+01:00"


def test_silvretta_ohne_meldezeit():
    d = silvretta.lesen(texte(silvretta), STAMM, ABRUF)["silvretta-montafon"]
    assert (d["schnee"]["berg_cm"], d["schnee"]["tal_cm"]) == (115, 10)
    assert d["schnee"]["gemeldet"] is None
    assert d["lifte"]["offen"] == 16 and d["pisten"]["offen_km"] == 69
    # Liftinfo vom 18.12.2026 0:30 Uhr: ohne Skirouten (R…) und Snowpark
    p = d["pisten"]
    assert p["farben"]["blau"]["gesamt"] + p["farben"]["rot"]["gesamt"] + p["farben"]["schwarz"]["gesamt"] \
        == p["gesamt"] == 70   # 95 Zeilen minus 24 Skirouten minus Snowpark
    assert p["url"].endswith("/lift-info") and p["gemeldet"] is None


def test_silvretta_nur_json():
    t = texte(silvretta)
    del t["silvretta_liftinfo.html"]          # Liftinfo ausgefallen: Kilometer bleiben
    d = silvretta.lesen(t, STAMM, ABRUF)["silvretta-montafon"]
    assert d["pisten"]["offen_km"] == 69 and d["pisten"]["offen"] is None and "farben" not in d["pisten"]


def test_silvretta_skirouten_zaehlen_nicht():
    html = """<table class="table--facilities"><thead><tr><th>Piste</th></tr></thead><tbody>
    <tr><td>R20</td><td><span class="difficulty is-hard"></span></td><td><span class="state-with-icon is-open"></span></td></tr>
    <tr><td>Snowpark</td><td><span class="difficulty is-easy"></span></td><td><span class="state-with-icon is-open"></span></td></tr>
    <tr><td>20a</td><td><span class="difficulty is-easy"></span></td><td><span class="state-with-icon is-open"></span></td></tr>
    <tr><td>21</td><td><span class="difficulty is-medium"></span></td><td><span class="state-with-icon is-in-preparation"></span></td></tr>
    </tbody></table>"""
    assert silvretta.pisten_nach_farbe(html) == [("blau", True), ("rot", False)]


def test_golm():
    d = golm.lesen(texte(golm), STAMM, ABRUF)["golm"]
    assert (d["schnee"]["berg_cm"], d["schnee"]["tal_cm"]) == (70, 10)
    assert d["schnee"]["neuschnee_cm"] is None           # letzter Schneefall 12.12.
    assert (d["lifte"]["offen"], d["lifte"]["gesamt"]) == (9, 9)
    # 10 Pisten + 2 Übungshänge, ohne die 5 Skirouten
    assert (d["pisten"]["offen"], d["pisten"]["gesamt"]) == (8, 12)
    assert d["pisten"]["farben"] == {"blau": {"offen": 5, "gesamt": 6}, "rot": {"offen": 3, "gesamt": 5},
                                     "schwarz": {"offen": 0, "gesamt": 1}}
    assert "golm-winter.pdf" in d["pisten"]["farben_quelle"]


def test_stationen_nach_name_und_sensorausfall():
    d = stationen.lesen(texte(stationen), STAMM, ABRUF)
    warth = d["warth-schroecken"]["messungen"][0]
    assert warth["station"] == "Warth" and warth["schnee_cm"] == 45
    assert warth["temperatur_c"] == pytest.approx(1.5, abs=0.1)
    assert warth["gemessen"] == "2026-12-16T01:30:00+01:00"
    # Kriegerhorn-Fall künstlich nachstellen
    fake = {"type": "FeatureCollection", "features": [{
        "id": "x", "geometry": {"coordinates": [10.1861, 47.2558, 1478]},
        "properties": {"name": "Warth", "microRegionID": "AT-08-03-02", "date": "2026-12-16T00:30:00Z", "HS": 0}}]}
    d = stationen.lesen({"stationen.geojson": json.dumps(fake)}, STAMM, ABRUF)
    assert d["warth-schroecken"]["messungen"][0]["schnee_cm"] is None


def test_lawine():
    d = lawine.lesen(texte(lawine), STAMM, ABRUF)
    stufen = d["warth-schroecken"]["lawine"]["stufen"]
    assert {(s["stufe"], s["bereich"]) for s in stufen} == {(2, "unter 2000 m"), (3, "über 2000 m")}
    assert d["warth-schroecken"]["lawine"]["gueltig_bis"] == "2026-12-16T17:00:00+01:00"


def test_openmeteo():
    d = openmeteo.lesen(texte(openmeteo), STAMM, ABRUF)
    tage = d["lech-zuers"]["wetter"]
    assert [t["datum"] for t in tage] == ["2026-12-16", "2026-12-17", "2026-12-18"]
    assert all(t["stunden_mit_daten"] == 8 for t in tage)
    assert tage[2]["symbol"] == "sonnig"


def test_schnee_plausibilitaet():
    s = schnee_block(berg=20, tal=80, neuschnee=None, letzter_schneefall=None, zustand=None,
                     quelle="x", url="x", gemeldet=None, abgerufen=ABRUF)
    assert s["berg_cm"] is None and s["tal_cm"] is None and s["hinweise"]
    s = schnee_block(berg=100, tal=50, neuschnee=10, letzter_schneefall=date(2026, 12, 15), zustand=None,
                     quelle="x", url="x", gemeldet=None, abgerufen=ABRUF)
    assert s["neuschnee_cm"] == 10


PREIS_ABRUF = datetime(2026, 12, 25, 22, 15, tzinfo=WIEN)   # Preisantworten sind vom 25.12.2026


def _preise(gebiet, abgerufen=PREIS_ABRUF, ohne=()):
    quelle = next(q for q in preise.QUELLEN if q.gebiet == gebiet)
    t = {d: x for d, x in texte(quelle).items() if d not in ohne}
    return {p["datum"]: (p["tag"], p["halbtag"], p["halbtag_ab"])
            for p in quelle.lesen(t, STAMM, abgerufen)[gebiet]["tickets"]}


def test_preise_je_gebiet_fuer_den_skitag():
    assert _preise("warth-schroecken")["2026-12-26"] == (79.5, 61.0, "12:00")
    assert _preise("damuels-mellau-faschina")["2026-12-26"] == (75.5, 58.0, "12:00")
    assert _preise("silvretta-montafon")["2026-12-26"] == (82.0, 55.0, "12:30")
    assert _preise("golm")["2026-12-26"] == (74.0, 65.0, "11:30")
    assert _preise("lech-zuers")["2026-12-26"] == (85.0, 65.0, "12:00")


def test_preise_folgen_dem_saisonabschnitt():
    wechsel = datetime(2027, 4, 1, 18, 0, tzinfo=WIEN)
    assert [p[0] for p in _preise("warth-schroecken", wechsel).values()] == [79.5, 79.5, 74.5, 74.5]
    assert [p[0] for p in _preise("lech-zuers", wechsel).values()] == [85.0, 85.0, 80.5, 80.5]
    assert _preise("lech-zuers", datetime(2027, 5, 1, 18, 0, tzinfo=WIEN)) == {}   # Saison vorbei


def test_shop_ohne_verkauf_hat_keinen_preis():
    assert "2026-12-25" not in _preise("silvretta-montafon")
    assert _preise("golm")["2026-12-25"] == (None, 65.5, "11:30")   # Tageskarte nicht mehr buchbar


def test_halbtagesseite_ausgefallen_tagespreis_bleibt():
    p = _preise("golm", ohne=("preise_golm_halbtag.html",))
    assert p["2026-12-26"] == (74.0, None, None)


def test_umgebaute_preisseite_ist_ein_fehler():
    for q in preise.QUELLEN:
        kaputt = {datei: '{"elements": []}' if datei.endswith("damuels.json") else "{}"
                  for _, datei in q.abrufe(STAMM)}
        with pytest.raises(ValueError):
            q.lesen(kaputt, STAMM, PREIS_ABRUF)
    for unsinn in ("", "ab", "€ 0,00", "7400"):
        with pytest.raises(ValueError):
            preise.betrag(unsinn)


def test_ausfall_zeigt_nie_einen_alten_preis():
    vorher = {"gebiete": [{"id": "golm", "tickets": [{"datum": "2026-12-26", "tag": 74.0}]}]}
    gebiete = abruf.zusammenfuehren({"preise_golm": {}}, STAMM, vorher, PREIS_ABRUF)
    assert all(g["tickets"] == [] for g in gebiete)
    assert not any("preise" in g for g in STAMM["gebiete"])   # keine festen Preise in den Stammdaten


def test_ausfall_behaelt_letzten_wert_als_veraltet():
    vorher = {"gebiete": [{"id": "golm", "schnee": {"berg_cm": 70, "veraltet": False}}]}
    erg = {"golm": {}}  # Quelle Golm ausgefallen
    gebiete = abruf.zusammenfuehren(erg, STAMM, vorher, ABRUF)
    g = next(x for x in gebiete if x["id"] == "golm")
    assert g["schnee"] == {"berg_cm": 70, "veraltet": True}
    assert g["lifte"] is None   # nie erfunden


def test_ersatzquelle_warth():
    erg = {"arlberg_schnee": {}, "bregenzerwald": bregenzerwald.lesen(texte(bregenzerwald), STAMM, ABRUF)}
    gebiete = abruf.zusammenfuehren(erg, STAMM, None, ABRUF)
    warth = gebiete[0]
    assert warth["schnee"]["quelle"] == "Bregenzerwald Tourismus" and warth["schnee"]["ersatzquelle"]


def test_gesamtlauf_offline(tmp_path):
    (tmp_path / "gebiete.json").write_text((WURZEL / "data" / "gebiete.json").read_text(encoding="utf-8"),
                                           encoding="utf-8")
    daten = abruf.ausfuehren(tmp_path, offline=FIX, log=lambda *_: None)
    assert all(q["ok"] for q in daten["quellen"])
    assert len(daten["gebiete"]) == 5
    assert daten["empfehlung"]["tage"][0]["rangliste"][0]["platz"] == 1
