# Entscheidungen

## Entschieden (Rouven)

| Datum | Entscheidung |
|---|---|
| 15.12.2026 | Fünf Gebiete in der Reihenfolge Warth, Damüls, Silvretta, Golm, Lech |
| 15.12.2026 | Fokus Vorabend, keine längeren Prognosen in V1 |
| 15.12.2026 | Lifte: letzter gemeldeter Stand genügt |
| 15.12.2026 | Schneehöhe möglichst für Berg und Tal |
| 15.12.2026 | Nebel zweitrangig, Parkplätze nebensächlich |
| 15.12.2026 | Nur für zwei Personen, keine Anfragen an Anbieter |
| 15.12.2026 | Erst Datenlage, dann Design |
| 15.12.2026 | Arbeitstitel "Liftler" |
| 16.12.2026 | Open-Meteo wird trotz Sperre in robots.txt genutzt (dokumentierte Schnittstelle), einzige Ausnahme |

## Offen (Rouven entscheidet)

### 1. Was heißt "bester Schnee"?
Davon hängt die Reihung ab. Mögliche Zutaten: Schneehöhe am Berg, frischer Schnee, Temperatur und Frost in der Nacht, Sonne, Wind, offene Pisten.

### 2. Pistenzustand, wo es keine offizielle Angabe gibt
Betrifft Silvretta und Golm. Vorschlag: eine einfache Schätzung in Worten, klar als Schätzung markiert. Die Regeln sind noch nicht festgelegt.

### 3. Wo läuft die App?
Im Gespräch war zuerst Cloudflare Workers der Vorschlag. Dagegen spricht ein Punkt aus der Prüfung: Der Gratis-Tarif erlaubt nur 10 Millisekunden Rechenzeit pro Aufruf, die Stationsdatei hat aber 1,8 MB und die Arlberg-Seiten 0,5 bis 0,9 MB. Ob das reicht, ist nicht getestet und eher fraglich.

Alternative: GitHub Actions (führt Skripte nach Zeitplan aus) sammelt die Daten und legt eine kleine Datei ab, die Website liest nur diese Datei.

- Zeitpläne können bei GitHub verspätet starten. In öffentlichen Repositories schaltet GitHub sie nach 60 Tagen ohne Aktivität ab.
- GitHub Pages ist im Gratis-Tarif nur mit öffentlichem Repository möglich. Code und gesammelte Daten wären dann für alle sichtbar.
- Mit privatem Repository bräuchte es ein anderes Hosting für die Website.

Entscheiden, sobald der Datenabruf lokal funktioniert.

### 4. Damüls und Mellau getrennt anzeigen?
Wetter und Anfahrt unterscheiden sich, Schnee und Lifte werden gemeinsam gemeldet.

## Noch zu prüfen

- Abruf von einem Server statt aus dem Browser
- Verhalten der Quellen über mehrere Tage, vor allem am Morgen und nach 17 Uhr
- Ticketpreis Golm und Halbtagespreis Silvretta
- ermäßigter Tagespreis Warth bis 18.12.2026 und ab 3.4.2027 (71,50 € und 74,50 € laut alpenjoy.de, offiziell nicht bestätigt)
- Saisonzeiten Damüls auf einer offiziellen Seite
- zweiter Wert "Pisten geöffnet" beim Schneebericht Bregenzerwald
