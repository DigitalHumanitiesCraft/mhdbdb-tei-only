# PoS-Disambiguierung: Skripte (AGY / Gemini CLI)

Deterministische Hilfsskripte für den PoS-Disambiguator unter `.gemini/skills/pos-disambiguator/SKILL.md`. Kanonisches Tagset: `docs/POS-TAGSET.md`.

## Pipeline-Überblick

```text
tei/{SIGLE}.tei.xml + lexicon.xml
  -> 1. extract-pos-tasks.py    (Volltext-Kontext + Ziel-TSVs + auto-deterministic.tsv)
  -> 2. Subagenten (LLM)        (lesen Kontext + 1 Batch-TSV, schreiben batch-NNN-result.tsv)
  -> 3. validate-pos-results.py (harte 19er-Prüfung, IDs, Doppeltags, Watch-List, Lexikon)
  -> 4. prepare-fix-batch.py    (minimale FIX-Tasks oder --escalate für Zweitmeinung)
  -> 5. build-review-page.py    (HTML-Prüfseite: alle low + Sonderfälle + 50 Zufallsfälle)
  -> 6. apply-pos-results.py    (chirurgischer Apply in tei/{SIGLE}.tei.xml + Provenance)
```

---

## Skripte

### 1. `pos_common.py`
Gemeinsames Modul: 19er-Tagset (`VALID_19`), erlaubte Doppeltags (`FUSION_COMPOUNDS`, `UNDECIDABLE_COMPOUNDS`), Legacy-Mapping (`ART -> DET`, `GRA -> ADJ`), Watch-List-Regeln, Lexikon-Loader (`authority-files/lexicon.xml`) und strikte TSV-IO (`HardError` bei Spalten- oder Zeilendrift).

### 2. `extract-pos-tasks.py`
Zerlegt eine TEI-Datei **nicht** mehr in 500-Wort-All-Word-Chunks, sondern erzeugt:
- `section-NNN-context.txt`: Volltext mit Strukturmarkern (bei Texten > `--section-size` an `<div>`/`<lg>`/`<p>`-Grenzen mit Overlap geteilt).
- `auto-deterministic.tsv`: deterministisch entscheidbare Fälle (`K2` standalone `ART -> DET`, `K3`-Kollaps wie `ADJ GRA -> ADJ`, eindeutige Lexikon-Vererbung bei fehlendem `@pos`).
- `batch-NNN.tsv`: gefilterte Zielbatches (Default 200 Zeilen) nur für echte Kontextentscheidungen (`K1_leftover`, `K4_compound`, `K5_cnj`, `missing_multi_lex`; optional `--include-k6` und `--include-unlemmatized`).
- `manifest.json`: SHA-256 der Ausgangs-TEI, vollständige Zählung, Zuordnung Batch -> Kontext-Sektion.

```powershell
python .gemini/skills/pos-disambiguator/scripts/extract-pos-tasks.py tei/AGS.tei.xml
python .gemini/skills/pos-disambiguator/scripts/extract-pos-tasks.py tei/FLG.tei.xml --batch-size 200 --include-k6
```

### 3. `validate-pos-results.py`
Liest `manifest.json`, alle `batch-NNN.tsv` sowie alle Ergebnisdateien in Last-Write-Wins-Reihenfolge (`batch-NNN-result.tsv` -> `batch-NNN-result_FIX*.tsv` -> `escalation-result.tsv`) und schreibt `validation-report.json`.

Prüft hart (Exit 1 bei Verstoß):
- Exakte TSV-Kopfzeile und Spaltenzahl, keine Duplikate innerhalb derselben Datei.
- 100 % ID-Abdeckung (keine fehlenden oder unbekannten `xml_id`).
- Nur Tags aus dem 19er-Set oder eines der 12 in `SKILL.md §2` / `pos_common.ALLOWED_COMPOUNDS` erlaubten Doppeltags in kanonischer Reihenfolge mit korrektem `reason_attr` (`a+b` bei Verschmelzung, Prosa bei `ADJ NOM`, leer bei Einzeltag und `abstain`).
- `ART`, `GRA`, `KOKOM`, `PTK`, `FM`, `SCJN`, `-` werden sofort abgewiesen.

