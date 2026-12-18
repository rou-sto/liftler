"""Macht aus data/aktuell.json die Datei web/daten.js, die die Seite liest.

Die Seite ist auf Englisch (Entscheidung Rouven). Hier wird nur umgerechnet und übersetzt,
nichts geschätzt: Fehlt ein Wert, steht None (in der Seite als "n/a").

Annahmen, die Rouven am 17.12.2026 als Startwerte bestätigt hat (nach ein paar Tagen prüfen):
- Bewertung 0 bis 10 = Punkte aus empfehlung.py geteilt durch 10
- Schneelage für das Bild: SCHNEELAGE unten
- Warnungen: WARN_BOEEN_KMH, WARN_LIFTE_ANTEIL

Bestätigt am 17.12.2026 (Design V1.1): Flocken 0 bis 4 in halben Schritten aus der Bewertung,
siehe flocken().
"""

import json
import math
from datetime import datetime
from pathlib import Path

from .werte import _zustand
from .zeit import WIEN

# Schneelage 3 = gut, 2 = mittel, 1 = schlecht: (Berg ab cm, oder Neuschnee ab cm)
SCHNEELAGE = {3: (130, 15), 2: (90, 5)}
WARN_BOEEN_KMH = 35
WARN_LIFTE_ANTEIL = 0.6

# Kurzname und Region je Gebiet
GEBIET = {
    "warth-schroecken": ("Warth", "Arlberg"),
    "damuels-mellau-faschina": ("Damüls", "Bregenzerwald"),
    "silvretta-montafon": ("Silvretta", "Montafon"),
    "golm": ("Golm", "Montafon"),
    "lech-zuers": ("Lech", "Arlberg"),
}

WETTER = {"sonnig": "sun", "teils sonnig": "partly", "bewölkt": "cloud", "Schneefall": "snow", "Regen": "rain"}

ZUSTAND = {"pulver": "powder", "griffig": "grippy", "hart": "hard", "firn": "spring snow",
           "nass": "wet", "eisig": "icy", "sulzig": "slushy", "kunstschnee": "machine-made",
           "pulverschnee": "powder", "schneebedeckt": "snow-covered"}

QUELLEN_EN = {"Open-Meteo": "Weather (Open-Meteo, GeoSphere)", "Messstationen": "Weather stations",
              "Lawinenwarndienst": "Avalanche report", "Ski Arlberg Schneebericht": "Ski Arlberg snow report",
              "Ski Arlberg Lifte und Pisten": "Ski Arlberg lifts and slopes",
              "Bregenzerwald Schneebericht": "Bregenzerwald snow report", "Damüls-Mellau": "Damüls-Mellau",
              "Silvretta Montafon": "Silvretta Montafon", "Golm": "Golm"}


def _zeit(iso_text: str | None) -> str | None:
    if not iso_text:
        return None
    return datetime.fromisoformat(iso_text).astimezone(WIEN).isoformat(timespec="minutes")


FARBEN_EN = {"blau": "blue", "rot": "red", "schwarz": "black"}


def flocken(score: float | None) -> float | None:
    """Bewertung 0 bis 10 -> 0 bis 4 Flocken in halben Schritten.

    Wie im Design: Math.max(0, Math.min(4, Math.round(score / 2.5 * 2) / 2)).
    Math.round rundet .5 immer auf, Pythons round() nicht, deshalb floor(x + 0.5).
    """
    if score is None:
        return None
    return max(0.0, min(4.0, math.floor(score / 2.5 * 2 + 0.5) / 2))


def _zustand_en(text: str | None) -> str | None:
    text = _zustand(text)
    if not text:
        return None
    teile = [t.strip() for t in text.replace(",", "/").split("/") if t.strip()]
    return " / ".join(ZUSTAND.get(t.lower(), t) for t in teile)


def _r(x, n=0):
    if x is None:
        return None
    return round(x) if n == 0 else round(x, n)


def schneelage(berg_cm, fresh_cm) -> int | None:
    if berg_cm is None and fresh_cm is None:
        return None
    for stufe in (3, 2):
        ab_berg, ab_neu = SCHNEELAGE[stufe]
        if (berg_cm or 0) >= ab_berg or (fresh_cm or 0) >= ab_neu:
            return stufe
    return 1


def _berg(g) -> tuple[int | None, str | None]:
    s = g.get("schnee") or {}
    if s.get("berg_cm") is not None:
        return s["berg_cm"], "reported"
    mess = [m["schnee_cm"] for m in g.get("messungen") or [] if m.get("schnee_cm") is not None]
    if mess:
        return max(mess), "station"
    return None, None


