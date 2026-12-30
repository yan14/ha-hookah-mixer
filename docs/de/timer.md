# Timer für eine Sitzung

[← Zurück zur README](../../README.de.md) · [🇬🇧 English](../en/timer.md) · 🇩🇪 Deutsch

Du findest ihn unter „Mehr → Timer“ und als Knopf unter einem Mix im Mixer.

## Sitzung starten

Wähle, womit du heizt, und tippe auf „Sitzung starten“. Vier Pläne bringt Mixmaker mit:

| Plan | Was passiert |
| --- | --- |
| **Naturkohle** | Kohlen wenden, Kohlen fertig, Kopf heiß, danach immer wieder Erinnerungen zum Abaschen und an neue Kohlen, bis du beendest |
| **Schnellzünder** | Dasselbe mit weniger und kürzeren Schritten |
| **E-HMD** | Start bei 310 Grad, nach 8 Minuten aufgeheizt, nach 13 auf 285 Grad, nach 18 fertig und auf 265 Grad |
| **Xkah Auto / Classic** | Das feste Programm des Kopfs: nach 8 Minuten vorgeheizt, nach 55 gleich vorbei, nach 58 ist die Runde zu Ende |

- Ein Tipp startet alle Schritte. Die Seite zeigt, was als Nächstes kommt, wie lange es noch dauert und wie lange die Sitzung schon läuft. Auf jeder anderen Seite steht der nächste Schritt in einer Zeile über der Leiste.
- Ein Schritt kann auf „Erledigt“ warten, zum Beispiel bis die Kohlen auf dem Kopf liegen. Beim Plan E-HMD laufen die Schritte von allein weiter.
- **Xkah Auto / Classic** gilt für „Auto“ beim Xkah Lite und „Classic“ beim Xkah Pro: 8 Minuten Vorheizen, danach 50 Minuten Rauchen, 3 Minuten vor Schluss die Warnung. Die Grad regelt der Kopf selbst, deshalb stehen hier keine. Nach der Runde wartet der Timer: Starte den Kopf neu oder lege einen neuen Pod ein und tippe auf „Nächste Runde“. Überspringst du am Gerät das Vorheizen, weil der Pod noch warm ist, tippe auf „Überspringen“. Tust du nichts, ist die Sitzung nach einer Stunde vorbei. Im Tagebuch zählen nur die Minuten, in denen der Kopf lief.
- „Pause“, „Überspringen“, eine oder fünf Minuten mehr: Alle späteren Schritte rücken mit. „Beenden“ stoppt alles.
- Liegt ein Mix im Mixer, gehört die Sitzung zu diesem Mix. Es geht auch ohne.

Die Timer laufen in Home Assistant, nicht in deinem Browser. Du kannst die Seite schließen, und auch ein Neustart von Home Assistant hält sie nicht auf. Sind in der Zeit Schritte vergangen, wird nur der letzte gemeldet. Eine Sitzung, die niemand beendet, ist nach 12 Stunden vorbei, oder 4 Stunden nach dem letzten Schritt.

## Plan ändern

„Anpassen“ öffnet die Schritte: Minuten, Meldung oder eigener Text, beim E-HMD die Grad, ob gewartet wird und ab welchem Schritt es von vorn losgeht.

- „Nur für heute“ nimmt die Änderung für die nächste Sitzung, „Speichern“ behält sie, „Als neuen Plan“ lässt den alten, wie er ist. „Zurücksetzen“ holt die mitgelieferten Zeiten zurück.
- Ein Plan kann zu einem Kopf-Profil gehören und wird dann mit ihm gewählt. Sonst kommt der Plan, den du immer zuerst sehen willst, oder der letzte.

Die Zeiten für Kohle sind nur ein Anfang, jede Kohle ist anders.

## Wo gemeldet wird

Unter „Wo soll ich mich melden?“ wählst du ein oder mehrere Ziele. Am Anfang ist nichts gewählt.

- **Handys und Benachrichtigungen:** alle `notify.`-Aktionen, zum Beispiel die Home-Assistant-App. In der App hat die Meldung Knöpfe: „5 Minuten mehr“ und „Beenden“, dazu „Erledigt“, wenn der Schritt auf dich wartet.
- **Alexa und andere Geräte:** alle Notify-Entitäten, zum Beispiel Sprechen und Durchsagen der Integration Alexa Devices.
- **Lautsprecher mit Sprachausgabe:** jeder Mediaplayer mit einer Stimme (`tts.`).

„Testen“ schickt eine kurze Meldung. Ein Ziel, das fehlt oder nicht antwortet, hält den Timer nie auf, die Seite zeigt, was los ist. Für Lautsprecher gibt es eine Ruhezeit, das Handy bekommt die Meldung trotzdem. Die Meldungen sind in der Sprache von Home Assistant und nennen nie einen Mix oder Gäste.

