---
name: projekt-routinen
description: Playbooks für Cloud-Routinen unter docs/playbooks/ (BALL-RUECKGABE, DOKU-CHECK, VORPRUEFUNG, ANTWORT-UMSETZUNG): was an Fälligkeit, Dedupe, Merge und fremdem Text bricht
metadata:
  type: project
---

Prüfpunkte aus ANTWORT-UMSETZUNG (Dezember 2026). Zahlen vor Gebrauch nachmessen.

- **„Ball bei uns“ führt ein Ticket je Person:** Branch-Namen nur aus der Ticketnummer kollidieren, und zwei Einträge desselben Tickets setzen doppelt um.
- **Wer „wir" ist, steht in `scripts/audit/build-issue-matrix.py`**: `WIR = ('chsteiner',)`, Frage-Erkennung `ANFANG` plus `erste_zeile()` (erkennt mehr als nur `@<login> Frage:`). Ein Playbook, das „von uns" ohne Login sagt, öffnet die Zuordnung Antwort→Frage für Dritte. Die Matrix verlinkt nur den letzten Kommentar der Person.
- **Dedupe über `git log --grep="#N"`** hängt an der Squash-Message. Ein `PUT .../merge` ohne `commit_title`/`commit_message` übernimmt bei einem Commit dessen Betreff, nicht den PR-Titel (Repo-Setting `COMMIT_OR_PR_TITLE`, `COMMIT_MESSAGES`). `--since=<Datum>` siehe [[querschnitt-git]].
- **Halt-Bedingung `head.ref` mit Glob** (`claude/<name>-*`) trifft auch fremde Branches und Fork-PRs im öffentlichen Repo. Ein geschlossener, nicht gemergter PR hebt den Halt auf, ohne dass ein Dedupe greift.
- **REST zeigt nur `updated_at`**, keine Edit-History (die ist GraphQL, in der Cloud gesperrt). Regel für fremd bearbeitete Kommentare deshalb über `updated_at` gegen die Antwortzeit formulieren.
- Eine Pfadliste „sichtbar = `assets/`“ fängt die meisten Korpusänderungen (der Lifecycle schreibt `corpus-loader.js` und die Begriffshilfe), aber nicht alle: Die Route ohne Rebuild in `docs/DATA-MODEL.md` „Routing by type of change“ (Header-`<note>`, `<div>`, `<pb>`) schreibt nichts dort, und die Leseansicht lädt `tei/` direkt.
- **Ein Playbook, das enger erkennt als die Matrix, braucht die weite Form in jeder Eindeutigkeitsprüfung:** „Genau eine offene Frage“ übersieht sonst Formen wie `@wachauer @juliahin Frage:` (#255), und die Antwort wird der älteren zugeordnet.
- **Eine Grenze „Daten = Ordner X, Frontend = `*.html`“ überlappt:** `api/index.html` ist handgeschrieben und liegt unter `api/`, und `build-publikationen.py --offline` schreibt im Lifecycle `hilfe-publikationen.html`.
- **Was der Lifecycle außerhalb von `tei/`, `authority-files/`, `data/`, `api/`, `assets/` schreibt:** der Bump fünf Stellen (Kopf von `scripts/audit/check-index-versions.py`), ein gewollter Flip `scripts/audit/variants-flips-ack.json` (gitignoriert, `add -f`), ein Backfill `scripts/audit/lexicon-baseline.json`.
- **`updated_at` eines Issue misst jede Aktivität, nicht Body-Edits** (auch Label-Events): eine Regel „Body nicht bearbeitet seit X“ über dieses Feld schlägt immer an.
- **DOKU-CHECK §5 (Zahlen-Nachlauf): ein Datum am Wert sagt nicht, vor oder nach welchem Datencommit desselben Tags gemessen wurde.** Wer die Baseline `scripts/audit/corresp-coverage-baseline.json` im Datencommit sieht, sucht die Summe je Teilmenge (etwa `COR_*`) in ROADMAP.md und TEI-MODEL.md, nicht nur `total`.
