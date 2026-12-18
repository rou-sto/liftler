"""Tests für den Prognose-Satz (liftler/prognose.py) und die Flocken. Stundenwerte sind ausgedacht."""

from datetime import date, datetime, timedelta

from liftler import ansicht, prognose
from liftler.quellen import openmeteo
from liftler.zeit import WIEN

SONNE, TEILS, WOLKE = 3600, 1500, 0


def stunden(*arten, ab=9, schnee=None):
    werte = {"s": SONNE, "p": TEILS, "c": WOLKE, "x": WOLKE}
    return [{"stunde": ab + i, "sonne_s": werte[a], "schnee_cm": (schnee or 1.0) if a == "x" else 0,
             "regen_mm": 0} for i, a in enumerate(arten)]


def test_beispiel_aus_dem_design():
    assert prognose.satz(stunden(*"ppppp", *"sss"), None, None) == \
        "Partly cloudy until 2 pm, then sunny till sunset."


def test_ganzer_tag_gleich():
    assert prognose.satz(stunden(*"ssssssss"), 0, 20) == "Sunny all day."


def test_einzelne_stunde_wird_geglaettet():
    # eine bewölkte Stunde mitten im Sonnenschein ist keine eigene Wetterlage
    assert prognose.satz(stunden(*"sssscsss"), None, None) == "Sunny all day."


def test_neuschnee_in_der_nacht_und_boeen():
    assert prognose.satz(stunden(*"ssssssss"), 12.4, 52) == "12 cm overnight. Sunny all day. Gusts 52 km/h."


def test_zu_lang_wird_gekuerzt():
    # "… then sunny till sunset. Gusts 52 km/h." wären 77 Zeichen: "till sunset" fällt weg
    assert prognose.satz(stunden(*"ccssssss"), 12, 52) == \
        "12 cm overnight. Cloudy until 11 am, then sunny. Gusts 52 km/h."
    # 9 Wechsel und Böen: am Ende bleibt die kurze Form
    assert prognose.satz(stunden(*"ccssccss"), 30, 60) == "30 cm overnight. Mix of sun and cloud. Gusts 60 km/h."


def test_schneefall_mit_menge():
    assert prognose.satz(stunden(*"xxssssss", schnee=2), None, None) == \
        "Snow (4 cm) until 11 am, then sunny till sunset."


def test_wechselhaft():
    assert prognose.satz(stunden(*"ssccsscc"), None, None) == "Mix of sun and cloud."


def test_drei_abschnitte():
    assert prognose.satz(stunden(*"cccsssscc"), None, None) == \
        "Cloudy until noon, sunny until 4 pm, then cloudy."


def test_fehlende_werte_kein_satz():
    s = stunden(*"ssss")
    s[1]["sonne_s"] = None
    assert prognose.satz(s, None, None) is None
    assert prognose.satz(stunden("s"), None, None) is None


def test_uhrzeiten():
    assert [prognose.uhr(h) for h in (9, 12, 13, 0)] == ["9 am", "noon", "1 pm", "12 am"]


def _open_meteo_tag(datum, sonne_bis=None):
    """Ein Ort mit Stundenwerten für einen Tag: bis `sonne_bis` Uhr bewölkt, danach Sonne."""
    zeiten, sonne = [], []
    start = datetime.combine(datum - timedelta(days=1), datetime.min.time())
    for h in range(48):
        t = start + timedelta(hours=h)
        zeiten.append(t.strftime("%Y-%m-%dT%H:%M"))
        sonne.append(SONNE if t.date() == datum and t.hour > (sonne_bis or 0) else 0)
    n = len(zeiten)
    stunden_ = {"time": zeiten, "sunshine_duration": sonne, "snowfall": [0] * n, "precipitation": [0] * n,
                "wind_gusts_10m": [20] * n}
    taeglich = {"time": [(datum - timedelta(days=1)).isoformat(), datum.isoformat()],
                "sunrise": [None, f"{datum.isoformat()}T08:05"], "sunset": [None, f"{datum.isoformat()}T16:38"]}
    return stunden_, [datetime.fromisoformat(z).replace(tzinfo=WIEN) for z in zeiten], taeglich


