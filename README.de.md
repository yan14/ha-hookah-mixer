# Mixmaker – Hookah Mixer

🇩🇪 Deutsch · [🇬🇧 English](README.md)

**Was rauche ich heute?** Mixmaker kennt die Shisha-Tabake in deinem Regal und schlägt dir Mixe vor, die zusammen schmecken, mit den genauen Gramm für deinen Kopf. Es läuft als eigene Seite in Home Assistant und ist fürs Handy gemacht.

<p align="center">
<img src="docs/images/de/mixer-phone.png" width="250" alt="Mixer am Handy, hell">
<img src="docs/images/de/mixer-phone-dark.png" width="250" alt="Mixer am Handy, dunkel">
<img src="docs/images/de/bowl-phone.png" width="250" alt="Mixer mit der Kopf-Ansicht">
</p>

> **Nur für Erwachsene (18+).** Mixmaker verkauft nichts und wirbt nicht für Tabak. Rauchen schadet deiner Gesundheit.

## Was Mixmaker kann

- 🎲 **Mix finden:** ein fertiger Mix mit einem Tipp oder Vorschläge passend zum gewählten Tabak
- ⚖️ **Richtig abwiegen:** Regler für die Anteile, genaue Gramm für Köpfe, Pods und mehrere Runden
- 🫙 **Regal im Blick:** was du hast, was offen ist und was fast leer ist
- 🔖 **Packungen erkennen** am Barcode, mit Aromen und Packungsgröße aus deiner eigenen Liste
- ⭐ **Gute Mixe merken:** Sterne, Notizen und ein Tagebuch, daraus lernt Mixmaker deinen Geschmack
- ⏱️ **Timer für die Sitzung:** Kohle Schritt für Schritt oder der Heizplan deines E-HMD, mit Meldung an Handy und Lautsprecher
- 👥 **Gäste und Teilen:** notieren, wer was mag, und Mixe als Text, Link oder QR-Code weitergeben
- 🛒 **Drumherum:** Kosten, Einkaufshinweis, Reisetasche, Statistik und Backup

![Mixer am großen Bildschirm](docs/images/de/mixer-desktop.png)

<details>
<summary>Mehr Bilder: Regal, Meine Mixe, Statistik, Teilen</summary>

![Regal](docs/images/de/shelf-desktop.png)
![Meine Mixe](docs/images/de/my-mixes-desktop.png)
![Statistik](docs/images/de/statistics-desktop.png)
![Mix teilen](docs/images/de/share-desktop.png)

</details>

## Online ausprobieren

<img src="docs/images/de/demo-qr.png" align="right" width="140" alt="QR-Code, der die Demo öffnet">

Das echte Dashboard mit erfundenen Tabaken, ohne Installation und ohne Home Assistant. Nichts wird gespeichert.

