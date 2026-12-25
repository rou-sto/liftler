# Datenquellen

Geprüft am 15.12.2026 abends in einem Browser. Getestet wurde, ob die Werte schon im rohen Seitentext stehen, ob also ein einfaches Skript ohne Browser reichen sollte. **Noch nicht getestet:** Abruf von einem Server und Dauerbetrieb über mehrere Tage.

## Überblick

| Daten | Hauptquelle | Reserve |
|---|---|---|
| Wetter morgen | Open-Meteo, Modell GeoSphere Austria | GeoSphere Data Hub (ungetestet) |
| Messwerte | Messstationen der Lawinenwarndienste | keine |
| Schnee Berg/Tal: Warth | Ski Arlberg | Bregenzerwald Tourismus |
| Schnee Berg/Tal: Damüls | Bregenzerwald Tourismus | keine |
| Schnee Berg/Tal: Silvretta | Silvretta Montafon | montafon.at |
| Schnee Berg/Tal: Golm | golm.at | montafon.at |
| Schnee Berg/Tal: Lech | Ski Arlberg | lechzuers.com |
| Lifte und Pisten: Warth, Lech | Ski Arlberg | warth-schroecken.at (nur Lifte Warth) |
| Lifte und Pisten: Damüls | damuels-mellau.at | Bregenzerwald Tourismus |
| Lifte und Pisten: Silvretta | silvretta-montafon.at | montafon.at |
| Lifte und Pisten: Golm | golm.at | montafon.at |
| Lawinenstufe | Lawinenwarndienst Vorarlberg | keine |

## Wetter: Open-Meteo

Alle fünf Gebiete in einer Anfrage, ohne Schlüssel:

```
https://api.open-meteo.com/v1/forecast?latitude=47.2558,47.2838,46.982,47.0652,47.1736&longitude=10.1861,9.8828,9.9912,9.8425,10.1708&elevation=1800,1800,1960,1919,1920&hourly=temperature_2m,weather_code,snowfall,precipitation,cloud_cover,sunshine_duration,wind_speed_10m,wind_gusts_10m&models=geosphere_seamless&timezone=Europe/Vienna&forecast_days=2
```

- Antwort: JSON-Liste in der Reihenfolge der Koordinaten. Alle acht Größen waren lückenlos.
- Für den Skitag die Stunden 9 bis 16 Uhr auswerten.
- Das Modell rechnet mit 1 km Raster, alle 3 Stunden neu, 60 Stunden voraus.
- Gratis für nicht kommerzielle Nutzung bis 10.000 Abrufe pro Tag, ohne Garantie. Quellenangabe nötig (CC BY 4.0).
- **Beim Test kam einmal Fehler 503 "The service is overloaded", beim nächsten Versuch klappte es.** Also: bis zu vier Versuche mit Pause, sonst letzter gültiger Wert.
- `weather_code` folgt der WMO-Liste und eignet sich für die Icons.
- `visibility` nicht verwenden: Der Wert stammt hier nicht von GeoSphere, sondern war identisch mit dem gröberen ECMWF-Modell.

**Warum dieses Modell:** Vergleich mit fünf Messstationen am 15.12. gegen 22 Uhr. Mittlere Abweichung: GeoSphere 1,6 Grad, MeteoSwiss 3,4, ICON-D2 4,3, ECMWF 9,8. Das war ein einzelner Abend mit starker Inversion (oben wärmer als im Tal), also ein Hinweis und kein Beweis.

## Messstationen

```
https://static.avalanche.report/eaws_weather_stations/linea.geojson
```

- Rund 1,8 MB, alle Stationen Österreichs und der Nachbarländer. Nach der Stations-ID aus `data/gebiete.json` filtern.
- `HS` Schneehöhe in Metern, `HSD_24` und `HSD_72` Veränderung in 24 und 72 Stunden in Metern, `TA` Temperatur in Kelvin, `VW` und `VW_MAX` Wind in m/s, `date` in UTC.
- Es sind ungeprüfte Rohdaten. Meist 10 bis 30 Minuten alt.
- **Falle:** Lech Kriegerhorn meldet `HS: 0` ohne Temperatur. Der Sensor ist offenbar ausgefallen. Werte ohne weitere Messgrößen und 0 cm im Hochwinter verwerfen.
- **Falle:** `HSD_24` ist die Veränderung der Schneedecke, nicht der Neuschnee. Die Decke setzt sich und taut, der Wert ist deshalb oft negativ.
- Lizenz: Die Karte nennt avalanche.report mit CC BY 4.0. Einzelne Betreiber können eigene Bedingungen haben.

