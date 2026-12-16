"""Zeit-Hilfen. Alles wird in Europe/Vienna gespeichert und angezeigt."""

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

WIEN = ZoneInfo("Europe/Vienna")

WOCHENTAGE = ["montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag", "sonntag"]


def jetzt() -> datetime:
    return datetime.now(WIEN).replace(microsecond=0)


def iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None


def aus_utc(text: str) -> datetime:
    """'2026-12-16T00:30:00.000Z' -> Wiener Zeit."""
    dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(WIEN).replace(microsecond=0)


def lokal(dt: datetime) -> datetime:
    """Zeit ohne Zeitzone als Wiener Zeit lesen."""
    return dt.replace(tzinfo=WIEN) if dt.tzinfo is None else dt.astimezone(WIEN)


def deutsches_datum(text: str) -> datetime | None:
    """'15.12.2026 17:03' oder '15.12.2026' -> Wiener Zeit."""
    text = text.strip()
    for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%Y"):
        try:
            return lokal(datetime.strptime(text, fmt))
        except ValueError:
            pass
    return None


def wochentag_zu_datum(name: str, bezug: date) -> date | None:
    """'Montag' -> das letzte Datum mit diesem Wochentag, höchstens 6 Tage vor dem Bezug."""
    name = name.strip().lower()
    if name in ("heute",):
        return bezug
    if name in ("gestern",):
        return bezug - timedelta(days=1)
    if name not in WOCHENTAGE:
        return None
    diff = (bezug.weekday() - WOCHENTAGE.index(name)) % 7
    return bezug - timedelta(days=diff)
