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
| 17.12.2026 | Design 14b "Every place its print" (Holzschnitt) für V1, App auf Englisch |
| 17.12.2026 | V1 als statische Seite, erst lokal; Hosting später mit GitHub Actions (Abruf) und Cloudflare Pages (Seite) |
| 17.12.2026 | Abruf viermal täglich: 7:00, 12:00, 17:30, 20:00 |
| 17.12.2026 | Hosting zunächst GitHub Pages mit öffentlichem Repository (statt Cloudflare) |
| 17.12.2026 | Design V1.1: Flocken 0 bis 4 statt Bewertung 1 bis 10, offene Pisten statt Lifte, Pisten nach Farbe ohne Skirouten, Prognose-Satz |
| 18.12.2026 | Abruf nur noch zweimal täglich: 7:15 und 17:15 Uhr (ersetzt viermal täglich) |
| 21.12.2026 | Abruf stündlich von 6 bis 21 Uhr, weil GitHub geplante Läufe stark verspätet oder gar nicht startet. Wetter für heute plus 3 Tage holen, Seite zeigt höchstens 3 ab heute (Puffertag) |
| 17.12.2026 | Startwerte: Bewertung = Punkte/10; Schneelage gut ab 130 cm oder 15 cm neu, mittel ab 90 cm oder 5 cm. Nach ein paar Tagen prüfen |
| 25.12.2026 | Design V1.3: Werte in festen Spalten, Nr. 1 ohne doppelte Werte, alle Karten gleich aufgebaut, "Snow as of" bei kommenden Tagen, Bilder ohne SVG-Filter |

## Offen (Rouven entscheidet)

### 1. Was heißt "bester Schnee"?
Startwerte sind seit 17.12.2026 festgelegt (siehe oben). Offen: nach einigen Tagen mit echten Daten prüfen und nachschärfen.

### 2. Pistenzustand, wo es keine offizielle Angabe gibt
Betrifft Silvretta und Golm. Vorschlag: eine einfache Schätzung in Worten, klar als Schätzung markiert. Die Regeln sind noch nicht festgelegt.

### 3. Wo läuft die App?
Im Gespräch war zuerst Cloudflare Workers der Vorschlag. Dagegen spricht ein Punkt aus der Prüfung: Der Gratis-Tarif erlaubt nur 10 Millisekunden Rechenzeit pro Aufruf, die Stationsdatei hat aber 1,8 MB und die Arlberg-Seiten 0,5 bis 0,9 MB. Ob das reicht, ist nicht getestet und eher fraglich.

Alternative: GitHub Actions (führt Skripte nach Zeitplan aus) sammelt die Daten und legt eine kleine Datei ab, die Website liest nur diese Datei.

- Zeitpläne können bei GitHub verspätet starten. In öffentlichen Repositories schaltet GitHub sie nach 60 Tagen ohne Aktivität ab.
- GitHub Pages ist im Gratis-Tarif nur mit öffentlichem Repository möglich. Code und gesammelte Daten wären dann für alle sichtbar.
- Mit privatem Repository bräuchte es ein anderes Hosting für die Website.

Am 17.12.2026 entschieden: GitHub Actions plus Cloudflare Pages, umgesetzt nach V1. Das Cloudflare-Konto legt Rouven selbst an.

### 4. Damüls und Mellau getrennt anzeigen?
Wetter und Anfahrt unterscheiden sich, Schnee und Lifte werden gemeinsam gemeldet.

### 5. Ticketpreise
Am 25.12.2026 entschieden: Preise kommen bei jedem Abruf live von den offiziellen Seiten, keine fest eingetragenen Preise mehr. Fehlt der aktuelle Preis, steht "Price n/a" da, nie ein alter Preis. Das ist eine bewusste Ausnahme von der Regel "letzten gültigen Wert als veraltet zeigen". Quellen: `docs/datenquellen.md`.

## Noch zu prüfen

- Abruf von einem Server statt aus dem Browser
- Verhalten der Quellen über mehrere Tage, vor allem am Morgen und nach 17 Uhr
- Saisonzeiten Damüls auf einer offiziellen Seite
- zweiter Wert "Pisten geöffnet" beim Schneebericht Bregenzerwald
