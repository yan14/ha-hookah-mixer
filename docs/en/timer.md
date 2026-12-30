# Timer for a session

[← Back to the README](../../README.md) · 🇬🇧 English · [🇩🇪 Deutsch](../de/timer.md)

You find it under "More → Timer" and as a button below a mix in the mixer.

## Start a session

Choose what you heat with and tap "Start session". Four plans come with Mixmaker:

| Plan | What happens |
| --- | --- |
| **Natural coal** | Turn the coals, coals ready, bowl hot, then reminders to remove the ash and to replace the coals, again and again until you end it |
| **Quick-light coal** | The same with fewer and shorter steps |
| **e-HMD** | Start at 310 degrees, heated up after 8 minutes, 285 degrees after 13, done and 265 degrees after 18 |
| **Xkah Auto / Classic** | The fixed programme of the head: preheated after 8 minutes, almost over after 55, the round ends after 58 |

- One tap starts all steps. The page shows what comes next, the time left and the time of the whole session. On every other page a line above the bar shows the next step.
- A step can wait for "Done", for example until the coals are on the bowl. The steps of the e-HMD plan go on by themselves.
- **Xkah Auto / Classic** is for "Auto" on the Xkah Lite and "Classic" on the Xkah Pro: 8 minutes of preheat, then 50 minutes of smoking, with the warning 3 minutes before the end. The head sets the degrees itself, so there are none here. After the round the timer waits: start the head again or put in a new pod, and tap "Next round". If you skip the preheat on the device because the pod is still warm, tap "Skip". If you do nothing, the session is over after an hour. In the diary only the minutes count in which the head was on.
- "Pause", "Skip", one or five minutes more: all later steps move along. "End" stops everything.
- With a mix in the mixer the session belongs to that mix. It also works without one.

The timers run in Home Assistant, not in your browser. You can close the page, and a restart of Home Assistant does not stop them. If steps passed meanwhile, only the last one is told. A session nobody ends is over after 12 hours, or 4 hours after the last step.

## Change a plan

"Adjust" opens the steps: minutes, message or your own text, for an e-HMD the degrees, whether to wait and from which step to repeat.

- "Only for today" uses the change for the next session, "Save" keeps it, "As a new plan" leaves the old one as it is. "Reset" brings back the times a plan came with.
- A plan can belong to a bowl profile and is then chosen together with it. Otherwise the plan you always want to see first is chosen, or the last one.

The times for coals are only a starting point, every coal is different.

## Where it is told

Under "Where shall I tell you?" choose one or more targets. Nothing is chosen at first.

- **Phones and notifications:** all `notify.` actions, for example the Home Assistant app. In the app the message has buttons: "5 more minutes" and "End", and "Done" when the step waits for you.
- **Alexa and other devices:** all notify entities, for example Speak and Announce of the integration Alexa Devices.
- **Speakers with text-to-speech:** any media player with a voice (`tts.`).

"Test" sends a short message. A target that is missing or fails never stops the timer, the page shows what went wrong. For speakers there are quiet hours, phones still get the message then. The messages are in the language of Home Assistant and never name a mix or guests.

## The mix

**You choose the mix.** Opened from "More", the timer starts without one. Opened from a certain mix, that one is chosen. You can change it or leave it out before the start, during the session and afterwards; the mixes that are mixed already come first. If your own note says that a tobacco needs little heat, the timer tells you.

## After the session

A session of ten minutes or more is offered for the diary of its mix: with the real times of heating up and smoking, for an e-HMD with the degrees, for coals with what you entered in the plan. "Add it" saves it, "Leave it out" forgets it. Nothing is saved without your tap, and the mix counts as smoked once, also when you deduct the grams or tapped "Smoked" already: then the session completes that entry. A session without a mix asks which one it was. If it was mixed already, it leaves the list with that, and nothing is deducted again. You can correct the entry in the diary of the mix.

If a step took clearly longer or shorter than planned in at least three sessions, the plan suggests the better time. More time, skipping and being reminded later count for that.

## On a dashboard

The [card](home-assistant.md#card-for-your-dashboard) shows a running session with the time left, for administrators also with the buttons. With `show: timer` it shows only the timer.

## In automations

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fyan14%2Fha-hookah-mixer%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhookah_mixer%2Fsession_step.yaml)

The blueprint runs your actions at a step: a light, music or a message. It listens to the event `hookah_mixer_session`:

| `type` | When |
| --- | --- |
| `session_started`, `session_ended` | at the start and at the end |
| `step_started`, `step_due` | a step begins, or its time is up |
| `step_done`, `skipped`, `extended`, `paused`, `resumed` | somebody pressed that button |
| `smoking` | after the last step |

With it come `kind` (`coal` or `ehmd`), `plan`, `step`, `number`, `text`, `temperature` and `state`, but never the mix. Steps are `turn`, `ready`, `heated`, `ash`, `replace`, `hot`, `lower`, `done`, `last`, `over` and `own`.

Two sensors show the next step and when it is due. These actions control a session, for a button, an NFC tag or a script: `hookah_mixer.start_session` (with `plan` and `mix`, both optional), `pause_session`, `resume_session`, `skip_step`, `confirm_step`, `extend_step` and `end_session`.

## By voice

Create a script and make it available to your voice assistant:

```yaml
start_hookah:
  alias: Start hookah
  sequence:
    - action: hookah_mixer.start_session
      data:
        plan: ehmd
```

- **Assist:** expose the script under "Settings → Voice assistants → Expose", then say "Run Start hookah".
- **Alexa:** with Home Assistant Cloud or your own skill the script appears as a scene. Say "Alexa, turn on Start hookah", or put it into an Alexa routine with your own sentence.

## A timer you already have

If automations of yours already listen to a `timer` helper, choose it under "Let an existing timer run along", separately for coal and e-HMD. Mixmaker starts, pauses, cancels and finishes it, so `timer.finished` comes as before. "runs until" says for which step: with "Time for new coals" the helper is silent at all other steps. A helper chosen only for coal never runs in an e-HMD session. It goes one way only: what you do with the helper yourself does not change the session.
