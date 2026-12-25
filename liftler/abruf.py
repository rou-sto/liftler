"""Holt alle Quellen, führt sie je Gebiet zusammen und schreibt data/aktuell.json."""

import json
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from . import empfehlung, quellen
from .netz import Abrufer
from .zeit import iso, jetzt

BLOECKE = ["schnee", "messungen", "wetter", "lawine", "lifte", "pisten"]

# Reihenfolge der Quellen, wenn mehrere denselben Block liefern (erste = Hauptquelle)
VORRANG = {
    ("warth-schroecken", "schnee"): ["arlberg_schnee", "bregenzerwald"],
    ("damuels-mellau-faschina", "lifte"): ["damuels", "bregenzerwald"],
}
MIN_ABSTAND = timedelta(minutes=60)
TAGE = (0, 1, 2, 3)  # heute bis überübermorgen; der vierte Tag ist Puffer, falls ein Abruf ausfällt


def _kurzname(modul) -> str:
    return modul.__name__.rsplit(".", 1)[-1]


def quellen_abrufen(abrufer: Abrufer, stamm: dict, abgerufen: datetime, log=print):
    """Liefert ({quelle: {gebiet: {block: wert}}}, [Status je Quelle])."""
    ergebnisse, status = {}, []
    for modul in quellen.ALLE:
        name = _kurzname(modul)
        start = time.monotonic()
        texte, fehler = {}, []
        for url, datei in modul.abrufe(stamm):
            try:
                texte[datei] = abrufer.text(url, datei)
            except Exception as e:  # ein Ausfall stoppt die anderen Quellen nicht
                fehler.append(str(e))
        daten = {}
        if texte:
            try:
                daten = modul.lesen(texte, stamm, abgerufen)
            except Exception as e:
                fehler.append(f"Auswertung fehlgeschlagen: {e}")
        ergebnisse[name] = daten
        status.append({
            "quelle": modul.NAME,
            "ok": bool(daten) and not fehler,
            "teilweise": bool(daten) and bool(fehler),
            "fehler": fehler,
            "dauer_s": round(time.monotonic() - start, 1),
        })
        log(f"  {'OK    ' if daten and not fehler else 'TEILS ' if daten else 'FEHLER'} {modul.NAME}"
            + (f": {'; '.join(fehler)}" if fehler else ""))
    return ergebnisse, status


def _als_veraltet(wert):
    if isinstance(wert, list):
        return [_als_veraltet(w) for w in wert]
    if isinstance(wert, dict):
        return {**wert, "veraltet": True}
    return wert


def zusammenfuehren(ergebnisse: dict, stamm: dict, vorher: dict | None, abgerufen: datetime) -> list[dict]:
    vorher_je_gebiet = {g["id"]: g for g in (vorher or {}).get("gebiete", [])}
    reihenfolge = list(ergebnisse)
    gebiete = []
    for g in stamm["gebiete"]:
        gid = g["id"]
        eintrag = {"id": gid, "name": g["name"]}
        for block in BLOECKE:
            kandidaten = VORRANG.get((gid, block), reihenfolge)
            wert, von = None, None
            for q in kandidaten:
                wert = ergebnisse.get(q, {}).get(gid, {}).get(block)
                if wert is not None:
                    von = q
                    break
            if wert is not None and von != kandidaten[0] and (gid, block) in VORRANG and isinstance(wert, dict):
                wert = {**wert, "ersatzquelle": True}
            if wert is None:
                alt = vorher_je_gebiet.get(gid, {}).get(block)
                if block == "wetter" and alt:
                    alt = [w for w in alt if date.fromisoformat(w["datum"]) >= abgerufen.date()] or None
                wert = _als_veraltet(alt) if alt else None
            eintrag[block] = wert
        # Preise nur aus diesem Abruf, nie der letzte Stand (Entscheidung Rouven 25.12.2026)
        eintrag["tickets"] = next((q[gid]["tickets"] for q in ergebnisse.values()
                                   if q.get(gid, {}).get("tickets")), [])
        gebiete.append(eintrag)
    return gebiete


def zu_frueh(vorher: dict | None, abgerufen: datetime) -> bool:
    if not vorher or not vorher.get("abgerufen"):
        return False
    return abgerufen - datetime.fromisoformat(vorher["abgerufen"]) < MIN_ABSTAND


def ausfuehren(datenordner: Path, offline: Path | None = None, erzwingen: bool = False,
               ausgabe: Path | None = None, log=print) -> dict | None:
    stamm = json.loads((datenordner / "gebiete.json").read_text(encoding="utf-8"))
    ziel = ausgabe or datenordner / "aktuell.json"
    vorher = json.loads(ziel.read_text(encoding="utf-8")) if ziel.exists() else None
    abgerufen = jetzt()

    if not offline and not erzwingen and zu_frueh(vorher, abgerufen):
        log(f"Letzter Abruf {vorher['abgerufen']} ist weniger als eine Stunde her. "
            "Abbruch, um die Quellen zu schonen (mit --erzwingen trotzdem abrufen).")
        return None

    log(f"Abruf {abgerufen.strftime('%d.%m.%Y %H:%M')} ({'Testdaten' if offline else 'live'})")
    ergebnisse, status = quellen_abrufen(Abrufer(offline, log=log), stamm, abgerufen, log)
    gebiete = zusammenfuehren(ergebnisse, stamm, vorher, abgerufen)
    namen = {g["id"]: g["name"] for g in stamm["gebiete"]}
    daten = {
        "abgerufen": iso(abgerufen),
        "zeitzone": "Europe/Vienna",
        "hinweis": ("null heißt: nicht vorhanden oder nicht verlässlich. gemeldet=null heißt: die Quelle "
                    "nennt keine brauchbare Meldezeit. veraltet=true heißt: Quelle ausgefallen, letzter "
                    "gültiger Wert. tickets ohne Eintrag für einen Tag heißt: kein aktueller Preis."),
        "quellen": status,
        "gebiete": gebiete,
        "empfehlung": {
            "gewichte": empfehlung.GEWICHTE,
            "tage": empfehlung.bewerten(gebiete, namen, [
                (abgerufen.date() + timedelta(days=n)).isoformat() for n in TAGE]),
        },
    }
    ziel.write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return daten