def _preis(t: dict | None) -> dict:
    if not t:
        return {"day": None, "half": None, "kind": None, "note": None, "url": None}
    if t.get("art") == "dynamisch":
        return {"day": t.get("tag_ca"), "half": None, "kind": "dynamic",
                "note": "dynamic price, check the shop", "url": t.get("shop") or t.get("quelle")}
    note = None
    if t.get("hinweis"):
        note = "before main season, a lower price is possible (not confirmed)"
    elif "ermäßigt" in (t.get("art") or ""):
        note = "reduced early-season price"
    return {"day": t.get("tag"), "half": t.get("halbtag_ab_12"), "kind": "fixed", "note": note,
            "url": t.get("quelle")}


def _zaehler(b: dict | None, abgerufen: str) -> dict | None:
    if not b:
        return None
    farben = b.get("farben")
    return {"open": b.get("offen"), "total": b.get("gesamt"), "open_km": b.get("offen_km"),
            "total_km": b.get("gesamt_km"),
            "by_color": {FARBEN_EN[f]: {"open": w.get("offen"), "total": w.get("gesamt")}
                         for f, w in farben.items()} if farben else None,
            "color_source": b.get("farben_quelle"),
            "without_ski_routes": bool(b.get("ohne_skirouten")),
            "source": b.get("quelle"),
            "time": _zeit(b.get("gemeldet") or b.get("abgerufen") or abgerufen),
            "time_kind": "reported" if b.get("gemeldet") else "fetched",
            "stale": bool(b.get("veraltet"))}


def _lawine(lw: dict | None) -> str | None:
    if not lw or not lw.get("stufen"):
        return None
    teile = []
    for s in lw["stufen"]:
        bereich = (s.get("bereich") or "").replace("alle Höhen", "all elevations")
        bereich = bereich.replace("unter", "below").replace("über", "above")
        teile.append(f"{s['stufe']} {bereich}".strip())
    return " · ".join(teile)


def _teil(eintrag: dict, name: str) -> dict | None:
    return next((t for t in eintrag.get("teile", []) if t["teil"] == name), None)


def gebiet_tag(g: dict, eintrag: dict, tag_index: int, datum: str) -> dict:
    """Werte eines Gebiets für einen Tag, so wie die Karte sie zeigt."""
    w = next((x for x in g.get("wetter") or [] if x["datum"] == datum), None)
    berg, berg_von = _berg(g)
    s = g.get("schnee") or {}

    gemeldet = s.get("neuschnee_cm")
    prognose = (w or {}).get("neuschnee_bis_9uhr_cm")
    if gemeldet is None and prognose is None:
        fresh = None
    else:
        # gemeldet + vorhergesagt vom Abruf bis 9 Uhr des Skitags (in der Punkte-Rechnung
        # zählt der gemeldete Teil übermorgen nur halb, angezeigt wird die echte Summe)
        fresh = round((gemeldet or 0) + (prognose or 0))

    lifte = g.get("lifte") or {}
    warnungen = []
    boeen = (w or {}).get("boeen_max_kmh")
    if boeen is not None and boeen >= WARN_BOEEN_KMH:
        warnungen.append(f"Gusts {round(boeen)} km/h")
    if lifte.get("offen") is not None and lifte.get("gesamt"):
        if lifte["offen"] / lifte["gesamt"] < WARN_LIFTE_ANTEIL:
            warnungen.append(f"{lifte['offen']} of {lifte['gesamt']} lifts")
    if _teil(eintrag, "regen"):
        warnungen.append("Rain possible")
    veraltet = eintrag.get("veraltete_daten") or []
    if veraltet:
        namen = {"schnee": "snow", "pisten": "slopes", "wetter": "weather"}
        warnungen.append("Old data: " + ", ".join(namen.get(v, v) for v in veraltet))

    teile = {}
    for name, en in (("schnee_berg", "snow"), ("neuschnee", "fresh"), ("sonne", "sun"),
                     ("wind", "wind"), ("pisten", "slopes"), ("regen", "rain")):
        t = _teil(eintrag, name)
        if t:
            teile[en] = {"points": t["punkte"], "max": t["max"], "missing": bool(t.get("fehlt"))}

    score = eintrag["punkte"] / 10
    return {
        "rank": eintrag["platz"],
        "score": round(score, 1),
        "flakes": flocken(score),
        "mountain_cm": berg,
        "mountain_from": berg_von,
        "valley_cm": s.get("tal_cm"),
        "fresh_cm": fresh,
        "level": schneelage(berg, fresh),
        "slopes": _zustand_en(s.get("zustand")),
        "wx": WETTER.get((w or {}).get("symbol")),
        "temp_max": _r((w or {}).get("temp_max_c")),
        "temp_min": _r((w or {}).get("temp_min_c")),
        "sun_h": _r((w or {}).get("sonne_h"), 1),
        "gusts_kmh": _r(boeen),
        "snowfall_cm": _r((w or {}).get("schneefall_tag_cm")),
        "weather_stale": bool((w or {}).get("veraltet")),
        "forecast_text": (w or {}).get("prognose_text"),
        "forecast_from": _zeit((w or {}).get("prognose_von")),
        "forecast_to": _zeit((w or {}).get("prognose_bis")),
        "forecast_source": (w or {}).get("quelle") if (w or {}).get("prognose_text") else None,
        "forecast_fetched": _zeit((w or {}).get("abgerufen")) if (w or {}).get("prognose_text") else None,
        "sunset": _zeit((w or {}).get("sonnenuntergang")),
        "price": _preis(next((t for t in g.get("tickets") or [] if t.get("datum") == datum), None)),
        "alerts": warnungen,
        "parts": teile,
    }


