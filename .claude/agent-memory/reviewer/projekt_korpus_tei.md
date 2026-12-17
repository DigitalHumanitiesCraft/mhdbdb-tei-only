---
name: projekt-korpus-tei
description: Strukturtatsachen des TEI-Korpus: Index-Leser, Token-Ebene, WZB, Parzival, HUG, Header
metadata:
  type: project
---
**Was `build-corpus-index.py` liest:** nur `w` und `l` plus Header `idno[@type=sigle]`, titleStmt title/author, `msIdentifier/@corresp`, keywords. Nicht: revisionDesc, availability, gap/caesura, particDesc, Header-biblStruct, `@pos`, `w/@ana`: dort ohne Rebuild und Bump prüfbar. Der Index enthält keine xml:ids.

**Token-Ebene:** `@lemmaRef` ist in tei/ einwertig. Attributreihenfolge an `w`: xml:id lemmaRef pos ana corresp reason. Multi-pos = Leerzeichen in @pos. pc `<`/`>` sind in GWTK, BRF, MR1, GAR Redezeichen. `pc@join` steuert den Leerraum im Reader.

**Parzival (#358):** `ingest/parzival-buecher/grenzen.csv` ist die Eingabe von `<milestone unit="book">`, ein falscher Wert wandert in den Korpus. `div type="chapter"` sind Dreißiger. DATA-MODEL.md nennt `milestone unit="chapter"`, das Schema erlaubt unter div nur `book`. Die Leseansicht hebt „Buch N" nur, wenn der milestone `firstElementChild` des div ist.

**WZB**
- Eigennamen fehlen im TEI. Kolumnentitel und Buchzahlen stehen als unannotierte `<w>` im Fluss und zerreißen Wörter. Breve teils zerlegt, teils vorkomponiert. `|` ist normale Interpunktion.
- Prosa mit `<l>` als Satzeinheit (ohne `@n`) und `<lb/>` für die Handschriftenzeile, gegen TEI-MODEL.md („`<l>` is reserved for verse"): Zählungen „in Verszeilen" per Sigle aufschlüsseln.
- Die xml:id `WZB_<blatt>_<zeile>_<n>` zählt ab 0 über `<w>` **und** `<pc>`, Suffix auch `13b`: „Wort n+1" aus der id ist bei Satzzeichen davor falsch.
- **Einzige CRLF-Datei in tei/, im Blob selbst** (gemischte Zeilenenden). Ein Handedit kann LF-Zeilen kippen, `git diff --stat` zeigt nur eine zu hohe Zeilenzahl. Gegenprobe: `(?<!\r)\n` vor und nach zählen, oder `difflib` auf `split(b"\n")` gegen den Basis-Blob mit `endswith(b"\r")`. „Byte-identisch" gilt nur modulo CR.
- **Neue `<change>`-Zeile im revisionDesc:** Einfügung byteweise gegen den Vor-Blob prüfen (gleicher Präfix, ein Stück, gleicher Rest, CRLF/LF-Paar), und `@when` gegen den Lauf: `stat -c %y` auf das Provenienz-Log (nur der echte Lauf schreibt es) und die Commit-Zeit. #768 (PR #777): Log 02.12.2026 00:00:03 CET, `when="2026-12-01"`, Commit sagt „Tag des Laufs“; lokal ist das ein Tag daneben.
- `grep -o ' ana="'` auf `tei/WZB.tei.xml` zählt eine `<category ana=…>` im Header mit: Zählungen von `w/@ana` per lxml auf `<w>` einschränken.
- Breve-Tokens auf `w`/`n` lemmatisieren (#526) bewegt Sätze in CONTRACTS §A (Breve-Absatz und Messabsatz, „already lemmatized forms") und ADR-017. Zählweg: Text enthält w/n + U+0306 (roh NFD, eine vorkomponierte Form gibt es nicht), mit/ohne `lemmaRef`, Formen **case-sensitiv** (so zählen ADR-017 und CONTRACTS, lowercase ergibt kleinere Zahlen).

**WZB-Tafelskripte (`scripts/ingest/wzb/`, #370/#526):** `REPO` = `parents[3]`, lesen `tei/WZB.tei.xml` und `data/authority-index.json.gz` hart. Probe auf einer Scratch-Kopie mit Basis-TEI per `git show origin/main:`, nicht idempotent. Alt gegen neu per lxml als `xml:id -> (text, lemmaRef, corresp, pos, ana)`. Sie schreiben kein `w/@ana` (entgegen dem Docstring). Regel V prüft nur `treffer > 0`: ein falsches, aber belegtes Lemma+pos läuft durch.

**Header**
- msIdentifier-Reihenfolge: sigle, handschriftencensus, GND, wikidata, [mwb-sigle], msName+. Im Header nackte IDs, in works.xml URLs. Kombinierende Diakritika sind verbreitet: vor Vergleichen NFC.
- Header-Angaben können im Body kopiert stehen (NEIM-Liedkonkordanz in `editorialDecl/normalization` und als `<note n="1">` je Lied, #453). Dort anzufassen ist ein Wortlaut-Change.
- **`<monogr>` ohne jing:** `define name="monogr"` in `schema/tei_all.rng` hat in der optionalen `choice` DREI Alternativen (author/editor zuerst, title/idno zuerst, `authority, idno`). Im title-zuerst-Zweig steht jedes `idno` vor dem ersten author/editor. Kindfolgen per lxml gegen eine Regex aus den drei Zweigen plus Schwanz halten.

**HUG (Hugo von Montfort, #138):** Vorlage Hofmeister 2005, PDF lokal bei Christian (Druckseite = PDF-Seite minus 40), nichts daraus ins Repo zitieren. `l/@n` zählt je `div type="song"` ab 1, deckt sich aber nicht überall mit der Randzählung des Drucks (Sprung am Repeticio-Refrain in Nr. 6, nicht in Nr. 7 und 9). Eine Angabe „im Druck ab V. N" an der Randzahl nachzählen, nicht von einem Lied aufs andere schließen. Strophengrenzen lassen sich am Reimschema aus dem TEI prüfen.

**Abschnitts-Markup aus Wort-IDs (#358, WUT/WRB/MR1/…):** Abschnitt = ID-Kern ohne letzte zwei Stellen, Vers = letzte zwei. Probe: Skript auf `git show <basis>:tei/X.tei.xml` in einer Temp-Kopie (`ROOT = parents[3]`), Ergebnis `cmp` gegen HEAD, dann (lg/@n, l/@n) auf Eindeutigkeit, weil `lib/verse-jump.js` damit den Modus wechselt (WUT null → `section`). Ein `<change>` im revisionDesc schreibt keine Regel vor, nur Präzedenz (e5f1f6ebc 5, bf44e1cb4 1, d2f1f3988 0): Für den Advisor, nicht A (Runde 1 WUT, 15.12.2026).

**Textedit an einem annotierten `<w>` (gelernt an APK, `ingest/apk/`, #262, 27.11.2026):** `@corresp` zeigt auf einen Variantentyp, also auf die alte Oberflächenform. Wer den Wortlaut ändert und „keine Annotation anfasst“, lässt ein falsches `@corresp` stehen. Check: `18-corresp.py --trocken` des Ingests (APK, BRE) bricht mit `HarterFehler … != None` ab. Achtung: BRE-18 schrieb `phase3/corresp-mehrdeutig.tsv` bis `ea7b82ec6` auch trocken (auf main seit `11e900f40` nicht mehr, APK-18 seit `23fd035e7` nicht mehr), ältere Stände also nur in einer `git archive`-Kopie fahren (braucht dazu `scripts/mhg_normalizer.py`). `21-abdeckung.py` sieht das nicht. Die Schwester-Prüfungen 13 bis 16 `--trocken` sind formunabhängig und bleiben grün. Python `normalize_mhg` lässt U+0364/U+0366 stehen, JS `text-normalizer.js` streift U+0300–036F an einer Stelle ab: Paritätsfrage vor einer Übernahme nach tei/. Der Ingest-Vergleich `apk_annot.norm` faltet aber vorher (`falte`): `vuͤre` → `vuere` wie `vüre` (gemessen Runde 2, 27.11.2026). **Nach einem Handedit an Lemma/Wortart/Sense** die ganze Kette 13, 14, 15 pos, 16, 15 sense, 18, 20 in einem Clone fahren und `git diff --stat --ignore-cr-at-eol` lesen: alle Exit 0 und TEI unverändert heißt nicht fertig, `phase2/pos-pending.tsv`, `phase3/sense-pending.tsv` und `pruefung/bedeutung.tsv` („für alle N Belege“) driften still.

**Daten „vom Basisstand neu angewendet“ (#139, Runde 2, 17.12.2026):** dann rücken neue Variantentypen um, und das Delta zeigt hunderte `@corresp`-Zeilen in unberührten Texten. Prüfen: `git grep` auf origin/main findet keinen Typ ab der ersten neuen Nummer (mit einem Control, der dort steht), und je `w` alt gegen neu ist die Abbildung alter→neuer Typ eine Funktion; nicht injektiv nur dort, wo ein korrigiertes Wort in einen schon bestehenden Typ wandert. Dazu Lemma/pos/ana-Änderungen = genau die neuen Korrekturzeilen.

**Trierer Findebuch-Dump (#259, außerhalb des Repos):** Ort, Lizenz und Bytezahl in `sources/INVENTAR-ARCHIV.md`, lokal `~/.cache/mhdbdb/woerterbuchnetz2015/FindeB/P5`. **Keine Wortform aus dem Dump in Berichte**, nur Zählungen und maskierter Text. `itertext()` hängt `<gram>`-Kürzel an Sublemmata, `<hi>`-Kinder erzeugen Scheinleerzeichen.
