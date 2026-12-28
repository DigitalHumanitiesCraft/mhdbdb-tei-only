# GEMINI.md

Projekt-Briefing für Gemini CLI und Antigravity (AGY) im MHDBDB TEI Repository.

## Allgemeine Projektregeln
- Die zentrale Projektdokumentation liegt unter `AGENTS.md` (Regeln, mitgeladen) und `docs/INDEX.md`; die kanonische `@pos`-Referenz ist `docs/POS-TAGSET.md`.
- **Umgebung:** Windows (PowerShell 5.1 in AGY; Python 3.13+ mit `lxml`).
- **`temp/` niemals committen.** Arbeitsdateien für Disambiguierungs-Läufe gehören nach `temp/disambiguation/{SIGLE}/`.
- **Keine Em-Dashes (U+2014)** in `.md`-Dateien und user-sichtbarem HTML (`scripts/audit/check-no-em-dash.py`).
- **Parallele Sessions:** Niemals `git add -A` oder `git add .` verwenden; Dateien immer einzeln stagen.

## PoS-Disambiguierung (`#27`)
1. Für PoS-Disambiguierungs-Aufgaben immer dem Skill `.gemini/skills/pos-disambiguator/SKILL.md` und der Skript-Referenz `.gemini/skills/pos-disambiguator/scripts/README.md` folgen.
2. **Rollentrennung:** Der Orchestrator nutzt die fertigen Skripte unter `.gemini/skills/pos-disambiguator/scripts/` (`extract-pos-tasks.py` -> Subagenten -> `validate-pos-results.py` -> `prepare-fix-batch.py` -> `build-review-page.py` -> `apply-pos-results.py`). **Innerhalb eines Analyse-Subagenten** werden ausschließlich linguistische Entscheidungen im TSV-Format getroffen (keine neuen Skripte, keine regelbasierten Abkürzungen).
3. Eine TEI-Datei vollständig durchlaufen (Extraktion -> Analyse -> Validierung -> Eskalation -> Prüfseite -> Apply + Data-Change-Lifecycle), bevor die nächste gestartet wird.
4. **Nachbesserung (Last-Write-Wins):** Bei inhaltlichen Validierungsfehlern (fehlende IDs, ungültige Tags, doppelte IDs) bestehende `batch-NNN-result.tsv` nicht überschreiben, sondern mit `prepare-fix-batch.py` minimale Fix-Tasks erstellen und Korrekturen in `batch-NNN-result_FIX-01.tsv` (bzw. `escalation-result.tsv`) ablegen. Nur bei strukturellem TSV-Parsefehler oder fremder `xml_id` wird die defekte Datei direkt korrigiert.
5. **Apply nur nach sauberer Validierung und Prüfseite:** Keine `*.disamb.tei.xml` mehr erzeugen; nach `--apply` den Data-Change-Lifecycle (`docs/DATA-MODEL.md`) ausführen (`validate-corpus.py`, `build-lemma-pos.py`, `build-authority-index.py --allow-dirty`, `build-api.py --allow-dirty`, `check-authority-cross-refs.py --check`, `ci-lokal.py --lang`).
