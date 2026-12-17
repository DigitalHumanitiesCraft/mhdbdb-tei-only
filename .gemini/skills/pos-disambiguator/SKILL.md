---
name: pos-disambiguator
description: Validates and disambiguates Middle High German Part-of-Speech (@pos) tags in MHDBDB TEI files using whole-text context, TSV target batches, and strict 19-tag validation in AGY / Gemini CLI.
---

# Middle High German PoS Disambiguator (AGY / Gemini CLI)

**Tagset-Referenz (Single Source of Truth):** `docs/POS-TAGSET.md` (19er-Zielschema, Doppeltag-Regeln §2, Legacy-Mapping §3, Migrations-Policy §6, Issue `#27`).

**Ausführungsmodus:** Antigravity (AGY) / Gemini CLI mit großem Context Window (Volltext-Kontext bzw. 50k-Sektionen) und frischen parallelen Subagenten je TSV-Zielbatch.

**Modell-Empfehlung (ReM-v2.1-Benchmark, 8 Dokumente / 7.531 Tokens):**
- **Standard-Tagger:** `gemini-4-carbon-low` im Volltext-Kontext (Bestwert im Feld: 92,46 % Accuracy / 0,8907 Macro-F1; 95,31 % ohne Prompt-vs.-HiTS-`VEX`-Mismatch). Bei Gemini 4 kein `-high` fürs PoS-Tagging verwenden (überlange Thinking-Timeouts ohne Qualitätsgewinn).
- **Eskalation / Zweitmeinung (Phase 4):** Frischer Subagent, idealerweise modellübergreifend (`gpt-6.3-astra` oder `claude-fable-5-2` als komplementäre Zweitmeinung).

---

## 1. Kernprinzipien der Architektur

1. **Volltext-Kontext statt isolierter 500-Wort-Schnipsel:** Die große Mehrheit der MHDBDB-Texte (alle Texte bis 50.000 Wörter; mit `--section-size 100000` fast der gesamte Bestand) passt komplett als Lesekontext (`section-001-context.txt`) ins Context Window. Nur Großtexte über `--section-size` werden an `<div>`/`<lg>`/`<p>`-Grenzen mit 200 Wörtern Overlap geschnitten.
2. **Nur offene Ziele im Output:** Deterministische Fälle (`ART -> DET`, `GRA -> ADJ`-Kollaps, eindeutige Lexikon-Vererbung bei fehlendem `@pos`) landen in `auto-deterministic.tsv` und belasten keinen LLM-Turn. Die Ziel-TSVs (`batch-NNN.tsv`, Default 200 Zeilen) enthalten nur echte Entscheidungsfälle (`K1_leftover`, `K4_compound`, `K5_cnj`, `missing_multi_lex`, optional `K6_suspect` / `missing_unlemmatized`).
3. **Ein frischer Subagent pro Batch:** Jeder Batch-Subagent liest das Regelwerk, seine zugehörige `section-NNN-context.txt` und genau **eine** `batch-NNN.tsv`, und schreibt genau eine `batch-NNN-result.tsv`. Innerhalb eines Disambiguierungs-Subagenten werden **keine Skripte geschrieben** und **keine Regel-Abkürzungen** (z. B. `if word == X`) verwendet: jede Entscheidung beruht auf grammatischer Kontextanalyse.
4. **Harte Python-Validierung + chirurgischer Apply:** `validate-pos-results.py` erzwingt das 19er-Set, kanonische Doppeltags, 100 % ID-Abdeckung und Watch-List-Prüfungen. `apply-pos-results.py` schreibt direkt und byte-identisch in `tei/{SIGLE}.tei.xml` (keine `*.disamb.tei.xml`-Kopien mehr).

---

## 2. Gültige PoS-Tags (Kurzreferenz zu `docs/POS-TAGSET.md §1`)

**Kritisch:** `ART`, `GRA`, `KOKOM`, `PTK`, `FM`, `SCJN`, `X` und `-` sind **verboten** (harter Validator-Fehler). Artikel (*der, diu, daz, ein*) tragen `DET`, Steigerungsformen (`GRA`) tragen `ADJ`.

