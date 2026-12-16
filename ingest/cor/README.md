# CoReMA-Pilot (COR): Stufe 0 und Phase 1

Artefakte der Stufe 0 und der Lemmatisierung für den CoReMA-Pilot aus Issue [#139](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/139): Bs1, GR1, M11 und W1. Wie sie entstehen, was Platzhalter ist und was entschieden und offen ist, steht in [`scripts/ingest/cor/README.md`](../../scripts/ingest/cor/README.md).

| Datei | Inhalt | Erzeugt von |
|---|---|---|
| `COR_BS1.tei.xml` | Basel, UB Basel, AN V 12 (Kochbuch des Meister Hans), mit `@lemmaRef` an 23 809 von 24 031 `<w>` | `01-convert-corema-to-mhdbdb.py --buch bs1`, dann `10-lemma.py` |
| `COR_GR1.tei.xml` | Graz, Universitätsbibliothek, Ms. 1609 (Mondseer Koch- und Haushaltsbuch), mit `@lemmaRef` an 24 075 von 24 300 `<w>` | `--buch gr1`, dann `10-lemma.py` |
| `COR_M11.tei.xml` | München, Universitätsbibl., Cim. 4 (Hausbuch Michaels de Leone), mit `@lemmaRef` an 8 038 von 8 048 `<w>` | `--buch m11`, dann `10-lemma.py` |
| `COR_W1.tei.xml` | Wien, Österr. Nationalbibl., Cod. 2897, mit `@lemmaRef` an 18 500 von 18 729 `<w>` | `--buch w1`, dann `10-lemma.py` |
| `COR_<BUCH>.annotationen.tsv` | die semantische Auszeichnung der Quelle (Zutaten, Werkzeuge, Gerichte, Handlungsanweisungen u. a.) mit Q-IDs, verankert an den `xml:id` der Wörter | dasselbe Skript |
| `GSP-korrekturen-2026-12-16.tsv` | 143 korrigierte Lemmata in `tei/GSP.tei.xml`, je Zeile alt, neu, Kontext und Grund | von Hand entschieden nach dem Vergleich mit `COR_M11`, kein Skript liest die Datei |
| `phase1/COR_<BUCH>.lemma-*.tsv` | `pending` (mehrdeutige Wörter mit Kandidaten und Entscheidung), `bulk` (Entscheidung je Form), `patch` (je Wort), `unmatched` (ohne Treffer), `auto` (Prüfung der automatischen Treffer), `ohne` (Entscheidung je Form ohne Treffer), `korrektur` (Korrekturen, gehen vor) und `pruefpaket` (entschiedene Wörter ohne Lemma und unsichere Entscheidungen, für die Prüfung durch einen Menschen), nur M11: `abweichungen-GSP` (Unterschiede zu den Lemmata von GSP vor der Korrektur) | `10-lemma.py` |
| `quellen.tsv` | Je Buch Signatur, Datierung, PID, Pfad, Größe und sha256 der gelesenen Quelldatei, Wort- und Satzzeichenzahl | `--buch alle` |

| Buch | Dateien | `<w>` | `<pc>` | `<div>` (recipe + section) | `<pb>` | Zeilen in `annotationen.tsv` | valide gegen `schema/mhdbdb.rng` |
|---|---:|---:|---:|---:|---:|---:|---|
| COR_BS1 | 1 | 24 031 | 627 | 306 (269 + 37) | 183 | 7 621 | ja |
| COR_GR1 | 1 | 24 300 | 111 | 284 (254 + 30) | 154 | 7 750 | ja |
| COR_M11 | 1 | 8 048 | 666 | 101 (98 + 3) | 20 | 2 771 | ja |
| COR_W1 | 1 | 18 729 | 24 | 278 (263 + 15) | 58 | 6 493 | ja |
| zusammen | 4 | 75 108 | 1 428 | 969 (884 + 85) | 415 | 24 635 | 4 von 4 |

Stand 2026-12-16 (Quelle: corema `04835312`), gemessen mit `01-convert-corema-to-mhdbdb.py --buch alle --trocken`. Die Quelle stammt aus dem lokalen CoReMA-Datenrepository, das sich laufend ändert, `quellen.tsv` nennt die gelesenen Stände.

Die Textdaten stehen unter CC BY 4.0 (CoReMA, ZIM-ACDH Universität Graz, hg. von Helmut W. Klug, Transkription Astrid Böhm laut Quelle, der Förderhinweis steht im Header).

Die TEI-Dateien bleiben hier und nicht in `tei/`, solange sie nicht fertig annotiert sind und die Header einen Platzhalter für das Werk tragen (`work_TBD`). Gründe und Umzugsschritte wie bei [BRE](../bre/README.md) und [ARI](../ari/README.md).
