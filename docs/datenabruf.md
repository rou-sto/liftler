# Datenabruf: so funktioniert er

Stand: 17.12.2026. Ein Befehl holt alle Daten und schreibt sie in `data/aktuell.json`.

## Einmalig einrichten (Mac, Terminal im Ordner Liftler)

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
```

`venv` ist ein abgeschlossener Bereich nur für dieses Projekt, damit die Zusatzpakete nichts anderes am Mac verändern. Zusatzpakete: `beautifulsoup4` liest Webseiten aus, `pytest` führt die Tests aus.

## Benutzen

| Befehl | Was passiert |
|---|---|
| `python3 -m liftler` | holt alle Quellen, schreibt `data/aktuell.json` und `web/daten.js` für die Seite, zeigt eine Übersicht |
| `python3 -m liftler --nur-seite` | ruft nichts ab, schreibt nur `web/daten.js` aus `data/aktuell.json` neu |
| `python3 -m liftler --erzwingen` | wie oben, auch wenn der letzte Abruf weniger als eine Stunde her ist |
| `python3 -m liftler --testdaten` | nutzt gespeicherte Antworten statt Internet, schreibt `data/test-aktuell.json` |
| `python3 -m pytest` | prüft alle Bausteine mit den gespeicherten Antworten |

Vorher jeweils `source .venv/bin/activate`.

Automatisch: stündlich von 6 bis 21 Uhr über GitHub Actions, siehe `docs/app.md`.

## Aufbau

| Datei | Aufgabe |
|---|---|
| `liftler/netz.py` | Abruf mit bis zu vier Versuchen, Pause zwischen Anfragen an dieselbe Website, robots.txt |
| `liftler/quellen/*.py` | je Quelle ein Baustein, der die Seite in Werte übersetzt |
| `liftler/abruf.py` | führt alles zusammen, Hauptquelle vor Reserve, bei Ausfall letzter Wert als veraltet |
| `liftler/empfehlung.py` | Punkte je Gebiet und Tag, Gewichte oben in der Datei |
| `liftler/preise.py` | aktuelle Ticketpreise von den offiziellen Seiten, je Gebiet eine eigene Quelle |
| `liftler/prognose.py` | Prognose-Satz für den Skitag aus den Stundenwerten |
| `liftler/ansicht.py` | Werte für die Seite, siehe `docs/app.md` |
| `tests/` | Tests und gespeicherte Antworten vom 16.12.2026 |

## Was in `data/aktuell.json` steht

- `quellen`: je Quelle, ob der Abruf geklappt hat, und gegebenenfalls der Fehler
- `gebiete`: je Gebiet `schnee`, `messungen`, `wetter` (heute plus 3 Tage, der letzte als Puffer; 9 bis 16 Uhr; dazu `prognose_text` von Liftbeginn bis Sonnenuntergang), `lawine`, `lifte`, `pisten` (offen/gesamt ohne Skirouten, `farben` je blau/rot/schwarz), `tickets` (Tag und Halbtag je Skitag, nur aus dem letzten Abruf; fehlt ein Tag, gibt es keinen aktuellen Preis)
- `empfehlung`: Rangliste je Tag mit Punkten und den Teilwerten dahinter

Jeder Block nennt `quelle`, `abgerufen` und, wo vorhanden, `gemeldet`. `art` unterscheidet gemessen, vom Skigebiet gemeldet und Prognose. `veraltet: true` heißt: Die Quelle ist ausgefallen, es steht der letzte gültige Wert da. `hinweise` erklärt verworfene Werte.

## Gesamtempfehlung (Vorschlag)

Höchstens 100 Punkte:

| Teil | Punkte | volle Punkte bei |
|---|---|---|
| Schnee am Berg | 30 | 150 cm |
| Neuschnee | 25 | 20 cm (gemeldet, frisch, plus Prognose bis 9 Uhr; gemeldeter Teil zählt ab übermorgen halb) |
| Sonne | 20 | 8 Stunden zwischen 9 und 16 Uhr |
| Wind | 10 | Böen unter 40 km/h, halb bis 60 km/h |
| offene Pisten | 15 | alle offen (Anzahl ohne Skirouten; Kilometer nur, wenn keine Anzahl da ist) |
| Regen | minus 10 | |

Fehlt ein Wert, gibt es die halben Punkte und einen Hinweis. Liegen die ersten zwei Gebiete höchstens 3 Punkte auseinander, steht `knapp: true`.
