"""Abruf aus dem Netz: Wiederholungen, Pausen, robots.txt.

Im Testmodus (offline) liest der Abrufer gespeicherte Antworten aus einem Ordner,
statt die Websites zu belasten.
"""

import time
import urllib.error
import urllib.request
import urllib.robotparser
from pathlib import Path
from urllib.parse import urlsplit

USER_AGENT = "Liftler/0.1 (private Ski-App fuer zwei Personen, nicht kommerziell)"
TIMEOUT_S = 40
VERSUCHE = 4
PAUSEN_S = [3, 10, 30]          # Wartezeit vor dem 2., 3. und 4. Versuch
PAUSE_GLEICHE_SITE_S = 2        # Abstand zwischen Anfragen an dieselbe Website

# Dokumentierte Schnittstellen, die ausdrücklich für Abrufe durch Programme angeboten werden.
# api.open-meteo.com sperrt in robots.txt alles; Rouven hat am 16.12.2026 entschieden,
# Open-Meteo trotzdem zu nutzen, weil robots.txt sich an Crawler richtet.
AUSNAHMEN_ROBOTS = {"api.open-meteo.com"}


class AbrufFehler(Exception):
    pass


class Abrufer:
    def __init__(self, offline_ordner: Path | None = None, log=print):
        self.offline = Path(offline_ordner) if offline_ordner else None
        self.log = log
        self._letzte_anfrage: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}

    def text(self, url: str, name: str) -> str:
        """Liefert den Inhalt als Text. `name` ist der Dateiname im Offline-Ordner."""
        if self.offline:
            pfad = self.offline / name
            if not pfad.exists():
                raise AbrufFehler(f"keine gespeicherte Antwort {name}")
            return pfad.read_text(encoding="utf-8")
        return self._mit_wiederholung(url)

    def _erlaubt(self, url: str) -> bool:
        teile = urlsplit(url)
        host = teile.netloc
        if host in AUSNAHMEN_ROBOTS:
            return True
        if host not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                inhalt = self._hole(f"{teile.scheme}://{host}/robots.txt")
                rp.parse(inhalt.splitlines())
            except Exception:
                rp = None  # keine robots.txt lesbar: wie üblich als erlaubt werten
            self._robots[host] = rp
        rp = self._robots[host]
        return True if rp is None else rp.can_fetch(USER_AGENT, url)

    def _mit_wiederholung(self, url: str) -> str:
        if not self._erlaubt(url):
            raise AbrufFehler(f"robots.txt erlaubt {url} nicht")
        fehler = None
        for versuch in range(VERSUCHE):
            if versuch:
                pause = PAUSEN_S[min(versuch - 1, len(PAUSEN_S) - 1)]
                self.log(f"    Versuch {versuch + 1} in {pause} s ({fehler})")
                time.sleep(pause)
            try:
                return self._hole(url)
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
                fehler = e
                if isinstance(e, urllib.error.HTTPError) and 400 <= e.code < 500 and e.code != 429:
                    break  # Fehler wie 404 wird durch Wiederholen nicht besser
        raise AbrufFehler(f"{url}: {fehler}")

    def _hole(self, url: str) -> str:
        host = urlsplit(url).netloc
        seit = time.monotonic() - self._letzte_anfrage.get(host, -1e9)
        if seit < PAUSE_GLEICHE_SITE_S:
            time.sleep(PAUSE_GLEICHE_SITE_S - seit)
        anfrage = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(anfrage, timeout=TIMEOUT_S) as antwort:
                roh = antwort.read()
                zeichensatz = antwort.headers.get_content_charset() or "utf-8"
        finally:
            self._letzte_anfrage[host] = time.monotonic()
        return roh.decode(zeichensatz, errors="replace")
