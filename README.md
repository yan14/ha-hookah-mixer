# Mixmaker – Hookah Mixer

[🇩🇪 Deutsch](README.de.md) · 🇬🇧 English

**What do I smoke today?** Mixmaker knows the hookah tobacco on your shelf and suggests mixes that taste good together, with the exact grams for your bowl. It runs as a page of its own in Home Assistant, made for the phone.

<p align="center">
<img src="docs/images/mixer-phone.png" width="250" alt="Mixer on a phone, light">
<img src="docs/images/mixer-phone-dark.png" width="250" alt="Mixer on a phone, dark">
<img src="docs/images/bowl-phone.png" width="250" alt="Mixer with the bowl view">
</p>

> **For adults only (18+).** Mixmaker sells nothing and does not advertise tobacco. Smoking harms your health.

## What Mixmaker does

- 🎲 **Find a mix:** a complete mix with one tap, or suggestions for the tobacco you picked
- ⚖️ **Weigh it right:** sliders for the shares, exact grams for bowls, pods and several rounds
- 🫙 **Know your shelf:** what you have, what is open and what is almost empty
- 🔖 **Recognise packs** by their barcode, with flavours and pack size from your own list
- ⭐ **Remember the good ones:** stars, notes and a diary, from which Mixmaker learns your taste
- ⏱️ **Timer for the session:** coals step by step or the heat plan of your e-HMD, told on phone and speakers
- 👥 **Have guests and share:** note who likes what, pass a mix on as text, link or QR code
- 🛒 **Around it:** costs, what to buy, travel bag, statistics and backup

![Mixer on a large screen](docs/images/mixer-desktop.png)

<details>
<summary>More pictures: shelf, my mixes, statistics, sharing</summary>

![Shelf](docs/images/shelf-desktop.png)
![My mixes](docs/images/my-mixes-desktop.png)
![Statistics](docs/images/statistics-desktop.png)
![Share a mix](docs/images/share-desktop.png)

</details>

## Try it online

<img src="docs/images/demo-qr.png" align="right" width="140" alt="QR code that opens the demo">

The real dashboard with invented tobaccos, no installation and no Home Assistant needed. Nothing is saved.

- ▶ **[Start the demo](https://yan14.github.io/ha-hookah-mixer/?lang=en)** (18+)
- 👣 **[Demo with a short tour](https://yan14.github.io/ha-hookah-mixer/?lang=en&tour=1)**: the most important things in six steps

On a computer? The QR code opens the demo on your phone.

<br clear="right">

## Installation

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=yan14&repository=ha-hookah-mixer&category=integration)

1. Search HACS for **Mixmaker** and download **Mixmaker – Hookah Mixer**. Not found yet? Use the button above, or add `https://github.com/yan14/ha-hookah-mixer` as a custom repository, category *Integration*.
2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → Mixmaker**.

Without HACS, updates and who sees what: [Installation in detail](docs/en/installation.md).

## First steps

Open **Mixmaker** in the sidebar (administrators only).

1. **Fill the shelf:** tap "Put tobacco on the shelf" and choose what you have at home.
2. **Mix:** tap "Mix and match" in the mixer. "Mix again" makes a new one around the same tobacco.
3. **Adjust:** move the sliders and set the amount for your bowl. The number from 0 to 10 says how well it fits, from 7 it is good.
4. **Keep it:** give the mix stars or a name, then it is under "My mixes".

In detail: [The first five minutes](docs/en/installation.md#the-first-five-minutes).

## What's new?

> **1.34:** **🌡️ Tips for every mix** – how hot, how to fill, what to do when it scratches: by leaf and share, for your device, and your own good sessions come first.
>
> **1.33:** **📖 A menu for your guests** – they choose by flavour on your tablet, on their phone or on paper. And labels with a QR code for your containers.
>
> **1.32:** **🥣 Mixed first, smoked later** – several finished mixes can wait, the timer guesses nothing, and the diary shows what worked best.

All versions: [changelog](CHANGELOG.md).

## Documentation

| Page | Read this if you … |
| --- | --- |
| [Installation and first steps](docs/en/installation.md) | install without HACS or want more detail for the start |
| [Where do I find what?](docs/en/find.md) | look for a function |
| [Mixing, amounts and costs](docs/en/mixing.md) | want to know wishes, locks, templates, bowls, pods and costs |
| [Shelf, tobacco kinds and barcodes](docs/en/shelf.md) | put tobacco away, add kinds or use barcodes |
| [Import formats](docs/en/import.md) | have a list as JSON, CSV or XML |
| [My mixes, diary and statistics](docs/en/mixes.md) | rate, compare, write a diary, shop or pack for a trip |
| [Timer for a session](docs/en/timer.md) | want to be reminded of coals or temperatures |
| [Guests and sharing](docs/en/sharing.md) | mix for guests or pass on a mix |
| [Home Assistant](docs/en/home-assistant.md) | want the card, sensors, actions, the blueprint or a backup |
| [With and without Larder](docs/en/larder.md) | keep your stock in Larder |
| [Contributing](CONTRIBUTING.md) | want to develop, test or add flavours |

## Good to know

- **No other integration needed.** If you keep your stock in [Home Assistant Larder](https://github.com/yan14/ha-larder), Mixmaker can read it and take out what you smoked, after asking: [what it adds](docs/en/larder.md).
- **Languages:** English and German, following Home Assistant.
- **Your data stays with you.** Nothing is loaded from other sites, and your shelf only leaves Home Assistant when you export it yourself.
- **Found a bug or have an idea?** Please open an [issue](https://github.com/yan14/ha-hookah-mixer/issues).

## License

MIT, see [LICENSE](LICENSE). The font [Outfit](https://github.com/Outfitio/Outfit-Fonts) is under the SIL Open Font License 1.1, [jsQR](https://github.com/cozmo/jsQR) under the Apache License 2.0 and [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) under MIT.
