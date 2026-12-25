# Contributing

[← Back to the README](README.md)

Bugs and ideas are welcome as an [issue](https://github.com/yan14/ha-hookah-mixer/issues), changes as a pull request. Please use only invented tobaccos in tests, examples and pictures.

## Tests

```
pip install -r requirements_test.txt
pytest -q
ruff check .
npx eslint@10
python scripts/build_demo.py _site && python scripts/browser_test.py _site   # needs playwright
```

The browser test uses the dashboard in a real browser with the data of the online demo, on phone and desktop, light and dark, in both languages. The same checks run for every push ("Validate"), together with hassfest and the HACS check.

## Structure

The mixing logic is in `custom_components/hookah_mixer/engine/` and has no Home Assistant imports. The saved data is in `store/`, the commands of the dashboard in `api/`, and the dashboard in `frontend/`: the frame in `hookah-mixer-panel.js`, one file per page in `panel/`, without a build step.

| Folder | What is in it |
| --- | --- |
| `docs/en`, `docs/de` | the documentation, one page per topic; a test checks the links and the names of the buttons |
| `docs/demo` | the online demo: small stand-ins for Home Assistant and Larder, invented tobaccos |
| `tests/storage` | files as older versions wrote them; new parts of the saved data need a new sample (`scripts/storage_sample.py`) |

All texts of the dashboard are in `frontend/panel/texts.js`, in German and English with the same keys.

## The demo on your computer

```
python scripts/build_demo.py _site
python -m http.server -d _site
```

Then open `http://localhost:8000`.

## How the flavour knowledge works

The flavour knowledge (families, notes, which combinations work) is our own, written for this project. It describes flavours in general terms such as sweet and tart, creamy and fresh, and does not depend on brands. You can correct it. Every suggestion comes with a reason code, which the dashboard turns into text in your language.

The dataset is `custom_components/hookah_mixer/data/flavors.json` (brand, flavour, notes, leaf base), additions are welcome. The families and which of them go together are in `engine/`. Please describe flavours in your own words and copy no lists from shops or other sites.

## Releases

1. Raise the version in `custom_components/hookah_mixer/manifest.json` and describe the changes in [CHANGELOG.md](CHANGELOG.md).
2. When "Validate" is green on `main`, the workflow makes the tag and the release from it.
3. After that the online demo is published.
