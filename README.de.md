# Hookah Mixer

[🇬🇧 English](README.md) · 🇩🇪 Deutsch

Eine Home-Assistant-Integration für Shisha-Mixe: Du wählst einen Geschmack und siehst, was dazu passt, lässt dir einen Überraschungsmix zusammenstellen und bekommst die Gramm für deinen Kopf. Sie ergänzt [Home Assistant Larder](https://github.com/yan14/ha-larder), das deinen Bestand und die Einkaufsliste führt.

> **Stand: frühe Version (0.10.0).** Der Mix-Kern und ein erstes Dashboard (Seitenleiste „Mixmaker“, nur für Administratoren) stehen. Dein Bestand kann aus Larder (ab 7.9) gelesen werden; ohne Larder hakst du im Reiter *Regal* ab, was du hast.

## Was sie können wird

- **Schritt für Schritt:** Du wählst einen Tabak und bekommst passende Vorschläge. Wählst du einen zweiten, werden die Vorschläge für die Kombination neu berechnet.
- **Mix and Match:** Du wählst einen Tabak, und der Mixer baut einen Mix darum. Es ist gewichteter Zufall und kein „bester Treffer“, du bekommst also nicht jedes Mal denselben Mix. Zuletzt gebaute Mixe werden vermieden.
- **Doppelte Aromen:** Bringen zwei Tabake eines Mixes dasselbe Aroma mit (zum Beispiel Pfirsich doppelt), steht das in der Mix-Karte, die Passung sinkt, Mix and Match vermeidet es und die Anteile fallen für die Wiederholung etwas kleiner aus. Kühlende Aromen, Vanille und Sahne dürfen doppelt vorkommen.
- **Rezeptvorlagen:** feste Mix-Muster wie Barkeeper-Specs: Sour, Dessert, Long Drink und Beerenschale. Eine Vorlage legt Rollen (Basis, Partner, Akzent, frischer Abschluss) und eine Geschmacksrichtung fest; Mix and Match füllt sie aus deinem Regal. Wähle eine im Mixer oder lass den Mixer wählen.
- **Gramm:** Du gibst die benötigte Menge ein und bekommst die Gramm pro Tabak mit einer Nachkommastelle. Die Summe stimmt immer.
- **Meine Mixe:** Bei einem Mix „Gemixt“ drücken, ihn mit Sternen bewerten oder als Favorit markieren und später wieder öffnen. Verworfene Mixe stehen dort nicht. Gute Bewertungen machen die Tabake und Paare eines Mixes bei Mix and Match und in den Vorschlägen etwas wahrscheinlicher.
- **Dashboard:** folgt deinem Home-Assistant-Theme (hell und dunkel), passt sich Handy- bis Desktop-Breite an und zeigt auf dem Handy einen eigenen Menüknopf zum Öffnen der Seitenleiste.
- **Auswahl:** Markenkacheln, ein Suchfeld (Name, Marke, Aroma auf Deutsch oder Englisch) und Filter (Kategorie, Tabakblatt, Aroma, nur mein Regal) im Reiter Regal und bei der Tabakauswahl im Mixer. Die Filter merkt sich dein Browser.
- **Dein Regal:** Standardmäßig werden nur Tabake vorgeschlagen, die du wirklich hast. Ohne Larder hakst du das Regal selbst ab. Mit [Larder ab 7.9](https://github.com/yan14/ha-larder) wird der Bestand über die öffentliche Aktion `larder.get_stock` gelesen (Bereich „Genuss / Hobby“): Ein Tabak gilt als vorhanden, wenn er im Bestand liegt, die Gramm werden gegen den Mix geprüft, und du wählst, welche Larder-Orte zählen: ein Bereich oder ein Fach darin (z. B. heute nur „Reisetasche“, morgen nur „Keller Regal 1“). Bei einem Fach sind die Gramm eine Obergrenze, weil Larder die Mengen je Bereich meldet. Larder-Produkte, die der Datensatz nicht kennt, erscheinen ohne Noten, damit du sie ergänzen kannst. Larder wird nur gelesen, es wird nichts entnommen; ein manueller, bestätigter Gramm-Abzug folgt später mit Larder 7.15. Fehlt Larder oder antwortet nicht, gilt dein eigenes Regal.
- **Geschmacksdaten:** Im Repository liegt ein kleiner offener Datensatz (`custom_components/hookah_mixer/data/flavors.json`: Marke, Sorte, Noten, Tabakbasis). Im Dashboard korrigierst du die Noten jedes Tabaks oder legst eigene an. Ergänzungen zum Datensatz sind als Pull Request oder Issue willkommen.
- **Import:** Im Reiter Regal kannst du eine JSON-Datei einlesen (Liste oder `{"tobaccos": [...]}`) mit den Feldern `brand`, `name`, `aromas` (Namen deutsch oder englisch) und optional `base` (`virginia`, `dark`, `honey`, `other`). Vor jeder Änderung siehst du eine Vorschau: was neu ist, was von deinen Daten abweicht (neue Noten grün, wegfallende rot; ein Tabak wird nie gelöscht) und was gleich ist (dann passiert nichts). Pro Tabak entscheidest du mit einem Haken. Importierte Tabake liegen nur in deinem Home Assistant, nicht im Regal, und verlassen ihn nicht. Aromen, die unsere Notenliste nicht kennt, erscheinen grau und werden übersprungen.

## So funktioniert es

Das Geschmackswissen (Familien, Noten, welche Kombinationen passen) ist eigens für dieses Projekt geschrieben. Es beschreibt Geschmack allgemein, z. B. süß und säuerlich, cremig und frisch, und hängt nicht an Marken. Du kannst es korrigieren. Jeder Vorschlag hat einen Begründungs-Code, den das Dashboard in deiner Sprache in Text umsetzt.

## Installation

1. In HACS ein benutzerdefiniertes Repository hinzufügen: `https://github.com/yan14/ha-hookah-mixer`, Kategorie *Integration*.
2. „Hookah Mixer“ installieren, Home Assistant neu starten und die Integration unter *Einstellungen → Geräte & Dienste* hinzufügen.
3. „Mixmaker“ in der Seitenleiste öffnen (nur Administratoren).

Larder-Anbindung: braucht [Larder](https://github.com/yan14/ha-larder) ab 7.9 (Aktion `larder.get_stock`). Ohne Larder bleibt dein eigenes Regal. Der Gramm-Abzug folgt mit Larder 7.15.

## Entwicklung

```
pip install -r requirements_test.txt
pytest -q
ruff check .
```

Die Mix-Logik liegt in `custom_components/hookah_mixer/engine/` und kommt ohne Home-Assistant-Importe aus.

## Lizenz

MIT, siehe [LICENSE](LICENSE). Tabakwaren sind nur für Erwachsene; dieses Projekt hilft nur bei der Planung und verkauft oder bewirbt sie nicht.
