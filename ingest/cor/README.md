# CoReMA-Pilot (COR): Stufe 0 und Phase 1

Artefakte der Stufe 0 und der Lemmatisierung für den CoReMA-Pilot aus Issue [#139](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/139): Bs1, GR1, M11 und W1. Die TEI-Dateien selbst liegen seit dem 17.12.2026 in `tei/`. Wie alles entsteht und was entschieden und offen ist, steht in [`scripts/ingest/cor/README.md`](../../scripts/ingest/cor/README.md).

| Datei | Inhalt | Erzeugt von |
|---|---|---|
| `../../tei/COR_BS1.tei.xml` | Basel, UB Basel, AN V 12 (Kochbuch des Meister Hans), mit `@lemmaRef` an 23 905 von 24 031 `<w>` | `01-convert-corema-to-mhdbdb.py --buch bs1`, dann `10-lemma.py`, `11-corresp.py`, `12-sense.py` und `13-sense-kontext.py` |
| `../../tei/COR_GR1.tei.xml` | Graz, Universitätsbibliothek, Ms. 1609 (Mondseer Koch- und Haushaltsbuch), mit `@lemmaRef` an 24 153 von 24 300 `<w>` | `--buch gr1`, dann `10-lemma.py`, `11-corresp.py`, `12-sense.py` und `13-sense-kontext.py` |
| `../../tei/COR_M11.tei.xml` | München, Universitätsbibl., Cim. 4 (Hausbuch Michaels de Leone), mit `@lemmaRef` an 8 038 von 8 048 `<w>` | `--buch m11`, dann `10-lemma.py`, `11-corresp.py`, `12-sense.py` und `13-sense-kontext.py` |
| `../../tei/COR_W1.tei.xml` | Wien, Österr. Nationalbibl., Cod. 2897, mit `@lemmaRef` an 18 606 von 18 729 `<w>` | `--buch w1`, dann `10-lemma.py`, `11-corresp.py`, `12-sense.py` und `13-sense-kontext.py` |
| `COR_<BUCH>.annotationen.tsv` | die semantische Auszeichnung der Quelle (Zutaten, Werkzeuge, Gerichte, Handlungsanweisungen u. a.) mit Q-IDs, verankert an den `xml:id` der Wörter | dasselbe Skript |
| `GSP-korrekturen-2026-12-16.tsv` | 143 korrigierte Lemmata in `tei/GSP.tei.xml`, je Zeile alt, neu, Kontext und Grund | von Hand entschieden nach dem Vergleich mit `COR_M11`, kein Skript liest die Datei |
| `kochbuecher-korrekturen-2026-12-17.tsv` | 769 korrigierte Lemmata in 16 älteren Kochbüchern, Spalten wie bei GSP | von Hand entschieden nach dem Vergleich der Parallelrezepte, kein Skript liest die Datei |
| `kochbuecher-offen-2026-12-17.tsv` | 11 unsichere Stellen in denselben Texten mit Frage und leerer Spalte `antwort` | ebenso |
| `phase1/COR_<BUCH>.lemma-*.tsv` | `pending` (mehrdeutige Wörter mit Kandidaten und Entscheidung), `bulk` (Entscheidung je Form), `patch` (je Wort), `unmatched` (ohne Treffer), `auto` (Prüfung der automatischen Treffer), `ohne` (Entscheidung je Form ohne Treffer), `korrektur` (Korrekturen, gehen vor) und `pruefpaket` (entschiedene Wörter ohne Lemma und unsichere Entscheidungen, für die Prüfung durch einen Menschen), nur M11: `abweichungen-GSP` (Unterschiede zu den Lemmata von GSP vor der Korrektur) | `10-lemma.py` |
| `phase3/COR_M11.sense*.tsv`, `phase3/COR_W1.sense*.tsv`, `phase3/COR_BS1.sense*.tsv`, `phase3/COR_GR1.sense*.tsv` | `sense` (die Antwort des Sprachmodells je Wort, unverändert, bei M11 mit einer Zeile vom 23.12.2026) und `sense-korrektur` (Korrekturen, gehen vor) | `13-sense-kontext.py uebernehmen`, die Korrekturen nach der Durchsicht vom 21.12.2026 |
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

Die maschinell gesetzten Lemmata sind nicht von Menschen geprüft. Die Prüfpakete mit den unsicheren Wörtern liegen bei KZW, ihre Antworten kommen als Zeilen in die Korrekturdateien und von dort nach `tei/`.
