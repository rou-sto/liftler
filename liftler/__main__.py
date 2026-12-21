"""Aufruf: python -m liftler [--erzwingen] [--testdaten] [--nur-seite]"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

import json

from . import ansicht
from .abruf import ausfuehren
from .zeit import jetzt

WURZEL = Path(__file__).resolve().parent.parent


def _alter(zeit: str | None, bezug: datetime) -> str:
    if not zeit:
        return "ohne Zeit"
    minuten = int((bezug - datetime.fromisoformat(zeit)).total_seconds() // 60)
    if minuten < 60:
        return f"{minuten} min alt"
    if minuten < 48 * 60:
        return f"{minuten // 60} h alt"
    return f"{minuten // 1440} Tage alt"


def uebersicht(daten: dict) -> str:
    bezug = datetime.fromisoformat(daten["abgerufen"])
    z = ["", "Übersicht je Gebiet"]
    for g in daten["gebiete"]:
        z.append(f"\n{g['name']}")
        s = g.get("schnee")
        if s:
            alt = " VERALTET" if s.get("veraltet") else ""
            ers = " (Ersatzquelle)" if s.get("ersatzquelle") else ""
            z.append(f"  Schnee: Berg {s['berg_cm']} cm, Tal {s['tal_cm']} cm, Neuschnee {s['neuschnee_cm']}, "
                     f"{s['zustand'] or 'Zustand unbekannt'} | {s['quelle']}{ers}, gemeldet: "
                     f"{_alter(s.get('gemeldet'), bezug)}{alt}")
            for h in s.get("hinweise", []):
                z.append(f"    Hinweis: {h}")
        else:
            z.append("  Schnee: keine Daten")
        for m in g.get("messungen") or []:
            if m.get("fehlt"):
                z.append(f"  Station {m['station']}: nicht gefunden")
            else:
                z.append(f"  Station {m['station']}: {m['schnee_cm']} cm, {m['temperatur_c']} °C, "
                         f"{_alter(m.get('gemessen'), bezug)}")
        for art in ("lifte", "pisten"):
            b = g.get(art)
            if b:
                km = f", {b['offen_km']} km offen" if b.get("offen_km") is not None else ""
                z.append(f"  {art.capitalize()}: {b['offen']} von {b['gesamt']}{km} | {b['quelle']}, "
                         f"gemeldet: {_alter(b.get('gemeldet'), bezug)}{' VERALTET' if b.get('veraltet') else ''}")
        for w in g.get("wetter") or []:
            z.append(f"  Wetter {w['datum']}: {w['temp_min_c']} bis {w['temp_max_c']} °C, "
                     f"{w['sonne_h']} h Sonne, Böen {w['boeen_max_kmh']} km/h, "
                     f"{w.get('symbol')}{' VERALTET' if w.get('veraltet') else ''}")
        lw = g.get("lawine")
        if lw:
            z.append("  Lawine: " + ", ".join(f"{x['stufe']} {x['bereich']}" for x in lw["stufen"]))
    z.append("\nEmpfehlung (Vorschlag)")
    for tag in daten["empfehlung"]["tage"]:
        reihe = ", ".join(f"{r['name']} {r['punkte']}" for r in tag["rangliste"])
        z.append(f"  {tag['datum']}: {reihe}{'  (knapp)' if tag['knapp'] else ''}")
    return "\n".join(z)


ZU_FRUEH = 3  # letzter Abruf unter 1 Stunde her, nichts abgerufen (1 bleibt für Abstürze)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="liftler", description="Holt Schnee, Wetter, Lifte und Preise.")
    p.add_argument("--erzwingen", action="store_true", help="auch abrufen, wenn der letzte Abruf jünger als 1 h ist")
    p.add_argument("--testdaten", action="store_true",
                   help="gespeicherte Antworten aus tests/fixtures statt Internet; schreibt data/test-aktuell.json")
    p.add_argument("--nur-seite", action="store_true",
                   help="nichts abrufen, nur web/daten.js aus data/aktuell.json neu schreiben")
    a = p.parse_args(argv)
    daten_ordner = WURZEL / "data"
    seite = WURZEL / "web" / "daten.js"
    stamm = json.loads((daten_ordner / "gebiete.json").read_text(encoding="utf-8"))
    if a.nur_seite:
        daten = json.loads((daten_ordner / "aktuell.json").read_text(encoding="utf-8"))
        print(f"{ansicht.schreiben(daten, seite, stamm)} geschrieben (Daten vom {daten['abgerufen']}).")
        return 0
    if a.testdaten:
        daten = ausfuehren(daten_ordner, offline=WURZEL / "tests" / "fixtures",
                           ausgabe=daten_ordner / "test-aktuell.json")
    else:
        daten = ausfuehren(daten_ordner, erzwingen=a.erzwingen)
    if daten is None:
        return ZU_FRUEH
    if not a.testdaten:
        ansicht.schreiben(daten, seite, stamm)
    print(uebersicht(daten))
    fehler = [q for q in daten["quellen"] if not q["ok"]]
    print(f"\n{len(daten['quellen']) - len(fehler)} von {len(daten['quellen'])} Quellen ok. "
          f"Fertig um {jetzt().strftime('%H:%M')}.")
    return 0 if not fehler else 2


if __name__ == "__main__":
    sys.exit(main())