## Ski Arlberg (Warth und Lech)

| Inhalt | Adresse |
|---|---|
| alle 85 Lifte, mit Uhrzeit | `https://www.skiarlberg.at/en/_affiliates-en/affiliate-cable-cars-lifts-skiarlberg-warth-schroecken` |
| alle Pisten, mit Uhrzeit | `https://www.skiarlberg.at/en/_affiliates-en/affiliate-ski-runs-skiarlberg-lechzuers` |
| Schneebericht Warth | `https://www.skiarlberg.at/de/warth-schroecken/live-infos/schnee-lawinenwarnbericht` |
| Schneebericht Lech-Zürs | `https://www.skiarlberg.at/de/lech-zuers/live-infos/schnee-lawinenwarnbericht` |

- Beide Listen haben je Region eine Überschrift und eine Tabelle. Name in `td[headers="liveInfoTable-name"]`, Status in `td[headers="liveInfoTable-state"]` als Text `open` oder `closed`.
- Zeitstempel als Text: `Status quo from 15.12.2026 16:15, next update 16.12.2026 09:00`.
- Schneebericht: Tal, Berg, Neuschnee, letzter Schneefall (Wochentag) und Schneezustand (z. B. "Pulver").
- **Falle:** Die normalen Live-Seiten zeigen nur zehn Einträge. "67/85" und "163 km" gelten dort immer für den ganzen Arlberg, auch auf den Seiten für Warth und Lech.
- Offene Pistenkilometer gibt es nur für den ganzen Arlberg, nicht je Region.

## Bregenzerwald Tourismus (Damüls, Reserve für Warth)

`https://www.bregenzerwald.at/berichte/schneebericht/`

- Je Gebiet ein Block mit Überschrift und Zeilen aus `label` und `span`: Schneehöhe Berg und Tal, Neuschnee Berg und Tal, Schneezustand, Lifte, Pisten, letzter Schneefall.
- Jeder Block hat eine eigene Zeit "Letzte Aktualisierung Schneebericht". Sie steht vor der Überschrift des Gebiets.
- "Pisten geöffnet" kommt zweimal vor. Der zweite Wert (z. B. 45 von 74) sind vermutlich Kilometer. Nicht bestätigt.
- robots.txt sperrt nichts. Die AGB betreffen Buchungen und enthalten nichts zur Datennutzung.

## Damüls-Mellau (Lifte und Pisten)

```
https://www.damuels-mellau.at/SkigebieteManager/Micado.SkigebieteManager.Plugin.PropertyApi/ListProperties.api?client=http://ski.damuels-mellau.at&region=damuels-mellau&lang=de
```

- JSON, Datenquelle der eigenen Website, aber nirgends dokumentiert. Kann sich ohne Ankündigung ändern.
- In `computedProperties`: Eintrag `lift` (offen, gesamt) und `piste` (`countOpen`, `count`, `lengthOpen`, `length` in km).
- `meta.lastUpdate` ist die Meldezeit.
- **Falle:** Schneehöhen stehen dort auf 0, letzter Schneefall auf 04.04.2026. Diese Felder werden offenbar nicht gepflegt. Schnee nur vom Bregenzerwald nehmen.
- **Falle:** Die Startseite zeigt "98 km". Das ist die Gesamtlänge, nicht die offenen Pisten.
- Faschina ist hier nicht enthalten, beim Bregenzerwald schon. Daher 17/21 hier und 17/28 dort.

## Silvretta Montafon

| Inhalt | Adresse |
|---|---|
| Kurzwerte als JSON | `https://www.silvretta-montafon.at/api/vue/liveinfo/de/content_area` |
| Lawinenstufe und Schnee als JSON | `https://www.silvretta-montafon.at/api/vue/liveinfo/de/navbar-live-info` |
| einzelne Lifte und Pisten | `https://www.silvretta-montafon.at/de/info-service/lift-info` |
| Schneebericht | `https://www.silvretta-montafon.at/de/schneebericht` |
| Ticketshop | `https://www.silvretta-montafon.at/de/shop/tickets` |