| Tag | Bedeutung | Beispiele |
|---|---|---|
| **NOM** | Nomen (Substantiv) | acker, zît, minne |
| **NAM** | Eigenname | Uolrîch, Wiene, Rhîn, sant (vor Eigennamen) |
| **ADJ** | Adjektiv (inkl. Komparativ/Superlativ) | grôz, schœne, guot, wâr, minste |
| **ADV** | Adverb (inkl. Intensivierer, Vergleichspartikel, Verbpartikel) | schône, vil, sêre, gar, als/wie (komparativ) |
| **DET** | Determinativ (Artikel, Demonstrativ, indefinit attribuierend) | der, diu, daz, ein, diser, jener, kein, dekein, dehein |
| **POS** | Possessivpronomen | mîn, dîn, sîn, unser, iuwer, ir (possessiv) |
| **PRO** | Pronomen (substituierend, Personal-, Relativ-, Indefinit-) | ich, ez, wir, der (relativ), swer (indefinit), nieman |
| **PRP** | Präposition (mit Nominalgruppe) | ûf, zuo, under, durch |
| **NEG** | Negationspartikel | nie, niht, nit, nich, nieht, niet, niut, nyt, ne, en, âne |
| **NUM** | Zahlwort | zwô, drî, zweinzegest, ein (Zahlwort) |
| **CNJ** | Konjunktion (nur Fallback bei echter Unklarheit) | danne (additiv), unentscheidbares Koord./Subord. |
| **SCNJ** | Subordinierende Konjunktion | daz (Nebensatz), ob, swenne, sît, wan (kausal), als (temporal), wie (subord.) |
| **CCNJ** | Koordinierende Konjunktion | und, oder, aber, ouch, noch |
| **IPA** | Interrogativpartikel / direktes Fragewort | wie (Frage), war (wohin?), was/wer/swer (direkte Frage) |
| **VRB** | Vollverb (auch *haben/sîn/werden* als Vollverb oder Kopula) | liuhten, varn, ist guot, hân ein hûs, wirt rîch |
| **VEX** | Hilfsverb (*haben/sîn/werden* mit Partizip II) | hât gesehen, ist komen, wirt geslagen |
| **VEM** | Modalverb (mit Infinitiv) | müezen, suln, kunnen, mügen, wellen, dürfen |
| **INJ** | Interjektion | ahî, owê |
| **DIG** | Römische Zahl im Textfluss | IX, XVII, III |

### Erlaubte Doppeltags (`docs/POS-TAGSET.md §2`)

Standardmäßig wird jedes Compound auf **genau einen** Tag aufgelöst. Nur zwei Ausnahmen behalten zwei Tags in fester kanonischer Reihenfolge **und verpflichtendem `reason_attr`**:

1. **Morphologische Verschmelzungen (`a+b`-Notation in `reason_attr`):**
   - Kernpaare (`POS-TAGSET.md §2`): `VRB PRO` (*färbs* = `färbe+ez`), `VEM PRO` (*wiltu* = `wilt+du`), `VEX PRO` (*hâstû* = `hâst+dû`), `PRP DET` (*zer* = `ze+der`, *zem* = `ze+dem`, *inme* = `in+dem`).
   - Weitere korpusbelegte Kontraktionen (vorläufig bis zur P-OFFEN-Liste in `§6.5`, gehen immer auf die Prüfseite): `PRP VRB` (*zedolne* = `ze+dolne`), `PRP NOM` (*zegnaden* = `ze+gnaden`), `PRP PRO` (*nâchine* = `nâch+ine`), `PRP POS` (*insîneme* = `in+sîneme`), `PRO NEG` (*ern* = `er+ne`, *sin* = `si+ne`), `PRO PRO` (*wirz* = `wir+ez`), `SCNJ PRO` (*ober* = `ob+er`).
   - Umgekehrte Altbestand-Reihenfolgen (`PRO VRB`, `PRO VEM`, `DET PRP`) und nicht-verschmolzene Alt-Compounds (`ADJ ADV`, `VRB VEX`, `DET CNJ`, `DET NUM`, `NOM VRB`) sind verboten.
