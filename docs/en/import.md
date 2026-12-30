# Import formats

[← Back to the README](../../README.md) · 🇬🇧 English · [🇩🇪 Deutsch](../de/import.md)

"More → Import kinds" reads a **JSON**, **CSV** or **XML** file. The file is read in your browser and turned into the same list; nothing is sent anywhere except to your own Home Assistant. Before anything changes you see a preview (new, changed, identical) and decide per tobacco with a tick. A tobacco is matched by brand and name. No tobacco is ever deleted. Examples: [`tobaccos.json`](../examples/tobaccos.json), [`tobaccos.csv`](../examples/tobaccos.csv), [`tobaccos.xml`](../examples/tobaccos.xml) (made-up data).

## Import the shelf

"More → Import shelf" (only without Larder) reads the same files, but only puts tobaccos on your shelf: known ones as they are, with the aromas from the file only where they have none yet. Unknown ones are listed and only created when you tick them. Entries with `on_stock: no` are skipped, and nothing leaves your shelf. "Export shelf" writes such a file, with `on_stock` and, where known, the grams as `stock_g`. The import makes a pack of them, unless you already entered grams for that tobacco.

## Fields

| Field | Required | Meaning |
| --- | --- | --- |
| `brand` | yes | Brand (may be empty). |
| `name` | yes | Name of the tobacco. |
| `aromas` | no | Aromas in German or English. Unknown aromas are shown greyed out and skipped. |
| `base` | no | Leaf base: `virginia`, `dark`, `honey` or `other`. |
| `strength` | no | `light`, `medium` or `strong` (also `leicht`, `mittel`, `stark`, `1`, `2`, `3`). |
| `origin` | no | Country of origin, free text (up to 40 characters). |
| `ean` | no | Barcodes, see [below](#barcodes). |
| `pack_grams` | no | Grams in a full pack with this barcode. |
| `on_stock` | no | `true`/`false`, `yes`/`no`, `ja`/`nein`, `1`/`0`. Ticked tobaccos are put on your own shelf when you apply the entry. |
| `stock_g` | no | Grams that are left. Only used by "Import shelf". |

`on_stock` only has an effect while the stock is **not** read from Larder. With Larder as the source the column is ignored (the preview says so), because Larder stays the source of the stock.

Empty fields never overwrite what you already have: a missing `strength` keeps the old one.

## Barcodes

* Barcodes are text, so that leading zeros are kept. In a spreadsheet format the column as text before you save. EAN-13, EAN-8 and UPC count, the check digit must be right. A 12-digit UPC is the same as its number with a leading 0.
* Several barcodes in one cell are separated by `|`. A tobacco may also have one line per pack size, each with its own `ean` and `pack_grams`.
* The preview says which barcodes are new and which are not taken over, because they belong to another tobacco already, stand at two tobaccos in the file or are no barcode.
* Unknown columns are ignored.

**A list only of barcodes** goes to "More → Barcode list → Read a list" instead. It creates no tobaccos, Mixmaker only recognises packs with it. The columns are `ean,brand,name,pack_grams,aromas`, the same as in Larder 7.31, so one file fits both. Example with made-up data: [`barcodes.csv`](../examples/barcodes.csv).

## JSON

A list, or an object with a `tobaccos` list. `aromas` is a list (`notes` works as an alias).

## CSV

* First line is the header (required). Column names may be in English or German: `brand`/`Marke`, `name`/`Sorte`, `aromas`/`Aromen`, `base`/`Tabakblatt`, `strength`/`Stärke`, `origin`/`Herkunft`, `on_stock`/`Bestand`.
* The separator is detected: semicolon (Excel in Germany), comma or tab. Cells with separators or line breaks are put in double quotes (`""` for a quote).
* Several aromas in one cell are separated by comma or `|`.
* UTF-8 (a leading byte order mark is fine).

## XML

Root element with one child element per tobacco. Each field is an attribute or a child element; aromas are `<aroma>` elements, directly or inside an `<aromas>` element. See the example file.
