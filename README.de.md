# Hookah Mixer

[🇬🇧 English](README.md) · 🇩🇪 Deutsch

Eine Home-Assistant-Integration für Shisha-Mixe: Du wählst einen Geschmack und siehst, was dazu passt, lässt dir einen Überraschungsmix zusammenstellen und bekommst die Gramm für deinen Kopf. Sie ergänzt [Home Assistant Larder](https://github.com/yan14/ha-larder), das deinen Bestand und die Einkaufsliste führt.

> **Stand: frühe Entwicklung.** Der Mix-Kern und ein erstes Dashboard (Seitenleiste „Mixmaker“, nur für Administratoren) stehen. Die Anbindung an deinen Larder-Bestand folgt später. Bis dahin hakst du im Reiter *Regal* ab, was du hast.

## Was sie können wird

- **Schritt für Schritt:** Du wählst einen Tabak und bekommst passende Vorschläge. Wählst du einen zweiten, werden die Vorschläge für die Kombination neu berechnet.
- **Mix and Match:** Du wählst einen Tabak, und der Mixer baut einen Mix darum. Es ist gewichteter Zufall und kein „bester Treffer“, du bekommst also nicht jedes Mal denselben Mix. Zuletzt gebaute Mixe werden vermieden.
- **Gramm:** Du gibst die benötigte Menge ein und bekommst die Gramm pro Tabak mit einer Nachkommastelle. Die Summe stimmt immer.
- **Dein Regal:** Standardmäßig werden nur Tabake vorgeschlagen, die du wirklich hast. Das Regal pflegst du im Dashboard. Die Anbindung an Larder (samt manuellem, bestätigtem Gramm-Abzug) kommt später.
- **Geschmacksdaten:** Im Repository liegt ein kleiner offener Datensatz (`custom_components/hookah_mixer/data/flavors.json`: Marke, Sorte, Noten, Tabakbasis). Im Dashboard korrigierst du die Noten jedes Tabaks oder legst eigene an. Ergänzungen zum Datensatz sind als Pull Request oder Issue willkommen.
- **Import:** Im Reiter Regal kannst du eine JSON-Datei einlesen (Liste oder `{"tobaccos": [...]}`) mit den Feldern `brand`, `name`, `aromas` (Namen deutsch oder englisch) und optional `base` (`virginia`, `dark`, `honey`, `other`). Vor jeder Änderung siehst du eine Vorschau: was neu ist, was von deinen Daten abweicht (neue Noten grün; Noten werden nur ergänzt, nichts wird gelöscht) und was gleich ist (dann passiert nichts). Pro Tabak entscheidest du mit einem Haken. Importierte Tabake liegen nur in deinem Home Assistant, nicht im Regal, und verlassen ihn nicht. Aromen, die unsere Notenliste nicht kennt, erscheinen grau und werden übersprungen.

## So funktioniert es

Das Geschmackswissen (Familien, Noten, welche Kombinationen passen) ist eigens für dieses Projekt geschrieben. Es beschreibt Geschmack allgemein, z. B. süß und säuerlich, cremig und frisch, und hängt nicht an Marken. Du kannst es korrigieren. Jeder Vorschlag hat einen Begründungs-Code, den das Dashboard in deiner Sprache in Text umsetzt.

## Installation

Noch nicht veröffentlicht. Sobald es so weit ist, findest du es in HACS (benutzerdefiniertes Repository `https://github.com/yan14/ha-hookah-mixer`, Kategorie *Integration*).

## Entwicklung

```
pip install -r requirements_test.txt
pytest -q
ruff check .
```

Die Mix-Logik liegt in `custom_components/hookah_mixer/engine/` und kommt ohne Home-Assistant-Importe aus.

## Lizenz

MIT, siehe [LICENSE](LICENSE). Tabakwaren sind nur für Erwachsene; dieses Projekt hilft nur bei der Planung und verkauft oder bewirbt sie nicht.