- Das erste JSON liefert offene Anlagen, offene Pistenkilometer, Schnee Tal und Berg.
- **Falle:** Die Uhrzeit "Stand" läuft einfach mit. Um 23:35 Uhr stand dort 23:35 Uhr. Sie sagt nicht, wann das Skigebiet gemeldet hat. Nur die eigene Abrufzeit anzeigen.
- **Falle:** Am 15.12. standen dort "70 cm Neuschnee", letzter Schneefall 12.12. Die Station Silvretta Nova zeigte über 72 Stunden minus 14 cm. Neuschnee nur übernehmen, wenn der letzte Schneefall höchstens einen Tag zurückliegt.
- Kein Schneezustand.
- Die JSON-Adressen sind nicht dokumentiert. robots.txt sperrt sie nicht.

## Golm

`https://www.golm.at/de/aktuelles`

- Lifte und Pisten als Elemente `.item` mit `.item--name` und `.item--status`. Offen heißt Klasse `item--status--open`.
- Schneebericht im Text: erst Berg, dann Tal, dann Neuschnee und letzter Schneefall. Die Zahlen sind nicht beschriftet, die Reihenfolge ist also entscheidend. Plausibilität prüfen: Berg mindestens so hoch wie Tal.
- Kein Zeitstempel, kein Schneezustand, keine Pistenkilometer.

## Reserve für das Montafon

- `https://www.montafon.at/de/skifahren-snowboarden/pisten-anlagen`: Lifte und Pisten für Silvretta und Golm, gleicher Aufbau wie golm.at
- `https://www.montafon.at/en/skiing-snowboarding/snow-report`: Schnee Berg und Tal

## Lawinenstufe

`https://static.at-08.lawinen-warnung.eu/bulletins/latest/AT-08_de_CAAMLv6.json`

- JSON, täglich gegen 17 Uhr, gültig bis zum nächsten Tag 17 Uhr.
- Je Region und Höhe. Regionen stehen in `data/gebiete.json`.
- Stufen: low 1, moderate 2, considerable 3, high 4, very_high 5.

## Webcams

foto-webcam.eu erlaubt das Einbinden ausdrücklich für Warth (Körbersee), Damüls und Lech, wenn ein Klick auf das Bild zur Originalseite führt und das Format 16:9 bleibt:

- `https://www.foto-webcam.eu/webcam/koerbersee/current/720.jpg`
- `https://www.foto-webcam.eu/webcam/damuels/current/720.jpg`
- `https://www.foto-webcam.eu/webcam/lech/current/720.jpg`

Silvretta und Golm haben eigene Webcams, dorthin nur verlinken.

## Nicht verwenden

| Quelle | Grund |
|---|---|
| bergfex | Die AGB verbieten die Weiterverwendung der Daten ohne Rücksprache. Einzige Ausnahme: Pistenkarten als reiner Link (siehe unten) |
| intermaps (Pistenkarten) | robots.txt schließt diese Adressen für automatische Abrufe aus |
| wetterring.at | Die AGB erlauben nur private Kopien, keine Weiterverarbeitung oder öffentliche Wiedergabe. Höchstens verlinken |

## Neue Erkenntnisse beim Bau des Abrufs (16.12.2026, nachts)

- **Erreichbarkeit aus der Cloud:** Alle Quellen oben sind von einem Server abrufbar, nachdem die Adressen in der Cloud-Umgebung freigegeben wurden.
- **Stations-IDs haben sich geändert:** Die IDs in `data/gebiete.json` kommen in der Stationsdatei nicht mehr vor. Der Abruf sucht die Stationen deshalb über den genauen Namen (nur Vorarlberg, `AT-08`) und prüft den Abstand zur erwarteten Lage.
- **Ski Arlberg, Uhrzeit der Lift- und Pistenlisten:** Um 1:45 Uhr stand dort "Status quo from 16.12.2026 16:15", also eine Zeit in der Zukunft. Das ist offenbar eine Plan-Uhrzeit und keine Meldezeit. Liegt die Zeit nach dem Abruf, wird sie verworfen.
- **Golm:** Die Kopfleiste nennt "Berg: 70 cm Tal: 10 cm" mit Beschriftung. Das ist sicherer als die unbeschrifteten Zahlen im Schneebericht. Neuschnee und letzter Schneefall stehen in `.winter-report--snow-info` (Schreibweise auf der Seite: "Letzer Schneefall").
- **Bregenzerwald:** Die Überschrift für Warth lautet "Skigebiet Warth-Schröcken Ski Arlberg". "Letzter Schneefall" steht als "Vor 2 Tagen", bezogen auf die Meldezeit.
- **Open-Meteo, Bewölkung und Sonne:** Am 18.12. meldet das Modell für Warth 90 % Bewölkung, aber volle Sonnenstunden. Vermutlich Hochnebel unter dem Wetterpunkt. Der Wettercode zeigt dann "bedeckt". Für das Wettersymbol zählen deshalb die Sonnenstunden, nicht der Code.
- **Open-Meteo, reines GeoSphere-Modell:** Mit `models=geosphere_arome_austria` kamen nur leere Werte. `geosphere_seamless` liefert alle drei Tage und weicht von ICON und ECMWF ab. Welche Stunden aus dem 1-km-Modell stammen, ist nicht geprüft.
- **Open-Meteo, robots.txt:** `api.open-meteo.com/robots.txt` sperrt alles (`Disallow: /`), obwohl die API für genau solche Abrufe angeboten wird. Entscheidung Rouven 16.12.2026: Open-Meteo trotzdem nutzen, im Skript als einzige Ausnahme eingetragen (`AUSNAHMEN_ROBOTS` in `liftler/netz.py`).
- **Open-Meteo, Verbindungsabbrüche:** Aus der Cloud brach die Verbindung mehrmals ab. Die Wiederholungen im Abruf fangen das ab.