## Der Mix

**Welcher Mix es ist, wählst du.** Aus „Mehr“ geöffnet startet der Timer ohne Mix. Von einem bestimmten Mix aus geöffnet ist dieser gewählt. Ändern oder weglassen kannst du ihn vor dem Start, während der Sitzung und danach; oben stehen die Mixe, die schon gemixt sind. Steht bei einem Tabak in deiner Notiz, dass er wenig Hitze braucht, sagt der Timer es.

## Nach der Sitzung

Eine Sitzung ab zehn Minuten bietet Mixmaker für das Tagebuch ihres Mixes an: mit den echten Zeiten für Anrauchen und Rauchen, beim E-HMD mit den Grad, bei Kohle mit dem, was im Plan steht. „Eintragen“ speichert sie, „Nicht eintragen“ vergisst sie. Ohne deinen Tipp wird nichts gespeichert, und der Mix zählt nur einmal als geraucht, auch wenn du die Gramm abbuchst oder schon „Geraucht“ getippt hast: Dann ergänzt die Sitzung den vorhandenen Eintrag. Eine Sitzung ohne Mix fragt, welcher es war. War er schon gemixt, verschwindet er damit aus der Liste, und nichts wird noch einmal abgebucht. Korrigieren kannst du den Eintrag im Tagebuch des Mixes.

Hat ein Schritt in mindestens drei Sitzungen deutlich länger oder kürzer gedauert als geplant, schlägt der Plan die bessere Zeit vor. Dafür zählen mehr Minuten, Überspringen und spätere Erinnerungen.

## Auf dem Dashboard

Die [Karte](home-assistant.md#karte-für-dein-dashboard) zeigt eine laufende Sitzung mit der Restzeit, für Administratoren auch mit den Knöpfen. Mit `show: timer` zeigt sie nur den Timer.

## In Automationen

[![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fyan14%2Fha-hookah-mixer%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhookah_mixer%2Fsession_step.yaml)

Der Blueprint führt deine Aktionen bei einem Schritt aus: Licht, Musik oder eine Nachricht. Er hört auf das Ereignis `hookah_mixer_session`:

| `type` | Wann |
| --- | --- |
| `session_started`, `session_ended` | am Anfang und am Ende |
| `step_started`, `step_due` | ein Schritt beginnt, oder seine Zeit ist um |
| `step_done`, `skipped`, `extended`, `paused`, `resumed` | jemand hat diesen Knopf gedrückt |
| `smoking` | nach dem letzten Schritt |

Dazu kommen `kind` (`coal` oder `ehmd`), `plan`, `step`, `number`, `text`, `temperature` und `state`, aber nie der Mix. Schritte sind `turn`, `ready`, `heated`, `ash`, `replace`, `hot`, `lower`, `done`, `last`, `over` und `own`.

Zwei Sensoren zeigen den nächsten Schritt und wann er dran ist. Diese Aktionen steuern eine Sitzung, zum Beispiel mit Taster, NFC-Tag oder Skript: `hookah_mixer.start_session` (mit `plan` und `mix`, beides freiwillig), `pause_session`, `resume_session`, `skip_step`, `confirm_step`, `extend_step` und `end_session`.

## Per Sprache

Lege ein Skript an und gib es für deinen Sprachassistenten frei:

```yaml
start_hookah:
  alias: Shisha starten
  sequence:
    - action: hookah_mixer.start_session
      data:
        plan: ehmd
```

- **Assist:** Gib das Skript unter „Einstellungen → Sprachassistenten → Verfügbar machen“ frei und lass es dann mit seinem Namen ausführen.
- **Alexa:** Mit Home Assistant Cloud oder deinem eigenen Skill erscheint das Skript als Szene. Sag „Alexa, schalte Shisha starten ein“ oder nimm es in eine Alexa-Routine mit deinem eigenen Satz.

## Ein Timer, den du schon hast

Hören Automationen von dir schon auf einen `timer`-Helfer, wähle ihn unter „Vorhandenen Timer mitlaufen lassen“, getrennt für Kohle und E-HMD. Mixmaker startet, pausiert, bricht ab und beendet ihn, `timer.finished` kommt also wie bisher. „läuft bis“ sagt, für welchen Schritt: Mit „Zeit für neue Kohlen“ schweigt der Helfer bei allen anderen Schritten. Ein Helfer, der nur bei Kohle gewählt ist, läuft in einer E-HMD-Sitzung nie. Es geht nur in eine Richtung: Was du selbst mit dem Helfer machst, ändert die Sitzung nicht.
