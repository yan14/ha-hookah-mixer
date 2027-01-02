# Home Assistant: Karte, Sensoren, Backup

[← Zurück zur README](../../README.de.md) · [🇬🇧 English](../en/home-assistant.md) · 🇩🇪 Deutsch

## Dashboard

- **Dashboard:** Jeder Tabak hat die Farbe seines Hauptaromas. Hell und dunkel folgen Home Assistant, die Schrift ist dabei, und nichts wird von außen geladen. Es passt sich Handy- bis Desktop-Breite an und zeigt auf dem Handy einen eigenen Menüknopf zum Öffnen der Seitenleiste.
- **Auf Dashboard und Handy:** „Mehr → Auf Dashboard und Handy“ erklärt in wenigen Schritten, wie der Mix des Tages auf ein Dashboard und auf dein Handy kommt, und nennt die Sensoren mit einem Knopf zum Kopieren.
- **Mehr-Seite:** „Mehr“ in der unteren Leiste ist in vier Abschnitte geordnet: „Alltag“, „Überblick“, „Einrichtung“ und „Übernehmen und weitergeben“. Was wo steht, sagt [Wo finde ich was?](find.md); die Lupe oben rechts findet es auch.
- **Backup und Wiederherstellen:** „Mehr → Backup und Wiederherstellen“ sichert alles, was du eingetragen hast (eigenes Regal, eigene und geänderte Tabake, Barcodes, Timer-Pläne, Mixe mit Tagebuch, Vorlagen, Köpfe, Reisetasche, Preise, Verlauf, Einstellungen), in einer Datei. Beim Einspielen siehst du zuerst, was in der Datei steckt; ersetzt wird erst nach deiner Bestätigung. Der Bestand in Larder bleibt unberührt.

## Karte für dein Dashboard

![Karte mit dem Mix des Tages](../images/de/card.png)

Bearbeite ein eigenes Dashboard (die Startseite „Übersicht“ nimmt keine Karten auf), füge eine Karte hinzu und wähle „Mixmaker“. Sie zeigt den Mix des Tages oder den letzten Mix, ein Knopf öffnet genau diesen Mix im Mixer. Du musst nichts installieren oder eintragen. In YAML:

```yaml
type: custom:mixmaker-card
show: day # oder last, timer oder menu
```

Die Karte sehen alle, die das Dashboard sehen dürfen; die Knöpfe gibt es nur für Administratoren. Während einer [Sitzung](timer.md) zeigt die Karte auch ihren nächsten Schritt und die Restzeit. Mit `show: menu` zeigt sie die [Karte für Gäste](sharing.md), sobald du sie dort freigibst; Knöpfe hat sie dann für niemanden.

## Sensoren und Aktionen

