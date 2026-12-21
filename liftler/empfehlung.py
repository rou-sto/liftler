"""Einfache Gesamtempfehlung je Tag: 'bester Schnee' = viel Schnee, frischer Neuschnee, gutes Wetter.

Die Punkte sind ein Vorschlag. Gewichte und Grenzen stehen oben in GEWICHTE und können
geändert werden. Fehlt ein Wert, gibt es die halben Punkte für diesen Teil und einen Hinweis.
"""

GEWICHTE = {
    "schnee_berg": 30,   # volle Punkte ab SCHNEE_VOLL_CM am Berg
    "neuschnee": 25,     # volle Punkte ab NEUSCHNEE_VOLL_CM frisch
    "sonne": 20,         # volle Punkte bei 8 Sonnenstunden zwischen 9 und 16 Uhr
    "wind": 10,          # volle Punkte bei Böen unter WIND_GUT_KMH
    "pisten": 15,        # Anteil offener Pisten
}
SCHNEE_VOLL_CM = 150
NEUSCHNEE_VOLL_CM = 20
WIND_GUT_KMH = 40
WIND_SCHLECHT_KMH = 60
REGEN_ABZUG = 10


def _teil(name, wert, punkte, text, fehlt=False):
    return {"teil": name, "wert": wert, "punkte": round(punkte, 1), "max": GEWICHTE.get(name),
            "text": text, **({"fehlt": True} if fehlt else {})}


def _schnee_berg(g):
    s = g.get("schnee") or {}
    berg = s.get("berg_cm")
    if berg is None:
        mess = [m["schnee_cm"] for m in g.get("messungen", []) if m.get("schnee_cm") is not None]
        if mess:
            berg = max(mess)
            return _teil("schnee_berg", berg, min(berg / SCHNEE_VOLL_CM, 1) * GEWICHTE["schnee_berg"],
                         f"{berg} cm laut Messstation (kein Wert vom Skigebiet)")
        return _teil("schnee_berg", None, GEWICHTE["schnee_berg"] / 2, "Schneehöhe Berg unbekannt", True)
    return _teil("schnee_berg", berg, min(berg / SCHNEE_VOLL_CM, 1) * GEWICHTE["schnee_berg"],
                 f"{berg} cm am Berg")


def _neuschnee(g, tag_index, wetter):
    gemeldet = (g.get("schnee") or {}).get("neuschnee_cm") or 0
    # gemeldeter Neuschnee zählt heute und morgen voll, ab übermorgen nur noch halb
    gemeldet_zaehlt = gemeldet if tag_index <= 1 else gemeldet / 2
    prognose = (wetter or {}).get("neuschnee_bis_9uhr_cm") or 0
    summe = gemeldet_zaehlt + prognose
    teile = []
    if gemeldet:
        teile.append(f"{gemeldet} cm gemeldet")
    if prognose >= 0.5:
        teile.append(f"{prognose:.0f} cm bis 9 Uhr vorhergesagt")
    text = ", ".join(teile) if teile else "kein frischer Neuschnee"
    return _teil("neuschnee", round(summe, 1), min(summe / NEUSCHNEE_VOLL_CM, 1) * GEWICHTE["neuschnee"], text)


def _sonne(wetter):
    sonne = (wetter or {}).get("sonne_h")
    if sonne is None:
        return _teil("sonne", None, GEWICHTE["sonne"] / 2, "Sonnenstunden unbekannt", True)
    return _teil("sonne", sonne, min(sonne / 8, 1) * GEWICHTE["sonne"], f"{sonne:.1f} h Sonne")


def _wind(wetter):
    boeen = (wetter or {}).get("boeen_max_kmh")
    if boeen is None:
        return _teil("wind", None, GEWICHTE["wind"] / 2, "Wind unbekannt", True)
    if boeen < WIND_GUT_KMH:
        p, t = GEWICHTE["wind"], "wenig Wind"
    elif boeen < WIND_SCHLECHT_KMH:
        p, t = GEWICHTE["wind"] / 2, f"Böen bis {boeen:.0f} km/h"
    else:
        p, t = 0, f"starke Böen bis {boeen:.0f} km/h"
    return _teil("wind", boeen, p, t)


def _pisten(g):
    p = g.get("pisten") or {}
    if p.get("offen") is not None and p.get("gesamt"):
        anteil = p["offen"] / p["gesamt"]
        return _teil("pisten", round(anteil, 2), anteil * GEWICHTE["pisten"],
                     f"{p['offen']} von {p['gesamt']} Pisten offen (letzter Stand)")
    if p.get("offen_km") is not None and p.get("gesamt_km"):
        anteil = p["offen_km"] / p["gesamt_km"]
        return _teil("pisten", round(anteil, 2), anteil * GEWICHTE["pisten"],
                     f"{p['offen_km']} von {p['gesamt_km']} km offen (letzter Stand)")
    return _teil("pisten", None, GEWICHTE["pisten"] / 2, "Anteil offener Pisten unbekannt", True)


def _regen(wetter):
    w = wetter or {}
    regen = (w.get("niederschlag_tag_mm") or 0) - (w.get("schneefall_tag_cm") or 0) * 0.7
    if regen >= 1 and (w.get("temp_max_c") or 0) > 1:
        return {"teil": "regen", "wert": round(regen, 1), "punkte": -REGEN_ABZUG, "max": 0,
                "text": "Regen möglich"}
    return None


def bewerten(gebiete: list[dict], namen: dict[str, str], tage: list[str]) -> list[dict]:
    """tage: ISO-Daten, ab heute (heute, morgen, übermorgen). Fehlt das Wetter, gibt es halbe Punkte."""
    if not gebiete:
        return []
    ergebnis = []
    for i, datum in enumerate(tage):
        reihe = []
        for g in gebiete:
            wetter = next((w for w in g.get("wetter") or [] if w["datum"] == datum), None)
            teile = [_schnee_berg(g), _neuschnee(g, i, wetter), _sonne(wetter), _wind(wetter), _pisten(g)]
            regen = _regen(wetter)
            if regen:
                teile.append(regen)
            punkte = max(0.0, sum(t["punkte"] for t in teile))
            veraltet = [k for k in ("schnee", "pisten") if (g.get(k) or {}).get("veraltet")]
            if wetter and wetter.get("veraltet"):
                veraltet.append("wetter")
            reihe.append({
                "id": g["id"],
                "name": namen.get(g["id"], g["id"]),
                "punkte": round(punkte),
                "kurz": ", ".join(t["text"] for t in teile if t["teil"] in ("schnee_berg", "neuschnee", "sonne")),
                "teile": teile,
                **({"veraltete_daten": veraltet} if veraltet else {}),
            })
        reihe.sort(key=lambda r: -r["punkte"])
        for platz, r in enumerate(reihe, 1):
            r["platz"] = platz
        knapp = len(reihe) > 1 and reihe[0]["punkte"] - reihe[1]["punkte"] <= 3
        ergebnis.append({
            "datum": datum,
            "art": "Vorschlag, berechnet",
            "beste": reihe[0]["name"],
            "knapp": knapp,
            "rangliste": reihe,
        })
    return ergebnis
