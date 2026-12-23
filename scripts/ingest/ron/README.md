# RON: Rontzier, Kunstbuch von mancherley Essen (Wolfenbüttel 1598)

Stufe 0 zu Issue [#730](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/730) nach [`docs/DATA-MODEL.md` → Ingest procedure](../../../docs/DATA-MODEL.md#ingest-procedure-taking-in-new-texts). Das Ergebnis ist ein Entwurf in [`ingest/ron/`](../../../ingest/ron/README.md). Es liegt nicht in `tei/`, hat keine Einträge in `authority-files/` und keine Lemmata.

## Quelle und Rechte

- **Quelle:** `neongrau/fyndling-tei`, Commit `27a5b137e3c66fbf792c341fca1d27275df6aaf8`, Datei `tei/books/rontzier.xml`, 12.320.674 Bytes, sha256 `28a68047e91309debfad02365c0bef12c1674833cbceabca9c7f2af106cce369`. Beide Skripte prüfen die sha256, der Konverter bricht bei einer Abweichung ab. Die Datei liegt nicht im Repository, `--laden` holt sie nach `temp/ron/` (gitignoriert).
- **Transkription:** Ralf René Vitasek (Fyndling.de), im Header als Bearbeiter der Transkription. Übernommen ist je Rezept nur `<div type="original">` (Entscheidung KZW, 25.11.2026). Der moderne Titel, die Übersetzung, die Zutatenliste und die Anmerkungen bleiben weg.
- **Rechte:** Ralf hat die Transkription am 23.11.2026 per Mail unter jeder Lizenz freigegeben, die das Projekt braucht, und am 07.12.2026 CC BY 4.0 genannt. Der Vermerk CC BY-SA 4.0 in der Quelldatei nennt Übersetzung, Anmerkungen und Zutatenerschließung, also Teile, die hier fehlen.

## Skripte

| Skript | Was es tut |
|---|---|
| `01-convert-fyndling-to-mhdbdb.py` | konvertiert, validiert gegen `schema/mhdbdb.rng` und schreibt die drei Dateien in `ingest/ron/`. Bricht bei jedem unbekannten Element oder Attribut in `<text>` ab, auch in den Teilen, die wegbleiben, und bei jedem unbekannten Zeichen der Transkription. Den `<teiHeader>` der Quelle liest es nicht |
| `02-pruefen.py` | stellt aus der Ausgabe den Zeichenstrom der Quelle samt Umbrüchen wieder her und vergleicht Rezept für Rezept. Prüft die Zahlen der Lieferung, die Tabellen und beide Schemata. Benutzt keinen Code des Konverters |
| `test_ron.py` | Mini-Fixtures für den Konverter |

```bash
python -P -E scripts/ingest/ron/01-convert-fyndling-to-mhdbdb.py --laden --datum 2026-12-23
python -P -E scripts/ingest/ron/02-pruefen.py
python -P -E scripts/ingest/ron/test_ron.py
```

`--datum` steht im Header. Mit demselben Datum entstehen dieselben Bytes.

## Abbildung

| Quelle | TEI |
|---|---|
| `<div type="recipe" xml:id="ron-0961a">` | `<div type="recipe" n="961a">`, Text in einem `<p>` |
| Leerraum | trennt `<w>` |
| `/ . , : ( )` | `<pc>`, auch ohne Leerraum daneben (`Saltz/Muſcaten` sind zwei Wörter und eine Virgel) |
| Apostroph und `⸗` | bleiben im Wort (3 Stellen) |
| `<pb n>` | `<pb n>`, mitten im Wort als Kind von `<w>` (58 Stellen) |
| `pb/@facs` | `ingest/ron/seiten.tsv`, das Schema kennt an `<pb>` kein `@facs` |
| `<lb>` | `<lb>` ohne `@n`: Weil gedruckte Zeilen in der Quelle fehlen (offene Frage 1), wäre eine gezählte Zeile nicht die Druckzeile |
| `<lb break="no">` mitten im Wort | hinter dem Wort, das Wort bleibt ganz. Die Trennstelle steht in `ingest/ron/umbrueche.tsv` |

`xml:id` der Wörter: `RON_{Rezept}_{lfd. Nr.}`, also `RON_0961a_3`. Die Nummer zählt `<w>` und `<pc>` gemeinsam. Das Rezept steht in der ID statt der Seite, damit ein Nachtrag nur die Nummern im betroffenen Rezept verschiebt.

Der Leerraum um eine Virgel geht nicht in die Ausgabe ein. Er ist nach Angabe des Bearbeiters schon in der Transkription nicht diplomatisch erfasst.

## Offene Fragen

Der Entwurf legt sich an diesen Stellen vorläufig fest. Entschieden ist davon nichts.

1. **In der Quelle fehlt gedruckter Text.** Die Konversion verliert nichts, aber der Transkription selbst fehlt zweierlei. Die Mail des Bearbeiters vom 07.12.2026 nennt als weggelassen unter anderem Rezeptnummern, Kolumnentitel und Kustoden, diese beiden nicht:
   - **Überschriften der Abschnitte.** Das Register führt 462 Abschnitte. „Blamminſy Gemuͤß“ und „Von Mandelkeſen“ aus `ron_heading_fixes.tsv` kommen in der Transkription nicht vor. Wie viele fehlen, ist nicht gemessen: Zwei Überschriften stehen als Rezepttext in der Quelle, `ron-2411` („Schmaltz oder Milchfladen.“) und `ron-1321` („Von Hirſch/ Rehe/ Schweinen vnd Haſen Wildbrat Paſteten/“). Mindestens eine Überschrift trägt Angaben zum Rezept („… in einem vorzienten Keſſel / mit zimlichem waſſer abzukochen …“, Anmerkung zu ron-0469).
   - **Vorbemerkungen zu Rezeptgruppen**, also Anweisungen, die für alle folgenden Rezepte gelten: „Man ſol ſie allezeit / ehe ſie gebraten werden / mit einem Meſſerruͤcken ſchlagen“ vor den Karbanarten (ron-0587, Lesefehler der Texterkennung berichtigt), „Alle nachfolgende Fiſche kan man in Baumöl … backen“ (Scan 464). Der Bearbeiter kennt sie, 184 seiner Anmerkungen enthalten das Wort „Vorbemerkung“. In `sources/rontzier/protokoll/ron_start_fixes.tsv` stehen 49 gestrichene Zeilenblöcke ab 40 Buchstaben, von 35 davon findet sich weniger als die Hälfte in der Transkription (Vergleich über Folgen von neun Buchstaben, 23.12.2026). Eine genaue Zahl der fehlenden Vorbemerkungen ist das nicht: Der Text im Protokoll ist rohe Texterkennung, und einzelne Vorbemerkungen gehen über zwei Seiten.

   **Empfehlung:** Ralf vor der Lemmatisierung um beides bitten. Überschriften kommen dann als `<head>`, Vorbemerkungen als eigener Absatz vor das erste Rezept der Gruppe. In diesen beiden Formen bricht der Konverter ab, bis das eingebaut ist. Steht der Nachtrag dagegen im selben `<p>` wie das Rezept, wird er zu Rezepttext, und als `<note>` im `<back>` fällt er weg. Vor dem Neupinnen ist deshalb der Diff der Quelle zu lesen.
2. **Sigle.** `RON` ist frei und entspricht dem Kürzel des Bearbeiters. **Empfehlung:** `RON`, ohne `COR_`, denn das Buch gehört nicht zu CoReMA. Bei einer anderen Sigle sind `SIGLE` in `01` und in `02` sowie die Fixtures in `test_ron.py` zu ändern und `ingest/ron/` neu zu erzeugen.
3. **Lizenz.** Der Header trägt CC BY 4.0. **Empfehlung:** so lassen. Es ist die Lizenz, die der Bearbeiter zuletzt genannt hat, und bei CoReMA wurde ebenso entschieden (chsteiner, 09.11.2026). CC BY-NC-SA 4.0 wäre nach der Mail vom 23.11. ebenfalls erlaubt.
4. **Segmentierung.** `div/@n` übernimmt die Zählung des Bearbeiters: Position im gedruckten Gesamtregister, 49 Nummern unbelegt, sieben Unternummern mit `a`. **Empfehlung:** übernehmen und nicht neu durchzählen, sonst passt keine Nummer mehr zu fyndling und zum Protokoll in `sources/rontzier/protokoll/`.
5. **Langes s und Nasalstrich.** 18.777 von 85.628 Wörtern enthalten `ſ`, 153 einen Nasalstrich (`vñ`, `bekom̃e`). `mhg_normalizer.py` und `text-normalizer.js` lösen beides nicht auf, die Suche nach „fleisch“ fände „fleiſch“ nicht. **Empfehlung:** Zeichen im Text lassen wie im Druck, `ſ` zu `s` in beiden Normalisierungen ergänzen (wie #780 für das überschriebene e), in einem eigenen PR vor der Lemmatisierung. Der Nasalstrich ist mehrdeutig (`vñ` für *vnd*) und gehört in die Lemmatisierung.
6. **`<lb>` im Wort.** Das Schema erlaubt in `<w>` seit #147 `<pb>`, aber kein `<lb>`. Deshalb stehen 2.659 Trennstellen in einer Tabelle. **Empfehlung:** das Schema um `<lb>` in `<w>` erweitern (tei_all erlaubt es) und die Tabelle auflösen. Das ist eine Schemaänderung und braucht KZWs Wort.
7. **Paratexte.** Titelblatt, Vorrede, Register und Kolophon liegen getrennt in `sources/rontzier/` und sind nicht eingearbeitet. **Empfehlung:** Titelblatt, Vorrede und Kolophon als eigener Schritt, das Register nicht als Text aufnehmen.
8. **Platzhalter im Header.** `work_TBD`, `person_TBD` und `genre_TBD`. Die Person fehlt in `persons.xml`, GND 11980851X und Wikidata Q110432034 sind nachgeschlagen und verweisen aufeinander. Als Gattung liegt Kochbuch (`genre_dd3d7dd7`) nahe. Was bei einem Kochbuch ein Werk ist, wird in #730 gesondert entschieden. Als Sprache steht wie bei CoReMA pauschal `gmh`.

## Auffällige Stellen der Quelle

Der Konverter ändert daran nichts. `02-pruefen.py` gibt die Großbuchstaben, die Umbrüche, die Umlaute und die Einzelfälle mit ihren `xml:id` aus. **Empfehlung:** Ralf die Liste schicken und einen korrigierten Stand neu pinnen.

- 18 Wörter mit Großbuchstaben im Inneren, vermutlich fehlt ein Leerzeichen (`mitZucker`, `inWaſſer`).
- 5 Umbrüche zwischen einem Buchstaben und seinem überschriebenen e (`lo|ͤſet`, `Hu|ͤner`).
- 8 Wörter mit modernem `ö` oder `ü`, wo der Druck sonst ein überschriebenes e hat (3.015 Wörter): `darüber` (ron-0035), `Bütter` (ron-0106), `löſet` und `böge` (ron-0449), `Brüh` (ron-0801), `hölet` (ron-1198), `Böge` (ron-1357), `Stöhr` (ron-1797).
- 2 Überschriften im Rezepttext: `ron-2411` und `ron-1321` (offene Frage 1).
- 3 Einzelfälle: `be⸗ſprengt` (ron-0136) und `Rinder⸗` (ron-1577) mit stehengebliebenem Trennstrich, `Kalkuniſch'` (ron-0531).
- 6 Zeilenwechsel, an denen vielleicht eine Worttrennung nicht markiert ist, weil die zusammengesetzte Form anderswo mindestens zweimal steht und ein Teil allein höchstens einmal: `Weitzen mehl` (ron-0425), `braun butter` (ron-0428), `Peterſilgen wurtzeln` (ron-0674), `zu ſamen` (ron-0697), `Haar tuch` (ron-0740), `wein eſsig` (ron-1287). Einmal gemessen am 23.12.2026, nicht Teil des Prüfskripts.