def links(stamm_gebiet: dict | None) -> dict:
    """Links eines Gebiets aus data/gebiete.json ("links"), so wie die Seite sie braucht.

    Webcam = die als Favorit markierte. Einstiege führen nur zum Ziel (Google Maps, Koordinate).
    Fehlt etwas, steht None oder eine leere Liste: die Seite blendet den Link dann aus.
    """
    roh = (stamm_gebiet or {}).get("links") or {}
    cams = roh.get("webcams") or []
    cam = next((c for c in cams if c.get("favorit")), cams[0] if cams else None)
    return {
        "website": (roh.get("website") or {}).get("url"),
        "map": (roh.get("pistenkarte") or {}).get("url"),
        "webcam": (cam or {}).get("url"),
        "webcam_title": (cam or {}).get("titel"),
        "entries": [{"label": f"{e['ort']} · {e['station']}", "target": e.get("ziel"), "maps": e["maps"]}
                    for e in roh.get("einstiege") or [] if e.get("maps")],
    }


def bauen(daten: dict, stamm: dict | None = None) -> dict:
    """stamm: Inhalt von data/gebiete.json, für die Links. Ohne stamm bleiben die Links leer."""
    abgerufen = daten["abgerufen"]
    tage = daten["empfehlung"]["tage"]
    stamm_je_id = {g["id"]: g for g in (stamm or {}).get("gebiete", [])}
    gebiete = []
    for g in daten["gebiete"]:
        kurz, region = GEBIET.get(g["id"], (g["name"], ""))
        s = g.get("schnee") or {}
        gebiete.append({
            "id": g["id"],
            "name": g["name"],
            "short": kurz,
            "region": region,
            "links": links(stamm_je_id.get(g["id"])),
            "snow_source": s.get("quelle"),
            "snow_time": _zeit(s.get("gemeldet")),
            "snow_stale": bool(s.get("veraltet")),
            "lifts": _zaehler(g.get("lifte"), abgerufen),
            "pistes": _zaehler(g.get("pisten"), abgerufen),
            "avalanche": _lawine(g.get("lawine")),
            "days": {},
        })
    je_id = {x["id"]: x for x in gebiete}
    roh = {g["id"]: g for g in daten["gebiete"]}
    for i, tag in enumerate(tage):
        for eintrag in tag["rangliste"]:
            je_id[eintrag["id"]]["days"][tag["datum"]] = gebiet_tag(roh[eintrag["id"]], eintrag, i, tag["datum"])
    return {
        "fetched": _zeit(abgerufen),
        "days": [{"date": t["datum"], "close": t["knapp"]} for t in tage],
        "areas": gebiete,
        "sources": [{"name": QUELLEN_EN.get(q["quelle"], q["quelle"]), "ok": q["ok"]} for q in daten["quellen"]],
    }


def schreiben(daten: dict, ziel: Path, stamm: dict | None = None) -> Path:
    ansicht = bauen(daten, stamm)
    text = ("// Erzeugt von python3 -m liftler aus data/aktuell.json. Nicht von Hand ändern.\n"
            "window.LIFTLER = " + json.dumps(ansicht, ensure_ascii=False, indent=1) + ";\n")
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(text, encoding="utf-8")
    return ziel
