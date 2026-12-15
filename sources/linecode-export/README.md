# `linecode-export/`: Tokenexport aus `conversionTools` (txtLc), nicht normativ

Ein Linecode vor jedem Token, Schema und Sigle im Dateikopf, eine Datei je Korpustext
(`<SIGLE>.txt`). Geliefert von KZW am 15.12.2026 als `txtLc-export-666-2026-12-15.zip`,
Herkunft auf ihrem OneDrive: `MHDBDB/Softwareentwicklung/MHDBDB/conversionTools/out/texts/txtLc/`.

**Das ist ein späterer Datenbankexport, nicht die ursprüngliche Ingest-Vorlage.** Die
Vorlagen liegen in [`../linecode/`](../linecode/) und haben ein anderes Format (ein Linecode je
Zeile). Keine der 664 Dateien hier ist byte-gleich mit einer Datei dort. Wer wissen will, was
die Linecode-nach-TEI-Konversion verloren hat, liest zuerst die Vorlage, wo es eine gibt.

## Bestand

| | |
|---|---|
| Dateien | 664 von 666 im Paket, 142.356.010 Bytes |
| Zurückgehalten | `MAI`, `NEI`: KZW behält sie im README des Pakets einer eigenen Entscheidung vor. Von den neun `no-print`-Texten sind es die beiden ohne Quelldatei in `../linecode/` |
| Zeilenenden | jedes Zeilenende CRLF in allen 664 (Manifest-Spalte `crlf`), gehalten durch `linecode-export/** -text` in [`../.gitattributes`](../.gitattributes) |
| Siglen auch in `../linecode/` | 199 von 664, neu sind 465 |
| Manifest | [`../linecode-export-manifest.csv`](../linecode-export-manifest.csv): Datei, Sigle, Bytes, `sha256`, CRLF, ob die Sigle auch in `linecode-manifest.csv` steht, und drei Zahlen aus KZWs Abgleich: verschiedene Codes in der Quelle, im TEI und gemeinsam |

Die Zahlen gibt [`05-import-txtlc-export.py`](../../scripts/ingest/legacy-sources/05-import-txtlc-export.py)
beim Lauf aus. Das Skript prüft jede Datei gegen das SHA-256-Manifest im Paket und gegen KZWs
Bestandsaufnahme vom selben Tag und bricht bei jeder Abweichung ab.

## Was der Abgleich sagt und was nicht

Die drei Code-Spalten vergleichen Mengen: die numerischen Linecodes der Datei ohne führende
Nullen gegen die numerischen Kerne der Token-`@xml:id` im TEI. Gleiche Mengen beweisen keinen
gleichen Wortlaut und keine gleiche Reihenfolge, verschiedene Mengen keinen Fehler (spätere
Ergänzungen, geänderte Schemata, Lückenzeilen ohne Wort-ID). Bei BDK und MDE ist die Schnittmenge
leer, weil die Nummernformate sich unterscheiden. Das ist ein Prüfhinweis, kein Befund.

## Rechte

Wie bei [`../linecode/`](../README.md#rechte): Transkripte teils geschützter Editionen, deren
Volltext als annotiertes TEI ohnehin im öffentlichen Repo steht. Die sieben `no-print`-Texte,
deren Ingest-Vorlage seit #248 in `../linecode/` liegt (HUB1, HUB2, MML, MRL, MRS, MSB1, RLS),
sind hier mit aufgenommen. MAI und NEI, die beiden übrigen, warten auf KZWs Entscheidung.

**Nie bearbeiten.** Auch defekte Codes bleiben stehen.
