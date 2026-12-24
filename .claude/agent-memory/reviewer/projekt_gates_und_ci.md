---
name: projekt-gates-und-ci
description: Was die Gates und CI-Workflows prüfen und was nicht
metadata:
  type: project
---
**`doc-count-audit.py --check`**
- Läuft in data-integrity.yml früh (nach `check-index-versions.py`), in no-cdn-check.yml als letzter Schritt. Prüft je Datei nur die Schlüssel aus `DOC_TARGETS`, `count_xml_elements` erlaubt nur `//tei:<tag>[@xml:id|@corresp]`. Ein Anker bindet nur seine Zeile, Katalogzahlen in Prosa sind ungegatet (#451).
- Bei geänderter Zahl: Gate laufen UND `grep -rn` über die alte Zahl (auch `hilfe-*.html`). Lemma-Löschung berührt `lexicon_entries` und `variants_*`, ein neuer `type_N` oder ein neues Lemma hebt `variants_forms`. Basis ohne Worktree: `git archive origin/main -- . ':!data' ':!api' ':!sources' | tar -x -C <scratch>`, dort `--check`.
- **Wer den gegateten Nenner nachzieht, lässt den ungegateten Zähler daneben stehen** (#216): Zeilen des Nachzugs nach einer zweiten Zahl absuchen. Das Gate meldet auch datierte Sätze, nur Vor-Marker wie „time of the audit" und nachgestelltes „not today's" schirmen ab.
- **Grün auch bei einer Zahl, die zu WEIT daneben liegt:** gemeldet wird nur innerhalb von max(2, 2 %) um den Sollwert (`variants_*` 50 %). Nach einem Ingest die Bestandstabellen selbst gegen die Zählung halten.
- Neue Person in `contributors.xml`: gegatet ist die Zahl in `schema/README.md`, ungegatet `CITATION.cff` (identifiers-description) und die Personenliste in `.zenodo.json` (Regel #91).
- Cwd-relativ sind `enhance_works_with_zotero.py`, `find-mentions.py`, die archivierten apply-Skripte: im Worktree mit `env -C <wt>` starten, sonst messen sie still den Main Worktree. Ein Skript, das aus fremdem cwd null Dateien findet, meldet grün: `grep -c __file__` je Skript.

**data-integrity.yml und Lifecycle**
- Zwei Nummernschemata (Workflow-Kopf gegen DEVELOPMENT.md): bei einer Step-Nummer erst das Schema klären. Der `pull_request`-Lauf nimmt die Workflow-Datei des Merge-Refs.
- Freshness-Reihenfolge im zweiten Job: variants (+lexicon), API, Begriffshilfe, lemma-pos, Rebuild-and-Compare, keiner mit `if:`. „X fängt der Rebuild-and-Compare" stimmt nur, wenn kein früherer Schritt rot wird.
- Der Lifecycle hat zwei nummerierte Tabellen (DATA-MODEL `tei/` 1..12 mit 5b, `authority-files/` 1..7), „Schritt 5" ist zweimal belegt. Befehlsfolgen stehen auch in `docs/DEVELOPMENT.md` → Build Commands und in `npm run build:data`: ein „nur im Lifecycle" gegen alle halten.

**Einzelgates**
- `check-index-versions.py` gatet fünf Dateien, nur vier tragen die Korpusversion.
- `check-no-em-dash.py --diff-base origin/main` meldet auf einem älteren Branch Zeilen, die main geändert hat. `REPO` hängt am Skriptpfad: auf einem Sparse-Worktree ohne `scripts/` per `importlib` laden, `mod.REPO = Path(<worktree>)`, `mod.main()`.
- `check-authority-cross-refs.py` überspringt `#type_N`, scannt nur tei/, `--check` schreibt das gitignorierte `scripts/audit/authority-cross-refs-audit.json` (wegräumen), die Ratsche feuert nur bei Anstieg.
- `check-author-refs.py` vergleicht keine Alternativformen. `check-header-genres.py` ist blind für Köpfe ohne Hauptgattung, gelöschte Elternkategorien, doppelte ids.
- `check-variants-flips.py --base <rev>`: rot bei jeder umgeklappten Form, außer `scripts/audit/variants-flips-ack.json` (force-added) nennt genau (from-Version, to-Version, Anzahl).
- `build-authority-index.py` bricht ohne passenden `data/corpus-index.json.gz` ab: Korpus vor Authority.
- **„Index byte-frisch?"**: Clone (`--no-hardlinks --no-checkout`) ins Scratchpad, `checkout <id>`, dann `build-authority-index.py`, `build-api.py`, `build-begriffshilfe.py`. Leeres `git status` = frisch (alle drei deterministisch, gzip mtime=0). Kein Build liest `revisionDesc`: ein `<change>` braucht keinen Rebuild.
- **`check-measured-counts.py` Teil D:** rot bei jedem `<w>` in `<note type="transcription|editorial">` unter `<body>`, auch ohne `@lemmaRef` oder leer. Positionen zählen Python (`extract_word_data`), Reader (`case 'w'`) und KWIC (`positions`) nur für `<w lemmaRef>` mit Text. `SKIPPED_NOTE_TYPES` gegen `tei-text-reader.js` `case 'note'` hält `check_skipped_types()` (Regex auf genau die Einzeilenform) plus CLAIMS-Anker. Lücken (gemessen 30.11.2026): eine zweite Skip-Zeile (`return "";`, `{ return ''; }`) und eine auskommentierte Zeile bleiben grün, weil `normalize(…, is_js)` `//` am Zeilenanfang streift. Schnelle Probe: `exact_pattern(render(tmpl, {}))` auf `normalize(mutiert, True)` plus `READER_SKIP.findall(mutiert)`, sonst `measure_skipped_notes([datei])` per importlib auf synthetischen Dateien (ganzer Korpus etwa 60 s). Ein Kommentarfix nach Lückenbefund gegen jede gemessene Lücke einzeln halten.
- **„Kein Rebuild nötig" heißt nicht „keine abgeleitete Zahl"** (#358): ein Strukturumbau in `tei/` (neues `div[@type]`, Neuzählung bei `l n="1"`, `<head>` in typisiertem div) verschiebt CLAIMS von `check-measured-counts.py` in Reader-Kommentar, FEATURES, korpus.css und TEI-MODEL: das Gate selbst fahren (rund 10 bis 15 s mit `--jobs 8`). Herleitungs-CLAIMS (`a + b = …`) brauchen nach Zahlentausch das Template mit. `carries` (Nummer aus `@n` im `<head>`) schützt nur den Reader-Kommentar, nicht Parallelsätze ohne CLAIM, und sieht nur `<head>` (MR1 trägt die Nummer meist als erstes `<w>`). Probe: je div erstes `.//w` gegen `@n`, Herleitung per `analyse(Path)` aus `count-verse-numbering-resets.py`.
- Kein Gate (Tailwind: `querschnitt_tests.md`): sense/@ana, Header-Spiegel gegen works.xml außer msIdentifier, listBibl und Gattungen.

**validate-corpus.py:** `--corpus-only`, `--authority-only` und `--sample` überspringen den NEW/GONE-Abgleich gegen `KNOWN_TEI_ALL_BASELINE` (`is_full_run`): nur der volle Lauf belegt die Menge. NEW ist rot, GONE ein Hinweis. Eine Datei mit erstem `@reason` an `<w>` braucht den Baseline-Eintrag. Die Baselinezahl steht auch in `schema/README.md`, `hilfe-daten-beitragen.html`, `hilfe-schema.html`, DEVELOPMENT.md und TEI-MODEL.md §10: `git grep -n -E "\b<alt>\b" -- '*.md' '*.html' schema/`, dazu die Gegenzahl der validen Dateien (Gesamt minus Baseline), die in §10 zweimal steht („Validation result" und „Stage 1 … Baseline: N/692 green"). **„Alle Baseline-Abweichungen haben einen GAP-Kommentar" je Datei proben**, kein Gate tut es: `RelaxNG(tei_all).error_log` lesen und Elternelement gegen den GAP-Text halten, nicht gegen das Etikett der Tabelle in §10. Am 23.12.2026 ohne GAP: TKR (`head` nach `l`), VOR (leeres `listPerson`). FDS (`w` direkt in `lg`) ist seit Corpus 4.5.7 in den Daten geheilt. **Das error_log nennt je Element nur die erste Abweichung, eine zweite liegt verdeckt:** erst heilen, was der GAP deckt (Inline-Kinder in `<ab>`), dann neu validieren. So kamen PKP (1) und PUC (13) mit `head` nach Inhalt im selben `div` heraus, die Runde 1 als gedeckt gezählt hatte. Der Status von VOR steht in `check-author-refs.py` (`LEERE_LISTPERSON`).

**extract-variants.py:** „Typ mit >1 Lemma" endet mit return 0, kein Gate. Ohne `--apply` (auch bei `--help`) schreibt es `authority-files/variants.regen.xml`, gitignoriert, also in `git status` unsichtbar: trotzdem löschen. Im geprüften Worktree nur `--check` (schreibt nichts, prüft nur K ohne L), Zähler im Archiv oder Clone. `--apply` bereinigt auch sense/@ana, der Textanker-Abbruch kommt erst NACH dem variants-Write. Die Zähler des Dry Runs sehen nur `<w>` mit `@lemmaRef` UND `@corresp`: alle 0 entscheidet nur Schritt 5 der Routing-Tabelle (DATA-MODEL.md).

**build-issue-matrix.py**
- Proben in-process per importlib mit gesetztem `GH_REPO`.
- **Der Julia-Vorrang-Skip ist der einzige Pfad, der ein Issue unsichtbar macht**, kein Gate zählt, ob jedes wait:*-Issue landet. Bei Änderung an einem `continue` vor den Listen proben: offene KZW-Frage, `@wachauer Abnahme:`, dritte Person (`wait != 'wait:julia'` trifft Linda), zwei Abnahme-Zeilen in einem Kommentar.
- Label-Vokabular lebt auch im Handteil des #44-Body, in `gh label list` und im Auto-Memory `project_label_schema.md`, im Repo nur in `AUTO_STUFEN` und CLAUDE.md (andere Treffer sind datiert).
- `issue-matrix.yml` triggert nur auf schedule/workflow_dispatch, `ci-lokal.py` (nur pull_request/push) fährt es nie (#736).
- Vergleich gegen `.github/issue-labels.json`: `schema_abweichungen` meldet nur Zusatzschlüssel, `name` fehlt/doppelt und `version: true` (Entscheidung 25.11.2026), nicht `version: 1.0`, doppelte JSON-Schlüssel, `name: ""` oder den Zeichensatz. Doppelte Schlüssel nur als Rohtext proben, `json.dumps` erzeugt sie nicht.
- Rot heißt nicht „Ball liegt": `gh run view <id> --log-failed | grep "##\[error\]"`. Die Startzeit weicht stundenweit vom Cron ab: über `createdAt` messen.

**Review-Bot**
- Log ohne `show_full_output: true` nur `init` plus Result. Rote Läufe: `gh run view <id> --log | grep -o '"is_error": [^,]*'`. Eine Zeitreihe nicht mit `--limit N` ziehen und dann „die N Läufe seit Datum" schreiben.
- `duration_ms` rund 2000 im Result ist die Claude-Ausführung, der Run dauert Minuten (`gh run view <id> --json createdAt,updatedAt`, Schritte per `gh api …/runs/<id>/jobs`): „run endet nach 2 s“ ist falsch.
- Große PRs über Squash-Diffs zählen, nicht über `changedFiles` (gab 0 bei #368 und #599): `git log origin/main --first-parent --since=… --format=%h` plus `git diff --name-only s~1 s | wc -l`.
- Kommentarkopf: `**Claude finished …**` bei Erfolg, `**Claude encountered an error after …**` bei rotem Lauf, auch mit vollständigem Review (#382). Kopf und `conclusion` sind dieselbe Information, eine Regel „rote conclusion zählt nicht, Kopf muss finished sein“ ist leer. Vor dem Start gescheiterte und gecancelte Läufe hinterlassen keinen Kommentar, „Kommentar ohne Befund“ lässt einen abgebrochenen Review durch. Run zum Kommentar: Link „View job“, `gh api …/actions/runs/<id> --jq .head_sha`.
- Übersprungene Jobs auf PRs: nur die `melden`-Jobs (data-integrity, link-check, nur `main`) und `claude-review` auf Drafts.

**check-runtime-budget.py (#564)**
- Neuer Workflow-Schritt ohne Eintrag in `runtime-budget.json` hat die Grenze `floor_s`, sonst gilt max(Budget × Faktor, floor_s).
- Nachkalibrierung: Grundmenge gegen `docs/DEVELOPMENT.md` „Where the numbers come from" (p90 der erfolgreichen Läufe). Läufe ohne `status=`-Filter holen, `run.conclusion` und `job.conclusion` mitdrucken.
- `erinnere()` gruppiert über `faellige_kalibrierung` nach `provisional_since`, der Substring "vorlaeufig" in `basis` lässt nur `lade_budget` einen Eintrag ohne das Feld ablehnen.
- `gh api .../actions/runs/<id>/jobs` liefert nur den letzten Attempt, `jobs?filter=all` alle: zwei Dauern können zwei Attempts eines Laufs sein.

**Workflow-Semantik, lokal probbar**
- Default-Shell ohne `shell:` ist `bash -e` ohne pipefail: `skript | tail` verschluckt jeden Exit. Probe `bash -e -c "... | tail -n 1"; echo $?`.
- `X=$(cmd)` bricht unter `bash -e` ab, wenn cmd scheitert, auch im Rumpf eines `if` (nur die Bedingung ist ausgenommen, Probe `bash -e -c 'if true; then x=$(false); echo weiter; fi'; echo $?` → 1). Ein Gate-Job davor lässt `needs`-Jobs ohne `always()` überspringen.
- Zustandsmelder: welcher spätere Lauf hebt dieses Rot auf, und ist das Grün wahr (tragfähig ist der letzte *abgeschlossene* Lauf mit gleicher SHA und success)?
- `workflow_dispatch` läuft praktisch nur auf Branches: ein Meldeweg „auf main" braucht die `github.ref`-Bedingung, `runs?branch=main` schließt Branch-Dispatches aus. `pull_request` prüft den Merge-Commit, `workflow_dispatch` den Branch-Kopf.
- Laufzahlen gegen `runs?branch=main&event=push&created=>=<datum>` mit `.total_count` halten, nicht gegen eine Liste des Callers. Checkout-Sekunden bis zum jüngsten Lauf ziehen.
- Liest ein Seitengenerator eine neue Eingabedatei, die `paths:` von `no-cdn-check.yml` dagegen halten: data-integrity.yml fährt keine Seiten-`--check`. Bei jeder neuen Spec oder jedem Audit-Skript `python scripts/audit/check-doc-inventories.py` (rot ohne Zeile in `docs/DEVELOPMENT.md`), `npm test` deckt das nicht.
- Sparse-Checkout von `no-cdn-check.yml`: bei jeder Musteränderung `docs/DEVELOPMENT.md` „CI: Slim checkout" mitlesen, er zählt die Ausschlüsse. Mutationen billig: einmal `git clone --no-checkout` ins Scratchpad, je Mutation `.git/info/sparse-checkout` neu schreiben und `read-tree -mu HEAD`. Liest ein Jobskript `ingest/`, vorher die Skripte des Jobs greppen.
- Die Ausschlussliste fängt nur `tei/`, `data/` und `ingest/`-Daten: ein großer Datenordner anderswo landet still im Checkout. Bei Zuwachs die Summe des Sparse-Sets vorher/nachher aus `git ls-tree -r -l -z <rev>` mit der Regex des Kontrollschritts rechnen.
- Git-Cache der vollen Checkouts (#852): Fallen (Ref nötig, Timeout endet grün, eigenes Budget) in `docs/DEVELOPMENT.md` „CI: Git cache". Die Diff-Base bleibt mit restauriertem shallow `.git` und `--depth=2` richtig (nachgestellt über `file:///`). Kein `remote: Total` im CI-Log, die Fetch-Zeit zeigt es.

**Playwright in der CI:** nur `nightly-tests.yml` fährt `npm test` (Gegenprobe `rg -l "playwright|npm test|run-tests" .github/workflows`), Trigger `schedule` und `workflow_dispatch`. Ein PR-Push prüft keinen Spec, ein CI-only-Fehler ist vor dem Merge nur per Dispatch auf dem Branch belegbar.

**Runner-Image:** `ubuntu-latest` wechselte Mitte November 2026 von 24.04 auf 26.04 (`gh run view <id> --log | grep "Image: "`), `scripts/audit/search-budget.json` ist auf 24.04 gemessen. Ein „seit“ aus dem ersten Lauf mit neuem Image nehmen, nicht dem ersten roten.

**Link-Check-Allowlist (#653):** „URL-Eintrag geht vor" heißt nur Vorrang bei passendem Status, ein anderer Status fällt auf den Domain-Eintrag durch. Proben mit `allowlist_treffer(url, s, lade_allowlist_datei())` je Status, nach einem Fix die Formel über die ganze Allowlist greppen, auch im `_comment`. Laufbelege: `gh run view <id> --log-failed | grep -E "TOT |von [0-9]+ tot|ohne Treffer"` („ohne Treffer" = geheilte Einträge, ein grüner Lauf meldet sie nicht). Ein grüner PR-Lauf ist ohne Netz.

**`scripts/audit/ci-lokal.py` (#726)**
- `lokal` sind auch Schreiber: `extract-variants.py --apply`, `build-api.py`, `build-begriffshilfe.py`, `rnc2rng`. Geprüft wird nur der Commit, auf dem HEAD beim Start steht, Uncommittetes nur gemeldet. Proben über `git archive` der Skripte plus `--repo <wt> --workflows <kopie> --trocken`.
- `Schritt.hash` deckt run, Schritt-if, Job-if, env, job_env, wf_env, shell, wd, continue_on_error und beide defaults, `uses`-Schritte haben keinen Eintrag. Probe in-process: `workflow_texte(wt, rev=<sha>)`, `lade_workflows`, `s.hash` gegen `KLASSEN` (Tupel, `[2]` Schlüssel, `[3]` Hash), Tabelle gegen die Workflows zählen.
- **Jeder Diff, der `run:`, `env` oder `if` in `.github/workflows/` ändert, braucht den neuen Hash in `KLASSEN`**, sonst endet `ci-lokal.py` für jeden Diff mit Exit 2 (`plane()` klassifiziert alle Workflows). Das gilt auch für einen eigenen Fix-Vorschlag. Probe gegen Basis, Vorrunde und Ziel.
- **Gleichzeitige Jobs:** Abbruchproben als Unterklasse von `Basis` aus `test_ci_lokal.py` im Scratchpad (Testmodul per importlib, `jobs = Gleichzeitig.jobs`), Schritte mit `$(…)`, Pipe, `if !` und Subshell, danach PID-Status und `ci-lokal-wt-*` im Temp vorher/nachher. Echtes Ctrl-C (Rezept in `querschnitt_messen.md`, Abbruch eines Runners) trifft auch die git-Kindprozesse, `_thread.interrupt_main` nicht.
- Bei Rot zeigt das Skript nur die letzten 30 Zeilen: ein Pool-Schritt mit kaputter TEI-Datei endet auf `cannot pickle '_ListErrorLog'` ohne Dateinamen, wenn er `XMLSyntaxError` nicht selbst abfängt (`check-measured-counts.py` tut es). Probe: TEI-Datei im Scratchpad-Clone kürzen, `--jobs 8` und `--jobs 1`.
- „Liest das ganze Korpus" trennt `lokal` nicht von `lokal-lang`: auch vier `lokal`-Schritte lesen jede Datei (`extract-variants.py`, `check-authority-cross-refs.py`, `build-lemma-pos.py`, `build-begriffshilfe.py`).

**naming-index-update.yml (#59):** nur schedule/dispatch, `ci-lokal.py` sieht es nicht. Der Build ruft ohne `--ref`, `source.ref` ist in jedem committeten Index `master` (Freshness-Step baut mit `--ref <Pin>` und normalisiert ref weg). Gelesen werden nur `CITATION.cff`, `data/instance_types.json`, `data/lemma_normalization.json`, `data/<Buch>/categorization_<Buch>.json` (`grep -n "fetch(" 01-fetch-and-build-index.py`). Eine Bedingung, die den PR-Schritt auslässt, auch auf einen offenen PR von `chore/naming-index-update` prüfen.

**Datengetriebene Specs verlieren ihren Fall still:** `hilfe-unterseiten.spec.js` (Reihenfolge im selben Quartal, #537) unterscheidet nur, solange zwei freigegebene Einträge ein Quartal teilen, sonst prüft die Regel nur `build-demnaechst.py --selftest` (in `no-cdn-check.yml`). Bei jeder Änderung an `demnaechst-zeitplan.json` die Gruppengrößen je Quartal zählen.

**Ein Skript, das neu in einen Workflow kommt, auf `^::` im Output prüfen:** GitHub liest `::warning::`/`::error::` aus jedem stdout als Annotation, auch aus Fixture-Daten eines `--selftest` (`build-demnaechst.py` ruft den Selbsttest deshalb mit `melden=False`).

**main-Schutz** ist nur ein Ruleset (`deletion`, `non_fast_forward`): `branches/main .protected=true` heißt nicht PR-Pflicht.