2. **Unentscheidbare Substantivierung (`#387`, Prosa in `reason_attr`, kein `a+b`):**
   - `ADJ NOM` nur dann, wenn die adjektivische und die substantivische Lesung im Kontext wirklich unentscheidbar bleiben (eindeutige Substantivierung erhält schlicht `NOM` unter dem Adjektiv-Lemma).

---

## 3. Watch-List bekannter Modellfehler (aus SKILL v1 + Alans ADP/FLG-Prüfung)

Vor dem Schreiben jeder Batch-Antwort gegen diese Fehlerklassen prüfen:

| # | Häufiger Fehler | Falsch | Richtig | Regel |
|---|---|---|---|---|
| 1 | *niht, nit, nich, nieht, niut, ne, en* als Pronomen | `PRO` | **`NEG`** | MHD-Negationspartikeln sind immer `NEG`, auch bei doppelter/verstärkter Negation (*ne ... niht*). |
| 2 | *âne* („ohne“) als Präposition oder Adverb | `PRP` / `ADV` | **`NEG`** | *âne* unter dem Negationslemma zählt nach `POS-TAGSET.md §1` zu `NEG` (z. B. *âne hovbtsúnde*, *aller sîner sünden âne*). |
| 3 | *sant / sancte* vor Eigennamen als Adjektiv | `ADJ` | **`NAM`** | Fester onymischer Titelbestandteil (*sant Paulus* = `NAM` + `NAM`). |
| 4 | Deiktisches *daz* ohne Nebensatz als Pronomen | `PRO` | **`DET`** | Verweist *daz* auf Vorhergehendes im Hauptsatz (*daz ist wâr*, *unum est necessarium, daz ist...*) -> `DET`; Nebensatzeinleiter -> `SCNJ`; alleinstehend als Nomen-Ersatz (*er nam daz*) -> `PRO`. |
| 5 | *kein, dekein, dehein* vor Nomen als Pronomen | `PRO` | **`DET`** | Attribuierend vor Nomen -> `DET`; nur ohne Nomen substituierend -> `PRO`. |
| 6 | *wâr / wâre* in *vür wâr*, *ze wâre* als Nomen | `NOM` | **`ADV`** | Feste adverbiale Wendung -> `ADV`. |
| 7 | *aber, noch, und, oder, ouch* als unspezifisches `CNJ` | `CNJ` | **`CCNJ`** | Klar koordinierende Konjunktionen immer als `CCNJ` ausdifferenzieren. |
| 8 | Direkte Fragewörter *was, wie, war* als `PRO`/`SCNJ` | `PRO` / `SCNJ` | **`IPA`** | Direkte Frage (*was hilfet...*, *wie tuost du...*, *war gât er?*) -> `IPA`; indirekte Frage/Subordination -> `SCNJ`; Vergleichspartikel (*grœzer als/wie*) -> `ADV`. |
| 9 | *ist, hân, wirt* ohne Partizip II als `VEX` | `VEX` | **`VRB`** | `VEX` **nur** mit Partizip II (Perfekt/Passiv). Kopula (*wa ist dîn krône*, *ist guot*) und Besitz (*ich hân ein hûs*) sind immer `VRB`. |
| 10 | *vil, sêre, gar* als `ADJ` | `ADJ` | **`ADV`** | Intensivierer/Gradpartikeln bleiben `ADV`. |
| 11 | Gruppenbezeichnungen (*ivdin, haidin*) als `NAM` | `NAM` | **`NOM`** | Gattungs-/Gruppenbezeichnungen sind Nomen (`NOM`), keine Eigennamen (`NAM`). |
| 12 | *dú/diu* vor Substantiv als Personalpronomen | `PRO` | **`DET`** | Graphie *dú* ist im Alemannischen oft Artikel *diu* (*dú ovgen* = „die Augen“ -> `DET`), nicht *du* (`PRO`). |
| 13 | Proklitisches *en-* am Verb (*ensanc, engetar*) | `NEG` | **`VRB`** | Verschmolzenes Präfix am Vollverb bleibt `VRB` (kein Doppeltag). |
| 14 | *iht* im Negations-/Prohibitivkontext | `NOM` / `ADV` | **`NEG`** / **`PRO`** | Im negierenden *daz er sich iht getörre* („damit er nicht wage“) -> `NEG`. |

