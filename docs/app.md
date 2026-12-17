# Die App (V1): so funktioniert sie

Stand: 17.12.2026. Design 14b "Every place its print" (Holzschnitt), Entwurf und Spezifikation in den Projektdateien unter `design/14b-woodcut/`.

## Ansehen

1. Daten holen: `python3 -m liftler` (siehe `docs/datenabruf.md`). Das schreibt `data/aktuell.json` und zusätzlich `web/daten.js`.
2. `web/index.html` im Finder doppelklicken. Die Seite öffnet sich im Browser, ohne Server.

Am schönsten auf dem Handy oder im schmalen Browserfenster. Die Schriften kommen von Google Fonts, ohne Internet erscheint eine Ersatzschrift.

`python3 -m liftler --nur-seite` schreibt `web/daten.js` neu, ohne etwas abzurufen.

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

## Startwerte (17.12.2026 von Rouven bestätigt, nach ein paar Tagen prüfen)

- Bewertung 0 bis 10 = Punkte aus `liftler/empfehlung.py` geteilt durch 10
- Schneelage gut: ab 130 cm am Berg oder ab 15 cm Neuschnee; mittel: ab 90 cm oder ab 5 cm; sonst schlecht (`SCHNEELAGE` in `liftler/ansicht.py`)
- Warnung ab Böen 35 km/h, Lift-Hinweis unter 60 % offen

## Noch nicht drin

- Hosting und automatischer Abruf (geplant: GitHub Actions um 7:00, 12:00, 17:30, 20:00, Seite bei Cloudflare Pages)
- Pistenzustand für Silvretta und Golm (die Quellen nennen keinen, es wird nichts geschätzt)
- Skiverleih
