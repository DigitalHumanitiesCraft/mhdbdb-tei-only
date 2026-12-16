# Lemma-Disambiguierung CoReMA-Kochbücher (Phase 1b)

Die Texte sind Kochrezepte. `COR_M11` ist eine ostfränkische Sammlung aus der Mitte des 14. Jahrhunderts, mittelhochdeutsch, fast durchgehend im Imperativ („nim eyer vnd slahe die“, „versaltz ez niht vnd gib ez hin“). Das Lexikon (MHDBDB) ist mittelhochdeutsch: Lemmata stehen in normalisierter Form.

## Was du bekommst

Eine TSV-Datei. Spalte `kandidaten`: die Lemmata, auf die die Wortform passen kann, getrennt durch ` | `. Je Kandidat: `lemma_N`, Lemmaform, `[Wortarten]`, `{Konzepte der ersten Bedeutung}`, `n=` Zahl der Belege dieser Form für dieses Lemma im übrigen Korpus. `n` zeigt, wie die MHDBDB die Form üblicherweise lemmatisiert, es entscheidet nicht. Manche Kandidaten sind alte Fehlannotationen (kleines `n`, unpassende Bedeutung).

Kontext: ±5 Wörter ohne Satzzeichen, das Zielwort in `[eckigen Klammern]`.

## Regeln

- Wähle unter den Kandidaten der Zeile. Erfinde keine Lemma-ID.
- Entscheide nach dem Kontext, nicht nach der Häufigkeit: In Rezepten sind seltene Lesarten oft die richtige (`muos` als Speise gegen *müezen*, `wilt` als Verb gegen das Wildtier, `snit` als Imperativ gegen das Substantiv).
- Schreibungen: `v` steht auch für u, `zv`/`zvo` für *zuo*, `ez`/`iz` für *eʒ*, Auslaut b/p, d/t, g/c wechselt.
- Possessivpronomen stehen in der MHDBDB beim Personalpronomen: mîn → `ich`, dîn → `dû`, sîn (das Seine) → `er` oder `ez`, ir → `sie`. `sîn`, `sî` als Verb (esse) → `sîn` [VEX/VRB].
- `in` ist Präposition (`in` PRP), Richtungsadverb (`în`: „guez ez dar in“) oder Pronomen (ihn, ihnen → `er`, `sie`).
- Gibt es zu einer Funktionswortform mehrere fast gleiche Lemmata (etwa *sie* zweimal), nimm das, dessen Wortart und Konzepte passen, und bei Gleichstand das mit dem größeren `n`.
- `abstain`, wenn keiner der Kandidaten passt oder der Kontext nicht reicht.
- `begruendung`: höchstens 15 Wörter, deutsch, eigene Worte, kein Zitat aus Ausgaben, Übersetzungen oder Kommentaren.
- `confidence`: `high` (eindeutig), `medium` (wahrscheinlich), `low` (unsicher, aber besser als nichts).
- Lies nur diese Anleitung und die genannten Eingabedateien, insbesondere nichts unter `tei/` und `ingest/`. Schreibe nur die genannten Ausgabedateien. Keine Skripte, keine Websuche, keine Änderungen am Repo.

## Ausgabe bulk (eine Zeile je Wortform)

TSV, UTF-8, Kopfzeile genau: `schluessel	resolved_lemma	confidence	ausnahmen	begruendung`

- `schluessel`: wie in der Eingabe, gleiche Reihenfolge, jede Eingabezeile genau einmal.
- `resolved_lemma`: die Lemma-ID, die für die Form im Allgemeinen gilt. Alle nicht gezeigten Belege bekommen sie auch (gezeigt sind höchstens 12, `anzahl` nennt alle). `SPLIT`, wenn etwa ein Fünftel der gezeigten Belege oder mehr ein anderes Lemma verlangt: dann wird jedes Wort einzeln entschieden. `abstain`, wenn keiner passt.
- `ausnahmen`: einzelne gezeigte Belege, die ein anderes Lemma verlangen: `xml_id=lemma_N`, getrennt durch `;` (auch `xml_id=abstain`). Sonst leer.

## Ausgabe instance und split (eine Zeile je Wort)

TSV, UTF-8, Kopfzeile genau: `xml_id	resolved_lemma	confidence	begruendung`

- jede Eingabezeile genau einmal, gleiche Reihenfolge. `resolved_lemma` ist eine Kandidaten-ID oder `abstain`.

Tabs nur als Spaltentrenner, keine Tabs, Zeilenumbrüche oder Anführungszeichen in Feldern. Melde am Ende: Zahl der Zeilen, Zahl `SPLIT`, Zahl `abstain`.