Weitere Detailbeispiele (inkl. 3-Weg-Ambiguität von *daz*, *als/wie*, *haben*, *war*, `#387` Substantivierung): [references/examples.md](references/examples.md).

---

## 4. TSV-Datenvertrag (Input -> Output)

### Eingabe (`temp/disambiguation/{SIGLE}/batch-NNN.tsv`)
```text
xml_id	section	form	old_pos	lemma_id	lemma	lexicon_pos	k_class	short_context
```
- `lexicon_pos` zeigt die normalisierten 19er-Wortarten des Lemmas aus `authority-files/lexicon.xml`. Prüfe Abweichungen besonders sorgfältig: Ist das Lemma im Text falsch (z. B. `of` unter `ob` statt `ûf`), setze `flag=lemma_suspect`.

### Ausgabe (`temp/disambiguation/{SIGLE}/batch-NNN-result.tsv`)
Exakte Kopfzeile (UTF-8, Tab-getrennt, keine Tabs/Zeilenumbrüche in Feldern):
```text
xml_id	new_pos	reason_attr	confidence	flag	rationale
```
- `xml_id`: exakt wie in der Eingabe, jede Eingabezeile genau einmal, keine Duplikate, keine zusätzlichen IDs.
- `new_pos`: genau 1 Tag aus dem 19er-Set oder eines der 12 in Abschnitt 2 erlaubten Doppeltags (`pos_common.ALLOWED_COMPOUNDS`). Bei `flag=abstain` bleibt `new_pos` **leer**.
- `reason_attr`: Pflicht bei Doppeltag (`a+b` bei Verschmelzung, Prosa bei `ADJ NOM`), bei Einzeltag und `abstain` **leer**.
- `confidence`: `high`, `medium` oder `low`.
- `flag`: leer (Normalfall) oder eines von `lemma_suspect`, `foreign`, `corrupt_text`, `abstain`.
- `rationale`: knappe deutsche Begründung (Richtwert <= 15 Wörter, eigene Worte, kein Zitat aus Ausgaben/Übersetzungen).

---

## 5. Operativer Workflow in AGY / Gemini CLI (eine TEI-Datei je Durchlauf)

### Phase 1: Extraktion (Orchestrator)
```powershell
python .gemini/skills/pos-disambiguator/scripts/extract-pos-tasks.py tei/{SIGLE}.tei.xml
```
Optionen nach Bedarf:
- `--batch-size 200` (Standard: 200 Ziele pro Subagent-Batch)
- `--section-size 50000` (Standard: 50k Wörter pro Kontext-Sektion; für Texte bis 100k ggf. `--section-size 100000`)
- `--include-k6` (nimmt zusätzlich K6-Verdachtsmuster auf Einzel-Tags auf)
- `--include-unlemmatized` (nur wenn unlemmatisierte `<w>` bewusst mitgetaggt werden sollen)

Ergebnis in `temp/disambiguation/{SIGLE}/`: `manifest.json`, `section-NNN-context.txt`, `batch-NNN.tsv`, `auto-deterministic.tsv`.

### Phase 2: Analyse in frischen parallelen Subagenten (Linguistenrolle)
Für jeden Batch aus `manifest.json` startet der Orchestrator einen frischen Subagenten (in AGY z. B. über `invoke_subagent` oder `run_workflow`):
- Der Subagent liest:
  1. `.gemini/skills/pos-disambiguator/SKILL.md` (Abschnitte 2–4),
  2. die zugehörige Kontextdatei `temp/disambiguation/{SIGLE}/section-NNN-context.txt`,
  3. genau seine Zieldatei `temp/disambiguation/{SIGLE}/batch-NNN.tsv`.
- Der Subagent schreibt genau eine Datei `temp/disambiguation/{SIGLE}/batch-NNN-result.tsv`.
- **Verboten im Analyse-Subagenten:** keine Python-Skripte schreiben, keine Dateien außerhalb seiner Ergebnis-TSV ändern, keine IDs überspringen (bei echter Unlösbarkeit `confidence=low` + Best Guess oder `flag=abstain`).

