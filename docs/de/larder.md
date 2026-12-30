# Mit und ohne Larder

[← Zurück zur README](../../README.de.md) · [🇬🇧 English](../en/larder.md) · 🇩🇪 Deutsch

Mixmaker funktioniert für sich allein. Führst du deinen Bestand in [Home Assistant Larder](https://github.com/yan14/ha-larder), kommen ein paar Dinge dazu:

| | Mit Larder (ab 7.9) | Ohne Larder |
| --- | --- | --- |
| Dein Bestand | wird aus Larder gelesen (Bereich „Genuss / Hobby“, öffentliche Aktion `larder.get_stock`); du wählst, welche Orte zählen | du hakst im Reiter *Regal* ab, was du hast, oder importierst es aus einer Datei; wenn du magst, mit [Packungen und Gramm](shelf.md#eigene-packungen-ohne-larder) |
| Gramm | werden gegen den Bestand geprüft | werden gegen deine eigenen Packungen geprüft, wenn du welche eingetragen hast |
| „Verbraucht“ | nimmt eine Packung aus Larder (`larder.take`) | nimmt die offene Packung aus deiner Liste oder den Tabak aus deinem Regal |
| „Angebrochen“ | markiert die Packung in Larder als geöffnet (`larder.mark_opened`) | merkt sich das Datum in Mixmaker |
| Gramm eines Mixes abbuchen | nach deiner Bestätigung (`larder.take`, ab Larder 7.15.1) | nach deiner Bestätigung, aus deinen eigenen Packungen |
| Abbuchung rückgängig machen | ja, bis zu 30 Tage (`larder.undo`, ab Larder 7.16) | ja, bis zu 30 Tage |
| Änderungen im Bestand | sofort (Ereignis `larder_stock_changed`, ab Larder 7.16), sonst alle 15 Minuten | - |
| Öffnungsdatum, Preis, Gewichte | aus Larder (ab 7.15.1) | Datum, Preis und Packungsgröße trägst du selbst ein |
| Barcodes | die deiner Packungen und die eigene Liste von Larder (`larder.get_barcodes`, ab Larder 7.31), nach einer Vorschau | aus einer Datei oder eingetippt |
| Einkaufsliste | Larder führt seine eigene; „Auf die Einkaufsliste“ nutzt eine To-do-Liste von Home Assistant | „Auf die Einkaufsliste“ nutzt eine To-do-Liste von Home Assistant |
| Mindesthaltbarkeit, Läden, Kassenbons, Mindestbestand | ja | nein, das bleibt bei Larder |
| Wenn Larder nicht antwortet | dein eigenes Regal wird genutzt | - |

Alles andere (Mixen, Vorschläge, Gramm, Köpfe und Pods, Meine Mixe, Geschmack, Statistik, Teilen) funktioniert in beiden Fällen gleich. Mixmaker nutzt nur die öffentlichen Aktionen von Larder und schaut nie in dessen Innenleben.

**Es zählt immer nur eins von beiden.** Solange der Bestand aus Larder kommt, ruhen deine eigenen Packungen: Sie bleiben gespeichert, werden nie dazugezählt, und bei „Quelle des Regals“ steht, wie viele es sind. Ohne Larder gelten sie wieder. Ist Larder installiert, antwortet aber gerade nicht, zählen nur die Haken in deinem Regal, nicht die alten Gramm.

Du brauchst Larder ab 7.9 (Aktion `larder.get_stock`). Mit Larder 7.15.1 kommen Öffnungsdatum, Preise, Gewichte und das Abbuchen dazu, mit 7.16 Rückgängig, sofortige Änderungen, Barcodes und Bilder.

## Was mit Larder dazukommt, im Einzelnen

- **Kosten und echter Verbrauch (Larder 7.16):** Was ein Mix insgesamt und je Kopf kostet, der letzte Preis je Laden und der Preisverlauf eines Tabaks. Die Statistik zeigt, was wirklich geraucht wurde: Gramm und Kosten je Monat, meistgerauchte Tabake und Mixe.
- **Geht zur Neige:** Als fast leer zählt der Mindestbestand des Produkts in Larder, sonst deine eigene Grenze. Dazu siehst du, wie viele Tage ein Tabak etwa noch reicht.
- **Gemixtes abbuchen:** „Gemixt“ zieht die Gramm nach deiner Bestätigung vom Bestand ab, sagt dir je Tabak, was abgebucht wurde, und nimmt Menge und Kosten später ins Tagebuch mit. „Geraucht“ macht beides auf einmal. „Nur abbuchen“ unter „Mehr zu diesem Mix“ lässt das Tagebuch weg. Braucht Larder 7.15.1. Mit Larder 7.16 kannst du das rückgängig machen, auch beim Verwerfen des Mixes, „Nur wenn alles reicht“ wählen (alles oder nichts) und findest den Namen des Mixes im Verlauf von Larder.
- **In Dose umfüllen (Larder 7.40):** Beim Tabak im Regal buchst du einen Teil einer Packung in eine Dose von Larder um, zum Beispiel für die Reisetasche. Nach deiner Bestätigung ist in der Packung weniger und in der Dose mehr, die Gesamtmenge bleibt gleich, und es zählt nicht als geraucht. Rückgängig geht auch. Zum Mischen nimmt Mixmaker zuerst die offene Packung. Soll es aus der Dose kommen, wähle bei „Quelle des Regals“ nur deren Ort. Dosen und ihre NFC-Tags richtest du in Larder ein.
- **Eine Sitzung, ein Eintrag:** Hast du die Sitzung in den letzten sechs Stunden schon ins Tagebuch geschrieben, zum Beispiel über den Timer, kommt die Abbuchung zu diesem Eintrag. Der Mix zählt nur einmal.
- **Packungen im Blick:** Mit Larder listet der Editor jede Packung mit Gewichten, Füllstand, Öffnungs-, Einräum- und Haltbarkeitsdatum (oder Verbrauchsdatum), Preis und Bild; Tabake, die zur Neige gehen, sind markiert.
- **Dein Regal:** Standardmäßig werden nur Tabake vorgeschlagen, die du wirklich hast. Ohne Larder hakst du das Regal selbst ab. Mit [Larder ab 7.9](https://github.com/yan14/ha-larder) wird der Bestand über die öffentliche Aktion `larder.get_stock` gelesen (Bereich „Genuss / Hobby“): Ein Tabak gilt als vorhanden, wenn er im Bestand liegt, die Gramm werden gegen den Mix geprüft, und du wählst, welche Larder-Orte zählen: ein Bereich oder ein Fach darin (z. B. heute nur „Reisetasche“, morgen nur „Keller Regal 1“). Bei einem Fach werden dessen Packungen genau zusammengezählt (ab Larder 7.13; ältere Versionen nennen nur eine Obergrenze). Larder-Produkte, die der Datensatz nicht kennt, erscheinen ohne Aromen, damit du sie ergänzen kannst. Von allein wird Larder nur gelesen; entnommen oder geöffnet wird nur, was du mit einem Klick bestätigst. Fehlt Larder oder antwortet nicht, gilt dein eigenes Regal.
- **Namen im Verlauf:** Larder schreibt nur den Namen einer Packung in den Verlauf. Mixmaker merkt sich deshalb, welcher Tabak das war, auch wenn die Packung leer ist. Bleibt ein Name unklar, wählst du in der Statistik oder im Jahresrückblick unter „Welcher Tabak ist das?“ den richtigen.
- **Verbraucht:** Ein Knopf im Regal trägt eine Packung über die öffentliche Larder-Aktion `larder.take` aus (mit Rückfrage). Ob der Tabak danach auf die Einkaufsliste kommt, stellst du in Larder pro Produkt ein. Ohne Larder nimmt der Knopf den Tabak einfach aus deinem Regal.
- **Einkaufsliste:** Ein Tipp setzt einen Tabak nach Rückfrage auf die Einkaufsliste. Ab Larder 7.17 wählt Larder die Liste, sonst nimmst du eine To-do-Liste aus Home Assistant.