- ▶ **[Demo starten](https://yan14.github.io/ha-hookah-mixer/?lang=de)** (ab 18)
- 👣 **[Demo mit kurzem Rundgang](https://yan14.github.io/ha-hookah-mixer/?lang=de&tour=1)**: das Wichtigste in sechs Schritten

Am Computer? Der QR-Code öffnet die Demo auf deinem Handy.

<br clear="right">

## Installation

[![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=yan14&repository=ha-hookah-mixer&category=integration)

1. In HACS nach **Mixmaker** suchen und **Mixmaker – Hookah Mixer** herunterladen. Noch nicht zu finden? Dann den Knopf oben nehmen oder `https://github.com/yan14/ha-hookah-mixer` als benutzerdefiniertes Repository mit der Kategorie *Integration* hinzufügen.
2. Home Assistant neu starten.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Mixmaker**.

Ohne HACS, Updates und wer was sieht: [Installation im Einzelnen](docs/de/installation.md).

## Erste Schritte

Öffne **Mixmaker** in der Seitenleiste (nur Administratoren).

1. **Regal füllen:** Tippe auf „Tabak ins Regal legen“ und wähle aus, was du zu Hause hast.
2. **Mischen:** Tippe im Mixer auf „Mix and Match“. „Neu mischen“ macht einen neuen Mix um denselben Tabak herum.
3. **Anpassen:** Schiebe die Regler und stelle die Menge für deinen Kopf ein. Die Zahl von 0 bis 10 sagt, wie gut es passt, ab 7 ist es gut.
4. **Behalten:** Gib dem Mix Sterne oder einen Namen, dann steht er unter „Meine Mixe“.

Ausführlich: [Die ersten fünf Minuten](docs/de/installation.md#die-ersten-fünf-minuten).

## Was ist neu?

> **1.34:** **🌡️ Tipps zu jedem Mix** – wie heiß, wie füllen, was tun, wenn es kratzt: nach Blatt und Anteil, für dein Gerät, und deine guten Sitzungen gehen vor.
>
> **1.33:** **📖 Eine Karte für deine Gäste** – sie wählen nach Aroma, auf deinem Tablet, ihrem Handy oder auf Papier. Dazu Etiketten mit QR-Code für deine Behälter.
>
> **1.32:** **🥣 Erst gemixt, später geraucht** – mehrere fertige Mixe können warten, der Timer rät nichts mehr, und das Tagebuch zeigt, was am besten war.

Alle Versionen: [Changelog](CHANGELOG.md) (englisch).

## Dokumentation

| Seite | Lies das, wenn du … |
| --- | --- |
| [Installation und erste Schritte](docs/de/installation.md) | ohne HACS installierst oder den Start genauer willst |
| [Wo finde ich was?](docs/de/find.md) | eine Funktion suchst |
| [Mischen, Mengen und Kosten](docs/de/mixing.md) | Wünsche, Schlösser, Vorlagen, Köpfe, Pods und Kosten kennenlernen willst |
| [Regal, Tabaksorten und Barcodes](docs/de/shelf.md) | Tabak einräumst, Sorten anlegst oder Barcodes nutzt |
| [Importformate](docs/de/import.md) | eine Liste als JSON, CSV oder XML hast |
| [Meine Mixe, Tagebuch und Statistik](docs/de/mixes.md) | bewertest, vergleichst, Tagebuch führst, einkaufst oder packst |
| [Timer für eine Sitzung](docs/de/timer.md) | an Kohlen oder Temperaturen erinnert werden willst |
| [Gäste und Teilen](docs/de/sharing.md) | für Gäste mischst oder einen Mix weitergibst |
| [Home Assistant](docs/de/home-assistant.md) | Karte, Sensoren, Aktionen, Blueprint oder Backup willst |
| [Mit und ohne Larder](docs/de/larder.md) | deinen Bestand in Larder führst |
| [Mitmachen](CONTRIBUTING.md) (englisch) | entwickeln, testen oder Aromen ergänzen willst |

## Gut zu wissen

- **Keine andere Integration nötig.** Führst du deinen Bestand in [Home Assistant Larder](https://github.com/yan14/ha-larder), kann Mixmaker ihn lesen und Gerauchtes nach Rückfrage abbuchen: [was dazukommt](docs/de/larder.md).
- **Sprachen:** Deutsch und Englisch, passend zu Home Assistant.
- **Deine Daten bleiben bei dir.** Es wird nichts von anderen Seiten geladen, und dein Regal verlässt Home Assistant nur, wenn du es selbst exportierst.
- **Fehler gefunden oder eine Idee?** Schreib gern ein [Issue](https://github.com/yan14/ha-hookah-mixer/issues).

## Lizenz

MIT, siehe [LICENSE](LICENSE). Die Schrift [Outfit](https://github.com/Outfitio/Outfit-Fonts) steht unter der SIL Open Font License 1.1, [jsQR](https://github.com/cozmo/jsQR) unter der Apache License 2.0 und [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) unter MIT.
