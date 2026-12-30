# Shelf, tobacco kinds and barcodes

[← Back to the README](../../README.md) · 🇬🇧 English · [🇩🇪 Deutsch](../de/shelf.md)

## Shelf and tobacco kinds

- **Your shelf:** by default only tobacco you actually have is suggested. You tick it yourself, or your stock comes from Larder. Then you can choose which places count, for example only "Travel bag" today ([with and without Larder](larder.md)).
- **Put tobacco on the shelf:** the big button on the shelf opens a search over all tobaccos Mixmaker knows; one tap and it is on your shelf. Only when it is missing do you create a new kind. With Larder you put it away there and it appears by itself.
- **Shelf cards:** a ring per tobacco shows how full your packs are (without a known pack size it assumes 200 g, which you can change). Tap a card for flavours, pack data and everything you can do with it; "On the shelf", "Open" and "Almost empty" are one tap away. Under "Open" the tobacco that has been open the longest comes first. In the filters you can also sort by "Least left" or "Most left" when the grams are known.
- **Not smoked for long:** an opened card says when you last smoked a tobacco, by the diary and, with Larder, by its history. The order "Not smoked lately" in the filters starts with what you have not touched since it came, then the longest ago; what nobody knows is at the end and says so. What was thrown away or went into a container does not count.
- **Filter by place:** when your stock comes from Larder or your own packs have places, choose a room or a compartment at the top of the shelf next to "Almost empty", only the travel bag for example. This only changes what you see; which places count for the mixer, too, is set under "More → Shelf source". The number says how many tobaccos lie there; the ring and the order then only count the amount in this place. The open card always says where a tobacco is.
- **More for the shelf:** the line below the big button says where your stock comes from and which places count. Behind it are "Shelf source", "What is missing" and the files. Packs of Larder that Mixmaker assigns to no tobacco yet are below it as one line with their number.
- **What is missing:** "More → What is missing" collects every gap on one page: tobaccos without flavours, price or pack size, packs that are not assigned, and mixes with a deleted tobacco. Each tobacco is there once, "Fill in" opens all fields together.
- **Mix with this one:** the button on the card starts the mixer with this tobacco and makes a mix right away, with your wishes for today.
- **Picker:** brand tiles, one search field (name, brand, flavour in German or English) and filters (category, leaf, flavour, strength, origin) on the shelf, in the list of kinds and when you choose a tobacco in the mixer. The filters are remembered in your browser.
- **Mixes per tobacco:** every tobacco shows how many saved mixes contain it and jumps to them; "My mixes" also has a tobacco filter.
- **Used up:** a button on the shelf takes the tobacco off your shelf; with Larder it takes one pack out there, after asking.
- **History per tobacco:** "History" on the card (with Larder "Packs and history", along with the prices per shop) and the editor list when a tobacco was put on or taken off the shelf, used up, or appeared in or vanished from the Larder stock (the last ten entries).
- **Strength and origin:** two optional fields per tobacco (editor, import), with filters and sorting in the picker. They are information only and do not change the score.
- **Your impression:** on the shelf card and in the editor you rate a tobacco: taste and tolerability from 1 to 5, how much heat it takes, and a note. All of it is optional, and you can filter and sort by it. Mix and match and the suggestions prefer what you like; a tobacco with 1 for tolerability is never drawn by itself. If you pick one yourself, the mixer only says so. It also says when a tobacco that needs little heat meets one that needs much. This is only your impression and no medical advice. It stays in your Home Assistant and in the backup, and is never in shared mixes, QR codes or lists.
- **Flavour data:** the repository ships a small open dataset (`custom_components/hookah_mixer/data/flavors.json`: brand, flavour, notes, leaf base). You can correct the notes of any tobacco or add your own in the dashboard. Contributions to the dataset are welcome as pull requests or issues.
- **Import:** "More → Import kinds" reads a JSON, CSV or XML file with `brand`, `name`, `aromas` (German or English) and optionally `base`, `strength` (light/medium/strong), `origin` and `on_stock` (put it on your own shelf). Before anything changes you see a preview: what is new, what differs from your data (new notes green, dropped notes red; no tobacco is ever deleted) and what is identical (nothing happens). You decide per tobacco with a tick. Imported tobaccos are stored only in your Home Assistant and never leave it. The formats with examples are described in [Import formats](import.md).
- **Import and export:** the shelf passes on only what you really have ("Export shelf", with grams). The list of all kinds is under "More → Tobacco kinds", without your stock, prices or mixes.

## Own packs without Larder

You do not have to enter anything: a tick is enough. With grams Mixmaker can do more, and you can start with a single tobacco.

- **Add a pack:** after "Put tobacco on the shelf", or on the card with "Enter grams" and "Add a pack": how much a full pack holds and how much is still in it (empty means full). Price, place, empty weight and several packs alike are under "Price, place and more". After a scan the pack size comes from your barcode list.
- **What you get:** rings, "Almost empty", how long it lasts, for how many bowls it is enough, "Use up", costs, and the check whether a mix has enough. The travel bag, the planned evening, the statistics and the sensor for almost empty tobaccos use the same numbers.
- **Deduct:** "Mixed", "Smoked" and "Only deduct" take the grams out of your packs after asking, the open pack first. A tobacco without an amount is left out. You can undo it for 30 days. When the last pack is empty, the tobacco leaves the shelf.
- **Places:** give a pack any place, such as *cellar* or *travel bag*. As soon as there is more than one, you can filter the shelf by it and choose under "Shelf source" which places count for the mixer. "Move" puts a pack or a part of it somewhere else; nothing is used up by that. Containers offer the same places.
- **Count the stock:** "More → Count the stock" goes through your shelf pack by pack: "That is right", "Empty" or another amount, also weighed with the pack. You can stop at any time and go on later in the same browser. At the end you see only the differences and book them together; that can be undone. The difference does not count as smoked, and what you smoked while counting stays deducted. It is also the quickest way to enter grams for the first time.
- **Prices:** every pack can have its own price. "History" shows how it changed, and the costs in the statistics use the price of that time.
- **Backup:** packs and what was taken out of them are in the backup. "Export shelf" and "Import shelf" carry the grams.

## Barcodes

- **Recognise a pack by its barcode:** a pack in Larder with a name Mixmaker does not know, or a number typed into the search of "Put tobacco on the shelf", is looked up in your barcode list. Mixmaker suggests the kind with its flavours and pack size, you confirm once with "That is right". From then on the pack is always recognised.
- **Scan:** "Scan barcode" under "Put tobacco on the shelf" and in the editor of a tobacco opens the camera: the scanner of the Home Assistant app, or the camera in the browser (needs HTTPS). In a browser "Take a photo" also works without HTTPS. Pictures are read on your device and sent nowhere. You can always search or type the number instead. With Larder, "Scan in Larder" opens putting away there right away.
- **Your barcode list:** "More → Barcode list" reads a list from a file, or takes over what Larder knows (Larder 7.31, before that only the packs in stock). A preview says what is new and what differs. A list creates no tobaccos and changes no stock. Mixmaker ships no list and downloads none.
- **By hand:** the editor of a tobacco has a field for its barcodes. For a pack that is not recognised, "Assign it yourself" searches your tobaccos.
- **Nothing is guessed:** a barcode that is on two tobaccos is only reported. A tobacco that is in stock under its own name is never moved by a barcode.
- **Also in the kinds:** the import and export of tobacco kinds carry the barcodes along, see [Import formats](import.md#barcodes).
