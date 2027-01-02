# Home Assistant: card, sensors, backup

[← Back to the README](../../README.md) · 🇬🇧 English · [🇩🇪 Deutsch](../de/home-assistant.md)

## Dashboard

- **Dashboard:** every tobacco has the colour of its main flavour. Light and dark follow Home Assistant, the font comes with the integration and nothing is loaded from elsewhere. It works from phone to desktop widths and shows its own menu button on phones to open the sidebar.
- **On dashboard and phone:** "More → On dashboard and phone" explains in a few steps how the mix of the day gets on a dashboard and on your phone, and names the sensors with a button to copy them.
- **More page:** "More" in the bottom bar has four sections: "Everyday", "Overview", "Setup" and "Import and export". What is where says [Where do I find what?](find.md); the magnifier at the top right finds it, too.
- **Backup and restore:** "More → Backup and restore" saves everything you entered (own shelf, own and changed tobaccos, barcodes, timer plans, mixes with diary, templates, heads, travel bag, prices, history, settings) in one file. Restoring shows first what is in the file and replaces your data only after you confirm. Larder's stock is not touched.

## Card for your dashboard

![Card with the mix of the day](../images/card.png)

Edit a dashboard of your own (the start page "Overview" takes no cards), add a card and pick "Mixmaker". It shows the mix of the day or the last mix, and a button opens that mix in the mixer. There is nothing to install or register. In YAML:

```yaml
type: custom:mixmaker-card
show: day # or last, timer or menu
```

The card is visible to everyone who may see the dashboard; the buttons are only there for administrators. While a [session](timer.md) runs, the card also shows its next step and the time left. With `show: menu` it shows the [menu for guests](sharing.md) as soon as you release it there; it then has no buttons for anybody.

## Sensors and actions

| Sensor | Shows |
| --- | --- |
| Last mix | the mix you smoked last or saved with an action, with shares and grams |
| Mix of the day | a daily suggestion from your shelf |
| Timer: next step | what the running [session](timer.md) is counting towards, with text and temperature |
| Timer: next step at | when that step is due |
| Tobaccos almost empty | how many are below your threshold and which ones (needs grams, from Larder or your own packs) |
| Menu for guests | how many mixes are on it, with name, flavours and strength; 0 as long as you do not release it for other users |
| Cleaning due | how many parts you wanted to clean, which ones, and for how many days they are due ([cleaning](mixes.md#cleaning)) |
| Own limit | *Below the limit*, *Reached* or *Break* (`free`, `reached`, `break`), without numbers. The sensor is only there while you have set [your own limit](mixes.md#your-own-limit) |
| Open tobaccos | how many have a date of opening, which ones and for how many days |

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

### Ask by voice: *What do I smoke today?*

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fyan14%2Fha-hookah-mixer%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhookah_mixer%2Fask_for_the_mix.yaml)

Import the blueprint, create an automation from it and save it. After that Assist, the voice assistant of Home Assistant, answers *What do I smoke today?* or *Was rauche ich heute?* with the mix of the day and its grams, spoken or in the chat. You can add questions of your own. Mixmaker cannot register the questions itself, because Home Assistant takes own sentences only from automations or from files of yours.

The answer names tobaccos and amounts only, no guests and not the name of the mix. Nothing is saved or deducted.

#### With Alexa

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fyan14%2Fha-hookah-mixer%2Fblob%2Fmain%2Fblueprints%2Fscript%2Fhookah_mixer%2Fsay_mix.yaml)

Alexa knows questions of your own only as a routine. So the way leads through a script:

1. Import the blueprint, create a script from it and choose your speaker. With the integration [Alexa Devices](https://www.home-assistant.io/integrations/alexa_devices/) an Echo has an entity for speaking. Choose other speakers as a media player with a voice.
2. Expose the script to Alexa, through Home Assistant Cloud or your own [Alexa Smart Home Skill](https://www.home-assistant.io/integrations/alexa.smart_home/), and let Alexa search for devices. The script appears as a scene.
3. Create a routine in the Alexa app: your sentence is the trigger, this scene is the action.

For scripts of your own, `hookah_mixer.say_mix` returns the sentence in the field `text`, for the mix of the day (`day`), the last one (`last`) or a saved mix by its name.

### Be reminded to clean

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fyan14%2Fha-hookah-mixer%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhookah_mixer%2Ftime_to_clean.yaml)

The blueprint sends a message to your phone when something is due under "More → Cleaning": the day after, and then again after a pause until you tap "Cleaned". Without it there is no message.

### Reminder of packs that are open for long

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fyan14%2Fha-hookah-mixer%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhookah_mixer%2Fopen_for_long.yaml)

You get a message when a tobacco has been open for longer than the days you set, together with a mix that uses it up. Every tobacco comes up on the first day after the limit and then once per pause, every 14 days by default. A tobacco that was already open for longer when you set this up therefore comes up after one pause at the latest. If Home Assistant is off at that time, the message comes the next time round.

The days count from the date of opening you entered or the one of Larder. Tobaccos without a date are left out. The sensor names the 30 that have been open the longest.
