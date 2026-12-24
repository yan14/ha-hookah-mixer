# Mixmaker – Hookah Mixer

[🇬🇧 English](README.md) · 🇩🇪 Deutsch

**Was rauche ich heute?** Mixmaker kennt die Shisha-Tabake in deinem Regal und schlägt dir Mixe vor, die zusammen schmecken. Wähle einen Geschmack oder lass dich überraschen: Du siehst, wie gut die Tabake zusammenpassen, schiebst die Regler und bekommst die genauen Gramm für deinen Kopf. Das alles läuft als eigene Seite in Home Assistant.

Mixmaker siehst du in Home Assistant nur als Administrator; die Karte mit dem Mix des Tages kannst du allen zeigen.

**[Im Browser ausprobieren](https://yan14.github.io/ha-hookah-mixer/?lang=de)**: die Online-Demo mit erfundenen Tabaken, ohne Installation (ab 18).

## So sieht es aus

Der Mixer auf dem Handy: hell, dunkel und mit der Kopf-Ansicht.

<img src="docs/images/mixer-phone.png" alt="Mixer am Handy, hell" width="260"> <img src="docs/images/mixer-phone-dark.png" alt="Mixer am Handy, dunkel" width="260"> <img src="docs/images/bowl-phone.png" alt="Mixer mit der Kopf-Ansicht" width="260">

![Mixer am großen Bildschirm](docs/images/mixer-desktop.png)

| Regal | Meine Mixe |
| --- | --- |
| ![Regal](docs/images/shelf-desktop.png) | ![Meine Mixe](docs/images/my-mixes-desktop.png) |

| Statistik | Mix teilen |
| --- | --- |
| ![Statistik](docs/images/statistics-desktop.png) | ![Mix teilen](docs/images/share-desktop.png) |

Die Bilder zeigen erfundene Tabake. Die Oberfläche gibt es auf Deutsch und Englisch, sie folgt der Sprache von Home Assistant.

## Kurz gesagt

- **Mix finden:** Vorschläge passend zum gewählten Tabak oder ein fertiger Mix mit einem Tipp.
- **Richtig abwiegen:** Regler für die Anteile, genaue Gramm für Köpfe, Pods und mehrere Runden.
- **Regal im Blick:** Was du hast, was offen ist und was fast leer ist.
- **Gute Mixe merken:** Sterne, Namen, Notizen und ein Tagebuch. Daraus lernt Mixmaker deinen Geschmack.
- **Auch für Gäste:** Aromen weglassen, Vorlieben notieren und Varianten eines Mixes nebeneinander vergleichen.
- **Drumherum:** Mixe teilen, Einkaufshinweis, Reisetasche, Statistik, Backup.

Du brauchst keine andere Integration: Hake im Regal ab, was du hast, oder importiere eine Liste. Führst du deinen Bestand in [Home Assistant Larder](https://github.com/yan14/ha-larder), kann Mixmaker ihn dort lesen: [mit und ohne Larder](docs/larder.de.md).

> **Nur für Erwachsene (18+).** Mixmaker verkauft nichts und wirbt nicht für Tabak. Rauchen schadet deiner Gesundheit.

## Installation

1. In HACS ein benutzerdefiniertes Repository hinzufügen: `https://github.com/yan14/ha-hookah-mixer`, Kategorie *Integration*.
2. „Mixmaker – Hookah Mixer“ installieren, Home Assistant neu starten und die Integration unter *Einstellungen → Geräte & Dienste* hinzufügen.
3. „Mixmaker“ in der Seitenleiste öffnen (nur Administratoren).

## Die ersten fünf Minuten

1. Unter „Regal“ auf „Tabak ins Regal legen“ tippen und auswählen, was du zu Hause hast. Findet die Suche eine Sorte nicht, legst du sie dort mit „Als neue Sorte anlegen“ und ihren Aromen an. Mit Larder steht dein Bestand schon da.
2. Im „Mixer“ auf „Mix and Match“ tippen. Du bekommst einen fertigen Mix, „Neu mischen“ macht einen neuen um denselben Tabak herum.
3. Regler schieben, bis es dir gefällt, und oben die Menge für deinen Kopf einstellen. Die Zahl von 0 bis 10 sagt, wie gut die Aromen zusammenpassen: ab 7 gut, ab 8 super, unter 5 kaum.
4. Sterne oder einen Namen geben. Der Mix steht jetzt unter „Meine Mixe“.

Larder ist optional. Dafür brauchst du [Larder](https://github.com/yan14/ha-larder) ab 7.9 (Aktion `larder.get_stock`); siehe [Mit und ohne Larder](docs/larder.de.md). Mit Larder 7.15.1 kommen Öffnungsdatum, Preise, Gewichte und das Abbuchen der Gramm dazu, mit 7.16 Rückgängig, sofortige Änderungen, Strichcodes und Bilder.

## Alle Funktionen

- **Schritt für Schritt:** Du wählst einen Tabak und bekommst passende Vorschläge. Wählst du einen zweiten, werden die Vorschläge für die Kombination neu berechnet.
- **Mix and Match:** Du wählst einen Tabak, und der Mixer baut einen Mix darum. Es ist gewichteter Zufall und kein „bester Treffer“, du bekommst also nicht jedes Mal denselben Mix. Zuletzt gebaute Mixe werden vermieden.
- **Festhalten:** Ein Schloss an jedem Tabak zeigt, was beim neuen Mischen im Mix bleibt. Am Anfang ist der Grundtabak festgehalten. Öffne sein Schloss, wenn du etwas ganz Neues willst, oder halte fest, was dir gefällt.
- **Einen Tabak ersetzen:** „Ersetzen“ zeigt ähnliche Tabake aus deinem Regal und andere, die zum Rest passen, jeweils mit der Passung des ganzen Mixes nach dem Tausch. Der Anteil bleibt gleich.
- **Woher die Passung kommt:** Ein Tipp auf die Zahl zeigt, aus welchen Punkten sie entsteht und was Basis, Partner, Akzent und Frische bedeuten.
- **Doppelte Aromen:** Bringen zwei Tabake eines Mixes dasselbe Aroma mit (zum Beispiel Pfirsich doppelt), steht das in der Mix-Karte, die Passung sinkt, Mix and Match vermeidet es und die Anteile fallen für die Wiederholung etwas kleiner aus. Kühlende Aromen, Vanille und Sahne dürfen doppelt vorkommen.
- **Rezeptvorlagen:** feste Mix-Muster wie Barkeeper-Specs: Sour, Dessert, Long Drink und Beerenschale. Eine Vorlage legt Rollen (Basis, Partner, Akzent, frischer Abschluss) und eine Geschmacksrichtung fest; Mix and Match füllt sie aus deinem Regal. Wähle eine im Mixer oder lass den Mixer wählen. Unter „Mehr → Rezeptvorlagen“ legst du eigene an, kopierst eine eingebaute oder machst aus einem Mix eine Vorlage.
- **Einkaufshinweis:** „Mehr → Einkaufshinweis“ zeigt den Tabak, der als einziger für deine gut bewerteten Mixe fehlt, und Tabake, die mit vielen aus deinem Regal sehr gut harmonieren und etwas Neues mitbringen.
- **Kosten und echter Verbrauch (Larder 7.16):** Was ein Mix insgesamt und je Kopf kostet, der letzte Preis je Laden und der Preisverlauf eines Tabaks. Die Statistik zeigt, was wirklich geraucht wurde: Gramm und Kosten je Monat, meistgerauchte Tabake und Mixe.
- **Geht zur Neige:** Als fast leer zählt der Mindestbestand des Produkts in Larder, sonst deine eigene Grenze. Dazu siehst du, wie viele Tage ein Tabak etwa noch reicht.
- **Aufbrauchen:** Mit dem Haken „Aufbrauchen“ neben Mix & Match bevorzugt der Mixer Tabak, der lange offen ist, bald abläuft oder nur noch für einen Kopf reicht, und sagt das dazu. Mit Bestand aus Larder steht bei Tabaken und Mixen, für wie viele Köpfe sie reichen.
- **Einkaufsliste:** Ein Tipp setzt einen Tabak nach Rückfrage auf die Einkaufsliste. Ab Larder 7.17 wählt Larder die Liste, sonst nimmst du eine To-do-Liste aus Home Assistant.
- **Reisetasche:** „Mehr → Reisetasche“ rechnet aus, wie viel Gramm von welchem Tabak du für die geplanten Mixe und Köpfe einpacken musst, und markiert, was dein Bestand nicht hergibt.
- **Tagebuch beim Abbuchen:** Auf Wunsch entsteht beim Abbuchen in Larder gleich ein Tagebucheintrag mit Menge und Kosten.
- **Tabak ins Regal legen:** Der große Knopf im Regal öffnet eine Suche über alle Sorten, die Mixmaker kennt; ein Tipp, und der Tabak steht im Regal. Nur wenn er fehlt, legst du eine neue Sorte an. Mit Larder räumst du ihn dort ein, dann erscheint er von selbst.
- **Import und Export:** Das Regal gibt nur weiter, was du wirklich hast („Regal exportieren“, mit Gramm). Die Liste aller Sorten liegt unter „Mehr → Tabaksorten“, ohne Bestand, Preise und Mixe.
- **Backup und Wiederherstellen:** „Mehr → Backup und Wiederherstellen“ sichert alles, was du eingetragen hast (eigenes Regal, eigene und geänderte Tabake, Mixe mit Tagebuch, Vorlagen, Köpfe, Reisetasche, Preise, Verlauf, Einstellungen), in einer Datei. Beim Einspielen siehst du zuerst, was in der Datei steckt; ersetzt wird erst nach deiner Bestätigung. Der Bestand in Larder bleibt unberührt.
- **Regler:** Je Tabak ein Regler, mit Finger, Maus oder Tastatur. Die anderen ziehen mit, damit die Summe bei 100 % bleibt, und die Gramm ändern sich beim Schieben. Einen genauen Anteil kannst du weiterhin eintippen. Das X nimmt einen Tabak aus dem Mix.
- **Mixer-Ansicht:** „Mehr → Mixer-Ansicht“ wechselt zwischen dem Rauch in den Farben der Aromen und dem Tabakkopf von oben.
- **Aromen wünschen:** „Heute gern“ im Mixer nimmt einzelne Aromen, ganze Gruppen oder einfach Frucht, bis Mitternacht. Der Mixer sorgt dafür, dass jeder Wunsch im Mix ist, wenn dein Regal das hergibt, und sagt sonst Bescheid. In der Aktion `generate_mix` heißt das `wanted`.
- **Aromen weglassen:** „Heute ohne“ im Mixer schließt einzelne Aromen oder ganze Gruppen bis Mitternacht aus. Was nie in einen Mix soll, trägst du unter „Mehr → Gäste und Abneigungen“ ein; das gilt auch für den Mix des Tages und die Aktion. Wählst du einen Tabak selbst aus, darf er trotzdem hinein, Mixmaker weist dann nur darauf hin.
- **Gäste:** Notiere, was sie mögen und was nicht, und tippe an, wer da ist. Unbeliebte Aromen bleiben draußen, und für jeden ist etwas dabei, das er mag, wenn das möglich ist. Sonst sagt Mixmaker, woran es liegt. Die Namen bleiben in Home Assistant: Sie stehen im Backup, aber nie in geteilten Mixen, QR-Codes oder exportierten Listen.
- **Varianten:** „Variante ausprobieren“ macht eine zweite Fassung eines gespeicherten Mixes, mit anderen Anteilen oder einem anderen Tabak. Das Original bleibt, wie es ist. „Vergleichen“ zeigt beide nebeneinander mit den Unterschieden, deinen Sternen und dem Gewinner.
- **Regal als Karten:** Ein Ring je Tabak zeigt, wie voll deine Packungen sind (ohne bekannte Packungsgröße rechnet er mit 200 g, das lässt sich ändern). Ein Tipp auf die Karte öffnet Aromen, Packungsdaten und alles, was du damit tun kannst; „Im Regal“, „Offen“ und „Fast leer“ sind einen Tipp entfernt.
- **Gramm:** Du gibst die benötigte Menge ein und bekommst die Gramm pro Tabak mit einer Nachkommastelle. Die Summe stimmt immer.
- **Köpfe und Pods:** Speichere Profile mit den Gramm pro Stück (eine Schale oder ein Pod mit etwa 12 g) und der Anzahl, die du meist nutzt. Zwei gleiche Pods ergeben einen Mix mit 24 g: Du wählst Profil und Anzahl, die Gramm werden eingetragen. Ein Profil kann das Standardprofil sein. Weitere Runden (ein zweiter Kopf, Gäste) werden addiert, die Mengen je Tabak gelten für die ganze Runde zusammen.
- **Meine Mixe:** Hier steht jeder Mix, den du gespeichert, benannt, bewertet oder als Favorit markiert hast, und wie oft du ihn geraucht hast (gezählt wird beim Abbuchen in Larder, mit einem Tagebucheintrag und ohne Larder mit „Heute geraucht“). Was Mix and Match gemacht hat, steht getrennt darunter unter „Zuletzt vorgeschlagen“, bis du es behältst. Gute Bewertungen machen die Tabake und Paare eines Mixes bei Mix and Match und in den Vorschlägen etwas wahrscheinlicher.
- **Dashboard:** Jeder Tabak hat die Farbe seines Hauptaromas. Hell und dunkel folgen Home Assistant, die Schrift ist dabei, und nichts wird von außen geladen. Es passt sich Handy- bis Desktop-Breite an und zeigt auf dem Handy einen eigenen Menüknopf zum Öffnen der Seitenleiste.
- **Auswahl:** Markenkacheln, ein Suchfeld (Name, Marke, Aroma auf Deutsch oder Englisch) und Filter (Kategorie, Tabakblatt, Aroma, Stärke, Herkunft) im Regal, in der Sortenliste und bei der Tabakauswahl im Mixer. Die Filter merkt sich dein Browser.
- **Dein Regal:** Standardmäßig werden nur Tabake vorgeschlagen, die du wirklich hast. Ohne Larder hakst du das Regal selbst ab. Mit [Larder ab 7.9](https://github.com/yan14/ha-larder) wird der Bestand über die öffentliche Aktion `larder.get_stock` gelesen (Bereich „Genuss / Hobby“): Ein Tabak gilt als vorhanden, wenn er im Bestand liegt, die Gramm werden gegen den Mix geprüft, und du wählst, welche Larder-Orte zählen: ein Bereich oder ein Fach darin (z. B. heute nur „Reisetasche“, morgen nur „Keller Regal 1“). Bei einem Fach werden dessen Packungen genau zusammengezählt (ab Larder 7.13; ältere Versionen nennen nur eine Obergrenze). Larder-Produkte, die der Datensatz nicht kennt, erscheinen ohne Noten, damit du sie ergänzen kannst. Von allein wird Larder nur gelesen; entnommen oder geöffnet wird nur, was du mit einem Klick bestätigst. Fehlt Larder oder antwortet nicht, gilt dein eigenes Regal.
- **Geschmacksdaten:** Im Repository liegt ein kleiner offener Datensatz (`custom_components/hookah_mixer/data/flavors.json`: Marke, Sorte, Aromen, Tabakbasis). Im Dashboard korrigierst du die Aromen jedes Tabaks oder legst eigene an. Ergänzungen zum Datensatz sind als Pull Request oder Issue willkommen.
- **Statistik:** „Mehr → Statistik“ zeigt, was du am häufigsten rauchst, welche Tabake in deinem Regal du noch nie geraucht hast, deine besten Mixe, Lieblingsmarken und was du zuletzt verbraucht oder hinzugefügt hast, für 30 Tage, das Jahr oder alles.
- **Verlauf je Tabak:** Der Editor listet, wann ein Tabak ins Regal gelegt oder herausgenommen, verbraucht wurde oder im Larder-Bestand aufgetaucht oder verschwunden ist (die letzten zehn Einträge).
- **Mix teilen:** Der Teilen-Knopf im Mixer und in „Meine Mixe“ gibt einen lesbaren Text (Tabake, Anteile, Gramm, Notiz) mit einem kompakten Code am Ende. Du kopierst ihn oder speicherst ihn als Datei. Text und Code enthalten Name, Notiz, Tabake, Anteile und Gramm, nichts von deinem Bestand. Der QR-Code kommt ohne die Notiz.
- **QR-Code:** „Als QR-Bild“ macht ein Bild mit dem Namen des Mixes unter dem Code. Als Link öffnet er für alle eine kleine Seite; der Mix steht nur im Link und geht an keinen Server. Als reiner Mixmaker-Code funktioniert er ganz ohne Internetseite. Eingelesen wird unter „Meine Mixe“ mit einem Foto, einem gespeicherten Bild oder der Kamera (die Kamera braucht HTTPS). Deine Notiz steht nie im Bild.
- **Mix einlesen:** Füge in „Meine Mixe“ einen geteilten Text oder Code ein (oder wähle die Datei). Du siehst zuerst eine Vorschau; Tabake, die du nicht kennst, werden nur nach deiner Bestätigung angelegt, als eigene Tabake ohne Aromen und nicht in deinem Regal.
- **Sitzungs-Tagebuch:** Zu jedem gespeicherten Mix notierst du das Setup (HMD, Kamin, Alufolie oder E-HMD, Kopf-Art und Beschreibung), das Anrauchen und das Rauchen mit Kohlen, Anordnung und Dauer, beim E-HMD mit Minuten und Grad. Frühere Eingaben werden als Vorschläge angeboten. Das Tagebuch ist in „Meine Mixe“ durchsuchbar.
- **Packungsdaten und Kosten:** Pro Tabak kannst du Öffnungsdatum, Preis je Packung und Gramm je Packung eintragen. Mixmaker zeigt, wie lange eine Packung offen ist (mit Hinweis nach 60 Tagen), den Preis je Gramm und die Kosten eines Mixes. Das Regal zeigt den Preis je Packung, „Angaben fehlen“ listet Tabake ohne Preis oder Packungsgröße, und ein Mix ohne Kosten nennt den Tabak, an dem es liegt; ein Tipp führt dorthin.
- **Nichts geht aus Versehen verloren:** Jeder Mix aus Mix and Match bleibt unter „Zuletzt vorgeschlagen“ erhalten, und der Mix im Mixer ist auch noch da, wenn du Mixmaker zwischendurch verlässt. „Mix verwerfen“ entfernt ihn und lässt nur den Grundtabak stehen; hat der Mix einen Namen, Sterne, eine Notiz oder ein Tagebuch, fragt Mixmaker vorher.
- **Verbrauch abbuchen:** „Aus Larder abbuchen“ auf der Mix-Karte zieht die Gramm nach deiner Bestätigung vom Bestand ab und sagt dir je Tabak, was abgebucht wurde. Braucht Larder 7.15.1. Mit Larder 7.16 kannst du das rückgängig machen, auch beim Verwerfen des Mixes, „Nur wenn alles reicht“ wählen (alles oder nichts) und findest den Namen des Mixes im Verlauf von Larder.
- **Packungen im Blick:** Mit Larder listet der Editor jede Packung mit Gewichten, Füllstand, Öffnungs-, Einräum- und Haltbarkeitsdatum (oder Verbrauchsdatum), Preis und Bild; Tabake, die zur Neige gehen, sind markiert.
- **Mixe je Tabak:** Jeder Tabak zeigt, in wie vielen gespeicherten Mixen er steckt, und springt dorthin; „Meine Mixe“ hat außerdem einen Tabak-Filter.
- **Name und Notiz:** Gespeicherte Mixe können einen Namen und eine kurze Notiz bekommen (zum Beispiel „nächstes Mal weniger Minze“). Beides steht in „Meine Mixe“ und ist dort durchsuchbar.
- **Import:** Unter „Mehr → Tabaksorten → Sorten importieren“ kannst du eine JSON-, CSV- oder XML-Datei einlesen mit `brand`, `name`, `aromas` (deutsch oder englisch) und optional `base`, `strength` (light/medium/strong), `origin` und `on_stock` (kommt ins eigene Regal). Vor jeder Änderung siehst du eine Vorschau: was neu ist, was von deinen Daten abweicht (neue Noten grün, wegfallende rot; ein Tabak wird nie gelöscht) und was gleich ist (dann passiert nichts). Pro Tabak entscheidest du mit einem Haken. Importierte Tabake liegen nur in deinem Home Assistant und verlassen ihn nicht. Die Formate mit Beispielen stehen in [docs/import.md](docs/import.md) (englisch).
- **Stärke und Herkunft:** zwei optionale Felder pro Tabak (Editor, Import), mit Filtern und Sortierung in der Auswahl. Sie sind nur Information und ändern die Bewertung nicht.
- **Verbraucht:** Ein Knopf im Regal trägt eine Packung über die öffentliche Larder-Aktion `larder.take` aus (mit Rückfrage). Ob der Tabak danach auf die Einkaufsliste kommt, stellst du in Larder pro Produkt ein. Ohne Larder nimmt der Knopf den Tabak einfach aus deinem Regal.
- **Dein Geschmack und Ersatz:** „Meine Mixe“ zeigt, welche Aromen du magst und weniger magst, aus deinen Bewertungen. Fehlt der Tabak eines gespeicherten Mixes im Regal, schlägt der Mixer ähnliche vor, die trotzdem passen, und tauscht sie mit einem Klick ein.
- **Mehr-Seite:** Der Eintrag „Mehr“ in der unteren Leiste öffnet eine Seite mit Statistik, Einkaufshinweis, Reisetasche, Einstellungen, Tabaksorten, Gäste und Abneigungen, Mixer-Ansicht, Profilen, Rezeptvorlagen und Backup.

## Karte für dein Dashboard

![Karte mit dem Mix des Tages](docs/images/card.png)

Bearbeite ein Dashboard, füge eine Karte hinzu und wähle „Mixmaker“. Sie zeigt den Mix des Tages oder den letzten Mix, ein Knopf öffnet genau diesen Mix im Mixer. Du musst nichts installieren oder eintragen. In YAML:

```yaml
type: custom:mixmaker-card
show: day # oder last
```

Die Karte sehen alle, die das Dashboard sehen dürfen; den Knopf gibt es nur für Administratoren.

## Sensoren und Aktionen

| Sensor | Zeigt |
| --- | --- |
| Letzter Mix | den zuletzt gerauchten oder mit einer Aktion gespeicherten Mix mit Anteilen und Gramm |
| Mix des Tages | einen täglichen Vorschlag aus deinem Regal |
| Tabake fast leer | wie viele unter deiner Schwelle liegen und welche (nur mit Larder) |

`hookah_mixer.generate_mix` stellt einen Mix zusammen (auf Wunsch um einen Tabak herum, mit Vorlage und gespeichert), `hookah_mixer.save_mix` speichert einen.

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

## So funktioniert es

Das Geschmackswissen (Familien, Noten, welche Kombinationen passen) ist eigens für dieses Projekt geschrieben. Es beschreibt Geschmack allgemein, z. B. süß und säuerlich, cremig und frisch, und hängt nicht an Marken. Du kannst es korrigieren. Jeder Vorschlag hat einen Begründungs-Code, den das Dashboard in deiner Sprache in Text umsetzt.

## Entwicklung

```
pip install -r requirements_test.txt
pytest -q
ruff check .
npx eslint@10
python scripts/build_demo.py _site && python scripts/browser_test.py _site   # braucht playwright
```

Die Mix-Logik liegt in `custom_components/hookah_mixer/engine/` und kommt ohne Home-Assistant-Importe aus. Die gespeicherten Daten liegen in `store/`, die Befehle des Dashboards in `api/` und das Dashboard in `frontend/`: der Rahmen in `hookah-mixer-panel.js`, eine Datei je Seite in `panel/`, ohne Build-Schritt. `scripts/browser_test.py` bedient das Dashboard in einem echten Browser mit den Daten der Online-Demo.

## Lizenz

MIT, siehe [LICENSE](LICENSE). Die Schrift [Outfit](https://github.com/Outfitio/Outfit-Fonts) im Ordner `frontend` steht unter der SIL Open Font License 1.1 (`outfit-LICENSE.txt`). QR-Codes liest [jsQR](https://github.com/cozmo/jsQR) (Apache License 2.0) und erzeugt [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) (MIT), beide im Ordner `frontend/qr`.
