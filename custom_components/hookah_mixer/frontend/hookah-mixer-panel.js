/* Mixmaker panel: plain web component, no build step. */

const TEXT = {
  de: {
    saveErr: "Das wurde nicht gespeichert.",
    title: "Mixmaker", menu: "Menü", tabMix: "Mixer", tabShelf: "Regal", tabMixes: "Meine Mixe",
    mxNote: "Notiz, z. B. nächstes Mal weniger Minze", mxSearch: "Mixe durchsuchen …",
    mxFav: "Favorit", mxOpen: "Öffnen", mxDelete: "Löschen", mxOnlyFav: "Nur Favoriten", mxEmpty: "Noch keine gespeicherten Mixe. Gib einem Mix Sterne oder einen Namen oder tippe im Mixer auf „Speichern“.",
    mxHint: "Gute Bewertungen machen die Tabake und Paare eines Mixes etwas wahrscheinlicher, schlechte etwas unwahrscheinlicher. Mix and Match und die Vorschläge berücksichtigen das.",
    used0: "noch nicht geraucht", mxKeep: "Speichern", mxKept: "Gespeichert", mxSmoked: "Heute geraucht", sugTitle: "Zuletzt vorgeschlagen", sugHint: "Diese Mixe hat Mix and Match gemacht. Gib einem Sterne oder einen Namen oder tippe auf „Speichern“, dann steht er bei deinen Mixen.", sugAll: "Alle zeigen ({n})", setTitle: "Einstellungen", setIntro: "Das gilt für das Regal, die Kosten und die Vorschläge.", setMore: "Mehr zum Einstellen", edNew: "Neue Sorte", edEdit: "Sorte bearbeiten", edLocked: "Marke und Name kommen aus der Sortenliste und lassen sich hier nicht ändern.", edFind: "Aroma suchen …", edNone: "Kein Aroma gefunden.", edChosen: "Gewählt", edNoChosen: "Noch kein Aroma gewählt.", edDrop: "Deine Änderungen an dieser Sorte verwerfen?", priceOdd: "{p} für {g} g sind {x} je Gramm. Das ist ungewöhnlich. Stimmt es so?", mxUsed: "mal geraucht", tob1: "1 Tabak im Regal", res1: "1 Treffer", unk1: "1 unbekannter Tabak wird als eigener Tabak ohne Aromen angelegt (nicht im Regal).", there1: "1 davon steht schon im Regal.", used1: "1 mal geraucht", mxDiscard: "Mix verwerfen", mxDiscardHint: "Löscht den gespeicherten Mix. Nur der Grundtabak bleibt in der Auswahl.", pkByRating: "Bewertung",
    pickFirst: "Wähle einen Tabak, dann siehst du, was dazu passt.",
    search: "Suchen …", selected: "Auswahl", clear: "Leeren",
    srcPlaces: "Wo liegt es", srcUpTo: "bis zu", srcPlaceHint: "Diese Larder-Version nennt bei einem Fach nur die Menge des ganzen Bereichs. „Bis zu“ heißt deshalb: Obergrenze.",
    pkSearch: "Name, Marke oder Aroma …", pkBack: "← Alle Marken", 
    pkOnShelf: "im Regal", pkFilters: "Filter", pkReset: "Zurücksetzen", 
    pkCat: "Kategorie", pkBase: "Tabakblatt", pkNote: "Aroma", pkSort: "Sortierung", pkAny: "Alle", pkByName: "Name", pkByBrand: "Marke",
    pkMore: "Mehr anzeigen", pkMoreBrands: "Alle Marken zeigen", pkFewerBrands: "Weniger Marken", pkNone: "Nichts gefunden.", pkResults: "Treffer",
    tplLabel: "Rezeptvorlage", tplNone: "Ohne Vorlage", tplAuto: "Der Mixer wählt", tplUsed: "Vorlage", tplOptional: "optional",
    tplDir: "Richtung", dir_sweet: "süß", dir_tart: "spritzig", dir_fresh: "frisch", dir_rich: "cremig und rund",
    tpl_sour: "Sour", tpl_dessert: "Dessert", tpl_long_drink: "Long Drink", tpl_berry_bowl: "Beerenschale",
    tplDesc_sour: "Süße Frucht als Basis, Zitrus als Gegenspieler, zum Schluss ein Hauch Kühle.",
    tplDesc_dessert: "Cremiges oder Gebäck als Basis, Frucht dazu, wenn es passt ein Gewürz als Akzent.",
    tplDesc_long_drink: "Tropische Basis, Zitrus dazu und etwas Kühle: lang und erfrischend.",
    tplDesc_berry_bowl: "Beeren als Basis mit Beeren, Steinobst oder Traube, optional ein Spritzer Zitrus.",
    matchBtn: "Mix and Match", matchSize: "Sorten", matchNone: "Dazu habe ich nichts Passendes gefunden.",
    fitsNow: "Passt dazu", nothingFits: "Dazu passt nichts mehr aus deinem Regal.",
    onlyShelf: "Nur mein Regal", add: "Dazu", remove: "Entfernen",
    score: "Passung", mix: "Dein Mix", grams: "Gramm gesamt",
    share: "Anteil %", resetShares: "Anteile zurücksetzen", g: "g",
    lastsN: "reicht noch etwa {n} Tage", lasts1: "reicht noch etwa einen Tag", lastsLong: "reicht noch über ein Jahr", minG: "Mindestbestand {n} g", minP: "Mindestbestand {n} Packungen", minHint: "Der Mindestbestand kommt aus Larder. Ohne eigenen gilt die Grenze oben.",
    costBowl: "je Kopf", costMissing: "Kosten unbekannt, der Preis je Packung fehlt bei", costGuess: "Packungsgröße unbekannt, {n} g angenommen bei", sizeRest: "Larder meldet {r} g als volle Packung. Das ist wohl nur der Rest, Mixmaker rechnet mit {n} g.", priceNone: "Kein Preis hinterlegt", pricePack: "je Packung", noPrice: "Preis fehlt", noSize: "Größe fehlt", realGuess: "Ohne bekannte Packungsgröße rechnen die Kosten mit {n} g je Packung.",
    prStores: "Preise je Laden", prBest: "am günstigsten", prHistory: "Preisverlauf",
    buyLow: "Geht zur Neige", buyLowHint: "Unter dem Mindestbestand oder unter deiner Grenze für fast leer.",
    realTitle: "Wirklich geraucht", realHint: "Aus den Entnahmen in Larder, bis zu zwei Jahre zurück. Weggeworfenes zählt nicht mit. Kosten mit dem Preis, der damals galt, sonst mit dem heutigen.", realNone: "In diesem Zeitraum wurde in Larder nichts entnommen.",
    realMonths: "Je Monat", realTob: "Meistgeraucht", realMixes: "Meistgerauchte Mixe", realMixHint: "Zählt Mixe, die du über Mixmaker in Larder abgebucht hast.", realThrown: "{g} g weggeworfen.", realNoG: "{n} Entnahmen ohne bekanntes Gewicht fehlen hier.", realPartly: "Bei Beträgen mit „ab“ fehlt für einen Teil der Preis.", costFrom: "ab",
    expHint: "Alle Sorten als Datei für den Import in einem anderen Mixmaker, ohne Bestand, Preise und Mixe", expDone: "{n} Tabake exportiert. In der Datei stehen nur die Sorten, nicht dein Bestand. Gib sie bitte nur privat weiter.", expErr: "Der Export hat nicht geklappt",
    useUp: "Aufbrauchen", useUpHint: "Bevorzugt Tabak, der lange offen ist, bald abläuft oder nur noch für einen Kopf reicht. Passen muss er trotzdem.", useUpTitle: "Sollte bald weg",
    uu_expired: "seit {n} Tagen abgelaufen", uu_expires: "läuft in {n} Tagen ab", uu_today: "läuft heute ab", uu_open: "seit {n} Tagen offen", uu_last: "nur noch {n} g",
    bowlsN: "reicht für {n} Köpfe", bowls1: "reicht für einen Kopf", bowls0: "reicht nicht für einen Kopf", bowlsHint: "Mit {g} g je Kopf, wie im Standard-Profil unter Köpfe und Pods.",
    slAdd: "Auf die Einkaufsliste", slAsk: "„{n}“ auf die Einkaufsliste setzen?", slDone: "„{n}“ steht jetzt auf der Liste {l}.", slAlready: "„{n}“ stand schon auf der Liste {l}.", slErr: "Das hat nicht geklappt", slPick: "Einkaufsliste", slPickNone: "Liste wählen …", slPickHint: "Larder ab 7.17 wählt die Liste selbst. Hier nimmst du eine To-do-Liste aus Home Assistant.", slNoList: "Bitte zuerst eine Einkaufsliste wählen.", slNoTodo: "Für die Einkaufsliste gibt es noch keine To-do-Liste in Home Assistant.",
    moreBag: "Reisetasche", bagIntro: "Trage ein, wie viele Köpfe du von welchem Mix rauchen willst. Mixmaker rechnet aus, was du einpacken musst. Abgebucht wird dabei nichts.", bagBowlG: "Gramm je Kopf", bagBowls: "Köpfe", bagNone: "Noch keine gespeicherten Mixe.", bagPack: "Einpacken", bagTotal: "Köpfe {n} · insgesamt {g} g", bagShort: "es fehlen {g} g", bagUnknown: "Bestand unbekannt", bagOk: "genug da", bagEmpty: "Noch nichts eingetragen.", bagClear: "Leeren", bagCopy: "Liste kopieren",
    tkDiary: "Auch ins Tagebuch", tkDiaryHint: "Legt beim Abbuchen einen Tagebucheintrag mit Menge und Kosten an. Der Mix wird dafür gespeichert.", tkDiaryDone: "Im Tagebuch eingetragen", dBooked: "Abgebucht", dUndone: "wieder zurückgebucht", dUndonePart: "teilweise zurückgebucht", dFill: "Was du jetzt einträgst, kommt zur letzten Abbuchung dazu.",
    moreShopping: "Einkaufshinweis", moreTemplates: "Rezeptvorlagen", moreBackup: "Backup und Wiederherstellen",
    buyIntro: "Was deinem Regal am meisten bringt. Gerechnet wird mit den Aromen, nicht mit Preisen oder Verfügbarkeit.",
    buyMissing: "Fehlt für deine Lieblingsmixe", buyMissingNone: "Für deine gut bewerteten Mixe ist alles da.",
    buyMissingHint: "Hier fehlt genau dieser eine Tabak (Mixe ab 4 Sternen oder mit Herz).", buyMixes: "Mixe", buyMix: "Mix",
    buyUseful: "Passt gut zu deinem Regal", buyUsefulHint: "Tabake aus der Liste, die mit vielen deiner Tabake sehr gut harmonieren und etwas Neues mitbringen.",
    buyPairs: "passt sehr gut zu {n} von {m} Tabaken", buyWith: "z. B. mit", buyNew: "neu im Regal", buyFew: "Dafür brauchst du mindestens drei Tabake mit Aromen im Regal.",
    tplIntro: "Eine Vorlage sagt, welche Aromen in welcher Rolle in den Mix kommen. Eigene Vorlagen stehen im Mixer bei der Rezeptvorlage zur Auswahl.",
    tplOwn: "Eigene Vorlagen", tplOwnNone: "Noch keine eigene Vorlage. Lege eine neue an, kopiere eine eingebaute oder nimm im Mixer einen Mix als Vorlage.",
    tplBuiltin: "Eingebaute Vorlagen", tplNew: "Neue Vorlage", tplCopy: "Kopieren", tplName: "Name", tplRole: "Rolle", tplFams: "Aromen (eins davon reicht)", tplAddSlot: "Rolle hinzufügen",
    tplBad: "Bitte einen Namen eintragen und bei jeder Rolle mindestens ein Aroma wählen.", tplTaken: "Diesen Namen gibt es schon.", tplErr: "Das hat nicht geklappt",
    tplCool: "Kühlende Aromen wie Minze oder Eis", tplFromMix: "Als Vorlage", tplNoDraft: "Aus diesem Mix lässt sich keine Vorlage machen, weil Aromen fehlen.", tplDelAsk: "Vorlage „{n}“ löschen?",
    bkIntro: "Eine Datei mit allem, was du eingetragen hast. Der Bestand in Larder gehört nicht dazu, den sichert Larder selbst.",
    bkSaveTitle: "Sichern", bkSave: "Backup herunterladen", bkRestoreTitle: "Wiederherstellen", bkPick: "Datei auswählen",
    bkRestoreHint: "Du siehst zuerst, was in der Datei steckt. Erst nach deiner Bestätigung wird etwas ersetzt.",
    bkBad: "Das ist kein Mixmaker-Backup oder die Datei ist beschädigt.", bkNewer: "Das Backup stammt aus einer neueren Version. Bitte zuerst Mixmaker aktualisieren.", bkBig: "Die Datei ist zu groß.",
    bkFrom: "Backup vom", bkNow: "Jetzt", bkFile: "Datei", bkGo: "Alles ersetzen", bkWarn: "Deine jetzigen Daten werden komplett durch die Datei ersetzt, nicht ergänzt. Lade vorher ein aktuelles Backup herunter, wenn du zurück willst.",
    bkAsk: "Wirklich alle jetzigen Daten durch das Backup ersetzen?", bkDone: "Backup eingespielt.", bkErr: "Das Einspielen hat nicht geklappt",
    bk_shelf: "Tabake im eigenen Regal", bk_custom: "Eigene Tabake", bk_overrides: "Geänderte Tabake", bk_mixes: "Gespeicherte Mixe", bk_diary: "Tagebucheinträge", bk_templates: "Eigene Vorlagen", bk_heads: "Köpfe und Pods", bk_extras: "Preise und Öffnungsdaten", bk_events: "Verlaufseinträge",
    moreStats: "Statistik", statsTitle: "Statistik", rng30d: "30 Tage", rngYear: "Jahr", rngAll: "Alles",
    stTotals: "{m} Mixe, {c}× geraucht. Im Regal: {s} Tabake, davon {u} noch nicht geraucht.", stEmpty: "Noch nichts zu zählen. Sobald du Mixe machst, steht hier mehr.",
    stMost: "Am häufigsten geraucht", stUnused: "Im Regal, aber noch nicht geraucht", stBest: "Beste Mixe", stBrands: "Lieblingsmarken", stUsedUp: "Zuletzt verbraucht", stAdded: "Zuletzt hinzugefügt",
    histTitle: "Verlauf", histNone: "Noch keine Einträge.", hist_added: "Ins Regal gelegt", hist_removed: "Aus dem Regal genommen", hist_used_up: "Verbraucht", hist_stock_in: "Im Larder-Bestand aufgetaucht", hist_stock_out: "Aus dem Larder-Bestand verschwunden",
    shShare: "Teilen", shTitle: "Mix teilen", shCopyText: "Text kopieren", shCopyCode: "Code kopieren", shDownload: "Als Datei", shCopied: "Kopiert.", shClose: "Schließen", shHint: "Text und Code enthalten Name, Notiz, Tabake, Anteile und Gramm, nichts von deinem Bestand.",
    shImportTitle: "Mix einlesen", shImportHint: "Füge einen geteilten Text oder Code ein oder wähle eine Datei.", shRead: "Einlesen", shFile: "Datei wählen", shSave: "Mix speichern", shSaveAdd: "Speichern und unbekannte Tabake anlegen",
    shUnknown: "{n} unbekannte Tabake werden als eigene Tabake ohne Aromen angelegt (nicht im Regal).", shKnown: "bekannt", shNew: "neu", shBad: "Das ist kein gültiger Mixmaker-Code.", shDone: "Mix gespeichert.", shErr: "Fehler",
    tobMixes: "Meine Mixe mit diesem Tabak", mixFilter: "Nach Tabak filtern", mixFilterPick: "Tabak wählen …", mixFilterClear: "Filter aufheben",
    diaryTitle: "Tagebuch", dResult: "Ergebnis", dAdd: "Eintragen", dEmpty: "Noch keine Einträge.", dDel: "Eintrag löschen",
    extraTitle: "Packung", exOpened: "Geöffnet am", exPrice: "Preis je Packung", exPack: "Gramm je Packung", exPerG: "je Gramm", exOpenDays: "seit {n} Tagen offen", exDry: "{n} ist schon {d} Tage offen und könnte trocken werden.", costLine: "Kosten etwa", costHint: "aus Preis und Packungsgröße der Tabake",
    dev_hmd: "HMD", dev_chimney: "Kamin", dev_foil: "Alufolie", dev_ehmd: "E-HMD", head_phunnel: "Phunnel", head_vortex: "Vortex", head_multi: "Mehrloch", head_xkah: "Xkah", head_other: "Andere",
    dSetup: "Setup", dDevice: "Aufbau", dHead: "Kopf", dHeadDesc: "Beschreibung des Kopfs (z. B. Xkah pro)", dStart: "Anrauchen", dSmoke: "Rauchen", dCoalsF: "Kohlen (z. B. 2x 27, 1x 26)", dLayout: "Anordnung (z. B. Micky Maus)", dMinF: "Minuten", dDeg: "°C", dStepAdd: "Stufe hinzufügen", dStepDel: "Stufe entfernen",
    opBtn: "Angebrochen", opToday: "heute geöffnet", opHint: "Heute geöffnet: merkt das Datum (in Larder, sonst hier).", opAskLarder: "Eine Packung von „{n}“ in Larder als heute geöffnet markieren?", opAskOwn: "„{n}“ als heute geöffnet merken?", opDone: "als geöffnet vermerkt", opAlready: "Es ist schon eine Packung offen, nichts geändert.", opOwn: "Datum hier in Mixmaker gemerkt.",
    hist_opened: "Geöffnet", hist_taken: "Aus Larder entnommen", hist_undone: "Entnahme rückgängig gemacht", hist_put_away: "In Larder eingeräumt", low: "fast leer", lowSet: "Fast leer unter", packSet: "Übliche Packungsgröße", packHint: "Gilt für die Ringe im Regal und die Kosten, wenn die Größe einer Packung nicht bekannt ist. Beim Tabak kannst du sie genau eintragen.", leftG: "noch {g} g übrig", fillL: "Füllstand",
    pkTitle: "Packungen in Larder", pkTare: "leer", pkNet: "Inhalt", pkGross: "gesamt", pkOpen: "offen seit {d}", pkOpenNo: "offen", pkBest: "haltbar bis", fromLarder: "aus Larder", src_receipt: "Kassenbon", src_own: "eigener Preis", src_openprices: "Open Prices",
    tkStrict: "Nur wenn alles reicht", tkStrictHint: "Fehlt von einem Tabak etwas, wird gar nichts abgebucht.", tkNothing: "Nichts abgebucht, es reicht nicht für alle Tabake", tkCanUndo: "Du kannst das danach rückgängig machen.", tkBooked: "Abgebucht am {d}: {g} g", tkUndo: "Rückgängig", tkUndoAsk: "Diese Mengen in Larder zurückbuchen?", tkUndone: "In Larder zurückgebucht",
    daAsk: "Dieser Mix wurde am {d} aus Larder abgebucht ({g} g). Was soll passieren?", daKeepAsk: "„{x}“ ist gespeichert, mit allem, was du dazu eingetragen hast. Was soll passieren?", daClose: "Nur hier schließen", daDelete: "Ganz löschen", mxDelAsk: "„{x}“ mit Sternen, Notiz und Tagebuch löschen? Das lässt sich nicht rückgängig machen.", delAsk: "„{x}“ löschen? Das lässt sich nicht rückgängig machen.", resetAsk: "Deine Änderungen an „{x}“ verwerfen?", daUndo: "Zurückbuchen und verwerfen", daOnly: "Nur verwerfen", daUndoErr: "Der Mix bleibt, weil Larder nicht alles zurückbuchen konnte", pkUseBy: "zu verbrauchen bis", pkFilled: "eingeräumt am",
    tkBtn: "Aus Larder abbuchen", tkHint: "Zieht die Gramm dieses Mixes vom Bestand in Larder ab. Passiert nie automatisch.", tkAsk: "Diese Mengen aus Larder abbuchen?", tkAgain: "Dieser Mix wurde gerade schon abgebucht. Wirklich noch einmal?", tkNoUndo: "Das lässt sich hier nicht rückgängig machen.", tkDone: "Aus Larder abgebucht", tkShort: "fehlten", tkOld: "Zum Abbuchen braucht es Larder 7.15.1 oder neuer.",
    moreBack: "Mehr", moreGroupEval: "Auswertung", moreGroupSetup: "Einrichtung", 
    moreGuests: "Gäste und Abneigungen", wishToday: "Heute ohne", wishAdd: "Aroma ausschließen ...", wishAll: "{x} (alle)", wishDel: "{x} entfernen", wishWho: "Wer ist da?", wishNever: "Nie im Mix", wishEdit: "Ändern", guestNone: "Gäste anlegen",
    neverHint: "Diese Aromen nimmt der Mixer nie, auch nicht beim Mix des Tages. Wählst du einen Tabak selbst aus, darf er trotzdem hinein.", neverAdd: "Aroma nie verwenden ...", guestsTitle: "Gäste", guestsHint: "Lege an, was deine Gäste mögen und was nicht. Im Mixer tippst du an, wer da ist. Die Namen bleiben in deinem Home Assistant.", guestNew: "Gast anlegen", guestName: "Name", guestLikes: "Mag gern", guestDislikes: "Mag nicht", guestAddLike: "Aroma, das gefällt ...", guestAddDislike: "Aroma, das nicht gefällt ...", guestDelQ: "{x} löschen?", guestEmpty: "Noch keine Vorlieben eingetragen", guestErr: "Der Gast konnte nicht gespeichert werden. Der Name darf nicht leer sein und nicht doppelt vorkommen.",
    likesIt: "mag {x}", wLiked: "{x} freut sich über {n}.", wDisliked: "{x} mag das nicht so gern ({n}).", wUnwanted: "Eigentlich nicht gewünscht ({n}).", matchNow: "Gerade gilt", wishNot: "ohne {x}", matchNoneW: "Mit diesen Wünschen passt gerade nichts zusammen. Nimm einen Ausschluss heraus oder wähle weniger Sorten.",
    varTry: "Variante ausprobieren", varOf: "Variante von {x}", varHint: "Ändere die Regler oder tausche einen Tabak. Der ursprüngliche Mix bleibt, wie er ist.", varSave: "Variante speichern", varSame: "Ändere zuerst etwas, sonst ist es derselbe Mix.", varExists: "Diese Variante gibt es schon, oder es sind zu viele.", varName: "{x}, Variante {n}", varNameless: "Variante {n}", varCmp: "Vergleichen", varBack: "Meine Mixe", varOrig: "Original", varNew: "neu", varWin: "Gewinner", varTie: "Gleichstand", varRate: "Bewerte beide, dann siehst du hier den Gewinner.", varLast: "Zuletzt notiert", bk_guests: "Gäste",
    moreKinds: "Tabaksorten", kindsHint: "Alle Sorten, die Mixmaker kennt. Hier legst du neue an, änderst sie und gibst die Liste weiter. Was du zu Hause hast, steht im Regal.", kindNew: "Neue Sorte", kindImp: "Sorten importieren", kindExp: "Sorten exportieren", kindsCount: "{n} Sorten",
    putBtn: "Tabak ins Regal legen", putTitle: "Welchen Tabak hast du gekauft?", putHint: "Suche nach Name, Marke oder Aroma und tippe auf „Ins Regal“.", putGo: "Ins Regal", putThere: "Im Regal", putDone: "{x} liegt jetzt im Regal.", putNone: "Diese Sorte kennt Mixmaker noch nicht.", putMissing: "Nicht dabei?", putNew: "Als neue Sorte anlegen", putClose: "Fertig",
    putLarder: "Dein Bestand kommt aus Larder. Räume den gekauften Tabak dort ein, dann erscheint er hier von selbst. Kennt Mixmaker die Sorte noch nicht, ergänzt du hier nur noch die Aromen.", putOpen: "Larder öffnen",
    shelfImp: "Regal importieren", shelfExp: "Regal exportieren", shelfExpHint: "Nur die Tabake in deinem Regal, mit Gramm, ohne Preise", shelfExpDone: "{n} Tabake aus deinem Regal exportiert. In der Datei steht dein Bestand. Gib sie bitte nur privat weiter.", shelfImpLarder: "Regal importieren geht nur ohne Larder, dein Bestand kommt gerade von dort.",
    siHint: "Nichts verschwindet aus deinem Regal. Übernommen wird nur, was angehakt ist.", siPut: "Kommt ins Regal", siNew: "Unbekannte Sorten", siNewHint: "Diese Sorten kennt Mixmaker noch nicht. Hake an, was angelegt werden und ins Regal soll.", siThere: "{n} davon stehen schon im Regal.", siDone: "Ins Regal gelegt: {a}, davon neu angelegt: {b}.", siNothing: "In der Datei ist nichts, was noch nicht im Regal steht.",
    markAllQ: "Alle {n} angezeigten Sorten ins Regal legen?", markNoneQ: "Alle {n} angezeigten Sorten aus dem Regal nehmen?", dropOut: "{x} aus dem Mix nehmen",
    qrMake: "Als QR-Bild", qrLink: "Link", qrCode: "Nur Mixmaker-Code", qrLinkHint: "Für alle. Die Handykamera öffnet eine Seite mit dem Mix. Der Mix steht nur im Link und wird an keinen Server geschickt.", qrCodeHint: "Für andere mit Mixmaker. Funktioniert ganz ohne Internetseite, zum Einlesen unter Meine Mixe.", qrShare: "Bild teilen", qrSave: "Bild speichern", qrTip: "Klappt das nicht, halte das Bild gedrückt. Deine Notiz ist nicht enthalten.", qrErr: "Das QR-Bild konnte nicht erstellt werden.",
    scanPick: "QR-Code einlesen", scanLive: "Mit Kamera scannen", scanHint: "Halte die Kamera auf den QR-Code.", scanNone: "Auf dem Bild habe ich keinen QR-Code gefunden. Geh näher heran oder nimm ein schärferes Bild.", scanOther: "Das ist kein QR-Code von Mixmaker.", scanCam: "Die Kamera lässt sich hier nicht öffnen. Nimm stattdessen „QR-Code einlesen“ und mach ein Foto.", scanBusy: "Ich lese das Bild ...",
    mxTitle: "Mix benennen", ofTen: "von 10", q_top: "passt super", q_good: "passt gut", q_ok: "geht so", q_bad: "passt kaum", yourMix: "Dein Mix", again: "Neu mischen",
    amountEdit: "Menge und Köpfe ändern", shareOf: "Anteil", whyTitle: "Warum das passt", optsTitle: "Auswahl und Wünsche", pickList: "Tabak aussuchen", startTitle: "Was soll es heute sein?", startHint: "Wähle unten einen Tabak oder lass dir einen Mix vorschlagen.",
    shelfCount: "{n} Tabake im Regal", shelfLow: "{n} fast leer", shelfNone: "Noch kein Tabak im Regal", qk_own: "Im Regal", qk_open: "Offen", qk_low: "Fast leer", qk_lacks: "Angaben fehlen", lacksNone: "Alles vollständig, hier fehlt nichts mehr.", noAroma: "Aromen fehlen", nameNeeded: "Bitte gib einen Namen ein.", packBad: "Datum, Preis oder Gramm je Packung stimmen nicht. Es wurde nichts gespeichert.", headDelAsk: "Profil „{x}“ löschen?", matchFixed: "Fest dabei ist {x}.", shelfFirst: "Dein Regal ist noch leer. Lege zuerst unter „Regal“ ein paar Tabake hinein.", rated1: "1 bewerteter Mix", skipped: "{n} aus der Datei sind dort nicht als vorhanden markiert und bleiben weg.", ringHint: "Füllstand deiner Packungen", ringGuess: "Packungsgröße unbekannt, {n} g angenommen", haveIt: "Habe ich",
    moreView: "Mixer-Ansicht", viewIntro: "So sieht dein Mix im Mixer aus. Die Regler sind in beiden Ansichten gleich.", view_smoke: "Rauch", viewDesc_smoke: "Die Farben der Aromen als Rauch im Hintergrund, die Bewertung groß daneben.", view_bowl: "Kopf", viewDesc_bowl: "Der Tabakkopf von oben, jede Sorte ein Stück davon.", viewErr: "Das konnte nicht gespeichert werden.", mixCount: "{n} gespeichert",
    tabMore: "Mehr", moreProfiles: "Profile", profilesTitle: "Profile",
    profilesIntro: "Köpfe und Pods mit Gramm pro Stück und üblicher Anzahl. Im Mixer wählst du ein Profil und die Gramm werden eingetragen.",
    tasteTitle: "Dein Geschmack", tasteLiked: "Magst du", tasteDisliked: "Magst du weniger",
    tasteHint: "Aus deinen bewerteten Mixen: drei Sterne sind neutral, ein Favorit ohne Sterne zählt wie fünf.",
    tasteFew: "Bewerte ein paar Mixe, dann zeigt sich hier dein Geschmack.", tasteRated: "bewertete Mixe",
    subMissing: "fehlt im Regal", subFind: "Ersatz suchen", subNone: "Kein passender Ersatz im Regal.", subSwap: "Tauschen",
    subFit: "Passung", subSim: "Ähnlichkeit", subOpened: "Mit Ersatz geöffnet. Gib ihm Sterne oder einen Namen, dann ist er gespeichert.",
    headCustom: "Eigene Menge", headCount: "Anzahl", headManage: "Köpfe und Pods", headsTitle: "Köpfe und Pods",
    headsHint: "Gramm pro Stück und wie viele du meist nutzt. Zwei gleiche Pods ergeben zum Beispiel einen Mix in doppelter Menge.",
    headsNone: "Noch kein Profil. Lege zum Beispiel einen Pod mit 12 g an.", headNew: "Neues Profil", headName: "Name",
    headGrams: "Gramm pro Stück", headDefault: "Standard", headDefaultSet: "Standardprofil",
    roundN: "Runde", roundAdd: "Weitere Runde", roundDel: "Runde entfernen", roundsTotal: "Gesamt", roundsWord: "Runden",
    roundGrams: "Gramm", sessionHint: "Die Mengen je Tabak gelten für alle Runden zusammen.",
    emptyShelf: "Dein Regal ist leer. Markiere im Reiter „Regal“, was du zuhause hast.",
    shelfHint: "Hier steht, was du zu Hause hast. Lege oben den ersten Tabak ins Regal.",
    have: "Habe ich", markAll: "Alle angezeigten ins Regal", markNone: "Alle angezeigten aus dem Regal",
    brand: "Marke", name: "Sorte", notes: "Noten", base: "Tabakbasis", save: "Speichern", cancel: "Abbrechen",
    reset: "Zurücksetzen", del: "Löschen", edit: "Bearbeiten", own: "eigener Eintrag", noNotes: "Aromen unbekannt",
    errorLoad: "Daten konnten nicht geladen werden.", notesMissing: "Ohne Noten kann ich nicht bewerten.",
    base_virginia: "Virginia", base_dark: "Dark Blend", base_honey: "Honey Blend", base_other: "Sonstige", base_: "unbekannt",
    fam_citrus: "Zitrus", fam_berry: "Beeren", fam_stone_fruit: "Steinobst", fam_tropical: "Tropisch",
    fam_orchard: "Kernobst", fam_melon: "Melone", fam_grape: "Traube", fam_fresh_cool: "Frische",
    fam_cream: "Cremig", fam_bakery: "Gebäck", fam_nut_choc: "Nuss & Schoko", fam_coffee: "Kaffee",
    fam_floral: "Blumig", fam_herbal: "Kräuter & Tee", fam_spice: "Gewürz", fam_beverage: "Getränke",
    fam_candy: "Süßes",
    r_classic: "Klassiker", r_cooling_lift: "Kühle hebt die Frucht", r_sweet_tart_balance: "süß und spritzig",
    r_creamy_sweet: "cremig und süß", r_warm_spice: "warme Würze", r_floral_accent: "blumiger Akzent",
    r_good_match: "passt gut", r_okay: "geht in Ordnung", r_weak: "eher schwach", r_clash: "beißt sich",
    r_neutral: "Aromen unbekannt", r_same_family: "ähnlicher Geschmack",
    w_duplicate: "Ein Tabak ist doppelt gewählt.", w_clash: "Zwei Sorten beißen sich.",
    w_two_coolants: "Zwei Kühl-Sorten: wird schnell zu viel Menthol.",
    w_one_sided: "Alle Sorten gehen in dieselbe Richtung: wirkt einseitig.",
    w_repeat: "Doppeltes Aroma",
    w_repeat_tail: "kommt in mehreren Sorten vor und übernimmt leicht den Mix.",
    w_too_many_flavours: "Mehr als vier Sorten: der Geschmack verwischt.",
    w_strength_gap: "Die Stärken liegen weit auseinander.",
    w_recent_repeat: "Diese Kombi gab es vor kurzem schon.",
    role_base: "Basis", role_partner: "Partner", role_accent: "Akzent", role_fresh: "Frische",
    w_too_sweet: "Zu süß: es fehlt etwas Spritziges oder Frisches als Gegengewicht.",
    w_too_sharp: "Zu scharf: es fehlt etwas Süßes oder Rundes als Gegengewicht.",
    w_base_mix: "Dark Blend neben hellem Tabak: der dunkle überdeckt leicht den Rest.",
    srcTitle: "Quelle des Regals", srcLarder: "Bestand aus Larder lesen", srcAll: "Alle",
    srcOk: "Larder verbunden", srcOff: "Eigenes Regal", srcMissing: "Du führst dein Regal hier selbst. Mit der Integration Larder liest Mixmaker deinen Bestand von dort.", srcUnavailable: "Larder nicht erreichbar, es gilt das eigene Regal.",
    srcNew: "ohne Noten (aus Larder)", srcNewHint: "Neue Tabake aus Larder haben noch keine Noten. Tippe auf „Bearbeiten“, um welche zu vergeben.",
    srcNoGrams: "In Larder ist keine Grammzahl hinterlegt für", srcNoGramsTail: "– die Mengenprüfung entfällt dort.",
    srcHint: "Mit mehreren Bereichen zählt die Summe. Nichts wird in Larder verändert.",
    srcUnknown: "Menge unbekannt", short: "Zu wenig im Bestand", shortMissing: "es fehlen",
    strength: "Stärke", origin: "Herkunft", str_: "unbekannt", str_light: "leicht", str_medium: "mittel", str_strong: "stark",
    pkStrength: "Stärke", pkOrigin: "Herkunft", pkByStrength: "Stärke", pkByOrigin: "Herkunft",
    usedUp: "Verbraucht", usedUpAskLarder: "Eine Packung von „{n}“ als verbraucht aus Larder austragen?", usedUpAskOwn: "„{n}“ aus deinem Regal nehmen?",
    usedUpDone: "ausgetragen", usedUpErr: "Das hat nicht geklappt", usedUpHint: "Ob der Tabak danach auf die Einkaufsliste kommt, entscheidest du in Larder beim Produkt.",
    impStrength: "Stärke", impOrigin: "Herkunft", impStock: "kommt ins Regal", impStockIgnored: "Bestand aus der Datei ignoriert (Larder liefert den Bestand)",
    impTitle: "Import-Vorschau", impBack: "Abbrechen", impRead: "gelesen",
    impNew: "Neu", impChanged: "Geändert", impSame: "Unverändert (nichts zu tun)", impApply: "Übernehmen",
    impAll: "Alle", impNone: "Keine", impUnknown: "nicht erkannt", impBase: "Tabakart",
    impNoNotes: "ohne erkannte Noten", impMore: "Mehr anzeigen", impDone: "Import fertig",
    impAdded: "neu", impUpdated: "geändert", impBad: "Darin finde ich keine Tabake. Die Datei (CSV, JSON oder XML) braucht mindestens eine Spalte oder ein Feld „name“, dazu am besten „brand“ und „aromas“.",
    impHint: "Bei geänderten Einträgen ersetzen die Noten aus der Datei deine bisherigen (grün ist neu, rot fällt weg). Es wird nie ein Tabak gelöscht. Ohne Haken ändert sich nichts.",
    impNewHint: "Neue Tabake landen nicht im Regal. Dort markierst du, was du hast.",
    impLoading: "Vergleiche …", impEmptyChanged: "Keine Änderungen an vorhandenen Tabaken.",
  },
  en: {
    saveErr: "This was not saved.",
    title: "Mixmaker", menu: "Menu", tabMix: "Mixer", tabShelf: "Shelf", tabMixes: "My mixes",
    mxNote: "Note, e.g. less mint next time", mxSearch: "Search mixes …",
    mxFav: "Favourite", mxOpen: "Open", mxDelete: "Delete", mxOnlyFav: "Favourites only", mxEmpty: "No saved mixes yet. Give a mix stars or a name, or tap “Save” in the mixer.",
    mxHint: "Good ratings make the tobaccos and pairs of a mix a bit more likely, bad ratings a bit less likely. Mix and match and the suggestions take this into account.",
    used0: "not smoked yet", mxKeep: "Save", mxKept: "Saved", mxSmoked: "Smoked today", sugTitle: "Suggested lately", sugHint: "Mix and match made these. Give one stars or a name or tap “Save”, and it moves to your mixes.", sugAll: "Show all ({n})", setTitle: "Settings", setIntro: "This counts for the shelf, the cost and the suggestions.", setMore: "More to set up", edNew: "New kind", edEdit: "Edit kind", edLocked: "Brand and name come from the list of kinds and cannot be changed here.", edFind: "Find a flavour …", edNone: "No flavour found.", edChosen: "Chosen", edNoChosen: "No flavour chosen yet.", edDrop: "Drop your changes to this kind?", priceOdd: "{p} for {g} g is {x} per gram. That is unusual. Is it right?", mxUsed: "times smoked", tob1: "1 tobacco on the shelf", res1: "1 result", unk1: "1 unknown tobacco will be added as an own tobacco without flavours (not on your shelf).", there1: "1 of them is on the shelf already.", used1: "smoked once", mxDiscard: "Discard mix", mxDiscardHint: "Deletes the saved mix. Only the base tobacco stays in the selection.", pkByRating: "Rating",
    pickFirst: "Pick a tobacco to see what goes with it.",
    search: "Search …", selected: "Selection", clear: "Clear",
    srcPlaces: "Where is it", srcUpTo: "up to", srcPlaceHint: "For a compartment this Larder version only gives the amount of the whole area, so \"up to\" means an upper limit.",
    pkSearch: "Name, brand or flavour …", pkBack: "← All brands", 
    pkOnShelf: "on shelf", pkFilters: "Filters", pkReset: "Reset", 
    pkCat: "Category", pkBase: "Leaf", pkNote: "Flavour", pkSort: "Sort", pkAny: "All", pkByName: "Name", pkByBrand: "Brand",
    pkMore: "Show more", pkMoreBrands: "Show all brands", pkFewerBrands: "Fewer brands", pkNone: "Nothing found.", pkResults: "results",
    tplLabel: "Recipe template", tplNone: "No template", tplAuto: "Let the mixer choose", tplUsed: "Template", tplOptional: "optional",
    tplDir: "Direction", dir_sweet: "sweet", dir_tart: "tart", dir_fresh: "fresh", dir_rich: "creamy and round",
    tpl_sour: "Sour", tpl_dessert: "Dessert", tpl_long_drink: "Long drink", tpl_berry_bowl: "Berry bowl",
    tplDesc_sour: "Sweet fruit as the base, citrus as the counterpart, a touch of cooling at the end.",
    tplDesc_dessert: "Creamy or bakery base, fruit with it, and if it fits a spice as the accent.",
    tplDesc_long_drink: "Tropical base, citrus and some cooling: long and refreshing.",
    tplDesc_berry_bowl: "Berries as the base with berries, stone fruit or grape, optionally a squeeze of citrus.",
    matchBtn: "Mix and match", matchSize: "Flavours", matchNone: "I found nothing that fits.",
    fitsNow: "Goes well with it", nothingFits: "Nothing left on your shelf fits.",
    onlyShelf: "My shelf only", add: "Add", remove: "Remove",
    score: "Match", mix: "Your mix", grams: "Total grams",
    share: "Share %", resetShares: "Reset shares", g: "g",
    lastsN: "lasts about {n} more days", lasts1: "lasts about one more day", lastsLong: "lasts more than a year", minG: "Minimum stock {n} g", minP: "Minimum stock {n} packs", minHint: "The minimum stock comes from Larder. Without one the limit above counts.",
    costBowl: "per bowl", costMissing: "Cost unknown, the price per pack is missing for", costGuess: "Pack size unknown, {n} g assumed for", sizeRest: "Larder reports {r} g as a full pack. That is probably only what is left, Mixmaker uses {n} g.", priceNone: "No price entered", pricePack: "per pack", noPrice: "price missing", noSize: "size missing", realGuess: "Without a known pack size the cost uses {n} g per pack.",
    prStores: "Prices per shop", prBest: "cheapest", prHistory: "Price history",
    buyLow: "Running low", buyLowHint: "Below the minimum stock or below your limit for almost empty.",
    realTitle: "Really smoked", realHint: "From what was taken out in Larder, up to two years back. Thrown away tobacco does not count. Costs use the price of that day, else the one of today.", realNone: "Nothing was taken out in Larder in this time.",
    realMonths: "Per month", realTob: "Most smoked", realMixes: "Most smoked mixes", realMixHint: "Counts mixes you deducted in Larder with Mixmaker.", realThrown: "{g} g thrown away.", realNoG: "{n} bookings without a known weight are missing here.", realPartly: "Amounts with “from” lack the price for a part.", costFrom: "from",
    expHint: "All tobaccos as a file for the import of another Mixmaker, without stock, prices and mixes", expDone: "{n} tobaccos exported. The file holds the tobaccos only, not your stock. Please pass it on privately only.", expErr: "The export did not work",
    useUp: "Use up", useUpHint: "Prefers tobacco that has been open for long, expires soon or is only enough for one more bowl. It still has to fit.", useUpTitle: "Should go soon",
    uu_expired: "expired {n} days ago", uu_expires: "expires in {n} days", uu_today: "expires today", uu_open: "open for {n} days", uu_last: "only {n} g left",
    bowlsN: "enough for {n} bowls", bowls1: "enough for one bowl", bowls0: "not enough for a bowl", bowlsHint: "With {g} g per bowl, as in the default profile under heads and pods.",
    slAdd: "To the shopping list", slAsk: "Put “{n}” on the shopping list?", slDone: "“{n}” is now on the list {l}.", slAlready: "“{n}” was on the list {l} already.", slErr: "That did not work", slPick: "Shopping list", slPickNone: "Choose a list …", slPickHint: "Larder 7.17 and newer chooses the list itself. Here you take a to-do list of Home Assistant.", slNoList: "Please choose a shopping list first.", slNoTodo: "There is no to-do list in Home Assistant yet for the shopping list.",
    moreBag: "Travel bag", bagIntro: "Enter how many bowls of which mix you want to smoke. Mixmaker works out what to pack. Nothing is deducted.", bagBowlG: "Grams per bowl", bagBowls: "Bowls", bagNone: "No saved mixes yet.", bagPack: "Take along", bagTotal: "Bowls {n} · {g} g in total", bagShort: "{g} g missing", bagUnknown: "stock unknown", bagOk: "enough there", bagEmpty: "Nothing entered yet.", bagClear: "Clear", bagCopy: "Copy list",
    tkDiary: "Diary entry as well", tkDiaryHint: "Adds a diary entry with amount and cost when deducting. The mix is saved for it.", tkDiaryDone: "Noted in the diary", dBooked: "Deducted", dUndone: "taken back", dUndonePart: "partly taken back", dFill: "What you enter now is added to the last deduction.",
    moreShopping: "What to buy", moreTemplates: "Recipe templates", moreBackup: "Backup and restore",
    buyIntro: "What adds the most to your shelf. It looks at the flavours, not at prices or availability.",
    buyMissing: "Missing for your favourite mixes", buyMissingNone: "Everything for your well rated mixes is there.",
    buyMissingHint: "Exactly this one tobacco is missing (mixes with 4 stars and more or a heart).", buyMixes: "mixes", buyMix: "mix",
    buyUseful: "Goes well with your shelf", buyUsefulHint: "Tobaccos from the list that go very well with many of yours and bring something new.",
    buyPairs: "goes very well with {n} of {m} tobaccos", buyWith: "e.g. with", buyNew: "new on the shelf", buyFew: "This needs at least three tobaccos with flavours on your shelf.",
    tplIntro: "A template says which flavours take which role in the mix. Own templates can be picked in the mixer next to the built-in ones.",
    tplOwn: "Own templates", tplOwnNone: "No own template yet. Add a new one, copy a built-in one or use a mix from the mixer as a template.",
    tplBuiltin: "Built-in templates", tplNew: "New template", tplCopy: "Copy", tplName: "Name", tplRole: "Role", tplFams: "Flavours (one of them is enough)", tplAddSlot: "Add role",
    tplBad: "Please enter a name and pick at least one flavour for every role.", tplTaken: "This name is already used.", tplErr: "That did not work",
    tplCool: "Cooling flavours like mint or ice", tplFromMix: "As template", tplNoDraft: "This mix cannot be used as a template because flavours are missing.", tplDelAsk: "Delete the template “{n}”?",
    bkIntro: "One file with everything you entered. Larder's stock is not part of it, Larder backs that up itself.",
    bkSaveTitle: "Back up", bkSave: "Download backup", bkRestoreTitle: "Restore", bkPick: "Choose file",
    bkRestoreHint: "First you see what is in the file. Nothing is replaced before you confirm.",
    bkBad: "This is not a Mixmaker backup or the file is damaged.", bkNewer: "The backup comes from a newer version. Please update Mixmaker first.", bkBig: "The file is too big.",
    bkFrom: "Backup of", bkNow: "Now", bkFile: "File", bkGo: "Replace everything", bkWarn: "Your current data is completely replaced by the file, not merged. Download a fresh backup first if you may want to go back.",
    bkAsk: "Really replace all current data by the backup?", bkDone: "Backup restored.", bkErr: "Restoring did not work",
    bk_shelf: "Tobaccos on the own shelf", bk_custom: "Own tobaccos", bk_overrides: "Changed tobaccos", bk_mixes: "Saved mixes", bk_diary: "Diary entries", bk_templates: "Own templates", bk_heads: "Heads and pods", bk_extras: "Prices and opening dates", bk_events: "History entries",
    moreStats: "Statistics", statsTitle: "Statistics", rng30d: "30 days", rngYear: "Year", rngAll: "All time",
    stTotals: "{m} mixes, smoked {c}×. On your shelf: {s} tobaccos, {u} of them not smoked yet.", stEmpty: "Nothing to count yet. There is more here as soon as you make mixes.",
    stMost: "Smoked most often", stUnused: "On the shelf but not smoked yet", stBest: "Best mixes", stBrands: "Favourite brands", stUsedUp: "Used up lately", stAdded: "Added lately",
    histTitle: "History", histNone: "No entries yet.", hist_added: "Put on the shelf", hist_removed: "Taken off the shelf", hist_used_up: "Used up", hist_stock_in: "Appeared in the Larder stock", hist_stock_out: "Gone from the Larder stock",
    shShare: "Share", shTitle: "Share mix", shCopyText: "Copy text", shCopyCode: "Copy code", shDownload: "As file", shCopied: "Copied.", shClose: "Close", shHint: "Text and code hold the name, the note, tobaccos, shares and grams, nothing about your stock.",
    shImportTitle: "Read a mix", shImportHint: "Paste a shared text or code, or pick a file.", shRead: "Read", shFile: "Pick a file", shSave: "Save mix", shSaveAdd: "Save and add unknown tobaccos",
    shUnknown: "{n} unknown tobaccos will be added as own tobaccos without notes (not on your shelf).", shKnown: "known", shNew: "new", shBad: "That is not a valid Mixmaker code.", shDone: "Mix saved.", shErr: "Error",
    tobMixes: "My mixes with this tobacco", mixFilter: "Filter by tobacco", mixFilterPick: "Pick a tobacco …", mixFilterClear: "Clear filter",
    diaryTitle: "Diary", dResult: "Result", dAdd: "Add entry", dEmpty: "No entries yet.", dDel: "Delete entry",
    extraTitle: "Pack", exOpened: "Opened on", exPrice: "Price per pack", exPack: "Grams per pack", exPerG: "per gram", exOpenDays: "open for {n} days", exDry: "{n} has been open for {d} days and may be getting dry.", costLine: "Cost about", costHint: "from price and pack size of the tobaccos",
    dev_hmd: "HMD", dev_chimney: "Chimney", dev_foil: "Aluminium foil", dev_ehmd: "E-HMD", head_phunnel: "Phunnel", head_vortex: "Vortex", head_multi: "Multi-hole", head_xkah: "Xkah", head_other: "Other",
    dSetup: "Setup", dDevice: "Heat setup", dHead: "Bowl", dHeadDesc: "Bowl description (e.g. Xkah pro)", dStart: "Heat-up", dSmoke: "Smoking", dCoalsF: "Coals (e.g. 2x 27, 1x 26)", dLayout: "Layout (e.g. Mickey Mouse)", dMinF: "Minutes", dDeg: "°C", dStepAdd: "Add step", dStepDel: "Remove step",
    opBtn: "Opened", opToday: "opened today", opHint: "Opened today: notes the date (in Larder, else here).", opAskLarder: "Mark one pack of “{n}” as opened today in Larder?", opAskOwn: "Note “{n}” as opened today?", opDone: "noted as opened", opAlready: "A pack is already open, nothing changed.", opOwn: "Date noted here in Mixmaker.",
    hist_opened: "Opened", hist_taken: "Taken out in Larder", hist_undone: "Taking out undone", hist_put_away: "Put away in Larder", low: "almost empty", lowSet: "Almost empty below", packSet: "Usual pack size", packHint: "Used for the rings on the shelf and the cost when the size of a pack is not known. You can enter the exact size at the tobacco.", leftG: "{g} g left", fillL: "Fill level",
    pkTitle: "Packs in Larder", pkTare: "empty", pkNet: "content", pkGross: "total", pkOpen: "open since {d}", pkOpenNo: "open", pkBest: "best before", fromLarder: "from Larder", src_receipt: "receipt", src_own: "own price", src_openprices: "Open Prices",
    tkStrict: "Only if there is enough", tkStrictHint: "If any tobacco is short, nothing is deducted at all.", tkNothing: "Nothing deducted, there is not enough of every tobacco", tkCanUndo: "You can undo this afterwards.", tkBooked: "Deducted on {d}: {g} g", tkUndo: "Undo", tkUndoAsk: "Put these amounts back in Larder?", tkUndone: "Put back in Larder",
    daAsk: "This mix was deducted in Larder on {d} ({g} g). What should happen?", daKeepAsk: "“{x}” is saved, with everything you entered for it. What should happen?", daClose: "Only close it here", daDelete: "Delete it for good", mxDelAsk: "Delete “{x}” with its stars, note and diary? This cannot be undone.", delAsk: "Delete “{x}”? This cannot be undone.", resetAsk: "Drop your changes to “{x}”?", daUndo: "Put back and discard", daOnly: "Only discard", daUndoErr: "The mix stays because Larder could not put everything back", pkUseBy: "use by", pkFilled: "put away on",
    tkBtn: "Deduct in Larder", tkHint: "Deducts the grams of this mix from the stock in Larder. Never happens on its own.", tkAsk: "Deduct these amounts in Larder?", tkAgain: "This mix was deducted just now. Really deduct it again?", tkNoUndo: "This cannot be undone here.", tkDone: "Deducted in Larder", tkShort: "missing", tkOld: "Deducting needs Larder 7.15.1 or newer.",
    moreBack: "More", moreGroupEval: "Evaluation", moreGroupSetup: "Setup", 
    moreGuests: "Guests and dislikes", wishToday: "Not today", wishAdd: "Leave out a flavour ...", wishAll: "{x} (all)", wishDel: "Remove {x}", wishWho: "Who is there?", wishNever: "Never in a mix", wishEdit: "Change", guestNone: "Add guests",
    neverHint: "The mixer never takes these flavours, not for the mix of the day either. A tobacco you choose yourself may still go in.", neverAdd: "Never use a flavour ...", guestsTitle: "Guests", guestsHint: "Note what your guests like and what they do not. In the mixer you tap who is there. The names stay in your Home Assistant.", guestNew: "Add a guest", guestName: "Name", guestLikes: "Likes", guestDislikes: "Dislikes", guestAddLike: "A flavour they like ...", guestAddDislike: "A flavour they dislike ...", guestDelQ: "Delete {x}?", guestEmpty: "No preferences yet", guestErr: "The guest could not be saved. The name must not be empty or used twice.",
    likesIt: "{x} likes it", wLiked: "{x} will enjoy {n}.", wDisliked: "{x} does not like this much ({n}).", wUnwanted: "Actually not wanted ({n}).", matchNow: "What counts now", wishNot: "no {x}", matchNoneW: "Nothing goes together with these wishes right now. Allow a flavour again or choose fewer tobaccos.",
    varTry: "Try a variation", varOf: "Variation of {x}", varHint: "Move the sliders or swap a tobacco. The original mix stays as it is.", varSave: "Save variation", varSame: "Change something first, otherwise it is the same mix.", varExists: "This variation exists already, or there are too many.", varName: "{x}, variation {n}", varNameless: "Variation {n}", varCmp: "Compare", varBack: "My mixes", varOrig: "Original", varNew: "new", varWin: "Winner", varTie: "It is a tie", varRate: "Rate both and you see the winner here.", varLast: "Last note", bk_guests: "Guests",
    moreKinds: "Tobacco kinds", kindsHint: "Every tobacco Mixmaker knows. Add new ones here, change them and pass the list on. What you have at home is on the shelf.", kindNew: "New tobacco kind", kindImp: "Import kinds", kindExp: "Export kinds", kindsCount: "{n} kinds",
    putBtn: "Put tobacco on the shelf", putTitle: "Which tobacco did you buy?", putHint: "Search for a name, brand or flavour and tap \"On the shelf\".", putGo: "On the shelf", putThere: "On the shelf already", putDone: "{x} is on the shelf now.", putNone: "Mixmaker does not know this tobacco yet.", putMissing: "Not in the list?", putNew: "Create as a new kind", putClose: "Done",
    putLarder: "Your stock comes from Larder. Put the tobacco you bought away there, and it appears here by itself. If Mixmaker does not know it yet, you only add the flavours here.", putOpen: "Open Larder",
    shelfImp: "Import shelf", shelfExp: "Export shelf", shelfExpHint: "Only the tobaccos on your shelf, with grams, without prices", shelfExpDone: "{n} tobaccos from your shelf exported. The file holds your stock. Please pass it on privately only.", shelfImpLarder: "Importing a shelf works without Larder only, your stock comes from there right now.",
    siHint: "Nothing leaves your shelf. Only what is ticked is taken over.", siPut: "Goes on the shelf", siNew: "Unknown tobaccos", siNewHint: "Mixmaker does not know these yet. Tick what should be created and put on the shelf.", siThere: "{n} of them are on the shelf already.", siDone: "Put on the shelf: {a}, new kinds among them: {b}.", siNothing: "The file holds nothing that is not on the shelf already.",
    markAllQ: "Put all {n} listed tobaccos on the shelf?", markNoneQ: "Take all {n} listed tobaccos off the shelf?", dropOut: "Take {x} out of the mix",
    qrMake: "As QR picture", qrLink: "Link", qrCode: "Mixmaker code only", qrLinkHint: "For everyone. The phone camera opens a page with the mix. The mix is only in the link and is not sent to any server.", qrCodeHint: "For others with Mixmaker. Works without any web page, to be read under My mixes.", qrShare: "Share picture", qrSave: "Save picture", qrTip: "If that does not work, press and hold the picture. Your note is not included.", qrErr: "The QR picture could not be made.",
    scanPick: "Read QR code", scanLive: "Scan with camera", scanHint: "Point the camera at the QR code.", scanNone: "I found no QR code in this picture. Go closer or take a sharper picture.", scanOther: "This is not a QR code of Mixmaker.", scanCam: "The camera cannot be opened here. Use \"Read QR code\" instead and take a photo.", scanBusy: "Reading the picture ...",
    mxTitle: "Name this mix", ofTen: "out of 10", q_top: "great match", q_good: "good match", q_ok: "so-so", q_bad: "hardly fits", yourMix: "Your mix", again: "Mix again",
    amountEdit: "Change amount and bowls", shareOf: "Share", whyTitle: "Why it fits", optsTitle: "Selection and wishes", pickList: "Choose a tobacco", startTitle: "What will it be today?", startHint: "Pick a tobacco below or let the mixer suggest something.",
    shelfCount: "{n} tobaccos on the shelf", shelfLow: "{n} almost empty", shelfNone: "No tobacco on the shelf yet", qk_own: "On the shelf", qk_open: "Open", qk_low: "Almost empty", qk_lacks: "Data missing", lacksNone: "Everything is complete, nothing is missing.", noAroma: "flavours missing", nameNeeded: "Please enter a name.", packBad: "Date, price or grams per pack are not right. Nothing was saved.", headDelAsk: "Delete the profile “{x}”?", matchFixed: "{x} is held fixed.", shelfFirst: "Your shelf is still empty. Put some tobaccos on it first, under “Shelf”.", rated1: "1 rated mix", skipped: "{n} in the file are marked as not in stock and are left out.", ringHint: "Fill level of your packs", ringGuess: "Pack size unknown, {n} g assumed", haveIt: "I have it",
    moreView: "Mixer view", viewIntro: "How your mix looks in the mixer. The sliders are the same in both views.", view_smoke: "Smoke", viewDesc_smoke: "The colours of the flavours as smoke in the background, with the big score next to it.", view_bowl: "Bowl", viewDesc_bowl: "The bowl from above, one piece for every tobacco.", viewErr: "That could not be saved.", mixCount: "{n} saved",
    tabMore: "More", moreProfiles: "Profiles", profilesTitle: "Profiles",
    profilesIntro: "Heads and pods with grams per piece and the usual count. In the mixer you pick a profile and the grams are filled in.",
    tasteTitle: "Your taste", tasteLiked: "You like", tasteDisliked: "You like less",
    tasteHint: "From your rated mixes: three stars are neutral, a favourite without stars counts as five.",
    tasteFew: "Rate a few mixes and your taste shows up here.", tasteRated: "rated mixes",
    subMissing: "not on your shelf", subFind: "Find a stand-in", subNone: "No fitting stand-in on your shelf.", subSwap: "Swap",
    subFit: "Fit", subSim: "Similarity", subOpened: "Opened with the stand-in. Give it stars or a name and it is saved.",
    headCustom: "Own amount", headCount: "Count", headManage: "Heads and pods", headsTitle: "Heads and pods",
    headsHint: "Grams per piece and how many you usually use. Two identical pods give a mix of double the amount, for example.",
    headsNone: "No profile yet. Add a pod with 12 g, for example.", headNew: "New profile", headName: "Name",
    headGrams: "Grams per piece", headDefault: "Default", headDefaultSet: "Default profile",
    roundN: "Round", roundAdd: "Another round", roundDel: "Remove round", roundsTotal: "Total", roundsWord: "rounds",
    roundGrams: "Grams", sessionHint: "The amounts per tobacco cover all rounds together.",
    emptyShelf: "Your shelf is empty. Tick what you own in the Shelf tab.",
    shelfHint: "This is what you have at home. Put the first tobacco on the shelf with the button above.",
    have: "Own it", markAll: "Put all listed on the shelf", markNone: "Take all listed off the shelf",
    brand: "Brand", name: "Flavour", notes: "Notes", base: "Leaf base", save: "Save", cancel: "Cancel",
    reset: "Reset", del: "Delete", edit: "Edit", own: "own entry", noNotes: "flavours unknown",
    errorLoad: "Could not load data.", notesMissing: "Without notes I cannot rate it.",
    base_virginia: "Virginia", base_dark: "Dark blend", base_honey: "Honey blend", base_other: "Other", base_: "unknown",
    fam_citrus: "Citrus", fam_berry: "Berries", fam_stone_fruit: "Stone fruit", fam_tropical: "Tropical",
    fam_orchard: "Orchard", fam_melon: "Melon", fam_grape: "Grape", fam_fresh_cool: "Fresh",
    fam_cream: "Creamy", fam_bakery: "Bakery", fam_nut_choc: "Nuts & chocolate", fam_coffee: "Coffee",
    fam_floral: "Floral", fam_herbal: "Herbs & tea", fam_spice: "Spice", fam_beverage: "Drinks",
    fam_candy: "Candy",
    r_classic: "classic", r_cooling_lift: "cooling lifts the fruit", r_sweet_tart_balance: "sweet and tart",
    r_creamy_sweet: "creamy and sweet", r_warm_spice: "warm spice", r_floral_accent: "floral accent",
    r_good_match: "good match", r_okay: "okay", r_weak: "rather weak", r_clash: "clashes",
    r_neutral: "notes unknown", r_same_family: "similar taste",
    w_duplicate: "A tobacco is chosen twice.", w_clash: "Two flavours clash.",
    w_two_coolants: "Two cooling flavours: too much menthol quickly.",
    w_one_sided: "All flavours go the same way: feels one-sided.",
    w_repeat: "Repeated flavour",
    w_repeat_tail: "is in several tobaccos and easily takes over the mix.",
    w_too_many_flavours: "More than four flavours: the taste blurs.",
    w_strength_gap: "The strengths are far apart.",
    w_recent_repeat: "This combination came up recently.",
    role_base: "Base", role_partner: "Partner", role_accent: "Accent", role_fresh: "Fresh",
    w_too_sweet: "Too sweet: it lacks something tart or fresh to balance it.",
    w_too_sharp: "Too sharp: it lacks something sweet or round to balance it.",
    w_base_mix: "Dark blend next to a light leaf: the dark one easily covers the rest.",
    srcTitle: "Shelf source", srcLarder: "Read stock from Larder", srcAll: "All",
    srcOk: "Larder connected", srcOff: "Own shelf", srcMissing: "You keep your shelf here yourself. With the integration Larder, Mixmaker reads your stock from there.", srcUnavailable: "Larder is not reachable, your own shelf is used.",
    srcNew: "no notes yet (from Larder)", srcNewHint: "New tobaccos from Larder have no notes yet. Tap Edit to add some.",
    srcNoGrams: "Larder has no grams for", srcNoGramsTail: "– the stock check is skipped for it.",
    srcHint: "With several areas the amounts are added up. Nothing is changed in Larder.",
    srcUnknown: "amount unknown", short: "Not enough in stock", shortMissing: "missing",
    strength: "Strength", origin: "Origin", str_: "unknown", str_light: "light", str_medium: "medium", str_strong: "strong",
    pkStrength: "Strength", pkOrigin: "Origin", pkByStrength: "Strength", pkByOrigin: "Origin",
    usedUp: "Used up", usedUpAskLarder: "Take one pack of “{n}” out of Larder as used up?", usedUpAskOwn: "Take “{n}” off your shelf?",
    usedUpDone: "taken out", usedUpErr: "That did not work", usedUpHint: "Whether the tobacco goes on the shopping list afterwards is set in Larder, per product.",
    impStrength: "Strength", impOrigin: "Origin", impStock: "goes on the shelf", impStockIgnored: "stock from the file ignored (Larder provides the stock)",
    impTitle: "Import preview", impBack: "Cancel", impRead: "read",
    impNew: "New", impChanged: "Changed", impSame: "Unchanged (nothing to do)", impApply: "Apply",
    impAll: "All", impNone: "None", impUnknown: "not recognised", impBase: "Leaf",
    impNoNotes: "no recognised notes", impMore: "Show more", impDone: "Import done",
    impAdded: "new", impUpdated: "changed", impBad: "I find no tobaccos in it. The file (CSV, JSON or XML) needs at least a column or field “name”, and best “brand” and “aromas” as well.",
    impHint: "For changed entries the notes from the file replace your current ones (green is new, red drops out). No tobacco is ever deleted. Nothing changes without a tick.",
    impNewHint: "New tobaccos are not put on your shelf. Mark what you own there.",
    impLoading: "Comparing …", impEmptyChanged: "No changes to existing tobaccos.",
  },
};

// colour of a flavour family (hue); the chips mix it into the theme colours, so light and dark themes work
const FAMILY_HUE = {
  citrus: 48, berry: 345, stone_fruit: 22, tropical: 34, orchard: 100, melon: 150, grape: 275, fresh_cool: 190,
  cream: 42, bakery: 30, nut_choc: 20, coffee: 24, floral: 315, herbal: 130, spice: 8, beverage: 210, candy: 295,
};

// one colour per flavour: a tobacco takes the colour of its first flavour that is not just cooling
const FAMILY_COLOR = {
  citrus: "#F3D32B", berry: "#CB3A80", stone_fruit: "#F68B6C", tropical: "#F7A325", orchard: "#84BF45", melon: "#8FCB6B", grape: "#7450D0", fresh_cool: "#35C4A3",
  cream: "#E5C68B", bakery: "#D9A05B", nut_choc: "#8A5A3C", coffee: "#6B4430", floral: "#E58AC4", herbal: "#6FA05A", spice: "#C4562E", beverage: "#4E9BD8", candy: "#F06FB5",
};
const NOTE_COLOR = {
  lime: "#A9D336", orange: "#F58A1F", mandarin: "#F79A2E", blood_orange: "#E4532D", grapefruit: "#F2705E", strawberry: "#E8384F", raspberry: "#D92F6A", blueberry: "#4C62C9",
  blackberry: "#6A3B86", cranberry: "#C42A45", currant: "#8E2450", acai: "#5A3A8C", pomegranate: "#C22F4E", gooseberry: "#B4C95A", cherry: "#B81E3E", plum: "#7D3F78", fig: "#7A4068",
  pineapple: "#F5C52E", passion_fruit: "#9B4FA8", banana: "#F0D65A", coconut: "#D9CDB8", lychee: "#F3A3B5", kiwi: "#8BB82F", dragon_fruit: "#E2479B", cactus: "#5FB46A",
  pear: "#B9C94A", watermelon: "#F0566B", cucumber: "#6DBB7A", white_grape: "#B4CF5E", ice: "#6FC8E8", cooling: "#6FC8E8", menthol: "#5BC6D6", caramel: "#D08A3A", honey: "#E9AE2E",
  hazelnut: "#A66E42", almond: "#C79A6B", pistachio: "#A3BC62", chocolate: "#6E4026", rose: "#E9799F", lavender: "#A58ADB", violet: "#8B62D6", cinnamon: "#B5622D", cola: "#94533A",
  energy: "#C6D92E", lemonade: "#F2DC5A", ice_tea: "#D98B3A", rum: "#A8642A", wine: "#8C2344", liquorice: "#4A3A4E",
};
const NO_COLOR = "#9A8FA8";

function mixHex(a, b, part) {
  const n = (h, i) => parseInt(h.slice(1 + 2 * i, 3 + 2 * i), 16);
  return `#${[0, 1, 2].map((i) => Math.round(n(a, i) * (1 - part) + n(b, i) * part).toString(16).padStart(2, "0")).join("")}`;
}
function luminance(hex) {
  const c = [0, 1, 2].map((i) => { const v = parseInt(hex.slice(1 + 2 * i, 3 + 2 * i), 16) / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}

// the bowl from above: one piece per tobacco, as big as its share; `labels` are written on pieces that are big enough
function bowlSvg(colors, shares, labels = null, size = 236) {
  const c = size / 2, r1 = c - 6, r0 = labels ? c * 0.45 : c * 0.4;
  const at = (rad, deg) => [c + rad * Math.cos((deg * Math.PI) / 180), c + rad * Math.sin((deg * Math.PI) / 180)].map((x) => x.toFixed(1)).join(" ");
  const parts = shares.map((x, i) => [Math.max(0, x), i]).filter(([x]) => x > 0), sum = parts.reduce((a, [x]) => a + x, 0) || 1;
  const w = labels ? 6 : 2;
  let a = -90, out = "", text = "";
  for (const [x, i] of parts) {
    const deg = (x / sum) * 360, gap = parts.length > 1 ? Math.min(labels ? 3.4 : 5, deg / 3) : 0, s = a + gap / 2, e = a + deg - gap / 2;
    a += deg;
    if (parts.length === 1) { out += `<circle cx="${c}" cy="${c}" r="${(r0 + r1) / 2}" fill="none" stroke="${colors[i]}" stroke-width="${r1 - r0 + w}"/>`; }
    else {
      const big = e - s > 180 ? 1 : 0, inner = Math.min((e - s) / 3, (gap * (r1 / r0 - 1)) / 2);
      out += `<path fill="${colors[i]}" stroke="${colors[i]}" stroke-width="${w}" stroke-linejoin="round" d="M${at(r1, s)}A${r1} ${r1} 0 ${big} 1 ${at(r1, e)}L${at(r0, e - inner)}A${r0} ${r0} 0 ${big} 0 ${at(r0, s + inner)}Z"/>`;
    }
    if (labels && deg >= 32) {
      const [tx, ty] = at((r0 + r1) / 2, (s + e) / 2).split(" "), most = deg < 60 ? 9 : 11, short = labels[i].length > most ? `${labels[i].slice(0, most - 1)}…` : labels[i];
      text += `<text x="${tx}" y="${ty}" text-anchor="middle" dominant-baseline="central" fill="${luminance(colors[i]) > 0.24 ? "#21132F" : "#ffffff"}">${esc(short)}</text>`;
    }
  }
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true">${out}${text}</svg>`;
}

// ---- QR codes: made and read on this device, the two libraries are only loaded when they are needed ----
const MIX_CODE = /mxm1\.[A-Za-z0-9_-]{8,3000}/;
const qrLibs = {};
const qrMaker = (base) => (qrLibs.make ||= import(`${base}/qr/qrcode.js`).then((m) => m.default).catch((err) => { delete qrLibs.make; throw err; }));
const qrReader = (base) => (qrLibs.read ||= import(`${base}/qr/jsQR.js`).then(() => globalThis.jsQR).catch((err) => { delete qrLibs.read; throw err; }));

// how much of the code may be covered or dirty: more where the logo is in the middle, less for a very long text
const qrLevel = (text, logo) => (text.length > 700 ? "L" : logo && text.length <= 300 ? "Q" : "M");
// the logo covers this many modules (odd, so it sits exactly in the middle), about 4 % of the code
const qrLogo = (n) => { const k = Math.round(n * 0.21); return k % 2 ? k : k + 1; };

// the logo of Mixmaker: three colours that mix
function drawLogo(ctx, x, y, size) {
  const u = size / 256, circles = [["#B565C9", 102, 107], ["#3498DB", 154, 107], ["#3FB970", 128, 158]];
  ctx.save();
  ctx.fillStyle = "#1F2937";
  ctx.beginPath();
  ctx.moveTo(x + 56 * u, y);
  for (const [ax, ay, bx, by] of [[256, 0, 256, 256], [256, 256, 0, 256], [0, 256, 0, 0], [0, 0, 256, 0]]) ctx.arcTo(x + ax * u, y + ay * u, x + bx * u, y + by * u, 56 * u);
  ctx.closePath();
  ctx.fill();
  ctx.globalAlpha = 0.78;
  for (const [color, cx, cy] of circles) { ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x + cx * u, y + cy * u, 60 * u, 0, 2 * Math.PI); ctx.fill(); }
  ctx.restore();
}

// a picture to pass on: black on white in light and dark, the logo in the middle and the lines of `title` below the code
function qrPicture(make, text, title, logo = true) {
  const code = make(0, qrLevel(text, logo));
  code.addData(text, "Byte");
  code.make();
  const n = code.getModuleCount(), px = Math.max(5, Math.floor(1000 / (n + 8))), size = px * (n + 8);
  const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d");
  const big = title.length === 1, font = big ? `600 ${Math.round(size / 16)}px Outfit, sans-serif` : `500 ${Math.round(size / 24)}px Outfit, sans-serif`;
  const step = Math.round(size / (big ? 13 : 18)), room = size * 0.88, lines = [];
  ctx.font = font;
  const fits = (x) => ctx.measureText(x).width <= room;
  for (const part of title) {
    let line = "";
    for (let word of part.split(/\s+/)) {
      if (line && !fits(`${line} ${word}`)) { lines.push(line); line = ""; }
      while (!fits(word)) { let k = word.length - 1; while (k > 1 && !fits(word.slice(0, k))) k--; lines.push(word.slice(0, k)); word = word.slice(k); }
      line = line ? `${line} ${word}` : word;
    }
    if (line) lines.push(line);
  }
  canvas.width = size;
  canvas.height = size + lines.length * step + Math.round(step * 0.7);
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#000000";
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (code.isDark(y, x)) ctx.fillRect((x + 4) * px, (y + 4) * px, px, px);
  if (logo) {
    const k = qrLogo(n), at = (4 + (n - k) / 2) * px;
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(at, at, k * px, k * px);
    drawLogo(ctx, at + px * 0.6, at + px * 0.6, (k - 1.2) * px);
    ctx.fillStyle = "#000000";
  }
  ctx.font = font;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  lines.forEach((x, i) => ctx.fillText(x, size / 2, size + (i + 0.35) * step));
  return canvas;
}

// the text of the QR code in a picture (image, video or canvas), "" when there is none
function qrText(read, source, width, height, sizes) {
  const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d", { willReadFrequently: true });
  for (const max of sizes) {
    const f = Math.min(1, max / Math.max(width, height)), w = Math.max(1, Math.round(width * f)), h = Math.max(1, Math.round(height * f));
    canvas.width = w; canvas.height = h;
    ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, w, h);
    ctx.drawImage(source, 0, 0, w, h);
    const found = read(ctx.getImageData(0, 0, w, h).data, w, h);
    if (found?.data) return found.data;
    if (f === 1) break;
  }
  return "";
}

// a value inside a quoted attribute selector
const attrEsc = (v) => String(v).replace(/["\\]/g, "\\$&");

// how full: `part` from 0 to 1, null when it is not known
function ringSvg(color, part, size = 92, width = 11) {
  const rad = (size - width) / 2, u = 2 * Math.PI * rad, c = size / 2;
  const line = (col, extra = "") => `<circle cx="${c}" cy="${c}" r="${rad}" fill="none" stroke="${col}" stroke-width="${width}" ${extra}/>`;
  const fill = part == null ? line(color, 'opacity=".45"') : part > 0 ? line(color, `stroke-linecap="round" stroke-dasharray="${(u * Math.min(1, part)).toFixed(1)} ${u.toFixed(1)}" transform="rotate(-90 ${c} ${c})"`) : "";
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true">${line("var(--mx-track)")}${fill}</svg>`;
}

// Taking one tobacco out: the others keep their proportions and fill up to 100
function dropShare(shares, index) {
  const rest = shares.filter((_, i) => i !== index), sum = rest.reduce((a, b) => a + b, 0);
  if (rest.length < 2 || sum <= 0) return null;
  const out = rest.map((x) => Math.round((x / sum) * 1000) / 10);
  const top = out.indexOf(Math.max(...out));
  out[top] = Math.round((out[top] + 100 - out.reduce((a, b) => a + b, 0)) * 10) / 10;
  return out;
}

// Changing one share moves the others by the same total, in proportion to their current shares; the sum stays
// exactly 100 (steps of 0.1, the rounding rest goes to the biggest of the others).
function rebalanceShares(shares, index, value) {
  const n = shares.length;
  if (n < 2) return [100];
  const tenth = (x) => Math.round(x * 10);
  const v = Math.max(0, Math.min(1000, tenth(value)));
  const rest = 1000 - v;
  const others = shares.map((x, i) => (i === index ? 0 : Math.max(0, x)));
  const sum = others.reduce((a, b) => a + b, 0);
  const raw = shares.map((_, i) => (i === index ? v : sum > 0 ? (others[i] / sum) * rest : rest / (n - 1)));
  const out = raw.map((x) => Math.floor(x));
  let diff = 1000 - out.reduce((a, b) => a + b, 0);
  // largest remainder first
  const order = raw.map((_, i) => i).filter((i) => i !== index).sort((a, b) => (raw[b] - out[b]) - (raw[a] - out[a]) || a - b);
  for (let k = 0; diff > 0; k = (k + 1) % order.length) { out[order[k]] += 1; diff -= 1; }
  return out.map((x) => x / 10);
}

// Grams of one round: grams per piece of a head profile times the number of pieces (two identical pods = 24 g).
function roundGrams(head, count) {
  if (!head) return 0;
  const n = Math.max(1, Math.min(10, Math.round(Number(count) || 1)));
  return Math.round(Number(head.grams) * n * 10) / 10;
}

// All rounds of a session added up, within what the server accepts (1 to 500 g).
function sessionGrams(rounds) {
  const sum = rounds.reduce((a, r) => a + (Number(r.g) || 0), 0);
  return Math.max(1, Math.min(500, Math.round(sum * 10) / 10));
}

// ---- import files: JSON, CSV and XML are turned into the same list of plain entries ----
const FIELD_NAMES = {
  brand: ["brand", "marke", "hersteller"],
  name: ["name", "sorte", "tobacco", "tabak", "product", "produkt"],
  aromas: ["aromas", "aroma", "aromen", "notes", "noten", "flavors", "flavours", "geschmack"],
  base: ["base", "tabakblatt", "blatt", "leaf", "tabakart"],
  strength: ["strength", "stärke", "staerke", "starke"],
  origin: ["origin", "herkunft", "land", "country", "herkunftsland"],
  on_stock: ["on_stock", "onstock", "on stock", "bestand", "vorrat", "imregal", "im regal", "instock", "in stock"],
};
const BASE_WORDS = { virginia: "virginia", dark: "dark", "dark blend": "dark", honey: "honey", "honey blend": "honey", other: "other", sonstige: "other" };

function fieldKey(name) {
  const n = String(name || "").trim().toLowerCase().replace(/^\ufeff/, "");
  return Object.keys(FIELD_NAMES).find((k) => FIELD_NAMES[k].includes(n)) || "";
}

function splitAromas(value) {
  if (Array.isArray(value)) return value.map(String).map((x) => x.trim()).filter(Boolean);
  return String(value ?? "").split(/[,|]/).map((x) => x.trim()).filter(Boolean);
}

function normalizeEntry(raw) {
  const out = {
    brand: String(raw.brand ?? "").trim(), name: String(raw.name ?? "").trim(),
    aromas: splitAromas(raw.aromas), base: BASE_WORDS[String(raw.base ?? "").trim().toLowerCase()] || "",
    strength: String(raw.strength ?? "").trim(), origin: String(raw.origin ?? "").trim().slice(0, 40),
  };
  if (raw.on_stock !== undefined && raw.on_stock !== "") out.on_stock = typeof raw.on_stock === "string" ? raw.on_stock.trim() : raw.on_stock;
  return out;
}

// RFC 4180 style: quoted cells may contain separators, quotes ("") and line breaks
function parseCsv(text) {
  const src = String(text).replace(/^\ufeff/, "");
  const first = src.split(/\r?\n/, 1)[0];
  const sep = [";", ",", "\t"].map((c) => [c, first.split(c).length]).sort((a, b) => b[1] - a[1])[0][0];
  const rows = [];
  let row = [], cell = "", quoted = false;
  for (let i = 0; i < src.length; i++) {
    const c = src[i];
    if (quoted) {
      if (c === '"' && src[i + 1] === '"') { cell += '"'; i++; } else if (c === '"') quoted = false; else cell += c;
    } else if (c === '"') quoted = true;
    else if (c === sep) { row.push(cell); cell = ""; }
    else if (c === "\n" || c === "\r") {
      if (c === "\r" && src[i + 1] === "\n") i++;
      row.push(cell); cell = "";
      if (row.some((x) => x.trim())) rows.push(row);
      row = [];
    } else cell += c;
  }
  row.push(cell);
  if (row.some((x) => x.trim())) rows.push(row);
  if (rows.length < 2) return [];
  const keys = rows[0].map(fieldKey);
  return rows.slice(1).map((r) => {
    const raw = {};
    keys.forEach((k, i) => { if (k && r[i] !== undefined) raw[k] = r[i]; });
    return normalizeEntry(raw);
  });
}

// <tobaccos><tobacco brand=".." name=".." ..><aroma>..</aroma></tobacco></tobaccos>; fields as attributes or child elements
function parseXml(text) {
  const doc = new DOMParser().parseFromString(String(text), "application/xml");
  if (doc.querySelector("parsererror")) return [];
  const items = [...doc.documentElement.children].filter((el) => el.children.length || el.attributes.length);
  return items.map((el) => {
    const raw = {}, aromas = [];
    for (const a of el.attributes) { const k = fieldKey(a.name); if (k) raw[k] = a.value; }
    for (const child of el.children) {
      const k = fieldKey(child.tagName);
      if (k === "aromas" && child.children.length) aromas.push(...[...child.children].map((c) => c.textContent));
      else if (k === "aromas") aromas.push(...splitAromas(child.textContent));
      else if (k) raw[k] = child.textContent;
      else if (/^(aroma|note|flavou?r)$/i.test(child.tagName)) aromas.push(child.textContent);
    }
    if (aromas.length) raw.aromas = [...splitAromas(raw.aromas), ...aromas];
    return normalizeEntry(raw);
  });
}

function parseImport(text, fileName) {
  const trimmed = String(text).trim();
  const lower = String(fileName || "").toLowerCase();
  if (trimmed.startsWith("<") || lower.endsWith(".xml")) return parseXml(trimmed);
  if (trimmed.startsWith("[") || trimmed.startsWith("{") || lower.endsWith(".json")) {
    const data = JSON.parse(trimmed);
    const list = Array.isArray(data) ? data : data.tobaccos;
    if (!Array.isArray(list)) throw new Error("no list");
    return list.map((x) => normalizeEntry({ ...x, aromas: x.aromas ?? x.notes ?? [] }));
  }
  return parseCsv(trimmed);
}

const PHONE_BRAND_TILES = 12; // brand tiles on narrow screens (3 columns or fewer); wider screens show two rows

const FRESH_DAYS = 60; // a pack open for this long gets a hint
const ICON = { mix: "mdi:shuffle-variant", mixes: "mdi:star-outline", shelf: "mdi:format-list-checks", more: "mdi:dots-horizontal", guests: "mdi:account-heart-outline", kinds: "mdi:leaf", profiles: "mdi:account-cog-outline", stats: "mdi:chart-box-outline", shopping: "mdi:cart-outline", bag: "mdi:bag-suitcase-outline", templates: "mdi:playlist-edit", backup: "mdi:backup-restore", view: "mdi:palette-outline", settings: "mdi:cog-outline" };
const MORE_TABS = ["settings", "guests", "kinds", "view", "profiles", "stats", "shopping", "bag", "templates", "backup"];

const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const CSS = `
:host { position:relative; display:flex; flex-direction:column; min-height:100vh; min-height:100dvh; background:var(--mx-bg); color:var(--mx-fg);
  font-family:Outfit, var(--paper-font-body1_-_font-family, Roboto), sans-serif; --mx-radius:24px; --mx-gap:14px; overflow-x:clip;
  --mx-bg:#EFEAF5; --mx-card:#FBF9FD; --mx-fg:#2A1B3D; --mx-mute:#665779; --mx-soft:#E9E2F1; --mx-line:rgba(42,27,61,.14); --mx-track:rgba(42,27,61,.13);
  --mx-accent:#7A4E0E; --mx-btn:#3B2357; --mx-btnfg:#FFFFFF; --mx-low:#B0265A;
  --primary-background-color:var(--mx-bg); --card-background-color:var(--mx-card); --primary-text-color:var(--mx-fg); --secondary-text-color:var(--mx-mute);
  --primary-color:var(--mx-btn); --text-primary-color:var(--mx-btnfg); --divider-color:var(--mx-line); --secondary-background-color:var(--mx-soft);
  --warning-color:#9A4300; --error-color:#B3261E; --success-color:#2E7D32; color-scheme:light; }
:host(.dark) { --mx-bg:#1A1026; --mx-card:#2A1D3F; --mx-fg:#F4EEFA; --mx-mute:#B9ABCB; --mx-soft:#3A2B52; --mx-line:rgba(255,255,255,.14); --mx-track:rgba(255,255,255,.15);
  --mx-accent:#EBC06E; --mx-btn:#EBC06E; --mx-btnfg:#2A1B3D; --mx-low:#FF8DB2; --warning-color:#FFB37A; --error-color:#FF9A92; --success-color:#7CCB80; color-scheme:dark; }
button, input, select, textarea { font-family:inherit; }
* { box-sizing:border-box; }
.bar { position:sticky; top:0; z-index:5; display:flex; align-items:center; gap:4px; height:56px; padding:0 12px 0 4px;
  color:var(--mx-fg); }
:host(.moved) .bar { background:color-mix(in srgb, var(--mx-bg) 82%, transparent); backdrop-filter:blur(14px); -webkit-backdrop-filter:blur(14px); }
.bar.wide { padding-left:16px; }
.bar h1 { font-size:20px; font-weight:500; margin:0; flex:1; min-width:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.menu { width:48px; height:48px; border:none; background:none; border-radius:50%; cursor:pointer; color:inherit; display:flex; align-items:center; justify-content:center; }
.menu:hover { background:var(--mx-soft); }
.menu svg { width:24px; height:24px; fill:currentColor; }
.wrap { position:relative; z-index:1; max-width:1100px; width:100%; box-sizing:border-box; flex:1 0 auto; margin:0 auto; padding:var(--mx-gap); }
h2 { font-size:19px; font-weight:600; margin:0; color:var(--primary-text-color); }
h2 small { font-weight:400; color:var(--secondary-text-color); font-size:13px; }
.nav { position:sticky; bottom:0; z-index:5; display:flex; flex:none; background:color-mix(in srgb, var(--mx-card) 88%, transparent); backdrop-filter:blur(18px); -webkit-backdrop-filter:blur(18px); padding-bottom:env(safe-area-inset-bottom); }
.tab { flex:1; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:2px; padding:8px 4px 10px; cursor:pointer;
  border:none; background:none; color:var(--secondary-text-color); font-size:12px; font-weight:500; position:relative; min-height:56px; }
.tab:hover { background:var(--mx-soft); }
.tab.on { color:var(--mx-accent); font-weight:600; }
.mgroup { padding:0; overflow:hidden; }
.mgroup h3 { margin:0; padding:10px 14px; font-size:14px; font-weight:500; color:var(--secondary-text-color); border-bottom:1px solid var(--mx-line); }
.mrow { display:flex; align-items:center; gap:12px; width:100%; box-sizing:border-box; padding:14px; background:none; border:none; border-bottom:1px solid var(--mx-line); color:var(--primary-text-color); font:inherit; font-size:15px; cursor:pointer; text-align:left; }
.mrow:last-child { border-bottom:none; }
.mrow:hover { background:var(--mx-soft); }
.mrow ha-icon { color:var(--mx-accent); }
.mrow .go { margin-left:auto; color:var(--secondary-text-color); }
.back { margin-bottom:8px; }
.why > b { display:block; margin-top:8px; }
.pack { margin:4px 0; display:flex; gap:10px; }
.pack img { width:48px; height:48px; object-fit:contain; border-radius:6px; background:#fff; flex:none; }
.tbar { display:flex; align-items:center; gap:10px; margin:4px 0; }
.tbar .tn { flex:none; width:150px; }
.tbar .tt { flex:1; height:10px; border-radius:6px; background:var(--mx-soft); overflow:hidden; }
.tbar .tf { display:block; height:100%; border-radius:6px; }
.tbar .tf.up { background:var(--success-color,#2e7d32); }
.tbar .tf.down { background:var(--error-color,#c62828); }
.tbar .tm { flex:none; width:32px; text-align:right; font-size:12px; }
.tab ha-icon { --mdc-icon-size:24px; width:24px; height:24px; }
.btn ha-icon { --mdc-icon-size:18px; width:18px; height:18px; }
.card { background:var(--card-background-color); border-radius:var(--mx-radius); padding:16px; margin-bottom:var(--mx-gap);
  min-width:0; }
.card > .row.sp:first-child { margin-bottom:10px; }
.grid { display:grid; grid-template-columns:minmax(0,1.1fr) minmax(0,1fr); gap:0 var(--mx-gap); align-items:start; }
.grid > div { min-width:0; }
@media (max-width:860px) { .grid { grid-template-columns:minmax(0,1fr); } .wrap { padding:12px; } }
.row { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.row.sp { justify-content:space-between; }
button.btn { display:inline-flex; align-items:center; justify-content:center; gap:6px; min-height:40px; background:var(--primary-color); color:var(--text-primary-color,#fff); border:1px solid transparent;
  border-radius:999px; padding:8px 16px; font-size:14px; font-weight:500; cursor:pointer; }
button.btn.sec { background:var(--mx-soft); color:var(--mx-fg); }
button.btn.sec:hover { background:color-mix(in srgb, var(--mx-soft) 82%, var(--mx-fg)); }
button:focus-visible, .chip:focus-visible, input[type=range]:focus-visible { outline:3px solid var(--mx-accent); outline-offset:2px; }
button.btn.danger { background:var(--mx-soft); color:var(--error-color); }
button.btn:disabled { opacity:.5; cursor:default; }
input[type=text], input[type=number], select { background:var(--mx-soft); color:var(--primary-text-color);
  border:1px solid transparent; border-radius:14px; padding:9px 12px; font-size:16px; max-width:100%; }
input:focus, select:focus { outline:2px solid var(--primary-color); outline-offset:-1px; }
input[type=text].full { width:100%; }
input[type=number] { width:76px; }
.item { display:flex; align-items:center; gap:12px; padding:10px 2px; border-bottom:1px solid var(--mx-line); }
.item.wrapit { flex-wrap:wrap; }
.item .full { flex:1 0 100%; }
.item:last-child { border-bottom:none; }
.item .main { flex:1; min-width:0; }
.item .t { font-size:15px; font-weight:500; overflow-wrap:anywhere; }
.item .b { display:flex; align-items:center; gap:6px; color:var(--secondary-text-color); font-size:12px; margin-top:1px; }
.item .act { display:flex; align-items:center; gap:8px; flex:none; }
.leaf { width:10px; height:10px; border-radius:50%; flex:none; background:var(--secondary-text-color); }
.leaf.virginia { background:#d9a520; } .leaf.dark { background:#6d4c41; } .leaf.honey { background:#f08c00; } .leaf.other { background:#90a4ae; }
.bkrow { display:grid; grid-template-columns:minmax(0,1fr) 56px 56px; gap:8px; padding:4px 0; }
.bkrow > :nth-child(n+2) { text-align:right; }
.chips { display:flex; flex-wrap:wrap; gap:4px; margin-top:6px; }
.chip { font-size:12px; line-height:18px; padding:1px 9px; border-radius:999px; background:var(--mx-soft); color:var(--secondary-text-color); }
.chip.fc { --h:0; background:color-mix(in srgb, hsl(var(--h) 65% 50%) 20%, var(--card-background-color));
  border:1px solid color-mix(in srgb, hsl(var(--h) 65% 50%) 35%, transparent); color:var(--primary-text-color); line-height:16px; }
.chip.pick { cursor:pointer; padding:7px 14px; border:none; font-size:14px; line-height:18px; background:var(--mx-soft); color:var(--mx-fg); }
.chip.pick.on { background:var(--mx-btn); color:var(--mx-btnfg); font-weight:500; }
.score { min-width:46px; text-align:center; padding:4px 10px; border-radius:999px; font-weight:600; font-size:14px; color:#fff; flex:none; }
.score.big { font-size:22px; padding:6px 16px; }
.s-hi { background:#2e7d32; } .s-mid { background:#f9a825; color:#222; } .s-lo { background:#c62828; }
.why { color:var(--secondary-text-color); font-size:12px; margin-top:4px; }
.warn { color:var(--warning-color,#e65100); font-size:13px; margin:6px 0; }
.muted { color:var(--secondary-text-color); font-size:14px; }
.ptitle { padding:10px 6px 14px; } .ptitle h1 { font-size:34px; line-height:1.1; font-weight:600; letter-spacing:-.6px; margin:0; } .sub { margin:4px 0 0; font-size:16px; }
.tin { width:50px; height:50px; border-radius:50%; flex:none; display:inline-block; background:radial-gradient(circle, var(--c) 0 58%, color-mix(in srgb, var(--c) 62%, #1A1026) 59% 63%, #D9C39A 64% 88%, #A98C58 89%); }
.tin.sm { width:36px; height:36px; }
.smokebox { position:absolute; inset:0 0 auto; height:640px; overflow:hidden; pointer-events:none; z-index:0; -webkit-mask-image:linear-gradient(#000 70%, transparent); mask-image:linear-gradient(#000 70%, transparent); }
.smoke { position:absolute; inset:-40px -40px 60px; filter:blur(38px); opacity:.72; } :host(.dark) .smoke { opacity:.5; }
.mxtop { padding:10px 8px 14px; }
input[type=text].titlein { width:100%; background:transparent; border:none; border-radius:12px; padding:2px 6px; margin:0 -6px; font-size:34px; line-height:1.15; font-weight:600; letter-spacing:-.6px; color:var(--mx-fg); text-overflow:ellipsis; }
::placeholder { color:var(--mx-mute); opacity:1; }
input[type=date] { font:inherit; min-height:40px; box-sizing:border-box; padding:4px 10px; border:none; border-radius:12px; background:var(--mx-soft); color:var(--mx-fg); color-scheme:light; } :host(.dark) input[type=date] { color-scheme:dark; }
.titlein::placeholder { color:var(--mx-fg); opacity:.72; }
.bigscore { display:flex; align-items:flex-end; gap:12px; margin:14px 0 8px; } .bigscore b { font-size:76px; line-height:.86; font-weight:300; letter-spacing:-3px; } .bigscore span { font-size:15px; line-height:1.25; } .bigscore strong { font-weight:600; font-size:17px; }
.bowl { position:relative; width:236px; height:236px; margin:14px auto 8px; } .bowl text { font:600 13px Outfit, sans-serif; } .hub { position:absolute; inset:66px; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; }
.hub b { font-size:42px; line-height:1; font-weight:400; letter-spacing:-1.5px; } .hub span { font-size:13px; }
.rate { gap:14px; } .bowl + .rate { justify-content:center; }
.sheet { background:color-mix(in srgb, var(--mx-card) 86%, transparent); backdrop-filter:blur(22px); -webkit-backdrop-filter:blur(22px); }
.amount { padding:4px 0 12px; }
.ing { display:flex; gap:14px; align-items:center; padding:11px 0; } .ing .m { flex:1; min-width:0; } .ing .l { display:flex; justify-content:space-between; align-items:center; gap:10px; }
.ing .nm { font-size:17px; font-weight:600; overflow-wrap:anywhere; } .ing .g { font-size:19px; font-weight:600; white-space:nowrap; } .ing .lo { font-size:13.5px; color:var(--mx-mute); }
.ing .pc { white-space:nowrap; } .ing .pc input { width:58px; padding:4px 6px; font-size:14px; text-align:right; border-radius:10px; }
input[type=range].slide { -webkit-appearance:none; appearance:none; display:block; width:100%; height:32px; margin:0; background:transparent; cursor:pointer; touch-action:pan-y; border-radius:8px; }
.slide::-webkit-slider-runnable-track { height:9px; border-radius:5px; background:linear-gradient(90deg, var(--c) var(--p), var(--mx-track) var(--p)); }
.slide::-moz-range-track { height:9px; border-radius:5px; background:linear-gradient(90deg, var(--c) var(--p), var(--mx-track) var(--p)); }
.slide::-webkit-slider-thumb { -webkit-appearance:none; width:24px; height:24px; margin-top:-7.5px; border-radius:50%; background:#fff; border:1px solid rgba(42,27,61,.28); box-shadow:0 1px 5px rgba(20,8,35,.4); }
.slide::-moz-range-thumb { width:22px; height:22px; border-radius:50%; background:#fff; border:1px solid rgba(42,27,61,.28); box-shadow:0 1px 5px rgba(20,8,35,.4); }
.acts { margin:8px 0; display:grid; grid-template-columns:1fr 1fr; gap:8px; } button.btn.big { min-height:52px; font-size:17px; font-weight:600; } .acts .btn { min-height:52px; min-width:0; padding:6px 10px; line-height:1.15; } .acts .btn ha-icon { flex:none; } .acts .big, .acts .btn.sec:last-child { grid-column:1 / -1; }
button.btn.discard { background:color-mix(in srgb, var(--error-color) 14%, var(--mx-card)); color:var(--error-color); }
.drop { flex:none; width:40px; height:40px; margin:-8px -8px -8px 0; border:none; border-radius:50%; background:none; color:var(--mx-mute); cursor:pointer; display:grid; place-items:center; --mdc-icon-size:20px; } .drop:hover { background:var(--mx-soft); color:var(--error-color); }
.ing .ge { display:inline-flex; align-items:center; gap:6px; } .selrow .drop { align-self:flex-start; margin:0 -6px 0 0; } .selrow .t { font-size:17px; font-weight:600; }
.putbtn { width:100%; max-width:520px; margin:0 0 10px; } .putnone { text-align:center; padding:14px 0; } .putother { margin-top:12px; justify-content:center; }
.kept { display:inline-flex; align-items:center; gap:4px; color:var(--mx-mute); font-size:14px; } .kept ha-icon { --mdc-icon-size:18px; }
.item.sug { flex-wrap:wrap; } .item.sug .row { margin-left:auto; } .item.sug .main { min-width:180px; }
.setrow { display:flex; align-items:center; justify-content:space-between; gap:14px; padding:12px 0; } .setrow small { display:block; color:var(--mx-mute); font-size:13px; }
.edh { margin:16px 0 8px; font-size:16px; font-weight:600; }
.famrow { display:flex; align-items:center; gap:8px; width:100%; min-height:44px; padding:4px 2px; background:none; border:none; border-bottom:1px solid var(--mx-line, rgba(128,128,128,.25)); color:inherit; font:inherit; text-align:left; cursor:pointer; } .famrow span { flex:1; } .famrow b { min-width:22px; text-align:center; border-radius:11px; background:var(--mx-soft); padding:1px 6px; font-size:13px; } .famchips { padding:10px 0; }
.savebar { position:sticky; bottom:var(--mx-navh, 62px); z-index:3; margin:16px -6px 0; padding:10px 6px; background:var(--mx-card); }
.okmsg { justify-content:space-between; display:flex; align-items:center; gap:8px; margin:12px 0; padding:11px 14px; border-radius:16px; background:var(--mx-soft); color:var(--mx-fg); }
.wishes { margin-top:12px; } .wishes .row { margin:6px 0; } .wish { display:inline-flex; align-items:center; gap:4px; --mdc-icon-size:16px; } .wishsel { max-width:230px; padding:7px 12px; font-size:15px; }
.link { background:none; border:none; padding:6px 2px; font-size:15px; color:var(--mx-accent); text-decoration:underline; text-underline-offset:3px; cursor:pointer; }
.glad { display:flex; align-items:center; gap:7px; margin:6px 0; font-size:14.5px; --mdc-icon-size:20px; } .glad ha-icon { color:var(--success-color); }
.draft { border:2px solid var(--mx-accent); } .gedit { padding:12px 0; }
.cmps { display:grid; grid-auto-flow:column; grid-auto-columns:minmax(164px, 1fr); gap:10px; overflow-x:auto; align-items:start; padding-bottom:6px; } .cmp { margin:0; padding:14px; border:3px solid transparent; display:flex; flex-direction:column; align-items:center; text-align:center; height:100%; } .cmp.win { border-color:var(--mx-accent); }
.cmp .tag { display:flex; align-items:center; gap:4px; min-height:26px; font-size:14px; color:var(--mx-mute); --mdc-icon-size:20px; } .cmp.win .tag { color:var(--mx-accent); font-weight:600; } .cmp h2 { font-size:17px; margin:8px 0 2px; overflow-wrap:anywhere; } .mini.big { width:110px; height:110px; }
.cl { display:flex; align-items:flex-start; gap:7px; width:100%; padding:5px 0; font-size:14px; text-align:left; } .cl i { flex:none; width:14px; height:14px; border-radius:50%; margin-top:3px; } .cl span { flex:1; min-width:0; overflow-wrap:anywhere; hyphens:auto; } .cl b { white-space:nowrap; font-weight:600; text-align:right; } .cl em { display:block; font-style:normal; font-weight:500; color:var(--mx-accent); } .cmp .btn { margin-top:auto; } .cmp .stars .star { padding:4px 0; }
.qrbox { margin:12px 0; } .qrbox img { display:block; width:min(100%, 320px); height:auto; margin:10px 0; border-radius:16px; }
input[type=checkbox] { -webkit-appearance:none; appearance:none; box-sizing:border-box; width:22px; height:22px; margin:0 4px 0 0; vertical-align:-5px; flex:none; border-radius:7px; border:2px solid var(--mx-mute); background:var(--mx-card); cursor:pointer; }
input[type=checkbox]:checked { border-color:var(--mx-btn); background:var(--mx-btn); } input[type=checkbox]:checked::after { content:""; display:block; width:5px; height:10px; margin:1px auto 0; border:solid var(--mx-btnfg); border-width:0 2.5px 2.5px 0; transform:rotate(45deg); }
input[type=checkbox]:focus-visible { outline:3px solid var(--mx-accent); outline-offset:2px; } input[type=checkbox]:disabled { opacity:.5; }
.acts2 { margin:12px 0 4px; } .facts { margin-top:10px; }
.quicks { margin:16px 0 12px; }
.tcard, button, input, select, [role=button] { scroll-margin:70px 0 96px; }
.tcards { grid-auto-flow:dense; display:grid; grid-template-columns:repeat(auto-fill, minmax(160px, 1fr)); gap:10px; margin:12px 0; }
.tcard { background:var(--mx-card); border-radius:var(--mx-radius); display:flex; flex-direction:column; min-width:0; } .tcard.open { grid-column:1 / -1; }
.tcard .face { flex:1; display:flex; flex-direction:column; align-items:center; gap:2px; padding:14px 8px 12px; background:none; border:none; border-radius:var(--mx-radius); color:inherit; cursor:pointer; text-align:center; font-size:14px; }
.tcard .face strong { font-size:17px; font-weight:600; margin-top:6px; overflow-wrap:anywhere; } .tcard .face > span:not(.ring), .tcard small { color:var(--mx-mute); font-size:13.5px; } .tcard small.low { color:var(--mx-low); font-weight:600; }
.ring { position:relative; width:92px; height:92px; } .ring b { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; font-size:17px; font-weight:600; } .ring b small { font-size:11px; line-height:1; }
.tcard small em, .cost em { font-style:normal; color:var(--mx-low); }
.cost { margin:12px 0 4px; font-size:15px; } .cost b { font-weight:600; font-size:17px; } .cost .muted { font-size:13px; margin-top:2px; } .tcard .cost { margin:6px 0; }
.cost .link { padding:4px 0; margin:-4px 0; color:inherit; font:inherit; text-align:left; }
.tcard .have { display:flex; justify-content:center; align-items:center; gap:6px; padding:0 8px 14px; font-size:14px; } .tcard .more { padding:0 14px 16px; text-align:center; } .tcard .more .b, .tcard .more .chips { justify-content:center; display:flex; gap:6px; }
.mini { flex:none; width:60px; height:60px; }
.views { display:grid; grid-template-columns:repeat(auto-fit, minmax(230px, 1fr)); gap:12px; margin-top:12px; }
.view { display:flex; align-items:center; gap:14px; text-align:left; padding:14px; border-radius:20px; border:3px solid transparent; background:var(--mx-soft); color:var(--mx-fg); font-size:14px; cursor:pointer; } .view.on { border-color:var(--mx-btn); } .view strong { font-size:17px; font-weight:600; }
.vpic { flex:none; width:92px; height:92px; border-radius:20px; display:grid; place-items:center; } .vpic b { font-size:30px; font-weight:300; }
.fam { margin-top:12px; font-size:12px; color:var(--secondary-text-color); }
.err { color:var(--error-color); }
.stars { display:inline-flex; } .stars .star { background:none; border:none; padding:7px; cursor:pointer; color:var(--mx-mute); --mdc-icon-size:26px; line-height:0; border-radius:8px; }
.stars .star.on { color:var(--mx-accent); }
.heart { display:inline-flex; cursor:pointer; color:var(--mx-mute); --mdc-icon-size:26px; }
.heart.on { color:var(--mx-low); }
.statrow { display:flex; align-items:center; gap:8px; margin:3px 0; }
.statrow .n { flex:1; min-width:0; }
.statrow.wrapit { flex-wrap:wrap; gap:0 8px; } .statrow.wrapit .n { flex:1 1 200px; }
.mbar { display:grid; grid-template-columns:58px minmax(40px,1fr) 112px; gap:10px; align-items:center; margin:5px 0; font-size:14px; }
.mbar .tt { height:12px; border-radius:6px; background:var(--mx-soft); overflow:hidden; } .mbar .tf { display:block; height:100%; border-radius:6px; background:var(--mx-accent); }
.shbox { width:100%; box-sizing:border-box; min-height:120px; font-family:inherit; font-size:14px; padding:8px; border-radius:8px; border:1px solid var(--mx-line); background:var(--card-background-color); color:var(--primary-text-color); }
.hist { font-size:13px; margin:2px 0; }
.tiles { display:grid; grid-template-columns:repeat(auto-fill,minmax(130px,1fr)); gap:8px; margin:12px 0; }
.tile { border:1px solid transparent; border-radius:18px; padding:10px 14px; cursor:pointer; background:var(--mx-card); min-width:0; }
.tile:hover { border-color:var(--primary-color); }
.tile.on { border-color:var(--primary-color); background:color-mix(in srgb, var(--primary-color) 14%, var(--card-background-color)); }
.tile .n { font-size:14px; font-weight:500; line-height:1.25; overflow-wrap:anywhere; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; min-height:2.5em; }
.tile .c { font-size:11px; color:var(--secondary-text-color); margin-top:2px; }
.filters { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:10px; margin:10px 0; }
.filters label { display:flex; flex-direction:column; gap:3px; font-size:12px; color:var(--secondary-text-color); }
.filters select { width:100%; }
.chip.add { background:#2e7d32; color:#fff; border-color:transparent; } .chip.del { background:#c62828; color:#fff; text-decoration:line-through; border-color:transparent; }
.chip.unk { opacity:.6; font-style:italic; }
.card .tile, .card .tcard { background:var(--mx-soft); }
@media (prefers-reduced-motion: reduce) { * { transition:none !important; animation:none !important; scroll-behavior:auto !important; } }
@media (max-width:480px) {
  .item { align-items:flex-start; flex-wrap:wrap; } .item .act { margin-left:auto; flex:0 1 auto; flex-wrap:wrap; justify-content:flex-end; } .item .main { min-width:190px; }
  .tcards { grid-template-columns:repeat(2, minmax(0, 1fr)); }
}
`;

class HookahMixerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._narrow = false;
    this._s = {
      tab: "mix", data: null, error: false, selected: [], sugg: [], mix: null, total: 20, rounds: [{ headId: null, count: 1, g: 20 }], headsEdit: false, headDraft: null, statsRange: "all", stats: null, hist: null, today: this._loadToday(), gd: null, gMsg: "", vd: null, varKey: "", cmp: "", sharing: null, shText: "", shPrev: null, shMsg: "", subs: {}, mixTob: [], dOpen: {}, dd: {}, shares: null, grams: null,
      onlyShelf: true, size: 3, template: "", usedTemplate: "", editing: null, matchMsg: "", useUp: this._kept("useup"), tkDiary: this._kept("diary"), imp: null, short: [], f: this._loadFilters(),
    };
    this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
    this.shadowRoot.addEventListener("input", (e) => this._onInput(e));
    this.shadowRoot.addEventListener("change", (e) => {
      // leaving a field must not rebuild the page before the next field or button got the tap
      e.target.kept = e.target.value;
      this._hold = true;
      try { this._onChange(e); } finally { this._hold = false; }
    });
    this.shadowRoot.addEventListener("mousedown", () => { this._downUntil = Date.now() + 500; });
    // the whole value is marked (after Tab): the next digit replaces it, also when the page was drawn anew meanwhile
    this.shadowRoot.addEventListener("select", (e) => { this._marked = e.target; });
    this.shadowRoot.addEventListener("focusin", (e) => { this._marked = this._tabbed ? e.target : null; });
    for (const kind of ["keydown", "mousedown", "input"]) this.shadowRoot.addEventListener(kind, (e) => { this._tabbed = e.key === "Tab"; if (!this._tabbed) this._marked = null; });
    this.shadowRoot.addEventListener("mouseup", () => { this._downUntil = 0; });
    this.shadowRoot.addEventListener("keydown", (e) => {
      const el = e.target;
      if ((e.key !== "Enter" && e.key !== " ") || !el.matches?.("[data-a][role=button]")) return;
      e.preventDefault();
      el.click();
    });
  }

  set hass(hass) {
    const first = !this._hass, dark = !!hass?.themes?.darkMode;
    this._hass = hass;
    if (dark !== this._dark) {
      this._dark = dark;
      this.classList.toggle("dark", dark);
      if (!first && this._s.data && !this._busyEditing()) this._render(); // some colours are brighter on dark
    }
    if (first) this._load();
    this._subscribe();
  }

  // the font comes with the integration; a font can only be registered on the page, not inside the component
  get _static() { return this._base || new URL("/hookah_mixer_static", location.origin).href; }
  set panel(panel) {
    const base = panel?.config?.static_url;
    if (base) this._base = new URL(base, document.baseURI).href.replace(/\/$/, "");
    if (!base || document.getElementById("mixmaker-font")) return;
    const style = document.createElement("style");
    style.id = "mixmaker-font";
    const face = (file, range) => `@font-face{font-family:"Outfit";font-weight:100 900;font-display:swap;src:url("${encodeURI(base)}/${file}") format("woff2");unicode-range:${range}}`;
    style.textContent = face("outfit-latin.woff2", "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD")
      + face("outfit-latin-ext.woff2", "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1E00-1E9F,U+1EF2-1EFF,U+20A0-20AB,U+20AD-20C0");
    document.head.append(style);
  }

  // Home Assistant sets `narrow` on small screens: then the panel has to bring its own menu button
  set narrow(value) {
    const narrow = !!value;
    if (narrow === this._narrow) return;
    this._narrow = narrow;
    if (this.shadowRoot.querySelector(".wrap")) this._render();
  }
  get narrow() { return !!this._narrow; }

  // Like Larder: the page itself scrolls, the minimum height is the space Home Assistant leaves below our top
  // edge, so the bottom bar sits at the screen edge on a short page and sticks there on a long one.
  _fitHeight() {
    const top = this.getBoundingClientRect().top + (window.scrollY || 0);
    if (top >= 0) this._top = top;
    const viewport = window.innerHeight || document.documentElement.clientHeight || 0;
    if (viewport) this.style.minHeight = `${Math.max(240, Math.floor(viewport - (this._top || 0)))}px`;
  }

  // show two rows of brand tiles (twelve on a phone); the button only appears when more brands exist
  _fitTiles() {
    for (const grid of this.shadowRoot.querySelectorAll(".tiles")) {
      const tiles = [...grid.querySelectorAll(".tile")];
      for (const x of tiles) x.hidden = false;
      const cols = getComputedStyle(grid).gridTemplateColumns.split(" ").filter(Boolean).length || 1;
      const max = cols <= 3 ? PHONE_BRAND_TILES : cols * 2;
      const more = grid.querySelector(".moretiles");
      if (tiles.length <= max) { if (more) more.hidden = true; continue; }
      if (more) more.hidden = false;
      if (grid.dataset.all === "1") continue;
      for (const x of tiles) x.hidden = Number(x.dataset.rank) >= max;
    }
  }

  // ---- reload when the stock in Larder changed (not while you are typing or editing) ----
  _subscribe() {
    if (this._unsub || !this.isConnected || !this._hass?.connection) return;
    this._unsub = this._hass.connection.subscribeMessage(() => this._stockChanged(), { type: "hookah_mixer/subscribe" });
    this._unsub.catch(() => {});
  }

  _busyEditing() {
    const s = this._s, el = this.shadowRoot.activeElement;
    return !!(s.drag || s.editing || s.imp || s.headDraft || s.taking || (el && /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)));
  }

  _stockChanged() {
    clearTimeout(this._liveTimer);
    this._liveTimer = setTimeout(() => {
      if (!this.isConnected) return;
      if (this._busyEditing()) this._stockChanged(); else this._load();
    }, this._busyEditing() ? 3000 : 200);
  }

  connectedCallback() {
    this._subscribe();
    this._fitHeight();
    if (window.requestAnimationFrame) window.requestAnimationFrame(() => this._fitHeight());
    setTimeout(() => this.isConnected && this._fitHeight(), 400);
    this._onResize = () => { this._fitHeight(); this._fitTiles(); };
    window.addEventListener("resize", this._onResize);
    this._onScroll = () => this.classList.toggle("moved", window.scrollY > 8);
    window.addEventListener("scroll", this._onScroll, { passive: true });
    window.addEventListener("orientationchange", this._onResize);
    this._onPop = (e) => this._popped(e.state);
    window.addEventListener("popstate", this._onPop);
  }

  disconnectedCallback() {
    clearTimeout(this._liveTimer);
    this._scanStop?.();
    this._unsub?.then((off) => off()).catch(() => {});
    this._unsub = null;
    window.removeEventListener("resize", this._onResize);
    window.removeEventListener("scroll", this._onScroll);
    window.removeEventListener("orientationchange", this._onResize);
    window.removeEventListener("popstate", this._onPop);
    this._views = null; this._skipPop = 0;
  }

  _toggleMenu() {
    this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }));
  }

  get _t() { return TEXT[(this._hass?.language || "en").startsWith("de") ? "de" : "en"]; }
  get _lang() { return (this._hass?.language || "en").startsWith("de") ? "de" : "en"; }

  async _ws(type, extra = {}) { return this._hass.callWS({ type: `hookah_mixer/${type}`, ...extra }); }

  // the card for dashboards opens its mix here: ?mix=id,id&shares=60,40
  _fromLink() {
    const p = new URLSearchParams(location.search), ids = (p.get("mix") || "").split(",").filter(Boolean), s = this._s;
    if (this._linked || !p.has("mix")) return;
    this._linked = true;
    history.replaceState(history.state, "", location.pathname);
    if (ids.length < 2 || ids.length > 6 || new Set(ids).size !== ids.length || !ids.every((id) => this._by[id])) return;
    const shares = (p.get("shares") || "").split(",").map(Number);
    s.selected = ids; s.tab = "mix";
    s.shares = shares.length === ids.length && shares.every((x) => x >= 0 && x <= 100) && Math.abs(shares.reduce((a, b) => a + b, 0) - 100) < 1 ? shares : null;
  }

  async _load() {
    try {
      const d = await this._ws("state");
      this._s.data = d;
      this._s.error = false;
      this._by = Object.fromEntries(d.tobaccos.map((t) => [t.id, t]));
      this._note = Object.fromEntries(d.notes.map((n) => [n.key, n]));
      this._fromLink();
      this._s.selected = this._s.selected.filter((id) => this._by[id]);
      this._initHeads();
      this._restoreCurrent();
      this._fixRounds();
      this._syncTotal();
    } catch {
      this._s.error = true;
    }
    await this._refresh(false);
    this._render();
  }

  async _refresh(render = true) {
    const s = this._s, turn = this._turn = (this._turn || 0) + 1;
    const late = () => turn !== this._turn; // something else was chosen meanwhile: that answer counts
    s.sugg = []; s.mix = null; s.grams = null;
    if (s.selected.length) {
      try {
        const r = await this._ws("suggest", { selected: s.selected, only_shelf: s.onlyShelf, ...this._wishes(), limit: 50 });
        if (late()) return;
        s.sugg = r.suggestions; s.mix = r.mix;
        if (s.mix && (!s.shares || s.shares.length !== s.selected.length)) s.shares = [...s.mix.shares];
      } catch { if (late()) return; s.error = true; }
    }
    if (s.selected.length >= 2) {
      try {
        const g = await this._ws("grams", {
          ids: s.selected, total_g: sessionGrams(s.rounds),
          ...(s.shares && s.shares.length === s.selected.length ? { shares: s.shares } : {}),
        });
        if (late()) return;
        s.grams = g.grams;
        s.short = g.short || [];
      } catch { if (late()) return; s.grams = null; s.short = []; }
    }
    if (render) this._render();
  }

  _label(id) { const t = this._by[id]; return t ? `${t.brand ? t.brand + " " : ""}${t.name}` : id; }
  _noteName(k) { return this._note?.[k]?.[this._lang] || k; }
  // the colour of a tobacco; on a dark background the dark ones get brighter
  _color(id) {
    const x = this._by[id], note = x?.notes.find((n) => this._note?.[n]?.family !== "fresh_cool") || x?.notes[0];
    const hex = (note && (NOTE_COLOR[note] || FAMILY_COLOR[this._note?.[note]?.family])) || NO_COLOR;
    return this._dark && luminance(hex) < 0.13 ? mixHex(hex, "#ffffff", 0.3) : hex;
  }
  // the colours of a mix: two tobaccos of the same colour are told apart by brightness
  _colors(ids) {
    const used = new Map();
    return ids.map((id) => {
      const c = this._color(id), n = used.get(c) || 0;
      used.set(c, n + 1);
      return n ? mixHex(c, n % 2 ? "#ffffff" : "#1A1026", 0.28 + 0.1 * Math.floor((n - 1) / 2)) : c;
    });
  }
  _tin(color, cls = "") { return `<span class="tin ${cls}" style="--c:${color}" aria-hidden="true"></span>`; }
  _num(v, digits = 1) { return Number(v).toLocaleString(this._lang === "de" ? "de-DE" : "en", { minimumFractionDigits: digits, maximumFractionDigits: digits }); }

  _chip(n) {
    const hue = FAMILY_HUE[this._note?.[n]?.family];
    return `<span class="chip ${hue === undefined ? "" : "fc"}" ${hue === undefined ? "" : `style="--h:${hue}"`}>${esc(this._noteName(n))}</span>`;
  }
  _chips(notes) {
    return notes.length
      ? `<div class="chips">${notes.map((n) => this._chip(n)).join("")}</div>`
      : `<div class="chips"><span class="chip">${esc(this._t.noNotes)}</span></div>`;
  }
  _brandLine(x) {
    const leaf = x.base ? `<span class="leaf ${esc(x.base)}" title="${esc(this._t["base_" + x.base] || x.base)}"></span>` : "";
    const extra = [x.base ? this._t["base_" + x.base] || x.base : "", x.strength ? this._t["str_" + x.strength] : "", x.origin || ""].filter(Boolean);
    return `<div class="b">${leaf}<span>${esc(x.brand)}${extra.length ? " · " + extra.map(esc).join(" · ") : ""}</span></div>`;
  }
  _scoreCls(v) { return v >= 7 ? "s-hi" : v >= 5 ? "s-mid" : "s-lo"; }
  _reasonText(r) {
    const t = this._t["r_" + r.code] || r.code;
    const notes = r.notes.length === 2 ? `${this._noteName(r.notes[0])} + ${this._noteName(r.notes[1])}: ` : "";
    return `${notes}${t}`;
  }

  _onClick(e) {
    const el = e.target.closest("[data-a]");
    if (!el) return;
    const a = el.dataset.a, id = el.dataset.id, s = this._s;
    if (a === "menu") this._toggleMenu();
    else if (a === "tab") {
      s.sharing = null; s.tab = el.dataset.v; s.editing = null; s.imp = null; s.adding = false; s.cmp = ""; s.impMsg = ""; this._render(); window.scrollTo(0, 0);
      if (s.tab === "mixes") this._reloadMixes(); // the list may have changed since the page was loaded
    }
    else if (a === "more") { s.tab = "more"; s.editing = null; s.headDraft = null; this._render(); window.scrollTo(0, 0); }
    else if (a === "moreItem") { s.tab = el.dataset.v; s.editing = null; s.imp = null; s.gd = null; s.impMsg = ""; s.headDraft = null; this._render(); window.scrollTo(0, 0); if (s.tab === "stats") this._loadStats(); if (s.tab === "shopping") this._loadShopping(); if (s.tab === "bag") this._loadBag(); s.slMsg = ""; s.td = null; s.tplMsg = ""; s.bk = null; }
    else if (a === "tobMixes") { s.mixTob = [id]; s.mixQ = ""; s.onlyFav = false; s.tab = "mixes"; s.editing = null; this._render(); window.scrollTo(0, 0); }
    else if (a === "tobFilterDel") { s.mixTob = s.mixTob.filter((x) => x !== id); this._render(); }
    else if (a === "tobFilterClear") { s.mixTob = []; this._render(); }
    else if (a === "diaryToggle") { s.dOpen[el.dataset.k] = !s.dOpen[el.dataset.k]; if (s.dOpen[el.dataset.k] && !s.dd[el.dataset.k]) s.dd[el.dataset.k] = this._diaryDraft(); this._render(); }
    else if (a === "dchip") { const d = (s.dd[el.dataset.k] ||= this._diaryDraft()); d[el.dataset.f] = d[el.dataset.f] === el.dataset.v ? "" : el.dataset.v; this._render(); }
    else if (a === "stepAdd") { const d = (s.dd[el.dataset.k] ||= this._diaryDraft()); ((d[el.dataset.p] ||= {}).steps ||= [{}]).push({}); this._render(); }
    else if (a === "stepDel") { const d = s.dd[el.dataset.k]; if (d && d[el.dataset.p]?.steps) { d[el.dataset.p].steps.splice(Number(el.dataset.i), 1); this._render(); } }
    else if (a === "diaryAdd") this._diaryAdd(el.dataset.k);
    else if (a === "diaryDel") this._diaryDel(el.dataset.k, el.dataset.ts);
    else if (a === "statsRange") { s.statsRange = el.dataset.v; this._loadStats(); }
    else if (a === "slAdd") this._shopAdd(id);
    else if (a === "bagClear") { s.bag = { ...(s.bag || {}), bowls: {} }; this._loadBag(); }
    else if (a === "bagCopy") this._bagCopy();
    else if (a === "tplNew") { s.td = this._tplDraft(null); s.tplMsg = ""; this._render(); }
    else if (a === "tplEdit" || a === "tplCopy") { const x = s.data.templates.find((y) => y.id === id); if (x) { s.td = this._tplDraft(x, a === "tplCopy"); s.tplMsg = ""; this._render(); window.scrollTo(0, 0); } }
    else if (a === "tplDel") this._tplDelete(id);
    else if (a === "tplSave") this._tplSave();
    else if (a === "tplCancel") { s.td = null; s.tplMsg = ""; this._render(); }
    else if (a === "tplAdd") { s.td.slots.push({ role: "partner", families: [], optional: false }); this._render(); }
    else if (a === "tplSlotDel") { s.td.slots.splice(Number(el.dataset.i), 1); this._render(); }
    else if (a === "tplFam") { const f = s.td.slots[Number(el.dataset.i)].families, v = el.dataset.v; if (f.includes(v)) f.splice(f.indexOf(v), 1); else f.push(v); s.tplMsg = ""; this._render(); }
    else if (a === "tplFromMix") this._tplFromMix();
    else if (a === "bkSave") this._bkSave();
    else if (a === "bkPick") this.shadowRoot.getElementById("bkfile")?.click();
    else if (a === "bkGo") this._bkRestore();
    else if (a === "bkCancel") { s.bk = null; this._render(); }
    else if (a === "shareMix") this._share(el.dataset.k);
    else if (a === "shClose") { s.sharing = null; this._render(); }
    else if (a === "shCopyText" || a === "shCopyCode") this._copy(a === "shCopyText" ? s.sharing.text : s.sharing.code);
    else if (a === "shDownload") this._download(s.sharing);
    else if (a === "shPick") this.shadowRoot.getElementById("shfile")?.click();
    else if (a === "shRead") this._shRead();
    else if (a === "shSave") this._shSave(el.dataset.v === "add");
    else if (a === "shCancel") { s.shPrev = null; s.shText = ""; s.shMsg = ""; this._render(); }
    else if (a === "subFind") this._findSubs(el.dataset.k, id);
    else if (a === "subSwap") this._swapIn(el.dataset.k, el.dataset.m, id);
    else if (a === "add") { if (!s.selected.includes(id) && s.selected.length < 6) { s.selected.push(id); s.shares = null; s.matchMsg = ""; s.usedTemplate = ""; this._refresh(); } }
    else if (a === "remove") { const at = s.selected.indexOf(id), now = s.shares || s.mix?.shares; s.shares = at >= 0 && now && now.length === s.selected.length ? dropShare(now, at) : null; s.selected = s.selected.filter((x) => x !== id); s.discAsk = ""; s.matchMsg = ""; s.usedTemplate = ""; this._refresh(); }
    else if (a === "clear") { s.vd = null; s.varKey = ""; s.selected = []; s.shares = null; s.matchMsg = ""; s.usedTemplate = ""; this._refresh(); }
    else if (a === "match") this._match();
    else if (a === "resetShares") { s.shares = s.mix ? [...s.mix.shares] : null; this._refresh(); }
    else if (a === "markAll" || a === "markNone") this._markAll(a === "markAll");
    else if (a === "edit" || a === "fixPack") { s.editBack = a === "fixPack" && s.tab !== "shelf" ? s.tab : ""; if (a === "fixPack") s.tab = "shelf"; s.editing = this._editState(this._by[id]); s.hist = null; s.editY = a === "edit" ? window.scrollY : null; this._render(); if (a === "edit") window.scrollTo(0, 0); if (a === "fixPack") this.shadowRoot.getElementById("packh")?.scrollIntoView({ block: "center" }); this._loadHist(id); }
    else if (a === "new") { s.editBack = ""; s.editing = { shelf: el.dataset.v === "shelf", id: null, brand: "", name: el.dataset.v === "shelf" ? s.f.add.q.trim().slice(0, 80) : "", notes: [], base: "virginia", strength: "", origin: "", own: true }; this._render(); window.scrollTo(0, 0); }
    else if (a === "cancel") { this._editDone(); this._render(); }
    else if (a === "addRound") { if (s.rounds.length < 8) { const h = this._head(s.rounds[0].headId); s.rounds.push({ headId: h ? h.id : null, count: s.rounds[0].count, g: s.rounds[0].g }); this._refresh(); } }
    else if (a === "delRound") { s.rounds.splice(Number(el.dataset.i), 1); this._syncTotal(); this._refresh(); }
    else if (a === "roundsToggle") { s.roundsOpen = !(s.roundsOpen || s.rounds.length > 1 || s.headsEdit); s.headsEdit = s.roundsOpen && s.headsEdit; this._render(); }
    else if (a === "card") { s.cardOpen = s.cardOpen === id ? "" : id; this._render(); this.shadowRoot.querySelector(".tcard.open")?.scrollIntoView({ block: "nearest" }); }
    else if (a === "srcToggle") { s.srcOpen = !s.srcOpen; this._render(); }
    else if (a === "quick") this._quick(el.dataset.v);
    else if (a === "setView") this._setView(el.dataset.v);
    else if (a === "wishDel") this._wishSet(el.dataset.f, this._wishList(el.dataset.f).filter((x) => x !== el.dataset.v));
    else if (a === "guestHere") { const g = s.today.guests; s.today.guests = g.includes(id) ? g.filter((x) => x !== id) : [...g, id]; s.matchMsg = ""; this._saveToday(); this._refresh(); }
    else if (a === "guestNew") { s.gd = { id: "", name: "", likes: [], dislikes: [] }; s.gMsg = ""; this._render(); this.shadowRoot.getElementById("gname")?.focus(); }
    else if (a === "guestEdit") { const g = s.data.guests.find((x) => x.id === id); if (g) { s.gd = { ...g, likes: [...g.likes], dislikes: [...g.dislikes] }; s.gMsg = ""; this._render(); window.scrollTo(0, 0); } }
    else if (a === "guestCancel") { s.gd = null; this._render(); }
    else if (a === "guestSave") this._guestSave();
    else if (a === "guestDel") this._guestDelete(id);
    else if (a === "varTry") this._varStart(el.dataset.k);
    else if (a === "varSave") this._draftSave().then((ok) => { if (ok) this._load(); });
    else if (a === "varStop") { const of = s.vd?.of; s.vd = null; this._openMix(of); }
    else if (a === "cmp") { s.cmp = el.dataset.k; this._render(); window.scrollTo(0, 0); }
    else if (a === "cmpClose") { s.cmp = ""; this._render(); window.scrollTo(0, 0); }
    else if (a === "headsToggle") { s.headsEdit = !s.headsEdit; s.headDraft = null; s.headMsg = ""; this._render(); }
    else if (a === "headNew") { s.headDraft = { id: null, name: "", grams: 12, count: 1, default: !(s.data.heads || []).length }; this._render(); }
    else if (a === "headEdit") { const h = this._head(id); if (h) { s.headDraft = { ...h }; this._render(); } }
    else if (a === "headCancel") { s.headDraft = null; this._render(); }
    else if (a === "headSave") this._headSave();
    else if (a === "headDel") { if (window.confirm(this._t.headDelAsk.replace("{x}", this._head(id)?.name || ""))) this._headDelete(id); }
    else if (a === "usedUp") this._usedUp(id);
    else if (a === "opened") this._opened(id);
    else if (a === "takeGrams") this._takeGrams();
    else if (a === "undoTake") this._undoTake(el.dataset.v);
    else if (a === "discardUndo") this._discardUndo();
    else if (a === "discardOnly") this._discard(true);
    else if (a === "discardStop") { s.discAsk = ""; this._render(); }
    else if (a === "note") {
      const k = el.dataset.k, n = s.editing.notes;
      s.editing.notes = n.includes(k) ? n.filter((x) => x !== k) : [...n, k];
      this._render();
    }
    else if (a === "famToggle") { const f = (s.editing.fams ||= []), v = el.dataset.v; s.editing.fams = f.includes(v) ? f.filter((x) => x !== v) : [...f, v]; this._render(); }
    else if (a === "save") this._save();
    else if (a === "delete") this._delete();
    else if (a === "area") this._setAreas(el.dataset.id);
    else if (a === "pick") this._pickAction(el);
    else if (a === "rate" || a === "fav") this._rateClick(el);
    else if (a === "discard") this._discard();
    else if (a === "discardClose") this._discard("close");
    else if (a === "mixed") this._saveMix(s.selected, { mixed: true }, s.shares, this._amount());
    else if (a === "keepMix") { if (el.dataset.k) this._keepMix(el.dataset.k); else this._saveMix(s.selected, {}, s.shares, this._amount()); }
    else if (a === "sugAll") { s.sugAll = true; this._render(); }
    else if (a === "openMix") this._openMix(el.dataset.k);
    else if (a === "delMix") {
      const m = (s.data.mixes || []).find((x) => x.key === el.dataset.k);
      if (m && (this._pristine(m) || window.confirm(this._t.mxDelAsk.replace("{x}", this._mixName(m))))) this._change("mix_delete", { key: m.key }, () => this._reloadMixes());
    }
    else if (a === "expList") this._exportList(el.dataset.v);
    else if (a === "put") { s.adding = true; s.addMsg = ""; s.f.add = this._loadFilters().add; this._render(); window.scrollTo(0, 0); this.shadowRoot.getElementById("pq-add")?.focus(); }
    else if (a === "putGo") this._putOnShelf(id);
    else if (a === "putClose") { s.adding = false; this._render(); window.scrollTo(0, 0); }
    else if (a === "openLarder") { history.pushState(null, "", "/larder"); window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } })); }
    else if (a === "qrMake") this._qrMake(el.dataset.v);
    else if (a === "qrShare" || a === "qrSave") this._qrOut(a === "qrShare");
    else if (a === "scanPick") this.shadowRoot.getElementById("scanfile")?.click();
    else if (a === "scanLive") this._scanLive();
    else if (a === "impPick") { s.impMode = el.dataset.v; this.shadowRoot.getElementById("impfile")?.click(); }
    else if (a === "impCancel") { s.imp = null; this._render(); }
    else if (a === "impAll" || a === "impNone") this._impSelect(el.dataset.v, a === "impAll");
    else if (a === "impMore") { s.imp.limit += 150; this._render(); }
    else if (a === "impApply") this._impApply();
  }

  _keyIds(key) {
    const m = (this._s.data.mixes || []).find((x) => x.key === key);
    return m ? m.ids : key === this._curKey() ? this._s.selected : [];
  }

  // ---- head and pod profiles, rounds of a session ----
  _head(id) { return (this._s.data.heads || []).find((h) => h.id === id) || null; }

  // the amount of the first round is what a single mix uses (and what gets saved with a mix)
  _syncTotal() {
    const s = this._s;
    if (!s.rounds.length) s.rounds = [{ headId: null, count: 1, g: 20 }];
    s.total = s.rounds[0].g;
  }

  _setTotal(g) {
    this._s.rounds = [{ headId: null, count: 1, g: Math.max(1, Math.min(500, Number(g) || 20)) }];
    this._syncTotal();
  }

  // first start: the default profile is used; later changes of the list keep the rounds consistent
  _initHeads() {
    const s = this._s;
    if (!this._headsInit) {
      this._headsInit = true;
      const d = (s.data.heads || []).find((h) => h.default);
      if (d) s.rounds = [{ headId: d.id, count: d.count, g: roundGrams(d, d.count) }];
    }
    this._fixRounds();
  }

  _fixRounds() {
    const s = this._s;
    for (const r of s.rounds) {
      if (!r.headId) continue;
      const h = this._head(r.headId);
      if (h) r.g = roundGrams(h, r.count);
      else r.headId = null; // the profile is gone: the amount stays as a own amount
    }
    this._syncTotal();
  }

  _roundChange(t) {
    const s = this._s, r = s.rounds[Number(t.dataset.i)];
    if (!r) return;
    if (t.dataset.a === "rhead") {
      const h = this._head(t.value);
      r.headId = h ? h.id : null;
      if (h) { r.count = h.count; r.g = roundGrams(h, r.count); }
    } else if (t.dataset.a === "rcount") {
      r.count = Math.max(1, Math.min(10, Math.round(Number(t.value) || 1)));
      const h = this._head(r.headId);
      if (h) r.g = roundGrams(h, r.count);
    } else {
      r.g = Math.max(1, Math.min(500, Number(t.value) || 20));
      r.headId = null; // typed by hand: an own amount
    }
    this._syncTotal();
    this._refresh();
  }

  _draftChange(t) {
    const d = this._s.headDraft;
    if (!d) return;
    if (t.dataset.f === "grams") d.grams = Math.max(0.5, Math.min(200, Number(t.value) || 12));
    else if (t.dataset.f === "count") d.count = Math.max(1, Math.min(10, Math.round(Number(t.value) || 1)));
    else if (t.dataset.f === "default") d.default = t.checked;
    this._render();
  }

  async _headSave() {
    const s = this._s, d = s.headDraft;
    if (!d || !String(d.name || "").trim()) return;
    try {
      const r = await this._ws("head_save", {
        ...(d.id ? { head_id: d.id } : {}), name: d.name, grams: d.grams, count: d.count, default: !!d.default,
      });
      s.data.heads = r.heads;
      s.headDraft = null;
      this._fixRounds();
      this._refresh();
    } catch { s.headMsg = this._t.saveErr; this._render(); }
  }

  async _headDelete(id) {
    const s = this._s;
    try {
      const r = await this._ws("head_delete", { head_id: id });
      s.data.heads = r.heads;
      s.headDraft = null;
      this._fixRounds();
      this._refresh();
    } catch { s.headMsg = this._t.saveErr; this._render(); }
  }

  // one line per round: profile, count, grams
  _roundRows() {
    const s = this._s, t = this._t, heads = s.data.heads || [], many = s.rounds.length > 1;
    const rows = s.rounds.map((r, i) => {
      const opts = [`<option value="">${esc(t.headCustom)}</option>`, ...heads.map((h) => `<option value="${esc(h.id)}" ${h.id === r.headId ? "selected" : ""}>${esc(h.name)} · ${esc(h.grams)} ${esc(t.g)}</option>`)].join("");
      return `<div class="row" style="margin:8px 0 0">
        ${many ? `<span class="muted">${esc(t.roundN)} ${i + 1}</span>` : ""}
        ${i > 0 ? `<button class="btn sec" data-a="delRound" data-i="${i}" title="${esc(t.roundDel)}" aria-label="${esc(t.roundDel)}"><ha-icon icon="mdi:close"></ha-icon></button>` : ""}
        ${heads.length ? `<select data-a="rhead" data-i="${i}" aria-label="${esc(t.headsTitle)}">${opts}</select>` : ""}
        ${r.headId ? `<label class="muted">${esc(t.headCount)} <input type="number" min="1" max="10" step="1" data-a="rcount" data-i="${i}" value="${esc(r.count)}"></label>` : ""}
        <label>${esc(many ? t.roundGrams : t.grams)} <input type="number" min="1" max="500" step="1" data-a="rg" data-i="${i}" value="${esc(r.g)}"></label>
      </div>`;
    }).join("");
    const total = many ? `<p class="muted" style="margin:8px 0 0"><b>${esc(t.roundsTotal)}: ${esc(sessionGrams(s.rounds))} ${esc(t.g)}</b> · ${s.rounds.length} ${esc(t.roundsWord)}. ${esc(t.sessionHint)}</p>` : "";
    return rows + total;
  }

  _headsEditor(bare = false) {
    const s = this._s, t = this._t, heads = s.data.heads || [], d = s.headDraft;
    const list = heads.length ? heads.map((h) => `<div class="item"><div class="main"><div class="t">${esc(h.name)}${h.default ? ` <span class="chip">${esc(t.headDefaultSet)}</span>` : ""}</div>
        <div class="b">${esc(h.grams)} ${esc(t.g)} × ${esc(h.count)}</div></div>
        <div class="act"><button class="btn sec" data-a="headEdit" data-id="${esc(h.id)}"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.edit)}</button>
        <button class="btn danger" data-a="headDel" data-id="${esc(h.id)}" title="${esc(t.del)}" aria-label="${esc(t.del)}"><ha-icon icon="mdi:delete-outline"></ha-icon></button></div></div>`).join("")
      : `<p class="muted">${esc(t.headsNone)}</p>`;
    const form = d ? `<div style="margin-top:10px"><div class="row">
        <label class="muted">${esc(t.headName)} <input type="text" data-a="hdraft" data-f="name" maxlength="40" value="${esc(d.name)}"></label>
        <label class="muted">${esc(t.headGrams)} <input type="number" min="0.5" max="200" step="0.5" data-a="hdraft" data-f="grams" value="${esc(d.grams)}"></label>
        <label class="muted">${esc(t.headCount)} <input type="number" min="1" max="10" step="1" data-a="hdraft" data-f="count" value="${esc(d.count)}"></label>
        <label class="muted"><input type="checkbox" data-a="hdraft" data-f="default" ${d.default ? "checked" : ""}> ${esc(t.headDefault)}</label></div>
        <div class="row" style="margin-top:8px"><button class="btn" data-a="headSave"><ha-icon icon="mdi:check"></ha-icon>${esc(t.save)}</button>
        <button class="btn sec" data-a="headCancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>`
      : `<div class="row" style="margin-top:8px"><button class="btn" data-a="headNew"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.headNew)}</button></div>`;
    return `<div ${bare ? "" : 'style="margin-top:12px;padding-top:10px;border-top:1px solid var(--mx-line)"'}>${bare ? "" : `<h3 style="margin:0 0 4px">${esc(t.headsTitle)}</h3>`}
      <p class="muted" style="margin:0 0 6px">${esc(t.headsHint)}</p>${s.headMsg ? `<div class="warn">${esc(s.headMsg)}</div>` : ""}${list}${form}</div>`;
  }

  _rateClick(el) {
    const s = this._s, key = el.dataset.k, ids = this._keyIds(key);
    if (ids.length < 2) return;
    const cur = (s.data.mixes || []).find((x) => x.key === key);
    const fromMixer = key === this._curKey();
    const patch = el.dataset.a === "fav" ? { favorite: !cur?.favorite } : { rating: cur?.rating === Number(el.dataset.n) ? 0 : Number(el.dataset.n) };
    this._saveMix(fromMixer ? s.selected : ids, patch, fromMixer ? s.shares : null, fromMixer ? this._amount() : null, key);
  }

  // only the mixes and what depends on them: Larder is not asked, the tobaccos stay as they are
  async _fetchMixes() { Object.assign(this._s.data, await this._ws("mixes")); }
  async _reloadMixes() {
    try { await this._fetchMixes(); } catch { return; } // the list stays as it was
    this._render();
  }

  // something could not be saved: Home Assistant shows it at the bottom of the page
  _failed(err) {
    this.dispatchEvent(new CustomEvent("hass-notification", { bubbles: true, composed: true, detail: { message: `${this._t.saveErr} ${err?.message || ""}`.trim() } }));
  }
  // save, then read again what is there; says so when it did not work
  async _change(type, extra, then = () => this._load()) {
    try { await this._ws(type, extra); } catch (err) { this._failed(err); await then(); return false; }
    await then();
    return true;
  }

  // ---- stand-ins for a tobacco of a saved mix that is missing ----
  async _findSubs(key, missing) {
    const s = this._s, m = (s.data.mixes || []).find((x) => x.key === key);
    if (!m) return;
    s.subs[`${key}:${missing}`] = "loading";
    this._render();
    try {
      const r = await this._ws("substitutes", { ids: m.ids, missing, ...this._wishes() });
      s.subs[`${key}:${missing}`] = r.substitutes;
    } catch { s.subs[`${key}:${missing}`] = []; }
    this._render();
  }

  // open the mix in the mixer with the stand-in at the place of the missing tobacco; shares and grams stay
  _swapIn(key, missing, sub) {
    const s = this._s, m = (s.data.mixes || []).find((x) => x.key === key);
    if (!m || !m.ids.includes(missing) || !this._by[sub] || m.ids.includes(sub)) return;
    s.vd = null; s.varKey = "";
    s.selected = m.ids.map((x) => (x === missing ? sub : x));
    s.shares = m.shares ? [...m.shares] : null;
    if (m.total_g) this._setTotal(m.total_g);
    s.tab = "mix"; s.matchMsg = this._t.subOpened; s.usedTemplate = "";
    this._refresh();
  }

  _onInput(e) {
    const id = e.target.id, s = this._s;
    if (id === "gname") { if (s.gd) s.gd.name = e.target.value; }
    else if (id.startsWith("pq-")) {
      const f = s.f[id.slice(3)]; f.q = e.target.value; f.limit = 60; this._render(id);
    }
    else if (e.target.dataset.a === "slide") this._slide(e.target);
    else if (e.target.dataset.a === "hdraft" && e.target.dataset.f === "name") { if (s.headDraft) s.headDraft.name = e.target.value; }
    else if (id === "tplname") { if (s.td) s.td.name = e.target.value; }
    else if (id === "ebrand") s.editing.brand = e.target.value;
    else if (id === "ename") s.editing.name = e.target.value;
    else if (id === "nq") { s.editing.nq = e.target.value; this._render("nq"); }
    else if (id === "eorigin") s.editing.origin = e.target.value;
    else if (id === "mq") { s.mixQ = e.target.value; this._render("mq"); }
    else if (id === "shin") s.shText = e.target.value;
    else if (e.target.dataset.a === "dfield") this._setPath((s.dd[e.target.dataset.k] ||= this._diaryDraft()), e.target.dataset.f, e.target.value);
    else if (id === "iq") { s.imp.q = e.target.value; s.imp.limit = 150; this._render("iq"); }
  }

  _onChange(e) {
    const t = e.target, s = this._s;
    if (t.dataset.a === "rhead" || t.dataset.a === "rcount" || t.dataset.a === "rg") this._roundChange(t);
    else if (t.dataset.a === "hdraft") this._draftChange(t);
    else if (t.dataset.a === "wishAdd") { if (t.value) this._wishSet(t.dataset.f, [...this._wishList(t.dataset.f), t.value]); }
    else if (t.id === "size") { s.size = Number(t.value); }
    else if (t.id === "tkstrict") { s.strict = t.checked; }
    else if (t.id === "tkdiary") { s.tkDiary = t.checked; this._keep("diary", t.checked); }
    else if (t.id === "useup") { s.useUp = t.checked; this._keep("useup", t.checked); }
    else if (t.id === "todolist") this._setTodo(t.value);
    else if (t.dataset.a === "bagN") { const n = Math.max(0, Math.min(99, Math.round(Number(t.value)) || 0)); s.bag.bowls = { ...s.bag.bowls, [t.dataset.k]: n }; this._loadBag(); }
    else if (t.id === "bagg") { const g = Number(t.value); if (g >= 1 && g <= 500) { s.bag.bowl_g = g; this._loadBag(); } }
    else if (t.id === "lowg") {
      const v = Math.max(1, Math.min(1000, Number(t.value) || 20));
      this._change("set_source", { low_g: v });
    }
    else if (t.id === "packg") {
      const v = Math.max(1, Math.min(5000, Number(t.value) || 200));
      this._change("set_source", { pack_g: v });
    }
    else if (t.id === "bkfile") this._bkFile(t.files?.[0]);
    else if (t.id === "tpldir") { s.td.direction = t.value; }
    else if (t.dataset.a === "tplrole") { s.td.slots[Number(t.dataset.i)].role = t.value; this._render(); }
    else if (t.dataset.a === "tplopt") { s.td.slots[Number(t.dataset.i)].optional = t.checked; }
    else if (t.id === "tpl") { s.template = t.value; this._render(); }
    else if (t.id === "onlyfav") { s.onlyFav = t.checked; this._render(); }
    else if (t.id === "mname" && s.vd) s.vd.name = t.value;
    else if (t.id === "mname" || t.id === "mnote") {
      const m = this._mixEntry(s.selected);
      if ((m?.[t.id === "mname" ? "name" : "note"] || "") !== t.value.trim() && s.selected.length >= 2) {
        this._saveMix(s.selected, { [t.id === "mname" ? "name" : "note"]: t.value }, s.shares, this._amount());
      }
    }
    else if (t.id === "only") { s.onlyShelf = t.checked; this._refresh(); }
    else if (t.dataset.a === "slide") { this._slide(t); this._slideEnd(); }
    else if (t.dataset.a === "share") {
      const v = Math.max(0, Math.min(100, Number(t.value) || 0));
      if (!s.shares) return;
      s.shares = rebalanceShares(s.shares, Number(t.dataset.i), v);
      this._refresh();
    }
    else if (t.dataset.a === "pf") this._pickChange(t);
    else if (t.dataset.a === "owned") this._setOwned([t.dataset.id], t.checked);
    else if (t.id === "ebase") s.editing.base = t.value;
    else if (t.id === "estrength") s.editing.strength = t.value;
    else if (t.id === "usel") this._change("set_source", { use_larder: t.checked });
    else if (t.id === "impfile") this._impLoad(t.files?.[0]);
    else if (t.id === "shfile") this._shFile(t.files?.[0]);
    else if (t.id === "scanfile") this._scanFile(t.files?.[0]);
    else if (t.id === "mixtob") { if (t.value && !s.mixTob.includes(t.value)) s.mixTob.push(t.value); this._render(); }
    else if (t.dataset.a === "extra") this._extraSave(t);
    else if (t.dataset.a === "impsel") {
      if (t.checked) s.imp.sel.add(t.dataset.key); else s.imp.sel.delete(t.dataset.key);
      this._render();
    }
  }

  async _impLoad(file) {
    if (!file) return;
    const s = this._s;
    let items;
    try {
      items = parseImport(await file.text(), file.name).filter((x) => x.name);
      if (!items.length) throw new Error("empty");
    } catch { s.imp = { error: this._t.impBad }; this._render(); return; }
    s.imp = { loading: true, file: file.name };
    this._render();
    try {
      if (s.impMode === "shelf") {
        const p = await this._ws("shelf_import", { items });
        const plan = [...p.put.map((x) => ({ ...x, status: "put" })), ...p.unknown.map((x) => ({ ...x, status: "new" }))];
        s.imp = { shelf: true, items, skipped: items.filter((x) => /^(no|nein|false|0|n)$/i.test(String(x.on_stock ?? ""))).length, file: file.name, plan, there: p.there.length, sel: new Set(p.put.map((x) => x.key)), q: "", limit: 150 };
        this._render();
        return;
      }
      const r = await this._ws("import_preview", { items });
      const sel = new Set(r.items.filter((x) => x.status === "new" && x.notes.length).map((x) => x.key));
      s.imp = { file: file.name, plan: r.items, counts: r.counts, sel, q: "", limit: 150 };
    } catch { s.imp = { error: this._t.impBad }; }
    this._render();
  }

  _impVisible(status) {
    const imp = this._s.imp, q = imp.q.trim().toLowerCase();
    return imp.plan.filter((x) => x.status === status && (!q || `${x.brand} ${x.name}`.toLowerCase().includes(q)));
  }

  _impSelect(status, on) {
    const imp = this._s.imp;
    for (const x of this._impVisible(status)) { if (on) imp.sel.add(x.key); else imp.sel.delete(x.key); }
    this._render();
  }

  async _impApply() {
    const imp = this._s.imp;
    if (imp.shelf) {
      if (!imp.sel.size) return;
      try {
        const r = await this._ws("shelf_import", { items: imp.items, apply: [...imp.sel] });
        this._s.imp = null;
        this._s.impMsg = this._t.siDone.replace("{a}", r.put + r.created).replace("{b}", r.created);
        await this._load();
      } catch { this._s.imp = { error: this._t.errorLoad }; this._render(); }
      return;
    }
    const items = imp.plan.filter((x) => imp.sel.has(x.key)).map((x) => ({ brand: x.brand, name: x.name, notes: x.notes, base: x.base, strength: x.strength, origin: x.origin, ...(x.on_stock === true ? { on_stock: true } : {}) }));
    if (!items.length) return;
    try {
      const r = await this._ws("import_apply", { items });
      this._s.imp = null; this._s.tab = "kinds";
      this._s.impMsg = `${this._t.impDone}: ${r.added} ${this._t.impAdded}, ${r.updated} ${this._t.impUpdated}`;
      await this._load();
    } catch { this._s.imp = { error: this._t.errorLoad }; this._render(); }
  }

  _openMix(key) {
    const s = this._s, m = (s.data.mixes || []).find((x) => x.key === key);
    if (!m) return;
    s.vd = null; s.varKey = m.variant ? m.key : "";
    s.selected = [...m.ids]; s.shares = m.shares ? [...m.shares] : null;
    if (m.total_g) this._setTotal(m.total_g);
    s.tab = "mix"; s.matchMsg = ""; s.sharing = null;
    this._refresh();
    window.scrollTo(0, 0);
  }
  _usedText(m) { return esc(!m.count ? this._t.used0 : m.count === 1 ? this._t.used1 : `${m.count} ${this._t.mxUsed}`); }
  // all rounds together
  _amount() { return sessionGrams(this._s.rounds) || this._s.total; }
  _pristine(m) { return !!m && !!m.suggested && !this._booking(m.key); }

  // Every mix from Mix and Match is remembered at once as a suggestion; "Discard mix" deletes it and keeps only the base tobacco.
  async _discard(sure = false) {
    const s = this._s;
    let m = this._mixEntry(s.selected);
    // deducted in Larder a moment ago: ask what happens to the grams (an old booking was really smoked)
    const b = this._booking(this._curKey());
    if (!sure && b && this._hoursAgo(b.ts) < 24) { s.discAsk = b.id; this._render(); return; }
    // a mix with a name, stars, a note or a diary is worth a question
    if (!sure && m && !this._pristine(m)) { s.discAsk = "keep"; this._render(); return; }
    s.discAsk = "";
    if (sure === "close") m = null;
    const base = s.base && s.selected.includes(s.base) ? s.base : s.selected[0];
    try {
      if (m) await this._ws("mix_delete", { key: m.key });
      await this._fetchMixes();
    } catch (err) { this._failed(err); }
    s.varKey = ""; s.vd = null; s.selected = base ? [base] : []; s.shares = null; s.subs = {};
    await this._refresh();
  }

  // small switches that only matter in this browser
  _keep(name, on) { try { localStorage.setItem(`hookah_mixer_${name}`, on ? "1" : ""); } catch { /* storage is optional */ } }
  _kept(name) { try { return localStorage.getItem(`hookah_mixer_${name}`) === "1"; } catch { return false; } }

  async _match() {
    const s = this._s;
    try {
      const r = await this._ws("mix_and_match", {
        ...(s.template ? { template: s.template } : { size: s.size }),
        ...(s.selected[0] ? { start: s.selected[0] } : {}),
        ...(s.useUp ? { use_up: true } : {}), ...this._wishes(),
      });
      if (!r.mix) { s.matchMsg = this._noMatchText(); this._render(); return; }
      s.vd = null; s.varKey = "";
      s.matchMsg = "";
      s.usedTemplate = r.template || "";
      s.why = { key: this._mixKey(r.mix.ids), list: r.use_up || [] };
      s.base = s.selected[0] || r.mix.ids[0];
      s.selected = r.mix.ids; s.shares = r.mix.shares;
      await this._refresh();
      if (s.selected.length >= 2) {
        await this._saveMix(s.selected, { suggested: true }, s.shares, this._amount());
      }
    } catch { s.matchMsg = this._t.errorLoad; this._render(); }
  }

  async _setAreas(id) {
    const cur = new Set(this._s.data.larder.selected);
    if (id === "") cur.clear(); else if (cur.has(id)) cur.delete(id); else cur.add(id);
    await this._change("set_source", { areas: [...cur] });
  }

  // chips for the Larder places: an area, and below it its compartments (shelf, bag, ...)
  _placeChips() {
    const L = this._s.data.larder, t = this._t;
    if (L.status !== "ok" || !L.areas.length) return "";
    const on = (id) => (L.selected.includes(id) ? "on" : "");
    const rows = L.areas.map((a) => `<div class="row" style="margin-top:4px">
        <span class="chip pick ${on(a.area_id)}" data-a="area" data-id="${esc(a.area_id)}">${esc(a.name)}</span>
        ${a.compartments.map((c) => `<span class="chip pick ${on(`${a.area_id}|${c}`)}" data-a="area" data-id="${esc(`${a.area_id}|${c}`)}">↳ ${esc(c)}</span>`).join("")}</div>`).join("");
    return `<div style="margin-top:8px"><div class="row"><span class="muted">${esc(t.srcPlaces)}:</span>
        <span class="chip pick ${L.selected.length ? "" : "on"}" data-a="area" data-id="">${esc(t.srcAll)}</span></div>${rows}
      <p class="muted" style="margin:6px 0 0">${esc(t.srcHint)}${this._s.data.tobaccos.some((x) => x.stock_estimate) ? " " + esc(t.srcPlaceHint) : ""}</p></div>`;
  }

  _sourceCard() {
    const L = this._s.data.larder, t = this._t;
    const status = L.status === "ok" ? t.srcOk : L.status === "unavailable" ? t.srcUnavailable : L.status === "missing" ? t.srcMissing : t.srcOff;
    const chips = this._placeChips();
    const gaps = L.no_grams.length ? `<div class="warn">${esc(t.srcNoGrams)} ${esc(L.no_grams.map((id) => this._label(id)).join(", "))} ${esc(t.srcNoGramsTail)}</div>` : "";
    const fresh = L.new ? `<div class="muted" style="margin-top:6px">${L.new} ${esc(t.srcNew)}. ${esc(t.srcNewHint)}</div>` : "";
    return `<div class="card"><div class="row sp"><h2>${esc(t.srcTitle)}</h2>
        <label class="muted"><input type="checkbox" id="usel" ${L.enabled ? "checked" : ""}> ${esc(t.srcLarder)}</label></div>
      <div class="muted ${L.status === "unavailable" ? "err" : ""}">${esc(status)}</div>${chips}${gaps}${fresh}
      ${L.status === "ok" ? `<label class="muted" style="display:block;margin-top:8px">${esc(t.lowSet)} <input type="number" id="lowg" min="1" max="1000" step="1" style="width:70px" value="${esc(L.low_g)}"> ${esc(t.g)}</label><label class="muted" style="display:block;margin-top:8px">${esc(t.packSet)} <input type="number" id="packg" min="1" max="5000" step="1" style="width:70px" value="${esc(L.pack_g)}"> ${esc(t.g)}</label><p class="muted" style="margin:4px 0 0">${esc(t.packHint)}</p>${Object.values(this._s.data.products || {}).some((p) => p.min_g || p.min_packs) ? `<p class="muted" style="margin:4px 0 0">${esc(t.minHint)}</p>` : ""}` : ""}</div>`;
  }

  async _setOwned(ids, owned) {
    await this._change("set_owned", { ids, owned });
  }

  _markAll(owned) {
    // everything the list of kinds shows right now (search, brand and filters apply)
    const ids = this._pickFilter(this._s.data.tobaccos, "kinds").filter((t) => t.owned !== owned).map((t) => t.id);
    if (!ids.length || !window.confirm(this._t[owned ? "markAllQ" : "markNoneQ"].replace("{n}", ids.length))) return;
    this._setOwned(ids, owned);
  }

  // ---- statistics, history, sharing ----
  _date(ts) {
    const d = new Date(ts);
    return Number.isNaN(d.getTime()) ? "" : d.toLocaleDateString(this._lang === "de" ? "de-DE" : undefined, { day: "numeric", month: "short", year: "numeric" });
  }

  async _loadStats() {
    const s = this._s;
    try { s.stats = await this._ws("stats", { range: s.statsRange }); } catch { s.stats = null; }
    this._render();
  }

  async _loadHist(id) {
    const s = this._s;
    try { s.hist = (await this._ws("events", { tobacco_id: id, limit: 10 })).events; } catch { s.hist = []; }
    if (s.editing && s.editing.id === id) this._render();
  }

  _histHtml() {
    const s = this._s, t = this._t;
    if (!s.editing || !s.editing.id || !Array.isArray(s.hist)) return "";
    const rows = s.hist.map((e) => `<div class="hist">${esc(this._date(e.ts))} · ${esc(t["hist_" + e.kind] || e.kind)}</div>`).join("");
    return `<h2 style="margin-top:14px">${esc(t.histTitle)}</h2>${rows || `<p class="muted">${esc(t.histNone)}</p>`}`;
  }

  _renderStats() {
    const s = this._s, t = this._t, st = s.stats;
    const chips = ["30d", "year", "all"].map((r) => `<span class="chip pick ${s.statsRange === r ? "on" : ""}" data-a="statsRange" data-v="${r}">${esc(t["rng" + { "30d": "30d", year: "Year", all: "All" }[r]])}</span>`).join("");
    let body = `<p class="muted">…</p>`;
    if (st) {
      const list = (title, rows) => rows.length ? `<h3 style="margin:12px 0 4px">${esc(title)}</h3>${rows.join("")}` : "";
      const line = (name, extra) => `<div class="statrow"><span class="n">${esc(name)}</span><span class="muted">${esc(extra)}</span></div>`;
      const tot = st.totals;
      body = tot.mixes || tot.shelf ? `<p>${esc(t.stTotals.replace("{m}", tot.mixes).replace("{c}", tot.mixed).replace("{s}", tot.shelf).replace("{u}", tot.unused))}</p>` : `<p class="muted">${esc(t.stEmpty)}</p>`;
      body += this._realHtml(st.real, list, line);
      body += list(t.stMost, st.most_mixed.map((x) => line(x.label, `${x.count}×`)));
      body += list(t.stBest, st.best_rated.map((x) => line(this._mixName(x), `${"★".repeat(x.rating)} · ${x.count}×`)));
      body += list(t.stBrands, st.brands.map((x) => line(x.brand, `${x.count}×`)));
      body += list(t.stUnused, st.unused.map((x) => line(x.label, "")));
      body += list(t.stUsedUp, st.used_up.map((x) => line(x.label, this._date(x.ts))));
      body += list(t.stAdded, st.added.map((x) => line(x.label, this._date(x.ts))));
    }
    return `${this._back()}<div class="card"><h2>${esc(t.statsTitle)}</h2><div class="chips" style="margin:6px 0">${chips}</div>${body}</div>`;
  }

  // what Larder says was really taken out: per month, per tobacco, per mix
  _realHtml(real, list, line) {
    const t = this._t;
    if (!real) return "";
    const gr = (v) => `${v.toLocaleString(this._lang === "de" ? "de-DE" : "en", { maximumFractionDigits: v < 100 ? 1 : 0 })} ${t.g}`;
    const cost = (x) => (x.cost == null ? "" : `${x.partly ? `${t.costFrom} ` : ""}${this._money(x.cost)}`);
    const both = (x) => [gr(x.grams), cost(x)].filter(Boolean).join(" · ");
    const notes = [real.thrown_g ? t.realThrown.replace("{g}", real.thrown_g) : "", real.without_grams ? t.realNoG.replace("{n}", real.without_grams) : "", [real.total, ...real.months, ...real.tobaccos, ...real.mixes].some((x) => x.partly) ? t.realPartly : "", real.assumed ? t.realGuess.replace("{n}", this._num(this._s.data.larder.pack_g, 0)) : ""].filter(Boolean).join(" ");
    const foot = notes ? `<p class="muted">${esc(notes)}</p>` : "";
    const head = `<h3 style="margin:12px 0 4px">${esc(t.realTitle)}${real.total.grams ? ` <span class="muted">${esc(both(real.total))}</span>` : ""}</h3>`;
    if (!real.total.grams) return `${head}<p class="muted">${esc(t.realNone)}</p>${foot}`;
    const max = Math.max(...real.months.map((m) => m.grams), 1);
    const month = (m) => new Date(`${m}-15T12:00:00`).toLocaleDateString(this._lang === "de" ? "de-DE" : "en", { month: "short", year: "2-digit" });
    const months = real.months.map((m) => `<div class="mbar"><span>${esc(month(m.month))}</span><span class="tt"><span class="tf pos" style="width:${(m.grams / max) * 100}%"></span></span><span class="muted">${esc(both(m))}</span></div>`);
    const name = (x) => (x.id && this._by[x.id] ? this._label(x.id) : x.label || x.id);
    return `${head}<p class="muted">${esc(t.realHint)}</p>${list(t.realMonths, months)}${list(t.realTob, real.tobaccos.map((x) => line(name(x), both(x))))}
      ${list(t.realMixes, real.mixes.map((x) => line(x.name, `${x.count}× · ${both(x)}`)))}${real.mixes.length ? `<p class="muted">${esc(t.realMixHint)}</p>` : ""}${foot}`;
  }

  async _exportList(what) {
    const s = this._s, t = this._t, shelf = what === "shelf";
    try {
      const r = await this._ws(shelf ? "shelf_export" : "tobaccos_export");
      this._saveFile(JSON.stringify(r.tobaccos, null, 1), `mixmaker-${shelf ? "shelf" : "tobaccos"}-${new Date().toLocaleDateString("sv-SE")}.json`, "application/json");
      s.impMsg = t[shelf ? "shelfExpDone" : "expDone"].replace("{n}", r.tobaccos.length);
    } catch (err) { s.impMsg = `${t.expErr}: ${err?.message || ""}`; }
    this._render();
  }

  // ---- a bought tobacco goes on the own shelf ----
  async _putOnShelf(id) {
    const s = this._s;
    s.addMsg = "";
    if (await this._change("set_owned", { ids: [id], owned: true })) { s.addMsg = this._t.putDone.replace("{x}", this._label(id)); this._render(); }
  }

  _renderAdd() {
    const s = this._s, t = this._t, L = s.data.larder;
    const close = `<button class="btn sec back" data-a="putClose"><ha-icon icon="mdi:chevron-left"></ha-icon>${esc(t.tabShelf)}</button>`;
    if (L.status === "ok") return `${close}<div class="card"><h2>${esc(t.putBtn)}</h2><p>${esc(t.putLarder)}</p>
      ${this._hass?.panels?.larder ? `<div class="row"><button class="btn" data-a="openLarder"><ha-icon icon="mdi:open-in-app"></ha-icon>${esc(t.putOpen)}</button></div>` : ""}</div>`;
    const pk = this._picker("add", s.data.tobaccos), q = s.f.add.q.trim();
    const create = (cls, label) => `<button class="btn ${cls}" data-a="new" data-v="shelf"><ha-icon icon="mdi:plus"></ha-icon>${esc(label)}</button>`;
    const rows = pk.items.map((x) => this._tobaccoRow(x, x.owned ? `<span class="muted"><ha-icon icon="mdi:check"></ha-icon> ${esc(t.putThere)}</span>` : `<button class="btn" data-a="putGo" data-id="${esc(x.id)}"><ha-icon icon="mdi:tray-arrow-down"></ha-icon>${esc(t.putGo)}</button>`)).join("");
    const none = pk.empty ? `<div class="putnone"><p>${esc(t.putNone)}</p>${create("", t.putNew)}</div>` : "";
    const other = !pk.empty && q ? `<div class="row putother"><span class="muted">${esc(t.putMissing)}</span>${create("sec", t.putNew)}</div>` : "";
    return `${close}<div class="card"><h2>${esc(t.putTitle)}</h2><p class="muted">${esc(t.putHint)}</p>
      ${s.addMsg ? `<div class="okmsg" role="status"><ha-icon icon="mdi:check-circle-outline"></ha-icon>${esc(s.addMsg)}</div>` : ""}
      ${pk.controls}${none}${rows}${pk.more}${other}</div>`;
  }

  // ---- all kinds of tobacco Mixmaker knows ----
  _renderKinds() {
    const s = this._s, t = this._t, fromLarder = s.data.larder.status === "ok";
    if (s.imp) return this._renderImport();
    if (s.editing) return this._renderEditor();
    const pk = this._picker("kinds", s.data.tobaccos);
    const rows = pk.items.map((x) => this._tobaccoRow(x, `${fromLarder ? (x.owned ? `<span class="muted">${esc(t.putThere)}</span>` : "") : `<label class="muted have"><input type="checkbox" data-a="owned" data-id="${esc(x.id)}" ${x.owned ? "checked" : ""}> ${esc(t.qk_own)}</label>`}
      <button class="btn sec" data-a="edit" data-id="${esc(x.id)}"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.edit)}</button>`)).join("");
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreKinds)}</h1><p class="sub">${esc(t.kindsCount.replace("{n}", s.data.tobaccos.length))}</p></div>
      <p class="muted" style="margin:0 6px 12px">${esc(t.kindsHint)}</p>
      <div class="row"><button class="btn" data-a="new" data-v="kind"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.kindNew)}</button>
        <button class="btn sec" data-a="impPick" data-v="kinds"><ha-icon icon="mdi:file-import-outline"></ha-icon>${esc(t.kindImp)}</button>
        <button class="btn sec" data-a="expList" data-v="kinds" title="${esc(t.expHint)}"><ha-icon icon="mdi:file-export-outline"></ha-icon>${esc(t.kindExp)}</button>${this._impInput()}</div>
      ${s.impMsg ? `<div class="okmsg" role="status">${esc(s.impMsg)}</div>` : ""}
      <div class="card" style="margin-top:14px">${pk.controls}${pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : ""}
      ${fromLarder || pk.empty ? "" : `<div class="row" style="margin:6px 0"><button class="btn sec" data-a="markAll"><ha-icon icon="mdi:check-all"></ha-icon>${esc(t.markAll)}</button>
        <button class="btn sec" data-a="markNone"><ha-icon icon="mdi:checkbox-blank-off-outline"></ha-icon>${esc(t.markNone)}</button></div>`}${rows}${pk.more}</div>`;
  }

  _impInput() { return `<input type="file" id="impfile" accept=".json,.csv,.xml,application/json,text/csv,text/xml,application/xml" hidden>`; }

  async _share(key) {
    const s = this._s, t = this._t;
    const m = (s.data.mixes || []).find((x) => x.key === key);
    const cur = key === this._curKey();
    const ids = cur ? [...s.selected] : m ? m.ids : [];
    if (ids.length < 2) return;
    const shares = cur ? (s.shares || (s.mix && s.mix.shares)) : m?.shares;
    const total = cur ? this._amount() : m?.total_g;
    const payload = { ids, lang: this._lang, name: m?.name || "", note: m?.note || "" };
    if (shares && shares.length === ids.length) payload.shares = shares;
    if (total) payload.total_g = Number(total);
    try { const r = await this._ws("mix_share", payload); s.sharing = { ...r, name: payload.name, labels: ids.map((i) => this._label(i)) }; s.shMsg = ""; } catch (err) { s.sharing = null; s.shMsg = `${t.shErr}: ${err?.message || ""}`; }
    this._render();
    window.scrollTo(0, 0); // the card with the text is on top of the page
  }

  _shareCard() {
    const s = this._s, t = this._t, x = s.sharing;
    if (!x) return "";
    return `<div class="card"><h2>${esc(t.shTitle)}</h2><textarea class="shbox" readonly id="shout">${esc(x.text)}</textarea>
      <p class="muted" style="margin:4px 0">${esc(s.shMsg || t.shHint)}</p>
      ${this._qrBox(x)}
      <div class="row"><button class="btn ${x.qr ? "sec" : ""}" data-a="shCopyText"><ha-icon icon="mdi:content-copy"></ha-icon>${esc(t.shCopyText)}</button>
        <button class="btn sec" data-a="shCopyCode"><ha-icon icon="mdi:code-tags"></ha-icon>${esc(t.shCopyCode)}</button>
        ${x.qr ? "" : `<button class="btn sec" data-a="qrMake" data-v="link"><ha-icon icon="mdi:qrcode"></ha-icon>${esc(t.qrMake)}</button>`}
        <button class="btn sec" data-a="shDownload"><ha-icon icon="mdi:download"></ha-icon>${esc(t.shDownload)}</button>
        <button class="btn sec" data-a="shClose"><ha-icon icon="mdi:close"></ha-icon>${esc(t.shClose)}</button></div></div>`;
  }

  // the QR code as a picture with the name of the mix (or the tobaccos) below it
  async _qrMake(kind) {
    const s = this._s, x = s.sharing;
    if (!x) return;
    try {
      const make = await qrMaker(this._static);
      try { await document.fonts?.load("600 40px Outfit"); } catch { /* any other font does as well */ }
      const text = kind === "code" ? x.qr_code : x.qr_link, title = x.name ? [x.name] : x.labels;
      // with the logo only if it can be read again
      let canvas = text.length > 700 ? null : qrPicture(make, text, title);
      if (canvas) {
        try {
          const read = await qrReader(this._static), w = canvas.width, img = canvas.getContext("2d").getImageData(0, 0, w, w);
          if (read(img.data, w, w)?.data !== text) canvas = null;
        } catch { canvas = null; }
      }
      canvas ||= qrPicture(make, text, title, false);
      x.qr = { kind, url: canvas.toDataURL("image/png"), blob: await new Promise((ok) => canvas.toBlob(ok, "image/png")) };
      s.shMsg = "";
    } catch { s.shMsg = this._t.qrErr; }
    this._render();
  }

  _qrFile(x) { return new File([x.qr.blob], `${this._fileName(x.name)}.png`, { type: "image/png" }); }
  _canShare(x) { try { return !!navigator.canShare?.({ files: [this._qrFile(x)] }); } catch { return false; } }

  _qrBox(x) {
    if (!x.qr) return "";
    const t = this._t, kind = (v, label) => `<button class="chip pick ${x.qr.kind === v ? "on" : ""}" role="radio" aria-checked="${x.qr.kind === v}" data-a="qrMake" data-v="${v}">${esc(label)}</button>`;
    return `<div class="qrbox"><div class="row" role="radiogroup" aria-label="${esc(t.qrMake)}">${kind("link", t.qrLink)}${kind("code", t.qrCode)}</div>
      <p class="muted">${esc(x.qr.kind === "link" ? t.qrLinkHint : t.qrCodeHint)}</p>
      <img src="${x.qr.url}" alt="${esc(`${t.qrMake} ${x.name || x.labels.join(", ")}`)}">
      <div class="row">${this._canShare(x) ? `<button class="btn" data-a="qrShare"><ha-icon icon="mdi:share-variant-outline"></ha-icon>${esc(t.qrShare)}</button>` : ""}
        <button class="btn ${this._canShare(x) ? "sec" : ""}" data-a="qrSave"><ha-icon icon="mdi:download"></ha-icon>${esc(t.qrSave)}</button></div>
      <p class="muted">${esc(t.qrTip)}</p></div>`;
  }

  async _qrOut(share) {
    const x = this._s.sharing;
    if (!x?.qr) return;
    if (!share) { this._saveFile(x.qr.blob, `${this._fileName(x.name)}.png`, "image/png"); return; }
    try { await navigator.share({ files: [this._qrFile(x)] }); } catch { /* closed by the user */ }
  }

  // ---- reading a QR code: a photo, a saved picture or the camera; it stays on this device ----
  _scanned(text) {
    const s = this._s, code = String(text || "").match(MIX_CODE);
    if (!code) { s.shPrev = null; s.shMsg = this._t[text ? "scanOther" : "scanNone"]; this._render(); return; }
    this._shRead(code[0]);
  }

  async _scanFile(file) {
    if (!file) return;
    const s = this._s, url = URL.createObjectURL(file), img = new Image();
    s.sharing = null; s.shPrev = null; s.shMsg = this._t.scanBusy; this._render();
    try {
      const read = await qrReader(this._static);
      img.src = url;
      await img.decode();
      this._scanned(qrText(read, img, img.naturalWidth, img.naturalHeight, [1000, 1600, 700, 2400]));
    } catch { this._scanned(""); } finally { URL.revokeObjectURL(url); }
  }

  async _scanLive() {
    const s = this._s, t = this._t;
    this._scanStop?.();
    let stream = null, timer = 0;
    try { stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" }, audio: false }); } catch { s.sharing = null; s.shMsg = t.scanCam; this._render(); return; }
    // outside the component: drawing the page anew must not stop the camera
    const box = document.createElement("div"), video = document.createElement("video"), hint = document.createElement("p"), close = document.createElement("button");
    box.style.cssText = "position:fixed;inset:0;z-index:1000;background:#000;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:16px;font:500 17px Outfit,sans-serif";
    video.style.cssText = "max-width:100%;max-height:70vh;border-radius:24px"; video.playsInline = true; video.muted = true; video.srcObject = stream;
    hint.textContent = t.scanHint; hint.style.margin = "0";
    close.textContent = t.cancel; close.style.cssText = "border:0;border-radius:999px;padding:14px 28px;font:inherit;background:#EBC06E;color:#2A1B3D";
    box.setAttribute("role", "dialog"); box.setAttribute("aria-label", t.scanLive);
    box.append(video, hint, close);
    const key = (e) => { if (e.key === "Escape") this._scanStop?.(); };
    this._scanStop = () => { clearTimeout(timer); document.removeEventListener("keydown", key); for (const x of stream.getTracks()) x.stop(); box.remove(); this._scanStop = null; };
    close.addEventListener("click", () => this._scanStop?.());
    document.addEventListener("keydown", key);
    document.body.append(box);
    close.focus();
    try {
      const read = await qrReader(this._static);
      await video.play();
      const look = () => {
        if (!this._scanStop) return;
        const text = video.videoWidth ? qrText(read, video, video.videoWidth, video.videoHeight, [900]) : "";
        if (text) { this._scanStop(); s.sharing = null; this._scanned(text); return; }
        timer = setTimeout(look, 180);
      };
      look();
    } catch { this._scanStop?.(); s.shMsg = t.scanCam; this._render(); }
  }

  async _copy(text) {
    const s = this._s, t = this._t;
    let ok = false;
    try { await navigator.clipboard.writeText(text); ok = true; } catch { ok = false; }
    if (!ok) {
      // no clipboard without HTTPS: the old way over a text field
      const box = document.createElement("textarea");
      box.value = text; box.style.cssText = "position:fixed;top:0;left:0;opacity:0";
      this.shadowRoot.append(box); box.select();
      try { ok = document.execCommand("copy"); } catch { ok = false; }
      box.remove();
    }
    s.shMsg = ok ? t.shCopied : "";
    if (s.tab === "bag") s.slMsg = s.shMsg;
    this._render();
  }

  _fileName(name) { return (name || "mix").replace(/[^\p{L}\p{N}_-]+/gu, "-").slice(0, 40) || "mix"; }

  _download(x) {
    this._saveFile(x.text + "\n", `${this._fileName(x.name)}.mixmaker.txt`, "text/plain");
  }

  _saveFile(text, name, type) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }

  _importCard() {
    const s = this._s, t = this._t, p = s.shPrev;
    let preview = "";
    if (p) {
      const rows = p.items.map((i) => `<div class="statrow"><span class="n">${esc(`${i.brand} ${i.name}`.trim())}</span><span class="muted">${i.share == null ? "" : esc(i.share + " %")} · ${esc(i.id ? t.shKnown : t.shNew)}</span></div>`).join("");
      const head = `${p.name ? `<b>${esc(p.name)}</b>` : ""}${p.total_g ? ` <span class="muted">${esc(p.total_g)} ${esc(t.g)}</span>` : ""}`;
      preview = `<div class="why" style="margin-top:8px">${head}${rows}${p.note ? `<div class="muted">${esc(p.note)}</div>` : ""}
        ${p.unknown ? `<p class="muted">${esc(p.unknown === 1 ? t.unk1 : t.shUnknown.replace("{n}", p.unknown))}</p>` : ""}
        <div class="row"><button class="btn" data-a="shSave" data-v="${p.unknown ? "add" : ""}"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(p.unknown ? t.shSaveAdd : t.shSave)}</button>
          <button class="btn sec" data-a="shCancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>`;
    }
    return `<div class="card"><h2>${esc(t.shImportTitle)}</h2><p class="muted" style="margin:4px 0">${esc(t.shImportHint)}</p>
      <textarea class="shbox" id="shin" maxlength="6000">${esc(s.shText)}</textarea>
      <div class="row" style="margin-top:6px"><button class="btn" data-a="shRead"><ha-icon icon="mdi:text-search"></ha-icon>${esc(t.shRead)}</button>
        <button class="btn sec" data-a="shPick"><ha-icon icon="mdi:file-upload-outline"></ha-icon>${esc(t.shFile)}</button>
        <button class="btn sec" data-a="scanPick"><ha-icon icon="mdi:qrcode"></ha-icon>${esc(t.scanPick)}</button>
        ${window.isSecureContext && navigator.mediaDevices?.getUserMedia ? `<button class="btn sec" data-a="scanLive"><ha-icon icon="mdi:qrcode-scan"></ha-icon>${esc(t.scanLive)}</button>` : ""}</div>
      <input type="file" id="scanfile" accept="image/*" hidden>
      <input type="file" id="shfile" accept=".txt,.mixmaker,text/plain" hidden>
      ${s.shMsg && !s.sharing ? `<p class="${s.shMsg.startsWith(t.shDone) ? "okmsg" : "warn"}" id="shmsg" role="status"><span>${esc(s.shMsg)}</span>${s.shMsg.startsWith(t.shDone) && s.shKey ? `<button class="btn" data-a="openMix" data-k="${esc(s.shKey)}"><ha-icon icon="mdi:folder-open-outline"></ha-icon>${esc(t.mxOpen)}</button>` : ""}</p>` : ""}${preview}</div>`;
  }

  async _shFile(file) {
    if (!file || file.size > 20000) return;
    this._s.shText = await file.text();
    this._shRead(this._s.shText);
  }

  async _shRead(text) {
    const s = this._s, t = this._t;
    s.shText = text ?? this.shadowRoot.getElementById("shin")?.value ?? s.shText;
    s.shPrev = null; s.shMsg = "";
    try { s.shPrev = await this._ws("mix_decode", { text: s.shText }); } catch { s.shMsg = t.shBad; }
    this._render();
  }

  async _shSave(addUnknown) {
    const s = this._s, t = this._t;
    try {
      const r = await this._ws("mix_import", { text: s.shText, add_unknown: !!addUnknown });
      s.shKey = r.mix.key;
      const name = s.shPrev?.name;
      s.shPrev = null; s.shText = ""; s.shMsg = `${t.shDone}${name ? (this._lang === "de" ? ` „${name}“` : ` “${name}”`) : ""}`;
      await this._load();
    } catch (err) { s.shMsg = `${t.shErr}: ${err?.message || ""}`; }
    this._render();
    this.shadowRoot.getElementById("shmsg")?.scrollIntoView({ block: "center" });
  }

  async _usedUp(id) {
    const s = this._s, t = this._t, x = this._by[id];
    if (!x) return;
    const larder = s.data.larder.status === "ok";
    if (!window.confirm((larder ? t.usedUpAskLarder : t.usedUpAskOwn).replace("{n}", this._label(id)))) return;
    try {
      await this._ws("used_up", { tobacco_id: id });
      s.impMsg = `${this._label(id)}: ${t.usedUpDone}`;
    } catch (err) { s.impMsg = `${t.usedUpErr}: ${err?.message || ""}`.trim(); }
    await this._load();
  }

  async _opened(id) {
    const s = this._s, t = this._t;
    const larder = (s.data.larder.features || []).includes("open");
    if (!window.confirm((larder ? t.opAskLarder : t.opAskOwn).replace("{n}", this._label(id)))) return;
    try {
      const r = await this._ws("opened", { tobacco_id: id });
      s.impMsg = `${this._label(id)}: ${r.already_open ? t.opAlready : r.source === "larder" ? `${t.opDone}${r.area ? ` (${r.area})` : ""}` : t.opOwn}`;
    } catch (err) { s.impMsg = `${t.usedUpErr}: ${err?.message || ""}`.trim(); }
    await this._load();
  }

  // ---- deduct the grams of the mix in Larder: only on a confirmed click ----
  _takeItems() {
    const s = this._s;
    return s.grams ? s.selected.map((id, i) => ({ tobacco_id: id, grams: s.grams[i] })).filter((x) => x.grams > 0) : [];
  }

  _can(f) { return this._s.data.larder.status === "ok" && (this._s.data.larder.features || []).includes(f); }
  _hoursAgo(ts) { return (Date.now() - new Date(ts).getTime()) / 3600000; }
  // the latest deduction of a mix that Larder can still take back
  _booking(key) { return (this._s.data.bookings || []).find((b) => b.key === key); }
  _bookingText(text, b) { return text.replace("{d}", this._date(b.ts)).replace("{g}", this._num(b.items.reduce((n, i) => n + i.grams, 0))); }
  _lines(rows) { return rows.map((x) => `<div class="${x.bad ? "warn" : ""}">${esc(x.text)}</div>`).join(""); }

  _takeBar() {
    const s = this._s, t = this._t;
    if (s.data.larder.status !== "ok" || !this._takeItems().length) return "";
    if (!this._can("grams")) return `<p class="muted" style="margin:8px 0 0">${esc(t.tkOld)}</p>`;
    const key = this._curKey(), b = this._booking(key);
    const note = s.took && s.took.key === key ? s.took : null;
    return `<div class="row" style="margin:10px 0 0"><button class="btn sec" data-a="takeGrams" title="${esc(t.tkHint)}" ${s.taking ? "disabled" : ""}><ha-icon icon="mdi:scale"></ha-icon>${esc(t.tkBtn)}</button>
        ${this._can("strict") && this._can("undo") ? `<label class="muted" title="${esc(t.tkStrictHint)}"><input type="checkbox" id="tkstrict" ${s.strict ? "checked" : ""}> ${esc(t.tkStrict)}</label>` : ""}
        <label class="muted" title="${esc(t.tkDiaryHint)}"><input type="checkbox" id="tkdiary" ${s.tkDiary ? "checked" : ""}> ${esc(t.tkDiary)}</label></div>
      ${note ? `<div class="why" id="took"><b>${esc(note.title)}</b>${this._lines(note.lines)}</div>` : ""}
      ${b ? `<div class="row" id="booked" style="margin:4px 0 0"><span class="muted">${esc(this._bookingText(t.tkBooked, b))}</span><button class="btn sec" data-a="undoTake" data-v="${esc(b.id)}" ${s.taking ? "disabled" : ""}><ha-icon icon="mdi:undo"></ha-icon>${esc(t.tkUndo)}</button></div>` : ""}`;
  }

  async _takeGrams() {
    const s = this._s, t = this._t, items = this._takeItems();
    let key = this._curKey();
    if (s.taking || !items.length) return;
    const last = this._booking(key), strict = !!s.strict && this._can("strict") && this._can("undo");
    const again = (s.took && s.took.key === key && s.took.booked) || (last && this._hoursAgo(last.ts) < 1) ? `${t.tkAgain}\n\n` : "";
    const list = items.map((x) => `${this._label(x.tobacco_id)}: ${this._num(x.grams)} ${t.g}`).join("\n");
    if (!window.confirm(`${again}${t.tkAsk}\n\n${list}\n\n${strict ? `${t.tkStrictHint} ` : ""}${this._can("undo") ? t.tkCanUndo : t.tkNoUndo}`)) return;
    if (s.vd && !this._draftSame() && (await this._draftSave())) key = this._curKey(); // smoked now, so it is a mix of its own
    s.taking = true; this._render();
    try {
      const r = await this._ws("take_grams", { items, key, ...(strict ? { strict } : {}), ...(s.tkDiary ? { diary: true } : {}) });
      const rows = r.nothing_booked ? r.results.filter((x) => x.error) : r.results;
      s.took = { key, booked: !r.nothing_booked && r.results.some((x) => x.taken > 0), title: r.nothing_booked ? t.tkNothing : t.tkDone, lines: rows.map((x) => ({
        bad: !!x.error || x.short > 0,
        text: `${this._label(x.id)}: ${r.nothing_booked ? x.error : `${this._num(x.taken)} ${t.g}${x.short > 0 ? ` (${t.tkShort} ${this._num(x.short)} ${t.g})` : ""}${x.error ? ` · ${x.error}` : ""}`}`,
      })) };
      if (r.diary) s.took.lines.push({ bad: false, text: t.tkDiaryDone });
    } catch (err) { s.took = { key, title: t.usedUpErr, lines: [{ bad: true, text: err?.message || "" }] }; }
    s.taking = false;
    await this._load();
  }

  // put a deduction back; returns true when Larder took all of it back
  async _undoBooking(b) {
    const s = this._s, t = this._t;
    let ok = false;
    s.taking = true; this._render();
    try {
      const r = await this._ws("undo_take", { booking: b.id });
      ok = r.results.every((x) => !x.error);
      s.took = { key: b.key, title: t.tkUndone, lines: r.results.map((x) => ({ bad: !!x.error, text: `${this._label(x.id)}: ${this._num(x.grams)} ${t.g}${x.error ? ` · ${x.error}` : ""}` })) };
      if (!ok && s.discAsk) s.took.title = t.daUndoErr;
    } catch (err) { s.took = { key: b.key, title: t.usedUpErr, lines: [{ bad: true, text: err?.message || "" }] }; }
    s.taking = false;
    return ok;
  }

  async _undoTake(id) {
    const t = this._t, b = (this._s.data.bookings || []).find((x) => x.id === id);
    if (!b || this._s.taking) return;
    const list = b.items.map((x) => `${this._label(x.id)}: ${this._num(x.grams)} ${t.g}`).join("\n");
    if (!window.confirm(`${t.tkUndoAsk}\n\n${list}`)) return;
    await this._undoBooking(b);
    await this._load();
  }

  _discardAsk() {
    if (this._s.discAsk === "keep" && this._mixEntry(this._s.selected)) {
      const t = this._t;
      return `<div class="why" id="discask"><p style="margin:4px 0">${esc(t.daKeepAsk.replace("{x}", this._mixName(this._mixEntry(this._s.selected))))}</p><div class="row">
        <button class="btn" data-a="discardClose"><ha-icon icon="mdi:close"></ha-icon>${esc(t.daClose)}</button>
        <button class="btn sec" data-a="discardOnly"><ha-icon icon="mdi:delete-outline"></ha-icon>${esc(t.daDelete)}</button>
        <button class="btn sec" data-a="discardStop">${esc(t.cancel)}</button></div></div>`;
    }
    const s = this._s, t = this._t, b = s.discAsk && this._booking(this._curKey());
    if (!b || b.id !== s.discAsk) return "";
    return `<div class="why" id="discask"><p style="margin:4px 0">${esc(this._bookingText(t.daAsk, b))}</p><div class="row">
      <button class="btn" data-a="discardUndo" ${s.taking ? "disabled" : ""}><ha-icon icon="mdi:undo"></ha-icon>${esc(t.daUndo)}</button>
      <button class="btn sec" data-a="discardOnly" ${s.taking ? "disabled" : ""}><ha-icon icon="mdi:delete-outline"></ha-icon>${esc(t.daOnly)}</button>
      <button class="btn sec" data-a="discardStop"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>`;
  }

  async _discardUndo() {
    const s = this._s, b = this._booking(this._curKey());
    if (!b || s.taking) return;
    const ok = await this._undoBooking(b);
    s.discAsk = "";
    await this._load();
    if (ok) await this._discard(true);
  }

  _editState(t) { return { id: t.id, brand: t.brand, name: t.name, notes: [...t.notes], base: t.base || "", strength: t.strength || "", origin: t.origin || "", own: t.custom, was: JSON.stringify([t.brand, t.name, t.notes, t.base || "", t.strength || "", t.origin || ""]) }; }

  async _save() {
    const ed = this._s.editing;
    if (!ed.name.trim()) { this.shadowRoot.getElementById("ename")?.focus(); this._s.edMsg = this._t.nameNeeded; this._render("ename"); return; }
    this._s.edMsg = "";
    if (ed.extra && !this._priceFine(ed)) return;
    const saveExtra = async (id) => {
      try { await this._ws("extra_save", { tobacco_id: id, ...ed.extra }); return true; } catch { this._s.edMsg = this._t.packBad; this._render(); return false; }
    };
    if (ed.id && ed.extra && !(await saveExtra(ed.id))) return;
    // only the pack data changed: the tobacco itself stays as it is
    const same = ed.id && ed.was === JSON.stringify([ed.brand, ed.name, ed.notes, ed.base, ed.strength, ed.origin]);
    let saved = null;
    try { if (!same) saved = await this._ws("save", { ...(ed.id ? { tobacco_id: ed.id } : { on_shelf: !!ed.shelf }), brand: ed.brand.trim(), name: ed.name.trim(), notes: ed.notes, base: ed.base, strength: ed.strength, origin: ed.origin }); } catch (err) { this._failed(err); return; } // what was typed stays
    if (!ed.id && ed.extra && saved?.id && !(await saveExtra(saved.id))) { ed.id = saved.id; return; }
    this._editDone();
    if (ed.shelf) { this._s.adding = false; this._s.impMsg = this._t.putDone.replace("{x}", `${ed.brand} ${ed.name}`.trim()); }
    await this._load();
  }

  async _delete() {
    const ed = this._s.editing;
    if (!ed.id || !window.confirm(this._t[ed.own ? "delAsk" : "resetAsk"].replace("{x}", `${ed.brand} ${ed.name}`.trim()))) return;
    try { await this._ws("delete", { tobacco_id: ed.id }); } catch { /* nothing to reset */ }
    this._editDone();
    await this._load();
  }


  _loadFilters() {
    const def = () => ({ allBrands: false, brand: "", q: "", cat: "", base: "", note: "", sort: "name", open: false, status: "", strength: "", origin: "", limit: 60 });
    let saved = {};
    try { saved = JSON.parse(localStorage.getItem("hookah_mixer_filters2") || "{}"); } catch { saved = {}; }
    const mk = (k) => ({ ...def(), ...(saved[k] || {}), q: "", limit: 60 });
    return { mix: mk("mix"), shelf: mk("shelf"), kinds: mk("kinds"), add: def() };
  }

  _saveFilters() {
    try {
      const keep = (f) => ({ allBrands: f.allBrands, brand: f.brand, cat: f.cat, base: f.base, note: f.note, sort: f.sort, open: f.open, strength: f.strength, origin: f.origin });
      localStorage.setItem("hookah_mixer_filters2", JSON.stringify({ mix: keep(this._s.f.mix), shelf: keep(this._s.f.shelf), kinds: keep(this._s.f.kinds) }));
    } catch { /* storage is optional */ }
  }

  // search over name, brand and the notes in both languages (so "Pfirsich" and "peach" both work)
  _hay(t) {
    return `${t.brand} ${t.name} ${t.origin || ""} ${t.notes.map((n) => `${this._note?.[n]?.de || ""} ${this._note?.[n]?.en || ""} ${n}`).join(" ")}`.toLowerCase();
  }

  _cats(t) {
    return new Set(t.notes.map((n) => this._note?.[n]?.family).filter(Boolean));
  }

  _pickFilter(list, ctx, ignoreBrand = false) {
    const f = this._s.f[ctx], q = f.q.trim().toLowerCase();
    const words = q ? q.split(/\s+/) : [];
    return list.filter((x) => {
      if (!ignoreBrand && f.brand && x.brand !== f.brand) return false;
      if (f.base && (x.base || "other") !== f.base) return false;
      if (f.note && !x.notes.includes(f.note)) return false;
      if (f.strength && x.strength !== f.strength) return false;
      if (f.origin && x.origin !== f.origin) return false;
      if (f.cat && !this._cats(x).has(f.cat)) return false;
      if (words.length) { const h = this._hay(x); if (!words.every((w) => h.includes(w))) return false; }
      return true;
    });
  }

  _pickSort(list, ctx) {
    const by = this._s.f[ctx].sort, cmp = new Intl.Collator(this._lang).compare;
    let out;
    if (by === "rating") { const stars = this._tobaccoRatings(); out = [...list].sort((a, b) => stars(b.id) - stars(a.id) || cmp(a.name, b.name)); }
    else if (by === "strength") { const lv = { light: 1, medium: 2, strong: 3 }; out = [...list].sort((a, b) => (lv[b.strength] || 0) - (lv[a.strength] || 0) || cmp(a.name, b.name)); }
    else if (by === "origin") out = [...list].sort((a, b) => (!a.origin - !b.origin) || cmp(a.origin, b.origin) || cmp(a.name, b.name));
    else out = [...list].sort((a, b) => (by === "brand" ? cmp(a.brand, b.brand) || cmp(a.name, b.name) : cmp(a.name, b.name) || cmp(a.brand, b.brand)));
    return out;
  }

  // search field, brand tiles and filters; returns the controls and the filtered, sorted items
  // `fit` (optional): Map id -> rank; then the list keeps the order of fit instead of the chosen sort
  _picker(ctx, all, fit = null) {
    const t = this._t, f = this._s.f[ctx];
    const filtered = this._pickFilter(all, ctx);
    const items = fit ? [...filtered].sort((x, y) => (fit.get(x.id) ?? 999) - (fit.get(y.id) ?? 999)) : this._pickSort(filtered, ctx);
    const brandBase = this._pickFilter(all, ctx, true);
    const counts = new Map();
    for (const x of brandBase) {
      const c = counts.get(x.brand) || { n: 0, own: 0 };
      c.n += 1; if (x.owned) c.own += 1;
      counts.set(x.brand, c);
    }
    const brands = [...counts.keys()].sort((a, b) => a.localeCompare(b, this._lang));
    // how many tiles are shown depends on the screen: `_fitTiles` hides the rest after rendering
    const rank = new Map([...brands].sort((x, y) => counts.get(y).n - counts.get(x).n || x.localeCompare(y, this._lang)).map((b, i) => [b, i]));
    const toggleBrands = brands.length
      ? `<div class="moretiles" hidden style="grid-column:1/-1"><button class="btn sec" data-a="pick" data-c="${ctx}" data-k="allBrands" data-n="${brands.length}">${esc(f.allBrands ? t.pkFewerBrands : `${t.pkMoreBrands} (${brands.length})`)}</button></div>` : "";
    const tile = (name, label, c) => `<div class="tile" title="${esc(label)}" data-rank="${rank.get(name)}" data-a="pick" data-c="${ctx}" data-k="brand" data-v="${esc(name)}">
      <div class="n">${esc(label)}</div><div class="c">${c.n} (${c.own} ${esc(t.pkOnShelf)})</div></div>`;
    const noTiles = ctx === "shelf"; // the own shelf shows its cards at once, the brand is a filter there
    const tiles = f.brand
      ? `<div class="row" style="margin:8px 0"><button class="btn sec" data-a="pick" data-c="${ctx}" data-k="brand" data-v="">${esc(t.pkBack)}</button><strong>${esc(f.brand)}</strong></div>`
      : noTiles ? "" : `<div class="tiles" data-all="${f.allBrands ? 1 : 0}">${brands.map((b) => tile(b, b, counts.get(b))).join("")}${toggleBrands}</div>`;
    const fams = [...new Set(Object.values(this._note || {}).map((n) => n.family))].filter(Boolean);
    const sel = (key, opts, cur) => `<select data-a="pf" data-c="${ctx}" data-k="${key}"><option value="">${esc(t.pkAny)}</option>${opts.map(([v, l]) => `<option value="${esc(v)}" ${v === cur ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
    const noteOpts = Object.values(this._note || {}).map((n) => [n.key, n[this._lang] || n.key]).sort((a, b) => a[1].localeCompare(b[1], this._lang));
    const active = [f.cat, f.base, f.note, f.strength, f.origin, f.brand].filter(Boolean).length;
    const origins = [...new Set(all.map((x) => x.origin).filter(Boolean))].sort((a, b) => a.localeCompare(b, this._lang)).map((o) => [o, o]);
    const panel = f.open ? `<div class="filters">
        ${noTiles ? `<label>${esc(t.brand)}${sel("brand", brands.map((x) => [x, x]), f.brand)}</label>` : ""}
        <label>${esc(t.pkCat)}${sel("cat", fams.map((x) => [x, t["fam_" + x] || x]), f.cat)}</label>
        <label>${esc(t.pkBase)}${sel("base", ["virginia", "dark", "honey", "other"].map((x) => [x, t["base_" + x]]), f.base)}</label>
        <label>${esc(t.pkNote)}${sel("note", noteOpts, f.note)}</label>
        <label>${esc(t.pkStrength)}${sel("strength", ["light", "medium", "strong"].map((x) => [x, t["str_" + x]]), f.strength)}</label>
        ${origins.length ? `<label>${esc(t.pkOrigin)}${sel("origin", origins, f.origin)}</label>` : ""}
        ${fit ? "" : `<label>${esc(t.pkSort)}<select data-a="pf" data-c="${ctx}" data-k="sort">
          <option value="name" ${f.sort === "name" ? "selected" : ""}>${esc(t.pkByName)}</option>
          <option value="brand" ${f.sort === "brand" ? "selected" : ""}>${esc(t.pkByBrand)}</option>
          <option value="strength" ${f.sort === "strength" ? "selected" : ""}>${esc(t.pkByStrength)}</option>
          <option value="origin" ${f.sort === "origin" ? "selected" : ""}>${esc(t.pkByOrigin)}</option>
          <option value="rating" ${f.sort === "rating" ? "selected" : ""}>${esc(t.pkByRating)}</option></select></label>`}
      </div>` : "";
    const controls = `<div class="row">
        <input type="text" class="full" style="flex:1;min-width:160px" id="pq-${ctx}" placeholder="${esc(t.pkSearch)}" value="${esc(f.q)}">
        <button class="btn sec" data-a="pick" data-c="${ctx}" data-k="open"><ha-icon icon="mdi:filter-variant"></ha-icon>${esc(t.pkFilters)}${active ? ` (${active})` : ""}</button>
        ${active || f.q ? `<button class="btn sec" data-a="pick" data-c="${ctx}" data-k="reset"><ha-icon icon="mdi:filter-remove-outline"></ha-icon>${esc(t.pkReset)}</button>` : ""}
      </div>${panel}${tiles}<p class="muted" style="margin:4px 0">${esc(items.length === 1 ? t.res1 : `${items.length} ${t.pkResults}`)}</p>`;
    const shown = items.slice(0, f.limit);
    const more = items.length > shown.length ? `<div class="row" style="justify-content:center;margin-top:8px"><button class="btn sec" data-a="pick" data-c="${ctx}" data-k="more">${esc(t.pkMore)}</button></div>` : "";
    return { controls, items: shown, more, empty: items.length === 0 };
  }

  _pickAction(el) {
    const ctx = el.dataset.c, k = el.dataset.k, f = this._s.f[ctx];
    if (k === "open") f.open = !f.open;
    else if (k === "reset") Object.assign(f, { brand: "", q: "", cat: "", base: "", note: "", strength: "", origin: "", limit: 60 });
    else if (k === "more") f.limit += 60;
    else if (k === "allBrands") f.allBrands = !f.allBrands;
    else if (k === "brand") { f.brand = el.dataset.v; f.limit = 60; }
    this._saveFilters();
    this._render();
  }

  _pickChange(t) {
    const f = this._s.f[t.dataset.c], k = t.dataset.k;
    f[k] = t.value;
    f.limit = 60;
    this._saveFilters();
    this._render();
  }

  _repeatText(notes) {
    const t = this._t;
    const names = notes.map((n) => this._note?.[n]?.[this._lang] || n).join(", ");
    return names ? `${t.w_repeat}: ${names} ${t.w_repeat_tail}` : t.w_repeat;
  }

  _mixKey(ids) { return [...ids].sort().join("|"); }
  // the key of what is in the mixer: a saved variation has its own one, a new variation none yet
  _curKey() {
    const s = this._s, key = this._mixKey(s.selected);
    return s.vd ? "draft" : s.varKey && s.varKey.replace(/#\d+$/, "") === key ? s.varKey : key;
  }
  _mixEntry(ids) { const key = ids === this._s.selected ? this._curKey() : this._mixKey(ids); return (this._s.data.mixes || []).find((m) => m.key === key); }

  _stars(value, attrs) {
    return `<span class="stars">${[1, 2, 3, 4, 5].map((n) =>
      `<button class="star ${n <= value ? "on" : ""}" ${attrs} data-n="${n}" data-a="rate" aria-label="${n}" aria-pressed="${n === value}"><ha-icon icon="${n <= value ? "mdi:star" : "mdi:star-outline"}"></ha-icon></button>`).join("")}</span>`;
  }

  _rateBar(ids, key) {
    const t = this._t, m = this._mixEntry(ids);
    return `<div class="row rate">${this._stars(m?.rating || 0, `data-k="${esc(key)}"`)}
      <span class="heart ${m?.favorite ? "on" : ""}" data-a="fav" data-k="${esc(key)}" title="${esc(t.mxFav)}"><ha-icon icon="${m?.favorite ? "mdi:heart" : "mdi:heart-outline"}"></ha-icon></span>
      ${this._s.vd ? "" : m && !m.suggested ? `<span class="kept"><ha-icon icon="mdi:check"></ha-icon>${esc(t.mxKept)}</span>` : `<button class="btn sec" data-a="keepMix"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(t.mxKeep)}</button>`}</div>`;
  }

  // what you can do with the mix itself
  _mixActions(ids, key) {
    const t = this._t, m = this._mixEntry(ids);
    return `<div class="row acts2"><button class="btn sec" data-a="shareMix" data-k="${esc(key)}"><ha-icon icon="mdi:share-variant-outline"></ha-icon>${esc(t.shShare)}</button>
      <button class="btn sec" data-a="tplFromMix"><ha-icon icon="mdi:playlist-plus"></ha-icon>${esc(t.tplFromMix)}</button>
      ${m ? `<button class="btn sec" data-a="varTry" data-k="${esc(key)}"><ha-icon icon="mdi:source-branch"></ha-icon>${esc(t.varTry)}</button>` : ""}
      ${this._s.vd || this._can("grams") ? "" : `<button class="btn sec" data-a="mixed"><ha-icon icon="mdi:check-circle-outline"></ha-icon>${esc(t.mxSmoked)}</button>`}</div>${m && !m.suggested ? `<p class="muted" style="margin:8px 0 0">${this._usedText(m)}</p>` : ""}`;
  }

  // optional name and note of the mix; saved when the field loses focus
  _noteBar(ids) {
    const t = this._t, m = this._mixEntry(ids);
    return `<input type="text" class="full" id="mnote" maxlength="300" placeholder="${esc(t.mxNote)}" aria-label="${esc(t.mxNote)}" value="${esc(m?.note || "")}" style="margin-top:10px">`;
  }

  // name, score and stars on top: with the smoke of the flavours behind it, or as the bowl from above
  _mixTop() {
    const s = this._s, t = this._t, ids = s.selected, m = this._mixEntry(ids), v = s.mix.score, shares = s.shares || s.mix.shares;
    const fams = [...new Set(ids.flatMap((id) => this._by[id].notes.slice(0, 2).map((n) => this._note?.[n]?.family)))].filter((f) => f && t["fam_" + f]).slice(0, 4).map((f) => t["fam_" + f]);
    const word = t[v >= 8 ? "q_top" : v >= 7 ? "q_good" : v >= 5 ? "q_ok" : "q_bad"];
    const score = s.data.mixer_view === "bowl"
      ? `<div class="bowl" title="${esc(t.score)}">${this._bowl(shares)}<div class="hub"><b>${esc(this._num(v))}</b><span>${esc(word)}</span></div></div>`
      : `<div class="bigscore" title="${esc(t.score)}"><b>${esc(this._num(v))}</b><span>${esc(t.ofTen)}<br><strong>${esc(word)}</strong></span></div>`;
    return `<div class="mxtop"><input type="text" class="titlein" id="mname" maxlength="60" placeholder="${esc(t.mxTitle)}" aria-label="${esc(t.mxTitle)}" value="${esc(s.vd ? s.vd.name : m?.name || "")}">
      <p class="sub">${esc(fams.join(", "))}</p>${score}${this._rateBar(ids, this._curKey())}</div>`;
  }

  _bowl(shares) {
    const ids = this._s.selected;
    return bowlSvg(this._colors(ids), shares, ids.map((id) => (this._by[id].notes[0] ? this._noteName(this._by[id].notes[0]) : this._by[id].name)));
  }

  // every tobacco is a cloud: the more of it, the bigger
  _smoke() {
    const s = this._s;
    if (s.tab !== "mix" || s.selected.length < 2 || !s.mix || s.data.mixer_view === "bowl") return "";
    const shares = s.shares || s.mix.shares, spots = [[30, 40], [80, 26], [68, 74], [14, 80], [96, 62], [48, 12]];
    const cloud = this._colors(s.selected).map((c, i) => `radial-gradient(circle at ${spots[i][0]}% ${spots[i][1]}%, ${c} 0, transparent ${Math.round(20 + (shares[i] || 0) * 0.42)}%)`);
    return `<div class="smokebox" aria-hidden="true"><div class="smoke" style="background:${cloud.join(",")}"></div></div>`;
  }

  // the rows with the sliders: exact values stay possible in the number field
  _ingRows() {
    const s = this._s, t = this._t, colors = this._colors(s.selected);
    return s.selected.map((id, i) => {
      const x = this._by[id], share = Math.round((s.shares?.[i] ?? s.mix.shares[i]) * 10) / 10;
      const bits = [t["role_" + (s.mix.roles?.[i] || "partner")], x.brand, x.notes.slice(0, 3).map((n) => this._noteName(n)).join(", ")].filter(Boolean);
      return `<div class="ing" data-row="${i}">${this._tin(colors[i])}<div class="m">
          <div class="l"><strong class="nm">${esc(x.name)}</strong><span class="ge"><b class="g">${s.grams ? esc(this._num(s.grams[i])) : "–"} ${esc(t.g)}</b>${this._dropBtn(id)}</span></div>
          <input type="range" id="sl-${i}" class="slide" data-a="slide" data-i="${i}" min="0" max="100" step="1" value="${esc(share)}" style="--p:${esc(share)}%;--c:${colors[i]}" aria-label="${esc(`${t.shareOf} ${this._label(id)}`)}">
          <div class="l lo"><span>${esc(bits.join(" · "))}</span><label class="pc"><input type="number" id="sh-${i}" min="0" max="100" step="1" aria-label="${esc(`${t.share} ${this._label(id)}`)}" data-a="share" data-i="${i}" value="${esc(share)}"> %</label></div></div></div>`;
    }).join("");
  }

  // while a slider moves: only the numbers, the other sliders and the bowl change, nothing is drawn anew
  _slide(el) {
    const s = this._s, i = Number(el.dataset.i), root = this.shadowRoot;
    s.drag = s.drag || [...(s.shares || s.mix.shares)];
    s.live = rebalanceShares(s.drag, i, Number(el.value));
    const total = sessionGrams(s.rounds);
    s.live.forEach((v, k) => {
      const slider = root.getElementById(`sl-${k}`), num = root.getElementById(`sh-${k}`), g = root.querySelector(`.ing[data-row="${k}"] .g`);
      if (!slider) return;
      if (k !== i) slider.value = v;
      slider.style.setProperty("--p", `${v}%`);
      num.value = v;
      g.textContent = `${this._num((total * v) / 100)} ${this._t.g}`;
    });
    const svg = root.querySelector(".bowl svg");
    if (svg) svg.outerHTML = this._bowl(s.live);
  }
  _slideEnd() {
    const s = this._s;
    if (s.live) s.shares = s.live;
    s.drag = null; s.live = null;
    this._refresh();
  }

  async _saveMix(ids, patch, shares, total, key) {
    const s = this._s;
    if (s.vd && ids === s.selected) { if (!(await this._draftSave())) return; }
    const extra = { key: ids === s.selected ? this._curKey() : key || this._mixKey(ids) };
    if (shares && shares.length === ids.length) extra.shares = shares;
    if (total) extra.total_g = Number(total);
    s.subs = {};
    await this._change("mix_save", { ids, ...extra, ...patch }, () => this._reloadMixes());
  }

  // ---- variations: a second version next to a saved mix, and which one won ----
  _root(m) { return m.of || m.key; }
  _group(root) { return (this._s.data.mixes || []).filter((m) => m.key === root || m.of === root).sort((a, b) => (a.key === root ? -1 : b.key === root ? 1 : a.ts < b.ts ? -1 : 1)); }
  _mixName(m) { return m.name || m.ids.map((id) => this._label(id)).join(" + "); }

  _varStart(key) {
    const s = this._s, t = this._t, m = (s.data.mixes || []).find((x) => x.key === key);
    if (!m) return;
    const root = (s.data.mixes || []).find((x) => x.key === this._root(m)) || m, n = this._group(root.key).length + 1;
    s.vd = { of: m.key, ids: [...m.ids], shares: m.shares ? [...m.shares] : null, name: root.name ? t.varName.replace("{x}", root.name.slice(0, 44)).replace("{n}", n) : t.varNameless.replace("{n}", n), msg: "" };
    s.varKey = ""; s.selected = [...m.ids]; s.shares = m.shares ? [...m.shares] : null; s.tab = "mix"; s.matchMsg = ""; s.usedTemplate = ""; s.sharing = null;
    if (m.total_g) this._setTotal(m.total_g);
    this._refresh().then(() => { if (s.vd && !s.vd.shares) s.vd.shares = [...(s.shares || [])]; });
    window.scrollTo(0, 0);
  }
  _draftSame() {
    const s = this._s, was = new Map(s.vd.ids.map((id, i) => [id, s.vd.shares?.[i]]));
    return s.selected.length === was.size && s.selected.every((id, i) => was.has(id) && Math.abs((was.get(id) ?? s.shares?.[i]) - (s.shares?.[i] ?? 0)) < 0.05);
  }
  async _draftSave() {
    const s = this._s, t = this._t;
    if (s.selected.length < 2 || !s.shares || this._draftSame()) { s.vd.msg = t.varSame; this._render(); return false; }
    try {
      const r = await this._ws("mix_variant", { of: s.vd.of, ids: s.selected, shares: s.shares, name: s.vd.name.trim().slice(0, 60), total_g: this._amount() });
      s.vd = null; s.varKey = r.mix.variant ? r.mix.key : "";
      return true;
    } catch { s.vd.msg = t.varExists; this._render(); return false; }
  }
  _draftBar() {
    const s = this._s, t = this._t;
    if (!s.vd) return "";
    const m = (s.data.mixes || []).find((x) => x.key === s.vd.of);
    return `<div class="card draft"><h2>${esc(t.varOf.replace("{x}", m ? this._mixName(m) : ""))}</h2><p class="muted">${esc(t.varHint)}</p>
      <div class="row"><button class="btn" data-a="varSave"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(t.varSave)}</button>
        <button class="btn sec" data-a="varStop"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div>${s.vd.msg ? `<div class="warn" role="status">${esc(s.vd.msg)}</div>` : ""}</div>`;
  }

  _renderCompare() {
    const s = this._s, t = this._t, list = this._group(s.cmp), root = list[0];
    const back = `<button class="btn sec back" data-a="cmpClose"><ha-icon icon="mdi:chevron-left"></ha-icon>${esc(t.varBack)}</button>`;
    if (list.length < 2) return "";
    const rated = list.filter((m) => m.rating), top = Math.max(0, ...rated.map((m) => m.rating)), best = rated.filter((m) => m.rating === top);
    const done = rated.length === list.length, was = new Map(root.ids.map((id, i) => [id, root.shares?.[i]]));
    const col = (m) => {
      const colors = this._colors(m.ids), last = [...(m.diary || [])].reverse().find((e) => e.result), win = done && best.length === 1 && best[0] === m;
      const rows = m.ids.map((id, i) => {
        const now = m.shares?.[i], old = was.get(id), diff = m !== root && now != null && old != null ? Math.round((now - old) * 10) / 10 : 0;
        const mark = m === root ? "" : !was.has(id) ? `<em>${esc(t.varNew)}</em>` : diff ? `<em>${diff > 0 ? "+" : "−"}${esc(this._num(Math.abs(diff), diff % 1 ? 1 : 0))}</em>` : "";
        return `<div class="cl"><i style="background:${colors[i]}"></i><span title="${esc(this._label(id))}">${esc(this._by[id]?.name || id)}</span><b>${now == null ? "" : `${esc(this._num(now, now % 1 ? 1 : 0))} %`} ${mark}</b></div>`;
      }).join("");
      return `<div class="card cmp ${win ? "win" : ""}"><div class="tag">${win ? `<ha-icon icon="mdi:trophy-outline"></ha-icon>${esc(t.varWin)}` : m === root ? esc(t.varOrig) : "&nbsp;"}</div>
        <span class="mini big">${bowlSvg(colors, m.shares || m.ids.map(() => 1), null, 110)}</span><h2>${esc(this._mixName(m))}</h2>
        <div class="row rate">${this._stars(m.rating || 0, `data-k="${esc(m.key)}"`)}</div>${rows}
        <p class="muted">${this._usedText(m)}</p>${last ? `<p class="muted">${esc(t.varLast)}<br>${esc(last.result)}</p>` : ""}
        <button class="btn sec" data-a="openMix" data-k="${esc(m.key)}"><ha-icon icon="mdi:folder-open-outline"></ha-icon>${esc(t.mxOpen)}</button></div>`;
    };
    return `${back}<div class="ptitle"><h1>${esc(t.varCmp)}</h1><p class="sub">${esc(!done ? t.varRate : best.length > 1 ? t.varTie : `${t.varWin} ${this._mixName(best[0])}`)}</p></div><div class="cmps">${list.map(col).join("")}</div>`;
  }

  // ---- wishes: what must not be in the mix, and who is there ----
  _loadToday() {
    try { const x = JSON.parse(localStorage.getItem("hookah_mixer_today") || "{}"); if (x.day === new Date().toDateString()) return { without: (x.without || []).map(String), guests: (x.guests || []).map(String) }; } catch { /* starts empty */ }
    return { without: [], guests: [] };
  }
  _saveToday() { try { localStorage.setItem("hookah_mixer_today", JSON.stringify({ day: new Date().toDateString(), ...this._s.today })); } catch { /* storage is optional */ } }
  _here() { return (this._s.data?.guests || []).filter((g) => this._s.today.guests.includes(g.id)); }
  _wishes() { return { without: this._s.today.without, guests: this._here().map((g) => g.id) }; }
  // nothing found: name the wishes that count right now
  _noMatchText() {
    const t = this._t, s = this._s, tpl = s.template ? this._tplName(s.template) : "";
    const now = [...new Set([...s.today.without, ...(s.data.avoid || [])])].map((w) => t.wishNot.replace("{x}", this._wishName(w)));
    now.push(...this._here().map((g) => g.name), ...(tpl ? [tpl] : []));
    const fixed = s.selected[0] ? ` ${t.matchFixed.replace("{x}", this._label(s.selected[0]))}` : "";
    return now.length ? `${t.matchNoneW} ${t.matchNow} ${now.join(", ")}.${fixed}` : t.matchNone + fixed;
  }
  _wishing() { const x = this._wishes(); return x.without.length + x.guests.length + (this._s.data.avoid || []).length > 0; }
  _wishName(w) { return w.startsWith("fam:") ? this._t.wishAll.replace("{x}", this._t["fam_" + w.slice(4)] || w.slice(4)) : this._noteName(w); }
  // the same rule as in the engine (wishes.py)
  _wishHits(notes, wishes) {
    return notes.filter((n) => wishes.some((w) => (w.startsWith("fam:") ? this._note?.[n]?.family === w.slice(4) : n === w || n.endsWith(`_${w}`) || (w === "mint" && ["spearmint", "peppermint", "menthol"].includes(n)))));
  }
  _wishChips(list, field) {
    return list.map((w) => { const label = this._t.wishDel.replace("{x}", this._wishName(w)); return `<button class="chip pick wish" data-a="wishDel" data-f="${field}" data-v="${esc(w)}" aria-label="${esc(label)}" title="${esc(label)}">${esc(this._wishName(w))} <ha-icon icon="mdi:close"></ha-icon></button>`; }).join("");
  }
  _wishPick(list, field, label) {
    const d = this._s.data, t = this._t, opt = (v, text) => (list.includes(v) ? "" : `<option value="${esc(v)}">${esc(text)}</option>`);
    const groups = d.families.map((f) => {
      const notes = d.notes.filter((n) => n.family === f).sort((a, b) => a[this._lang].localeCompare(b[this._lang], this._lang)), name = t["fam_" + f] || f;
      return notes.length ? `<optgroup label="${esc(name)}">${opt(`fam:${f}`, t.wishAll.replace("{x}", name))}${notes.map((n) => opt(n.key, n[this._lang])).join("")}</optgroup>` : "";
    }).join("");
    return `<select class="wishsel" data-a="wishAdd" data-f="${field}" aria-label="${esc(label)}"><option value="">${esc(label)}</option>${groups}</select>`;
  }
  _wishList(field) { const s = this._s; return field === "today" ? s.today.without : field === "avoid" ? s.data.avoid : s.gd[field]; }
  async _wishSet(field, list) {
    const s = this._s;
    if (field === "today") { s.today.without = list; this._saveToday(); s.matchMsg = ""; await this._refresh(); return; }
    if (field === "avoid") {
      try { s.data.avoid = (await this._ws("set_avoid", { avoid: list })).avoid; } catch (err) { this._failed(err); }
      await this._refresh();
      return;
    }
    s.gd[field] = list;
    const other = field === "likes" ? "dislikes" : "likes";
    s.gd[other] = s.gd[other].filter((x) => !list.includes(x));
    this._render();
  }

  _wishBox() {
    const s = this._s, t = this._t, never = s.data.avoid || [], guests = s.data.guests || [];
    return `<div class="wishes"><div class="row"><span class="muted">${esc(t.wishToday)}</span>${this._wishChips(s.today.without, "today")}${this._wishPick(s.today.without, "today", t.wishAdd)}</div>
      <div class="row">${guests.length ? `<span class="muted">${esc(t.wishWho)}</span>${guests.map((g) => { const on = s.today.guests.includes(g.id); return `<button class="chip pick ${on ? "on" : ""}" data-a="guestHere" data-id="${esc(g.id)}" aria-pressed="${on}">${esc(g.name)}</button>`; }).join("")}`
        : `<button class="link" data-a="moreItem" data-v="guests">${esc(t.guestNone)}</button>`}</div>
      ${never.length ? `<div class="row"><span class="muted">${esc(t.wishNever)} ${esc(never.map((w) => this._wishName(w)).join(", "))}</span><button class="link" data-a="moreItem" data-v="guests">${esc(t.wishEdit)}</button></div>` : ""}</div>`;
  }

  // does the mix suit the wishes? Chosen by hand anything may be in it, so say it
  _wishNotes(ids) {
    const s = this._s, t = this._t, names = (wishes) => [...new Set(ids.flatMap((id) => this._wishHits(this._by[id].notes, wishes)))].map((n) => this._noteName(n)).join(", ");
    const out = [], no = names([...s.today.without, ...(s.data.avoid || [])]);
    if (no) out.push(`<div class="warn">⚠ ${esc(t.wUnwanted.replace("{n}", no))}</div>`);
    for (const g of this._here()) { const n = names(g.dislikes); if (n) out.push(`<div class="warn">⚠ ${esc(t.wDisliked.replace("{x}", g.name).replace("{n}", n))}</div>`); }
    for (const g of this._here()) { const n = names(g.likes); if (n) out.push(`<div class="glad"><ha-icon icon="mdi:emoticon-happy-outline"></ha-icon>${esc(t.wLiked.replace("{x}", g.name).replace("{n}", n))}</div>`); }
    return out.join("");
  }
  _likedBy(x) { return this._here().filter((g) => this._wishHits(x.notes, g.likes).length).map((g) => g.name).join(", "); }

  _renderGuests() {
    const s = this._s, t = this._t, gd = s.gd, list = s.data.guests || [];
    const never = `<div class="card"><h2>${esc(t.wishNever)}</h2><p class="muted">${esc(t.neverHint)}</p><div class="row">${this._wishChips(s.data.avoid, "avoid")}${this._wishPick(s.data.avoid, "avoid", t.neverAdd)}</div></div>`;
    const part = (field, title, label) => `<h3>${esc(title)}</h3><div class="row">${this._wishChips(gd[field], field)}${this._wishPick(gd[field], field, label)}</div>`;
    const edit = gd ? `<div class="gedit"><input type="text" class="full" id="gname" maxlength="40" placeholder="${esc(t.guestName)}" aria-label="${esc(t.guestName)}" value="${esc(gd.name)}">
        ${part("likes", t.guestLikes, t.guestAddLike)}${part("dislikes", t.guestDislikes, t.guestAddDislike)}${s.gMsg ? `<div class="warn" role="status">${esc(s.gMsg)}</div>` : ""}
        <div class="row" style="margin-top:14px"><button class="btn" data-a="guestSave"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(t.save)}</button><button class="btn sec" data-a="guestCancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button>
        ${gd.id ? `<button class="btn danger" data-a="guestDel" data-id="${esc(gd.id)}"><ha-icon icon="mdi:delete-outline"></ha-icon>${esc(t.del)}</button>` : ""}</div></div>` : "";
    const says = (g) => [g.likes.length ? `${t.guestLikes} ${g.likes.map((w) => this._wishName(w)).join(", ")}` : "", g.dislikes.length ? `${t.guestDislikes} ${g.dislikes.map((w) => this._wishName(w)).join(", ")}` : ""].filter(Boolean);
    const rows = list.filter((g) => g.id !== gd?.id).map((g) => `<div class="item"><div class="main"><div class="t">${esc(g.name)}</div>${(says(g).length ? says(g) : [t.guestEmpty]).map((x) => `<div class="b">${esc(x)}</div>`).join("")}</div>
      <button class="btn sec" data-a="guestEdit" data-id="${esc(g.id)}"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.edit)}</button></div>`).join("");
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreGuests)}</h1></div><div class="card"><h2>${esc(t.guestsTitle)}</h2><p class="muted">${esc(t.guestsHint)}</p>${edit}${rows}
      ${gd ? "" : `<div class="row" style="margin-top:12px"><button class="btn" data-a="guestNew"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.guestNew)}</button></div>`}</div>${never}`;
  }
  async _guestSave() {
    const s = this._s, gd = s.gd;
    try {
      await this._ws("guest_save", { ...(gd.id ? { guest_id: gd.id } : {}), name: gd.name, likes: gd.likes, dislikes: gd.dislikes });
      s.gd = null; s.gMsg = "";
      await this._load();
    } catch { s.gMsg = this._t.guestErr; this._render(); }
  }
  async _guestDelete(id) {
    const s = this._s, g = s.data.guests.find((x) => x.id === id);
    if (!g || !window.confirm(this._t.guestDelQ.replace("{x}", g.name))) return;
    if (!(await this._change("guest_delete", { guest_id: id }, async () => {}))) return;
    s.gd = null; s.today.guests = s.today.guests.filter((x) => x !== id); this._saveToday();
    await this._load();
  }

  // the average stars of the mixes with a tobacco, for all tobaccos at once
  _tobaccoRatings() {
    const sums = new Map();
    for (const m of (this._s.data.mixes || []).filter((x) => x.rating)) for (const id of m.ids) { const [sum, n] = sums.get(id) || [0, 0]; sums.set(id, [sum + m.rating, n + 1]); }
    return (id) => { const [sum, n] = sums.get(id) || [0, 1]; return sum / n; };
  }

  _back() {
    return `<button class="btn sec back" data-a="more"><ha-icon icon="mdi:chevron-left"></ha-icon>${esc(this._t.moreBack)}</button>`;
  }

  // the "More" page: its own page with grouped entries, like the More page of Larder
  _renderMore() {
    const t = this._t;
    const row = (id, label) => `<button class="mrow" data-a="moreItem" data-v="${id}"><ha-icon icon="${ICON[id]}"></ha-icon>${esc(label)}<ha-icon class="go" icon="mdi:chevron-right"></ha-icon></button>`;
    return `<div class="ptitle"><h1>${esc(t.tabMore)}</h1></div><div class="card mgroup"><h3>${esc(t.moreGroupEval)}</h3>${row("stats", t.moreStats)}${row("shopping", t.moreShopping)}${row("bag", t.moreBag)}</div>
      <div class="card mgroup"><h3>${esc(t.moreGroupSetup)}</h3>${row("settings", t.setTitle)}${row("guests", t.moreGuests)}${row("kinds", t.moreKinds)}${row("view", t.moreView)}${row("profiles", t.moreProfiles)}${row("templates", t.moreTemplates)}${row("backup", t.moreBackup)}</div>`;
  }

  // ---- what to buy ----
  async _loadShopping() {
    const s = this._s;
    s.buy = null;
    try { s.buy = await this._ws("shopping"); } catch { s.buy = { error: true }; }
    if (s.tab === "shopping") this._render();
  }

  _renderShopping() {
    const s = this._s, t = this._t, b = s.buy;
    const names = (ids) => ids.filter((i) => this._by[i]).map((i) => this._label(i)).join(" + ");
    let body = `<p class="muted">…</p>`;
    if (b && b.error) body = `<div class="warn">${esc(t.errorLoad)}</div>`;
    else if (b) {
      const missing = b.missing.filter((x) => this._by[x.id]).map((x) => `<div class="item">${this._tin(this._color(x.id), "sm")}<div class="main"><div class="t">${esc(this._label(x.id))} <span class="chip">${x.mixes.length} ${esc(x.mixes.length === 1 ? t.buyMix : t.buyMixes)}</span></div>
        <div class="b">${x.mixes.slice(0, 3).map((m) => esc(m.name || names(m.ids))).join(" · ")}</div></div>${this._cart(x.id)}</div>`).join("");
      const useful = b.useful.filter((x) => this._by[x.id]).map((x) => `<div class="item">${this._tin(this._color(x.id), "sm")}<div class="main"><div class="t">${esc(this._label(x.id))}</div>${this._chips(this._by[x.id].notes)}
        <div class="b">${esc(t.buyPairs.replace("{n}", x.pairs).replace("{m}", b.shelf))}, ${esc(t.buyWith)} ${esc(x.partners.map((i) => this._label(i)).join(", "))}${x.new_notes.length ? ` · ${esc(t.buyNew)} (${esc(x.new_notes.map((n) => this._noteName(n)).join(", "))})` : ""}</div></div>${this._cart(x.id)}</div>`).join("");
      const low = s.data.tobaccos.filter((x) => this._isLow(x)).sort((x, y) => (x.lasts_days ?? 9999) - (y.lasts_days ?? 9999) || (x.stock_g ?? 0) - (y.stock_g ?? 0)).map((x) => {
        const best = (this._product(x.id).stores || [])[0];
        const bits = [x.stock_g != null ? t.leftG.replace("{g}", x.stock_g) : "", this._lastsText(x.id), this._minText(x.id), best ? `${best.store} ${this._money(best.price)}` : ""].filter(Boolean);
        return `<div class="item">${this._tin(this._color(x.id), "sm")}<div class="main"><div class="t">${esc(this._label(x.id))}</div><div class="b">${esc(bits.join(" · "))}</div></div>${this._cart(x.id)}</div>`;
      }).join("");
      body = `${this._todoBox()}${s.slMsg ? `<p id="slmsg"><b>${esc(s.slMsg)}</b></p>` : ""}${low ? `<h3>${esc(t.buyLow)}</h3><p class="muted">${esc(t.buyLowHint)}</p>${low}` : ""}<h3 style="margin-top:16px">${esc(t.buyMissing)}</h3><p class="muted">${esc(missing ? t.buyMissingHint : t.buyMissingNone)}</p>${missing}
        <h3 style="margin-top:16px">${esc(t.buyUseful)}</h3><p class="muted">${esc(useful ? t.buyUsefulHint : t.buyFew)}</p>${useful}`;
    }
    return `${this._back()}<div class="card"><h2>${esc(t.moreShopping)}</h2><p class="muted">${esc(t.buyIntro)}</p>${body}</div>`;
  }

  // ---- shopping list ----
  _cart(id) { return `<button class="btn sec" data-a="slAdd" data-id="${esc(id)}" title="${esc(this._t.slAdd)}" aria-label="${esc(this._t.slAdd)}"><ha-icon icon="mdi:cart-plus"></ha-icon></button>`; }

  // Larder chooses the list itself; else a to-do list that can take entries (feature 1)
  _todoBox() {
    const s = this._s, t = this._t;
    if (this._can("shopping")) return "";
    const lists = Object.values(this._hass.states || {}).filter((x) => x.entity_id.startsWith("todo.") && (Number(x.attributes.supported_features) || 0) & 1);
    if (!lists.length) return `<p class="muted">${esc(t.slNoTodo)}</p>`;
    return `<div class="row"><label class="muted" title="${esc(t.slPickHint)}">${esc(t.slPick)} <select id="todolist"><option value="">${esc(t.slPickNone)}</option>${lists.map((x) => `<option value="${esc(x.entity_id)}" ${x.entity_id === s.data.todo_list ? "selected" : ""}>${esc(x.attributes.friendly_name || x.entity_id)}</option>`).join("")}</select></label></div>`;
  }

  async _setTodo(id) {
    const s = this._s;
    try { await this._ws("set_todo_list", { entity_id: id }); s.data.todo_list = id; s.slMsg = ""; } catch { s.slMsg = this._t.slErr; }
    this._render();
  }

  async _shopAdd(id) {
    const s = this._s, t = this._t, n = this._label(id);
    const show = () => { this._render(); this.shadowRoot.getElementById("slmsg")?.scrollIntoView({ block: "center" }); };
    if (!this._can("shopping") && !s.data.todo_list) { s.slMsg = t.slNoList; show(); return; }
    if (!window.confirm(t.slAsk.replace("{n}", n))) return;
    try {
      const r = await this._ws("shopping_add", { tobacco_id: id });
      s.slMsg = (r.already ? t.slAlready : t.slDone).replace("{n}", n).replace("{l}", r.list);
    } catch (err) { s.slMsg = err?.code === "no_list" ? t.slNoList : `${t.slErr}: ${err?.message || ""}`; }
    show();
  }

  // ---- travel bag ----
  async _loadBag() {
    const s = this._s;
    s.bag = s.bag || { ...s.data.bag, bowls: { ...s.data.bag.bowls } };
    const bowls = Object.fromEntries(Object.entries(s.bag.bowls).filter(([k, n]) => n > 0 && s.data.mixes.some((m) => m.key === k)));
    try {
      s.bagRes = await this._ws("bag", { bowls, ...(s.bag.bowl_g ? { bowl_g: s.bag.bowl_g } : {}) });
      s.bag = { ...s.bagRes.bag };
    } catch { s.bagRes = { error: true, rows: [] }; }
    if (s.tab !== "bag") return;
    // the next field is already in use when the answer comes: keep it, and what was typed there
    const at = this.shadowRoot.activeElement, key = at?.dataset?.a === "bagN" ? at.dataset.k : "", typed = at?.value;
    this._render();
    const again = key ? [...this.shadowRoot.querySelectorAll('[data-a="bagN"]')].find((x) => x.dataset.k === key) : null;
    if (again) { again.focus(); if (again.value !== typed) again.value = typed; again.select(); }
  }

  _bagCopy() {
    const s = this._s, t = this._t, b = s.bag;
    const mixes = s.data.mixes.filter((m) => b.bowls[m.key]).map((m) => `${b.bowls[m.key]}× ${this._mixName(m)}`);
    this._copy([t.moreBag, ...mixes, "", ...s.bagRes.rows.map((x) => `- ${this._label(x.id)}: ${this._num(x.grams)} ${t.g}`)].join("\n"));
  }

  _renderBag() {
    const s = this._s, t = this._t, b = s.bag || s.data.bag, r = s.bagRes;
    const known = (s.data.mixes || []).filter((m) => (!m.suggested || b.bowls[m.key]) && m.ids.every((id) => this._by[id]));
    const mixes = [...known].sort((x, y) => Number(y.favorite) - Number(x.favorite) || (y.rating || 0) - (x.rating || 0) || this._mixName(x).localeCompare(this._mixName(y)));
    const rows = mixes.map((m) => `<div class="item"><div class="main"><div class="t">${m.favorite ? `<span class="heart on" style="cursor:default"><ha-icon icon="mdi:heart"></ha-icon></span> ` : ""}${esc(this._mixName(m))}</div>
        <div class="b">${m.name ? `${esc(m.ids.map((id) => this._label(id)).join(" + "))}<br>` : ""}${esc([m.rating ? "★".repeat(m.rating) : "", this._bowlsText(this._bowls(m.ids, m.shares))].filter(Boolean).join(" · "))}</div></div>
        <input type="number" min="0" max="99" step="1" inputmode="numeric" style="width:64px" aria-label="${esc(t.bagBowls)}" data-a="bagN" data-k="${esc(m.key)}" value="${esc(b.bowls[m.key] || "")}" placeholder="0"></div>`).join("");
    let out = `<p class="muted">…</p>`;
    if (r) {
      out = r.error ? `<div class="warn">${esc(t.errorLoad)}</div>` : !r.rows.length ? `<p class="muted">${esc(t.bagEmpty)}</p>` : `<p>${esc(t.bagTotal.replace("{n}", r.bowls).replace("{g}", this._num(r.total_g)))}</p>
        ${r.rows.map((x) => `<div class="item">${this._tin(this._color(x.id), "sm")}<div class="main"><div class="t">${esc(this._label(x.id))}</div>
          <div class="${x.missing_g ? "warn" : "b"}">${esc(x.missing_g == null ? t.bagUnknown : x.missing_g ? t.bagShort.replace("{g}", this._num(x.missing_g)) : t.bagOk)}</div></div>
          <b style="white-space:nowrap">${this._num(x.grams)} ${esc(t.g)}</b>${x.missing_g ? this._cart(x.id) : ""}</div>`).join("")}
        <div class="row" style="margin-top:10px"><button class="btn sec" data-a="bagCopy"><ha-icon icon="mdi:content-copy"></ha-icon>${esc(t.bagCopy)}</button>
          <button class="btn sec" data-a="bagClear"><ha-icon icon="mdi:close"></ha-icon>${esc(t.bagClear)}</button></div>`;
    }
    const todo = r?.rows?.some((x) => x.missing_g) ? this._todoBox() : "";
    return `${this._back()}<div class="card"><h2>${esc(t.moreBag)}</h2><p class="muted">${esc(t.bagIntro)}</p>
      <label class="muted">${esc(t.bagBowlG)} <input type="number" id="bagg" min="1" max="500" step="0.5" style="width:76px" value="${esc(b.bowl_g || s.data.bowl_g || 20)}"></label>
      ${rows || `<p class="muted">${esc(t.bagNone)}</p>`}</div>
      <div class="card"><h2>${esc(t.bagPack)}</h2>${todo}${s.slMsg ? `<p id="slmsg"><b>${esc(s.slMsg)}</b></p>` : ""}${out}</div>`;
  }

  // ---- own recipe templates ----
  _tplName(id) { return (this._s.data.templates || []).find((x) => x.id === id)?.name || this._t["tpl_" + id] || id; }

  _tplSlots(x) {
    const t = this._t;
    return x.slots.map((sl) => `<span class="chip">${esc(t["role_" + sl.role])}: ${esc(sl.families.map((f) => t["fam_" + f] || f).join(" / "))}${sl.optional ? ` (${esc(t.tplOptional)})` : ""}</span>`).join("");
  }

  _tplDraft(x, copy = false) {
    const slots = x ? x.slots.map((sl) => ({ ...sl, families: [...sl.families] })) : [{ role: "base", families: [], optional: false }, { role: "partner", families: [], optional: false }];
    return { id: x && x.own && !copy ? x.id : null, name: x ? (x.own && !copy ? x.name : `${this._tplName(x.id)} 2`) : "", direction: x?.direction || "sweet", slots };
  }

  async _tplFromMix() {
    const s = this._s, m = this._mixEntry(s.selected);
    try {
      const r = await this._ws("template_draft", { ids: s.selected });
      if (!r.draft) { s.matchMsg = this._t.tplNoDraft; this._render(); return; }
      s.td = { id: null, name: (m?.name || "").slice(0, 40), ...r.draft };
      s.tab = "templates"; s.tplMsg = "";
      this._render();
      window.scrollTo(0, 0);
    } catch { s.matchMsg = this._t.tplErr; this._render(); }
  }

  async _tplSave() {
    const s = this._s, t = this._t, d = s.td;
    const slots = d.slots.map((sl, i) => ({ role: sl.role, families: sl.role === "fresh" ? [] : sl.families, optional: i > 0 && !!sl.optional }));
    if (!d.name.trim() || slots.some((sl) => sl.role !== "fresh" && !sl.families.length)) { s.tplMsg = t.tplBad; this._render(); return; }
    if (s.data.templates.some((x) => x.own && x.id !== d.id && x.name.toLowerCase() === d.name.trim().toLowerCase())) { s.tplMsg = t.tplTaken; this._render(); return; }
    try {
      const r = await this._ws("template_save", { ...(d.id ? { template_id: d.id } : {}), name: d.name.trim(), direction: d.direction, slots });
      s.data.templates = r.templates; s.td = null; s.tplMsg = "";
    } catch (err) { s.tplMsg = `${t.tplErr}: ${err?.message || ""}`; }
    this._render();
  }

  async _tplDelete(id) {
    const s = this._s, t = this._t;
    if (!window.confirm(t.tplDelAsk.replace("{n}", this._tplName(id)))) return;
    try {
      const r = await this._ws("template_delete", { template_id: id });
      s.data.templates = r.templates;
      if (s.template === id) s.template = "";
      if (s.td?.id === id) s.td = null;
    } catch (err) { s.tplMsg = `${t.tplErr}: ${err?.message || ""}`; }
    this._render();
  }

  _tplForm() {
    const s = this._s, t = this._t, d = s.td;
    const fams = s.data.families.filter((f) => f !== "fresh_cool" && t["fam_" + f]);
    const cooled = d.slots.findIndex((sl) => sl.role === "fresh");
    const slot = (sl, i) => {
      const roles = i === 0 ? ["base"] : ["partner", "accent", ...(cooled < 0 || cooled === i ? ["fresh"] : [])];
      return `<div class="why" style="margin-top:10px"><div class="row sp"><label class="muted">${esc(t.tplRole)}
          <select data-a="tplrole" data-i="${i}" ${i === 0 ? "disabled" : ""}>${roles.map((x) => `<option value="${x}" ${x === sl.role ? "selected" : ""}>${esc(t["role_" + x])}</option>`).join("")}</select></label>
        ${i === 0 ? "" : `<label class="muted"><input type="checkbox" data-a="tplopt" data-i="${i}" ${sl.optional ? "checked" : ""}> ${esc(t.tplOptional)}</label>`}
        ${i > 0 && d.slots.length > 2 ? `<button class="btn sec" data-a="tplSlotDel" data-i="${i}" title="${esc(t.del)}" aria-label="${esc(t.del)}"><ha-icon icon="mdi:close"></ha-icon></button>` : ""}</div>
        ${sl.role === "fresh" ? `<p class="muted" style="margin:6px 0 0">${esc(t.tplCool)}</p>` : `<p class="muted" style="margin:6px 0 0">${esc(t.tplFams)}</p><div class="chips">${fams.map((f) => `<span class="chip pick ${sl.families.includes(f) ? "on" : ""}" data-a="tplFam" data-i="${i}" data-v="${f}">${esc(t["fam_" + f])}</span>`).join("")}</div>`}</div>`;
    };
    return `<div class="card"><h2>${esc(d.id ? this._tplName(d.id) : t.tplNew)}</h2><div class="row">
        <label class="muted">${esc(t.tplName)} <input type="text" id="tplname" maxlength="40" value="${esc(d.name)}"></label>
        <label class="muted">${esc(t.tplDir)} <select id="tpldir">${["sweet", "tart", "fresh", "rich"].map((x) => `<option value="${x}" ${x === d.direction ? "selected" : ""}>${esc(t["dir_" + x])}</option>`).join("")}</select></label></div>
      ${d.slots.map(slot).join("")}${s.tplMsg ? `<div class="warn" style="margin-top:10px">${esc(s.tplMsg)}</div>` : ""}
      <div class="row" style="margin-top:12px"><button class="btn" data-a="tplSave"><ha-icon icon="mdi:check"></ha-icon>${esc(t.save)}</button>
        ${d.slots.length < 5 ? `<button class="btn sec" data-a="tplAdd"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.tplAddSlot)}</button>` : ""}
        <button class="btn sec" data-a="tplCancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>`;
  }

  _renderTemplates() {
    const s = this._s, t = this._t, all = s.data.templates || [];
    if (s.td) return `${this._back()}${this._tplForm()}`;
    const row = (x) => `<div class="item wrapit"><div class="main"><div class="t">${esc(this._tplName(x.id))} <small class="muted">· ${esc(t["dir_" + x.direction])}</small></div><div class="chips">${this._tplSlots(x)}</div></div>
      <div class="act">${x.own ? `<button class="btn sec" data-a="tplEdit" data-id="${esc(x.id)}"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.edit)}</button>` : ""}
        <button class="btn sec" data-a="tplCopy" data-id="${esc(x.id)}"><ha-icon icon="mdi:content-copy"></ha-icon>${esc(t.tplCopy)}</button>
        ${x.own ? `<button class="btn danger" data-a="tplDel" data-id="${esc(x.id)}" title="${esc(t.del)}" aria-label="${esc(t.del)}"><ha-icon icon="mdi:delete-outline"></ha-icon></button>` : ""}</div></div>`;
    const own = all.filter((x) => x.own);
    return `${this._back()}<div class="card"><h2>${esc(t.moreTemplates)}</h2><p class="muted">${esc(t.tplIntro)}</p>${s.tplMsg ? `<div class="warn">${esc(s.tplMsg)}</div>` : ""}
      <h3>${esc(t.tplOwn)}</h3>${own.map(row).join("") || `<p class="muted">${esc(t.tplOwnNone)}</p>`}
      <div class="row" style="margin-top:8px"><button class="btn" data-a="tplNew"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.tplNew)}</button></div>
      <h3 style="margin-top:16px">${esc(t.tplBuiltin)}</h3>${all.filter((x) => !x.own).map(row).join("")}</div>`;
  }

  // ---- backup and restore ----
  async _bkSave() {
    const s = this._s;
    try {
      const r = await this._ws("backup_export");
      const day = new Date().toLocaleDateString("sv-SE");
      this._saveFile(JSON.stringify(r.backup, null, 1), `mixmaker-backup-${day}.json`, "application/json");
    } catch { s.bk = { msg: this._t.errorLoad }; this._render(); }
  }

  async _bkFile(file) {
    if (!file) return;
    const s = this._s, t = this._t;
    if (file.size > 3500000) { s.bk = { msg: t.bkBig }; this._render(); return; }
    let backup;
    try { backup = JSON.parse(await file.text()); } catch { s.bk = { msg: t.bkBad }; this._render(); return; }
    try { s.bk = { backup, prev: await this._ws("backup_preview", { backup }) }; }
    catch { s.bk = { msg: Number(backup?.version) > 1 ? t.bkNewer : t.bkBad }; }
    this._render();
  }

  async _bkRestore() {
    const s = this._s, t = this._t, backup = s.bk?.backup;
    if (!backup || !window.confirm(t.bkAsk)) return;
    try {
      await this._ws("backup_restore", { backup, confirm: true });
      s.bk = { msg: t.bkDone };
      // nothing on the screen may point to data that is gone
      Object.assign(s, { vd: null, varKey: "", cmp: "", gd: null, selected: [], shares: null, mix: null, template: "", usedTemplate: "", base: null, mixTob: [], subs: {}, sharing: null, dd: {}, dOpen: {}, editing: null, stats: null, hist: null, td: null, bag: null, bagRes: null, why: null });
      await this._load();
      this._fixRounds();
    } catch (err) { s.bk = { msg: `${t.bkErr}: ${err?.message || ""}` }; }
    this._render();
  }

  _renderBackup() {
    const s = this._s, t = this._t, b = s.bk, p = b?.prev;
    const keys = ["shelf", "custom", "overrides", "mixes", "diary", "guests", "templates", "heads", "extras", "events"];
    const prev = p ? `<div class="why" style="margin-top:10px"><b>${p.created ? `${esc(t.bkFrom)} ${esc(this._date(p.created))}` : esc(t.bkFile)}</b>${p.app_version ? ` <span class="muted">Mixmaker ${esc(p.app_version)}</span>` : ""}
        <div class="bkrow muted"><span></span><span>${esc(t.bkNow)}</span><span>${esc(t.bkFile)}</span></div>
        ${keys.map((k) => `<div class="bkrow"><span>${esc(t["bk_" + k])}</span><span class="muted">${esc(p.now[k])}</span><b>${esc(p.file[k])}</b></div>`).join("")}
        <div class="warn" style="margin-top:10px">${esc(t.bkWarn)}</div>
        <div class="row" style="margin-top:10px"><button class="btn danger" data-a="bkGo"><ha-icon icon="mdi:backup-restore"></ha-icon>${esc(t.bkGo)}</button>
          <button class="btn sec" data-a="bkSave"><ha-icon icon="mdi:download"></ha-icon>${esc(t.bkSave)}</button>
          <button class="btn sec" data-a="bkCancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>` : "";
    return `${this._back()}<div class="card"><h2>${esc(t.moreBackup)}</h2><p class="muted">${esc(t.bkIntro)}</p>
      <h3>${esc(t.bkSaveTitle)}</h3><div class="row"><button class="btn" data-a="bkSave"><ha-icon icon="mdi:download"></ha-icon>${esc(t.bkSave)}</button></div>
      <h3 style="margin-top:16px">${esc(t.bkRestoreTitle)}</h3><p class="muted">${esc(t.bkRestoreHint)}</p>
      <div class="row"><button class="btn sec" data-a="bkPick"><ha-icon icon="mdi:file-upload-outline"></ha-icon>${esc(t.bkPick)}</button></div>
      <input type="file" id="bkfile" accept=".json,application/json" hidden>
      ${b?.msg ? `<p><b>${esc(b.msg)}</b></p>` : ""}${prev}</div>`;
  }

  // ---- how the mixer looks ----
  async _setView(v) {
    const s = this._s, before = s.data.mixer_view;
    s.data.mixer_view = v; s.viewMsg = "";
    this._render();
    try { await this._ws("set_view", { view: v }); } catch { s.data.mixer_view = before; s.viewMsg = this._t.viewErr; this._render(); }
  }

  // the values that used to be only at the source of the shelf; they are still there as well
  _renderSettings() {
    const t = this._t, L = this._s.data.larder;
    const num = (id, label, top, v, hint) => `<label class="setrow"><span>${esc(label)}${hint ? `<small>${esc(hint)}</small>` : ""}</span><span class="row" style="flex-wrap:nowrap"><input type="number" id="${id}" min="1" max="${top}" step="1" style="width:76px" value="${esc(v)}"> ${esc(t.g)}</span></label>`;
    const row = (id, label) => `<button class="mrow" data-a="moreItem" data-v="${id}"><ha-icon icon="${ICON[id]}"></ha-icon>${esc(label)}<ha-icon class="go" icon="mdi:chevron-right"></ha-icon></button>`;
    return `${this._back()}<div class="card"><h2>${esc(t.setTitle)}</h2><p class="muted">${esc(t.setIntro)}</p>${num("lowg", t.lowSet, 1000, L.low_g, "")}${num("packg", t.packSet, 5000, L.pack_g, t.packHint)}</div>
      <div class="card mgroup"><h3>${esc(t.setMore)}</h3>${row("view", t.moreView)}${row("guests", t.moreGuests)}${row("profiles", t.moreProfiles)}</div>`;
  }
  _renderView() {
    const s = this._s, t = this._t, colors = ["#F7A325", "#F3D32B", "#35C4A3"];
    const pic = (v) => (v === "bowl" ? `<span class="vpic">${bowlSvg(colors, [60, 30, 10], null, 92)}</span>`
      : `<span class="vpic" style="background:radial-gradient(circle at 30% 40%,${colors[0]},transparent 60%),radial-gradient(circle at 80% 20%,${colors[1]},transparent 55%),radial-gradient(circle at 70% 85%,${colors[2]},transparent 50%)"><b>8,7</b></span>`);
    return `${this._back()}<div class="card"><h2>${esc(t.moreView)}</h2><p class="muted">${esc(t.viewIntro)}</p>${s.viewMsg ? `<div class="warn">${esc(s.viewMsg)}</div>` : ""}
      <div class="views" role="radiogroup" aria-label="${esc(t.moreView)}">${["smoke", "bowl"].map((v) => `<button class="view ${s.data.mixer_view === v ? "on" : ""}" role="radio" aria-checked="${s.data.mixer_view === v}" data-a="setView" data-v="${v}">${pic(v)}<span><strong>${esc(t["view_" + v])}</strong><br>${esc(t["viewDesc_" + v])}</span></button>`).join("")}</div></div>`;
  }

  _renderProfiles() {
    const t = this._t;
    return `${this._back()}<div class="card"><h2>${esc(t.profilesTitle)}</h2><p class="muted" style="margin:4px 0 8px">${esc(t.profilesIntro)}</p>${this._headsEditor(true)}</div>`;
  }

  // your taste: bars for the notes of well rated and badly rated mixes
  _tasteCard() {
    const t = this._t, p = this._s.data.taste;
    if (!p || !p.rated) return "";
    const bars = (list, cls) => list.map((x) => `<div class="tbar"><span class="tn">${this._chip(x.note)}</span>
      <span class="tt"><span class="tf ${cls}" style="width:${Math.max(6, Math.round(Math.abs(x.score) * 100))}%"></span></span><span class="tm muted">${x.mixes}×</span></div>`).join("");
    const body = p.liked.length || p.disliked.length
      ? `${p.liked.length ? `<h3 style="margin:8px 0 2px">${esc(t.tasteLiked)}</h3>${bars(p.liked, "up")}` : ""}${p.disliked.length ? `<h3 style="margin:10px 0 2px">${esc(t.tasteDisliked)}</h3>${bars(p.disliked, "down")}` : ""}`
      : `<p class="muted">${esc(t.tasteFew)}</p>`;
    return `<div class="card"><h2>${esc(t.tasteTitle)} <small>· ${esc(p.rated === 1 ? t.rated1 : `${p.rated} ${t.tasteRated}`)}</small></h2>${body}<p class="muted" style="margin:8px 0 0">${esc(t.tasteHint)}</p></div>`;
  }

  // a line per missing tobacco of a saved mix, with stand-ins on request
  _subsHtml(m) {
    const s = this._s, t = this._t;
    return m.ids.filter((id) => this._by[id] && !this._by[id].owned).map((id) => {
      const k = `${m.key}:${id}`, r = s.subs[k];
      let body;
      if (r === "loading") body = `<span class="muted">…</span>`;
      else if (Array.isArray(r)) {
        body = r.length ? r.map((x) => `<div class="row" style="margin:4px 0 0"><span class="t" style="font-size:14px">${esc(this._label(x.id))}</span>
          <span class="muted">${esc(t.subFit)} ${esc(this._num(x.score))} · ${esc(t.subSim)} ${Math.round(x.similarity * 100)} %</span>
          <button class="btn sec" data-a="subSwap" data-k="${esc(m.key)}" data-m="${esc(id)}" data-id="${esc(x.id)}"><ha-icon icon="mdi:swap-horizontal"></ha-icon>${esc(t.subSwap)}</button></div>`).join("")
          : `<span class="muted">${esc(t.subNone)}</span>`;
      } else body = `<button class="btn sec" data-a="subFind" data-k="${esc(m.key)}" data-id="${esc(id)}"><ha-icon icon="mdi:swap-horizontal-bold"></ha-icon>${esc(t.subFind)}</button>`;
      return `<div class="why" style="margin-top:6px"><b>${esc(this._label(id))}</b> <span class="muted">${esc(t.subMissing)}</span><div>${body}</div></div>`;
    }).join("");
  }

  // how many bowls the stock is good for: the scarcest tobacco counts; null when the grams are not known
  _bowls(ids, shares) {
    const g = this._s.data.bowl_g;
    if (!g || !shares || shares.length !== ids.length || this._s.data.larder.status !== "ok") return null;
    let n = Infinity;
    for (let i = 0; i < ids.length; i++) {
      const x = this._by[ids[i]];
      if (!x || !x.owned || x.stock_g == null) return null;
      if (shares[i] > 0) n = Math.min(n, x.stock_g / ((g * shares[i]) / 100));
    }
    return n === Infinity ? null : Math.floor(n + 1e-6);
  }
  _bowlsText(n) { const t = this._t; return n == null ? "" : n < 1 ? t.bowls0 : n === 1 ? t.bowls1 : t.bowlsN.replace("{n}", n); }
  _bowlsHtml(ids, shares) {
    const text = this._bowlsText(this._bowls(ids, shares));
    return text ? `<div class="muted" title="${esc(this._t.bowlsHint.replace("{g}", this._s.data.bowl_g))}">${esc(text.charAt(0).toUpperCase() + text.slice(1))}</div>` : "";
  }

  // why the use-up mix chose these tobaccos
  _whyUse(ids) {
    const s = this._s, t = this._t, w = s.why;
    if (!w || w.key !== this._mixKey(ids) || !w.list.length) return "";
    const text = (r) => (r.kind === "expires" && r.value === 0 ? t.uu_today : t[`uu_${r.kind}`].replace("{n}", r.value));
    return `<div class="why" id="useupwhy"><b>${esc(t.useUpTitle)}</b>${w.list.map((x) => `<div>${esc(this._label(x.id))}: ${esc(x.reasons.map(text).join(", "))}</div>`).join("")}</div>`;
  }

  // a suggestion moves to the own mixes
  async _keepMix(key) {
    const m = (this._s.data.mixes || []).find((x) => x.key === key);
    if (!m) return;
    await this._change("mix_save", { ids: m.ids, key }, () => this._reloadMixes());
  }
  _mixRowCost(m) {
    if (!m.total_g || !m.shares || m.shares.length !== m.ids.length) return "";
    return this._costLine(m.ids, m.shares.map((p) => (m.total_g * p) / 100));
  }

  _renderMixes() {
    const s = this._s, t = this._t;
    if (s.cmp) { const page = this._renderCompare(); if (page) return page; s.cmp = ""; }
    const words = (s.mixQ || "").trim().toLowerCase().split(/\s+/).filter(Boolean);
    const hay = (m) => `${m.name || ""} ${m.note || ""} ${m.ids.map((id) => this._label(id)).join(" ")} ${(m.diary || []).map((e) => this._diaryLines(e).join(" ")).join(" ")}`.toLowerCase();
    const known = (s.data.mixes || []).filter((m) => m.ids.every((id) => this._by[id])), all = known.filter((m) => !m.suggested), made = known.filter((m) => m.suggested);
    const list = all.filter((m) => (!s.onlyFav || m.favorite) && s.mixTob.every((id) => m.ids.includes(id)) && words.every((w) => hay(m).includes(w)));
    const inMixes = [...new Set(all.flatMap((m) => m.ids))].filter((id) => !s.mixTob.includes(id)).sort((a, b) => this._label(a).localeCompare(this._label(b)));
    const tobFilter = `<div class="row" style="margin:6px 0">${s.mixTob.map((id) => `<span class="chip pick on" data-a="tobFilterDel" data-id="${esc(id)}" title="${esc(t.mixFilterClear)}">${esc(this._label(id))} ✕</span>`).join("")}
      <select id="mixtob" aria-label="${esc(t.mixFilter)}"><option value="">${esc(s.mixTob.length ? t.mixFilter : t.mixFilterPick)}</option>${inMixes.map((id) => `<option value="${esc(id)}">${esc(this._label(id))}</option>`).join("")}</select></div>`;
    const origin = (m) => m.of && all.find((x) => x.key === m.of);
    const rows = list.map((m) => `<div class="item wrapit"><span class="mini">${bowlSvg(this._colors(m.ids), m.shares || m.ids.map(() => 1), null, 60)}</span><div class="main">
        <div class="t">${m.name ? `${esc(m.name)} <small class="muted">· ` : ""}${m.ids.map((id) => esc(this._label(id))).join(" + ")}${m.name ? "</small>" : ""}</div>
        ${origin(m) ? `<div class="b">${esc(t.varOf.replace("{x}", this._mixName(origin(m))))}</div>` : ""}${m.note ? `<div class="why">${esc(m.note)}</div>` : ""}${this._subsHtml(m)}${this._mixRowCost(m)}${this._bowlsHtml(m.ids, m.shares)}
        <div class="b">${m.total_g ? esc(this._num(m.total_g)) + " " + esc(t.g) + " · " : ""}${this._usedText(m)}</div>
        <div class="row">${this._stars(m.rating || 0, `data-k="${esc(m.key)}"`)}
          <span class="heart ${m.favorite ? "on" : ""}" data-a="fav" data-k="${esc(m.key)}" title="${esc(t.mxFav)}"><ha-icon icon="${m.favorite ? "mdi:heart" : "mdi:heart-outline"}"></ha-icon></span></div></div>
        <button class="btn sec" data-a="shareMix" data-k="${esc(m.key)}" title="${esc(t.shShare)}"><ha-icon icon="mdi:share-variant-outline"></ha-icon></button>
        <button class="btn sec" data-a="openMix" data-k="${esc(m.key)}"><ha-icon icon="mdi:folder-open-outline"></ha-icon>${esc(t.mxOpen)}</button>
        <button class="btn sec" data-a="delMix" data-k="${esc(m.key)}" title="${esc(t.mxDelete)}"><ha-icon icon="mdi:delete-outline"></ha-icon></button>
        <div class="full"><div class="row"><button class="btn sec" data-a="varTry" data-k="${esc(m.key)}"><ha-icon icon="mdi:source-branch"></ha-icon>${esc(t.varTry)}</button>
          ${this._group(this._root(m)).length > 1 ? `<button class="btn sec" data-a="cmp" data-k="${esc(this._root(m))}"><ha-icon icon="mdi:compare-horizontal"></ha-icon>${esc(t.varCmp)}</button>` : ""}</div>${this._diaryHtml(m)}</div></div>`).join("");
    const shown = s.sugAll ? made : made.slice(0, 5);
    const sugCard = made.length ? `<div class="card"><h2>${esc(t.sugTitle)}</h2><p class="muted" style="margin:4px 0">${esc(t.sugHint)}</p>${shown.map((m) => `<div class="item sug"><span class="mini">${bowlSvg(this._colors(m.ids), m.shares || m.ids.map(() => 1), null, 40)}</span><div class="main"><div class="t">${esc(m.ids.map((id) => this._label(id)).join(" + "))}</div><div class="b">${esc(this._date(m.ts))}</div></div>
        <div class="row"><button class="btn sec" data-a="openMix" data-k="${esc(m.key)}"><ha-icon icon="mdi:folder-open-outline"></ha-icon>${esc(t.mxOpen)}</button><button class="btn sec" data-a="keepMix" data-k="${esc(m.key)}"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(t.mxKeep)}</button>
        <button class="btn sec" data-a="delMix" data-k="${esc(m.key)}" title="${esc(t.mxDelete)}" aria-label="${esc(t.mxDelete)}"><ha-icon icon="mdi:delete-outline"></ha-icon></button></div></div>`).join("")}
      ${shown.length < made.length ? `<button class="btn sec" style="margin-top:8px" data-a="sugAll">${esc(t.sugAll.replace("{n}", made.length))}</button>` : ""}</div>` : "";
    return `<div class="ptitle"><h1>${esc(t.tabMixes)}</h1><p class="sub">${esc(t.mixCount.replace("{n}", all.length))}</p></div>${this._shareCard()}${this._tasteCard()}<div class="card"><p class="muted">${esc(t.mxHint)}</p>
      <div class="row"><input type="text" class="full" style="flex:1;min-width:160px" id="mq" placeholder="${esc(t.mxSearch)}" value="${esc(s.mixQ || "")}">
        <label class="muted"><input type="checkbox" id="onlyfav" ${s.onlyFav ? "checked" : ""}> ${esc(t.mxOnlyFav)}</label></div>${tobFilter}
      ${rows || `<p class="muted">${esc(t.mxEmpty)}</p>`}</div>${sugCard}${this._importCard()}`;
  }

  _renderMix() {
    const s = this._s, t = this._t;
    const sel = s.selected.map((id) => this._selRow(this._by[id])).join("");
    const shelfCount = s.data.tobaccos.filter((x) => x.owned).length;

    let list = "";
    if (!shelfCount && s.onlyShelf) list = `<p class="muted">${esc(t.emptyShelf)}</p>`;
    else if (!s.selected.length) {
      const pk = this._picker("mix", s.data.tobaccos.filter((x) => !s.onlyShelf || x.owned));
      list = `${pk.controls}${pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : ""}${pk.items.map((x) => this._tobaccoRow(x, `<button class="btn sec" data-a="add" data-id="${esc(x.id)}"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.add)}</button>`)).join("")}${pk.more}`;
    } else if (s.sugg.length) {
      // search and filters stay available: they narrow down what fits the selection (best fit first)
      const byId = new Map(s.sugg.map((g, i) => [g.id, { g, i }]));
      const fit = new Map(s.sugg.map((g, i) => [g.id, i]));
      const pk = this._picker("mix", s.sugg.map((g) => this._by[g.id]).filter(Boolean), fit);
      list = pk.controls + (pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : "") + pk.items.map((x) => {
        const g = byId.get(x.id).g;
        const fan = this._likedBy(x);
        const why = [fan ? t.likesIt.replace("{x}", fan) : "", ...g.reasons.slice(0, 2).map((r) => this._reasonText(r))].filter(Boolean).join(" · ");
        return this._tobaccoRow(x, `<span class="score ${this._scoreCls(g.score)}">${esc(this._num(g.score))}</span><button class="btn sec" data-a="add" data-id="${esc(x.id)}"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.add)}</button>`, why);
      }).join("") + pk.more;
    } else list = `<p class="muted">${esc(t.nothingFits)}</p>`;

    const L = s.data.larder;
    const places = L.status === "ok" && L.areas.length ? this._placeChips() : "";
    const mixed = s.selected.length >= 2 && !!s.mix;
    const selCard = `<div class="card">
      <div class="row sp"><h2>${esc(mixed ? t.optsTitle : t.selected)}</h2>${s.selected.length ? `<button class="btn sec" data-a="clear"><ha-icon icon="mdi:close"></ha-icon>${esc(t.clear)}</button>` : ""}</div>
      ${sel || `<p class="muted" style="margin:8px 0 0">${esc(t.pickFirst)}</p>`}
      <div class="row" style="margin-top:14px">
        ${mixed ? "" : `<button class="btn" data-a="match" ${shelfCount ? "" : "disabled"}><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(t.matchBtn)}</button>${shelfCount ? "" : `<span class="muted">${esc(t.shelfFirst)}</span>`}`}
        <label class="muted">${esc(t.matchSize)}
          <select id="size" ${s.template ? "disabled" : ""}>${[2, 3, 4].map((n) => `<option value="${n}" ${n === s.size ? "selected" : ""}>${n}</option>`).join("")}</select></label>
        <label class="muted" title="${esc(t.useUpHint)}"><input type="checkbox" id="useup" ${s.useUp ? "checked" : ""}> ${esc(t.useUp)}</label>
      </div>${this._wishBox()}${this._templateBox()}
      ${s.matchMsg && s.selected.length < 2 ? `<div class="warn" role="status">${esc(s.matchMsg)}</div>` : ""}${places}
    </div>`;
    const fitsCard = `<div class="card">
      <div class="row sp"><h2>${esc(s.selected.length ? t.fitsNow : t.pickList)}</h2>
        <label class="muted"><input type="checkbox" id="only" ${s.onlyShelf ? "checked" : ""}> ${esc(t.onlyShelf)}</label></div>
      ${list}
    </div>`;

    let main = "";
    if (mixed) {
      const pairs = s.mix.pairs.map((p) => {
        const why = p.reasons.map((r) => this._reasonText(r)).join(" · ");
        return `<div class="why">${esc(this._label(p.a))} + ${esc(this._label(p.b))}: ${esc(this._num(p.score))} · ${esc(why)}</div>`;
      }).join("");
      const open = s.roundsOpen || s.rounds.length > 1 || s.headsEdit;
      main = `${this._draftBar()}${this._mixTop()}<div class="card hero sheet">
        <div class="row sp"><h2>${esc(t.yourMix)}${s.usedTemplate ? ` <small>${esc(t.tplUsed)} ${esc(this._tplName(s.usedTemplate))}</small>` : ""}</h2>
          <button class="btn sec" data-a="roundsToggle" aria-expanded="${open ? "true" : "false"}" title="${esc(t.amountEdit)}">${esc(sessionGrams(s.rounds))} ${esc(t.g)}<ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button></div>
        ${open ? `<div class="amount">${this._roundRows()}<div class="row" style="margin:10px 0 0">
          ${s.rounds.length < 8 ? `<button class="btn sec" data-a="addRound"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.roundAdd)}</button>` : ""}
          <button class="btn sec" data-a="headsToggle" aria-expanded="${s.headsEdit ? "true" : "false"}"><ha-icon icon="mdi:cog-outline"></ha-icon>${esc(t.headManage)}</button></div>
        ${s.headsEdit ? this._headsEditor() : ""}</div>` : ""}
        ${this._ingRows()}
        ${this._costLine(s.selected, s.grams, s.rounds.reduce((a, x) => a + (Number(x.count) || 1), 0))}
        <div class="acts"><button class="btn big" data-a="match" ${shelfCount ? "" : "disabled"}><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(t.again)}</button>
          <button class="btn sec" data-a="resetShares"><ha-icon icon="mdi:restore"></ha-icon><span>${esc(t.resetShares)}</span></button>
          ${this._mixEntry(s.selected) ? `<button class="btn discard" data-a="discard" title="${esc(t.mxDiscardHint)}"><ha-icon icon="mdi:delete-outline"></ha-icon><span>${esc(t.mxDiscard)}</span></button>` : ""}</div>${s.matchMsg ? `<div class="warn" id="matchmsg" role="status">${esc(s.matchMsg)}<div class="row" style="margin-top:6px"><button class="btn sec" data-a="clear"><ha-icon icon="mdi:close"></ha-icon>${esc(t.clear)}</button></div></div>` : ""}${this._discardAsk()}
        ${(s.short || []).map((x) => `<div class="warn">⚠ ${esc(t.short)}: ${esc(this._label(x.id))} (${esc(t.shortMissing)} ${esc(this._num(x.missing_g))} ${esc(t.g)})</div>`).join("")}
        ${s.mix.warnings.map((w) => `<div class="warn">⚠ ${esc(w === "repeat" ? this._repeatText(s.mix.repeats || []) : (t["w_" + w] || w))}</div>`).join("")}${this._dryWarn(s.selected)}${this._wishNotes(s.selected)}
        ${this._takeBar()}
        <div class="facts">${this._bowlsHtml(s.selected, s.shares || s.mix.shares)}${this._whyUse(s.selected)}</div>
        ${this._noteBar(s.selected)}${this._mixActions(s.selected, this._curKey())}
        <div class="why"><b>${esc(t.whyTitle)}</b></div>${pairs}
      </div>`;
    } else if (s.selected.length === 1) main = selCard + (this._wishNotes(s.selected) ? `<div class="card">${this._wishNotes(s.selected)}</div>` : "");
    const note = L.status === "unavailable" ? `<p class="muted err" style="margin:0 0 8px">${esc(t.srcUnavailable)}</p>` : "";
    // the mix first, then the selection with the wishes, then what else fits; two columns on wide screens
    if (!main) return `${note}${this._shareCard()}<div class="ptitle"><h1>${esc(t.startTitle)}</h1><p class="sub">${esc(t.startHint)}</p></div>${selCard}${fitsCard}`;
    return `${note}${this._shareCard()}<div class="grid"><div>${main}</div><div>${mixed ? selCard : ""}${fitsCard}</div></div>`;
  }

  // the recipe template picker: choice, and what the chosen template asks for
  _templateBox() {
    const s = this._s, t = this._t, list = s.data.templates || [];
    if (!list.length) return "";
    const opts = [["", t.tplNone], ["auto", t.tplAuto], ...list.map((x) => [x.id, this._tplName(x.id)])];
    const cur = list.find((x) => x.id === s.template);
    const slots = cur ? `<div class="chips" style="margin-top:8px">${this._tplSlots(cur)}</div>
      <p class="muted" style="margin:6px 0 0">${esc(t["tplDesc_" + cur.id] || "")} ${esc(t.tplDir)}: ${esc(t["dir_" + cur.direction] || cur.direction)}.</p>` : "";
    return `<div style="margin-top:12px"><label class="muted">${esc(t.tplLabel)}
        <select id="tpl">${opts.map(([v, l]) => `<option value="${esc(v)}" ${v === s.template ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>${slots}</div>`;
  }

  // a chosen tobacco: the same picture as everywhere, with an X to take it out again
  _selRow(x) {
    const t = this._t;
    return `<div class="item selrow">${this._tin(this._color(x.id))}<div class="main"><div class="t">${esc(this._label(x.id))}</div>${this._brandLine(x)}${this._chips(x.notes)}
      ${x.notes.length ? "" : `<div class="warn">${esc(t.notesMissing)}</div>`}</div>${this._dropBtn(x.id)}</div>`;
  }
  _dropBtn(id) {
    const label = esc(this._t.dropOut.replace("{x}", this._label(id)));
    return `<button class="drop" data-a="remove" data-id="${esc(id)}" aria-label="${label}" title="${label}"><ha-icon icon="mdi:close"></ha-icon></button>`;
  }

  _tobaccoRow(x, action, why = "") {
    return `<div class="item">${this._tin(this._color(x.id), "sm")}<div class="main"><div class="t">${esc(x.name)}</div>
      ${this._brandLine(x)}
      ${this._chips(x.notes)}${why ? `<div class="why">${esc(why)}</div>` : ""}</div><div class="act">${this._jump(x.id)}${action}</div></div>`;
  }

  // number of saved mixes with a tobacco, and a button that opens them
  _mixCount(id) { return (this._s.data.mixes || []).filter((m) => !m.suggested && m.ids.includes(id)).length; }
  _jump(id, words = false) {
    const n = this._mixCount(id);
    return n ? `<button class="btn sec" data-a="tobMixes" data-id="${esc(id)}" title="${esc(this._t.tobMixes)}"><ha-icon icon="mdi:star-outline"></ha-icon>${words ? `${esc(this._t.tabMixes)} (${n})` : n}</button>` : "";
  }

  // ---- pack data: opened date, price, pack size ----
  // Larder's values first, else the own ones (worked out by the integration)
  _extra(id) { return (this._s.data.pack_data || {})[id] || {}; }
  _money(v, digits = 2) {
    const cur = this._hass?.config?.currency;
    try { return new Intl.NumberFormat(this._lang === "de" ? "de-DE" : undefined, { ...(cur ? { style: "currency", currency: cur } : {}), minimumFractionDigits: digits, maximumFractionDigits: digits }).format(v); }
    catch { return v.toFixed(digits); }
  }
  _isLow(x) { return !!x.low; }
  _product(id) { return (this._s.data.products || {})[id] || {}; }
  _lastsText(id) {
    const t = this._t, d = this._by[id]?.lasts_days;
    if (d == null) return "";
    return d > 365 ? t.lastsLong : d <= 1 ? t.lasts1 : t.lastsN.replace("{n}", d);
  }
  _minText(id) {
    const t = this._t, p = this._product(id);
    return [p.min_g ? t.minG.replace("{n}", p.min_g) : "", p.min_packs ? t.minP.replace("{n}", p.min_packs) : ""].filter(Boolean).join(" · ");
  }
  // last price per shop (cheapest first) and how the price changed
  _pricesHtml(id) {
    const t = this._t, p = this._product(id), g = this._extra(id).pack_g;
    const stores = p.stores || [], hist = p.history || [];
    const per = (v) => (g ? ` · ${this._money(v / g, 3)} ${t.exPerG}` : "");
    const rows = stores.map((x, i) => `<div class="statrow wrapit"><span class="n">${esc(x.store)}${i === 0 && stores.length > 1 && x.price < stores[stores.length - 1].price ? ` <span class="chip add">${esc(t.prBest)}</span>` : ""}</span><span class="muted">${esc(this._money(x.price) + per(x.price))}${x.day ? ` · ${esc(this._date(x.day))}` : ""}</span></div>`).join("");
    const line = hist.length > 1 ? `<div class="muted" style="margin-top:4px">${esc(t.prHistory)} ${hist.map((x) => `<span title="${esc([x.day ? this._date(x.day) : "", x.store].filter(Boolean).join(" · "))}">${esc(this._money(x.price))}</span>`).join(" → ")}</div>` : "";
    return rows || line ? `<h2 style="margin-top:14px">${esc(t.prStores)}</h2>${rows}${line}` : "";
  }

  // opened since, what is left and the fill level of the opened pack, in one line
  _packLine(id) {
    const t = this._t, d = this._daysOpen(id);
    const open = ((this._s.data.packs || {})[id] || []).find((p) => p.opened);
    const bits = [d != null ? this._openText(d) : "", open?.left_g != null ? t.leftG.replace("{g}", open.left_g) : "", open?.fill != null ? `${t.fillL} ${open.fill} %` : "", this._bowlsText(this._bowls([id], [100])), this._lastsText(id)].filter(Boolean);
    return bits.length ? `<div class="muted" style="font-size:12px">${esc(bits.join(" · "))}</div>` : "";
  }

  _openText(days) { return days === 0 ? this._t.opToday : this._t.exOpenDays.replace("{n}", days); }
  _hasOpen(id) { return this._daysOpen(id) != null || ((this._s.data.packs || {})[id] || []).some((p) => p.opened); }

  _packsHtml(id) {
    const t = this._t, packs = (this._s.data.packs || {})[id] || [];
    if (!packs.length) return "";
    const w = (label, v) => (v == null ? "" : `${label} ${this._num(v, v % 1 ? 1 : 0)} ${t.g}`);
    return `<h2 style="margin-top:14px">${esc(t.pkTitle)}</h2>${packs.map((p) => {
      const place = [p.area, p.compartment].filter(Boolean).join(" · ");
      const weights = [w(t.pkTare, p.tare_g), w(t.pkNet, p.net_g ?? p.pack_g), w(t.pkGross, p.gross_g)].filter(Boolean).join(" · ");
      const state = [p.opened ? (p.opened_on ? t.pkOpen.replace("{d}", this._date(p.opened_on)) : t.pkOpenNo) : "", p.left_g != null && p.opened ? t.leftG.replace("{g}", p.left_g) : "", p.fill != null ? `${t.fillL} ${p.fill} %` : "", p.best_before ? `${p.use_by ? t.pkUseBy : t.pkBest} ${this._date(p.best_before)}` : "", p.filled_at ? `${t.pkFilled} ${this._date(p.filled_at)}` : ""].filter(Boolean).join(" · ");
      const price = p.price ? [this._money(p.price), p.store, t["src_" + p.price_source] || p.price_source].filter(Boolean).join(" · ") : "";
      return `<div class="why pack">${p.image ? `<img src="${esc(p.image)}" alt="" loading="lazy" referrerpolicy="no-referrer">` : ""}<div><b>${esc(p.packs > 1 ? `${p.packs}× ${place}` : place)}</b>${[weights, state, price].filter(Boolean).map((x) => `<div>${esc(x)}</div>`).join("")}</div></div>`;
    }).join("")}`;
  }
  _daysOpen(id) {
    const o = this._extra(id).opened;
    if (!o) return null;
    const d = Math.floor((Date.now() - new Date(`${o}T12:00:00`).getTime()) / 86400000);
    return Number.isFinite(d) && d >= 0 ? d : null;
  }
  // content of a full pack; ``guess``: nobody said it, so the usual size counts
  _packSize(id) { const g = this._extra(id).pack_g; return { g: g || this._s.data.larder.pack_g, guess: !g }; }
  _usesPrices() {
    const data = this._s.data.pack_data || {};
    if (this._priced?.data !== data) this._priced = { data, any: Object.values(data).some((e) => e.price) };
    return this._priced.any;
  }
  // a tobacco without its price or without a known pack size
  _lacksPack(id) { const e = this._extra(id); return !this._by[id]?.notes.length || (this._usesPrices() && (!e.price || !e.pack_g)); }
  _perGram(id) { const e = this._extra(id); return e.price ? e.price / this._packSize(id).g : null; }
  // why the size is not known, and what counts instead
  _sizeWhy(id) {
    const t = this._t, e = this._extra(id), size = this._packSize(id);
    if (!size.guess) return "";
    return (e.rest_g ? t.sizeRest.replace("{r}", this._num(e.rest_g, e.rest_g % 1 ? 1 : 0)) : t.ringGuess).replace("{n}", this._num(size.g, 0));
  }
  // price per pack, its size and the price per gram, in one line
  _priceLine(id) {
    const t = this._t, e = this._extra(id), size = this._packSize(id);
    if (!e.price) return this._usesPrices() ? `<div class="cost">${esc(t.priceNone)}</div>` : "";
    return `<div class="cost">${esc([`${this._money(e.price)} ${t.pricePack}`, size.guess ? "" : `${this._num(size.g, size.g % 1 ? 1 : 0)} ${t.g}`, `${this._money(this._perGram(id), 3)} ${t.exPerG}`, e.store].filter(Boolean).join(" · "))}</div>`;
  }
  // cost of a mix from the grams per tobacco; null unless every tobacco has a price
  _mixCost(ids, grams) {
    if (!grams || grams.length !== ids.length) return null;
    let sum = 0;
    for (let i = 0; i < ids.length; i++) { const p = this._perGram(ids[i]); if (p == null) return null; sum += p * grams[i]; }
    return sum;
  }
  // ``bowls``: how many heads or pods the grams are for. Without a cost it says what is missing, a tap leads there.
  _costLine(ids, grams, bowls = 1) {
    if (!grams || grams.length !== ids.length || !this._usesPrices()) return "";
    const t = this._t, c = this._mixCost(ids, grams);
    const fix = (list) => list.map((id) => `<button class="link" data-a="fixPack" data-id="${esc(id)}">${esc(this._label(id))}</button>`).join(", ");
    if (c == null) return `<div class="cost">${esc(t.costMissing)} ${fix(ids.filter((id) => this._perGram(id) == null))}</div>`;
    const guess = ids.filter((id) => this._packSize(id).guess);
    return `<div class="cost" title="${esc(t.costHint)}"><b>${esc(t.costLine)} ${esc(this._money(c))}</b>${bowls > 1 ? ` · ${esc(this._money(c / bowls))} ${esc(t.costBowl)}` : ""}
      ${guess.length ? `<div class="muted">${esc(t.costGuess.replace("{n}", this._num(this._s.data.larder.pack_g, 0)))} ${fix(guess)}</div>` : ""}</div>`;
  }
  _dryWarn(ids) {
    return ids.map((id) => [id, this._daysOpen(id)]).filter(([, d]) => d != null && d >= FRESH_DAYS)
      .map(([id, d]) => `<div class="warn">⚠ ${esc(this._t.exDry.replace("{n}", this._label(id)).replace("{d}", d))}</div>`).join("");
  }

  _extraHtml() {
    const ed = this._s.editing, t = this._t;
    if (!ed) return "";
    const e = { ...this._extra(ed.id), ...ed.extra }, days = this._daysOpen(ed.id), size = e.pack_g || this._packSize(ed.id).g, pg = e.price ? e.price / size : null;
    const info = [days != null ? this._openText(days) : "", pg != null ? `${this._money(pg, 3)} ${t.exPerG}` : "", this._lastsText(ed.id), this._minText(ed.id)].filter(Boolean).join(" · ");
    const fromL = (f) => (e.larder || []).includes(f);
    const field = (f, label, type, attrs, value) => `<label class="muted">${esc(label)}${fromL(f) ? ` (${esc(t.fromLarder)})` : ""} <input type="${type}" ${attrs} data-a="extra" data-f="${f}" value="${esc(value ?? "")}" ${fromL(f) ? "disabled" : ""}></label>`;
    return `<h3 class="edh" id="packh">${esc(t.extraTitle)}</h3><div class="row">
      ${field("opened", t.exOpened, "date", "", e.opened)}
      ${field("price", t.exPrice, "number", 'min="0" step="0.01" style="width:90px"', e.price)}
      ${field("pack_g", t.exPack, "number", 'min="0" step="1" style="width:90px"', e.pack_g)}</div>
      ${info ? `<p class="muted" style="margin:4px 0 0">${esc(info)}</p>` : ""}${e.price || e.rest_g ? `<p class="muted" style="margin:4px 0 0">${esc(e.pack_g ? "" : this._sizeWhy(ed.id))}</p>` : ""}`;
  }

  // back to the mix that sent me here
  _editDone() {
    const s = this._s;
    s.editing = null; s.edMsg = "";
    if (s.editBack) { s.tab = s.editBack; s.editBack = ""; window.scrollTo(0, 0); }
    else if (s.editY != null) { const y = s.editY; setTimeout(() => window.scrollTo(0, y), 60); }
    s.editY = null;
  }

  // 1890 instead of 18.90: ask once when the price per gram is far away from the other tobaccos
  _priceFine(ed) {
    const e = { ...this._extra(ed.id), ...ed.extra };
    if (!e.price || (ed.extra.price == null && ed.extra.pack_g == null)) return true;
    const size = e.pack_g || this._packSize(ed.id).g, pg = e.price / size;
    const others = Object.entries(this._s.data.pack_data || {}).filter(([id, x]) => id !== ed.id && x.price && x.pack_g).map(([, x]) => x.price / x.pack_g).sort((a, b) => a - b);
    const mid = others[Math.floor(others.length / 2)], usual = ["EUR", "USD", "GBP", "CHF"].includes(this._hass?.config?.currency);
    const odd = others.length >= 3 ? pg > mid * 8 || pg < mid / 8 : usual && (pg > 2 || pg < 0.01);
    return !odd || window.confirm(this._t.priceOdd.replace("{p}", this._money(e.price)).replace("{g}", this._num(size, 0)).replace("{x}", this._money(pg, 3)));
  }

  async _extraSave(el) {
    const s = this._s;
    if (!s.editing) return;
    const f = el.dataset.f, v = el.value.trim();
    if (el.validity && !el.validity.valid) { this._render(); return; }
    (s.editing.extra ||= {})[f] = f === "opened" || v === "" ? v : Number(v);
    this._render();
  }

  // ---- diary of a mix: setup, heat-up and smoking (coals, or degrees for an e-HMD) ----
  _setPath(obj, path, value) {
    const parts = path.split(".");
    let cur = obj;
    for (let i = 0; i < parts.length - 1; i++) {
      if (cur[parts[i]] == null) cur[parts[i]] = /^\d+$/.test(parts[i + 1]) ? [] : {};
      cur = cur[parts[i]];
    }
    cur[parts[parts.length - 1]] = value;
  }

  // a new draft starts with the setup of the latest entry of any mix
  _diaryDraft() {
    let last = null;
    for (const m of this._s.data.mixes || []) for (const e of m.diary || []) if (!last || e.ts > last.ts) last = e;
    const su = last?.setup || {};
    return { device: su.device || "", head: su.head || "", head_desc: su.head_desc || "", st: {}, sm: {}, result: "" };
  }

  _phaseText(ph) {
    const t = this._t;
    const steps = (ph.steps || []).map((x) => [x.minutes != null ? `${x.minutes} min` : "", x.deg != null ? `${x.deg} ${t.dDeg}` : ""].filter(Boolean).join(" ")).filter(Boolean);
    return [ph.coals, ph.layout, ph.minutes != null ? `${ph.minutes} min` : "", ...steps].filter(Boolean).join(", ");
  }

  _phaseForm(key, d, ph, ehmd) {
    const t = this._t, v = d[ph] || {};
    const inp = (f, label, type, extra) => `<label class="muted">${esc(label)} <input type="${type}" ${extra || ""} data-a="dfield" data-k="${esc(key)}" data-f="${f}" value="${esc(this._getPath(d, f) ?? "")}"></label>`;
    if (ehmd) {
      const steps = v.steps && v.steps.length ? v.steps : [{}];
      return steps.map((x, i) => `<div class="row" style="margin:2px 0">${inp(`${ph}.steps.${i}.minutes`, t.dMinF, "number", 'min="0" max="600" style="width:70px"')}${inp(`${ph}.steps.${i}.deg`, t.dDeg, "number", 'min="50" max="500" style="width:70px"')}
        ${steps.length > 1 ? `<button class="btn sec" data-a="stepDel" data-k="${esc(key)}" data-p="${ph}" data-i="${i}" title="${esc(t.dStepDel)}"><ha-icon icon="mdi:close"></ha-icon></button>` : ""}</div>`).join("")
        + `<button class="btn sec" data-a="stepAdd" data-k="${esc(key)}" data-p="${ph}"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.dStepAdd)}</button>`;
    }
    return `<div class="row" style="margin:2px 0">${inp(`${ph}.coals`, t.dCoalsF, "text", 'maxlength="60" list="dl-coals" style="width:190px"')}${inp(`${ph}.layout`, t.dLayout, "text", 'maxlength="60" list="dl-layout" style="width:190px"')}${inp(`${ph}.minutes`, t.dMinF, "number", 'min="0" max="600" style="width:70px"')}</div>`;
  }

  _getPath(obj, path) { return path.split(".").reduce((o, k) => (o == null ? o : o[k]), obj); }

  _bookedText(b) {
    const t = this._t;
    if (!b) return "";
    return [`${t.dBooked} ${this._num(b.grams)} ${t.g}`, b.cost != null ? this._money(b.cost) : "", b.undone === "all" ? t.dUndone : b.undone === "part" ? t.dUndonePart : ""].filter(Boolean).join(" · ");
  }
  // the last entry is only a deduction of today: what is entered now goes into it (the backend decides the same way)
  _fillsBooked(m) {
    const e = (m.diary || [])[(m.diary || []).length - 1], su = e?.setup || {};
    return !!e?.booked && !e.result && !su.device && !su.head && !su.head_desc && !this._phaseText(e.start || {}) && !this._phaseText(e.smoke || {}) && this._hoursAgo(e.ts) < 24;
  }

  // what was written down about a session, one line per part
  _diaryLines(e) {
    const t = this._t, su = e.setup || {}, start = this._phaseText(e.start || {}), smoke = this._phaseText(e.smoke || {});
    const setup = [su.device ? t["dev_" + su.device] : "", su.head ? t["head_" + su.head] : "", su.head_desc].filter(Boolean).join(" · ");
    return [setup, start ? `${t.dStart}: ${start}` : "", smoke ? `${t.dSmoke}: ${smoke}` : "", e.result].filter(Boolean);
  }

  _diaryHtml(m) {
    const t = this._t, s = this._s, open = !!s.dOpen[m.key], list = m.diary || [];
    const toggle = `<button class="btn sec" data-a="diaryToggle" data-k="${esc(m.key)}"><ha-icon icon="mdi:notebook-outline"></ha-icon>${esc(t.diaryTitle)}${list.length ? ` (${list.length})` : ""}</button>`;
    if (!open) return `<div class="row" style="margin:6px 0 0">${toggle}</div>`;
    const d = s.dd[m.key] || this._diaryDraft(), ehmd = d.device === "ehmd", hints = s.data.diary_hints || {};
    const chips = (f, ids, prefix) => ids.map((x) => `<span class="chip pick ${d[f] === x ? "on" : ""}" data-a="dchip" data-k="${esc(m.key)}" data-f="${f}" data-v="${x}">${esc(t[prefix + x])}</span>`).join("");
    const dl = (id, list2) => `<datalist id="${id}">${(list2 || []).map((x) => `<option value="${esc(x)}"></option>`).join("")}</datalist>`;
    const rows = [...list].reverse().map((e) => {
      const lines = [...this._diaryLines(e), this._bookedText(e.booked)].filter(Boolean);
      return `<div class="statrow"><span class="n"><span class="muted">${esc(this._date(e.ts))}</span><br>${lines.map(esc).join("<br>")}</span>
        <button class="btn sec" data-a="diaryDel" data-k="${esc(m.key)}" data-ts="${esc(e.ts)}" title="${esc(t.dDel)}"><ha-icon icon="mdi:delete-outline"></ha-icon></button></div>`;
    }).join("");
    return `<div class="why" style="margin-top:6px"><div class="row" style="margin:0 0 4px">${toggle}</div>
      ${this._fillsBooked(m) ? `<p class="muted" style="margin:0 0 6px">${esc(t.dFill)}</p>` : ""}<b>${esc(t.dSetup)}</b>
      <div class="row" style="margin:4px 0"><span class="muted">${esc(t.dDevice)}</span>${chips("device", ["hmd", "chimney", "foil", "ehmd"], "dev_")}</div>
      <div class="row" style="margin:4px 0"><span class="muted">${esc(t.dHead)}</span>${chips("head", ["phunnel", "vortex", "multi", "xkah", "other"], "head_")}</div>
      <div class="row"><label class="muted" style="flex:1">${esc(t.dHeadDesc)} <input type="text" maxlength="80" list="dl-head" style="width:100%;box-sizing:border-box" data-a="dfield" data-k="${esc(m.key)}" data-f="head_desc" value="${esc(d.head_desc || "")}"></label></div>
      <b>${esc(t.dStart)}</b>${this._phaseForm(m.key, d, "st", ehmd)}
      <b>${esc(t.dSmoke)}</b>${this._phaseForm(m.key, d, "sm", ehmd)}
      <div class="row">${`<label class="muted" style="flex:1">${esc(t.dResult)} <input type="text" maxlength="200" style="width:100%;box-sizing:border-box" data-a="dfield" data-k="${esc(m.key)}" data-f="result" value="${esc(d.result || "")}"></label>`}<button class="btn" data-a="diaryAdd" data-k="${esc(m.key)}"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.dAdd)}</button></div>
      ${dl("dl-head", hints.head_desc)}${dl("dl-coals", hints.coals)}${dl("dl-layout", hints.layout)}
      ${rows || `<p class="muted" style="margin:4px 0 0">${esc(t.dEmpty)}</p>`}</div>`;
  }

  _phasePayload(ph) {
    const out = {};
    if ((ph.coals || "").trim()) out.coals = ph.coals.trim();
    if ((ph.layout || "").trim()) out.layout = ph.layout.trim();
    const num = (v, lo, hi) => (v === undefined || v === null || v === "" || Number.isNaN(Number(v)) ? null : Math.max(lo, Math.min(hi, Math.round(Number(v)))));
    const mins = num(ph.minutes, 0, 600);
    if (mins !== null) out.minutes = mins;
    const steps = (ph.steps || []).map((x) => ({ minutes: num(x.minutes, 0, 600), deg: num(x.deg, 50, 500) })).filter((x) => x.minutes !== null || x.deg !== null);
    if (steps.length) out.steps = steps;
    return out;
  }

  async _diaryAdd(key) {
    const s = this._s, d = s.dd[key] || this._diaryDraft(), ehmd = d.device === "ehmd";
    const clean = (ph) => { const p = this._phasePayload(ph || {}); if (ehmd) { delete p.coals; delete p.layout; delete p.minutes; } else delete p.steps; return p; };
    const p = { key, setup: { device: d.device || "", head: d.head || "", head_desc: (d.head_desc || "").trim() }, start: clean(d.st), smoke: clean(d.sm), result: (d.result || "").trim() };
    try {
      const r = await this._ws("diary_add", p);
      s.data.diary_hints = r.hints;
      s.dd[key] = { ...d, st: {}, sm: {}, result: "" }; // the setup stays for the next entry
      await this._reloadMixes();
    } catch (err) { if (err?.code !== "invalid_format") this._failed(err); } // an empty entry: nothing to add
  }

  async _diaryDel(key, ts) {
    await this._change("diary_delete", { key, ts }, () => this._reloadMixes());
  }

  // which tobaccos the shelf shows: all I have, the open ones or what is almost empty
  _quickNow() { return this._s.f.shelf.status || "own"; }
  _quick(v) {
    const f = this._s.f.shelf;
    f.status = ["open", "low", "lacks"].includes(v) ? v : "";
    f.limit = 60; this._s.cardOpen = "";
    this._saveFilters();
    this._render();
  }

  // how full the open pack is; whole packs do not count, so two full ones are full
  _fill(x) {
    const size = this._extra(x.id).pack_g || this._s.data.larder.pack_g;
    if (x.stock_g == null || !size) return null;
    return x.stock_g <= 0 ? 0 : x.stock_g / (size * Math.ceil(x.stock_g / size - 1e-6));
  }

  _shelfCard(x, fromLarder) {
    const s = this._s, t = this._t, open = s.cardOpen === x.id, low = this._isLow(x), days = x.owned ? this._daysOpen(x.id) : null;
    const known = fromLarder && x.owned && x.stock_g != null, fill = known ? this._fill(x) : null, pay = this._extra(x.id).price, prices = x.owned && this._usesPrices();
    const guess = known || prices ? this._sizeWhy(x.id) : "";
    const price = !prices ? "" : `<small>${pay ? esc(this._money(pay)) : `<em>${esc(t.noPrice)}</em>`}${this._packSize(x.id).guess ? ` · <em>${esc(t.noSize)}</em>` : ""}</small>`;
    const hub = known ? `${x.stock_estimate ? `<small>${esc(t.srcUpTo)}</small>` : ""}${esc(this._num(x.stock_g, x.stock_g % 1 && x.stock_g < 100 ? 1 : 0))} ${esc(t.g)}` : `<ha-icon icon="mdi:check"></ha-icon>`;
    const line = low ? `<small class="low">${esc(t.low)}</small>` : days != null ? `<small>${esc(this._openText(days))}</small>` : fromLarder && !known ? `<small>${esc(t.srcUnknown)}</small>` : "";
    const acts = open ? `<div class="more">${this._brandLine(x)}${x.custom ? `<span class="chip">${esc(t.own)}</span>` : ""}${x.owned ? this._packLine(x.id) + this._priceLine(x.id) : ""}${guess ? `<div class="muted" style="font-size:12px">${esc(guess)}</div>` : ""}${this._chips(x.notes)}
        <div class="row" style="margin-top:10px;justify-content:center">
        <button class="btn sec" data-a="edit" data-id="${esc(x.id)}"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.edit)}</button>
        ${x.owned ? `${this._hasOpen(x.id) ? "" : `<button class="btn sec" data-a="opened" data-id="${esc(x.id)}" title="${esc(t.opHint)}"><ha-icon icon="mdi:package-variant"></ha-icon>${esc(t.opBtn)}</button>`}<button class="btn sec" data-a="usedUp" data-id="${esc(x.id)}" title="${esc(t.usedUpHint)}"><ha-icon icon="mdi:package-variant-closed-remove"></ha-icon>${esc(t.usedUp)}</button>` : ""}${this._jump(x.id, true)}</div></div>` : "";
    return `<div class="tcard ${open ? "open" : ""}">
      <button class="face" data-a="card" data-id="${esc(x.id)}" aria-expanded="${open}"><span class="ring" title="${esc(known ? guess || t.ringHint : "")}">${ringSvg(this._color(x.id), fill)}<b>${hub}</b></span>
        <strong>${esc(x.name)}</strong><span>${esc(x.brand)}</span>${price}${x.owned && !x.notes.length ? `<small><em>${esc(t.noAroma)}</em></small>` : ""}${line}</button>
      ${fromLarder ? "" : `<label class="have"><input type="checkbox" data-a="owned" data-id="${esc(x.id)}" ${x.owned ? "checked" : ""}> ${esc(t.haveIt)}</label>`}${acts}</div>`;
  }

  _renderShelf() {
    const s = this._s, t = this._t;
    if (s.imp) return this._renderImport();
    if (s.editing) return this._renderEditor();
    const L = s.data.larder, fromLarder = L.status === "ok", quick = this._quickNow(), own = s.data.tobaccos.filter((x) => x.owned);
    if (s.adding) return this._renderAdd();
    const pool = quick === "open" ? own.filter((x) => this._hasOpen(x.id)) : quick === "low" ? own.filter((x) => this._isLow(x)) : quick === "lacks" ? own.filter((x) => this._lacksPack(x.id)) : own;
    const pk = this._picker("shelf", pool), low = own.filter((x) => this._isLow(x)).length;
    const sub = own.length ? [own.length === 1 ? t.tob1 : t.shelfCount.replace("{n}", own.length), low ? t.shelfLow.replace("{n}", low) : ""].filter(Boolean).join(", ") : t.shelfNone;
    const quicks = ["own", "open", ...(fromLarder ? ["low"] : []), ...(quick === "lacks" || own.some((x) => this._lacksPack(x.id)) ? ["lacks"] : [])].map((v) => `<button class="chip pick ${quick === v ? "on" : ""}" data-a="quick" data-v="${v}" aria-pressed="${quick === v}">${esc(t["qk_" + v])}${v === "lacks" ? ` (${own.filter((x) => this._lacksPack(x.id)).length})` : ""}</button>`).join("");
    const srcOpen = s.srcOpen || L.status === "unavailable";
    return `<div class="ptitle"><h1>${esc(t.tabShelf)}</h1><p class="sub">${esc(sub)}</p></div>
      <button class="btn big putbtn" data-a="put"><ha-icon icon="mdi:tray-arrow-down"></ha-icon>${esc(t.putBtn)}</button>
      <div class="row">${fromLarder ? "" : `<button class="btn sec" data-a="impPick" data-v="shelf"><ha-icon icon="mdi:file-import-outline"></ha-icon>${esc(t.shelfImp)}</button>`}
        <button class="btn sec" data-a="expList" data-v="shelf" title="${esc(t.shelfExpHint)}" ${own.length ? "" : "disabled"}><ha-icon icon="mdi:file-export-outline"></ha-icon>${esc(t.shelfExp)}</button>
        <button class="btn sec" data-a="srcToggle" aria-expanded="${srcOpen}"><ha-icon icon="mdi:database-cog-outline"></ha-icon>${esc(t.srcTitle)}</button>${this._impInput()}</div>
      ${srcOpen ? `<div style="margin-top:12px">${this._sourceCard()}${fromLarder ? `<p class="muted" style="margin:0 6px 10px">${esc(t.shelfImpLarder)}</p>` : ""}</div>` : ""}
      ${s.impMsg ? `<div class="okmsg" role="status">${esc(s.impMsg)}</div>` : ""}
      ${own.length ? `<div class="row quicks">${quicks}</div>${quick === "lacks" && !pool.length ? `<p class="okmsg" role="status">${esc(t.lacksNone)}</p>` : `${pk.controls}${pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : ""}`}<div class="tcards">${pk.items.map((x) => this._shelfCard(x, fromLarder)).join("")}</div>${pk.more}`
        : `<p class="muted" style="margin:16px 6px">${esc(t.shelfHint)}</p>`}`;
  }

  _impRow(x) {
    const t = this._t, imp = this._s.imp;
    const chips = (list, cls) => list.map((n) => `<span class="chip ${cls}">${esc(this._noteName(n))}</span>`).join("");
    let diff = "";
    if (x.status === "changed") {
      const kept = x.old_notes.filter((n) => !x.removed.includes(n));
      diff = `<div class="chips">${chips(kept, "")}${chips(x.added, "add")}${chips(x.removed, "del")}${x.base_changed
        ? `<span class="chip">${esc(t.impBase)}: ${esc(t["base_" + x.old_base] || x.old_base)} → ${esc(t["base_" + x.base] || x.base)}</span>` : ""}</div>`;
    } else {
      diff = x.notes.length ? this._chips(x.notes) : `<div class="chips"><span class="chip">${esc(t.impNoNotes)}</span></div>`;
    }
    const unk = x.unknown.length ? `<div class="chips"><span class="muted" style="font-size:12px">${esc(t.impUnknown)}:</span>${x.unknown.map((u) => `<span class="chip unk">${esc(u)}</span>`).join("")}</div>` : "";
    const base = x.status === "new" && x.base ? ` · ${esc(t["base_" + x.base] || x.base)}` : "";
    const tag = (label, text, cls = "") => `<span class="chip ${cls}">${esc(label)}: ${text}</span>`;
    const more = [
      x.strength && (x.status === "new" || x.strength_changed) ? tag(t.impStrength, `${x.status === "changed" && x.old_strength ? esc(t["str_" + x.old_strength]) + " → " : ""}${esc(t["str_" + x.strength])}`) : "",
      x.origin && (x.status === "new" || x.origin_changed) ? tag(t.impOrigin, `${x.status === "changed" && x.old_origin ? esc(x.old_origin) + " → " : ""}${esc(x.origin)}`) : "",
      x.on_stock === true && (x.status === "new" || x.stock_changed) ? `<span class="chip add">${esc(t.impStock)}</span>` : "",
      x.on_stock_ignored ? `<span class="chip unk">${esc(t.impStockIgnored)}</span>` : "",
    ].filter(Boolean).join("");
    const extra = more ? `<div class="chips">${more}</div>` : "";
    return `<div class="item"><input type="checkbox" data-a="impsel" data-key="${esc(x.key)}" ${imp.sel.has(x.key) ? "checked" : ""}>
      <div class="main"><div class="t">${esc(x.name)}</div><div class="b">${esc(x.brand)}${base}</div>${diff}${extra}${unk}</div></div>`;
  }

  _impSection(status, title, hint = "") {
    const imp = this._s.imp, t = this._t;
    const all = this._impVisible(status);
    const rows = status === "changed" ? all : all.slice(0, imp.limit);
    const more = all.length > rows.length
      ? `<div class="row" style="margin-top:8px"><button class="btn sec" data-a="impMore">${esc(t.impMore)} (${all.length - rows.length})</button></div>` : "";
    return `<div class="card"><div class="row sp"><h2>${esc(title)} (${all.length})</h2>
      <div class="row"><button class="btn sec" data-a="impAll" data-v="${status}">${esc(t.impAll)}</button>
      <button class="btn sec" data-a="impNone" data-v="${status}">${esc(t.impNone)}</button></div></div>
      ${hint ? `<p class="muted">${esc(hint)}</p>` : ""}${rows.map((x) => this._impRow(x)).join("") || `<p class="muted">–</p>`}${more}</div>`;
  }

  _renderImport() {
    const imp = this._s.imp, t = this._t;
    if (imp.error) return `<div class="card err">${esc(imp.error)}<div class="row" style="margin-top:12px"><button class="btn sec" data-a="impCancel">${esc(t.impBack)}</button></div></div>`;
    if (imp.loading) return `<div class="card muted">${esc(t.impLoading)}</div>`;
    if (imp.shelf) {
      const n = (k) => imp.plan.filter((x) => x.status === k).length;
      return `<div class="card"><div class="row sp"><h2>${esc(t.shelfImp)}</h2>
        <div class="row"><button class="btn" data-a="impApply" ${imp.sel.size ? "" : "disabled"}><ha-icon icon="mdi:check"></ha-icon>${esc(t.impApply)} (${imp.sel.size})</button>
        <button class="btn sec" data-a="impCancel">${esc(t.impBack)}</button></div></div>
        <p class="muted">${esc(imp.file)}</p><p class="muted">${esc(imp.plan.length ? t.siHint : t.siNothing)} ${imp.there ? esc(imp.there === 1 ? t.there1 : t.siThere.replace("{n}", imp.there)) : ""} ${imp.skipped ? esc(t.skipped.replace("{n}", imp.skipped)) : ""}</p>
        ${imp.plan.length ? `<input type="text" class="full" id="iq" placeholder="${esc(t.search)}" value="${esc(imp.q)}">` : ""}</div>
        ${n("put") ? this._impSection("put", t.siPut) : ""}${n("new") ? this._impSection("new", t.siNew, t.siNewHint) : ""}`;
    }
    const c = imp.counts;
    const head = `<div class="card"><div class="row sp"><h2>${esc(t.impTitle)}</h2>
      <div class="row"><button class="btn" data-a="impApply" ${imp.sel.size ? "" : "disabled"}><ha-icon icon="mdi:check"></ha-icon>${esc(t.impApply)} (${imp.sel.size})</button>
      <button class="btn sec" data-a="impCancel">${esc(t.impBack)}</button></div></div>
      <p class="muted">${esc(imp.file)} · ${c.new + c.changed + c.same} ${esc(t.impRead)}: ${c.changed} ${esc(t.impChanged)}, ${c.new} ${esc(t.impNew)}, ${c.same} ${esc(t.impSame.split(" (")[0])}</p>
      <p class="muted">${esc(t.impHint)}</p>
      <input type="text" class="full" id="iq" placeholder="${esc(t.search)}" value="${esc(imp.q)}"></div>`;
    const changed = c.changed ? this._impSection("changed", t.impChanged) : `<div class="card muted">${esc(t.impEmptyChanged)}</div>`;
    const added = c.new ? this._impSection("new", t.impNew, t.impNewHint) : "";
    return head + changed + added;
  }

  _renderEditor() {
    const ed = this._s.editing, t = this._t, d = this._s.data, locked = !!ed.id && !ed.own;
    const chip = (n) => `<span class="chip pick ${ed.notes.includes(n.key) ? "on" : ""}" data-a="note" data-k="${esc(n.key)}">${esc(n[this._lang])}</span>`;
    const q = (ed.nq || "").trim().toLowerCase(), chosen = ed.notes.map((k) => this._note[k]).filter(Boolean);
    let pick;
    if (q) {
      const hits = d.notes.filter((n) => `${n.de} ${n.en} ${t["fam_" + n.family] || ""}`.toLowerCase().includes(q));
      pick = hits.length ? `<div class="chips" style="margin-top:8px">${hits.map(chip).join("")}</div>` : `<p class="muted">${esc(t.edNone)}</p>`;
    } else {
      pick = d.families.map((f) => {
        const inFam = d.notes.filter((n) => n.family === f), on = inFam.filter((n) => ed.notes.includes(n.key)).length, open = (ed.fams || []).includes(f);
        return inFam.length ? `<button class="famrow" data-a="famToggle" data-v="${f}" aria-expanded="${open}"><span>${esc(t["fam_" + f] || f)}</span>${on ? `<b>${on}</b>` : ""}<ha-icon icon="${open ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>${open ? `<div class="chips famchips">${inFam.map(chip).join("")}</div>` : ""}` : "";
      }).join("");
    }
    const bases = d.bases.map((x) => `<option value="${x}" ${ed.base === x ? "selected" : ""}>${esc(t["base_" + x])}</option>`).join("");
    const name = locked ? `<h2>${esc(`${ed.brand} ${ed.name}`.trim())}</h2><p class="muted" style="margin:2px 0 10px">${esc(t.edLocked)}</p>`
      : `<h2>${esc(ed.id ? t.edEdit : t.edNew)}</h2><div class="row" style="margin:8px 0 12px"><input type="text" id="ebrand" maxlength="60" placeholder="${esc(t.brand)}" aria-label="${esc(t.brand)}" value="${esc(ed.brand)}">
        <input type="text" id="ename" maxlength="80" placeholder="${esc(t.name)}" aria-label="${esc(t.name)}" value="${esc(ed.name)}"></div>`;
    const pack = ed.id || ed.shelf ? this._extraHtml() : "";
    const notes = `<h3 class="edh">${esc(t.notes)}</h3><div class="chips"><span class="muted">${esc(chosen.length ? `${t.edChosen}:` : t.edNoChosen)}</span>${chosen.map(chip).join("")}</div>
      <input type="text" class="full" id="nq" style="margin-top:10px" placeholder="${esc(t.edFind)}" aria-label="${esc(t.edFind)}" value="${esc(ed.nq || "")}">${pick}`;
    const kind = `<div class="row" style="margin-top:14px"><label class="muted">${esc(t.base)} <select id="ebase"><option value="" ${ed.base ? "" : "selected"}>${esc(t.base_)}</option>${bases}</select></label>
        <label class="muted">${esc(t.strength)} <select id="estrength"><option value="" ${ed.strength ? "" : "selected"}>${esc(t.str_)}</option>${["light", "medium", "strong"].map((v) => `<option value="${v}" ${ed.strength === v ? "selected" : ""}>${esc(t["str_" + v])}</option>`).join("")}</select></label>
        <input type="text" id="eorigin" maxlength="40" placeholder="${esc(t.origin)}" aria-label="${esc(t.origin)}" value="${esc(ed.origin)}"></div>`;
    const more = ed.id ? `${this._packsHtml(ed.id)}${this._pricesHtml(ed.id)}${this._histHtml()}` : "";
    return `<div class="card editor">${name}${this._s.edMsg && (!ed.name.trim() || this._s.edMsg === t.packBad) ? `<div class="warn" role="alert">${esc(this._s.edMsg)}</div>` : ""}${pack}${notes}${kind}${more}
      <div class="row savebar"><button class="btn" data-a="save"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(t.save)}</button>
        <button class="btn sec" data-a="cancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button></div></div>${ed.id ? `<div class="row" style="justify-content:center"><button class="btn danger" data-a="delete"><ha-icon icon="mdi:delete-outline"></ha-icon>${esc(ed.own ? t.del : t.reset)}</button></div>` : ""}`;
  }

  // how to find the same element again after the page was rebuilt
  _pathOf(el) {
    if (!el) return "";
    if (el.id) return `[id="${attrEsc(el.id)}"]`;
    return el.dataset?.a ? `${el.localName}${Object.entries(el.dataset).map(([k, v]) => `[data-${k.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)}="${attrEsc(v)}"]`).join("")}` : "";
  }

  // ---- the Back button of the phone and the browser goes through the pages of Mixmaker ----
  _viewKey() {
    const s = this._s;
    return JSON.stringify({ tab: s.tab, ...(s.editing ? { ed: s.editing.id || "new" } : {}), ...(s.cmp && s.tab === "mixes" ? { cmp: s.cmp } : {}), ...(s.adding && s.tab === "shelf" ? { adding: true } : {}) });
  }
  _syncHistory() {
    if (!this.isConnected || !this._s.data) return;
    const now = this._viewKey(), mark = (i) => ({ ...(history.state || {}), mixmaker: { i, view: now } });
    if (!this._views) { this._views = [now]; history.replaceState(mark(0), ""); return; }
    if (now === this._views[this._views.length - 1]) return;
    if (this._views.length > 1 && now === this._views[this._views.length - 2]) { this._views.pop(); this._skipPop = (this._skipPop || 0) + 1; history.back(); return; }
    this._views.push(now);
    history.pushState(mark(this._views.length - 1), "");
  }
  _popped(state) {
    if (this._skipPop) { this._skipPop -= 1; return; }
    const at = state?.mixmaker, s = this._s;
    if (!at || !this._views || !s.data) return;
    if (s.editing && this._edited() && !window.confirm(this._t.edDrop)) {
      history.pushState({ ...(history.state || {}), mixmaker: { i: this._views.length - 1, view: this._viewKey() } }, "");
      return;
    }
    const view = JSON.parse(at.view), wasEditing = !!s.editing, y = s.editY;
    this._views = [...this._views.slice(0, at.i), at.view];
    Object.assign(s, { tab: view.tab, cmp: view.cmp || "", adding: !!view.adding, editing: null, editBack: "", editY: null, edMsg: "", sharing: null, imp: null, gd: null, td: null, bk: null, headDraft: null });
    if (view.ed) s.editing = view.ed === "new" || !this._by[view.ed] ? null : this._editState(this._by[view.ed]);
    this._views[this._views.length - 1] = this._viewKey();
    this._render();
    window.scrollTo(0, wasEditing && y != null ? y : 0);
    if (s.tab === "stats") this._loadStats();
    if (s.tab === "shopping") this._loadShopping();
    if (s.tab === "bag") this._loadBag();
    if (s.tab === "mixes") this._reloadMixes();
  }
  _edited() {
    const ed = this._s.editing;
    return !!ed && (!!ed.extra || (ed.id ? ed.was !== JSON.stringify([ed.brand, ed.name, ed.notes, ed.base, ed.strength, ed.origin]) : !!(ed.brand || ed.name || ed.notes.length)));
  }
  // the mix in the mixer survives leaving Mixmaker for some hours
  _keepCurrent() {
    const s = this._s;
    if (!s.data || !this._restored || s.vd) return;
    try { localStorage.setItem("hookah_mixer_current", JSON.stringify({ ts: Date.now(), selected: s.selected, shares: s.shares, rounds: s.rounds, varKey: s.varKey, base: s.base || "" })); } catch { /* storage is optional */ }
  }
  _restoreCurrent() {
    const s = this._s;
    if (this._restored) return;
    this._restored = true;
    if (s.selected.length) return;
    try {
      const x = JSON.parse(localStorage.getItem("hookah_mixer_current") || "{}");
      if (!(Date.now() - x.ts < 12 * 3600e3) || !Array.isArray(x.selected) || !x.selected.length || x.selected.length > 6 || !x.selected.every((id) => this._by[id])) return;
      s.selected = x.selected.map(String); s.varKey = String(x.varKey || ""); s.base = String(x.base || "");
      if (Array.isArray(x.shares) && x.shares.length === s.selected.length && x.shares.every((n) => Number.isFinite(n))) s.shares = x.shares;
      if (Array.isArray(x.rounds) && x.rounds.length && x.rounds.length <= 8 && x.rounds.every((n) => n && Number(n.g) > 0 && Number(n.count) >= 1)) s.rounds = x.rounds;
    } catch { /* starts empty */ }
  }

  _render(focusId) {
    const s = this._s, t = this._t;
    if (this._hold || Date.now() < (this._downUntil || 0)) {
      this._later = focusId || this._later || true;
      clearTimeout(this._laterT);
      this._laterT = setTimeout(() => this._later && this._render(this._later === true ? undefined : this._later), 20);
      return;
    }
    this._later = null;
    const active = this.shadowRoot.activeElement;
    const keep = focusId ? `[id="${attrEsc(focusId)}"]` : this._pathOf(active);
    const old = keep && this.shadowRoot.querySelector(keep), caret = old?.selectionStart, marked = !!old && this._marked === old;
    // typed but not taken over yet
    const typed = old && /^(INPUT|TEXTAREA)$/.test(old.tagName) && !/^(checkbox|radio|range|file)$/.test(old.type) && old.value !== old.defaultValue && old.kept !== old.value ? old.value : null;
    // keep the page height while the content is replaced so the scroll position stays
    if (this.isConnected && this.offsetHeight) this.style.minHeight = `${this.offsetHeight}px`;
    let body;
    if (s.error && !s.data) body = `<div class="card err">${esc(t.errorLoad)}</div>`;
    else if (!s.data) body = "";
    else body = s.tab === "mix" ? this._renderMix() : s.tab === "mixes" ? this._renderMixes() : s.tab === "profiles" ? this._renderProfiles() : s.tab === "stats" ? this._renderStats() : s.tab === "more" ? this._renderMore() : s.tab === "shopping" ? this._renderShopping() : s.tab === "bag" ? this._renderBag() : s.tab === "view" ? this._renderView() : s.tab === "settings" ? this._renderSettings() : s.tab === "kinds" ? this._renderKinds() : s.tab === "guests" ? this._renderGuests() : s.tab === "templates" ? this._renderTemplates() : s.tab === "backup" ? this._renderBackup() : this._renderShelf();
    const tab = (id, label) => `<button class="tab ${s.tab === id ? "on" : ""}" data-a="tab" data-v="${id}"><ha-icon icon="${ICON[id]}"></ha-icon>${esc(label)}</button>`;
    const moreOn = s.tab === "more" || MORE_TABS.includes(s.tab);
    const moreTab = `<button class="tab ${moreOn ? "on" : ""}" data-a="more"><ha-icon icon="${ICON.more}"></ha-icon>${esc(t.tabMore)}</button>`;
    const menu = this._narrow
      ? `<button class="menu" data-a="menu" aria-label="${esc(t.menu)}" title="${esc(t.menu)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18v2H3V6m0 5h18v2H3v-2m0 5h18v2H3v-2z"/></svg></button>` : "";
    this.shadowRoot.innerHTML = `<style>${CSS}</style>${s.data ? this._smoke() : ""}<div class="bar ${this._narrow ? "" : "wide"}">${menu}<h1>${esc(t.title)}</h1></div><div class="wrap">${body}</div>
      <nav class="nav" aria-label="${esc(t.title)}">${tab("mix", t.tabMix)}${tab("mixes", t.tabMixes)}${tab("shelf", t.tabShelf)}${moreTab}</nav>`;
    // tappable things that are no buttons work with the keyboard as well
    this.shadowRoot.querySelectorAll("[data-a]:not(button,input,select,textarea,a,label)").forEach((el) => {
      el.tabIndex = 0;
      el.setAttribute("role", "button");
      if (el.classList.contains("pick") || el.classList.contains("heart")) el.setAttribute("aria-pressed", String(el.classList.contains("on")));
    });
    this._syncHistory();
    this._keepCurrent();
    const nav = this.shadowRoot.querySelector(".nav");
    if (nav?.offsetHeight) this.style.setProperty("--mx-navh", `${nav.offsetHeight - 1}px`);
    this._fitTiles();
    if (window.requestAnimationFrame) window.requestAnimationFrame(() => this._fitHeight());
    if (keep) {
      const el = this.shadowRoot.querySelector(keep);
      if (el) {
        if (typed != null && el.value !== typed) el.value = typed;
        el.focus({ preventScroll: !focusId });
        if (marked && typed == null && el.select) { el.select(); this._marked = el; }
        else if (caret != null && /^(text|textarea|search)$/.test(el.type)) el.setSelectionRange(caret, caret);
        else if (el.type === "number" && el.value) { const v = el.value; el.value = ""; el.value = v; } // the cursor goes to the end
      }
    }
  }
}

customElements.define("hookah-mixer-panel", HookahMixerPanel);