def test_zeitraum_liftbeginn_bis_sonnenuntergang():
    tag = date(2026, 12, 19)
    st, zeiten, taeglich = _open_meteo_tag(tag, sonne_bis=11)
    golm = {"saison": {"liftbeginn": "08:15"}}
    p = openmeteo.prognose_auswerten(st, zeiten, taeglich, tag, datetime(2026, 12, 18, 20, tzinfo=WIEN), golm)
    assert p["prognose_von"] == "2026-12-19T09:00:00+01:00"     # erste volle Stunde nach 8:15
    assert p["prognose_bis"] == "2026-12-19T16:00:00+01:00"     # letzte volle Stunde vor 16:38
    assert p["liftbeginn_offiziell"] is True
    assert p["prognose_text"] == "Cloudy until 11 am, then sunny till sunset."


def test_ohne_sonnenuntergang_kein_satz():
    tag = date(2026, 12, 19)
    st, zeiten, _ = _open_meteo_tag(tag)
    p = openmeteo.prognose_auswerten(st, zeiten, None, tag, datetime(2026, 12, 18, 20, tzinfo=WIEN), None)
    assert p["prognose_text"] is None and p["liftbeginn"] == "08:30" and p["liftbeginn_offiziell"] is False


def test_heute_nur_restliche_stunden():
    tag = date(2026, 12, 19)
    st, zeiten, taeglich = _open_meteo_tag(tag, sonne_bis=11)
    p = openmeteo.prognose_auswerten(st, zeiten, taeglich, tag, datetime(2026, 12, 19, 12, 10, tzinfo=WIEN), None)
    assert p["prognose_von"] == "2026-12-19T12:00:00+01:00"
    assert p["prognose_text"] == "Sunny all day."


def test_flocken():
    # Math.max(0, Math.min(4, Math.round(score / 2.5 * 2) / 2))
    assert [ansicht.flocken(s) for s in (0, 0.6, 0.7, 3.1, 3.2, 6.9, 8.6, 10, 12)] == \
        [0, 0, 0.5, 1.0, 1.5, 3.0, 3.5, 4.0, 4.0]
    assert ansicht.flocken(0.625) == 0.5        # genau auf der Hälfte: aufrunden wie Math.round
    assert ansicht.flocken(None) is None


def test_echte_antwort_vom_18_dezember():
    """Open-Meteo-Antwort vom 18.12.2026 1:12 Uhr, mit Sonnenauf- und -untergang."""
    import json
    from pathlib import Path
    wurzel = Path(__file__).resolve().parent.parent
    stamm = json.loads((wurzel / "data" / "gebiete.json").read_text(encoding="utf-8"))
    text = (wurzel / "tests" / "fixtures" / "openmeteo_tageswerte.json").read_text(encoding="utf-8")
    d = openmeteo.lesen({"openmeteo.json": text}, stamm, datetime(2026, 12, 18, 1, 12, tzinfo=WIEN))
    saetze = {(g, t["datum"]): t["prognose_text"] for g, v in d.items() for t in v["wetter"]}
    assert all(s and len(s) <= prognose.MAX_ZEICHEN for s in saetze.values())
    assert saetze[("lech-zuers", "2026-12-19")] == "Cloudy until 11 am, then sunny till sunset."
    assert saetze[("golm", "2026-12-19")] == "Cloudy all day. Gusts 72 km/h."
    assert saetze[("damuels-mellau-faschina", "2026-12-18")] == "Mix of sun and cloud. Gusts 52 km/h."
    golm = d["golm"]["wetter"][1]
    assert (golm["prognose_von"], golm["prognose_bis"]) == ("2026-12-19T09:00:00+01:00", "2026-12-19T16:00:00+01:00")
    assert golm["sonnenuntergang"] == "2026-12-19T16:32:00+01:00"   # Golm liegt weiter westlich als Warth
