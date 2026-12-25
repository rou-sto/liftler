# Liftler (Arbeitstitel)

Private Web-App für zwei Personen. Sie beantwortet am Vorabend eine Frage: Wo sind morgen Schnee und Wetter zum Skifahren am besten? Nicht kommerziell, nicht beworben.

## Zusammenarbeit

- Antworte auf Deutsch und per Du. Sachlich, knapp, ohne Emojis. Fachbegriffe kurz erklären, Rouven hat begrenzte Programmierkenntnisse.
- Ein Schritt nach dem anderen. Pro Nachricht entweder Fragen oder Anleitung.
- Vor jedem neuen Schritt kurz den Vorschlag zeigen und auf Freigabe warten. Nichts löschen ohne Freigabe.
- Keine Annahmen als Fakten ausgeben. Unsicheres offen benennen, schwachen Ideen widersprechen.
- Konten anlegen, Veröffentlichen und kostenpflichtige Dienste nur nach ausdrücklichem Ja.

## Zuerst lesen

- `docs/anforderungen.md`: was V1 kann und was nicht
- `docs/datenquellen.md`: geprüfte Quellen, Adressen, Fallen
- `docs/gebiete.md`: Wissenswertes zu den fünf Skigebieten
- `docs/entscheidungen.md`: was entschieden ist und was noch offen ist
- `data/gebiete.json`: Stammdaten (Koordinaten, Messstationen, Saison)
- `data/beispiel-2026-12-15.json`: echte Werte eines Abends, als Muster für das Ausgabeformat

## Feste Regeln für Daten

- Reihenfolge: erst verlässlicher Datenabruf, dann Design.
- Jeder Wert trägt Quelle und Zeitpunkt. Abrufzeit und Meldezeit getrennt speichern.
- Fällt eine Quelle aus, bleibt der letzte gültige Wert stehen und wird als veraltet markiert. Nie einen Wert erfinden oder stillschweigend 0 einsetzen. Ausnahme Ticketpreise: nur aktuelle Preise, sonst "Price n/a" (Entscheidung 25.12.2026).
- Gemessen, vom Skigebiet gemeldet, vorhergesagt und geschätzt immer unterscheidbar halten.
- Quellen sparsam abrufen, höchstens stündlich, mit kurzer Pause zwischen Anfragen an dieselbe Website. robots.txt beachten.
- Nicht verwenden: bergfex und intermaps (Gründe in `docs/datenquellen.md`).
- Anzeige in der Zeitzone Europe/Vienna. Die Messstationen liefern UTC und Kelvin.
