"""Ticketpreise aus den Stammdaten (data/gebiete.json), passend zum Skitag."""

from datetime import date


def _im_zeitraum(tag: date, von: str, bis: str) -> bool:
    return date.fromisoformat(von) <= tag <= date.fromisoformat(bis)


def preis_fuer(gebiet: dict, tag: date) -> dict:
    p = gebiet.get("preise") or {}
    basis = {"datum": tag.isoformat(), "waehrung": p.get("waehrung", "EUR"),
             "person": p.get("person"), "quelle": p.get("quelle") or p.get("shop")}

    if p.get("art") == "dynamisch":
        richt = p.get("richtwert") or {}
        return {**basis, "art": "dynamisch", "tag_ca": richt.get("tag_ab"),
                "richtwert_stand": richt.get("stand"), "shop": p.get("shop"),
                "hinweis": "Preis hängt von Skitag und Buchungszeitpunkt ab, im Shop prüfen"}

    haupt = p.get("hauptsaison") or {}
    erm = p.get("ermaessigt") or {}
    zeitraeume = erm.get("zeitraeume") or []
    if any(_im_zeitraum(tag, von, bis) for von, bis in zeitraeume) and erm.get("tag") is not None:
        return {**basis, "art": "fix, ermäßigt", "tag": erm["tag"],
                "halbtag_ab_12": erm.get("halbtag_ab_12")}

    ergebnis = {**basis, "art": "fix", "tag": haupt.get("tag"),
                "halbtag_ab_12": haupt.get("halbtag_ab_12")}
    if haupt.get("tag_mit_faschina"):
        ergebnis["tag_mit_faschina"] = haupt["tag_mit_faschina"]
    if haupt.get("von") and not _im_zeitraum(tag, haupt["von"], haupt.get("bis", "2999-12-31")):
        ergebnis["hinweis"] = "außerhalb der Hauptsaison; ermäßigter Preis möglich, Betrag nicht bestätigt"
    return ergebnis
