# Importformate

[← Zurück zur README](../../README.de.md) · [🇬🇧 English](../en/import.md) · 🇩🇪 Deutsch

„Mehr → Sorten importieren“ liest eine **JSON**-, **CSV**- oder **XML**-Datei. Die Datei wird in deinem Browser gelesen und in dieselbe Liste umgewandelt; sie geht nur an dein eigenes Home Assistant. Vor jeder Änderung siehst du eine Vorschau (neu, geändert, gleich) und entscheidest pro Tabak mit einem Haken. Ein Tabak wird an Marke und Name erkannt. Gelöscht wird nie ein Tabak. Beispiele: [`tobaccos.json`](../examples/tobaccos.json), [`tobaccos.csv`](../examples/tobaccos.csv), [`tobaccos.xml`](../examples/tobaccos.xml) (erfundene Daten).

## Das Regal importieren

„Mehr → Regal importieren“ (nur ohne Larder) liest dieselben Dateien, legt aber nur Tabake in dein Regal: bekannte so, wie sie sind, mit den Aromen aus der Datei nur, wo sie noch keine haben. Unbekannte werden aufgelistet und nur angelegt, wenn du sie ankreuzt. Einträge mit `on_stock: no` werden übersprungen, und nichts verschwindet aus deinem Regal. „Regal exportieren“ schreibt so eine Datei, mit `on_stock` und, soweit bekannt, den Gramm als `stock_g`. Der Import macht daraus eine Packung, außer du hast für den Tabak schon Gramm eingetragen.

## Felder

| Feld | Pflicht | Bedeutung |
| --- | --- | --- |
| `brand` | ja | Marke (darf leer sein). |
| `name` | ja | Name des Tabaks. |
| `aromas` | nein | Aromen auf Deutsch oder Englisch. Unbekannte Aromen erscheinen grau und werden übersprungen. |
| `base` | nein | Tabakblatt: `virginia`, `dark`, `honey` oder `other`. |
| `strength` | nein | `light`, `medium` oder `strong` (auch `leicht`, `mittel`, `stark`, `1`, `2`, `3`). |
| `origin` | nein | Herkunftsland, freier Text (bis 40 Zeichen). |
| `ean` | nein | Barcodes, siehe [unten](#barcodes). |
| `pack_grams` | nein | Gramm einer vollen Packung mit diesem Barcode. |
| `on_stock` | nein | `true`/`false`, `yes`/`no`, `ja`/`nein`, `1`/`0`. Angekreuzte Tabake kommen beim Übernehmen in dein eigenes Regal. |
| `stock_g` | nein | Gramm, die noch da sind. Zählt nur bei „Regal importieren“. |

`on_stock` wirkt nur, solange der Bestand **nicht** aus Larder kommt. Mit Larder als Quelle wird die Spalte nicht beachtet (die Vorschau sagt das), denn der Bestand kommt dann weiter aus Larder.

Leere Felder überschreiben nie, was du schon hast: Fehlt `strength`, bleibt die alte Stärke.

## Barcodes

* Barcodes sind Text, damit führende Nullen erhalten bleiben. Formatiere die Spalte in einer Tabelle vor dem Speichern als Text. Es zählen EAN-13, EAN-8 und UPC, die Prüfziffer muss stimmen. Ein UPC mit 12 Stellen ist dasselbe wie die Nummer mit einer 0 davor.
* Mehrere Barcodes in einer Zelle trennst du mit `|`. Ein Tabak darf auch eine Zeile je Packungsgröße haben, jede mit eigenem `ean` und `pack_grams`.
* Die Vorschau zeigt, welche Barcodes neu sind und welche nicht übernommen werden, weil sie schon zu einem anderen Tabak gehören, in der Datei bei zwei Tabaken stehen oder kein Barcode sind.
* Unbekannte Spalten werden nicht beachtet.

**Eine reine Barcode-Liste** kommt stattdessen unter „Mehr → Barcode-Liste → Liste einlesen“ hinein. Sie legt keine Tabake an, Mixmaker erkennt damit nur Packungen. Die Spalten sind `ean,brand,name,pack_grams,aromas`, genau wie in Larder 7.31, eine Datei passt also für beide. Beispiel mit erfundenen Daten: [`barcodes.csv`](../examples/barcodes.csv).

## JSON

Eine Liste oder ein Objekt mit einer Liste `tobaccos`. `aromas` ist eine Liste (`notes` geht auch).

## CSV

* Die erste Zeile ist die Kopfzeile (Pflicht). Die Spalten dürfen englisch oder deutsch heißen: `brand`/`Marke`, `name`/`Sorte`, `aromas`/`Aromen`, `base`/`Tabakblatt`, `strength`/`Stärke`, `origin`/`Herkunft`, `on_stock`/`Bestand`.
* Das Trennzeichen wird erkannt: Semikolon (Excel in Deutschland), Komma oder Tabulator. Zellen mit Trennzeichen oder Zeilenumbrüchen stehen in doppelten Anführungszeichen (`""` für ein Anführungszeichen).
* Mehrere Aromen in einer Zelle trennst du mit Komma oder `|`.
* UTF-8 (eine Byte-Order-Mark am Anfang stört nicht).

## XML

Ein Wurzelelement mit einem Kindelement je Tabak. Jedes Feld ist ein Attribut oder ein Kindelement; Aromen sind `<aroma>`-Elemente, direkt oder in einem `<aromas>`-Element. Siehe die Beispieldatei.
