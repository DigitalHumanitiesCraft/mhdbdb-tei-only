# COR: CoReMA-Pilot (Kochrezepte des Mittelalters)

Stufe 0 und Phase 1 (Lemma) für den Pilot aus Issue [#139](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/139): vier Kochbücher, Bs1, GR1, M11 und W1 (Entscheidung chsteiner, 05.11.2026), Siglen `COR_BS1`, `COR_GR1`, `COR_M11`, `COR_W1`. Die vier Texte liegen seit dem 17.12.2026 in `tei/` und sind in `authority-files/works.xml` eingetragen, Tabellen und Entscheidungen bleiben in [`ingest/cor/`](../../../ingest/cor/README.md). Die gemeinsame Sitzung war am 16.12.2026, ihre Entscheidungen stehen unten.

## Quelle und Rechte

- **Lokal, kein Abruf.** Die Daten stammen aus dem Nachbar-Repository `corema` (`data/published/annotated/<buch>.recipes.xml`, die Rezeptebene: normalisierter Lesetext mit semantischer Annotation). Das Skript liest nur und kopiert nichts ins Repository. `--corema-dir` nennt die Wurzel, Vorgabe ist `../corema`.
- **Gepinnt über sha256.** Jede Ausgabe nennt Pfad und sha256 der gelesenen Datei im Header (`bibl/note[@type="provenance"]`), `ingest/cor/quellen.tsv` fasst alle vier zusammen. Das Repository `corema` ändert sich laufend (Korrekturläufe), die Dateien weichen von GAMS ab. Wer neu erzeugt, vergleicht zuerst die sha256.
- **Lizenz der Textdaten:** CC BY 4.0 (steht in jedem TEI der Quelle, Faksimile-Lizenz gilt hier nicht). Die Ausgabe übernimmt sie für Daten und Annotationen (Entscheidung chsteiner, 09.11.2026). Förderhinweis FWF I 3614 und Zitierweise sind im Header.

## Skripte

| Skript | Was es tut | Schreibt |
|---|---|---|
| `01-convert-corema-to-mhdbdb.py` | Konvertiert ein Buch (`--buch bs1`) oder alle (`--buch alle`) nach MHDBDB-TEI, prüft Gegenproben und validiert gegen `schema/mhdbdb.rng`, im Speicher und nach dem Schreiben aus der Datei. `--trocken` schreibt nichts | `tei/<SIGLE>.tei.xml`, `ingest/cor/<SIGLE>.annotationen.tsv`, bei `alle` auch `quellen.tsv` |
| `10-lemma.py` | Phase 1, Lemmatisierung je Buch (Abschnitt unten). Nutzt die Helfer aus `scripts/ingest/bre/bre_annot.py` | `@lemmaRef` im TEI, `ingest/cor/phase1/<SIGLE>.lemma-*.tsv` |
| `11-corresp.py` | Setzt `@corresp` auf den Typ in `variants.xml`, wo es für Lemma und Form genau einen gibt, und trägt die drei `<change>`-Zeilen in den Header ein. Mehrfach ausführbar | `@corresp` und `revisionDesc` im TEI |
| `12-sense.py` | Setzt `@ana`, wo das Lemma in `lexicon.xml` genau eine Bedeutung hat (Abschnitt „Phase 3“). Mehrfach ausführbar | `@ana` und `revisionDesc` im TEI |
| `13-sense-kontext.py` | Setzt `@ana` am Kontext, wo das Lemma mehrere Bedeutungen hat: Arbeitsdateien für ein Sprachmodell, Übernahme der Antworten, Eintrag ins TEI (Abschnitt „Phase 3“). `apply` ist mehrfach ausführbar | `ingest/cor/phase3/<SIGLE>.sense.tsv`, `@ana` und `revisionDesc` im TEI |
| `test_lemma.py` | Mini-Fixtures für `10-lemma.py` (Ausschluss, Einteilung, Übernahme, SPLIT, Prüfung und Korrektur der automatischen Treffer, Wörter ohne Treffer, Prüfpaket, Abgleich mit der Quelle, Messung), für `11-corresp.py`, für `12-sense.py` und für die Sperre in `01` | |
| `test_sense.py` | Mini-Fixtures für `13-sense-kontext.py` (Arbeitsdateien, Übernahme, unsichere Antworten, Korrekturen, harte Fehler) | |
| `test_cor.py` | Mini-Fixtures für Tokenisierung, Platzierung von `<pb>` und `<note>`, verschachtelte `<ab>`, Worttrennung (`WORTTRENNUNG`), harte Fehler, Text außerhalb von `<w>`, `<pc>` und `<note>` | |

```bash
python -P -E scripts/ingest/cor/01-convert-corema-to-mhdbdb.py --buch w1 --corema-dir <pfad>/corema
python -P -E scripts/ingest/cor/01-convert-corema-to-mhdbdb.py --buch m11 --trocken --corema-dir <pfad>/corema
python -P -E scripts/ingest/cor/test_cor.py
python -P -E scripts/ingest/cor/test_lemma.py
python -P -E scripts/ingest/cor/test_sense.py
```

**Sperre:** `01` ersetzt eine Datei mit `@lemmaRef` nur mit `--ueberschreiben`. Solange M11, W1, BS1 und GR1 annotiert sind, bricht deshalb auch `--buch alle` ab, zum Nachmessen reicht `--trocken`. Nach dem Überschreiben setzen `10-lemma.py assign` und `apply` die Annotation aus `ingest/cor/phase1/` neu, danach laufen `11-corresp.py`, `12-sense.py`, `13-sense-kontext.py apply`, `scripts/update-disambig-status-493.py --sigle <SIGLE> --apply` und `scripts/sync/sync_tei_headers.py --works`. Ändert sich `tei/`, folgt der [Data-Change-Lifecycle](../../../docs/DATA-MODEL.md#data-change-lifecycle).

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

`10-lemma.py` geht buchweise vor, M11 zuerst (entschieden 16.12.2026). Schritte ab W1: `batches --stufe auto`, `autopruefung`, `assign`, `batches` (bulk, instance, split), `uebernehmen`, `apply`, dann für die Wörter ohne Treffer `batches --stufe ohne`, `uebernehmen --stufe ohne`, `assign`, `apply`, zuletzt `quellabgleich` (nur Ausgabe) und `pruefpaket`. Mehrere Schritte und alle vier Bücher gehen auch in einem Aufruf: `10-lemma.py assign apply pruefpaket --buch alle`. Ändert eine Korrektur ein Lemma, kann danach ein Schritt abbrechen oder eine unsichere Entscheidung im Prüfpaket fehlen, auch bei einzelnen Aufrufen: Das Wort verliert sein `@corresp`, `variants.xml` nennt aber noch das alte Lemma (gemessen 23.12.2026 an `ymber` und `gemuesz` in BS1). Fehlt dadurch eine unsichere Entscheidung aus `lemma-ohne.tsv`, nennt `pruefpaket` das Wort in einer Warnung, und `11-corresp.py --neue-typen` bricht ab, solange das Wort noch keinen Typ hat. Abhilfe: `extract-variants.py --apply`, dann `10-lemma.py assign apply pruefpaket --buch alle` (gemessen 23.12.2026 an `gemuesz`). Kennt das Nachschlagewerk die Form auch aus einem Text außerhalb der vier Bücher, bricht dabei `assign` ab, weil die Zeile nicht mehr in `lemma-ohne.tsv` gehört. M11 lief zuerst ohne die Prüfung der automatischen Treffer und wurde in diesem Zustand mit `messen` gegen GSP gehalten. Korrigiert ist es seit dem 16.12.2026, nach W1, BS1 und GR1. Die Entscheidungen stehen in `ingest/cor/phase1/`. Die Batches entscheidet Claude Sonnet 5.5 als Subagent nach [`anleitungen/ANLEITUNG-lemma.md`](anleitungen/ANLEITUNG-lemma.md), mit der Anweisung, nichts unter `tei/`, `ingest/` und `authority-files/` zu lesen. Nach ihren Transcripts haben sie das auch nicht getan. Dass es eine lemmatisierte Parallele gibt, sagt ihnen weder Prompt noch Anleitung. Anders als bei BRE werden auch die `<w>` in `<head>` lemmatisiert, weil die Rezepttitel zum Text gehören und GSP es ebenso hält.

**Die vier Bücher bestätigen sich nicht selbst.** Nachschlagewerk ist `variants.xml`, und das ist aus `tei/` abgeleitet. Seit dem Umzug stehen dort auch die Lemmata, die diese Bücher erst von hier bekommen haben. Ohne Gegenmaßnahme wäre jedes davon sein eigener Beleg: `assign` bricht dann bei allen vier Büchern ab, weil die Tabellen in `phase1/` nicht mehr zur Einteilung passen. Deshalb zieht `AUSSCHLUSS` für jedes Buch die Belege aller vier ab. Abgezogen wird nur, was `@corresp` trägt, denn nur das zählt `variants.xml`. Mit dem Ausschluss ändern `assign`, `apply`, `pruefpaket` und `11-corresp.py` an TEI und Tabellen nichts (gemessen 17.12.2026, nach der Regeneration von `variants.xml`). Wechselt ein Wort sein Lemma, fallen sein altes `@corresp` und `@ana` weg, `11-corresp.py` und `12-sense.py` setzen sie neu.

**Ausschluss für M11.** Zusätzlich sind die Belege aus `GSP` und `DES2` abgezogen (GSP steht seit dem 21.12.2026 gar nicht mehr in `variants.xml`). 520 Paare aus Form und Lemma fallen dadurch weg (497 vor den Korrekturen in GSP vom 16.12.2026). Zwei davon (`gyssen`, `hauet`) sind je einmal auch in BRE belegt, `variants.xml` zählt diesen Beleg nicht mit. In M11 kommen beide Formen nicht vor. Der Ausschluss bleibt auch nach der Messung, weil die Entscheidungen in `ingest/cor/phase1/` auf dieser Einteilung beruhen.

**Abdeckung M11 bei der Messung** (8 048 `<w>`, Stand `04d811d94`, 16.12.2026, heutiger Stand im Abschnitt „M11“ unten):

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
- **28 falsch hier:** `ribe` 7, `mal` 6 und `male` 1 (*maln*), `schele` 5, `wiseln` 4 (Weichseln), `nuezze` 3, `lauch` 1, `stuertze` 1. 21 davon kommen aus dem automatischen Abgleich: die Form ist im übrigen Korpus nur unter einem anderen Lemma belegt und hat es ohne Kontextprüfung bekommen (ab W1 gibt es diese Prüfung, siehe unten).
- **5 offen:** `gefuelten` 3 (*gevültez* oder *vüllen*), `in` 1, `wisze` 1.

Die 28 sind seither korrigiert, `gefuelten`, `in` und `wisze` unverändert. Messung und Liste beziehen sich auf den Stand davor. `messen` bricht ab, sobald eine Korrekturdatei da ist, weil die Korrekturen auch GSP heranziehen.

**Die 98,8 % messen die Übereinstimmung mit GSP, nicht die Richtigkeit.** Wo beide Texte denselben Fehler haben, zählt er als gleich: `saltz` steht in beiden durchgehend als Substantiv *salz*, an vier Stellen in M11 ist es sicher der Imperativ von *salzen* („vnd saltz die gans“), `rindes` ist *rinde* statt *rint*. Die nachträgliche Prüfung der automatischen Treffer (unten) beanstandet 52 Wörter, die hier und in GSP dasselbe Lemma haben.

### Prüfung der automatischen Treffer (ab W1)

Ein einziger Kandidat heißt nur, dass die Form im Korpus unter keinem anderen Lemma steht. In M11 hatten alle falschen automatischen Treffer, die der Vergleich mit GSP zeigt, höchstens 11 Korpusbelege. Deshalb prüft Sonnet jede solche Form mit höchstens 20 Belegen (`AUTO_MAX`) am Kontext, bevor `assign` sie setzt. An M11 vor der Korrektur gemessen (321 Formen, 913 Wörter, `COR_M11.lemma-auto.tsv`):

| gegen GSP | beanstandet | nicht beanstandet |
|---|---:|---:|
| anderes Lemma | 21 | 4 (`gefuelten` 3, `wisze` 1) |
| gleiches Lemma | 52 | 708 |
| in GSP ohne Lemma oder nicht formgleich | 43 | 85 |

**Korrekturdatei.** Was beanstandet ist, braucht eine Zeile in `<SIGLE>.lemma-korrektur.tsv`, sonst bricht `assign` ab. Der Schlüssel ist die normalisierte Form oder eine `xml:id` (die geht vor), ein leeres `resolved` nimmt das Lemma weg, auch ein schon gesetztes. Vor einem leeren `resolved` sucht man zweimal in `lexicon.xml`. Zuerst liest man alle Bedeutungen des automatischen Lemmas, nicht nur die erste: *asche* führt auch den Fisch (Süßwasserfische), `aschen` als Äsche war also richtig. Dann sucht man das gemeinte Wort selbst als Stichwort, in mittelhochdeutscher Schreibung und unabhängig von der Form im Text: `schnicz` war automatisch *snitzen*, das Substantiv *sniz* steht aber auch im Lexikon. Dasselbe gilt für Wörter, die ein Agent als abstain zurückgibt, denn er sieht nur die Kandidaten (`richt` als Gericht ist *rihte*). Von Hand blieben dabei Wörter übrig (`per` ist *bër*, `plud` ist *pluot*). Vollständiger ist der Vergleich jedes Worts ohne Lemma mit allen Stichwörtern, die dasselbe Konsonantengerüst haben (p wie b, t wie d, k wie g und ch, v wie f und w). Antworten aus dem Prüfpaket kommen als weitere Zeilen hierher, danach laufen `assign`, `apply` und `pruefpaket` noch einmal. Wird eine Korrektur zurückgenommen, brechen `assign` oder `apply` am alten Lemma ab: dann das TEI ohne Annotation aus Git zurückholen und neu setzen. Sie gilt auch für Formen über der Schwelle und für mehrdeutige Wörter, deren richtiges Lemma unter den Kandidaten fehlt (`mues` als Speise).

**Die Schwelle aus M11 reicht für W1 nicht.** W1 schreibt bairisch, und etliche Formen fallen mit einem häufigen anderen Wort zusammen: `weisz` (41 Belege als *wiʒʒen*, gemeint ist *wîʒ*), `chuem` (32 als *komen*, Kümmel), `pach` (75 als *bach*, backe), `peter` (402 als *Petrus*, in „peter sil“). Die 556 Formen über der Schwelle hat die Session deshalb als Liste durchgesehen und die auffälligen am Kontext geprüft. 75 davon brauchten eine Korrektur, 12 fielen erst beim Abgleich mit der Quelle und im Review dazu auf, darunter `spis` (21 Spieße als *spîse*), 15 erst beim Lesen am Kontext (nächster Absatz). In BS1 waren es 56 von 681, darunter wieder `pach` und `weisz`, dazu `muosz` als *müezen*, gemeint ist *muos*, und `keren` als *kêren*, gemeint ist an 28 von 29 Stellen *kerne*. In GR1 waren es 95 von 662, darunter wieder `pach`, dazu `muess` für die Speise (*muos*) und `offen` für den Backofen (*oven*).

**Die Liste allein reicht auch nicht.** In GR1 standen nach der Durchsicht noch `nemmen` als *nennen* und `vall` (fallen) als *val* im Text, gefunden hat sie erst das Review. Danach haben Sonnet-Agenten die Formen über der Schwelle und die mehrdeutigen Sammelformen mit mehr als 12 Belegen am Kontext gelesen, zusammen 618, ohne Funktionswörter und schon korrigierte Formen, je Form höchstens 14 Belege. Die Session hat die Meldungen am Text nachgeprüft, eine blieb dabei zunächst liegen (`prue` als Verb). Was ein Agent nicht meldet, fällt so nicht auf: `czw geleicher weiss` (*wîse*) stand weiter als *wîʒ* im Text, bis das Review es fand. Danach hat die Session bei 27 Formen mit Verwechslungsgefahr auch die Belege über die 14 hinaus gelesen, ohne weiteren Fund. Oft fällt ein Verb mit einem Substantiv zusammen (`wachs`, `windt`, `fleiss`, `salz`). Dieser Schritt gehört vor den ersten Commit eines Buchs. Für W1 (504 Formen) und BS1 (665) ist er nachgeholt, zu M11 siehe dort.

**Auch seltene Korpusformen können im Buch häufig sein.** `schwaiss` steht 22-mal in BS1, aber nur 10-mal im Korpus, und lag damit unter der Schwelle: An 7 Stellen ist es das Verb *sweizen* (anschwitzen), nicht der Schweiß. Die Session hat deshalb in W1, BS1 und GR1 die nicht korrigierten Formen mit höchstens 20 Korpusbelegen und mindestens drei Stellen im Buch als Liste durchgesehen (525) und die verwechselbaren an allen Stellen gelesen. In GR1 waren noch `wildt` (*wellen*, nicht *wilde*) und `wircz` („so wircz guett“, wird es) falsch. Das Nachholen in W1 und BS1, diese Durchsicht und zehn Stellen aus dem Review (W1 2, BS1 8) haben zusammen 77 Wörter in W1, 32 in BS1 und 10 in GR1 geändert. 44 davon sind `schon` in W1 (*schœne*, nicht *schône*).

| automatische Treffer | Formen | Wörter | korrigiert: Formen | korrigiert: Wörter |
|---|---:|---:|---:|---:|
| W1, höchstens 20 Korpusbelege, einzeln geprüft | 613 | 1 978 | 120 | 287 |
| W1, mehr als 20, als Liste und am Kontext durchgesehen | 556 | 9 001 | 78 | 227 |
| BS1, höchstens 20 Korpusbelege, einzeln geprüft | 690 | 2 095 | 114 | 278 |
| BS1, mehr als 20, als Liste und am Kontext durchgesehen | 681 | 13 073 | 57 | 298 |
| GR1, höchstens 20 Korpusbelege, einzeln geprüft | 825 | 2 587 | 186 | 433 |
| GR1, mehr als 20, als Liste und am Kontext durchgesehen | 662 | 11 724 | 98 | 384 |
| M11, höchstens 20 Korpusbelege, einzeln geprüft | 321 | 913 | 42 | 109 |
| M11, mehr als 20, als Liste durchgesehen, Auffälliges am Kontext | 399 | 3 492 | 22 | 76 |

### Abgleich mit der Quelle

CoReMA zeichnet Zutaten, Geräte und Speisen mit einer Q-ID aus (`annotationen.tsv`). `quellabgleich` hält unsere Lemmata dagegen und gibt nur aus, es schreibt nichts: je Q-ID die Lemmata der Auszeichnungen aus einem Wort, ab dem zweithäufigsten Lemma mit allen Belegen, dazu die Auszeichnungen aus zwei bis vier Wörtern nach Lemma. Wer lemmatisiert, hält zuerst jede Kopfzeile gegen das Label, auch die mit nur einem Lemma (`spit: spîse` stand so in W1), liest dann die Minderheiten am Text und trägt Fehler in die Korrekturdatei ein. Der Schritt findet, was die Prüfung je Form übersieht, weil eine Form in demselben Buch zwei Wörter sein kann (`magen` als Magen und Mohn). Nicht sehen kann er alles außerhalb dieser Auszeichnungen.

Die Auszeichnung ist ein Hinweis, keine Vorgabe: `aller` in „aller gestalt“ (BS1) ist dort ein Aal. Wo der Text es nicht klärt, steht die Stelle als unsicher im Prüfpaket.

| | Auszeichnungen aus einem Wort | davon mit Lemma | aus zwei bis vier Wörtern | daraufhin korrigierte Wörter |
|---|---:|---:|---:|---:|
| W1 | 2 770 | 2 706 | 301 | 58 (50 + 8) |
| BS1 | 3 332 | 3 270 | 350 | 17 (9 + 8) |
| GR1 | 3 189 | 3 156 | 344 | nicht gezählt |
| M11 | 1 145 | 1 144 | 112 | 2 |

In W1 waren es unter anderem `spis` (*spiez*, 21), `prat` (Brot, nicht *brâten*, 5), `alle` und `allen` (Aal, 5), `gepachen` und `pachen` (*gebackenes*, 6) und `hoenig sam` (Honigseim, 6), in BS1 `magen` (Mohn, 2), `hoener` (*huon*, nicht *hœner*, 2) und `hausen platter` (Hausenblase, 5). In M11 waren es `reigel` (als Birne ausgezeichnet, *regelbir* und nicht der Reiher), `bruot` (Brot, nicht *brüeje*). Bei GR1 lief er vor dem ersten Commit mit den übrigen Korrekturen zusammen, deshalb gibt es dort keine eigene Zahl. Die letzte Spalte zählt nur, was vor dem Schritt für die Wörter ohne Treffer (nächster Abschnitt) korrigiert wurde, „davon mit Lemma“ ist der Stand danach.

### Wörter ohne Treffer

Was im übrigen Korpus in dieser Schreibung nicht vorkommt, hat keinen Kandidaten (`czuker`, `trukchen`, `weachlisch`). `batches --stufe ohne` stellt je Form alle Belege zusammen, dazu höchstens acht Stichwörter mit grob ähnlicher Schreibung (gleichgesetzt sind etwa k, c und ch, b und p, d und t, o und u mit ihren Umlauten, u und i mit ihren Diphthongen), und legt das ganze Lexikon als `lexikon.tsv` daneben. Sonnet-Agenten entscheiden, `uebernehmen --stufe ohne` prüft Vollständigkeit und Lemma-IDs und schreibt `<SIGLE>.lemma-ohne.tsv`, `assign` setzt. Eine Zeile der Korrekturdatei geht vor. Erledigt ist der Schritt für alle vier Bücher, in M11 ohne Agenten (Abschnitt „M11“).

**Jede Antwort ist nachzulesen.** In W1 hat die Session (Claude Fable 5.2) alle 695 Formen am Text gelesen, neben der Parallelstelle in B4, wo es eine gibt. 69 Formen sind danach geändert. Von den 57, die als fehlend gemeldet waren, stehen 21 doch im Lexikon, etwa *blâmensier*, *klobelouch* und *schirbe*. Von den 62, die als unklar gemeldet waren, ließen sich 22 bestimmen, etwa `edechsen` (*egedehse*) und `chrews` (*krûs*). Gefunden hat sie eine zweite Suche mit anderer Schreibung, die Parallelstelle in B4 oder ein Blick, unter welchem Lemma die anderen Bücher das Wort führen. Sechs Formen haben umgekehrt ihr Lemma verloren (`twierel` ist ein Quirl, nicht *twehel*, das Handtuch). Zuletzt hat der Abgleich mit der Quelle noch `hundlen leberr` gezeigt, dort als Hühnerleber ausgezeichnet, nicht als Leber eines Hündchens.

In BS1 hat die Session ebenso alle 683 Formen gelesen. 40 davon sind danach geändert: 25 der 49 unklaren, 3 der 36 als fehlend gemeldeten und 2 sonst offene bekamen ein Lemma (`schaffczaglat` ist *schâchzabeleht*), 8 ein anderes, und 2 verloren es (`prentlein` ist ein Holzgefäß mit Reifen, kein Brettlein). Dass `gabraid` die *galreide* ist, hat erst das Review gefunden, an den Parallelstellen in W1. Der Abgleich mit der Quelle zeigte, dass `knofflach` an vier Stellen Knöpflein aus Fleisch meint und nicht Knoblauch.

In GR1 hat die Session alle 1 091 Formen gelesen. 112 davon sind danach geändert: 63 der 108 unklaren, 18 der 57 als fehlend gemeldeten und 2 sonst offene bekamen ein Lemma, 26 ein anderes, und 3 verloren es. Die Auszeichnung der Quelle zeigte etwa, dass `grewssen` Krebse sind. Eine Suche nach Parallelstellen über die Nachbarwörter fand zu `wuext` und `wugseln` in BS1 die „wuerst von dem hasen“. Zum lateinischen Rezept auf 086v führt das Lexikon mehr Wörter, als die Agenten gefunden hatten (`pipperum`, `mouendo`).

**Getrennt geschriebene Wörter** sind in allen vier Büchern nach derselben Regel behandelt. Ergibt ein Teil allein kein passendes Wort (`zer reib`, `gegenein ander`, `zwayer laey`) oder ist das Ganze ein festes Wort (`peter sil`, `stock visch`, `muscat plue`), tragen beide Teile das Lemma des Ganzen. Durchsichtige Fügungen (`mandel milich`, `rocken prott`, `schweins kopff`) und trennbare Verben (`ab geczogen`, `vmb geschlagen`) bleiben zwei Wörter, auch wenn das Lexikon das Ganze führt. In der Stufe `ohne` sieht ein Agent nur den Teil ohne Treffer. Nach dem Schritt sind deshalb die Stellen zu suchen, an denen nur einer der beiden Teile das Lemma des Ganzen trägt. In GR1 hat sie erst das Review gefunden.

**Einzelstellen (Hapaxe).** Die mehrdeutigen Formen mit nur einer Stelle waren in W1 (65), BS1 (59) und GR1 (50) zunächst zurückgestellt. Seit dem 17.12.2026 hat die Session (Claude Fable 5.2) alle 174 am Kontext gelesen, die schwierigen auch an den Parallelrezepten. 158 haben ein Lemma, 10 davon mit mittlerer Sicherheit. 16 bleiben ohne Lemma, weil die Stelle verderbt oder mehrdeutig ist oder das Wort im Lexikon fehlt. Die unsicheren und die offenen stehen in den Prüfpaketen.

### W1

**Abdeckung** (18 729 `<w>`, Ausgabe von `assign` und `apply`, 17.12.2026):

| | Wörter |
|---|---:|
| ein Kandidat oder Zahlzeichen, nach Prüfung und Korrektur | 10 839 |
| mehrdeutig, am Kontext entschieden | 6 646 |
| ohne Treffer, nachgetragen | 1 121 |
| **mit `@lemmaRef`** | **18 606 (99,3 %)** |
| mehrdeutig, abstain | 7 |
| ein Kandidat, nach der Prüfung ohne Lemma | 21 |
| ohne Treffer, als fehlend oder unklar entschieden | 95 |

**Wie sicher das ist.** Eine Messung wie bei M11 gibt es für W1 nicht, eine lemmatisierte Parallele fehlt. Die Entscheidungen je Form beruhen auf höchstens 12 gezeigten Belegen. Die Session (Claude Fable 5.2) hat alle 158 durchgesehen, dazu 37 Formen mit Verwechslungsgefahr an allen Belegen gelesen. Zusammen mit dem Review kamen dabei 10 Ausreißer heraus (`sein` als Pronomen, `salcz` als Imperativ, `im` als Präposition). In den übrigen Sammelformen können einzelne stehen geblieben sein. Für getrennt geschriebene Wörter gilt die Regel oben: `peter sil` und `stokch visch` tragen an beiden Teilen das Lemma des ganzen Worts, so wie das Korpus `hausen plater` behandelt, `mandel milch` bleibt zwei Wörter. Verderbte Stellen klärt zum Teil die Berliner Handschrift B4 (Ms. germ. qu. 1187, im CoReMA-Bestand ohne Lemmata), die viele der Rezepte auch hat: `hosen` ist dort der Hosennestel, `west` die Wurst.

**Prüfpaket:** `COR_W1.lemma-pruefpaket.tsv`, 223 Zeilen mit Belegen und leerer Spalte `antwort`: 103 Zeilen ohne Lemma (darunter Wörter, die dem Lexikon fehlen, etwa Schotten für Quark, Kaneel und *talentum* für das Pfund) und 120 unsichere Entscheidungen.

### BS1

**Abdeckung** (24 031 `<w>`, Ausgabe von `assign` und `apply`, 17.12.2026):

| | Wörter |
|---|---:|
| ein Kandidat oder Zahlzeichen, nach Prüfung und Korrektur | 14 849 |
| mehrdeutig, am Kontext entschieden | 7 927 |
| ohne Treffer, nachgetragen | 1 129 |
| **mit `@lemmaRef`** | **23 905 (99,5 %)** |
| mehrdeutig, abstain | 10 |
| ein Kandidat, nach der Prüfung ohne Lemma | 37 |
| ohne Treffer, als fehlend oder unklar entschieden | 79 |

**Wie sicher das ist.** Wie bei W1 fehlt eine lemmatisierte Parallele zum Messen. Von den 169 mehrdeutigen Sammelformen sind 20 Wort für Wort entschieden (875 Wörter, davon 582 `in`). Bei den übrigen 149 beruht die Entscheidung auf höchstens 12 gezeigten Belegen. 78 davon haben nicht mehr, und 26 weitere mit Verwechslungsgefahr hat die Session (Claude Fable 5.2) an allen Belegen gelesen. Die restlichen 45 Formen (5 162 Wörter, meist Funktionswörter wie `das`, `die`, `es`) sind nur an der Stichprobe entschieden und teilweise gezielt nach Wendungen durchsucht. Dort fielen 16 `ein` als Richtungsadverb auf („thue dar ein“), in den ganz gelesenen Formen 11 weitere Ausreißer (`salcz` als Imperativ 5, `hausen` 2, `prat`, `stat`, `sich` und `mag` je 1). Einzelne können stehen geblieben sein. Einige getrennt geschriebene Wörter (`zer glid`, `zer czaiss`, `hoenig samen`, `hausen plater`, `wein per`, `stock vischen`) tragen an beiden Teilen das Lemma des ganzen Worts. `mandel milich` und `mandel keren` bleiben dagegen zwei Wörter (*mandel* und *milch* oder *kerne*), wie `mandel milch` in W1, obwohl das Lexikon auch *mandelmilch* und *mandelkern* führt.

**Was der Abgleich nicht klärt** (alles im Prüfpaket): `schlechten kumpost` (064r_33) kann schlicht heißen oder aus Schlehen sein. `hirss` und `hirsz` (043v_55, 043v_61, 043v_66) heißen im Rezepttitel der Quelle „Millet“, in der Zutat „venison“, gemeint ist nach dem Rezept wohl Hirse. `als ain hirsz praten` beim Hohlbraten aus Fisch (098r_80) steht als Hirschbraten, kann aber auch auf dieses Hirse-Rezept verweisen.

**Prüfpaket:** `COR_BS1.lemma-pruefpaket.tsv`, 222 Zeilen: 102 ohne Lemma (darunter Wörter, die dem Lexikon fehlen, etwa Schotten für Quark und Bertram als Kraut) und 120 unsichere Entscheidungen.

### GR1

**Abdeckung** (24 300 `<w>`, Ausgabe von `assign` und `apply`, 17.12.2026):

| | Wörter |
|---|---:|
| ein Kandidat oder Zahlzeichen, nach Prüfung und Korrektur | 14 059 |
| mehrdeutig, am Kontext entschieden | 8 564 |
| ohne Treffer, nachgetragen | 1 530 |
| **mit `@lemmaRef`** | **24 153 (99,4 %)** |
| mehrdeutig, abstain | 13 |
| ein Kandidat, nach der Prüfung ohne Lemma | 27 |
| ohne Treffer, als fehlend oder unklar entschieden | 107 |

**Wie sicher das ist.** Auch hier fehlt eine lemmatisierte Parallele zum Messen. Von den 175 mehrdeutigen Sammelformen sind 20 Wort für Wort entschieden (969 Wörter, davon 618 `in`). Bei den übrigen 155 beruht die Entscheidung auf höchstens 12 gezeigten Belegen. 90 davon haben nicht mehr. In den anderen 65 Formen (6 674 Wörter, meist Funktionswörter wie `ein`, `das`, `es`) können einzelne Ausreißer stehen geblieben sein. Bei `ein` waren es 118 Richtungsadverbien („thue dar ein“, *în*), die die Stichprobe als Artikel entschieden hatte.

GR1 schreibt etliche Wörter in zwei Teilen: `er boll` (*erwellen*), `zer gieß`, `ge sew` (gesotten), `schaff czagel` (*schâchzabel*), `er faulcz` (*ervûlen*). Sie tragen an beiden Teilen das Lemma des ganzen Worts (Regel oben).

**Prüfpaket:** `COR_GR1.lemma-pruefpaket.tsv`, 450 Zeilen: 129 ohne Lemma (darunter Wörter, die dem Lexikon fehlen, etwa Schotten für Quark und die Rutte, ein Fisch) und 321 unsichere Entscheidungen.

Für W1, BS1 und GR1 bleiben `GSP` und `DES2` im Nachschlagewerk (GSP seit dem 21.12.2026 über `ZUSATZ`, weil es nicht mehr zum Korpus zählt), Küchenformen wie `ribe` oder `schele` haben damit ihr richtiges Lemma unter den Kandidaten. Die Fehler aus GSP wandern aber auf demselben Weg mit.

### M11

**Abdeckung** (8 048 `<w>`, Ausgabe von `assign` und `apply`, 17.12.2026):

| | Wörter |
|---|---:|
| ein Kandidat oder Zahlzeichen, nach Prüfung und Korrektur | 4 360 |
| mehrdeutig, am Kontext entschieden | 3 038 |
| ohne Treffer, nachgetragen | 640 |
| **mit `@lemmaRef`** | **8 038 (99,9 %)** |
| mehrdeutig, abstain | 2 |
| ein Kandidat, nach der Prüfung ohne Lemma | 6 |
| ohne Treffer, als fehlend oder unklar entschieden | 2 |

**Wie sicher das ist.** M11 ist höher abgedeckt als die anderen Bücher, weil GSP dieselbe Handschrift schon lemmatisiert. Damit sind die Lemmata von M11 von GSP nicht mehr unabhängig und taugen nicht mehr zum Messen. Die Session (Claude Fable 5.2) hat die 341 Formen ohne Treffer am Text neben GSP gelesen: 292 tragen das Lemma, das GSP an derselben Stelle hat. Die übrigen 49 haben eine eigene Begründung: Bei 18 gibt GSP an keiner Stelle ein Lemma, bei 25 nur an einem Teil der Stellen oder ein anderes, 6 folgen GSP trotz unsicherer Lesung oder getrennter Schreibung. Diese Zahlen beziehen sich auf GSP vor den Korrekturen vom 16.12.2026 (unten). Die 112 Hapaxe hat sie hier gleich mit entschieden. Die automatischen Formen mit mehr als 20 Korpusbelegen hat sie als Liste durchgesehen und die auffälligen am Kontext geprüft. Die 37 mehrdeutigen Sammelformen mit mehr als 12 Belegen (2 341 Wörter) hat sie an allen Belegen gelesen, mit je zwei Wörtern davor und danach. Dabei waren 7 `in` zu ändern: eines war das Pronomen und keine Präposition, sechs sind Dativ Plural (*sie*, nicht *er*). Das Review fand auch ein Wort, das im Lexikon doch steht (*hopfen*). `bastel` und `basteln` (4) stehen wie in GSP unter *wastël*, weil Lexer `bastël` auf *wastël* verweist und dort das Buch von guter Speise zitiert, ebenso das Findebuch. CoReMA zeichnet sie als Pastete und Pastetentopf aus, deshalb sind sie als unsicher im Prüfpaket. Was GSP an einer schwer lesbaren Stelle falsch deutet und hier niemandem auffiel, steht auch hier falsch.

**Prüfpaket:** `COR_M11.lemma-pruefpaket.tsv`, 47 Zeilen: 8 ohne Lemma (darunter *bieʒe* und das Adjektiv *lecker*, die dem Lexikon fehlen) und 39 unsichere Entscheidungen.

**Korrekturen in GSP (16.12.2026).** Der Vergleich mit dem fertigen M11 ergab 250 Stellen mit verschiedenem Lemma. 143 Wörter in `tei/GSP.tei.xml` sind danach korrigiert, jedes am Kontext gelesen: Die alte Zuordnung passt dort nicht (`stoz ez in eime moerser` war der Stoß, `mit wine` die Geliebte). Die Liste steht in `ingest/cor/GSP-korrekturen-2026-12-16.tsv`. Nicht geändert ist, was eine Entscheidung braucht: `vemme` und `alvemme` (*vimme*, *alvimme*, Lemmata nur für GSP, wohl *umbe*), `wirtz` (5) und `formen` (2) ohne sicheres Ziellemma, getrennt geschriebene Wörter (`zvo slahe`) und `bastel`.

Weil das Nachschlagewerk das Korpus liest, haben einige Formen in W1, BS1 und GR1 seitdem zwei Kandidaten statt einem (`kes`, `erwellet`, `fuelle`). Kein `@lemmaRef` hat sich dort dadurch geändert, nur die Aufteilung in den Tabellen. In BS1 stehen dafür 8 Verbstellen von `fuelle` neu in der Korrekturdatei, die Urteile zu `kes` (W1) und `erwellet` (BS1) sind aus `lemma-auto.tsv` entfernt. Die Messung von M11 gegen GSP oben ist vor den Korrekturen gemacht.

## Parallelrezepte (17.12.2026)

Viele Rezepte stehen in mehreren Büchern. Die Session hat die Rezepte der vier Bücher untereinander und mit den anderen Kochbüchern des Korpus über die Schreibung ausgerichtet, nicht über das Lemma, und alle Stellen gelesen, an denen zwei Fassungen desselben Rezepts verschiedene Lemmata tragen oder nur eine davon eines hat. 181 Wörter sind danach geändert: 120 hatten kein Lemma, 61 ein anderes (W1 78, BS1 52, GR1 51). Beispiele sind `kol reis` (*colris*), `seud es mare` (mürb) und `mach tu` für „magst du“ in W1.

**Eine Parallele belegt ein Lemma nur, wenn beide Stellen dasselbe Wort haben.** Schreibt ein Buch ein anderes, lesbares Wort (`pieren essach` statt Bieressig), bleibt dessen Lemma stehen, und die Parallelstelle steht daneben im Prüfpaket. Insgesamt stehen 38 Wörter so im Prüfpaket, auch solche ohne Lemma, und die Begründung nennt die andere Fassung. Die älteren Kochbücher sind keine Vorlage: Auch dort standen falsche Lemmata (nächster Abschnitt).

`machstu` steht unter *machtestu*, wie KZW es für die Weingrüße entschieden hat (#147), und unter *magstu*, wo ein Infinitiv dazu gehört (`machstu machen`).

### Die älteren Kochbücher

Dieselbe Ausrichtung zeigte auch, wo die älteren Texte falsch lemmatisiert sind. Die Session (Claude Fable 5.2) hat die Verdachtsfälle an allen Stellen dieser Texte gelesen und 769 Wörter in 16 Dateien korrigiert (BRIX 156, DES2 130, SUB1 85, HUB3 67, MBS2 58, HUB1 48 und zehn weitere). Die Form ist dort meist an ein häufigeres gleich geschriebenes Wort geraten: `als` (wie) an *al* (123), `stoz` (stoßen) an den Stoß (82), `hawt` (Haut) an *houwen*, `spis` (Bratspieß) an die Speise, `reisch` (Reis) an *rische*, `czwe` (zu) an die Zahl. Mit dem Lemma sind `@pos`, `@corresp` und, wenn das Lemma nur eine Bedeutung hat, `@ana` neu gesetzt. Die Liste steht in `ingest/cor/kochbuecher-korrekturen-2026-12-17.tsv`. `GSP` ist hier nicht angefasst.

11 Stellen sind unsicher und unverändert, sie stehen mit einer Frage in `ingest/cor/kochbuecher-offen-2026-12-17.tsv`. Vollständig durchgesehen sind die 16 Texte damit nicht: Gelesen ist nur, was im Vergleich mit einer Parallele auffiel, und jede gleiche Form unter demselben Lemma in diesen Texten.

Weil das Nachschlagewerk das Korpus liest, sind dadurch in den vier Büchern weitere Formen mehrdeutig geworden. Die meisten waren dort schon in der Korrekturdatei entschieden. Die 197 Stellen ohne ausdrückliche Entscheidung sind gelesen und nachgetragen, die überholten Urteile in `lemma-auto.tsv` sind entfernt. Ein Lemma hat sich dabei geändert: `gewuertz` in `COR_M11_165v_285` („wol abe gewuertz“) ist das Partizip von *würzen*. 351 Wörter der vier Bücher haben jetzt einen anderen oder erstmals einen Variantentyp.

### Nach den Korrekturen aus #824 (23.12.2026)

1 832 Wörter anderer Texte haben ein anderes Lemma bekommen. An den vier Büchern ändert das kein Lemma, aber die Tabellen: *weiss*, *tail* und *sew* sind neu mehrdeutig, weil je ein Beleg außerhalb für *wîse*, *teilen* und *sieden* steht. Alle 149 Stellen sind gelesen (Claude Opus 5.6) und in den Korrekturdateien als *wîʒ*, *teil* und *sie* bestätigt, zwei unsichere in W1 stehen einzeln mit `medium` und damit im Prüfpaket. Neun überholte Urteile in `lemma-auto.tsv` (BS1 3, GR1 6) sind entfernt, die Formen waren in der Korrekturdatei schon entschieden. *herren* ist jetzt eindeutig, deshalb entfallen vier Zeilen in `lemma-patch.tsv` (GR1 und M11 je 2) mit demselben Lemma.

## Umzug nach `tei/` (17.12.2026)

- **Werke:** `work_COR_BS1`, `work_COR_W1` und `work_COR_GR1` sind neu in `works.xml`, `COR_M11` hängt als weitere Sigle an `work_205` (Buch von guter Speise, dort auch `GSP` und `DES2`). Die Titel stehen in `WERKE` in `01`.
- **Mundart:** die Angaben aus `quellen.tsv` stehen im Header unter `<language>`, die Sprachstufe bleibt `gmh`.
- **Vermerk zur maschinellen Annotation** (chsteiner, 17.12.2026, KZW kann den Wortlaut ändern): bei der Quellenangabe (`note[@type="fidelity"]`) steht, was schon in der Quelle von Sprachmodellen stammt, in der `revisionDesc`, dass die Lemmata von Claude Sonnet 5.5 und Claude Fable 5.2 stammen und nicht von Menschen geprüft sind.
- **`@corresp`:** am 17.12.2026 gesetzt an 73 714 von 74 702 Wörtern mit Lemma (98,7 %: BS1 23 728, GR1 23 628, M11 7 936, W1 18 422). Dafür sind 2 443 neue Typen angelegt (`type_372982` bis `type_375424`, 5 227 Wörter, `11-corresp.py --neue-typen`), damit die Suche auch Schreibungen findet, die nur hier vorkommen (`czuker`). Das hat chsteiner am 17.12.2026 entschieden, obwohl die Lemmata nicht von Menschen geprüft sind. Ohne Typ bleiben 988 Wörter: 466 Paare aus Schreibung und Lemma (761 Wörter), die in einem Prüfpaket als unsicher stehen, und 168 Paare (227 Wörter), die nur als Teil eines getrennt geschriebenen Worts vorkommen (`er` in `er wallen`). Wird ein unsicheres Lemma bestätigt, legt der nächste Lauf mit `--neue-typen` den Typ an. Ein zweiter Lauf am 22.12.2026 hat 15 Typen für 15 Wörter angelegt (`type_375484` bis `type_375498`), deren Lemma in Phase 3 berichtigt wurde, am 23.12.2026 kam `type_375499` dazu (`vazze` in M11). Danach hatten 73 710 von 74 702 Wörtern einen Typ, 992 keinen: 471 unsichere Paare (765 Wörter) und dieselben 168 Paare aus getrennt geschriebenen Wörtern. Die Korrekturen aus #824 an anderen Texten (23.12.2026) haben 80 dieser Wörter einen Typ gebracht, weil es ihre Schreibung unter dem Lemma jetzt auch außerhalb der vier Bücher gibt. Seither sind es 73 790 mit und 912 ohne Typ.
- **Stufe 1 der Schemaprüfung (`tei_all`)** bestehen die vier Dateien nicht, weil der Text eines Elternrezepts nach dem Unterrezept weiterläuft. Die Segmentierung bleibt wie in der Quelle, deshalb stehen sie in der Baseline ([TEI-MODEL.md §10](../../../docs/TEI-MODEL.md)).
- **Leseansicht:** die editorischen Notizen der Quelle (37) bleiben im TEI und stehen nicht im Lesetext, wie bei den Weingrüßen.
- **Noch offen:** Wortart (`@pos`) und die Wörter, deren Bedeutung unsicher ist (nächster Abschnitt).

## Phase 3: Bedeutung (21.12.2026)

`12-sense.py` setzt `@ana`, wo `lexicon.xml` für das Lemma genau eine Bedeutung führt. Eine Entscheidung am Kontext steckt darin nicht: Ist das Lemma falsch, ist es auch die Bedeutung. Ein Lemma ohne Bedeutung kommt in den vier Büchern nicht vor.

| | Wörter mit Lemma | eine Bedeutung, gesetzt | mehrere, am Kontext gesetzt | mehrere, offen |
|---|---:|---:|---:|---:|
| BS1 | 23 905 | 16 691 | 7 085 | 129 |
| GR1 | 24 153 | 16 770 | 7 222 | 161 |
| M11 | 8 038 | 5 664 | 2 316 | 58 |
| W1 | 18 606 | 13 115 | 5 402 | 89 |
| zusammen | 74 702 | 52 240 | 22 025 | 437 |

Die offenen Wörter entscheidet `13-sense-kontext.py` am Kontext, M11 zuerst, dann W1, BS1 und GR1 (chsteiner, 21.12.2026, #139). `GSP` hilft dabei kaum: Von den 2 375 offenen Wörtern in M11 hatte nur an 239 die formgleiche Stelle in GSP dasselbe Lemma und eine Bedeutung.

**M11 am Kontext.** Claude Sonnet 5.5 hat als Subagent nach [`anleitungen/ANLEITUNG-sense.md`](anleitungen/ANLEITUNG-sense.md) alle 2 375 Wörter in 316 Lemmata entschieden, in neun Paketen: 1 574 `high`, 704 `medium`, 65 `low`, 32 ohne Entscheidung. Claude Opus 5.5 hat 150 zufällig gezogene Wörter vorher entschieden, ohne die Antworten zu kennen:

| Vergleich | Wörter von 150 |
|---|---:|
| gleiche Bedeutung | 134 |
| andere Bedeutung, die Opus vorher als ebenso vertretbar notiert hatte | 10 |
| Sonnet ohne Entscheidung | 5 |
| falsch | 1 |

Das eine falsche Wort hat ein falsches Lemma (`so du kleines maht`: *mügen*, nicht *machen*). Beide Urteile stammen von Sprachmodellen, ein Mensch hat die Bedeutungen nicht geprüft.

Danach hat Opus alle 97 Wörter mit `low` oder ohne Entscheidung gelesen und `COR_M11.sense-korrektur.tsv` angelegt (mit einem Fund des Reviews 99 Zeilen, dazu später vier Körperteile, siehe unten bei W1):

- *wellen* mit Infinitiv (54 Wörter) trägt jetzt `lemma_7473_sense_12160` (Wunsch, Wille, Entscheidung, Erlaubnis/Verbot). Sonnet hatte `sense_12163` gewählt (Wunsch, Wille, Funktionswörter). Von den 52 Stellen in den älteren Kochbüchern tragen 12 eine Bedeutung, alle 12 die erste, auch in denselben Wendungen (`der woelle machen ein`). Die Anleitung sagt das jetzt.
- Sechs Wörter hatten ein falsches Lemma: `sniten` (3, Brotscheibe), `maz` (Hohlmaß), `maht` und `an` (`hat an die klawen`: außer den Klauen, *âne*). Sie stehen auch in `COR_M11.lemma-korrektur.tsv`.
- 39 unsichere oder offene Wörter sind bestätigt oder geändert.

58 Wörter bleiben ohne `@ana`, 30 mit `low` und 28 ohne Entscheidung, denn was unsicher ist, kommt nicht ins TEI. Oft fehlt im Lexikon eine passende Bedeutung: Eier, einen Teig oder einen Topf zerschlagen (*zerslahen*, 11 Wörter), Knoblauchköpfe (*houbet*, 3). Bei `versirtez niht` (wohl *versalzen*), `hoet der des luftz niht` (wohl *haben*) und `den meiden guot` (*maget* oder *meidem*) ist das Lemma fraglich.

**W1 am Kontext.** Dasselbe Verfahren, 5 496 Wörter in 424 Lemmata, in zwanzig Paketen: 4 740 `high`, 603 `medium`, 89 `low`, 64 ohne Entscheidung. Neu ist der Hinweis `m11=N` in den Paketen, der zeigt, wie oft M11 eine Bedeutung verwendet. Bei *soln* und *nemen* entscheidet der Kontext wie in M11, der älteren Auszeichnung folgen die Bücher nur, wo sie einheitlich ist (chsteiner, 21.12.2026). Die Blindstichprobe von Claude Opus 5.5:

| Vergleich | Wörter von 150 |
|---|---:|
| gleiche Bedeutung | 140 |
| andere Bedeutung, die Opus vorher als ebenso vertretbar notiert hatte | 5 |
| Sonnet ohne Entscheidung | 3 |
| anders | 2 |

Die zwei anderen sind `besundrew salsen` (eigene Saucen, nicht räumlich getrennte, berichtigt) und `dikch durich slahen` (oft oder dickflüssig), das Sonnet selbst als `low` gemeldet hatte und das offen bleibt.

Opus hat danach alle 153 Wörter mit `low` oder ohne Entscheidung gelesen, dazu die häufigsten Bedeutungen je Lemma mit M11 verglichen. `COR_W1.sense-korrektur.tsv` hatte danach 137 Zeilen: elf falsche Lemmata (`hab es nicht auf` ist *heben*, `das da nichtz hercz beleibt` ist *herte*, `stukch` und `ebems` sind Verben), 102 bestätigte oder geänderte Bedeutungen und 24 zurückgenommene. 47 dieser Zeilen kamen in zwei Runden des Reviews dazu. Es fand unter den nicht nachgelesenen Wörtern Körperteile des falschen Tiers (Aalkopf als Säugetier), *nemen* ohne die Bedeutung des Herausnehmens und Bedeutungen aus Kampf und Medizin, die nur gewählt waren, weil das Lexikon keine passende hat. Seither gilt bei Lemmata mit mehreren Bedeutungen: Nennt das Lexikon ein Körperteil nur für andere Tiere, bleibt das Wort offen. Das nahm in W1 16 Wörter zurück (*zagel* 11, *rücke* 4, *munt* 1) und in M11 vier (*darm*, *ôr* und *zagel* von Hecht und Aal, *kel* vom Frosch). Hat das Lemma nur eine Bedeutung, setzt `12-sense.py` sie weiter, auch wenn sie das Tier nicht nennt. Das Review hat davon 13 Wörter gefunden: in W1 *leber* (3) und *kiuwe* (1) vom Hecht und *gekroese* von der Gans (3), in M11 *gekroese* (3) und *diech* (1) von der Gans, *verse* vom Stieglitz (1) und *lîp* vom Ferkel (1). Dort fehlt dem Lexikon die Bedeutung, falsch gewählt ist keine.

89 Wörter bleiben ohne `@ana`, 18 mit `low` und 71 ohne Entscheidung. 26 davon sind *an*, fast immer als Teil eines Verbs (`wenn du an wild richten`), dafür hat *an* im Lexikon keine Bedeutung. Auch sonst fehlt oft die passende: Knoblauchköpfe (*houbet*, 4), Topfdeckel (*decke*), Hechtflossen (*vedere*), Schwanz, Rücken und Maul von Fischen und Krebsschwänze (*zagel*, *rücke*, *munt*), Eier zerschlagen (*zerslahen*), Hecht zerhauen (*houwen*), Krebsaugen (*ouge*) und eine Teigwalze (`walczen`, dafür fehlt auch das Lemma). Fraglich ist das Lemma bei `schifflen` aus Lebkuchen (2), `lechk` (*lâge*), `czwo stueten prat` (*snit*) und `das der mag also gancz beleib` (*mügen* oder *mage*).

**BS1 am Kontext.** Dasselbe Verfahren, 7 215 Wörter in 504 Lemmata, in 27 Paketen: 5 795 `high`, 1 086 `medium`, 165 `low`, 169 ohne Entscheidung. Die Blindstichprobe von Claude Opus 5.5:

| Vergleich | Wörter von 150 |
|---|---:|
| gleiche Bedeutung | 135 |
| andere Bedeutung, die Opus vorher als ebenso vertretbar notiert hatte | 9 |
| Sonnet ohne Entscheidung | 5 |
| anders | 1 |

Das eine andere ist `Die nym In dem sumer abe` (Blumen abnehmen, nicht besitzen, berichtigt). Opus hat danach alle 334 Wörter mit `low` oder ohne Entscheidung gelesen, dazu die Verteilung der Bedeutungen mit M11 und W1 verglichen, zuletzt mit Claude Opus 5.6. `COR_BS1.sense-korrektur.tsv` hat 343 Zeilen: fünf falsche Lemmata (`genaigt` ist *neigen*, `saee In durch ain tuoch` ist *sîhen*, `manigerlaj weiss` ist *wîse*), 310 bestätigte oder geänderte Bedeutungen und 28 zurückgenommene, elf davon Körperteile von Fisch und Krebs nach der Regel aus W1. Nach dem Review, das gleichlautende Stellen in BS1, W1 und M11 verglichen hat, sind 87 Wörter anders entschieden, 78 davon in neuen Zeilen: *slahens* und *slahez* tragen beim Kochen jetzt dieselbe Bedeutung wie *slahen*, *stân* in „stehen lassen“ dieselbe wie in W1, und bei *slahen*, *vertrîben*, *brennen* und *blâtere* sind Bedeutungen aus Kampf und Krankheit ersetzt oder zurückgenommen. Bei Lemmata mit nur einer Bedeutung steht *leber* fünfmal beim Hecht, obwohl das Lexikon keine Fische nennt (077r_12, 077r_78, 077v_12, 077v_41, 077v_59).

129 Wörter bleiben ohne `@ana`, 26 mit `low` und 103 ohne Entscheidung. 23 davon sind *an*, meist als Teil eines Verbs. Oft fehlt die passende Bedeutung: Krankheiten vertreiben (*vertrîben*, 4), zu Asche verbrennen (*brennen*), Topfdeckel (*decke*, 4), die Haut auf dem Essig (*hût*), einen Hecht zerhauen (*houwen*), Speisen schroten (*schrôten*), eine Teigwalze (*walzen*), Schwanz und Rücken von Fischen (*swanz*, *zagel*, *rücke*). Fraglich ist das Lemma bei `sand trucken` (102r_92, wohl kein Sand), `kleub` (017v_115, kleben statt *klûben*), `Stupp In` (078r_25, nicht *verstopfen*) und `kroepff` (064v_9 und 064v_43, wohl das Kerngehäuse).

**GR1 am Kontext.** Dasselbe Verfahren, 7 387 Wörter in 475 Lemmata, in 26 Paketen: 6 042 `high`, 948 `medium`, 295 `low`, 102 ohne Entscheidung. Die Blindstichprobe von Claude Opus 5.5:

| Vergleich | Wörter von 150 |
|---|---:|
| gleiche Bedeutung | 142 |
| andere Bedeutung, die Opus vorher als ebenso vertretbar notiert hatte | 5 |
| Sonnet ohne Entscheidung | 2 |
| anders | 1 |

Das eine andere ist *tragen* in `laß es vestlich hin tragen` (031r_18). Claude Opus 5.6 hat danach alle 397 Wörter mit `low` oder ohne Entscheidung gelesen und die Verteilung der Bedeutungen mit den drei anderen Büchern verglichen, dazu noch vor dem Review die gleichlautenden Stellen und alle Bedeutungen aus Kampf, Krankheit und Recht. `COR_GR1.sense-korrektur.tsv` hat 327 Zeilen: zwölf falsche Lemmata (`ein tag vnd ein nach` ist *naht*, `an kainem artt` ist *ort*, `woll lesen von der haut` ist *lœsen*), 307 bestätigte oder geänderte Bedeutungen und acht zurückgenommene. Das Review fand danach unter anderem *tuonz* überall falsch und zwei Fassungen desselben Rezepts, von denen nur eine berichtigt war (045r und 094r), der Vergleich gleichlautender Stellen gehört also auch in das Buch selbst. Bei Lemmata mit nur einer Bedeutung gibt es einen Grenzfall, *lîp* von einem Tier (051v_130).

161 Wörter bleiben ohne `@ana`, 84 mit `low` und 77 ohne Entscheidung. 44 davon sind *an*, meist als Teil eines Verbs. Oft fehlt die passende Bedeutung: ein Boden aus Teig (*bodem*, 9), eine Lage Fleisch oder Kraut (*lâge*, 6), ein Kohlkopf (*houbet*), der Krebsschwanz (*zagel*, 2), ein Krug, der zerschlagen wird (*zerslahen*). Fraglich ist das Lemma bei `gering gebing` (012v_108 und 012v_109) und `schickt` (043r_92).

**Nachgetragen am 23.12.2026.** Vier Stellen der Merkliste in #139 sind mit Opus 5.6 berichtigt, beide Header führen das in einer eigenen `<change>`-Zeile: in W1 drei Bedeutungen, die jeweils von derselben Stelle in BS1 abwichen (`COR_W1_025v_128` *nemen*, `COR_W1_003r_178` *machen*, `COR_W1_007r_163` *wîʒ*), in M11 ein Lemma (`COR_M11_157v_295`, *vaʒʒen* statt *vaʒ*). Weil *vaʒ* nur eine Bedeutung hat, stand das Wort nicht in `COR_M11.sense.tsv`. Seine Zeile ist dort von Hand ergänzt. Unverändert sind `COR_M11_161v_290` (`bern`: Beeren oder Birnen, die Quelle zeichnet es nicht aus) und `COR_W1_027v_62` (`nym das kres`: das Gekröse nehmen oder herausnehmen).

## Entschieden und offen

Stand nach der Sitzung vom 16.12.2026 (chsteiner, Kommentar in #139). Wo kein Entscheid steht, ist der Punkt mechanisch gelöst, damit Stufe 0 durchläuft, und nicht inhaltlich beurteilt.

- **Welche Ebene.** Gewählt ist die Rezeptebene (normalisiert, annotiert). Die hyperdiplomatische Ebene (`data/published/glyph/<buch>.xml`, Abkürzungsauflösung, Zeilenumbrüche) ist nicht verwendet. Für Bs1, GR1 und W1 liegt zusätzlich `data/unpublished/normalized/` vor, für M11 nicht.
- **M11 ist dieselbe Handschrift wie GSP.** Das „Buoch von guoter spise“ steht nach der Ausgabe Hajek schon als `GSP` im Korpus (`work_205`, dort auch `DES2`, eine verwandte Überlieferung). M11 war im Pilot die Messlatte für die Lemmatisierung und ist seit dem 16.12.2026 fertig bearbeitet wie die anderen drei. **Entschieden (KZW, 16.12.2026):** `COR_M11` kommt nach `tei/` (umgesetzt am 17.12.2026), GSP bleibt vorerst daneben und wird in einem späteren Schritt als veraltet gekennzeichnet. Das ist seit dem 21.12.2026 geschehen: GSP zählt nicht mehr zum Korpus, die Datei bleibt über alte Links lesbar (`ERSETZT` in `scripts/corpus_files.py`). Für die Messung mussten `GSP` und `DES2` aus dem Nachschlagewerk: `variants.xml` ist aus dem Korpus abgeleitet und enthält ihre Formen mit den Lemmata, an denen gemessen wird.
- **Segmentierung: entschieden (16.12.2026).** Eine Quell-`<ab>` ist ein `<div>`, die Rezeptzählung der Edition und die verschachtelten Unterrezepte bleiben. GR1 bekommt keine synthetischen `<head>`. In GR1 steht der Titel im Satz (`Item wildw machen ein guet air von mandel`), deshalb gibt es dort fast keine `<head>` (9 gegen 289, 101 und 278 in den anderen). Die Titelspannen stehen als `art=title` in der Tabelle.
- **Wortgrenzen.** An drei Stellen setzt die Quelle eine Elementgrenze ohne Leerraum zwischen zwei Buchstaben. Zwei sind fehlende Leerzeichen und seit dem 16.12.2026 getrennt (`WORTTRENNUNG`): `konkavelite Zvo` (m11.1) und `caleus vnd` (m11.25), GSP schreibt beide als zwei Wörter. Passt ein Eintrag der Liste nicht mehr genau einmal auf die Quelle, bricht das Skript ab. Jede andere Stelle meldet es nur. Die dritte, `Iungen|huner` (w1.164, `huner` steht im `<ingredient>`), ist ein Wort mit Elementgrenze mittendrin und richtig als ein `<w>`. Acht `<pb>` stehen in der Quelle mitten im Wort (Bs1 1, GR1 7) und sind hinter das Wort gestellt, damit das Wort ganz bleibt.
- **Interpunktion.** `. , : ; ! ? " /` wird `<pc>`. Apostroph und Binnenzeichen (`1/2`, `vah'n`) bleiben im Wort. In GR1 und W1 gibt es kaum Interpunktion (111 und 24 `<pc>`).
- **Semantische Schicht.** Die Q-IDs von ingredient, tool und dish (`commodity`) können die Sense-Disambiguierung stützen (#139, 10.07.). Wie sie in `concepts.xml` und `@ana` ankommen, ist nicht entschieden. Daran hängt eine zweite Frage: [DATA-MODEL.md → Stage 0](../../../docs/DATA-MODEL.md#stage-0-schema-conversion-mechanical) verlangt, dass Elemente, die das Schema nicht kennt, im Text stehen bleiben und als offene Entscheidung gemeldet werden. Stufe 0 legt die semantische Auszeichnung stattdessen verlustfrei in `annotationen.tsv` neben den Text. **Entschieden (16.12.2026):** Für den Pilot bleibt das so, als Ausnahme von dieser Regel. Sie bleibt auch nach dem Umzug in `annotationen.tsv` (chsteiner, 17.12.2026). Die Anbindung an `concepts.xml` ist offen.
- **Schema.** `<note>` ohne `@xml:lang` (siehe oben). Das übrige Schema reicht für alle vier Bücher, es gibt keinen Verstoß, den ein Platzhalter verdeckt.
- **Header.** Gesetzt seit dem 16.12.2026: Gattung `genre_dd3d7dd7` (Kochbuch) mit der Oberkategorie `genre_1d40ec18` (Kochkunst), wie in GSP und MBS1, und Sprachstufe `gmh` wie im ganzen Korpus (die Unterscheidung nach Sprachstufen ist #118, die Angabe der Quelle steht in `ingest/cor/quellen.tsv`). Werk und Titel sind seit dem 17.12.2026 gesetzt (Abschnitt „Umzug“). Autor `person_anonym`, Datum `2026`. Nicht mehr offen ist die Lizenz: CC BY 4.0 (chsteiner, 09.11.2026), die Lizenz der Textdaten der Quelle, übernommen wie bei ARI (dort CC BY-SA 4.0). Bis dahin trugen die Header CC BY-NC-SA 4.0 nach dem Bestandsmuster.
- **Wortzahl.** Der Pilot hat 75 108 `<w>` und 1 428 `<pc>`. Die Zahl von 79 000 Wörtern (Messung 10.07. an der hyperdiplomatischen Ebene) ist eine andere Ebene mit anderer Zählweise.
- **Zeitebene der Quelle.** Entschieden, nicht mechanisch: Stufe 0 ist auf den Stand `04835312` von `corema` gehoben und nimmt alle Attribute mit, auch `resp` (chsteiner, 13.12.2026, #139). Dort tragen `<time>` die Attribute `type`, `subtype`, `ana`, `cert`, `resp`, `quantity`, `unit`, `atLeast` und `atMost`, `<title>` dazu `cert` und `resp`. Sie stehen wie alle anderen in der Spalte `attribute` von `annotationen.tsv`, `resp` nennt dort die annotierenden Agenten aus `corema`. Das Schema ist nicht berührt.
- **Gegenprobe fyndling.** Die Lemmavorschläge (#376) kommen erst nach der Lemmatisierung. Sie betreffen W1, BS1 (in der Lieferung als `mha`, Meister Hans: bei 18 der 31 Zeilen steht die Form auf dem genannten Blatt von BS1) und GR1 (`mon`, Zuordnung vom Absender bestätigt).
