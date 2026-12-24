# Mixmaker – Hookah Mixer

🇬🇧 English · [🇩🇪 Deutsch](README.de.md)

**What do I smoke today?** Mixmaker knows the hookah tobacco on your shelf and suggests mixes that taste good together. Pick a flavour, or let it surprise you: you see how well the tobaccos fit, move the sliders and get the exact grams for your bowl. It runs as a page of its own in Home Assistant.

In Home Assistant only administrators see Mixmaker; the card with the mix of the day can be shown to everyone.

**[Try it in your browser](https://yan14.github.io/ha-hookah-mixer/?lang=en)**: the online demo with invented tobaccos, nothing to install (18+).

## What it looks like

The mixer on the phone: light, dark and with the bowl view.

<img src="docs/images/mixer-phone.png" alt="Mixer on a phone, light" width="260"> <img src="docs/images/mixer-phone-dark.png" alt="Mixer on a phone, dark" width="260"> <img src="docs/images/bowl-phone.png" alt="Mixer with the bowl view" width="260">

![Mixer on a large screen](docs/images/mixer-desktop.png)

| Shelf | My mixes |
| --- | --- |
| ![Shelf](docs/images/shelf-desktop.png) | ![My mixes](docs/images/my-mixes-desktop.png) |

| Statistics | Share a mix |
| --- | --- |
| ![Statistics](docs/images/statistics-desktop.png) | ![Share a mix](docs/images/share-desktop.png) |

The pictures show invented tobaccos. The dashboard speaks English and German and follows the language of Home Assistant.

## In short

- **Find a mix:** suggestions for the tobacco you picked, or a complete mix with one tap.
- **Weigh it right:** sliders for the shares, exact grams for bowls, pods and several rounds.
- **Know your shelf:** what you have, what is open and what is almost empty.
- **Remember the good ones:** stars, names, notes and a diary. Mixmaker learns your taste from them.
- **For guests too:** leave out flavours, note who likes what, and try variations of a mix side by side.
- **Around it:** share mixes, what to buy, travel bag, statistics, backup.

You need no other integration: tick what you own on the shelf, or import a list. If you keep your stock in [Home Assistant Larder](https://github.com/yan14/ha-larder), Mixmaker can read it from there: [with and without Larder](docs/larder.md).

> **For adults only (18+).** Mixmaker sells nothing and does not advertise tobacco. Smoking harms your health.

## Installation

1. In HACS, add a custom repository: `https://github.com/yan14/ha-hookah-mixer`, category *Integration*.
2. Install "Mixmaker – Hookah Mixer", restart Home Assistant, then add the integration under *Settings → Devices & services*.
3. Open "Mixmaker" in the sidebar (admins only).

## The first five minutes

1. Under "Shelf" tap "Put tobacco on the shelf" and choose what you have at home. If the search does not find a kind, create it there with "Create as a new kind" and its flavours. With Larder your stock is already there.
2. In the "Mixer" tap "Mix and match". You get a finished mix, "Mix again" makes a new one around the same tobacco.
3. Move the sliders until you like it and set the amount for your bowl at the top. The number from 0 to 10 says how well the flavours go together: from 7 good, from 8 great, below 5 hardly.
4. Give it stars or a name. The mix is now under "My mixes".

Larder is optional. To use it you need [Larder](https://github.com/yan14/ha-larder) 7.9 or newer (action `larder.get_stock`); see [With and without Larder](docs/larder.md). Larder 7.15.1 adds opened date, prices, weights and the gram deduction, 7.16 undo, live changes, barcodes and pictures.

## All functions

- **Step by step:** choose one tobacco and get suggestions that fit. Add a second one and the suggestions are recalculated for the combination.
- **Mix and match:** choose one tobacco and let the mixer build a mix around it. It is weighted randomness, not "the best hit", so you do not get the same mix every time. Recent mixes are avoided.
- **Hold on to it:** a lock on every tobacco says what stays when you mix again. The base tobacco is locked at first; open it for something completely new, or lock what you like.
- **Replace one tobacco:** "Replace" lists similar tobaccos from your shelf and others that go with the rest, each with the match of the whole mix after the change. The share stays the same.
- **Where the score comes from:** a tap on the score shows the points it is made of, and what base, partner, accent and fresh mean.
- **Repeated flavours:** if two tobaccos of a mix bring the same flavour (peach twice, say), the mix card says so, the fit score drops, mix and match avoids it and the shares are a bit smaller for the repeat. Cooling flavours, vanilla and cream may repeat.
- **Recipe templates:** fixed mix patterns like cocktail specs: Sour, Dessert, Long drink and Berry bowl. A template names roles (base, partner, accent, fresh finish) and a taste direction; mix and match fills it from your shelf. Pick one on the Mixer tab or let the mixer choose. Under "More → Recipe templates" you make your own, copy a built-in one, or turn a mix into a template.
- **What to buy:** "More → What to buy" lists the tobacco that alone is missing for your well rated mixes, and tobaccos that go very well with many on your shelf and bring something new.
- **Costs and real consumption (Larder 7.16):** What a mix costs in total and per bowl, the last price per shop and the price history of a tobacco. The statistics show what was really smoked: grams and costs per month, most smoked tobaccos and mixes.
- **Running low:** The minimum stock of a product in Larder counts as almost empty, else your own limit, and you see for about how many days a tobacco lasts.
- **Use it up:** Tick "Use up" next to Mix and match and the mixer prefers tobacco that has been open for long, expires soon or is only enough for one more bowl, and says so. With stock from Larder, tobaccos and mixes show for how many bowls they are good.
- **Shopping list:** One tap puts a tobacco on the shopping list, after asking. Larder 7.17 chooses the list, otherwise you pick a to-do list of Home Assistant.
- **Travel bag:** "More → Travel bag" adds up how many grams of which tobacco to take along for the mixes and bowls you plan, and marks what your stock does not cover.
- **Diary with the deduction:** On request, deducting a mix in Larder adds a diary entry with amount and cost.
- **Put tobacco on the shelf:** the big button on the shelf opens a search over all tobaccos Mixmaker knows; one tap and it is on your shelf. Only when it is missing do you create a new kind. With Larder you put it away there and it appears by itself.
- **Import and export:** the shelf passes on only what you really have ("Export shelf", with grams). The list of all kinds is under "More → Tobacco kinds", without your stock, prices or mixes.
- **Backup and restore:** "More → Backup and restore" saves everything you entered (own shelf, own and changed tobaccos, mixes with diary, templates, heads, travel bag, prices, history, settings) in one file. Restoring shows first what is in the file and replaces your data only after you confirm. Larder's stock is not touched.
- **Sliders:** one slider per tobacco, by finger, mouse or keyboard. The others follow so that the sum stays at 100 %, and the grams change while you move. An exact share can still be typed. The X takes a tobacco out of the mix.
- **Mixer view:** "More → Mixer view" switches between the smoke in the colours of the flavours and the bowl seen from above.
- **Wish for flavours:** "In the mood for" in the mixer takes single flavours, whole families or simply fruit, until midnight. The mixer sees to it that each wish is in the mix if your shelf allows it, and says so if not. The action `generate_mix` knows it as `wanted`.
- **Leave out flavours:** "Not today" in the mixer excludes single flavours or whole families until midnight. What must never be in a mix goes under "More → Guests and dislikes"; that counts for the mix of the day and the action as well. A tobacco you choose yourself may still go in, Mixmaker just mentions it.
- **Guests:** note what they like and dislike, then tap who is there. Disliked flavours are left out, and everybody finds something they like in the mix if that is possible; if not, Mixmaker says why. The names stay in Home Assistant: they are in the backup, but never in shared mixes, QR codes or exported lists.
- **Variations:** "Try a variation" makes a second version of a saved mix, with other shares or another tobacco. The original stays as it is. "Compare" shows both side by side with the differences, your stars and the winner.
- **Shelf cards:** a ring per tobacco shows how full your packs are (without a known pack size it assumes 200 g, which you can change). Tap a card for flavours, pack data and everything you can do with it; "On the shelf", "Open" and "Almost empty" are one tap away.
- **Grams:** enter how many grams you need and get the amount per tobacco with one decimal place. The sum always matches.
- **Heads and pods:** save profiles with the grams per piece (a bowl, or a pod of about 12 g) and how many pieces you usually use. Two identical pods give a 24 g mix: pick the profile and the count and the grams are filled in. One profile can be the default. Further rounds (a second head, guests) add up, and the amounts per tobacco cover the whole session.
- **My mixes:** here is every mix you saved, named, rated or marked as a favourite, and how often you smoked it (counted when you deduct it in Larder, with a diary entry, and without Larder with "Smoked today"). What mix and match made stands separately below under "Suggested lately" until you keep it. Good ratings make the tobaccos and pairs of a mix a bit more likely in mix and match and in the suggestions.
- **Dashboard:** every tobacco has the colour of its main flavour. Light and dark follow Home Assistant, the font comes with the integration and nothing is loaded from elsewhere. It works from phone to desktop widths and shows its own menu button on phones to open the sidebar.
- **Picker:** brand tiles, one search field (name, brand, flavour in German or English) and filters (category, leaf, flavour, strength, origin) on the shelf, in the list of kinds and when you choose a tobacco in the mixer. The filters are remembered in your browser.
- **Your shelf:** by default only tobacco you actually have is suggested. Without Larder you tick the shelf yourself. With [Larder 7.9+](https://github.com/yan14/ha-larder) the stock is read through its public action `larder.get_stock` (area "Genuss / Hobby"): a tobacco counts as available when it is on stock, the grams are checked against the mix, and you can pick which Larder places count: an area or one compartment of it (e.g. only "Travel bag" today, only "Cellar shelf 1" tomorrow). For a compartment its packs are added up exactly (Larder 7.13+; older versions only give an upper limit). Larder products the dataset does not know show up without notes, so you can add them. On its own Larder is only read; packs are taken out or opened only when you confirm it with a click. If Larder is missing or does not answer, your own shelf is used.
- **Flavour data:** the repository ships a small open dataset (`custom_components/hookah_mixer/data/flavors.json`: brand, flavour, notes, leaf base). You can correct the notes of any tobacco or add your own in the dashboard. Contributions to the dataset are welcome as pull requests or issues.
- **Your taste and stand-ins:** "My mixes" shows which flavours you like and like less, taken from your ratings. If a tobacco of a saved mix is not on your shelf, the mixer suggests similar ones that still fit and swaps them in with one click.
- **More page:** the "More" entry in the bottom bar opens a page with statistics, what to buy, travel bag, settings, the list of tobacco kinds, guests and dislikes, mixer view, profiles, recipe templates and backup.
- **Statistics:** "More → Statistics" shows what you smoke most, which tobaccos on your shelf you never smoked, your best rated mixes, favourite brands and what you used up or added lately, for the last 30 days, the year or all time.
- **History per tobacco:** the editor lists when a tobacco was put on or taken off the shelf, used up, or appeared in or vanished from the Larder stock (the last ten entries).
- **Share a mix:** the share button on the mixer and in "My mixes" gives a readable text (tobaccos, shares, grams, note) with a compact code at the end. Copy it, or save it as a file. Text and code hold the name, the note, tobaccos, shares and grams, nothing about your stock. The QR code comes without the note.
- **QR code:** "As QR picture" makes a picture with the name of the mix below the code. As a link it opens a small page for everyone; the mix is only in the link and is sent to no server. As a plain Mixmaker code it works without any web page. Read codes under "My mixes" with a photo, a saved picture or the camera (the camera needs HTTPS). Your note is never in the picture.
- **Read a mix:** paste a shared text or code (or pick the file) in "My mixes". You see a preview first; tobaccos you do not know are only added, as own tobaccos without flavours and not on your shelf, if you confirm.
- **Session diary:** per saved mix you note the setup (HMD, chimney, foil or e-HMD, bowl type and a description), the heat-up and the smoking phase with coals, layout and duration, or with minutes and degrees for an e-HMD. Earlier entries are offered as suggestions. The diary is searchable in "My mixes".
- **Pack data and costs:** per tobacco you can enter the opened date, the price per pack and the grams per pack. Mixmaker shows how long a pack has been open (with a hint after 60 days), the price per gram and the cost of a mix. The shelf shows the price per pack, "Data missing" lists the tobaccos without a price or pack size, and a mix without a cost says which tobacco is to blame; a tap leads there.
- **Nothing gets lost by accident:** every mix from mix and match stays under "Suggested lately", and the mix in the mixer is still there when you leave Mixmaker for a while. "Discard mix" removes it and keeps only the base tobacco; if the mix has a name, stars, a note or a diary, Mixmaker asks first.
- **Deduct what you smoked:** "Deduct in Larder" on the mix card takes the grams out of your stock after you confirm, and tells you per tobacco what was taken. Needs Larder 7.15.1. With Larder 7.16 you can undo it, also when you discard the mix, choose "Only if there is enough" (all or nothing), and find the name of the mix in Larder's history.
- **Packs at a glance:** with Larder the editor lists every pack with weights, fill level, opened, put-away and best-before (or use-by) date, price and picture; tobaccos that run low are marked.
- **Mixes per tobacco:** every tobacco shows how many saved mixes contain it and jumps to them; "My mixes" also has a tobacco filter.
- **Names and notes:** saved mixes can get an optional name and a short note (for example "less mint next time"); both are shown in "My mixes" and are searchable there.
- **Import:** "More → Tobacco kinds → Import kinds" reads a JSON, CSV or XML file with `brand`, `name`, `aromas` (German or English) and optionally `base`, `strength` (light/medium/strong), `origin` and `on_stock` (put it on your own shelf). Before anything changes you see a preview: what is new, what differs from your data (new notes green, dropped notes red; no tobacco is ever deleted) and what is identical (nothing happens). You decide per tobacco with a tick. Imported tobaccos are stored only in your Home Assistant and never leave it. The formats with examples are described in [docs/import.md](docs/import.md).
- **Strength and origin:** two optional fields per tobacco (editor, import), with filters and sorting in the picker. They are information only and do not change the score.
- **Used up:** a button on the shelf takes one pack out of Larder through its public action `larder.take` (with confirmation). Whether the tobacco then goes on the shopping list is set in Larder, per product. Without Larder it simply takes the tobacco off your shelf.

## Card for your dashboard

![Card with the mix of the day](docs/images/card.png)

Edit a dashboard, add a card and pick "Mixmaker". It shows the mix of the day or the last mix, and a button opens that mix in the mixer. There is nothing to install or register. In YAML:

```yaml
type: custom:mixmaker-card
show: day # or last
```

The card is visible to everyone who may see the dashboard; the button is only there for administrators.

## Sensors and actions

| Sensor | Shows |
| --- | --- |
| Last mix | the mix you mixed last, with shares and grams |
| Mix of the day | a daily suggestion from your shelf |
| Tobaccos almost empty | how many are below your threshold and which ones (only with Larder) |

`hookah_mixer.generate_mix` puts together a mix (optionally around a tobacco, with a template, and saved), `hookah_mixer.save_mix` saves one.

### The mix of the day on your phone

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fyan14%2Fha-hookah-mixer%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhookah_mixer%2Fmix_of_the_day.yaml)

The blueprint sends you the mix of the day with tobaccos and grams, at the time and on the weekdays you choose. A tap on the message opens Mixmaker. Without a mix there is no message. You can add actions of your own, a speaker for example. If you prefer YAML:

```yaml
triggers:
  - trigger: time
    at: "18:00:00"
actions:
  - action: notify.notify
    data:
      message: "Mix of the day: {{ states('sensor.mixmaker_mix_of_the_day') }}"
```

The entity ids follow the language of your Home Assistant; look them up under the device "Mixmaker".

## How it works

The flavour knowledge (families, notes, which combinations work) is our own, written for this project. It describes flavours in general terms such as sweet and tart, creamy and fresh, and does not depend on brands. You can correct it. Every suggestion comes with a reason code, which the dashboard turns into text in your language.

## Development

```
pip install -r requirements_test.txt
pytest -q
ruff check .
npx eslint@10
python scripts/build_demo.py _site && python scripts/browser_test.py _site   # needs playwright
```

The mixing logic is in `custom_components/hookah_mixer/engine/` and has no Home Assistant imports. The saved data is in `store/`, the commands of the dashboard in `api/`, and the dashboard in `frontend/`: the frame in `hookah-mixer-panel.js`, one file per page in `panel/`, without a build step. `scripts/browser_test.py` uses the dashboard in a real browser with the data of the online demo.

## License

MIT, see [LICENSE](LICENSE). The font [Outfit](https://github.com/Outfitio/Outfit-Fonts) in the `frontend` folder is under the SIL Open Font License 1.1 (`outfit-LICENSE.txt`). QR codes are read with [jsQR](https://github.com/cozmo/jsQR) (Apache License 2.0) and made with [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) (MIT), both in `frontend/qr`.
