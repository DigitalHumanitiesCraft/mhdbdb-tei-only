Ergebnis des Laufs vom 2027-01-02 nach `docs/playbooks/VORPRUEFUNG.md`, auf dem Stand von #44 aus dem Lauf `issue-matrix.yml` vom 2027-01-01T12:56:13Z: 19 von 48 Fragen geprüft, 2 jünger als 14 Tage, 27 schon vorgeprüft.

Herkunft der Zahlen: Abschnitt „Für Katharina“ im Body von #44, 48 Zeilen mit der Art `Entscheiden`, davon 46 mit `seit` vor dem 2026-12-19. Von den 46 stehen 32 mit demselben Kommentar-Link in `2026-11-18-vorpruefung.md` oder `2026-12-02-vorpruefung.md`. Bei 27 davon kam seit dem Laufdatum der Datei kein Kommentar dazu, bei fünf schon (#371, #237, #579, #560, #216), diese sind erneut geprüft. Dazu 14 neue. Offene PRs mit Kopf `claude/vorpruefung-*`: keine. Geprüfter Stand: `origin/main` = `4286bb105`.

Gelaufen als monatliche Cloud-Routine. Geschrieben wurde nichts außer dieser Datei. Acht Fragen (#371, #216, #237, #262, #139, #27, #702, #710) haben vier Unteragenten vorgeprüft, der Lauf hat einen Teil ihrer Belege nachgemessen. Gesperrt waren woerterbuchnetz.de (Lexer, DWB, BMZ, MWB), mhdwb-online.de und archive.org; wo das zählt, steht es bei der Frage. „Gelesen“ heißt in dieser Datei: von einem Sprachmodell gelesen.

**Ergebnis:** Keine Frage ist anderswo ganz entschieden. Eine ist aus den Quellen beantwortbar, dreizehn lassen sich enger fassen, fünf bleiben offen. Bei #27, #788, #797 und #807 hat Katharina einen Teil schon selbst entschieden oder begründet, ohne dass die Fragezeile es erwähnt.

## Übersicht

| Ticket | Klasse | Vorschlag |
|---|---|---|
| #762 | 2 | uͤ ist seit #792 erledigt, uͦ und ů stehen in den Daten ganz überwiegend für uo; Bestätigung genügt. |
| #371 | 3 | Elf statt sechs der offenen Belege sind belegbar; die Notizen stammen wohl von Alan, nicht von ihr. |
| #237 | 3 | Die Hystoria nova ist ein Werk, keine Gattung; zur Wahl stehen Heiligenlegende und Chronik. |
| #560 | 3 | Unverändert seit dem 02.12., die Zeile von damals gilt. |
| #702 | 3 | Drei Felder richten wir selbst; offen ist nur, ob annotiert wird. |
| #262 | 3 | crucewis ist gut gestützt, aber Konjektur; vorher in Helm 1907 nachsehen. |
| #460 | 3 | jagenes folgt ihrer Entscheidung zu jagennes, jaget bleibt eine Lesefrage. |
| #788 | 3 | moß hat sie am 26.11. selbst für mâz entschieden; die Datierung gehört zu #118. |
| #789 | 3 | 17 von 30 klären die Parallelzeugen; offen ist die Regel für zu mal und zu samen. |
| #797 | 3 | Den Grundsatz hat sie für die Weingrüße entschieden; offen sind das übrige Korpus und darzuo. |
| #807 | 3 | MAI und NEI trennen: Zu NEI hat sie am 10.09. einen eigenen Grund genannt. |
| #710 | 3 | Von 38 Texten bleiben 25, oder einfrieren wie #266. |
| #139 | 3 | Wortlaut zur Bestätigung, mit dem dritten Vermerk, der seither dazukam. |
| #27 | 3 | CNJ hat sie im Juli entschieden; offen ist nur die Regel für Wörter ohne Lemma. |
| #579 | 4 | offen lassen, eine Prioritätsentscheidung. |
| #216 | 4 | offen lassen, vier Leseentscheidungen; ein neues Indiz für eine davon. |
| #265 | 4 | offen lassen, sie muss die Dateien liefern. |
| #537 | 4 | offen lassen, schon mit Ja oder Nein zu beantworten. |
| #830 | 4 | offen lassen, eine Frage nach dem Nutzen. |

Zusammen: Klasse 1: 0, Klasse 2: 1, Klasse 3: 13, Klasse 4: 5, Summe 19.

**Zum Einsetzen der neuen Zeilen**, Hinweis aus `AGENTS.md` („Who is on turn“): Eine Frage wird nur dann oben auf unseren letzten Kommentar editiert, wenn der neuer ist als Katharinas letzte Antwort, sonst als neuer Kommentar gepostet. Neuer ist er bei allen vierzehn. Bei #560 und #139 geht unser letzter Kommentar aber an Julia, dort gehört die Zeile in einen neuen. Alle Zeilen bleiben samt Präfix unter den 140 Zeichen, die `frage_text()` in `scripts/audit/build-issue-matrix.py` übernimmt, und enthalten keins der Zeichen, die es streicht.

## Klasse 1: anderswo entschieden

Keine.

## Klasse 2: aus den Quellen beantwortbar

### #762 (seit 2026-11-30)
- Frage heute: Soll die Suche in den Weingrüßen übergeschriebenes e und o (aͤ, uͦ) und ů so falten, wie es der BRE-Ingest beim Annotieren schon tut, also uͤ als ü und uͦ und ů als uo? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/762#issuecomment-7271032608))
- Klasse: 2
- Belege:
  - Die Hälfte der Frage ist erledigt: aͤ, oͤ und uͤ faltet die Suche seit PR #792 wie ä, ö und ü, von Julia am [28.12.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/780#issuecomment-8144343523) abgenommen. Offen sind nur uͦ und ů; beide hat der Abschlusskommentar von #780 ausdrücklich hierher verwiesen.
  - Die Annotation liest beide schon als uo (`FALTUNGEN` in `scripts/ingest/bre/bre_annot.py`). Die Daten geben ihr recht, gemessen über die `<w>` in `tei/BRE_*.tei.xml`: uͦ steht 87-mal, davon 72-mal an einem Lemma mit uo (zuͦ 51-mal an zuo, guͦten, suͦchen, bruͦder) und 8-mal an einem mit üe, meist *muͦß* an müezen. ů steht 149-mal, davon 117-mal an uo (zů 68-mal) und 8-mal an üe.
  - Der Rest sind 7 Wörter mit uͦ und 24 mit ů. 18 davon haben noch kein Lemma (9-mal *grůsz*), andere stehen an Lemmata ohne uo in der Ansetzung, obwohl die Form eines hat (*schůff*, *zůsamen*). Echte Gegenbeispiele sind etwa *gluͦck* (gelücke), *thuͦr* (tür), *kůmen* (komen) und *eůch* (ir). Außerhalb der Weingrüße enthält kein `<w>` eines der beiden Zeichen.
- Vorschlag: Zur Bestätigung verkürzen, uͤ aus der Frage streichen. Die Entscheidung bleibt bei ihr, weil es eine editorische ist, wie bei ADR-017.
- Neue Zeile: `@wachauer Frage: Soll die Suche in den Weingrüßen uͦ und ů als uo lesen (zuͦ wie zuo), so wie es die Annotation schon tut?`
- Zeitpunkte: unser letzter Kommentar 2026-11-30, von ihr keiner im Thread.

## Klasse 3: enger fassbar

### #371 (seit 2026-09-21)
- Frage heute: Wie sollen die 17 stat-Belege mit "OFFEN" und die zwei Fälle, die ein neues Lemma bräuchten, behandelt werden? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/371#issuecomment-5759587223))
- Klasse: 3
- Belege:
  - Erneut geprüft, weil am 18.12. und 23.12. Kommentare dazukamen. Beide betreffen andere Belege (Nebenfunde aus #824, Blindstichproben aus #369).
  - Sechs Belege tragen in der Prüfdatei `ingest/pos-disambig/371-stat/kzw-review-2026-09-15.json` die Notiz „neutrum NOM 5712“, also stade (Ufer): ER_706600_3, ER_762600_3, GAR_34970_5, OVG_975200_3, TRM_1429_3, TRO_25465_4. Beispiel TRM_1429_3: „do siu das stat ergriffen , / do truogen siu uß ir schiffen“.
  - Neu gegenüber dem 18.11.: Auch die fünf HZU2-Belege lassen sich belegen. Die Notiz dort sagt „Kontextuell würde "Staete" schon passen, aber ich bin mir unsicher.“ Dieselbe Sammlung hat die Formel schon an `lemma_5713` (stæte): HZU2_4813210722016_11 „daz disev red staet vnd vntzebrochen beleib“ neben dem offenen HZU2_7013280424015_5 „daz disev red stat vnd vnzebrohhen beleib“; HZU2_18413720514037_26 „allez daz staet ze haben daz vorbenant“ neben dem offenen HZU2_18313690125015_17 „alles daz gentzlich stat ze haben“. Die drei übrigen (HZU2_22613900322026_0, HZU2_22913920324018_18, HZU2_22913920324024_13) sind gleich gebaut.
  - GAR_99470_6 und WVO_988600_5 brauchen wohl kein neues Lemma: „Stand“ liegt nach der Gruppenentscheidung in derselben Datei auf `lemma_5732`, unser Vorschlag war das Verb stân (`lemma_5710`).
  - Ohne Quelle bleiben BRW_104040_7, DIO_18629_1, DJEM_130312_3, FR1_13035040_2 und MSG_10507060_4. PRJ_1981120_1 ist lateinisch („quia in ore duorum vel trium stat omne verbum“). Die Nachbarwörter dort tragen trotzdem Lemmata, anders als `docs/POS-TAGSET.md` §6.4 nahelegt; das klären wir selbst.
  - Berichtigung zur Vorprüfung vom 18.11.: Sie schreibt die Notizen Katharina zu. Im geposteten JSON steht „Prüfer: Alan van Beek“, und sie schrieb am [11.09.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/371#issuecomment-5632783552) „Die Belege werden gerade von Alan geprüft“. Die damals vorgeschlagene Zeile mit „deiner Notiz“ bitte nicht verwenden.
- Vorschlag: Elf Belege zur Bestätigung vorlegen. Darunter GAR und WVO (Verb oder „Stand“) und die fünf Restfälle mit der Möglichkeit, sie unannotiert zu lassen. Wörterbücher waren für den Lauf gesperrt.
- Neue Zeile: `@wachauer Frage: Dürfen 6 offene stat-Belege zu stade (Ufer) und 5 in HZU2 zu stæte (fest, unverbrüchlich)?`
- Zeitpunkte: unser letzter Kommentar 2026-12-23, ihr letzter 2026-09-15.

### #237 (seit 2026-09-28)
- Frage heute: Welche Gattung soll der Werkeintrag der Wenzelslegende (WLK) tragen: Heiligenlegende (`genre_2292de8a`), die Hystoria nova de sancto Wenceslao (Geschichtsquellen) oder beides? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/237#issuecomment-5869061505))
- Klasse: 3
- Belege:
  - Erneut geprüft, weil am 12.12. und [23.12.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/237#issuecomment-7990828117) Kommentare dazukamen. Der vom 23.12. hält ausdrücklich fest, dass die Gattungsfrage offen bleibt.
  - `work_WLK` in `authority-files/works.xml` hat keinen Gattungsverweis. Die „Hystoria nova“ steht nicht in `genres.xml`. Nach unserem eigenen Kommentar ist sie die lateinische Vorlage, also ein Werk und keine Gattung.
  - Die beiden Vergleichstexte des Bestands gehen auseinander: VTC (Vita Caroli Quarti, `work_572`) trägt Heiligenlegende, PUC (Pulkava, `work_577`) `genre_00bb7cc9` „Lokalchronik, Territorialchronik und Herrschaftschronik“.
  - Ihr eigener Auftrag AA-3 in [diesem Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/237#issuecomment-5661240471) sagt, die Gattung sei analog PUC zu prüfen. Deshalb nicht Klasse 2, obwohl Titel und Inhalt für Heiligenlegende sprechen.
- Vorschlag: Die Hystoria nova aus der Frage streichen und die beiden Gattungen zur Wahl stellen, die es gibt. Unser Vorschlag bleibt Heiligenlegende.
- Neue Zeile: `@wachauer Frage: Soll WLK (Wenzelslegende) als Gattung Heiligenlegende tragen wie VTC, Landeschronik wie PUC oder beides?`
- Zeitpunkte: unser letzter Kommentar 2026-12-23, ihr letzter 2026-09-23. Die alte Fragezeile steht im Kommentar vom 28.09. Direkt darunter steht eine zweite Frage (GND- oder Wikidata-Kennung, Handschriftencensus 7412 weglassen), sie muss erhalten bleiben.

### #560 (seit 2026-11-08)
- Frage heute: Wie sollen Sigel (66), das buchstabenweise Alphabet (43) und die Währungskürzel in HZU2 (72) am Lemma abc behandelt werden? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/560#issuecomment-6722481021))
- Klasse: 3
- Belege:
  - Erneut geprüft, weil am 12.12. ein Kommentar dazukam. Er richtet sich an Julia (Wortreste, iacinct) und berührt diese Frage nicht.
  - Nachgemessen: an `lemma_2` hängen weiter 765 Tokens in 48 Texten, davon 75 in HZU2 (d 53, ß 19, r 2, k 1) und 37 in PKP (alle „n“). Das sind dieselben Zahlen wie am 02.12.
  - Die Belege und die Einzelfälle stehen in [2026-12-02-vorpruefung.md](2026-12-02-vorpruefung.md) und gelten unverändert: HZU2 sind bis auf sechs Ausreißer Währungen, „sant n .“ in PKP ist der Platzhalter für einen Heiligennamen, für das buchstabierte Alphabet gibt es keine Entscheidung.
- Vorschlag: Die Zeile vom 02.12. übernehmen, sie ist noch nicht gesetzt.
- Neue Zeile: `@wachauer Frage: Dürfen d und ß in HZU2 an phenninc und schillinc, sant N. in PKP aus abc raus, und was gilt fürs buchstabierte Alphabet?`
- Zeitpunkte: unser letzter Kommentar an sie 2026-11-08, ihr letzter 2026-10-16. Der letzte im Thread (2026-12-12) geht an Julia, die Zeile gehört deshalb in einen neuen Kommentar.

### #702 (seit 2026-11-27)
- Frage heute: Passen die vier Felder in `kandidaten.tsv` so, wie wir sie aus deinen drei Kommentaren von heute befüllt haben? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/702#issuecomment-7217602224))
- Klasse: 3
- Belege:
  - Die 58 Zeilen in `ingest/review/702-doppeldeutigkeit/kandidaten.tsv` wurden gegen ihre drei Kommentare vom 27.11. gehalten. Form, Lemma, Bedeutung und Wortart der 58 Tokens stimmen noch mit `tei/` überein. Aus den drei Kommentaren stammen 31 Zeilen; die übrigen haben andere Quellen (Diss., #602, eigener Fund).
  - Drei Felder weichen von ihrem [ersten](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/702#issuecomment-7214066288) und [zweiten](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/702#issuecomment-7214195801) Kommentar ab: NEIR_4201090_2 steht auf „möglich“, sie nennt dort die „unverfänglicher wirkende Wortstellung“. BAB_930_4 steht auf „gut begründet“, sie schreibt nur „narrativ verschränkt“. WGA_427500_2 trägt als Verfahren „Reihung (Lasterkatalog)“, sie lässt offen, ob die Stelle „tatsächlich absichtlich doppeldeutig ist oder verschiedene Laster nebeneinander aufzählt“.
  - Nicht entschieden ist, ob annotiert wird: „Die Einzelentscheidungen über zusätzliche Bedeutungsannotation bleiben offen.“
- Vorschlag: Die drei Felder richten wir selbst und nennen sie im Kommentar. Die Feldfrage fällt damit weg, es bleibt der zweite Teil der heutigen Frage. Diss. und Forschungsliteratur hat der Lauf nicht eingesehen.
- Neue Zeile: `@wachauer Frage: Soll aus der Liste der Doppeldeutigkeiten jetzt annotiert werden, gut belegte Stellen zuerst, oder bleibt sie Sammlung?`
- Zeitpunkte: unser letzter Kommentar 2026-11-27 11:53 UTC, ihr letzter 2026-11-27 09:01 UTC.

### #262 (seit 2026-12-01)
- Frage heute: Ist V. 13295 „Worden irhangen crn cewis“ eine verderbte Form von kriuzewîs (also cruͤcewis, ein Wort), wie in V. 13047 „Des altares crucewis denet“? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/262#issuecomment-7307369188))
- Klasse: 3
- Belege:
  - Gelesen im Entwurf `ingest/apk/APK.tei.xml` auf `claude/262-apk-ingest` (PR #724). V. 13293 bis 13296: „Sente Peter und sin bruder / Der cristenheite ruder / Worden irhangen crn cewis / Durch Got und durch sin paradis“. Das Wort passt zum Inhalt und steht im Reim auf -is.
  - V. 13045 bis 13047: „Und von des priesters worten / Der sich zu den zwein orten / Des altares crucewis denet“, dort ein Wort an `lemma_3479` (kriuzewîse), ADV. Die Stelle belegt Wort und Schreibung, meint aber die Haltung des Priesters.
  - Die in der Frage genannte Form „cruͤcewis“ hat im Entwurf keinen Beleg: Er schreibt durchgehend *cruce* (40), *cruces* (24) und *crucewis* (1). „crn“ für „cru“ wäre ein u/n-Fehler, wie ihn der Entwurf auch in V. 17149 „Uud“ zeigt. Das ist ein Schluss, kein Beleg.
- Vorschlag: Vorher in Helm 1907 (archive.org, `dieapokalypsehe00heslgoog`) bei V. 13295 Text und Apparat ansehen: Das könnte die Frage erledigen. Für den Lauf war die Seite gesperrt. Sonst die Form in der Frage berichtigen. „Uud“ gehört auf die Korrekturliste zu PR #724.
- Neue Zeile: `@wachauer Frage: Soll V. 13295 „crn cewis“ als crucewis (ein Wort, Lemma kriuzewîse) in den Text oder unverändert bleiben?`
- Zeitpunkte: unser letzter Kommentar 2026-12-07, ihr letzter 2026-11-16. Derselbe Kommentar vom 01.12. enthält eine Abnahmezeile zum Prüfpaket, sie muss erhalten bleiben.

### #460 (seit 2026-12-12)
- Frage heute: Dürfen wir `AXU_18452_5` (jaget) und `JT_48611000_4` (jagenes) beide auf `lemma_3102` jagen mit VRB umhängen, wie du es bei jagennes entschieden hast? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/460#issuecomment-7651408208))
- Klasse: 3
- Belege:
  - JT ist durch sie selbst fast entschieden: *jagennes* (JT_43134000_4, „der erste was er jagennes“) hat sie am [15.10.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/460#issuecomment-6195157283) als Verb bestimmt, es steht heute an `lemma_3102` VRB. Bei *jagenes* (JT_48611000_4, „andolt der meister jagenes“) schrieb sie „vermutlich Verb + Pronomen (jagen+ez)“. Der Folgevers hat an derselben Stelle „den baten si do sagenes“, *sagenes* steht an `lemma_5061` VRB.
  - AXU ist weniger sicher: AXU_18452_5 „die wârheit hie dem gelîche jaget“ reimt auf „gesaget“, und AXU_15897_4 „ob in darumbe zwîvel jaget“ ist gleich gebaut und steht an `lemma_3102` VRB. Der Sinn des Verses bleibt aber dunkel. Unser Argument vom 12.12., ohne *jaget* fehle das finite Verb, gilt nur, wenn *gelîche* Adjektiv oder Adverb ist, wie es heute annotiert ist.
  - Die Wörterbuchbelege im Kommentar vom 12.12. hat der Lauf nicht nachgeschlagen, die Seiten waren gesperrt.
- Vorschlag: Die Frage ist schon fast eine Bestätigung. Kürzer und mit dem Vers im Satz ist sie ohne den Thread zu beantworten.
- Neue Zeile: `@wachauer Frage: Ist jagenes (JT) Verb wie dein jagennes, und ist jaget in „die wârheit hie dem gelîche jaget“ (AXU) auch Verb?`
- Zeitpunkte: unser letzter Kommentar 2026-12-12, ihr letzter 2026-10-15.

### #788 (seit 2026-12-12)
- Frage heute: Soll für das Wort `moß` in `BRE_D1_7r_2_4` ein neues Lemma „masse“ angelegt werden, passen die Konzepte am neuen Lemma *gesprinc*, und willst du ein Feld für Entstehungszeit und -ort im Header? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/788#issuecomment-7653561955))
- Klasse: 3
- Belege:
  - **moß:** Was die Frage nicht sagt: Katharina hat dieses Wort am 26.11. selbst entschieden, für mâz. `ingest/bre/pruefung/lemma-korrekturen.tsv` führt es als Nr. 103 mit `lemma_11184` mâz, Quelle „KZW 2026-11-26“. Silvans „masse, stf.“ kam zwei Tage später (`silvan-antworten.json`, mit Verweis auf DWB und Lexer). Im Vers steht „so er dein ein moß und ein semel hat“, und in fünf anderen Zeugen hängen *mas*, *masz* und *mass* an mâz (etwa BRE_D3_7_20_5 „faßt er danocht ein masz in zutzel“).
  - **gesprinc:** Alle 11 Belege im Korpus tragen dieselbe der drei Bedeutungen, die mit dem Konzept Getränke („Du pist mir gar ein süß gespreng“). Die beiden anderen (Binnengewässer, Grund der Aktion) haben keinen Beleg.
  - **Entstehungszeit und -ort:** Das ist das Thema von #118 („Datierung, Raum und Sprachstufen im TEI-Header“), seit 21.10. ausdrücklich auf Werk und Handschrift erweitert. Hier braucht es dafür keine zweite Frage.
  - **Werktitel** (vierter Punkt im Body): Sie folgen ihrem Beispiel vom [24.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/147#issuecomment-7128831889) „Weingrüße (München, BSB, Cgm 713)“; auf die Rückfrage vom 25.11. kam keine Antwort.
- Vorschlag: Auf *moß* verkürzen. Darunter zur Kenntnis: gesprinc mit Getränke, Werktitel bleiben wie nach ihrem Beispiel, Datierung läuft in #118. DWB und Lexer waren für den Lauf gesperrt.
- Neue Zeile: `@wachauer Frage: Bleibt moß („ein moß und ein semel“) bei mâz, wie du am 26.11. entschieden hast, oder wird es masse, wie Silvan meint?`
- Zeitpunkte: unser letzter Kommentar 2026-12-18, von ihr keiner im Thread.

### #789 (seit 2026-12-13)
- Frage heute: Welche Wortart sollen die 30 *zuo*-Belege der Weingrüße unten bekommen, die wir nicht sicher als Adverb einordnen konnten? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/789#issuecomment-7668926148))
- Klasse: 3
- Belege:
  - Die Weingrüße überliefern dieselben Verse mehrfach. Die Parallelen klären 17 der 30:
  - **zerrinnen, nicht zuo (4):** BRE_COD13711_22r_10_6, BRE_D1_6r_1_6, BRE_MGQ2370_31r_11_6, BRE_MGQ495_11v_11_8 „das in gelts zü ryn“. BRE_D3_9_9 hat „zerrinn“, BRE_OCT145_100v_9 „zerinn“, beide an `lemma_7821` zerrinnen. Das *rin* daneben hängt heute in drei Zeugen am Fluss Rhein (`lemma_4881`), im vierten an *ringe*. Das berichtigen wir selbst.
  - **zerblæjen, nicht zuo (2):** BRE_COD13711_27v_4_5, BRE_D1_7v_6_6 „den pauch zü plehst“. BRE_OCT145_207v_9 hat „zerplest“.
  - **Verbpartikel, also ADV (8):** *zu lauffen* in BRE_COD13711_25r_17_5, BRE_D3_14_7_5, BRE_MGQ495_11r_20_5 und BRE_MS1590_123r_1_5 steht nach *müssen*, und sechs Zeugen schreiben es zusammen (etwa BRE_GEORG1508_151v_13 „zulauffen“). *zu sagen* und *zu sachen* in BRE_CGM713_193v_8_6, BRE_COD13711_24v_10_6 und BRE_MGQ2370_30v_3_6 steht nach *will*, BRE_HS5339A_107v_18 hat „zusachen“. *zu fliessen* in BRE_MGQ2370_28v_1_6 schreiben vier Zeugen zusammen (etwa BRE_D1_4v_3 „ein edels zufliessen“).
  - **Präposition wie in den Parallelen (3):** BRE_D1_3v_32_6 „zu paden“ (PRP in BRE_D2, BRE_MGQ2370, BRE_MGQ495), BRE_D3_3_31_4 „zü springen“ (PRP in BRE_D5), BRE_COD13711_26v_15_5 „dein vor zü in genommen“ (PRP in BRE_D2).
  - **Offen bleiben 13:** *zu mal* (5) und *zu samen* (6) sind eine Regelfrage. Zusammengeschrieben sind beide im Korpus ADV (`lemma_19860` zemâl, `lemma_7847` zesamene). Getrennt steht *zuo* davor in ADP und WZB als PRP, sonst fast immer unentschieden als `PRP CNJ`. Zwei Einzelstellen sind nicht lesbar zu machen: BRE_CGM713_193v_1_3 „So er offt zu fur seinen gesellen trinckt“ und BRE_MGQ495_12v_17_2 „Unnd kaum zu von dir kumbt zu mitternacht“, wo die Parallelen das erste *zu* nicht haben.
  - Nebenbefund, bei uns: Dieselben *zu sagen* und *zu fliessen* stehen in BRE_GEORG1508, BRE_GUELF296, BRE_MGQ495 und BRE_OCT145 heute als PRP und müssten mitgezogen werden.
- Vorschlag: Die 17 im Kommentar mit Parallelstelle auflisten (sie kann widersprechen) und nur noch die Regel für *zu mal* und *zu samen* fragen. Die zwei Einzelstellen bleiben ohne Wortart. Die Rückfrage zu *reyen* (BRE_D1_2v_6_5, BRE_D3_3_7_5) bleibt daneben bestehen.
- Neue Zeile: `@wachauer Frage: Sind getrenntes zu mal und zu samen in den Weingrüßen Präposition (wie in ADP) oder ADV (wie zemâl und zesamene)?`
- Zeitpunkte: unser letzter Kommentar 2026-12-13, von ihr keiner im Thread.

### #797 (seit 2026-12-13)
- Frage heute: Welche der 60 Belege unten sind adverbiales *zuo* und sollen `ADV` werden, und gibt es Folgewort-Klassen, die du pauschal so entscheiden würdest? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/797#issuecomment-7671753803))
- Klasse: 3
- Belege:
  - Den Grundsatz hat sie am [24.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/147#issuecomment-7128831889) für die Weingrüße entschieden: *zuo* „darf zusätzlich `ADV` bekommen, aber nur bei den Belegen, wo das im Kontext die richtige Wortart ist“. Offen ist, ob das auch im übrigen Korpus gilt, und nach welchen Regeln.
  - Folgewort-Klassen gibt es, wenn man zusätzlich auf die Schreibung achtet. Gemessen an den unentschiedenen `PRP CNJ` nach *da*, *dar*, *hin*, Stichproben vom Sprachmodell dieses Laufs gelesen, nicht von einem Menschen:
  - **zuo am Vers- oder Zeilenende: in der Regel ADV.** 687 Belege (dar 619, da 49, hin 19), 42 zufällig gezogene gelesen, alle adverbial, etwa IW_5864_6 „waz ob iu got dâ zuo / selbe sînen rât gît“.
  - **ze am Vers- oder Zeilenende: PRP.** 14 Belege (da 11, hin 3), alle gelesen, etwa PKP_1900800260_12 „da ze / jerusalem“.
  - **dar zuo vor Verb im selben Vers: in der Regel ADV.** 1.242 Belege, 30 zufällig gezogene gelesen, alle adverbial, etwa HTR_188380_4 „swenne man in dar zuo twinget“. *dar ze* vor Verb (13 Belege, auch über die Versgrenze, alle gelesen) ist dagegen *ze* mit Infinitiv, etwa OVG_3716000_1 „dar ze komen geladen“.
  - **Ausnahmen gibt es in beiden Klassen**, vor allem in Prosa und in Texten, die *ze* als *zu* schreiben: PL3_359411_16 „als der da zu / dem tode arbeit“ ist Präposition am Zeilenende, PL2_204530_2 „vil geringer dan dar zu faren“ ist *zu* mit Infinitiv. Wie viele es sind, ist nicht gezählt. Pauschal nach Skript geht es also nicht, die Ausnahmen müssen vorher heraus.
  - **Nicht pauschal** geht es vor Nomen, Artikel und Pronomen: Nr. 25 der Liste, ROT_34800_1 „dar zo niuele hat sie hus“, ist Präposition mit Ortsname, Nr. 28, TRO_27117_1 „dar zuo daz er si raeche“, nicht.
  - **Ein Widerspruch, den die Frage nicht nennt:** Zusammengeschriebenes *darzuo* (`lemma_1095`) kennt im Lexikon nur PRP, und alle 2.845 Belege sind PRP. Würde nur das getrennte *dar zuo* ADV, trügen zwei Schreibungen desselben Worts verschiedene Wortarten. *hinzuo* (`lemma_20523`, 24 Belege) ist ADV. Für *hinze* hat sie in #27 PRP festgelegt.
- Vorschlag: Statt 60 Einzelurteilen nach der Geltung ihrer Entscheidung fragen, dazu nach *darzuo*. Die zwei Regeln gehören in den Kommentar darunter, sie kann widersprechen. Sie gelten nur für adverbiale Belege; Infinitive und Präpositionen wie oben sortieren wir vorher aus, auch das steht dann dort. Der Rest bleibt `PRP CNJ` bis zum Durchgang in #27.
- Neue Zeile: `@wachauer Frage: Gilt dein ADV für adverbiales zuo auch außerhalb der Weingrüße, und soll auch darzuo (heute PRP) ADV werden?`
- Zeitpunkte: unser letzter Kommentar 2026-12-13, von ihr keiner im Thread.

### #807 (seit 2026-12-15)
- Frage heute: Dürfen die txtLc-Exportdateien von MAI und NEI wie die übrigen 664 öffentlich in `sources/linecode-export/` liegen? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/807#issuecomment-7735848188))
- Klasse: 3
- Belege:
  - Die beiden Texte sind verschiedene Fälle, und die Frage wirft sie zusammen.
  - **NEI:** Am [10.09.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/267#issuecomment-5617924828) schrieb sie: „Das ist eine interne Verwendung, unter der Hand weitergegeben von den Autorinnen an uns, nie vollständig geklärt.“ Das spricht gegen eine weitere öffentliche Datei und steht weder im Body noch in der Frage.
  - **MAI:** Für MAI ist kein solcher Grund notiert. Die Ausgabe (Classen 2006) liegt in der Schutzfrist wie die der sieben anderen `no-print`-Texte (HUB1, HUB2, MML, MRL, MRS, MSB1, RLS), deren Exportdateien seit #806 im Repo liegen (`sources/linecode-export/README.md`).
  - Nicht Klasse 2: Nach derselben README hat sie sich die Entscheidung für beide im Paket vorbehalten. Ihren Wortlaut dort konnte der Lauf nicht lesen, das Paket liegt im Drive.
- Vorschlag: Nach den beiden Texten trennen.
- Neue Zeile: `@wachauer Frage: Darf die Exportdatei von MAI ins Repo wie bei den sieben anderen no-print-Texten, und bleibt NEI draußen?`
- Zeitpunkte: unser letzter Kommentar 2026-12-15, von ihr keiner im Thread.

### #710 (seit 2026-12-15)
- Frage heute: Welche der 38 Texte in der Tabelle im Body sollen noch aufgenommen werden, und für welche kennst du eine greifbare Edition? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/710#issuecomment-7739407106))
- Klasse: 3
- Belege:
  - 38 = 13 erledigte oder anderswo geführte + 25 offene:
  - **318 Hesler** ist in Arbeit (#262, PR #724). **181 Fußesbrunnen** hat sie am [15.04.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/68#issuecomment-4252929085) selbst als künftigen Text genannt („Kontakt und Interesse aufrecht“).
  - **185 Marienlegenden** ist wahrscheinlich schon da: 26 Korpustexte stammen aus Richert 1965 (`grep -lE "Marienlegenden aus dem Alten" tei/*.xml`). Offen ist nur, ob das Ticket von 2015 diese Sammlung meinte.
  - **In anderen Tickets geführt (6):** 159 und 160 Roriczer, 183 Lucidarius und 319 Altväter in #266, 164 Weinbuch und 320 Knab in #263. Für 319 ist die Archivdatei gesperrt (FnhdC, `sources/INVENTAR-ARCHIV.md`).
  - **Titel nicht bestimmbar (4):** 175, 182, 184, 187 (Kommentar vom 13.12.).
  - **Offen (25):** 153, 154, 156, 157, 158, 162, 163, 165, 166, 171, 172, 173, 174, 176, 177, 179, 180, 186, 188, 189, 190, 191, 193, 195, 314.
  - Die Editionsfrage ist im Kommentar vom 13.12. schon weitgehend beantwortet, sie kann entfallen. Die Angaben dort hat der Lauf nicht nachgeprüft.
  - **Alternative, Entscheidung bei Christian:** #264 und #266 sind seit 18.12. bis 01.03.2027 eingefroren, [mit Verweis](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/266#issuecomment-7834945489) auf ihre Reihenfolge CoReMA, Weingrüße, Borte, ARITHMETIC. #710 ist derselbe Fall. Einfrieren nähme ihr die Frage vorerst ganz ab.
- Vorschlag: Einfrieren wie #266, oder auf die 25 verkürzen und nach dem Streichen fragen, wie es der Ablauf im Body vorsieht.
- Neue Zeile: `@wachauer Frage: Welche der 25 noch offenen Texte aus der alten Mantis-Wunschliste (2015 bis 2017) sollen nicht mehr ins Korpus?`
- Zeitpunkte: unser letzter Kommentar 2026-12-15, von ihr nur der Body.

### #139 (seit 2026-12-17)
- Frage heute: Passt der Wortlaut, mit dem die Header der vier CoReMA-Kochbücher die maschinelle Annotation vermerken? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/139#issuecomment-7802067619))
- Klasse: 3
- Belege:
  - Die zitierten Sätze stehen wörtlich in allen vier Dateien (`grep -nE 'Sprachmodell' tei/COR_*.tei.xml`).
  - Seit der Frage ist ein dritter Vermerk dazugekommen, den sie im Fragetext nicht sieht: „Bedeutungen (ana) am Kontext bestimmt, wo das Lemma in lexicon.xml mehrere hat, mit Sprachmodellen (…), noch nicht von Menschen geprüft.“
  - Eine Vorgabe von ihr zu solchen Vermerken gibt es nicht, auch nicht in `docs/TEI-MODEL.md` oder `docs/DECISIONS.md`. Christian hat die Fassung am 17.12. gewählt (`scripts/ingest/cor/README.md`: „KZW kann den Wortlaut ändern“).
- Vorschlag: Zur Bestätigung verkürzen und im Kommentar alle drei Sätze zeigen. Im selben Thread steht noch die Frage vom 16.12. (*vemme*, *wirtz*, *formen*, *bastel*), sie darf beim Umformulieren nicht verloren gehen.
- Neue Zeile: `@wachauer Frage: Darf der Vermerk „mit Sprachmodellen, noch nicht von Menschen geprüft“ in den CoReMA-Headern so bleiben?`
- Zeitpunkte: unser letzter Kommentar 2026-12-23 (an Julia), ihr letzter 2026-07-09. Die Zeile gehört deshalb in einen neuen Kommentar.

### #27 (seit 2026-12-17)
- Frage heute: Dürfen wir die sicheren CNJ-Fälle neu bestimmen (Messung vom 12.12.), und passen die vier Regeln unten für den Wortart-Durchgang? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/27#issuecomment-7809929316))
- Klasse: 3
- Belege:
  - **CNJ ist entschieden**, von ihr am [10.07.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/27#issuecomment-4933985662): „wir lassen all diejenigen als CNJ …, die wir nicht sicher taggen können. Setz dir eine Erinnerung und geh im Dezember 2026 nochmal durch die CNJ.“ Was den Durchgang aufhält, ist das Golden Set aus `docs/POS-TAGSET.md` §6.3: 200 von Menschen geprüfte Fälle. Die Prüfseite liegt seit 17.12. bereit, eine ausgefüllte ist im Thread nicht zurückgekommen.
  - ***wan* (Frage vom 12.12.)** führt ihre Tabelle im Body unter `SCNJ`. Ob das auch für kausales *wande* gilt, sagt sie dort nicht.
  - **Regel 1 (Wörter ohne Lemma aussparen) ist offen, aber falsch begründet.** Die Frage spricht von unlemmatisierten Texten. Nach der Zählung des Laufs hat kein Text 50 % oder mehr Wörter ohne Lemma. Es sind häufige mehrdeutige Formen mitten im Vers: *in*, *ir*, *er*, *si*, *man*, *was*.
  - **Regel 2 (`@comp`, `@needsSplit` zurückstellen)** weicht von ihrem Body vom November 2025 ab. Ihre spätere Entscheidung in [#464](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/464#issuecomment-5776443538) nennt nur Doppeltagging und Dokumentation. Kein Text verwendet die Attribute.
  - **Regel 3 (Verbpartikel vorerst nur ADV):** Den Tag hat sie am 08.07. festgelegt („Konvention (ADV + `@ana`)“). Nur der Aufschub der `@ana`-Markierung ist neu.
  - **Regel 4 (`@reason` und `tei_all`)** ist eine Schemafrage für Christian. Für `ADJ NOM` hat sie `@reason` in [#387](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/387#issuecomment-6121680313) schon verlangt. Der Verweis auf „GAP 1“ stimmt nicht, gemeint ist GAP 13 in `schema/mhdbdb.rnc`.
  - Zum Ganzen ihr Wort vom [29.05.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/27#issuecomment-4576872233): Sie möchte, dass die Policy-Entscheidungen bei uns liegen, „Mir wird das Thema hier zu fachlich intensiv“.
- Vorschlag: Nur Regel 1 fragen. *wan* als `SCNJ`, Regel 2 und Regel 3 als unsere Absicht darunterschreiben, der sie widersprechen kann. CNJ und Regel 4 aus der Frage nehmen. Das Golden Set als eigene Bitte nennen.
- Neue Zeile: `@wachauer Frage: Sollen auch Wörter ohne Lemma (oft in, ir, er) schon eine Wortart bekommen, oder erst nach der Lemmatisierung?`
- Zeitpunkte: unser letzter Kommentar 2026-12-17, ihr letzter 2026-07-30.

## Klasse 4: bleibt offen

### #579 (seit 2026-10-16)
- Frage heute: Soll als Erstes die Stellenangabe in den Treffern der Multi-Lemma-Suche eindeutig gemacht werden (Arbeitspaket A unten)? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/579#issuecomment-6209867949))
- Klasse: 4
- Belege:
  - Erneut geprüft, weil am [23.12.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/579#issuecomment-7996274380) ein Kommentar dazukam: Paket C (Hilfetext) ist umgesetzt, „Die Frage an @wachauer vom 16.10. zu Paket A gilt weiter.“
  - Paket A ist weiter nicht gebaut: `formatLineRef` in `assets/js/search/kwic-service.js` gibt nur `V. n`, `Z. n` oder `S. n` aus. Zur Reihenfolge hat sie sich nirgends geäußert.
- Vorschlag: offen lassen, eine Prioritätsentscheidung, die keine Quelle trifft.
- Zeitpunkte: unser letzter Kommentar 2026-12-23, ihr letzter 2026-10-15.

### #216 (seit 2026-11-08)
- Frage heute: Sind WGA_118600_5, RLS_140304_1, FR1_3026030_4 und FR1_3001060_7 Personifikationen (NAM, "Frau Minne") oder normales Nomen? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/216#issuecomment-6725503169))
- Klasse: 4
- Belege:
  - Erneut geprüft, weil am [18.12.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/216#issuecomment-7839910996) ein Kommentar dazukam. Seine 14 Nebenfunde aus #824 betreffen andere Stellen.
  - Die vier Stellen sind unverändert. Neu ist ein Indiz für FR1_3026030_4 „wer zeret brustlich vroun minne gut ?“: Die Kurzform *vroun* oder *froun* steht in FR1 nur fünfmal, die vier anderen Belege sind „vroun/froun eren“, also Frau Ehre. Das spricht für Frau Minne, entscheidet es aber nicht. Für die drei übrigen gibt es keine neue Quelle.
  - Erledigt ist die Nebenfrage zu *frô* im Kommentar vom 08.11.: Die drei RVBR-Belege tragen `lemma_7260`, der Typ `type_372365` steht in `variants.xml`.
- Vorschlag: offen lassen. Wer die Zeile anfasst, nennt die Stellen besser mit Vers (WGA 1186, RLS 113,4, Frauenlobs Minneleich 1,6 und 26,3), denn `frage_text()` entfernt die Unterstriche der IDs.
- Zeitpunkte: unser letzter Kommentar 2026-12-18, ihr letzter 2026-09-01.

### #265 (seit 2026-11-27)
- Frage heute: Legst du den Ordner „Die Gedichte Reinmars von Zweter“ (RTF je Ton plus `Anmerkungen Zweter.doc`) in den DHCraft-Drive unter `Projekte/mhdbdb/extern/`, und passt für „Demnächst im Korpus“ das 2. Quartal 2027? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/265#issuecomment-7212355322))
- Klasse: 4
- Belege:
  - Die Aufnahme nach Roethe 1887 ist seit ihrer Antwort vom [26.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/265#issuecomment-7200614971) beschlossen. Der erste Teil der Frage ist eine Handlung: Die Dateien liegen laut Body und `sources/INVENTAR-ARCHIV.md` nur auf ihrem OneDrive.
  - Das Quartal ist nirgends festgelegt. Am [21.10.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/537#issuecomment-6322268588) wollte sie in #537 „dann ohne Q die anderen“, ohne zu sagen, welche Texte sie meint.
- Vorschlag: offen lassen. Das Quartal eilt nicht, solange die Dateien fehlen: `data/demnaechst-zeitplan.json` erlaubt einen Eintrag ohne Quartal.
- Zeitpunkte: unser letzter Kommentar 2026-11-27, ihr letzter 2026-11-26.

### #537 (seit 2026-12-12)
- Frage heute: Sollen wir #537 schließen und Freigaben für „Demnächst im Korpus“ künftig im jeweiligen Ingest-Ticket einholen? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/537#issuecomment-7651368086))
- Klasse: 4
- Belege:
  - Die Frage antwortet auf ihre eigene vom [01.12.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/537#issuecomment-7305504790) („Sollen wir das hier als Dauerissue markieren …?“) und ist schon mit Ja oder Nein zu beantworten.
  - Die Bedingung fürs Schließen ist erfüllt: Die Greisenklage steht seit 13.12. auf der Seite ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/537#issuecomment-7668787839)), Julia hat die Liste am 30.11. abgenommen. Der vorgeschlagene Weg ist an der Greisenklage schon einmal gegangen worden (#651).
  - Nebenbefund, bei uns: Im Monatslauf vom 01.01.2027 (PR #871, offen) warnt der Build, dass `data/demnaechst-zeitplan.json` noch das geschlossene #147 nennt.
- Vorschlag: offen lassen, wie sie dasteht. Ob sie das Ticket als Ort behalten will, weiß nur sie.
- Zeitpunkte: unser letzter Kommentar 2026-12-13, ihr letzter 2026-12-01.

### #830 (seit 2026-12-17)
- Frage heute: Soll die Leseansicht bei einem Kochrezept anzeigen, in welchen anderen Kochbüchern des Korpus dasselbe Rezept steht, und wenn ja, wie ähnlich müssen die Fassungen dafür sein? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/830#issuecomment-7810338342))
- Klasse: 4
- Belege:
  - Eine Frage nach Nutzen und Geschmack. Die Suche nach „Parallelrezepte“ findet nur #830, #139 und #44, eine Entscheidung steht in keinem davon.
  - #255 (Parallelüberlieferung in den Auswertungen) fragt etwas anderes und ist selbst offen.
- Vorschlag: offen lassen. Beispiele, Zahlen und ein Vorschlag (streng anfangen) stehen im Body.
- Zeitpunkte: unser letzter Kommentar 2026-12-17, von ihr keiner im Thread.
