# Meißnisches Küchenbuch (MEK): Stufe 0, Entwurf

Ergebnis der Stufe 0 zu [#803](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/803). **Kein Korpustext:** kein Index und keine Suche liest diese Dateien. Wie sie entstehen und was offen ist, steht in [`scripts/ingest/mek/README.md`](../../scripts/ingest/mek/README.md).

| Datei | Inhalt |
|---|---|
| `MEK.tei.xml` | 171 Einträge (132 Hauptkochbuch, 39 Nachträge), 12.894 `<w>`, 1.211 `<pc>`, 1.924 `<lb>`, 115 `<pb>`. Werk, Person und Gattung sind Platzhalter |
| `umbrueche.tsv` | 99 Zeilenwechsel mitten im Wort: `wort` (xml:id), `stelle` (Zeichen vor der Trennung), `vor`, `zeichen` (Trennzeichen der Quelle, einmal mit `[?]` davor), `nach` |
| `seiten.tsv` | 115 Blattseiten: `seite`, `eintrag` (ID der Quelle), `token` (erstes Wort der Seite oder das Wort, in dem sie beginnt), `stelle` (Zeichen vor dem Wechsel, 0 außerhalb eines Worts), `facs` (Seitenbild bei fyndling) |
| `eintraege.tsv` | 171 Einträge: `n`, `quelle` (ID der Quelle), `teil`, `blatt` (Beginn), `einzeln_geprueft` (Angabe des Bearbeiters), `art_vorschlag` (bei den Nachträgen Vorschlag von Claude, ungeprüft) |

Alle Zahlen gibt `02-pruefen.py` oder `01-convert-fyndling-to-mhdbdb.py` aus.
