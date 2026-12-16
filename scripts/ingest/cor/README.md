# COR: CoReMA-Pilot (Kochrezepte des Mittelalters)

Stufe 0 und Phase 1 (Lemma, bisher nur M11) für den Pilot aus Issue [#139](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/139): vier Kochbücher, Bs1, GR1, M11 und W1 (Entscheidung chsteiner, 05.11.2026), Siglen `COR_BS1`, `COR_GR1`, `COR_M11`, `COR_W1`. Das Ergebnis liegt in [`ingest/cor/`](../../../ingest/cor/README.md), nicht in `tei/`, und es gibt noch keine Eintragung in `authority-files/` (Entscheidung chsteiner, 08.11.2026). Die gemeinsame Sitzung war am 16.12.2026, ihre Entscheidungen stehen unten.

## Quelle und Rechte

- **Lokal, kein Abruf.** Die Daten stammen aus dem Nachbar-Repository `corema` (`data/published/annotated/<buch>.recipes.xml`, die Rezeptebene: normalisierter Lesetext mit semantischer Annotation). Das Skript liest nur und kopiert nichts ins Repository. `--corema-dir` nennt die Wurzel, Vorgabe ist `../corema`.
- **Gepinnt über sha256.** Jede Ausgabe nennt Pfad und sha256 der gelesenen Datei im Header (`bibl/note[@type="provenance"]`), `ingest/cor/quellen.tsv` fasst alle vier zusammen. Das Repository `corema` ändert sich laufend (Korrekturläufe), die Dateien weichen von GAMS ab. Wer neu erzeugt, vergleicht zuerst die sha256.
- **Lizenz der Textdaten:** CC BY 4.0 (steht in jedem TEI der Quelle, Faksimile-Lizenz gilt hier nicht). Die Ausgabe übernimmt sie für Daten und Annotationen (Entscheidung chsteiner, 09.11.2026). Förderhinweis FWF I 3614 und Zitierweise sind im Header.

## Skripte

| Skript | Was es tut | Schreibt |
|---|---|---|
| `01-convert-corema-to-mhdbdb.py` | Konvertiert ein Buch (`--buch bs1`) oder alle (`--buch alle`) nach MHDBDB-TEI, prüft Gegenproben und validiert gegen `schema/mhdbdb.rng`, im Speicher und nach dem Schreiben aus der Datei. `--trocken` schreibt nichts | `ingest/cor/<SIGLE>.tei.xml`, `<SIGLE>.annotationen.tsv`, bei `alle` auch `quellen.tsv` |
| `10-lemma.py` | Phase 1, Lemmatisierung je Buch (Abschnitt unten). Nutzt die Helfer aus `scripts/ingest/bre/bre_annot.py` | `@lemmaRef` im TEI, `ingest/cor/phase1/<SIGLE>.lemma-*.tsv` |
| `test_lemma.py` | Mini-Fixtures für `10-lemma.py` (Ausschluss, Einteilung, Übernahme, SPLIT, Messung) und für die Sperre in `01` | |
| `test_cor.py` | Mini-Fixtures für Tokenisierung, Platzierung von `<pb>` und `<note>`, verschachtelte `<ab>`, Worttrennung (`WORTTRENNUNG`), harte Fehler, Text außerhalb von `<w>`, `<pc>` und `<note>` | |

```bash
python -P -E scripts/ingest/cor/01-convert-corema-to-mhdbdb.py --buch w1 --corema-dir <pfad>/corema
python -P -E scripts/ingest/cor/01-convert-corema-to-mhdbdb.py --buch m11 --trocken --corema-dir <pfad>/corema
python -P -E scripts/ingest/cor/test_cor.py
python -P -E scripts/ingest/cor/test_lemma.py
```

**Sperre:** `01` ersetzt eine Datei mit `@lemmaRef` nur mit `--ueberschreiben`. Solange M11 annotiert ist, bricht deshalb auch `--buch alle` ab, zum Nachmessen reicht `--trocken`. Nach dem Überschreiben setzen `10-lemma.py assign` und `apply` die Annotation aus `ingest/cor/phase1/` neu.

Die letzte Zeile der Ausgabe (`VERDICT`) nennt je Buch Wörter und Schemastatus. Exit 1 bei Quellfehler, fehlgeschlagener Gegenprobe oder nicht validem Ergebnis.

## Abbildung

| Quelle | TEI |
|---|---|
| Leerraum | trennt `<w>`, dazu zwei Stellen in M11 nach der Liste `WORTTRENNUNG` im Skript |
| `. , : ; ! ? " /` allein stehend oder am Wortrand | `<pc>`, `join="left"`, am Einheitsanfang und bei führendem `"` `join="right"` |
| `<ab type="recipe">` | `<div type="recipe" n>` (`n` = `ab/@n`), Text in `<p>` |
| `<ab>` mit anderem `@type` (household, kitchenTip, medicinal, artTechnology, dietetics, parody) | `<div type="section" n>`, der Originaltyp steht in der Tabelle |
| verschachtelte `<ab>` (Unterrezept) | verschachteltes `<div>`, der Text des Elternrezepts läuft danach in einem neuen `<p>` weiter |
| Titel am Rezeptanfang (vor ihm kein Wort) | `<head>` |
| `div/title`, `div/seg ana=intro\|close`, `div/dateline` | `<head>`, `<ab type="intro">`, `<ab type="close">`, `<ab type="dateline">` im äußeren `<div>` |
| `<pb n>` | `<pb n>` |
| `<note xml:lang>` | `<note type="editorial-de\|editorial-en">`, nicht tokenisiert. Das Schema kennt an `<note>` kein `@xml:lang`, deshalb steht die Sprache im Typ. Ein `<ref target>` in der Notiz (M11: 1, sonst keines in den vier Büchern) steht als Zeile `note/ref` in der Tabelle, verankert am letzten Token vor der Notiz. Ein anderes Element in der Notiz bricht ab |
| `<foreign xml:lang>` | `@xml:lang` an den betroffenen `<w>` |
| alle übrigen Elemente | Zeile in `annotationen.tsv` |

`xml:id` der Wörter: `{SIGLE}_{Blatt}_{lfd. Nr. auf dem Blatt}`, Blatt `0` vor dem ersten `<pb>`. Die Nummer zählt `<w>` und `<pc>` gemeinsam und läuft über Wiederholungen derselben Blattangabe weiter.

## annotationen.tsv

Die semantische Auszeichnung der Quelle hat im Schema keinen Platz und geht nicht verloren. Eine Zeile je Element, Spalten `einheit` (xml:id der umgebenden Quell-`<ab>`, `-` auf Ebene des äußeren `<div>`), `art` (Elementname, dazu `ab` und `seg`), `von` und `bis` (erste und letzte `xml:id` von `<w>`/`<pc>`, leer bei einem Element ohne Token), `n_w`, `attribute` (`name=wert`, getrennt durch ` | `) und `text` (nur bei kurzen Begriffen wie ingredient, tool, dish, name, ref, date, title, time). Bei `art=ab` ist `von`/`bis` das erste und letzte Token des Rezepts. Läuft der Text des Elternrezepts nach einem Unterrezept weiter, liegen die Token des Unterrezepts dazwischen und gehören zu `von..bis` (gemessen: Bs1 4 von 306, GR1 1 von 284, M11 0, W1 1). Nur `n_w` zählt den eigenen Umfang ohne Unterrezepte. Bei `art=note/ref` sind `von` und `bis` das Token vor der Notiz.

Gegenprobe im Skript: die Zeilenzahl je `art` ist gleich der Elementzahl in der Quelle, Elemente in `<note>` zählen als `note/<name>`. Zusätzlich ein eigener Zeichenrundlauf über den Text der Notizen.

## Gegenproben und harte Fehler

- Ein Element oder Attribut außerhalb der Tabellen im Skript bricht ab (`HarterFehler`), ebenso Text zwischen den Kindern des äußeren `<div>`.
- Zeichenrundlauf: die Zeichen aller `<w>`/`<pc>` (ohne Leerraum) sind gleich dem Text der Quelle ohne `<note>`.
- Gleiche Zahl `<ab>`, `<pb>`, `<note>` und Datumszeilen in Quelle und Ausgabe, keine doppelte `xml:id`.
- Text, der außerhalb von `<w>`, `<pc>` und `<note>` im `<text>` landet, sieht kein Rundlauf (Hinweis des Reviewers zu #696). Die Gegenprobe `text_ausserhalb` verlangt deshalb, dass dort nur Leerraum steht, im Speicher und an der geschriebenen Datei. Ein Treffer bricht ab.

## Phase 1: Lemma

`10-lemma.py` geht buchweise vor, M11 zuerst (entschieden 16.12.2026). Schritte: `assign`, `batches`, `uebernehmen`, `apply`, für M11 dazu `messen`. Die Entscheidungen stehen in `ingest/cor/phase1/`. Die Batches entscheidet Claude Sonnet 5.5 als Subagent nach [`anleitungen/ANLEITUNG-lemma.md`](anleitungen/ANLEITUNG-lemma.md), mit der Anweisung, nichts unter `tei/`, `ingest/` und `authority-files/` zu lesen. Nach ihren Transcripts haben sie das auch nicht getan. Dass es eine lemmatisierte Parallele gibt, sagt ihnen weder Prompt noch Anleitung. Anders als bei BRE werden auch die `<w>` in `<head>` lemmatisiert, weil die Rezepttitel zum Text gehören und GSP es ebenso hält.

**Ausschluss.** Für M11 sind die Belege aus `GSP` und `DES2` vom Nachschlagewerk abgezogen (`AUSSCHLUSS` im Skript). 497 Paare aus Form und Lemma fallen dadurch weg. Zwei davon (`gyssen`, `hauet`) sind je einmal auch in BRE belegt, `variants.xml` zählt diesen Beleg nicht mit. In M11 kommen beide Formen nicht vor.

**Abdeckung M11** (8 048 `<w>`, Ausgabe von `assign` und `apply`, 16.12.2026):

| | Wörter |
|---|---:|
| eindeutig, direkt gesetzt | 4 405 |
| mehrdeutig, am Kontext entschieden | 2 877 |
| **mit `@lemmaRef`** | **7 282 (90,5 %)** |
| mehrdeutig, Hapax, zurückgestellt | 112 |
| mehrdeutig, abstain | 12 |
| ohne Treffer (`COR_M11.lemma-unmatched.tsv`) | 642 |

**Messung gegen GSP** (`messen`, 16.12.2026). Grundmenge sind die 6 043 Wörter, die in beiden Texten formgleich stehen und in GSP ein Lemma haben. 569 davon haben hier keines.

| Herkunft | mit Lemma | gleich wie GSP | anders |
|---|---:|---:|---:|
| automatisch, ein Kandidat | 4 084 | 4 059 (99,4 %) | 25 |
| LLM, je Form (bulk) | 1 343 | 1 312 (97,7 %) | 31 |
| LLM, je Wort (instance) | 47 | 35 (74,5 %) | 12 |
| zusammen | 5 474 | 5 406 (98,8 %) | 68 |

**Nicht jede Abweichung ist ein Fehler hier.** Am Kontext und an den Bedeutungen in `lexicon.xml` gelesen (Claude Fable 5.2, gegengelesen vom `reviewer`, 16.12.2026, nicht von KZW geprüft) teilen sich die 68 Wörter so auf, die Liste steht in `COR_M11.lemma-abweichungen-GSP.tsv`:

- **35 falsch in GSP:** `wine` 12 (*wine* „Geliebte“ statt *wîn*), `brat` 8 und `brate` 2 (Substantiv statt Imperativ von *brâten*), `rost` 5 (Metallrost statt Bratrost *rôst*), `brue` 3 (*briuwen* statt *brüeje*), `wizzen` 2 (*wiʒʒen* statt *wîʒ*), `im` 1, `in` 1 („wirf in denne in milich“), `male` 1 („alzvo male“ als *maln*, im Korpus sonst *mâl* [ADV]).
- **28 falsch hier:** `ribe` 7, `mal` 6 und `male` 1 (*maln*), `schele` 5, `wiseln` 4 (Weichseln), `nuezze` 3, `lauch` 1, `stuertze` 1. 21 davon kommen aus dem automatischen Abgleich: die Form ist im übrigen Korpus nur unter einem anderen Lemma belegt und hat es ohne Kontextprüfung bekommen.
- **5 offen:** `gefuelten` 3 (*gevültez* oder *vüllen*), `in` 1, `wisze` 1.

Die 28 sind nicht korrigiert, damit die Messung nachvollziehbar bleibt.

**Für W1, BS1 und GR1** (`assign --trocken`, 16.12.2026) bleiben `GSP` und `DES2` im Nachschlagewerk, Küchenformen wie `ribe` oder `schele` haben damit ihr richtiges Lemma unter den Kandidaten. Die Fehler aus GSP wandern aber auf demselben Weg mit.

| Buch | `<w>` | eindeutig | mehrdeutig | ohne Treffer |
|---|---:|---:|---:|---:|
| COR_W1 | 18 729 | 10 983 (58,6 %) | 6 530 (34,9 %) | 1 216 (6,5 %) |
| COR_BS1 | 24 031 | 15 168 (63,1 %) | 7 655 (31,9 %) | 1 208 (5,0 %) |
| COR_GR1 | 24 300 | 14 311 (58,9 %) | 8 352 (34,4 %) | 1 637 (6,7 %) |

## Entschieden und offen

Stand nach der Sitzung vom 16.12.2026 (chsteiner, Kommentar in #139). Wo kein Entscheid steht, ist der Punkt mechanisch gelöst, damit Stufe 0 durchläuft, und nicht inhaltlich beurteilt.

- **Welche Ebene.** Gewählt ist die Rezeptebene (normalisiert, annotiert). Die hyperdiplomatische Ebene (`data/published/glyph/<buch>.xml`, Abkürzungsauflösung, Zeilenumbrüche) ist nicht verwendet. Für Bs1, GR1 und W1 liegt zusätzlich `data/unpublished/normalized/` vor, für M11 nicht.
- **M11 ist dieselbe Handschrift wie GSP.** Das „Buoch von guoter spise“ steht nach der Ausgabe Hajek schon als `GSP` im Korpus (`work_205`, dort auch `DES2`, eine verwandte Überlieferung). M11 bleibt im Pilot als Messlatte für die Lemmatisierung (entschieden 16.12.2026). Ob `COR_M11` nach `tei/` kommt, ist danach eine Frage an KZW. Für die Messung müssen `GSP` und `DES2` aus dem Nachschlagewerk: `variants.xml` ist aus dem Korpus abgeleitet und enthält ihre Formen mit den Lemmata, an denen gemessen wird.
- **Segmentierung: entschieden (16.12.2026).** Eine Quell-`<ab>` ist ein `<div>`, die Rezeptzählung der Edition und die verschachtelten Unterrezepte bleiben. GR1 bekommt keine synthetischen `<head>`. In GR1 steht der Titel im Satz (`Item wildw machen ein guet air von mandel`), deshalb gibt es dort fast keine `<head>` (9 gegen 289, 101 und 278 in den anderen). Die Titelspannen stehen als `art=title` in der Tabelle.
- **Wortgrenzen.** An drei Stellen setzt die Quelle eine Elementgrenze ohne Leerraum zwischen zwei Buchstaben. Zwei sind fehlende Leerzeichen und seit dem 16.12.2026 getrennt (`WORTTRENNUNG`): `konkavelite Zvo` (m11.1) und `caleus vnd` (m11.25), GSP schreibt beide als zwei Wörter. Passt ein Eintrag der Liste nicht mehr genau einmal auf die Quelle, bricht das Skript ab. Jede andere Stelle meldet es nur. Die dritte, `Iungen|huner` (w1.164, `huner` steht im `<ingredient>`), ist ein Wort mit Elementgrenze mittendrin und richtig als ein `<w>`. Acht `<pb>` stehen in der Quelle mitten im Wort (Bs1 1, GR1 7) und sind hinter das Wort gestellt, damit das Wort ganz bleibt.
- **Interpunktion.** `. , : ; ! ? " /` wird `<pc>`. Apostroph und Binnenzeichen (`1/2`, `vah'n`) bleiben im Wort. In GR1 und W1 gibt es kaum Interpunktion (111 und 24 `<pc>`).
- **Semantische Schicht.** Die Q-IDs von ingredient, tool und dish (`commodity`) können die Sense-Disambiguierung stützen (#139, 10.07.). Wie sie in `concepts.xml` und `@ana` ankommen, ist nicht entschieden. Daran hängt eine zweite Frage: [DATA-MODEL.md → Stage 0](../../../docs/DATA-MODEL.md#stage-0-schema-conversion-mechanical) verlangt, dass Elemente, die das Schema nicht kennt, im Text stehen bleiben und als offene Entscheidung gemeldet werden. Stufe 0 legt die semantische Auszeichnung stattdessen verlustfrei in `annotationen.tsv` neben den Text. **Entschieden (16.12.2026):** Für den Pilot bleibt das so, als Ausnahme von dieser Regel. Ob die Elemente ins TEI zurückkommen (und das Schema dafür wächst), wird beim Umzug nach `tei/` entschieden, zusammen mit der Anbindung an `concepts.xml`.
- **Schema.** `<note>` ohne `@xml:lang` (siehe oben). Das übrige Schema reicht für alle vier Bücher, es gibt keinen Verstoß, den ein Platzhalter verdeckt.
- **Header.** Gesetzt seit dem 16.12.2026: Gattung `genre_dd3d7dd7` (Kochbuch) mit der Oberkategorie `genre_1d40ec18` (Kochkunst), wie in GSP und MBS1, und Sprachstufe `gmh` wie im ganzen Korpus (die Unterscheidung nach Sprachstufen ist #118, die Angabe der Quelle steht in `ingest/cor/quellen.tsv`). Platzhalter bis zur Registrierung in `tei/`: `works.xml#work_TBD` (je Buch ein eigenes Werk, für M11 hängt es an der Frage oben) und `#<SIGLE>_TBD`. Autor `person_anonym`, Datum `2026`. Nicht mehr offen ist die Lizenz: CC BY 4.0 (chsteiner, 09.11.2026), die Lizenz der Textdaten der Quelle, übernommen wie bei ARI (dort CC BY-SA 4.0). Bis dahin trugen die Header CC BY-NC-SA 4.0 nach dem Bestandsmuster.
- **Wortzahl.** Der Pilot hat 75 108 `<w>` und 1 428 `<pc>`. Die Zahl von 79 000 Wörtern (Messung 10.07. an der hyperdiplomatischen Ebene) ist eine andere Ebene mit anderer Zählweise.
- **Zeitebene der Quelle.** Entschieden, nicht mechanisch: Stufe 0 ist auf den Stand `04835312` von `corema` gehoben und nimmt alle Attribute mit, auch `resp` (chsteiner, 13.12.2026, #139). Dort tragen `<time>` die Attribute `type`, `subtype`, `ana`, `cert`, `resp`, `quantity`, `unit`, `atLeast` und `atMost`, `<title>` dazu `cert` und `resp`. Sie stehen wie alle anderen in der Spalte `attribute` von `annotationen.tsv`, `resp` nennt dort die annotierenden Agenten aus `corema`. Das Schema ist nicht berührt.
- **Gegenprobe fyndling.** Die 213 Lemmavorschläge (#376) betreffen W1 und GR1 und kommen erst nach der Lemmatisierung.
