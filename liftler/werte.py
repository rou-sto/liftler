"""Gemeinsame Bausteine für Werte: Zahlen lesen, Plausibilität, Neuschnee-Regel."""

import re
from datetime import date, datetime

from .zeit import iso

GEMELDET = "vom Skigebiet gemeldet"
GEMESSEN = "gemessen"
PROGNOSE = "Prognose"
GESCHAETZT = "geschätzt"

MAX_SCHNEE_CM = 800


def zahl(text: str | None) -> float | None:
    """'115 cm' -> 115, 'Keine Meldung' -> None."""
    if text is None:
        return None
    m = re.search(r"-?\d+(?:[.,]\d+)?", text)
    return float(m.group(0).replace(",", ".")) if m else None


def ganzzahl(text: str | None) -> int | None:
    z = zahl(text)
    return None if z is None else int(round(z))


def von_gesamt(text: str | None) -> tuple[int | None, int | None]:
    """'17 von 28' -> (17, 28)."""
    if not text:
        return None, None
    m = re.search(r"(\d+)\s*von\s*(\d+)", text)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def _zustand(text) -> str | None:
    """Pistenzustand; 'Keine Meldung' oder leer heißt: unbekannt."""
    if not isinstance(text, str) or not text.strip() or text.strip().lower() == "keine meldung":
        return None
    return text.strip()


def schnee_block(*, berg, tal, neuschnee, letzter_schneefall: date | None, zustand,
                 quelle, url, gemeldet: datetime | None, abgerufen: datetime,
                 bezugstag: date | None = None) -> dict:
    """Baut den Schnee-Block mit Plausibilitätsprüfung.

    Neuschnee wird nur übernommen, wenn der letzte Schneefall höchstens einen Tag
    vor dem Bezugstag liegt (siehe Falle Silvretta in docs/datenquellen.md).
    """
    hinweise = []
    berg = ganzzahl(berg) if isinstance(berg, str) else berg
    tal = ganzzahl(tal) if isinstance(tal, str) else tal
    neuschnee = ganzzahl(neuschnee) if isinstance(neuschnee, str) else neuschnee

    for name, wert in (("Berg", berg), ("Tal", tal)):
        if wert is not None and not (0 <= wert <= MAX_SCHNEE_CM):
            hinweise.append(f"Schneehöhe {name} {wert} cm unplausibel, verworfen")
    if berg is not None and not (0 <= berg <= MAX_SCHNEE_CM):
        berg = None
    if tal is not None and not (0 <= tal <= MAX_SCHNEE_CM):
        tal = None
    if berg is not None and tal is not None and berg < tal:
        hinweise.append(f"Berg ({berg} cm) kleiner als Tal ({tal} cm), beide verworfen")
        berg = tal = None

    bezug = bezugstag or (gemeldet or abgerufen).date()
    if neuschnee:  # 0 cm bleibt 0, dafür braucht es kein Datum
        if letzter_schneefall is None:
            hinweise.append(f"Neuschnee {neuschnee} cm ohne Datum des letzten Schneefalls, verworfen")
            neuschnee = None
        elif (bezug - letzter_schneefall).days > 1:
            hinweise.append(
                f"gemeldeter Neuschnee {neuschnee} cm verworfen, letzter Schneefall "
                f"{letzter_schneefall.isoformat()} liegt mehr als einen Tag zurück")
            neuschnee = None

    return {
        "berg_cm": berg,
        "tal_cm": tal,
        "neuschnee_cm": neuschnee,
        "letzter_schneefall": letzter_schneefall.isoformat() if letzter_schneefall else None,
        "zustand": _zustand(zustand),
        "art": GEMELDET,
        "quelle": quelle,
        "url": url,
        "gemeldet": iso(gemeldet),
        "abgerufen": iso(abgerufen),
        "veraltet": False,
        "hinweise": hinweise,
    }


def zaehler_block(*, offen, gesamt, quelle, url, gemeldet: datetime | None, abgerufen: datetime,
                  offen_km=None, gesamt_km=None, hinweis: str | None = None) -> dict:
    block = {
        "offen": offen,
        "gesamt": gesamt,
        "quelle": quelle,
        "url": url,
        "gemeldet": iso(gemeldet),
        "abgerufen": iso(abgerufen),
        "veraltet": False,
    }
    if offen_km is not None or gesamt_km is not None:
        block["offen_km"] = offen_km
        block["gesamt_km"] = gesamt_km
    if hinweis:
        block["hinweis"] = hinweis
    return block


FARBEN = ("blau", "rot", "schwarz")


def farben_zaehlen(eintraege) -> dict:
    """[(farbe, offen?), ...] -> {"blau": {"offen": n, "gesamt": n}, "rot": ..., "schwarz": ...}.

    Farben, die die Quelle gar nicht nennt, bleiben mit 0 von 0 stehen: das Gebiet hat dann
    keine Piste dieser Farbe in der Liste. Fehlt die ganze Liste, gibt es keinen Block (None).
    """
    zaehler = {f: {"offen": 0, "gesamt": 0} for f in FARBEN}
    for farbe, offen in eintraege:
        zaehler[farbe]["gesamt"] += 1
        if offen:
            zaehler[farbe]["offen"] += 1
    return zaehler


def pisten_block(farben: dict, *, quelle, url, gemeldet: datetime | None, abgerufen: datetime,
                 offen_km=None, gesamt_km=None, hinweis: str | None = None,
                 farben_quelle: str | None = None) -> dict:
    """Pisten-Block mit offen/gesamt als Summe der drei Farben (ohne Skirouten)."""
    block = zaehler_block(
        offen=sum(f["offen"] for f in farben.values()),
        gesamt=sum(f["gesamt"] for f in farben.values()),
        quelle=quelle, url=url, gemeldet=gemeldet, abgerufen=abgerufen,
        offen_km=offen_km, gesamt_km=gesamt_km, hinweis=hinweis)
    block["farben"] = farben
    block["ohne_skirouten"] = True
    if farben_quelle:
        block["farben_quelle"] = farben_quelle
    return block


def meldezeit_pruefen(gemeldet: datetime | None, abgerufen: datetime) -> tuple[datetime | None, str | None]:
    """Eine Meldezeit in der Zukunft ist keine echte Meldezeit."""
    if gemeldet and gemeldet > abgerufen:
        return None, (f"angegebene Zeit {gemeldet.strftime('%d.%m. %H:%M')} liegt nach dem Abruf, "
                      "vermutlich eine Plan-Uhrzeit; nicht als Meldezeit verwendet")
    return gemeldet, None
