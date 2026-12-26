# Mischen, Mengen und Kosten

[← Zurück zur README](../../README.de.md) · [🇬🇧 English](../en/mixing.md) · 🇩🇪 Deutsch

## Mischen

- **Schritt für Schritt:** Du wählst einen Tabak und bekommst passende Vorschläge. Wählst du einen zweiten, werden die Vorschläge für die Kombination neu berechnet.
- **Mix and Match:** Du wählst einen Tabak, und der Mixer baut einen Mix darum. Es ist gewichteter Zufall und kein „bester Treffer“, du bekommst also nicht jedes Mal denselben Mix. Zuletzt gebaute Mixe werden vermieden. Passt nichts wirklich zu deinen Wünschen, bekommst du den besten Kompromiss, und Mixmaker sagt das dazu.
- **Worauf hast du Lust?** Schreib im Mixer ein paar Worte, zum Beispiel „frisch mit Mango“ oder *Dessert ohne Nuss, nicht zu süß*. Mixmaker zeigt, wie es sie verstanden hat, und nennt Wörter, die es nicht kennt. Es kennt frisch, süß, sauer, fruchtig, Dessert, cremig, würzig, blumig, sommerlich, winterlich, leicht, kräftig und mehr, dazu alle Aromen, auf Deutsch und Englisch. Das sind feste Wortlisten ohne KI, nichts geht nach außen. Die Stimmung gilt bis Mitternacht oder bis „Vergessen“. *Leicht* lässt kräftigen Tabak weg; ist die Stärke nicht eingetragen, steht das dabei.
- **Lernt aus deinen Reglern:** Nimmst du in mindestens vier gespeicherten Mixen immer weniger (oder mehr) von einem Aroma, starten neue Mixe ein Stück näher daran. Der Mixer sagt es dazu, zum Beispiel *Mit etwas weniger Minze, wie du es magst*. Gelernt wird nur aus Mixen, die du gespeichert, bewertet oder geraucht hast, nicht aus schlecht bewerteten, und höchstens um etwa ein Drittel. Unter „Mehr → Statistik“ siehst du, was gelernt wurde, schaltest es ab oder lässt es vergessen.
- **Klassiker:** bekannte Paare wie Traube und Minze oder Himbeere und Zitrone. Ein Tipp füllt sie mit deinen Tabaken, danach kannst du alles ändern. Zuerst kommen die, die mit deinem Regal gehen; bei den anderen steht, welches Aroma fehlt.
- **Festhalten:** Ein Schloss an jedem Tabak zeigt, was beim neuen Mischen im Mix bleibt. Am Anfang ist der Grundtabak festgehalten. Öffne sein Schloss oder halte fest, was dir gefällt. Was du festhältst, behält auch seinen Anteil. „Ganz neuer Mix“ behält nichts.
- **Einen Tabak ersetzen:** „Ersetzen“ zeigt ähnliche Tabake aus deinem Regal und andere, die zum Rest passen, jeweils mit der Passung des ganzen Mixes nach dem Tausch. Der Anteil bleibt gleich.
- **Aromen wünschen:** „Heute gern“ im Mixer nimmt einzelne Aromen, ganze Gruppen oder einfach Frucht, bis Mitternacht. Der Mixer sorgt dafür, dass jeder Wunsch im Mix ist, wenn dein Regal das hergibt, und sagt sonst Bescheid. In der Aktion `generate_mix` heißt das `wanted`.
- **Aromen weglassen:** „Heute ohne“ im Mixer schließt einzelne Aromen oder ganze Gruppen bis Mitternacht aus. Was nie in einen Mix soll, trägst du unter „Mehr → Gäste und Abneigungen“ ein; das gilt auch für den Mix des Tages und die Aktion. Wählst du einen Tabak selbst aus, darf er trotzdem hinein, Mixmaker weist dann nur darauf hin.
- **Nie wieder vorschlagen:** Der Knopf unter einem Mix, bei „Zuletzt vorgeschlagen“ und nach einer schlechten Bewertung sorgt dafür, dass genau diese Tabake nicht mehr vorgeschlagen werden, egal mit welchen Anteilen. Oder du sperrst nur ein Paar daraus, dann kommt es auch in größeren Mixen nicht vor. Das gilt für Mix and Match, Vorschläge, Vorlagen, den Mix des Tages und die Aktion. Gespeicherte Mixe bleiben, und selbst mischen kannst du weiterhin alles. Unter „Mehr → Nie wieder vorschlagen“ nimmst du es zurück.
- **Aufbrauchen:** Mit dem Haken „Aufbrauchen“ neben Mix & Match bevorzugt der Mixer Tabak, der lange offen ist, bald abläuft oder nur noch für einen Kopf reicht, und sagt das dazu. Mit Bestand aus Larder steht bei Tabaken und Mixen, für wie viele Köpfe sie reichen.
- **Wünsche und Optionen:** Wünsche, Gäste, „Aufbrauchen“, Vorlage und Lagerorte stehen in einem Block. Am Handy ist er zugeklappt und sagt in einer Zeile, was gerade gilt.
- **Rezeptvorlagen:** feste Mix-Muster wie Barkeeper-Specs: Sour, Dessert, Long Drink und Beerenschale. Eine Vorlage legt Rollen (Basis, Partner, Akzent, frischer Abschluss) und eine Geschmacksrichtung fest; Mix and Match füllt sie aus deinem Regal. Wähle eine im Mixer oder lass den Mixer wählen. Unter „Mehr → Rezeptvorlagen“ legst du eigene an, kopierst eine eingebaute oder machst aus einem Mix eine Vorlage.
- **Regler:** Je Tabak ein Regler, mit Finger, Maus oder Tastatur. Die anderen ziehen mit, damit die Summe bei 100 % bleibt, und die Gramm ändern sich beim Schieben. Einen genauen Anteil kannst du weiterhin eintippen. Das X nimmt einen Tabak aus dem Mix.
- **Woher die Passung kommt:** Ein Tipp auf die Zahl zeigt, aus welchen Punkten sie entsteht und was Basis, Partner, Akzent und Frische bedeuten.
- **Doppelte Aromen:** Bringen zwei Tabake eines Mixes dasselbe Aroma mit (zum Beispiel Pfirsich doppelt), steht das in der Mix-Karte, die Passung sinkt, Mix and Match vermeidet es und die Anteile fallen für die Wiederholung etwas kleiner aus. Kühlende Aromen, Vanille und Sahne dürfen doppelt vorkommen.
- **Mixer-Ansicht:** „Mehr → Mixer-Ansicht“ wechselt zwischen dem Rauch in den Farben der Aromen und dem Tabakkopf von oben.

