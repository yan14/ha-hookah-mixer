# Home Assistant: card, sensors, backup

[← Back to the README](../../README.md) · 🇬🇧 English · [🇩🇪 Deutsch](../de/home-assistant.md)

## Dashboard

- **Dashboard:** every tobacco has the colour of its main flavour. Light and dark follow Home Assistant, the font comes with the integration and nothing is loaded from elsewhere. It works from phone to desktop widths and shows its own menu button on phones to open the sidebar.
- **On dashboard and phone:** "More → On dashboard and phone" explains in a few steps how the mix of the day gets on a dashboard and on your phone, and names the sensors with a button to copy them.
- **More page:** the "More" entry in the bottom bar opens a page with statistics, what to buy, travel bag, settings, the list of tobacco kinds, guests and dislikes, mixer view, profiles, recipe templates and backup.
- **Backup and restore:** "More → Backup and restore" saves everything you entered (own shelf, own and changed tobaccos, barcodes, timer plans, mixes with diary, templates, heads, travel bag, prices, history, settings) in one file. Restoring shows first what is in the file and replaces your data only after you confirm. Larder's stock is not touched.

## Card for your dashboard

![Card with the mix of the day](../images/card.png)

Edit a dashboard of your own (the start page "Overview" takes no cards), add a card and pick "Mixmaker". It shows the mix of the day or the last mix, and a button opens that mix in the mixer. There is nothing to install or register. In YAML:

```yaml
type: custom:mixmaker-card
show: day # or last or timer
```

The card is visible to everyone who may see the dashboard; the buttons are only there for administrators. While a [session](timer.md) runs, the card also shows its next step and the time left.

## Sensors and actions

| Sensor | Shows |
| --- | --- |
| Last mix | the mix you smoked last or saved with an action, with shares and grams |
| Mix of the day | a daily suggestion from your shelf |
| Timer: next step | what the running [session](timer.md) is counting towards, with text and temperature |
| Timer: next step at | when that step is due |
| Tobaccos almost empty | how many are below your threshold and which ones (only with Larder) |

`hookah_mixer.generate_mix` puts together a mix (optionally around a tobacco, with a template, with or without certain flavours, to use up what is open, and saved), `hookah_mixer.save_mix` saves one. The actions for the timer are described [there](timer.md#in-automations).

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
