# Hookah Mixer

🇬🇧 English · [🇩🇪 Deutsch](README.de.md)

A Home Assistant integration that helps you mix hookah tobacco: pick a flavour and see what goes well with it, let it put together a surprise mix, and get the grams for your bowl. It is an add-on for [Home Assistant Larder](https://github.com/yan14/ha-larder), which keeps your stock and shopping list.

> **Status: early development.** The mixing core is in place and tested. The link to your Larder stock and the dashboard are still to come, so there is nothing to see in Home Assistant yet.

## What it will do

- **Step by step:** choose one tobacco and get suggestions that fit. Add a second one and the suggestions are recalculated for the combination.
- **Mix and match:** choose one tobacco and let the mixer build a mix around it. It is weighted randomness, not "the best hit", so you do not get the same mix every time. Recent mixes are avoided.
- **Grams:** enter how many grams you need and get the amount per tobacco with one decimal place. The sum always matches.
- **Your stock:** by default only tobacco you actually have is suggested. Taking grams out of stock is a manual step with a confirmation.

## How it works

The flavour knowledge (families, notes, which combinations work) is our own, written for this project. It describes flavours in general terms such as sweet and tart, creamy and fresh, and does not depend on brands. You can correct it. Every suggestion comes with a reason code, which the dashboard turns into text in your language.

## Installation

Not released yet. Once it is, you will find it in HACS (custom repository `https://github.com/yan14/ha-hookah-mixer`, category *Integration*).

## Development

```
pip install -r requirements_test.txt
pytest -q
ruff check .
```

The mixing logic is in `custom_components/hookah_mixer/engine/` and has no Home Assistant imports.

## License

MIT, see [LICENSE](LICENSE). Tobacco products are for adults only; this project only helps with planning and does not sell or promote them.
