# Die App (V1): so funktioniert sie

Stand: 17.12.2026. Design 14b "Every place its print" (Holzschnitt), Entwurf und Spezifikation in den Projektdateien unter `design/14b-woodcut/`.

## Ansehen

1. Daten holen: `python3 -m liftler` (siehe `docs/datenabruf.md`). Das schreibt `data/aktuell.json` und zusätzlich `web/daten.js`.
2. `web/index.html` im Finder doppelklicken. Die Seite öffnet sich im Browser, ohne Server.

Am schönsten auf dem Handy oder im schmalen Browserfenster. Die Schriften kommen von Google Fonts, ohne Internet erscheint eine Ersatzschrift.

`python3 -m liftler --nur-seite` schreibt `web/daten.js` neu, ohne etwas abzurufen.

## Automatischer Abruf

`.github/workflows/abruf.yml` holt die Daten täglich um 7:15 und 17:15 Uhr Wiener Zeit (Entscheidung Rouven 18.12.2026), speichert `data/aktuell.json` und `web/daten.js` auf `main` und veröffentlicht die Seite neu. Von Hand starten: auf GitHub unter "Actions", "Daten abrufen", "Run workflow".

- GitHub startet geplante Läufe oft ein paar Minuten, manchmal über 30 Minuten später.
- Fällt eine Quelle aus, läuft der Abruf trotzdem durch, der letzte Wert bleibt als veraltet stehen.
- Open-Meteo kann für die gemeinsam genutzten Adressen von GitHub ein Tageslimit melden. Dann bleibt das Wetter vom letzten Lauf stehen (rot markiert in der Fußzeile).

## Aufbau

| Datei | Aufgabe |
|---|---|
| `liftler/ansicht.py` | rechnet `data/aktuell.json` in die Werte der Seite um (englisch), schreibt `web/daten.js` |
| `web/index.html` | Gerüst der Seite |
| `web/stil.css` | Farben, Schriften, gezackte Kanten |
| `web/app.js` | baut Tage, Karten, Holzschnitt-Bildchen und Details aus `daten.js` |
| `web/kopf.svg` | Holzschnitt-Streifen oben |

`daten.js` statt einer JSON-Datei, weil Browser beim Öffnen per Doppelklick keine JSON-Dateien nachladen dürfen.

## Was die Seite zeigt

- Tabs: heute, morgen, übermorgen. Tage, die schon vorbei sind, blendet sie aus.
- Karten nach Bewertung sortiert, die beste kobaltblau.
- Bildchen: Himmel = Wetter zwischen 9 und 16 Uhr (sonnig, teils sonnig, bewölkt, Schneefall, Regen; ohne Prognose ein leerer, heller Himmel). Weiß = Schneelage in drei Stufen. Ohne bekannten Schnee: brauner Boden, keine Stufe.
- Zahlen: Schnee am Berg, Neuschnee (gemeldet plus Prognose bis 9 Uhr des Skitags), Höchsttemperatur.
- Warnungen: Böen ab 35 km/h, weniger als 60 % der Lifte offen, Regen möglich, veraltete Daten.
- Details: Berg/Tal, Neuschnee, Pistenzustand, Sonne und Böen, Preise, Lifte mit Uhrzeit, Lawinenstufe, Teilpunkte der Bewertung, Links zu Route und Tickets.
- Fußzeile: Abrufzeit (rot ab 6 Stunden alt) und nicht erreichte Quellen.

Ein `*` hinter der Schneehöhe heißt: Wert von einer Messstation, weil das Skigebiet keinen meldet. Fehlende Werte stehen als "n/a" oder "–" da, nie als 0.

## Neue Felder für Design V1.1 (in `web/daten.js`, noch nicht angezeigt)

Je Gebiet unter `pistes`:
- `open`, `total`: offene und alle Pisten ohne Skirouten, für alle fünf Gebiete (vorher Silvretta nur km)
- `by_color`: `{"blue": {"open", "total"}, "red": …, "black": …}`; `null`, wenn die Quelle ausfällt
- `color_source`: nur bei Golm, Herkunft der festen Farbzuordnung
- `without_ski_routes`, `source`, `time`, `time_kind`, `stale` wie bisher

Je Gebiet und Tag unter `days[Datum]`:
- `flakes`: 0 bis 4 in halben Schritten, `Math.max(0, Math.min(4, Math.round(score / 2.5 * 2) / 2))`
- `forecast_text`: englischer Satz, höchstens 70 Zeichen, zum Beispiel "Partly cloudy until 2 pm, then sunny till sunset."; `null`, wenn Werte fehlen
- `forecast_from`, `forecast_to`: ausgewerteter Zeitraum (volle Stunden von Liftbeginn bis Sonnenuntergang); `forecast_source`, `forecast_fetched`; `sunset`

### Regeln für den Prognose-Satz (`liftler/prognose.py`)

- Zeitraum: nur volle Stunden, die ganz zwischen Liftbeginn und Sonnenuntergang liegen (meist 9 bis 16 Uhr). Die angebrochenen Randstunden haben kurz nach Sonnenaufgang und vor Sonnenuntergang kaum Sonnenminuten und hätten fast immer "then cloudy" erzeugt.
- Jede Stunde: Schnee ab 0,3 cm, Regen ab 0,3 mm, sonst nach Sonnenminuten: sonnig ab 45, teils bewölkt ab 15, sonst bewölkt. Sonnenminuten statt Wolkendecke wegen Hochnebel (siehe `docs/datenquellen.md`).
- Gleiche Stunden werden zusammengefasst. Eine einzelne abweichende Stunde in der Mitte zählt zum längeren Nachbarn, am Rand nur, wenn der Nachbar mindestens 3 Stunden lang ist. Bis drei Abschnitte werden ausgeschrieben. Wechselt das Wetter sechsmal oder öfter, heißt es "Mix of sun and cloud." (oder "Snow showers on and off.", "Showers on and off.").
- Davor "12 cm overnight.", wenn ab 17 Uhr am Vortag bis Liftbeginn mindestens 1 cm Schnee vorhergesagt ist. Danach "Gusts 52 km/h.", wenn Böen ab 35 km/h vorhergesagt sind.
- Wird der Satz zu lang, wird zuerst der Tagesverlauf kürzer ("till sunset" und Schneemenge fallen weg), dann fallen die Böen weg, dann der Neuschnee-Vorsatz. Erst danach kommt der Sammelsatz.
- Heute: nur die Stunden, die noch kommen.

## Startwerte (17.12.2026 von Rouven bestätigt, nach ein paar Tagen prüfen)

- Bewertung 0 bis 10 = Punkte aus `liftler/empfehlung.py` geteilt durch 10
- Schneelage gut: ab 130 cm am Berg oder ab 15 cm Neuschnee; mittel: ab 90 cm oder ab 5 cm; sonst schlecht (`SCHNEELAGE` in `liftler/ansicht.py`)
- Warnung ab Böen 35 km/h, Lift-Hinweis unter 60 % offen
- Prognose-Satz: Schwellen oben in `liftler/prognose.py`

## Noch nicht drin

- Pistenzustand für Silvretta und Golm (die Quellen nennen keinen, es wird nichts geschätzt)
- Skiverleih
