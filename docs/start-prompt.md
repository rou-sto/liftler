# Start-Prompt für Claude Code

Entwurf für den ersten Schritt. Er baut nur den Datenabruf, noch keine Website. Den Text unten in Claude Code einfügen, nachdem dort der Ordner "Liftler" geöffnet ist.

```
Lies CLAUDE.md, alle Dateien in docs/ und beide Dateien in data/.

Wir bauen jetzt nur Schritt 1: einen lokalen Datenabruf ohne Website und ohne Design.

Ziel: Ein Befehl holt für alle fünf Skigebiete die Daten aus docs/datenquellen.md und schreibt sie in data/aktuell.json, im selben Aufbau wie data/beispiel-2026-12-15.json.

Anforderungen:
- möglichst wenige Zusatzpakete, jedes kurz begründen
- jede Quelle in einem eigenen, kleinen Modul, damit ein Ausfall die anderen nicht stört
- bei Fehlern bis zu vier Versuche mit Pause, danach den letzten gültigen Wert behalten und als veraltet markieren
- die Fallen aus docs/datenquellen.md berücksichtigen
- Plausibilitätsprüfung für Schneehöhen
- am Ende eine verständliche Übersicht ausgeben: welche Quelle geklappt hat, welche nicht, und wie alt die Werte sind
- Tests mit gespeicherten Beispielantworten, damit wir die Websites beim Entwickeln nicht ständig abrufen

Noch nicht: Konten anlegen, veröffentlichen, Zeitplan einrichten, Oberfläche gestalten.

Zeig mir zuerst einen kurzen Plan in einfachen Worten und warte auf mein Ok. Wenn eine Quelle anders aussieht als beschrieben, sag es mir, statt etwas anzunehmen.
```
