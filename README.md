# Hookah Mixer

🇬🇧 English · [🇩🇪 Deutsch](README.de.md)

A Home Assistant integration that helps you mix hookah tobacco: pick a flavour and see what goes well with it, let it put together a surprise mix, and get the grams for your bowl. It is an add-on for [Home Assistant Larder](https://github.com/yan14/ha-larder), which keeps your stock and shopping list.

> **Status: early release (0.14.0).** The mixing core and a first dashboard (sidebar panel "Mixmaker", admins only) are in place. Your stock can be read from Larder (7.9 or newer); without Larder you tick what you own on the *Shelf* tab.

## What it will do

- **Step by step:** choose one tobacco and get suggestions that fit. Add a second one and the suggestions are recalculated for the combination.
- **Mix and match:** choose one tobacco and let the mixer build a mix around it. It is weighted randomness, not "the best hit", so you do not get the same mix every time. Recent mixes are avoided.
- **Repeated flavours:** if two tobaccos of a mix bring the same flavour (peach twice, say), the mix card says so, the fit score drops, mix and match avoids it and the shares are a bit smaller for the repeat. Cooling flavours, vanilla and cream may repeat.
- **Recipe templates:** fixed mix patterns like cocktail specs: Sour, Dessert, Long drink and Berry bowl. A template names roles (base, partner, accent, fresh finish) and a taste direction; mix and match fills it from your shelf. Pick one on the Mixer tab or let the mixer choose.
- **Grams:** enter how many grams you need and get the amount per tobacco with one decimal place. The sum always matches.
- **Heads and pods:** save profiles with the grams per piece (a bowl, or a pod of about 12 g) and how many pieces you usually use. Two identical pods give a 24 g mix: pick the profile and the count and the grams are filled in. One profile can be the default. Further rounds (a second head, guests) add up, and the amounts per tobacco cover the whole session.
- **My mixes:** press "Mixed" on a mix you made, rate it with stars or mark it as a favourite, and open it again later. Mixes you throw away are not listed. Good ratings make the tobaccos and pairs of a mix a bit more likely in mix and match and in the suggestions.
- **Dashboard:** follows your Home Assistant theme (light and dark), works from phone to desktop widths and shows its own menu button on phones to open the sidebar.
- **Picker:** brand tiles, one search field (name, brand, flavour in German or English) and filters (category, leaf, flavour, only my shelf) on the Shelf tab and when you choose a tobacco in the mixer. The filters are remembered in your browser.
- **Your shelf:** by default only tobacco you actually have is suggested. Without Larder you tick the shelf yourself. With [Larder 7.9+](https://github.com/yan14/ha-larder) the stock is read through its public action `larder.get_stock` (area "Genuss / Hobby"): a tobacco counts as available when it is on stock, the grams are checked against the mix, and you can pick which Larder places count: an area or one compartment of it (e.g. only "Travel bag" today, only "Cellar shelf 1" tomorrow). For a compartment the grams are an upper limit, because Larder reports amounts per area. Larder products the dataset does not know show up without notes, so you can add them. Larder is only read, nothing is taken out; a manual, confirmed gram deduction comes later with Larder 7.15. If Larder is missing or does not answer, your own shelf is used.
- **Flavour data:** the repository ships a small open dataset (`custom_components/hookah_mixer/data/flavors.json`: brand, flavour, notes, leaf base). You can correct the notes of any tobacco or add your own in the dashboard. Contributions to the dataset are welcome as pull requests or issues.
- **Your taste and stand-ins:** "My mixes" shows which flavour notes you like and like less, taken from your ratings. If a tobacco of a saved mix is not on your shelf, the mixer suggests similar ones that still fit and swaps them in with one click.
- **Profiles:** the "More" entry in the bottom bar opens the profiles screen for your heads and pods.
- **Names and notes:** saved mixes can get an optional name and a short note (for example "less mint next time"); both are shown in "My mixes" and are searchable there.
- **Import:** the shelf tab reads a JSON, CSV or XML file with `brand`, `name`, `aromas` (German or English) and optionally `base`, `strength` (light/medium/strong), `origin` and `on_stock` (put it on your own shelf). Before anything changes you see a preview: what is new, what differs from your data (new notes green, dropped notes red; no tobacco is ever deleted) and what is identical (nothing happens). You decide per tobacco with a tick. Imported tobaccos are stored only in your Home Assistant and never leave it. The formats with examples are described in [docs/import.md](docs/import.md).
- **Strength and origin:** two optional fields per tobacco (editor, import), with filters and sorting in the picker. They are information only and do not change the score.
- **Used up:** a button on the shelf takes one pack out of Larder through its public action `larder.take` (with confirmation). Whether the tobacco then goes on the shopping list is set in Larder, per product. Without Larder it simply takes the tobacco off your shelf.

## Screenshots

Made with example data (the built-in dataset, no personal data).

| Mixer | My mixes | Shelf |
| --- | --- | --- |
| ![Mixer on a large screen](docs/images/mixer-desktop.png) | ![My mixes](docs/images/my-mixes-desktop.png) | ![Shelf](docs/images/shelf-desktop.png) |

On a phone the tab bar sits at the bottom and the menu button stays in the top bar:

<img src="docs/images/mixer-phone.png" alt="Mixer on a phone" width="320">

## How it works

The flavour knowledge (families, notes, which combinations work) is our own, written for this project. It describes flavours in general terms such as sweet and tart, creamy and fresh, and does not depend on brands. You can correct it. Every suggestion comes with a reason code, which the dashboard turns into text in your language.

## Installation

1. In HACS, add a custom repository: `https://github.com/yan14/ha-hookah-mixer`, category *Integration*.
2. Install "Hookah Mixer", restart Home Assistant, then add the integration under *Settings → Devices & services*.
3. Open "Mixmaker" in the sidebar (admins only).

Larder connection: needs [Larder](https://github.com/yan14/ha-larder) 7.9 or newer (action `larder.get_stock`). Without Larder you keep your own shelf. The gram deduction follows with Larder 7.15.

## Development

```
pip install -r requirements_test.txt
pytest -q
ruff check .
```

The mixing logic is in `custom_components/hookah_mixer/engine/` and has no Home Assistant imports.

## License

MIT, see [LICENSE](LICENSE). Tobacco products are for adults only; this project only helps with planning and does not sell or promote them.
