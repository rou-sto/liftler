# Die App (V1): so funktioniert sie

Stand: 18.12.2026. Design V1.1 (Holzschnitt "Every place its print", überarbeitet), Übergabe in den Projektdateien unter `design/v1.1/README.md`; Grundlage 14b unter `design/14b-woodcut/`.

## Ansehen

1. Daten holen: `python3 -m liftler` (siehe `docs/datenabruf.md`). Das schreibt `data/aktuell.json` und zusätzlich `web/daten.js`.
2. `web/index.html` im Finder doppelklicken. Die Seite öffnet sich im Browser, ohne Server.

Am schönsten auf dem Handy oder im schmalen Browserfenster. Die Schriften kommen von Google Fonts, ohne Internet erscheint eine Ersatzschrift.

`python3 -m liftler --nur-seite` schreibt `web/daten.js` neu, ohne etwas abzurufen.

## Automatischer Abruf

`.github/workflows/abruf.yml` holt die Daten stündlich von 6:23 bis 21:23 Uhr Wiener Zeit (Entscheidung Rouven 21.12.2026, vorher 7:15 und 17:15), speichert `data/aktuell.json` und `web/daten.js` auf `main` und veröffentlicht die Seite neu. Von Hand starten: auf GitHub unter "Actions", "Daten abrufen", "Run workflow".

- GitHub startet geplante Läufe verspätet oder gar nicht: vom 18. bis 21.12.2026 kamen sie 3 bis 6 Stunden zu spät, am 21.12. fiel der Morgenlauf ganz aus. Deshalb stündliche Versuche. Liegt der letzte Abruf weniger als eine Stunde zurück, ruft der Lauf nichts ab.
- `daten.js` enthält heute plus 3 Tage. Die Seite zeigt höchstens 3 Tage ab heute; der vierte ist Puffer, damit auch nach einem ausgefallenen Abruf noch drei Tage zu sehen sind.
- Fällt eine Quelle aus, läuft der Abruf trotzdem durch, der letzte Wert bleibt als veraltet stehen.
- Open-Meteo kann für die gemeinsam genutzten Adressen von GitHub ein Tageslimit melden. Dann bleibt das Wetter vom letzten Lauf stehen (rot markiert in der Fußzeile).

## Aufbau

| Datei | Aufgabe |
|---|---|
| `liftler/ansicht.py` | rechnet `data/aktuell.json` in die Werte der Seite um (englisch), holt die Links aus `data/gebiete.json`, schreibt `web/daten.js` |
| `web/index.html` | Gerüst der Seite |
| `web/stil.css` | Farben, Schriften, Kartenkanten |
| `web/app.js` | baut Tage, Karten und Details aus `daten.js` |
| `web/kopf.svg` | Kopfbild B2 (Morgenlicht), animiert; steht still bei "Bewegung reduzieren" |
| `web/korn.png` | Papierkörnung über Kopfbild und Drucken. Fertiges Bild statt SVG-Filter, weil Safari auf dem iPhone Filter unscharf zeigte |
| `web/drucke/` | Holzschnitt-Druck je Gebiet, Wetter und Schneelage (100 SVGs) |
| `werkzeuge/drucke.py` | erzeugt `web/drucke/` neu: `python3 werkzeuge/drucke.py web/drucke` |

`daten.js` statt einer JSON-Datei, weil Browser beim Öffnen per Doppelklick keine JSON-Dateien nachladen dürfen.

## Was die Seite zeigt (V1.3)

- Ganze Seite englisch. Tage nur als Wort (Today, Tomorrow, Wochentag), der aktive mit feinem gelben Strich. Vergangene Tage blendet sie aus. Bei kommenden Tagen steht rechts "Snow as of Fri" (Tag des Abrufs), weil Schnee gemeldet und nur das Wetter vorhergesagt ist.
- Karten nach Bewertung sortiert. Nr. 1 ist blau und zeigt die Detailansicht immer offen. Die anderen klappen beim Antippen auf (kleiner Winkel rechts unten).
- Druck je Gebiet: Himmel = Wetter zwischen 9 und 16 Uhr (sun, partly, cloud, snow; Regen zeigt den bewölkten Druck plus Warnung; ohne Prognose heller, leerer Himmel). Weiß = Schneelage 3/2/1, ohne bekannten Schnee brauner Boden (Stufe 0). Antippen öffnet die Lieblings-Webcam.
- Name antippen öffnet die offizielle Website, bei den Plätzen 2 bis 5 nur in der offenen Karte.
- Flocken 0 bis 4 in halben Schritten (`flakes`), Liste hellblau, Nr. 1 creme.
- Kopf der Karte: Schnee am Berg, Neuschnee (gemeldet plus Prognose bis 9 Uhr des Skitags), Höchsttemperatur, darunter "Preis · Slopes offen/gesamt" und Warnungen in Krapprot (Böen ab 35 km/h, weniger als 60 % der Lifte offen, Regen möglich, veraltete Daten).
- Detailansicht: Prognose-Satz, Pisten blau/rot/schwarz offen/gesamt mit "open map" (Pistenkarte, nur Link), Raster Valley snow / Conditions / Half day / Weather / Lifts / Avalanche (dreispaltig in allen Karten, ohne die Werte aus dem Kopf), Einstiege (Google Maps, nur Ziel), Quellenzeile (nennt auch, wie viel vom Neuschnee nur vorhergesagt ist: `fresh_forecast_cm`). Die Linkzeile Webcam / Website / Tickets ist seit 21.12.2026 weg (Wunsch Rouven); Webcam und Website bleiben über Druck und Name erreichbar.
- Nr. 1 ist so kompakt, dass Kopfbild, Tagauswahl und die ganze Karte auf einen iPhone-14-Bildschirm passen (Safari 390 x 664 px, mit allen fünf Gebieten als Nr. 1 geprüft).
- Easter Egg (Wunsch Rouven 21.12.2026): 4x schnell aufs Kopfbild tippen (höchstens 0,6 s zwischen zwei Tipps), dann regnen etwa 6 Sekunden lang kleine Herzen in verschiedenen Größen und Farben. Code in `web/app.js` (herzregen), Stil am Ende von `web/stil.css`.
- Eine offene Seite lädt `daten.js` neu, sobald man zu ihr zurückkehrt, und alle 15 Minuten. Vorher blieb in einem offenen Tab tagelang der alte Stand stehen.
- Fehlt ein Wert, steht "n/a" oder "–", oder der Bereich fehlt ganz (zum Beispiel kein Prognose-Satz, keine Pistenfarben, kein Link). Nie 0, nie ein Beispielwert.
- Fußzeile: Stand ("Updated …, all sources ok"; ab 6 Stunden Alter oder bei Ausfall rot), Legende, Quellen.

Ein `*` hinter der Schneehöhe heißt: Wert von einer Messstation, weil das Skigebiet keinen meldet.

## Felder für Design V1.1 (in `web/daten.js`)

Je Gebiet unter `links` (aus `data/gebiete.json`): `website`, `map` (Pistenkarte, `null` wenn keine eingetragen ist), `webcam` (Favorit) und `webcam_title`, `entries` (Einstiege mit `label`, `target`, `maps`).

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