Meldet als Warnung (mit `--strict-watch` als Fehler) und sammelt als Eskalationskandidaten:
- Watch-List-Muster (`niht`/`nit` als `PRO`, `âne` als `PRP`/`ADV`, `sant` als `ADJ`, `vür wâr` als `NOM`, `aber`/`noch` als `CNJ`).
- Abweichungen von `lexicon_pos` (ausgenommen zulässige Konjunktions-Ausdifferenzierung `CNJ -> CCNJ/SCNJ` und Substantivierung `ADJ -> NOM` / `ADJ NOM`).

```powershell
python .gemini/skills/pos-disambiguator/scripts/validate-pos-results.py temp/disambiguation/AGS
python .gemini/skills/pos-disambiguator/scripts/validate-pos-results.py temp/disambiguation/AGS --strict-watch --json
```

### 4. `prepare-fix-batch.py`
Erzeugt je Batch mit fehlenden oder ungültigen IDs eine minimale `batch-NNN-FIX-TASK.tsv`. Mit `--escalate` entsteht stattdessen `escalation-task.tsv` für eine frische Zweitmeinung auf allen `low`-, Flag-, Doppeltag- und Warn-Fällen.

```powershell
python .gemini/skills/pos-disambiguator/scripts/prepare-fix-batch.py temp/disambiguation/AGS
python .gemini/skills/pos-disambiguator/scripts/prepare-fix-batch.py temp/disambiguation/AGS --escalate
```

### 5. `build-review-page.py`
Erzeugt eine eigenständige, interaktive HTML-Prüfseite im Projektformat `#443` (`scripts/review/review_page.py`, lokal unter `file://` ohne Server zu öffnen, mit Auswahl-Optionen, Kommentarfeld, 3 Bearbeitungsständen und JSON-Export) nach `docs/POS-TAGSET.md §6.3`: alle `low`-Entscheidungen, alle Sonder-/Flag-/Warn-/Doppeltag-Fälle und eine reproduzierbare Stichprobe (`--sample 50 --seed 42`) aus `high`/`medium`.

```powershell
python .gemini/skills/pos-disambiguator/scripts/build-review-page.py temp/disambiguation/AGS --out ingest/pos-disambig/ags-pilot/pruefseite-AGS.html
```

### 6. `apply-pos-results.py`
Wendet validierte Entscheidungen **chirurgisch** direkt auf `tei/{SIGLE}.tei.xml` an (Standard: Trockenlauf; `--apply` zum Schreiben).
- Prüft SHA-256 gegen `manifest.json` und verlangt `CLEAN`-Validierung.
- Patcht textuell nur `@pos` und `@reason` an geänderten `<w>` im `<body>` sowie einen `<change when="..." who="#editor">`-Eintrag vor `</revisionDesc>`: Kommentare, Einrückung, CRLF/LF und unberührte Tokens bleiben byte-identisch.
- Verifiziert das Ergebnis vor dem Schreiben im Speicher mit `lxml` (Wohlgeformtheit, identische `<w>`- und `<l>`-Struktur, identischer Text und unveränderte Fremdattribute).
- Schreibt mit `--provenance-dir` ein Provenance-Protokoll (`{SIGLE}-provenance.md` und `{SIGLE}-decisions.tsv`).

```powershell
python .gemini/skills/pos-disambiguator/scripts/apply-pos-results.py temp/disambiguation/AGS --include-auto
python .gemini/skills/pos-disambiguator/scripts/apply-pos-results.py temp/disambiguation/AGS --include-auto --model "Gemini 4 Neon" --provenance-dir ingest/pos-disambig/ags-pilot --apply
```

### 7. `test_pos_scripts.py`
Pytest-Suite für alle Skripte (`pytest -v .gemini/skills/pos-disambiguator/scripts/test_pos_scripts.py`).

---

## TSV-Format (Ergebnisdateien)

```text
xml_id	new_pos	reason_attr	confidence	flag	rationale
AGS_104100020_2	DET		high		Artikel vor Nomen alter
AGS_104100050_0	SCNJ		high		subordinierende Konjunktion daz
ABS_11010_0	VEM PRO	wilt+du	high		Enklise Modalverb + Pronomen
FR1_5092110_2	ADJ NOM	adjektivische und substantivische Lesung unentscheidbar	low		unentscheidbar nach #387
XYZ_1_0			low	abstain	Fragment ohne Satzkontext
```
