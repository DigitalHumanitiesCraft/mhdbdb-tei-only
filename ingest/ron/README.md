# Rontzier (RON): Stufe 0, Entwurf

Ergebnis der Stufe 0 zu [#730](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/730). **Kein Korpustext:** kein Index und keine Suche liest diese Dateien. Wie sie entstehen und was offen ist, steht in [`scripts/ingest/ron/README.md`](../../scripts/ingest/ron/README.md).

| Datei | Inhalt |
|---|---|
| `RON.tei.xml` | 2.636 Rezepte, 85.628 `<w>`, 17.595 `<pc>`, 12.435 `<lb>`, 542 `<pb>`. Werk, Person und Gattung sind Platzhalter |
| `umbrueche.tsv` | 2.659 Zeilenwechsel mitten im Wort: `wort` (xml:id), `stelle` (Zeichen vor der Trennung), `vor`, `nach`. Die Quelle hat 2.660 `<lb break="no"/>`, eines davon steht vor einer Virgel („Fiſch/ alß Hecht“) und trennt kein Wort |
| `seiten.tsv` | 542 Seiten: `seite`, `rezept` (ID der Quelle), `token` (erstes Wort der Seite oder das Wort, in dem sie beginnt), `stelle` (Zeichen vor dem Wechsel, 0 außerhalb eines Worts), `facs` (Seitenbild bei fyndling, leer bei 531, 532, 535 und 536) |

Alle Zahlen gibt `02-pruefen.py` oder `01-convert-fyndling-to-mhdbdb.py` aus.
