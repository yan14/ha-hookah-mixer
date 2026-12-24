# Import formats

🇬🇧 English · [🇩🇪 Deutsch](import.de.md)

"More → Tobacco kinds → Import kinds" reads a **JSON**, **CSV** or **XML** file. The file is read in your browser and turned into the same
list; nothing is sent anywhere except to your own Home Assistant. Before anything changes you see a preview (new,
changed, identical) and decide per tobacco with a tick. A tobacco is matched by brand and name. No tobacco is ever
deleted. Examples: [`tobaccos.json`](examples/tobaccos.json), [`tobaccos.csv`](examples/tobaccos.csv),
[`tobaccos.xml`](examples/tobaccos.xml) (made-up data).

## Import the shelf

"Shelf → Import shelf" (only without Larder) reads the same files, but only puts tobaccos on your shelf: known ones as
they are, their aromas are not changed. Unknown ones are listed and only created when you tick them. Entries with
`on_stock: no` are skipped, and nothing leaves your shelf. "Export shelf" writes such a file, with `on_stock` and, where
known, the grams as `stock_g` (for information, the import ignores them).

## Fields

| Field | Required | Meaning |
| --- | --- | --- |
| `brand` | yes | Brand (may be empty). |
| `name` | yes | Name of the tobacco. |
| `aromas` | no | Aromas in German or English. Unknown aromas are shown greyed out and skipped. |
| `base` | no | Leaf base: `virginia`, `dark`, `honey` or `other`. |
| `strength` | no | `light`, `medium` or `strong` (also `leicht`, `mittel`, `stark`, `1`, `2`, `3`). |
| `origin` | no | Country of origin, free text (up to 40 characters). |
| `on_stock` | no | `true`/`false`, `yes`/`no`, `ja`/`nein`, `1`/`0`. Ticked tobaccos are put on your own shelf when you apply the entry. |

`on_stock` only has an effect while the stock is **not** read from Larder. With Larder as the source the column is
ignored (the preview says so), because Larder stays the source of the stock.

Empty fields never overwrite what you already have: a missing `strength` keeps the old one.

## JSON

A list, or an object with a `tobaccos` list. `aromas` is a list (`notes` works as an alias).

## CSV

* First line is the header (required). Column names may be in English or German: `brand`/`Marke`,
  `name`/`Sorte`, `aromas`/`Aromen`, `base`/`Tabakblatt`, `strength`/`Stärke`, `origin`/`Herkunft`,
  `on_stock`/`Bestand`.
* The separator is detected: semicolon (Excel in Germany), comma or tab. Cells with separators or line breaks are
  put in double quotes (`""` for a quote).
* Several aromas in one cell are separated by comma or `|`.
* UTF-8 (a leading byte order mark is fine).

## XML

Root element with one child element per tobacco. Each field is an attribute or a child element; aromas are
`<aroma>` elements, directly or inside an `<aromas>` element. See the example file.
