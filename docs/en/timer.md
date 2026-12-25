# Timer for a session

[← Back to the README](../../README.md) · 🇬🇧 English · [🇩🇪 Deutsch](../de/timer.md)

You find it under "More → Timer" and as a button below a mix in the mixer.

## Start a session

Choose what you heat with and tap "Start session". Three plans come with Mixmaker:

| Plan | What happens |
| --- | --- |
| **Natural coal** | Turn the coals, coals ready, bowl hot, then reminders to remove the ash and to replace the coals, again and again until you end it |
| **Quick-light coal** | The same with fewer and shorter steps |
| **e-HMD** | Start at 310 degrees, heated up after 8 minutes, 285 degrees after 13, done and 265 degrees after 18 |

- One tap starts all steps. The page shows what comes next, the time left and the time of the whole session. On every other page a line above the bar shows the next step.
- A step can wait for "Done", for example until the coals are on the bowl. The steps of an e-HMD go on by themselves.
- "Pause", "Skip", one or five minutes more: all later steps move along. "End" stops everything.
- With a mix in the mixer the session belongs to that mix. It also works without one.

The timers run in Home Assistant, not in your browser. You can close the page, and a restart of Home Assistant does not stop them. If steps passed meanwhile, only the last one is told. A session nobody ends is over after 12 hours, or 4 hours after the last step.

## Change a plan

"Adjust" opens the steps: minutes, message or your own text, for an e-HMD the degrees, for coals whether to wait and from which step to repeat.

- "Only for today" uses the change for the next session, "Save" keeps it, "As a new plan" leaves the old one as it is. "Reset" brings back the times a plan came with.
- A plan can belong to a bowl profile and is then chosen together with it. Otherwise the plan you always want to see first is chosen, or the last one.

The times for coals are only a starting point, every coal is different.

## Where it is told

Under "Where shall I tell you?" choose one or more targets. Nothing is chosen at first.

- **Phones and notifications:** all `notify.` actions, for example the Home Assistant app. In the app the message has buttons: "5 more minutes" and "End", and "Done" when the step waits for you.
- **Alexa and other devices:** all notify entities, for example Speak and Announce of the integration Alexa Devices.
- **Speakers with text-to-speech:** any media player with a voice (`tts.`).

"Test" sends a short message. A target that is missing or fails never stops the timer, the page shows what went wrong. For speakers there are quiet hours, phones still get the message then. The messages are in the language of Home Assistant and never name a mix or guests.