## Mengen und Kosten

- **Gramm:** Du gibst die benötigte Menge ein und bekommst die Gramm pro Tabak mit einer Nachkommastelle. Die Summe stimmt immer.
- **Köpfe und Pods:** Speichere Profile mit den Gramm pro Stück (eine Schale oder ein Pod mit etwa 12 g) und der Anzahl, die du meist nutzt. Zwei gleiche Pods ergeben einen Mix mit 24 g: Du wählst Profil und Anzahl, die Gramm werden eingetragen. Ein Profil kann das Standardprofil sein. Weitere Runden (ein zweiter Kopf, Gäste) werden addiert, die Mengen je Tabak gelten für die ganze Runde zusammen.
- **Packungsdaten und Kosten:** Pro Tabak kannst du Öffnungsdatum, Preis je Packung und Gramm je Packung eintragen. Mixmaker zeigt, wie lange eine Packung offen ist (mit Hinweis nach 60 Tagen), den Preis je Gramm und die Kosten eines Mixes. Das Regal zeigt den Preis je Packung, „Angaben fehlen“ listet Tabake ohne Preis oder Packungsgröße, und ein Mix ohne Kosten nennt den Tabak, an dem es liegt; ein Tipp führt dorthin.

## So funktioniert es

Das Geschmackswissen (Familien, Aromen, welche Kombinationen passen) ist eigens für dieses Projekt geschrieben. Es beschreibt Geschmack allgemein, z. B. süß und säuerlich, cremig und frisch, und hängt nicht an Marken. Du kannst es korrigieren. Jeder Vorschlag hat einen Begründungs-Code, den das Dashboard in deiner Sprache in Text umsetzt.
