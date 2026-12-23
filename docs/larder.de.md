# Mit und ohne Larder

[← Zurück zur README](../README.de.md)

Mixmaker funktioniert für sich allein. Führst du deinen Bestand in [Home Assistant Larder](https://github.com/yan14/ha-larder), kommen ein paar Dinge dazu:

| | Mit Larder (ab 7.9) | Ohne Larder |
| --- | --- | --- |
| Dein Bestand | wird aus Larder gelesen (Bereich „Genuss / Hobby“, öffentliche Aktion `larder.get_stock`); du wählst, welche Orte zählen | du hakst im Reiter *Regal* ab, was du hast, oder importierst es aus einer Datei |
| Gramm | werden gegen den Bestand geprüft | nicht geprüft |
| „Verbraucht“ | nimmt eine Packung aus Larder (`larder.take`) | nimmt den Tabak aus deinem Regal |
| „Angebrochen“ | markiert die Packung in Larder als geöffnet (`larder.mark_opened`) | merkt sich das Datum in Mixmaker |
| Gramm eines Mixes abbuchen | nach deiner Bestätigung (`larder.take`, ab Larder 7.15.1) | nicht nötig |
| Abbuchung rückgängig machen | ja, bis zu 30 Tage (`larder.undo`, ab Larder 7.16) | - |
| Änderungen im Bestand | sofort (Ereignis `larder_stock_changed`, ab Larder 7.16), sonst alle 15 Minuten | - |
| Öffnungsdatum, Preis, Gewichte | aus Larder (ab 7.15.1) | Datum, Preis und Packungsgröße trägst du selbst ein |
| Einkaufsliste | Larder führt seine eigene; „Auf die Einkaufsliste“ nutzt eine To-do-Liste von Home Assistant | „Auf die Einkaufsliste“ nutzt eine To-do-Liste von Home Assistant |
| Wenn Larder nicht antwortet | dein eigenes Regal wird genutzt | - |

Alles andere (Mixen, Vorschläge, Gramm, Köpfe und Pods, Meine Mixe, Geschmack, Statistik, Teilen) funktioniert in beiden Fällen gleich. Mixmaker nutzt nur die öffentlichen Aktionen von Larder und schaut nie in dessen Innenleben.
