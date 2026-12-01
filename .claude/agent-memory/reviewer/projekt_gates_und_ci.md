---
name: projekt-gates-und-ci
description: Was die Gates und CI-Workflows prüfen und was nicht
metadata:
  type: project
---
**`doc-count-audit.py --check`**
- Läuft in data-integrity.yml früh (nach `check-index-versions.py`), in no-cdn-check.yml als letzter Schritt. Prüft je Datei nur die Schlüssel aus `DOC_TARGETS`, `count_xml_elements` erlaubt nur `//tei:<tag>[@xml:id|@corresp]`. Ein Anker bindet nur seine Zeile, Katalogzahlen in Prosa sind ungegatet (#451).
- Bei geänderter Zahl: Gate laufen UND `grep -rn` über die alte Zahl (auch `hilfe-*.html`). Eine Lemma-Löschung berührt `lexicon_entries` und `variants_*`, ein neuer `type_N` hebt `variants_forms`, ein neues Lemma ebenso. Basis ohne Worktree: `git archive origin/main -- . ':!data' ':!api' ':!sources' | tar -x -C <scratch>`, dort `--check`.
- **Wer den gegateten Nenner nachzieht, lässt den ungegateten Zähler daneben stehen** (#216: Homographenzahl in `hilfe-playground.html`). Zeilen des Nachzugs nach einer zweiten Zahl absuchen und sie nach ihrer Zählregel nachfahren. Das Gate meldet auch datierte Sätze, nur Vor-Marker wie „time of the audit" und nachgestelltes „not today's" schirmen ab.
- Cwd-relativ sind `enhance_works_with_zotero.py`, `find-mentions.py`, die archivierten apply-Skripte: im Worktree mit `env -C <wt>` starten, sonst messen sie still den Main Worktree. Ein Skript, das aus fremdem cwd null Dateien findet, meldet grün: `grep -c __file__` je Skript.

**data-integrity.yml und Lifecycle**
- Zwei Nummernschemata (Workflow-Kopf gegen DEVELOPMENT.md): bei einer Step-Nummer erst das Schema klären. Der `pull_request`-Lauf nimmt die Workflow-Datei des Merge-Refs.
- Freshness-Reihenfolge im zweiten Job: variants (+lexicon), API, Begriffshilfe, lemma-pos, Rebuild-and-Compare, keiner mit `if:`. „X fängt der Rebuild-and-Compare" stimmt nur, wenn kein früherer Schritt rot wird.
- Der Lifecycle hat zwei nummerierte Tabellen (DATA-MODEL `tei/` 1..12 mit 5b, `authority-files/` 1..7), „Schritt 5" ist zweimal belegt. Befehlsfolgen stehen außerdem in `docs/DEVELOPMENT.md` → Build Commands und in `npm run build:data`: ein „nur im Lifecycle" gegen alle halten.

**Einzelgates**
- `check-index-versions.py` gatet fünf Dateien, nur vier tragen die Korpusversion.
- `check-no-em-dash.py --diff-base origin/main` meldet auf einem älteren Branch Zeilen, die main geändert hat. `REPO` hängt am Skriptpfad: auf einem Sparse-Worktree ohne `scripts/` per `importlib` laden, `mod.REPO = Path(<worktree>)`, `mod.main()`.
- `check-authority-cross-refs.py` überspringt `#type_N`, scannt nur tei/, `--check` schreibt das gitignorierte `scripts/audit/authority-cross-refs-audit.json` (wegräumen), die Ratsche feuert nur bei Anstieg.
- `check-author-refs.py` vergleicht keine Alternativformen. `check-header-genres.py` ist blind für Köpfe ohne Hauptgattung, gelöschte Elternkategorien, doppelte ids.
- `check-variants-flips.py --base <rev>`: rot bei jeder umgeklappten Form, außer `scripts/audit/variants-flips-ack.json` (force-added) nennt genau (from-Version, to-Version, Anzahl).
- `build-authority-index.py` bricht ohne passenden `data/corpus-index.json.gz` ab: Korpus vor Authority.
- **„Index byte-frisch?"** in Minuten: `git clone --no-hardlinks --no-checkout` ins Scratchpad, `checkout <id>`, dann `build-authority-index.py`, `build-api.py`, `build-begriffshilfe.py`. Leeres `git status` = frisch (alle drei deterministisch, gzip mtime=0). Kein Build liest `revisionDesc`: ein `<change>` braucht keinen Rebuild.
- **`check-measured-counts.py` Teil D (seit 30.11.2026, Runde 1):** rot bei jedem `<w>` in `<note type="transcription|editorial">` unter `<body>`, auch ohne `@lemmaRef` oder leer. Positionen zählen Python (`extract_word_data`), Reader (`case 'w'`) und KWIC (`positions`) nur für `<w lemmaRef>` mit Text: ein Satz „Python und KWIC zählen jedes `<w>`" ist für die Positionsparität falsch. `SKIPPED_NOTE_TYPES` gegen `tei-text-reader.js` `case 'note'` hält seit Branch `claude/nacharbeit-2` (30.11.2026) `check_skipped_types()` (Regex auf genau die Einzeilenform) plus CLAIMS-Anker. Lücken, gemessen in-process (importlib, `cmc.REPO` auf Temp-Root mit mutiertem Reader umbiegen): zweite Skip-Zeile mit `return "";` oder `{ return ''; }` und auskommentierte Zeile bleiben grün; `normalize(…, is_js)` streift `//` am Zeilenanfang, ein JS-Anker trifft also auch eine auskommentierte Zeile. Proben: `measure_skipped_notes([datei])` per importlib auf synthetischen Dateien im Scratchpad, ganzer Korpus etwa 60 s lokal. Runde 2: der neu gefasste Kommentar (Z. 186) sagte trotzdem „ändert sich diese Zeile, wird das Gate rot", widerlegt durch Auskommentieren; schnelle Probe ohne REPO-Umbiegen: `exact_pattern(render(tmpl, {}))` auf `normalize(mutiert, True)` plus `READER_SKIP.findall(mutiert)`. Ein Kommentarfix nach Lückenbefund wird gegen jede gemessene Lücke einzeln gehalten.
- Kein Gate: tailwind-output.css, sense/@ana, Header-Spiegel gegen works.xml außer msIdentifier, listBibl und Gattungen.

**validate-corpus.py und die tei_all-Baseline**
- `--corpus-only`, `--authority-only` und `--sample` überspringen den NEW/GONE-Abgleich gegen `KNOWN_TEI_ALL_BASELINE` (`is_full_run`): nur der volle Lauf belegt die Menge. NEW ist rot, GONE ein Hinweis. Eine Datei mit erstem `@reason` an `<w>` braucht den Baseline-Eintrag.
- Die Baselinezahl steht auch deutsch (`schema/README.md`, `hilfe-daten-beitragen.html`), neben TEI-MODEL.md §10 und DECISIONS.md: `git grep -n -E "\b<alt>\b" -- '*.md' '*.html' schema/`.

**extract-variants.py:** „Typ mit >1 Lemma" endet mit return 0, kein Gate. Ohne `--apply` (auch bei `--help`) schreibt es `authority-files/variants.regen.xml` (nicht gitignoriert, löschen). `--apply` bereinigt auch sense/@ana, der Textanker-Abbruch kommt erst NACH dem variants-Write. Die Zähler des Dry Runs sehen nur `<w>` mit `@lemmaRef` UND `@corresp`: alle 0 entscheidet nur Schritt 5 der Routing-Tabelle (DATA-MODEL.md), nicht die anderen.

**build-issue-matrix.py**
- Proben in-process per importlib mit gesetztem `GH_REPO`.
- **Der Julia-Vorrang-Skip ist der einzige Pfad, der ein Issue unsichtbar macht**, kein Gate zählt, ob jedes wait:*-Issue landet. Bei Änderung an einem `continue` vor den Listen proben: offene KZW-Frage, `@wachauer Abnahme:`, dritte Person (`wait != 'wait:julia'` trifft Linda), zwei Abnahme-Zeilen in einem Kommentar.
- Label-Vokabular lebt außerhalb des Repos weiter: Handteil des #44-Body, `gh label list`, Auto-Memory `project_label_schema.md`. Im Repo nur `AUTO_STUFEN` und CLAUDE.md, andere Treffer sind datiert.
- `issue-matrix.yml` triggert nur auf schedule/workflow_dispatch: `ci-lokal.py` fährt seine Schritte nie (es nimmt nur pull_request/push), lokal läuft der Selbsttest nur von Hand oder per `--check` im Playbook-Vorflug. Ein „läuft lokal über ci-lokal.py" daran ist falsch (#736).
- Seit #736 Vergleich gegen `.github/issue-labels.json`. Seit d3d214876 meldet `schema_abweichungen` auch Zusatzschlüssel, `name` fehlt/doppelt (zwei Achsen), `version: true` (Entscheidung 25.11.2026: nur diese fünf). Weiter grün bei Hook-ungültig, Stand d3d214876: `version: 1.0`, doppelter JSON-Schlüssel (`_paare` im Hook), `name: ""`, Zeichensatz. Probe: Hook per importlib, Skript per `git show <rev>:` + `exec` (kein Schreiben in den Working Tree), `schema_lesen(roh)` neben `schema_abweichungen(roh)`; Varianten mit doppeltem Schlüssel nur als Rohtext, `json.dumps` kann sie nicht erzeugen.
- Rot heißt nicht „Ball liegt" (auch Label-Lücken): `gh run view <id> --log-failed | grep "##\[error\]"`. Die Startzeit weicht stundenweit vom Cron ab: über `createdAt` messen.

**Review-Bot:** Log ohne `show_full_output: true` nur `init` plus Result. Rote Läufe: `gh run view <id> --log | grep -o '"is_error": [^,]*'`.

**check-runtime-budget.py (#564)**
- Neuer Workflow-Schritt ohne Eintrag in `runtime-budget.json` hat die Grenze `floor_s`: Eintrag suchen und lokal timen. Datierte Abfolge: bis 14.10.2026 ersetzte der Floor die Grenze, seither max(Budget × Faktor, floor_s).
- Nachkalibrierung: Grundmenge gegen `docs/DEVELOPMENT.md` „Where the numbers come from" halten (p90 der erfolgreichen Läufe, abgebrochene nie). Läufe ohne `status=`-Filter holen, `run.conclusion` und `job.conclusion` mitdrucken.
- `erinnere()` erkennt vorläufige Einträge am Substring "vorlaeufig" in `basis`, nicht an `reason`.
- Schrittdauer eines Laufs nachmessen: `gh api .../actions/runs/<id>/jobs` liefert nur den letzten Attempt; `run_attempt` lesen und frühere über `.../runs/<id>/attempts/<n>/jobs`. Am 01.12.2026 (PR #262) waren „30 und 34 s" zwei Attempts desselben Laufs, nicht zwei Läufe.

**Workflow-Semantik, lokal probbar**
- Default-Shell ohne `shell:` ist `bash -e` ohne pipefail: `skript | tail` verschluckt jeden Exit. Probe `bash -e -c "... | tail -n 1"; echo $?`.
- `X=$(cmd)` bricht unter `bash -e` ab, wenn cmd scheitert, auch im Rumpf eines `if`/`elif` (ausgenommen ist nur die Bedingung; Probe `bash -e -c 'if true; then x=$(false); echo weiter; fi'; echo $?` → 1, 26.11.2026). Ein Gate-Job davor lässt `needs`-Jobs ohne `always()` überspringen, ein Meldeschritt darin läuft nie.
- Zustandsmelder je Endzustand: welcher spätere Lauf hebt dieses Rot auf, und ist das Grün wahr (tragfähig ist der letzte *abgeschlossene* Lauf mit gleicher SHA und success)?
- `workflow_dispatch` läuft hier praktisch nur auf Branches: ein Meldeweg „auf main" braucht die `github.ref`-Bedingung, `runs?branch=main` schließt Branch-Dispatches aus. Ein `pull_request`-Lauf prüft den Merge-Commit, `workflow_dispatch` den Branch-Kopf.
- Liest ein Seitengenerator eine neue Eingabedatei (#417: `build-publikationen.py` → `contributors.xml`), die `paths:` von `no-cdn-check.yml` dagegen halten: data-integrity.yml läuft auf `authority-files/**`, fährt aber keine Seiten-`--check`. Bei jeder neuen Spec oder jedem Audit-Skript `python scripts/audit/check-doc-inventories.py` (rot ohne Zeile in `docs/DEVELOPMENT.md`), ein grüner `npm test` deckt das nicht.
- Sparse-Checkout von `no-cdn-check.yml` (#564, seit #262 auch `ingest/**/*.{tsv,csv,xml,json}`): bei jeder Musteränderung `docs/DEVELOPMENT.md` Abschnitt „CI: Slim checkout" mitlesen, er zählt die Ausschlüsse („two exclusions", 01.12.2026 stehen geblieben). Kontrollschritt-Mutationen billig: einmal `git clone --no-checkout` ins Scratchpad (rund 2 min), dann je Mutation `.git/info/sparse-checkout` neu schreiben und `read-tree -mu HEAD` (Sekunden). Liest ein Jobskript `ingest/`, vorher die acht Skripte des Jobs greppen (01.12.: keines liest dort Datendateien).

**Playwright in der CI:** nur `nightly-tests.yml` fährt `npm test` (Gegenprobe `rg -l "playwright|npm test|run-tests" .github/workflows`), Trigger `schedule` und `workflow_dispatch`. Ein PR-Push prüft keinen Spec, ein CI-only-Fehler ist vor dem Merge nur per Dispatch auf dem Branch belegbar.

**Runner-Image:** `ubuntu-latest` wechselte zwischen dem 15. und 16.11.2026 von 24.04 auf 26.04 (`gh run view <id> --log | grep "Image: "`). Ein Datum „seit" aus dem ersten Lauf mit neuem Image ableiten, nicht aus dem ersten roten. `scripts/audit/search-budget.json` ist auf 24.04 gemessen, `search-benchmark.yml` läuft auf `ubuntu-latest`.

**Link-Check-Allowlist (#653):** „URL-Eintrag geht vor" heißt nur Vorrang bei passendem Status, ein anderer Status fällt auf den Domain-Eintrag durch. Proben mit `allowlist_treffer(url, s, lade_allowlist_datei())` je Status, nach einem Fix die Formel über die ganze Allowlist greppen, auch im `_comment`.

**`scripts/audit/ci-lokal.py` (#726, Runde 1 am 25.11.2026):** fährt die `run:`-Schritte im Working Tree des Aufrufers. `lokal` sind auch Schreiber: `extract-variants.py --apply` (schreibt `variants.xml`, beschneidet `lexicon.xml` sense/@ana), `build-api.py`, `build-begriffshilfe.py`, `rnc2rng`. Die Dateiliste nimmt fremde uncommittete und untracked Dateien mit. Nie im geprüften Worktree fahren, Proben über `git archive` der Skripte plus `--repo <wt> --workflows <kopie> --trocken`. Der Hash deckte am 25.11. nur run, Schritt-if und Job-if; am 01.12.2026 (`cbae14d09`) deckt `Schritt.hash` auch env, job_env, wf_env, shell, wd, continue_on_error und beide defaults, `uses`-Schritte (Checkout) haben keinen Eintrag. Hash-Probe in-process: `importlib` auf ci-lokal.py, `workflow_texte(wt, rev=<sha>)`, `lade_workflows`, `s.hash` gegen `KLASSEN` (Tupel, `[2]` Schlüssel, `[3]` Hash). Bei jeder neuen Runde: Tabelle gegen die Workflows zählen (`lade_workflows`), am 25.11. 59 Schritte, 59 Einträge. `node scripts/audit/benchmark-search.mjs` mit `cd` in den Worktree lehnte der Classifier ab. Runde 1 Nachtrag (`939e371f1`, 25.11.2026): `pid_lebt` liest jeden tasklist-Fehler als „tot" (A), und `entferne_worktree` endet mit `git worktree prune`, das jeden fremden prunable Worktree still austrägt: „fasst andere nicht an" ist dort nie wahr. Die Räumung läuft erst nach `plane()`, ein Exit-2-Lauf räumt und meldet nichts.

**naming-index-update.yml (#59):** nur schedule/dispatch, `ci-lokal.py` sieht es nicht. Der Build ruft ohne `--ref`, `source.ref` ist in jedem committeten Index `master` (Freshness-Step baut mit `--ref <Pin>` und normalisiert ref weg). Gelesen werden nur `CITATION.cff`, `data/instance_types.json`, `data/lemma_normalization.json`, `data/<Buch>/categorization_<Buch>.json` (`grep -n "fetch(" 01-fetch-and-build-index.py`). Jede Bedingung, die den PR-Schritt auslässt, auch auf einen offenen PR von `chore/naming-index-update` prüfen: der bleibt sonst mit überholtem Inhalt stehen (Runde 1 zu `--nur-metadaten`, 26.11.2026).

**main-Schutz** ist nur ein Ruleset (`deletion`, `non_fast_forward`): `branches/main .protected=true` heißt nicht PR-Pflicht.
