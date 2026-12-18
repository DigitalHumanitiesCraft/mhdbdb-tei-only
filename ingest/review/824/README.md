# Parallelstellen mit verschiedenem Lemma (#824)

Auftrag aus [#824](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/824): Wo dieselbe Wortfolge in zwei Texten steht und ein Wort darin verschiedene Lemmata trägt, ist oft eines davon falsch. Die Fehler liegen meist an gleich geschriebenen Wörtern: die Form hängt in einem ganzen Text am falschen von beiden.

## Dateien

| Datei | Inhalt |
|---|---|
| `lemma-korrekturen-2026-12-18.tsv` | 2.533 korrigierte Wörter in 152 Texten, 250 verschiedene Paare aus altem und neuem Lemma. Spalten: `xml_id`, Form, altes und neues Lemma, Wortart, Kontext, Grund |
| `lemma-offen-2026-12-18.tsv` | 208 Wörter, bei denen die Korrektur nicht eindeutig ist. Am Korpus unverändert, mit einer Frage je Zeile. Die Spalte `antwort` ist leer und für KZW |
| `lemma-andere-issues-2026-12-18.tsv` | 64 Wörter, die beim Lesen auffielen, aber zu einem eigenen Issue gehören: GSP (#139) 35, *minne* (#216) 14, *stat* (#371) 6, Weingrüße (#788) 9. Am Korpus unverändert |

## Verfahren

1. `scripts/review/parallelstellen-824.py` sucht gleiche Wortfolgen aus verschiedenen Texten, in denen ein Wort verschiedene Lemmata hat, hier mit zwei Wörtern davor und danach (`--fenster 2`, 858 Wortfolgen). Die Parallele zeigt, wo zu lesen ist, sie entscheidet nicht.
2. Jede dieser Wortfolgen ist am Kontext gelesen (Claude Opus 5.5, Vorschläge aus Subagenten, jede Korrektur von der Session gegengelesen), mit den Bedeutungen in `lexicon.xml`.
3. Wo eine Form in einem Text systematisch falsch hängt, sind auch ihre übrigen Stellen unter demselben Lemma gelesen. Daher stammt der größere Teil der Liste: Nur 561 der 2.533 Wörter standen im Suchergebnis selbst.
4. Korrigiert ist nur, was eindeutig ist (Regel in `CLAUDE.md`, Abschnitt „Asking“). Alles andere steht in der offenen Liste oder, wenn es zu einem eigenen Issue gehört, in der dritten Datei.
5. `scripts/review/korrigiere-lemmata-824.py` trägt die Liste ein: `@lemmaRef`, `@pos`, `@corresp` und, wenn das neue Lemma nur eine Bedeutung hat, `@ana`. Sonst entfällt `@ana`, weil die alte Bedeutung zum alten Lemma gehörte.

Kein Mensch hat die Korrekturen geprüft.

## Die größten Gruppen

| Form | stand unter | steht jetzt unter | Wörter |
|---|---|---|---:|
| *rat* (Rat) | *rat* (Rad) `lemma_4813` | *rât* `lemma_4786` | 723 |
| *lougen* (Leugnen) | *liegen* `lemma_3758` | *lougenen* `lemma_3862` | 209 |
| *wis* | *wesen* `lemma_7505` | *wîse* `lemma_7538` (Weise), *wîs* `lemma_7537` (weise) | 244 |
| *wiz* (weiß) | *wiʒʒen* `lemma_7672` | *wîʒ* `lemma_7549` | 137 |
| *daz* | *dâz* (dâ ez) `lemma_14087` | *daz* `lemma_1097` | 102 |
| *kume* (kaum) | *komen* `lemma_3400` | `lemma_3494` | 98 |
| *gestift* (gestiftet) | Nomen `lemma_2256` | *stiften* `lemma_5771` | 90 |
| *gabe* (Gabe) | *geben* `lemma_1961` | `lemma_1839` | 84 |

## Nicht geprüft

- Die Suche mit nur einem Wort davor und danach (`--fenster 1`) findet 3.862 Wortfolgen. Sie sind nicht durchgelesen.
- Fassungen desselben Werks (FD und FDS, NEI und NEIC, WRB und WRW, NBB, NLA, NLB und NLC) sind nicht eigens Zeile für Zeile verglichen.
- Drei Formen sind nur in einem Teil der Texte nachgelesen: *kume* in FDS, FBS, FLD, EKL, REN und TR, *nit* in FDS, FBS, FLD, NBB, NLA, REN und TR, *wan* in FDS, FLD und FBS.

## Nicht angefasst

- Formen mit eigenem Issue: #139 (Rest von GSP), #216, #371, #460, #461, #492, #560, #788, #797, dazu die Weingrüße (`BRE_*`).
- Wörter ohne Lemma.
- Ansatzfragen, die viele Stellen zugleich betreffen, etwa *sine* unter `lemma_8699`. Sie stehen mit Beispielen in der offenen Liste.
