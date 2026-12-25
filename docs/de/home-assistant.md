# Home Assistant: Karte, Sensoren, Backup

[← Zurück zur README](../../README.de.md) · [🇬🇧 English](../en/home-assistant.md) · 🇩🇪 Deutsch

## Dashboard

- **Dashboard:** Jeder Tabak hat die Farbe seines Hauptaromas. Hell und dunkel folgen Home Assistant, die Schrift ist dabei, und nichts wird von außen geladen. Es passt sich Handy- bis Desktop-Breite an und zeigt auf dem Handy einen eigenen Menüknopf zum Öffnen der Seitenleiste.
- **Auf Dashboard und Handy:** „Mehr → Auf Dashboard und Handy“ erklärt in wenigen Schritten, wie der Mix des Tages auf ein Dashboard und auf dein Handy kommt, und nennt die Sensoren mit einem Knopf zum Kopieren.
- **Mehr-Seite:** Der Eintrag „Mehr“ in der unteren Leiste öffnet eine Seite mit Statistik, Einkaufshinweis, Reisetasche, Einstellungen, Tabaksorten, Gäste und Abneigungen, Mixer-Ansicht, Profilen, Rezeptvorlagen und Backup.
- **Backup und Wiederherstellen:** „Mehr → Backup und Wiederherstellen“ sichert alles, was du eingetragen hast (eigenes Regal, eigene und geänderte Tabake, Barcodes, Timer-Pläne, Mixe mit Tagebuch, Vorlagen, Köpfe, Reisetasche, Preise, Verlauf, Einstellungen), in einer Datei. Beim Einspielen siehst du zuerst, was in der Datei steckt; ersetzt wird erst nach deiner Bestätigung. Der Bestand in Larder bleibt unberührt.

## Karte für dein Dashboard

![Karte mit dem Mix des Tages](../images/de/card.png)

Bearbeite ein eigenes Dashboard (die Startseite „Übersicht“ nimmt keine Karten auf), füge eine Karte hinzu und wähle „Mixmaker“. Sie zeigt den Mix des Tages oder den letzten Mix, ein Knopf öffnet genau diesen Mix im Mixer. Du musst nichts installieren oder eintragen. In YAML:

```yaml
type: custom:mixmaker-card
show: day # oder last oder timer
```

Die Karte sehen alle, die das Dashboard sehen dürfen; die Knöpfe gibt es nur für Administratoren. Während einer [Sitzung](timer.md) zeigt die Karte auch ihren nächsten Schritt und die Restzeit.

## Sensoren und Aktionen

| Sensor | Zeigt |
| --- | --- |
| Letzter Mix | den zuletzt gerauchten oder mit einer Aktion gespeicherten Mix mit Anteilen und Gramm |
| Mix des Tages | einen täglichen Vorschlag aus deinem Regal |
| Timer: nächster Schritt | worauf die laufende [Sitzung](timer.md) zuläuft, mit Text und Temperatur |
| Timer: nächster Schritt um | wann dieser Schritt dran ist |
| Tabake fast leer | wie viele unter deiner Schwelle liegen und welche (nur mit Larder) |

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
