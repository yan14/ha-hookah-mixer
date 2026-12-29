# Installation and first steps

[← Back to the README](../../README.md) · 🇬🇧 English · [🇩🇪 Deutsch](../de/installation.md)

## Installation

1. Search HACS for "Mixmaker". If it is not found yet, add a custom repository: `https://github.com/yan14/ha-hookah-mixer`, category *Integration*.
2. Install "Mixmaker – Hookah Mixer", restart Home Assistant, then add the integration under *Settings → Devices & services*.
3. Open "Mixmaker" in the sidebar (admins only).

**Without HACS:** copy the folder `custom_components/hookah_mixer` of the [latest release](https://github.com/yan14/ha-hookah-mixer/releases/latest) into the folder `custom_components` of your Home Assistant and restart it.

**Updates** come through HACS as well. Restart Home Assistant afterwards. If the dashboard still looks old, reload the page in the browser or close and open the app.

**Who sees what:** only administrators see Mixmaker in the sidebar. The [card with the mix of the day](home-assistant.md#card-for-your-dashboard) can be shown to everyone.

## The first five minutes

1. Under "Shelf" tap "Put tobacco on the shelf" and choose what you have at home. If the search does not find a kind, create it there with "Create as a new kind" and its flavours. "Save and next" keeps the brand, so several kinds go quickly one after the other. With Larder your stock is already there.
2. In the "Mixer" tap "Mix and match". You get a finished mix, "Mix again" makes a new one around the same tobacco.
3. Move the sliders until you like it and set the amount for your bowl at the top. The number from 0 to 10 says how well the flavours go together: from 7 good, from 8 great, below 5 hardly.
4. Give it stars or a name. The mix is now under "My mixes".

## What comes next

- You have a list of your tobaccos? [Import it](import.md).
- You keep your stock in Larder? [With and without Larder](larder.md) says what it adds and which version you need.
- The mix of the day on your dashboard or phone: [Home Assistant](home-assistant.md).