### Phase 3: Harte Validierung & Nachbesserung (max. 3 Runden)
```powershell
python .gemini/skills/pos-disambiguator/scripts/validate-pos-results.py temp/disambiguation/{SIGLE}
```
Bei Exit-Code `1` (fehlende/ungültige IDs):
1. Minimale Fix-Tasks erzeugen:
   ```powershell
   python .gemini/skills/pos-disambiguator/scripts/prepare-fix-batch.py temp/disambiguation/{SIGLE}
   ```
2. **Nachbesserung (Last-Write-Wins):** Bei inhaltlichen Fehlern (fehlende IDs, ungültiges Tag, doppelte ID) bestehende `batch-NNN-result.tsv` nicht überschreiben, sondern Korrekturen in `batch-NNN-result_FIX-01.tsv` ablegen. Nur bei strukturellem TSV-Parsefehler (kaputte Spaltenzahl/Kopfzeile) oder fremder/unbekannter `xml_id` wird die defekte Datei direkt ersetzt.
3. `validate-pos-results.py` erneut laufen lassen, bis `CLEAN` (max. 3 Runden; sonst Failure-Report in `temp/disambiguation/{SIGLE}/FAILURE-REPORT.md`).

### Phase 4: Zweitmeinung auf schwierige Fälle (Eskalation)
```powershell
python .gemini/skills/pos-disambiguator/scripts/prepare-fix-batch.py temp/disambiguation/{SIGLE} --escalate
```
Falls `escalation-task.tsv` erzeugt wurde (alle `low`, geflaggten Fälle, Doppeltags und Watch-List-/Lexikon-Warnungen):
- Ein **frischer Reviewer-Subagent** prüft nur `escalation-task.tsv` gegen den Kontext und schreibt bei Korrekturen `temp/disambiguation/{SIGLE}/escalation-result.tsv` (überschreibt per Last-Write-Wins).
- Danach erneut `validate-pos-results.py` ausführen.

### Phase 5: Stichproben-Prüfseite (`docs/POS-TAGSET.md §6.3`)
```powershell
python .gemini/skills/pos-disambiguator/scripts/build-review-page.py temp/disambiguation/{SIGLE} --out ingest/pos-disambig/{BATCH}/pruefseite-{SIGLE}.html --sample 50 --seed 42
```
Die Prüfseite enthält alle `low`-Fälle, alle Sonder-/Flag-Fälle und 50 reproduzierbare Zufallsfälle für die menschliche Abnahme (Gate: Fehlerquote <= 5 %).

### Phase 6: Chirurgischer Apply & Data-Change-Lifecycle
1. Trockenlauf (prüft SHA-256, XML-Wohlgeformtheit und Token-Identität im Speicher):
   ```powershell
   python .gemini/skills/pos-disambiguator/scripts/apply-pos-results.py temp/disambiguation/{SIGLE} --include-auto --model "<Modellname>"
   ```
2. Erst nach Abnahme der Prüfseite anwenden:
   ```powershell
   python .gemini/skills/pos-disambiguator/scripts/apply-pos-results.py temp/disambiguation/{SIGLE} --include-auto --model "<Modellname>" --provenance-dir ingest/pos-disambig/{BATCH} --apply
   ```
3. **Verpflichtender Data-Change-Lifecycle (`docs/DATA-MODEL.md`):**
   - `python scripts/audit/validate-corpus.py --sample {SIGLE}` (bei neuen `@reason`-Attributen auf `<w>`: Voll-Lauf `python scripts/audit/validate-corpus.py --corpus-only` für den Abgleich mit `KNOWN_TEI_ALL_BASELINE` / `docs/TEI-MODEL.md §10`)
   - `python scripts/build-lemma-pos.py`
   - `python scripts/build-authority-index.py --allow-dirty` (Version-Bump nur bei echtem Diff)
   - `python scripts/build-api.py --allow-dirty`
   - `python scripts/audit/check-authority-cross-refs.py --check`
   - `python scripts/audit/ci-lokal.py --lang` (Pflichtflag `--lang` bei Änderungen in `tei/`, siehe `CLAUDE.md`)
   - `temp/` **niemals** committen.