## Links je Gebiet (17.12.2026)

In `data/gebiete.json` steht je Gebiet ein Block `links`: Website, Pistenkarte, Webcams (eine als Favorit) und Einstiege. Alle Links am 17.12.2026 einzeln geprüft.

- **Einstiege:** Google-Maps-Link nur mit dem Ziel als Koordinate (`maps/search/?api=1&query=Breite,Länge`). Mit dem Stationsnamen landete Google teils bei der Bergstation. Keine Startadressen, keine Fahrzeiten.
- **Pistenkarten:** Eine aktuelle offizielle Datei gibt es nur für Golm (Folder 2026/27). Damüls, Silvretta und Lech haben auf der eigenen Website nur intermaps. **Entscheidung Rouven 17.12.2026:** Für diese drei die Kartenbilder von bergfex verlinken, nur als Link, nicht einbetten oder kopieren. Die Adressen enthalten Prüfsummen und können sich ändern. Warth: Als Datei gibt es nur die Ausgabe 2025/26, und alte Daten sollen nicht rein. **Entscheidung Rouven 22.12.2026:** Stattdessen auf die offizielle Seite "Pisten & Skirouten" verlinken (https://www.skiarlberg.at/de/warth-schroecken/live-infos/skiabfahrten). Die interaktive Karte dort kommt von intermaps und erscheint erst nach Zustimmung zu Marketingcookies. Nur verlinken, nicht einbetten oder abrufen.
- **Webcams:** Die feratel-Kameras von Ski Arlberg haben keine eigene Seite, dort führt der Link zur Webcam-Seite des Gebiets. Der Bildserver der Uga-Webcam (Damüls) hatte ein abgelaufenes Zertifikat.

## Erweiterung für Design V1.1 (18.12.2026)

**Pisten nach Farbe.** Offen/gesamt je blau, rot, schwarz, immer ohne Skirouten. `offen` und `gesamt` im Block `pisten` sind jetzt die Summe der drei Farben. Deshalb sind die Zahlen kleiner als vorher (Damüls 43 statt 52, Warth 37 statt 46, Golm 12 statt 17).

| Gebiet | Quelle | Regel |
|---|---|---|
| Warth, Lech | Ski Arlberg Pistenliste | Klasse `live-info-table__difficulty--easy/medium/hard`; Typ `ski route` (Klasse `--route`) zählt nicht |
| Damüls | Damüls-JSON | Einträge `easy-piste`, `medium-piste`, `difficult-piste2`; `piste` enthält zusätzlich die Einträge `skiroute` |
| Silvretta | `https://www.silvretta-montafon.at/de/info-service/lift-info` | Tabellen mit Spalte "Piste", Klasse `difficulty is-easy/is-medium/is-hard`, Status `state-with-icon is-open` |
| Golm | golm.at/de/aktuelles + feste Zuordnung | siehe unten |

- **Silvretta, Skirouten:** Sie tragen ein "R" vor der Nummer (R1, R20, R1e). Sie und der Snowpark zählen nicht. "In Vorbereitung" zählt als nicht offen. Manche Nummern stehen zweimal mit verschiedener Farbe (z. B. 20a leicht und schwer, vermutlich Abschnitte). Sie werden gezählt, wie sie in der Liste stehen.
- **Silvretta, Uhrzeit:** Die Liftinfo zeigt wie das JSON eine mitlaufende Uhrzeit (um 0:30 Uhr stand dort 0:30 Uhr). Nur die Abrufzeit verwenden.
- **Golm:** Die Pistenliste nennt keine Farben. Zuordnung nach dem offiziellen Winterfolder 2026/27 (`https://www.golm.at/gsl/pdfs/gsl/prospekte/golm-winter.pdf`, Pistenplan Seite 2): 1, 2, 4, 5 blau; 3, 6, 7, 8, 9 rot; 10 schwarz. Die Diabolo-Piste (10) nennt golm.at/de/skifahren auch im Text "die schwarze Piste". Übungshänge Innerbach und Sücka haben keine Nummer und sind im Plan blau. Skirouten 21 bis 25 zählen nicht. Taucht eine Piste ohne Zuordnung auf, wird sie nicht gezählt und im `hinweis` genannt. Die Zuordnung steht in `liftler/quellen/golm.py` und muss bei einem neuen Folder geprüft werden.
- Ski Arlberg: Eine Piste mit Status "Unknown" zählt in `gesamt`, aber nicht als offen.

**Prognose-Satz.** Die Open-Meteo-Anfrage holt zusätzlich `daily=sunrise,sunset`, sonst unverändert (eine Anfrage für alle Gebiete). Ohne Sonnenuntergang gibt es keinen Satz. Der Liftbeginn steht in `data/gebiete.json` unter `saison.liftbeginn` mit Quelle: Damüls 9:00, Silvretta 8:30, Golm 8:15. Für Warth und Lech habe ich auf den offiziellen Seiten keine Uhrzeit gefunden (Seiten laden die Zeiten per Script), dort gilt 8:30 (`liftbeginn_offiziell: false`).

**Open-Meteo, Tageslimit:** Am 17.12. um 23:43 Uhr antwortete die API aus der Cloud mit "Daily API request limit exceeded". Das Limit gilt pro IP-Adresse, die Cloud teilt sich Adressen mit anderen. Für einen automatischen Abruf von GitHub Actions kann das genauso passieren. Der Abruf behält dann den letzten Wetterwert als veraltet.

## Ticketpreise (25.12.2026)

Erwachsene, Tag und Halbtag, bei jedem Abruf neu (`liftler/preise.py`). robots.txt erlaubt alle Adressen.

| Gebiet | Adresse | Halbtag |
|---|---|---|
| Warth-Schröcken | `https://www.warth-schroecken.at/de/winter/preise-tarife/tickets-warth-schroecken.html` | ab 12:00 |
| Damüls-Mellau (ohne Faschina) | JSON hinter `https://www.damuels-mellau.at/de/skipass-bis-2-5-tage.html` (`GetRateTableJSON.api`, `rate=Tageskarte`) | ab 12:00 |
| Silvretta Montafon | `https://www.silvretta-montafon.at/de/shop/ticket/calendar/633722/dates` (Tag), `.../28591/dates` (Halbtag) | ab 12:30 |
| Golm | `https://shop.gsl-tourismus.at/products/ski-online` (Tag), `.../ski-half-day` (Halbtag) | ab 11:30 |
| Lech-Zürs | `https://www.skiarlberg.at/de/tickets-saisonzeiten/preise-tickets-winter` | ab 12:00 |

- Warth und Lech haben Preise je Saisonabschnitt mit Datum. Der Abschnitt des Skitags zählt.
- Silvretta und Golm haben Onlinepreise je Skitag, die sich bis zur Buchung ändern können. Nicht mehr buchbare Tage (am 25.12. abends der laufende Tag) haben keinen Preis.
- **Falle Golm:** Die Seite liefert nur den laufenden Monat. In den letzten Tagen eines Monats fehlen deshalb vermutlich die Preise für den nächsten Monat. `/api/` ist per robots.txt gesperrt und wird nicht benutzt.
- **Falle Golm:** Die Halbtagesseite ist auf "ab 11.30 Uhr" voreingestellt, andere Zeiten stehen nicht im Seitentext.
- Bei Silvretta stehen die Ticketnummern in der Adresse. Legt der Shop das Ticket neu an, muss die Nummer angepasst werden.
