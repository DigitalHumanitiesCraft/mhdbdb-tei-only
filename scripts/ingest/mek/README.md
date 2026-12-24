# MEK: Meißnisches Küchenbuch (München, BSB, Cgm 4128, 1571)

Stufe 0 zu Issue [#803](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/803) nach [`docs/DATA-MODEL.md` → Ingest procedure](../../../docs/DATA-MODEL.md#ingest-procedure-taking-in-new-texts). Das Ergebnis ist ein Entwurf in [`ingest/mek/`](../../../ingest/mek/README.md). Es liegt nicht in `tei/`, hat keine Einträge in `authority-files/` und keine Lemmata. Bauweise wie bei Rontzier (#730, PR #865).

## Quelle und Rechte

- **Quelle:** `neongrau/fyndling-tei`, Commit `b9098baa0bb5af087040905eaafb5884a623a6c2`, Datei `tei/books/muenchner_cgm4128.xml`, 733.180 Bytes, sha256 `cca6fc430af19f5ad5bb8b4676a9ddd4a3b8b8e39ace3e5dc938fc2c6d9212ad`. Beide Skripte prüfen die sha256, der Konverter bricht bei einer Abweichung ab. Die Datei liegt nicht im Repository, `--laden` holt sie nach `temp/mek/` (gitignoriert).
- **Transkription:** Ralf René Vitasek (Fyndling.de), im Header als Bearbeiter der Transkription. Übernommen ist je Eintrag nur `<div type="original">`. Der moderne Titel, die Übersetzung, die Zutatenliste und die Anmerkungen bleiben weg.
- **Rechte:** Handschrift gemeinfrei, Digitalisat Public Domain Mark 1.0, Transkription vom Bearbeiter unter CC BY 4.0 freigegeben (#803). Der Vermerk CC BY-SA 4.0 in der Quelldatei nennt Übersetzung, Anmerkungen und Zutatenerschließung, also Teile, die hier fehlen.

## Skripte

| Skript | Was es tut |
|---|---|
| `01-convert-fyndling-to-mhdbdb.py` | konvertiert, validiert gegen `schema/mhdbdb.rng` und schreibt die vier Dateien in `ingest/mek/`. Bricht bei jedem unbekannten Element oder Attribut in `<text>` ab, auch in den Teilen, die wegbleiben, und bei jedem unbekannten Zeichen der Transkription. Den `<teiHeader>` der Quelle liest es nicht |
| `02-pruefen.py` | stellt aus der Ausgabe die Zeichenfolge der Quelle samt Umbrüchen und Auszeichnung wieder her und vergleicht Eintrag für Eintrag. Prüft die Zahlen, die Tabellen und beide Schemata. Benutzt keinen Code des Konverters |
| `test_mek.py` | Mini-Fixtures für den Konverter |

```bash
python -P -E scripts/ingest/mek/01-convert-fyndling-to-mhdbdb.py --laden --datum 2026-12-23
python -P -E scripts/ingest/mek/02-pruefen.py
python -P -E scripts/ingest/mek/test_mek.py
```

`--datum` steht im Header. Mit demselben Datum entstehen dieselben Bytes.

## Zahlen der Lieferung

| | laut Mail | gemessen |
|---|---|---|
| Einträge | 171 (132 Hauptkochbuch, 39 Nachträge) | 171 (132, 39) |
| Wörter | rund 13.200 | 13.102 durch Leerraum getrennte Zeichenfolgen, 12.894 `<w>` (9.434 Hauptkochbuch, 3.460 Nachträge) |
| Stellen mit `[?]` | 96 | 83 in der Transkription (22 Hauptkochbuch, 61 Nachträge), 84 in der ganzen Datei |

Woher die Differenz von 13 Stellen `[?]` kommt, ist offen. Vielleicht zählt die Mail den Rohtext, der mehr enthält. Mit den 11 Stellen `[…]` wären es 94.

## Abbildung

| Quelle | TEI |
|---|---|
| `<div type="recipe" xml:id="m4128-009">` | `<div type="recipe" n="9">`, Text in einem `<p>` |
| `<div type="appendix">` um die Nachträge | `<div type="section">` um die 39 Einträge. Der Vorspann darin ist Text von fyndling und bleibt weg |
| Leerraum | trennt `<w>` |
| `. , \|` | `<pc join="left">`, vor dem Wort `join="right"` (`.2.`). Steht auf beiden Seiten Leerraum, geht er verloren: Das Schema kennt nur `left` und `right`. Betroffen sind 22 Zeichen, alle 14 `\|` und 8 Punkte |
| `1/2` | ein `<w>` |
| `od(er)` | `<w>od<expan>er</expan></w>`, wie BRE (#147) |
| `\nach/` | `<w><add place="above">nach</add></w>`, wie BRE |
| `<del>` | `<hi rend="line-through">`, wie BRE. Das Schema kennt kein `<del>` |
| `<gap reason="illegible"/>` in `<del>` | unverändert |
| `[?]` | `<note type="transcription">Lesung unsicher</note>` hinter dem Wort, wie BRE (offene Frage 5) |
| `[…]` | bleibt als Zeichenfolge im Wort stehen (offene Frage 6) |
| Zeile mit `##` | `<div type="section">` mit `<head>` im Eintrag (4 Stellen, offene Frage 8) |
| `<pb n>` | `<pb n>`, mitten im Wort als Kind von `<w>` |
| `pb/@facs` | `ingest/mek/seiten.tsv`, das Schema kennt an `<pb>` kein `@facs` |
| `=` am Zeilenende mit `<lb break="no"/>` | das Wort bleibt ganz, `<lb break="no"/>` steht dahinter. Trennstelle und Trennzeichen stehen in `ingest/mek/umbrueche.tsv` |
| `hiefft= [?]` am Zeilenende in 143, ohne `break="no"` | bleibt getrennt: `hiefft=` und `en`. Die einzige solche Stelle, sie steht als Ausnahme im Konverter, jede weitere bricht ab |
| `=` in der Zeile, `+`, `₰`, `℔` | bleiben als Zeichen in `<w>` stehen |

`xml:id` der Wörter: `MEK_{Eintrag}_{lfd. Nr.}`, also `MEK_009_3`. Die Nummer zählt `<w>` und `<pc>` gemeinsam.

## Offene Fragen

Der Entwurf legt sich an diesen Stellen vorläufig fest. Entschieden ist davon nichts.

1. **Der Rohtext fehlt.** Titelblatt, Kapitelüberschriften, Handwechsel, Randnotizen, der Vermerk von 1771 und die Adressnotiz von 1571 (Bl. 65v) stehen nur dort. Er liegt weder im Repository noch in der Quelle. **Empfehlung:** Ralf vor der Lemmatisierung darum bitten. Wohin die Teile gehören:
   - Titelblatt vor Eintrag 1, als eigener Abschnitt,
   - vier Kapitelüberschriften als `<head>` je eines `<div type="chapter">` um die Einträge 1 bis 132. Wo das zweite, dritte und vierte Kapitel beginnt, sagt der Rohtext,
   - Handwechsel vor den betroffenen Nachträgen. `<handShift>` kennt das Schema nicht, das braucht dann eine eigene Entscheidung,
   - Randnotizen an ihrer Stelle, das Schema kennt `<add place="margin">`,
   - Vermerk von 1771 und Adressnotiz: Sie gehören zur Geschichte der Handschrift, vermutlich in den Header. Der Vermerk liegt nach 1600 und damit außerhalb des Korpuszeitraums.

   Kommen die Teile als neue Elemente in die Quelle, bricht der Konverter ab, bis das eingebaut ist. Stehen sie dagegen im selben `<p>` wie ein Rezept, werden sie zu Rezepttext, und als Anmerkung im `<back>` fallen sie weg. Vor dem Neupinnen ist deshalb der Diff der Quelle zu lesen.
2. **Sigle.** `MEK` ist frei. `MKB`, das näher läge, ist im Korpus vergeben. **Empfehlung:** `MEK`, ohne `COR_`, denn das Buch gehört nicht zu CoReMA (so auch der Vorschlag `RON` in PR #865). Bei einer anderen Sigle sind `SIGLE` in `01` und in `02` sowie die Fixtures in `test_mek.py` zu ändern und `ingest/mek/` neu zu erzeugen.
3. **Lizenz.** Der Header trägt CC BY 4.0. **Empfehlung:** so lassen. Es ist die Lizenz des Bearbeiters, und bei CoReMA wurde ebenso entschieden.
4. **Segmentierung und Typ der Nachträge.** `div/@n` übernimmt die Zählung des Bearbeiters, 1 bis 171. Alle Einträge tragen `type="recipe"`, auch die Nachträge, die keine Kochrezepte sind: Das Schema hat keinen passenderen Wert. `eintraege.tsv` schlägt je Nachtrag eine Art vor (28 Heilmittel, 6 Tierarznei, 2 Getränk, 1 Hausrezept, 2 unklar). Der Vorschlag stammt von Claude, am Text bestimmt, von niemandem geprüft. **Empfehlung:** Zählung und `recipe` übernehmen, denn der Aufbau ist auch bei den Heilmitteln der eines Rezepts. Die Art als `@subtype` aufnehmen, wenn KZW sie im Korpus haben will. Das wäre eine Schemaänderung.
5. **Unsichere Lesungen.** Die 83 `[?]` folgen dem Muster der Weingrüße. Die Leseansicht blendet solche Vermerke aus (Entscheidung KZW, 27.11.2026), die Unsicherheit steht dann also im TEI und nicht vor den Lesenden. Das Schema kennt dafür auch `<unclear>`, im Korpus kommt es nicht vor. **Empfehlung:** beim Muster der Weingrüße bleiben. Auf wie viele Wörter sich ein `[?]` bezieht, sagt die Quelle nicht, der Vermerk steht deshalb nur dahinter. `[?]` ist nicht der einzige Vorbehalt: Einzelne Anmerkungen der Quelle widersprechen der Transkription oder schränken sie ein (nächster Abschnitt). **Empfehlung** dazu: Ralf um Korrektur an der Transkription bitten, dann neu pinnen. Eintrag 134 hat sechs `[?]` in seiner ersten Zeile und gehört vor der Lemmatisierung noch einmal ans Bild.
6. **Verlorene Stellen.** 11 Wörter enthalten `[…]` (`hŭn[…]`, `auff[…]ng`). Das passende `<gap>` ist im Schema nur neben einem Wort erlaubt, nicht darin. **Empfehlung:** `<gap>` in `<w>` zulassen, zusammen mit der nächsten Frage. Das ist eine Schemaänderung und braucht KZWs Wort.
7. **`<lb>` im Wort.** 99 Trennstellen stehen in einer Tabelle, weil das Schema in `<w>` kein `<lb>` erlaubt. **Empfehlung:** wie in PR #865 das Schema um `<lb>` in `<w>` erweitern und die Tabelle auflösen.
8. **Zeichen des Bearbeiters.** `##` steht an vier Stellen am Zeilenanfang (155 und dreimal 164) und ist hier als Zwischenüberschrift gelesen. `|` (14) trennt wohl Spalten, `+` (3, alle in 160) ist ungeklärt. Die Editionsprinzipien der Quelle erklären keines davon. **Empfehlung:** Ralf fragen.
9. **u-Bogen.** 2.185 von 12.894 Wörtern enthalten `ŭ`. Hier ist es kein Umlaut, sondern ein u mit Bogen. `mhg_normalizer.py` und `text-normalizer.js` machen aus `ŭ` aber `ue`, weil es in der Wenzelsbibel ein Umlaut ist: `gŭt` würde `guet`, `zŭcker` würde `zuecker`. Der automatische Abgleich mit dem Lexikon vergliche dann die falsche Form, und wer `zŭcker` ins Suchfeld eingibt, sucht ebenfalls nach `zuecker`. Die Suche nach „zucker“ ist nicht betroffen, sobald die Lemmata stimmen. **Empfehlung:** Zeichen im Text lassen und vor der Lemmatisierung eine Lösung nur für diesen Text bauen. Die gemeinsame Regel zu ändern würde die Wenzelsbibel treffen.
10. **Platzhalter im Header.** `work_TBD`, `person_TBD` und `genre_TBD`. Als Gattung liegt Kochbuch (`genre_dd3d7dd7`) nahe, für die Nachträge daneben Medizinische Rezeptsammlung (`genre_0ed995fe`). Was bei einem Kochbuch ein Werk ist, wird für #730 und #803 gemeinsam entschieden. Hier kommt dazu, ob die Nachträge anderer Hände zum selben Werk gehören. Als Sprache steht wie bei CoReMA pauschal `gmh`.
11. **Stand der Prüfung.** 37 Nachträge sind vom Bearbeiter gelesen und gegengelesen, aber nicht einzeln geprüft. Sie tragen 57 der 83 `[?]`. Der Stand steht im Header und je Eintrag in `eintraege.tsv`. **Empfehlung:** das Hauptkochbuch zuerst lemmatisieren.

## Auffällige Stellen der Quelle

Der Konverter ändert daran nichts. `02-pruefen.py` gibt die ersten drei Gruppen mit ihren `xml:id` aus.

- 4 Wörter mit `=`: `zŭ=machen` (105), `Reu=pontica` (163) und `vor=bintung` (164) mitten in der Zeile, vermutlich fehlt dort ein Zeilenumbruch. `hiefft=` (143) am Zeilenende, dort fehlt `break="no"`, gemeint ist vermutlich `hiefften`.
- 11 Wörter mit `[…]`: 134, 137, dreimal 139, 153, zweimal 162, 163, 166, 170.
- 12 Zeichen für Maß oder Münze: `₰` und `℔` neunmal, `+` dreimal.
- 7 Stellen, an denen eine Anmerkung der Quelle der Transkription widerspricht oder sie einschränkt. Bloße Erläuterungen zu einem vorhandenen `[?]` sind nicht aufgeführt. Gefunden unter den Anmerkungen, die als philologisch ausgezeichnet sind oder von Handschrift, Buchstaben, Transkription oder Zeilenende sprechen (23.12.2026), vollständig muss die Liste nicht sein:
  - 032: `stein,` am Zeilenende und `beissen` stehen als zwei Wörter, die Anmerkung liest „Ein Wort über das Zeilenende hinweg“.
  - 073: `Zimmet,` am Zeilenende und `rinden` ebenso, nach der Anmerkung „über das Zeilenende getrennt“.
  - 077: Die Streichung von `safft` ist „nicht ganz sicher“.
  - 111: `hinthŭn`, in der Handschrift stehe „eher herthün“.
  - 118: `vom fewer zŭm fewer`, die Handschrift habe „Vonn fernne zum fewer“.
  - 123: `Sack Kŭchenn [?]`, die Handschrift schreibe „Saack Kuchenn“.
  - 132: `Nach=` am Zeilenende und `vf` sind mit `break="no"` verbunden, im TEI steht deshalb `Nachvf`. Die Anmerkung liest zwei Wörter, „Nacht“ und „auf“.
- Bl. 59r fehlt in der Folge von 2r bis 59v. Ob die Seite leer ist, sagt die Quelle nicht.