| Sensor | Zeigt |
| --- | --- |
| Letzter Mix | den zuletzt gerauchten oder mit einer Aktion gespeicherten Mix mit Anteilen und Gramm |
| Mix des Tages | einen täglichen Vorschlag aus deinem Regal |
| Timer: nächster Schritt | worauf die laufende [Sitzung](timer.md) zuläuft, mit Text und Temperatur |
| Timer: nächster Schritt um | wann dieser Schritt dran ist |
| Tabake fast leer | wie viele unter deiner Schwelle liegen und welche (braucht Gramm, aus Larder oder eigenen Packungen) |
| Karte für Gäste | wie viele Mixe darauf stehen, mit Name, Aromen und Stärke; 0, solange du sie nicht für andere Benutzer freigibst |
| Reinigen fällig | wie viele Teile du reinigen wolltest, welche, und seit wie vielen Tagen sie fällig sind ([Pflege](mixes.md#pflege)) |
| Eigene Grenze | *Unter der Grenze*, *Erreicht* oder *Pause* (`free`, `reached`, `break`), ohne Zahlen. Den Sensor gibt es nur, solange du eine [eigene Grenze](mixes.md#deine-eigene-grenze) gesetzt hast |
| Offene Tabake | wie viele ein Datum der Öffnung haben, welche und seit wie vielen Tagen |

`hookah_mixer.generate_mix` stellt einen Mix zusammen (auf Wunsch um einen Tabak herum, mit Vorlage, mit oder ohne bestimmte Aromen, zum Aufbrauchen und gespeichert), `hookah_mixer.save_mix` speichert einen. Die Aktionen für den Timer stehen [dort](timer.md#in-automationen).

### Der Mix des Tages aufs Handy

[![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fyan14%2Fha-hookah-mixer%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhookah_mixer%2Fmix_of_the_day.yaml)

Der Blueprint schickt dir den Mix des Tages mit Tabaken und Gramm, zur Uhrzeit und an den Wochentagen, die du auswählst. Ein Tipp auf die Nachricht öffnet Mixmaker. Ohne Mix kommt keine Nachricht. Eigene Aktionen kannst du anhängen, zum Beispiel einen Lautsprecher. Wenn du lieber YAML schreibst:

```yaml
triggers:
  - trigger: time
    at: "18:00:00"
actions:
  - action: notify.notify
    data:
      message: "Mix des Tages: {{ states('sensor.mixmaker_mix_des_tages') }}"
```

Die Entitäts-IDs richten sich nach der Sprache deines Home Assistant; du findest sie beim Gerät „Mixmaker“.

### Per Sprache fragen: *Was rauche ich heute?*

[![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fyan14%2Fha-hookah-mixer%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhookah_mixer%2Fask_for_the_mix.yaml)

Importiere den Blueprint, lege daraus eine Automation an und speichere sie. Danach antwortet Assist, der Sprachassistent von Home Assistant, auf *Was rauche ich heute?* oder *What do I smoke today?* mit dem Mix des Tages und seinen Gramm, gesprochen oder im Chat. Eigene Fragen kannst du ergänzen. Mixmaker kann die Fragen nicht selbst anmelden, denn Home Assistant erlaubt eigene Sätze nur in Automationen oder in eigenen Dateien.

Die Antwort nennt nur Tabake und Mengen, keine Gäste und nicht den Namen des Mixes. Gespeichert oder abgebucht wird nichts.

#### Mit Alexa

[![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fyan14%2Fha-hookah-mixer%2Fblob%2Fmain%2Fblueprints%2Fscript%2Fhookah_mixer%2Fsay_mix.yaml)

Alexa kennt eigene Fragen nur als Routine. Der Weg geht deshalb über ein Skript:

1. Importiere den Blueprint, lege daraus ein Skript an und wähle deinen Lautsprecher. Ein Echo hat mit der Integration [Alexa Devices](https://www.home-assistant.io/integrations/alexa_devices/) eine Entität zum Sprechen. Andere Lautsprecher wählst du als Medienplayer mit einer Stimme.
2. Gib das Skript für Alexa frei, über Home Assistant Cloud oder deinen eigenen [Alexa Smart Home Skill](https://www.home-assistant.io/integrations/alexa.smart_home/), und lass Alexa nach Geräten suchen. Das Skript erscheint als Szene.
3. Lege in der Alexa-App eine Routine an: Auslöser ist dein Satz, Aktion ist diese Szene.

Für eigene Skripte gibt `hookah_mixer.say_mix` den Satz im Feld `text` zurück, für den Mix des Tages (`day`), den letzten (`last`) oder einen gespeicherten Mix mit seinem Namen.

### Ans Reinigen erinnern

[![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fyan14%2Fha-hookah-mixer%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhookah_mixer%2Ftime_to_clean.yaml)

Der Blueprint schickt eine Nachricht aufs Handy, wenn unter „Mehr → Pflege“ etwas fällig ist: am Tag danach und dann nach einer Pause wieder, bis du auf „Gereinigt“ tippst. Ohne ihn kommt keine Nachricht.

### An lange offene Packungen erinnern

[![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fyan14%2Fha-hookah-mixer%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhookah_mixer%2Fopen_for_long.yaml)

Du bekommst eine Nachricht, wenn ein Tabak länger offen ist als die eingestellten Tage, und dazu einen Mix, der ihn aufbraucht. Jeder Tabak meldet sich am ersten Tag nach der Grenze und danach einmal je Pause, ab Werk alle 14 Tage. War ein Tabak beim Einrichten schon länger offen, meldet er sich also spätestens nach einer Pause. Ist Home Assistant zur Uhrzeit aus, kommt die Nachricht erst beim nächsten Mal.

Gezählt wird ab „Geöffnet am“ oder dem Datum aus Larder. Tabake ohne Datum bleiben außen vor. Der Sensor nennt die 30 am längsten offenen.
