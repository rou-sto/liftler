"""Je Quelle ein Modul.

Jedes Modul hat:
- NAME: kurzer Name der Quelle
- ABRUFE: Liste aus (Adresse, Dateiname der gespeicherten Testantwort)
- lesen(texte, stamm, abgerufen): wandelt die abgerufenen Texte in Blöcke je Gebiet um,
  {gebiet_id: {block_name: block}}. Wirft eine Ausnahme, wenn die Seite unerwartet aussieht.
"""

from .. import preise
from . import arlberg_live, arlberg_schnee, bregenzerwald, damuels, golm, lawine, openmeteo, silvretta, stationen

ALLE = [openmeteo, stationen, lawine, arlberg_schnee, arlberg_live, bregenzerwald, damuels, silvretta, golm,
        *preise.QUELLEN]
