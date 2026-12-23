---
name: projekt-header-spiegel
description: TEI-Header als Kopien von works.xml und persons.xml, ihre Sync-Skripte und Gates
metadata:
  type: project
---
**Kette und Leser**
- Zotero -> works.xml (`enhance_works_with_zotero.py`) -> Header (`sync_tei_headers.py --works`, chirurgisch auch für die listBibl, `--bibl-struct` ist der alte lxml-Weg). Der Header ist Kopie (CONTRACTS F.4a).
- Reader, API und Playground nehmen biblStructs, Normdaten und preferredName aus dem Authority-Index, nie aus dem Header (Reader-Titel nur bei `biblScope unit=verse`). Spiegel ohne Leser: msIdentifier-idno, listBibl, `particDesc/.../persName[@type="preferred"]` (kein Sync-Skript, von Hand nachziehen), `publicationStmt/authority`.
- Ausnahmen von Zotero stehen in `enhance_works_with_zotero.py` (`SIGLE_ZU_ZOTERO_SCHLUESSEL`, `BESTAND_BEHALTEN`) und werden an drei Stellen aufgezählt: Modul-Docstring, Kommentar über `BESTAND_BEHALTEN`, CONTRACTS F.4a „Two named exceptions". Wächst die Menge, die Aufzählungen nachzählen. Die Kommentare sind umbrochen: Grep über ein Fenster, nicht eine Zeile.
- Die `note` eines biblStruct kommt aus der Zotero-Kindnotiz (`notes_map`), prüfbar per `curl https://api.zotero.org/groups/5043625/items/<KEY>/children?format=json` (öffentlich). Hält `BESTAND_BEHALTEN` die note fest, erreicht eine Zotero-Korrektur das Werk nicht mehr.
- Sync-Probe ohne Schreiben: Modul per `runpy.run_path`, `replace_editions_with_biblstructs(dry_run=False)` am geparsten Baum, `etree.tostring(..., xml_declaration=True, pretty_print=True)` gegen die Dateibytes.
- Mehrere biblStruct einer Sigle folgen in works.xml dem Zotero-Item-Key (`sorted` in `extract_zotero_data`). Der Header-Writer schreibt keine xml:id, ein Suffix (`HZ_HZ`/`HZ_HZ_HZ`) kann dort gegen works.xml vertauscht sein: je @corresp vergleichen. Aufgezählt sind die Paare in CONTRACTS F.4a und im Kommentarkopf von `sync_tei_headers.py`. Die Fünf-Dateien-Liste (AK, FR3, HZ, LUU, WZB) steht in CONTRACTS F.4 und F.4a, im Docstring und in der `--bibl-struct`-help: ein Fix an einer Stelle lässt die anderen stehen.
- Zotero-Notizen laufen seit #649 durch `html_note_to_text` (Tags weg); Messung über alle Notizen im Cache (`scripts/sync/.zotero_cache.json`, je Worktree, gitignoriert). Idempotenzprobe: Clone im Scratch, Cache hineinkopieren, `enhance_works_with_zotero.py --offline` per runpy-Wrapper mit `os.chdir`, dann `git status` im Clone.
- `enhance_works_with_zotero.py` und `sync_tei_headers.py` fassen `<author>` nur im biblStruct an, nie Werk- oder titleStmt-Autoren.
- **Hand-biblStruct in einem Zotero-Werk** (COR_M11 an work_205): `enhance_works_with_zotero.py` entfernt nur Blöcke mit `@corresp` oder mit `@key` in `zotero_data`. Die Zotero-Blöcke kommen ans Werkende, ein Handblock dahinter wandert beim ersten Sync nach vorn. Mutationsprobe an `test_enhance_zotero_reihenfolge.py` (läuft in keinem Workflow): das Prädikat in einer `git archive`-Kopie durch `True`, nur `@corresp`, nur `@key` ersetzen, jede muss rot werden.

**sync_tei_headers.py**
- Schlüssel ist (work_id, sigle) seit #395. Der alte lxml-Pfad (`--bibl-struct`, `--all`) serialisiert alle Korpusdateien neu, löscht alle mwb-sigle und überschreibt listBibl mit Inhaltsverlust.
- Regex-Schreiber: idno mit Zusatzattribut oder auf der sigle-Zeile wird dupliziert statt entfernt. Der Schreibblock steht vor dem Stub-Guard: schreibt erst, endet dann mit Exit 1.

**listBibl-Gate (`--works --check`, #486/#605):** Enthaltensein je @corresp in beide Richtungen, nur Blöcke ohne @corresp (WZB) bleiben draußen. Vor #605 war ein Header-Block ohne works-Block grün: Prosa, die die Regel einem früheren Issue zuschreibt, ist B. works.xml hat mehr biblStruct mit @corresp als Header-Blöcke (WG ohne Korpusdatei, TRO mit zwei Werken). `ERLAUBTE_ZUSAETZE` ist blind für die Anzahl. Die Regel steht auch in (Kommentarkopf `sync_tei_headers.py`, `scripts/README.md`, CONTRACTS F.4a, `_datei_bibliographie`, `data-integrity.yml`).

**check-author-refs.py:** eine Ausnahme per Sigle (`LEERE_LISTPERSON`) schaltete die Prüfung für VOR ab, richtig ist `sigle in LEERE_LISTPERSON and not corresp_ids`. Ein zusätzlicher Nicht-Autor im particDesc ist gewollt. Liest wie check-header-genres nur den Kopf. Messvorschrift ist die Zeile „particDesc-Spiegel geprüft N".

**Gattungen an Altständen (#495):** works.xml trug Werkgattungen bis #32 (2026-04-10) als `<ref target="genres.xml#...">` je Sprache, danach als `<ptr>`: eine Messung an älteren Commits, die nur `ptr` liest, findet null. `check-header-genres.py` hat seit #495 leere `AUSNAHMEN`, die Klasse `veraltet` ist ohne Gegenstand. Prosa darüber steht in `data-integrity.yml` und DEVELOPMENT.md.

**Neuer Gattungsblock im Kopf:** keine geschriebene Konvention für Eltern und Reihenfolge. Fast alle Köpfe sortieren die `category` nach `xml:id`. Die Eltern stammen aus RDF `genreFormMainParent`, nicht aus den direkten `broader`, BRE hat gar keine. `check-header-genres.py` lässt jede Elternmenge durch. Nachmessen: Köpfe per `iterparse` bis `teiHeader`.

**Zuschreibungsstatus (#452):** `titleStmt/author` trägt `@ana` (disputed|uncertain|rejected) und `@role="adapter"`, `text.author` = erster zählender (auch `app.js` liest ihn). Ein verworfener Autor hat keinen particDesc-Eintrag, sein `ref` zeigt ins Leere. `particDesc/person/note[@type="works"]` ist Altbestand ohne Leser. Header-Autorfolge gegen works.xml prüft kein Gate. Ein zusätzlicher zählender Autor lässt den Korpusindex byte-gleich, nur Authority-Index und API bewegen sich: Rebuild aller drei im Scratch-Clone plus `check-index-version-bump.py --base <sha>`.
