# Timer für eine Sitzung

[← Zurück zur README](../../README.de.md) · [🇬🇧 English](../en/timer.md) · 🇩🇪 Deutsch

Du findest ihn unter „Mehr → Timer“ und als Knopf unter einem Mix im Mixer.

## Sitzung starten

Wähle, womit du heizt, und tippe auf „Sitzung starten“. Drei Pläne bringt Mixmaker mit:

| Plan | Was passiert |
| --- | --- |
| **Naturkohle** | Kohlen wenden, Kohlen fertig, Kopf heiß, danach immer wieder Erinnerungen zum Abaschen und an neue Kohlen, bis du beendest |
| **Schnellzünder** | Dasselbe mit weniger und kürzeren Schritten |
| **E-HMD** | Start bei 310 Grad, nach 8 Minuten aufgeheizt, nach 13 auf 285 Grad, nach 18 fertig und auf 265 Grad |

- Ein Tipp startet alle Schritte. Die Seite zeigt, was als Nächstes kommt, wie lange es noch dauert und wie lange die Sitzung schon läuft. Auf jeder anderen Seite steht der nächste Schritt in einer Zeile über der Leiste.
- Ein Schritt kann auf „Erledigt“ warten, zum Beispiel bis die Kohlen auf dem Kopf liegen. Beim E-HMD laufen die Schritte von allein weiter.
- „Pause“, „Überspringen“, eine oder fünf Minuten mehr: Alle späteren Schritte rücken mit. „Beenden“ stoppt alles.
- Liegt ein Mix im Mixer, gehört die Sitzung zu diesem Mix. Es geht auch ohne.

Die Timer laufen in Home Assistant, nicht in deinem Browser. Du kannst die Seite schließen, und auch ein Neustart von Home Assistant hält sie nicht auf. Sind in der Zeit Schritte vergangen, wird nur der letzte gemeldet. Eine Sitzung, die niemand beendet, ist nach 12 Stunden vorbei, oder 4 Stunden nach dem letzten Schritt.

## Plan ändern

„Anpassen“ öffnet die Schritte: Minuten, Meldung oder eigener Text, beim E-HMD die Grad, bei Kohle, ob gewartet wird und ab welchem Schritt es von vorn losgeht.

- „Nur für heute“ nimmt die Änderung für die nächste Sitzung, „Speichern“ behält sie, „Als neuen Plan“ lässt den alten, wie er ist. „Zurücksetzen“ holt die mitgelieferten Zeiten zurück.
- Ein Plan kann zu einem Kopf-Profil gehören und wird dann mit ihm gewählt. Sonst kommt der Plan, den du immer zuerst sehen willst, oder der letzte.

Die Zeiten für Kohle sind nur ein Anfang, jede Kohle ist anders.

## Wo gemeldet wird

Unter „Wo soll ich mich melden?“ wählst du ein oder mehrere Ziele. Am Anfang ist nichts gewählt.

- **Handys und Benachrichtigungen:** alle `notify.`-Aktionen, zum Beispiel die Home-Assistant-App. In der App hat die Meldung Knöpfe: „5 Minuten mehr“ und „Beenden“, dazu „Erledigt“, wenn der Schritt auf dich wartet.
- **Alexa und andere Geräte:** alle Notify-Entitäten, zum Beispiel Sprechen und Durchsagen der Integration Alexa Devices.
- **Lautsprecher mit Sprachausgabe:** jeder Mediaplayer mit einer Stimme (`tts.`).

„Testen“ schickt eine kurze Meldung. Ein Ziel, das fehlt oder nicht antwortet, hält den Timer nie auf, die Seite zeigt, was los ist. Für Lautsprecher gibt es eine Ruhezeit, das Handy bekommt die Meldung trotzdem. Die Meldungen sind in der Sprache von Home Assistant und nennen nie einen Mix oder Gäste.
