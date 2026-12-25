# Regal, Tabaksorten und Barcodes

[← Zurück zur README](../../README.de.md) · [🇬🇧 English](../en/shelf.md) · 🇩🇪 Deutsch

## Regal und Tabaksorten

- **Dein Regal:** Standardmäßig werden nur Tabake vorgeschlagen, die du wirklich hast. Du hakst sie selbst ab, oder dein Bestand kommt aus Larder. Dann wählst du auch, welche Orte zählen, zum Beispiel heute nur „Reisetasche“ ([mit und ohne Larder](larder.md)).
- **Tabak ins Regal legen:** Der große Knopf im Regal öffnet eine Suche über alle Sorten, die Mixmaker kennt; ein Tipp, und der Tabak steht im Regal. Nur wenn er fehlt, legst du eine neue Sorte an. Mit Larder räumst du ihn dort ein, dann erscheint er von selbst.
- **Regal als Karten:** Ein Ring je Tabak zeigt, wie voll deine Packungen sind (ohne bekannte Packungsgröße rechnet er mit 200 g, das lässt sich ändern). Ein Tipp auf die Karte öffnet Aromen, Packungsdaten und alles, was du damit tun kannst; „Im Regal“, „Offen“ und „Fast leer“ sind einen Tipp entfernt. Unter „Offen“ steht der Tabak zuerst, der am längsten offen ist.
- **Auswahl:** Markenkacheln, ein Suchfeld (Name, Marke, Aroma auf Deutsch oder Englisch) und Filter (Kategorie, Tabakblatt, Aroma, Stärke, Herkunft) im Regal, in der Sortenliste und bei der Tabakauswahl im Mixer. Die Filter merkt sich dein Browser.
- **Mixe je Tabak:** Jeder Tabak zeigt, in wie vielen gespeicherten Mixen er steckt, und springt dorthin; „Meine Mixe“ hat außerdem einen Tabak-Filter.
- **Verbraucht:** Ein Knopf im Regal nimmt den Tabak aus deinem Regal; mit Larder trägt er dort nach Rückfrage eine Packung aus.
- **Verlauf je Tabak:** Der Editor listet, wann ein Tabak ins Regal gelegt oder herausgenommen, verbraucht wurde oder im Larder-Bestand aufgetaucht oder verschwunden ist (die letzten zehn Einträge).
- **Stärke und Herkunft:** zwei optionale Felder pro Tabak (Editor, Import), mit Filtern und Sortierung in der Auswahl. Sie sind nur Information und ändern die Bewertung nicht.
- **Dein Eindruck:** Auf der Karte im Regal und im Editor bewertest du einen Tabak: Geschmack und Verträglichkeit von 1 bis 5, wie viel Hitze er braucht, und eine Notiz. Alles ist freiwillig, und du kannst danach filtern und sortieren. Mix and Match und die Vorschläge nehmen lieber, was du magst; was du mit 1 bei der Verträglichkeit bewertest, wird nie von selbst gezogen. Wählst du so einen Tabak selbst, sagt der Mixer es nur. Er sagt auch, wenn ein Tabak mit wenig und einer mit viel Hitze zusammenkommen. Das ist nur dein Eindruck und kein medizinischer Rat. Er bleibt in deinem Home Assistant und im Backup und steht nie in geteilten Mixen, QR-Codes oder Listen.
- **Geschmacksdaten:** Im Repository liegt ein kleiner offener Datensatz (`custom_components/hookah_mixer/data/flavors.json`: Marke, Sorte, Aromen, Tabakbasis). Im Dashboard korrigierst du die Aromen jedes Tabaks oder legst eigene an. Ergänzungen zum Datensatz sind als Pull Request oder Issue willkommen.
- **Import:** Unter „Mehr → Tabaksorten → Sorten importieren“ kannst du eine JSON-, CSV- oder XML-Datei einlesen mit `brand`, `name`, `aromas` (deutsch oder englisch) und optional `base`, `strength` (light/medium/strong), `origin` und `on_stock` (kommt ins eigene Regal). Vor jeder Änderung siehst du eine Vorschau: was neu ist, was von deinen Daten abweicht (neue Aromen grün, wegfallende rot; ein Tabak wird nie gelöscht) und was gleich ist (dann passiert nichts). Pro Tabak entscheidest du mit einem Haken. Importierte Tabake liegen nur in deinem Home Assistant und verlassen ihn nicht. Die Formate mit Beispielen stehen in [Importformate](import.md).
- **Import und Export:** Das Regal gibt nur weiter, was du wirklich hast („Regal exportieren“, mit Gramm). Die Liste aller Sorten liegt unter „Mehr → Tabaksorten“, ohne Bestand, Preise und Mixe.

## Barcodes

- **Packung per Barcode erkennen:** Liegt in Larder eine Packung mit einem Namen, den Mixmaker nicht kennt, oder tippst du die Nummer in die Suche bei „Tabak ins Regal legen“, schaut Mixmaker in deine Barcode-Liste. Es schlägt dir die Sorte mit Aromen und Packungsgröße vor, du bestätigst einmal mit „Stimmt“. Danach wird die Packung immer erkannt.
- **Scannen:** „Barcode scannen“ bei „Tabak ins Regal legen“ und im Editor eines Tabaks öffnet die Kamera: den Scanner der Home-Assistant-App oder die Kamera im Browser (braucht HTTPS). Im Browser geht auch „Foto machen“, das funktioniert ohne HTTPS. Bilder werden auf deinem Gerät gelesen und nirgendwohin geschickt. Suchen oder die Zahl eintippen kannst du immer. Mit Larder öffnet „In Larder scannen“ dort gleich das Einräumen.
- **Deine Barcode-Liste:** „Mehr → Tabaksorten → Barcodes“ liest eine Liste aus einer Datei oder übernimmt, was Larder kennt (ab Larder 7.31, davor nur die Packungen im Bestand). Eine Vorschau zeigt, was neu ist und was abweicht. Eine Liste legt keine Tabake an und ändert keinen Bestand. Mixmaker bringt keine Liste mit und lädt auch keine herunter.
- **Von Hand:** Im Editor eines Tabaks gibt es ein Feld für seine Barcodes. Bei einer Packung, die nicht erkannt wird, sucht „Selbst zuordnen“ in deinen Tabaken.
- **Es wird nicht geraten:** Ein Barcode, der bei zwei Tabaken steht, wird nur gemeldet. Ein Tabak, der unter eigenem Namen im Bestand ist, wird nie durch einen Barcode verschoben.
- **Auch bei den Sorten:** Import und Export der Tabaksorten nehmen die Barcodes mit, siehe [Importformate](import.md#barcodes).
