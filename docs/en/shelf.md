# Shelf, tobacco kinds and barcodes

[← Back to the README](../../README.md) · 🇬🇧 English · [🇩🇪 Deutsch](../de/shelf.md)

## Shelf and tobacco kinds

- **Your shelf:** by default only tobacco you actually have is suggested. You tick it yourself, or your stock comes from Larder. Then you can choose which places count, for example only "Travel bag" today ([with and without Larder](larder.md)).
- **Put tobacco on the shelf:** the big button on the shelf opens a search over all tobaccos Mixmaker knows; one tap and it is on your shelf. Only when it is missing do you create a new kind. With Larder you put it away there and it appears by itself.
- **Shelf cards:** a ring per tobacco shows how full your packs are (without a known pack size it assumes 200 g, which you can change). Tap a card for flavours, pack data and everything you can do with it; "On the shelf", "Open" and "Almost empty" are one tap away. Under "Open" the tobacco that has been open the longest comes first. In the filters you can also sort by "Least left" or "Most left" when your stock comes from Larder.
- **Mix with this one:** the button on the card starts the mixer with this tobacco and makes a mix right away, with your wishes for today.
- **Picker:** brand tiles, one search field (name, brand, flavour in German or English) and filters (category, leaf, flavour, strength, origin) on the shelf, in the list of kinds and when you choose a tobacco in the mixer. The filters are remembered in your browser.
- **Mixes per tobacco:** every tobacco shows how many saved mixes contain it and jumps to them; "My mixes" also has a tobacco filter.
- **Used up:** a button on the shelf takes the tobacco off your shelf; with Larder it takes one pack out there, after asking.
- **History per tobacco:** "History" on the card (with Larder "Packs and history", along with the prices per shop) and the editor list when a tobacco was put on or taken off the shelf, used up, or appeared in or vanished from the Larder stock (the last ten entries).
- **Strength and origin:** two optional fields per tobacco (editor, import), with filters and sorting in the picker. They are information only and do not change the score.
- **Your impression:** on the shelf card and in the editor you rate a tobacco: taste and tolerability from 1 to 5, how much heat it takes, and a note. All of it is optional, and you can filter and sort by it. Mix and match and the suggestions prefer what you like; a tobacco with 1 for tolerability is never drawn by itself. If you pick one yourself, the mixer only says so. It also says when a tobacco that needs little heat meets one that needs much. This is only your impression and no medical advice. It stays in your Home Assistant and in the backup, and is never in shared mixes, QR codes or lists.
- **Flavour data:** the repository ships a small open dataset (`custom_components/hookah_mixer/data/flavors.json`: brand, flavour, notes, leaf base). You can correct the notes of any tobacco or add your own in the dashboard. Contributions to the dataset are welcome as pull requests or issues.
- **Import:** "More → Tobacco kinds → Import kinds" reads a JSON, CSV or XML file with `brand`, `name`, `aromas` (German or English) and optionally `base`, `strength` (light/medium/strong), `origin` and `on_stock` (put it on your own shelf). Before anything changes you see a preview: what is new, what differs from your data (new notes green, dropped notes red; no tobacco is ever deleted) and what is identical (nothing happens). You decide per tobacco with a tick. Imported tobaccos are stored only in your Home Assistant and never leave it. The formats with examples are described in [Import formats](import.md).
- **Import and export:** the shelf passes on only what you really have ("Export shelf", with grams). The list of all kinds is under "More → Tobacco kinds", without your stock, prices or mixes.

## Barcodes

- **Recognise a pack by its barcode:** a pack in Larder with a name Mixmaker does not know, or a number typed into the search of "Put tobacco on the shelf", is looked up in your barcode list. Mixmaker suggests the kind with its flavours and pack size, you confirm once with "That is right". From then on the pack is always recognised.
- **Scan:** "Scan barcode" under "Put tobacco on the shelf" and in the editor of a tobacco opens the camera: the scanner of the Home Assistant app, or the camera in the browser (needs HTTPS). In a browser "Take a photo" also works without HTTPS. Pictures are read on your device and sent nowhere. You can always search or type the number instead. With Larder, "Scan in Larder" opens putting away there right away.
- **Your barcode list:** "More → Tobacco kinds → Barcodes" reads a list from a file, or takes over what Larder knows (Larder 7.31, before that only the packs in stock). A preview says what is new and what differs. A list creates no tobaccos and changes no stock. Mixmaker ships no list and downloads none.
- **By hand:** the editor of a tobacco has a field for its barcodes. For a pack that is not recognised, "Assign it yourself" searches your tobaccos.
- **Nothing is guessed:** a barcode that is on two tobaccos is only reported. A tobacco that is in stock under its own name is never moved by a barcode.
- **Also in the kinds:** the import and export of tobacco kinds carry the barcodes along, see [Import formats](import.md#barcodes).
