# Parallelstellen mit verschiedenem Lemma (#824)

Auftrag aus [#824](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/824): Wo dieselbe Wortfolge in zwei Texten steht und ein Wort darin verschiedene Lemmata trägt, ist oft eines davon falsch. Die Fehler liegen meist an gleich geschriebenen Wörtern: die Form hängt in einem ganzen Text am falschen von beiden.

## Dateien

| Datei | Inhalt |
|---|---|
| `lemma-korrekturen-2026-12-18.tsv` | 2.533 korrigierte Wörter in 152 Texten, 250 verschiedene Paare aus altem und neuem Lemma. Spalten: `xml_id`, Form, altes und neues Lemma, Wortart, Kontext, Grund |
| `lemma-offen-2026-12-18.tsv` | 208 Wörter, bei denen die Korrektur nicht eindeutig ist. Am Korpus unverändert, mit einer Frage je Zeile. Die Spalte `antwort` ist leer und für KZW |
| `lemma-andere-issues-2026-12-18.tsv` | 64 Wörter, die beim Lesen auffielen, aber zu einem eigenen Issue gehören: GSP (#139) 35, *minne* (#216) 14, *stat* (#371) 6, Weingrüße (#788) 9. Am Korpus unverändert |
| `lemma-korrekturen-2026-12-23.tsv` | zweite Lesung, engeres Fenster: 1.832 korrigierte Wörter in 249 Texten, 442 verschiedene Paare aus altem und neuem Lemma. Spalten wie oben |
| `lemma-offen-2026-12-23.tsv` | zweite Lesung: 143 Wörter mit einer Frage je Zeile, am Korpus unverändert. 41 davon sind *in* unter der Präposition `lemma_3028`, meist in *dar in*. Was schon in `lemma-offen-2026-12-18.tsv` steht, ist hier nicht wiederholt |
| `lemma-andere-issues-2026-12-23.tsv` | zweite Lesung: 4 Wörter aus den CoReMA-Büchern (#139), am Korpus unverändert |
| `lemma-rest-2026-12-23.tsv` | was nach der zweiten Lesung übrig ist: 236 Gruppen aus Text, Form und altem Lemma, in denen mindestens zwei Wörter korrigiert sind und weitere unter demselben alten Lemma stehen (Spalte `uebrig`, zusammen 37.658, bis auf wenige ungelesen). Eine Leseliste, keine Fehlerzahl: Die meisten dieser Wörter können richtig sein |

## Verfahren der ersten Lesung (18.12.2026)

1. `scripts/review/parallelstellen-824.py` sucht gleiche Wortfolgen aus verschiedenen Texten, in denen ein Wort verschiedene Lemmata hat, hier mit zwei Wörtern davor und danach (`--fenster 2`, 858 Wortfolgen). Die Parallele zeigt, wo zu lesen ist, sie entscheidet nicht.
2. Jede dieser Wortfolgen ist am Kontext gelesen (Claude Opus 5.5, Vorschläge aus Subagenten, jede Korrektur von der Session gegengelesen), mit den Bedeutungen in `lexicon.xml`.
3. Wo eine Form in einem Text systematisch falsch hängt, sind auch ihre übrigen Stellen unter demselben Lemma gelesen. Daher stammt der größere Teil der Liste: Nur 561 der 2.533 Wörter standen im Suchergebnis selbst.
4. Korrigiert ist nur, was eindeutig ist (Regel in `CLAUDE.md`, Abschnitt „Asking“). Alles andere steht in der offenen Liste oder, wenn es zu einem eigenen Issue gehört, in der dritten Datei.
5. `scripts/review/korrigiere-lemmata-824.py` trägt die Liste ein: `@lemmaRef`, `@pos`, `@corresp` und, wenn das neue Lemma nur eine Bedeutung hat, `@ana`. Sonst entfällt `@ana`, weil die alte Bedeutung zum alten Lemma gehörte.

Kein Mensch hat die Korrekturen geprüft.

## Verfahren der zweiten Lesung (23.12.2026)

1. Dieselbe Suche mit einem Wort davor und danach (`--fenster 1`) gab am Korpus nach der ersten Lesung 3.257 Wortfolgen.
2. Vor dem Lesen abgezogen sind Wörter aus der offenen Liste und der Liste der anderen Issues vom 18.12., GSP und die Weingrüße, *sine* unter `lemma_8699`, *stat* (#371, nur *stat* `lemma_5732` gegen *stân* `lemma_5710`) und die Lemmata aus #216, #460, #461 und #560. Es blieben 3.558 Stellen, jede mit einer Vergleichsstelle aus einem anderen Text. Der Abzug dieser beiden Listen galt nicht für die Vergleichsstellen: 19 von ihnen lagen schon in der offenen Liste. Sie bleiben dort und sind weder korrigiert noch neu gefragt.
3. Alle 3.558 sind am Kontext gelesen (Claude Opus 5.6, Vorschläge aus Subagenten, jede Korrektur von der Session gegengelesen). Falsch waren 1.140 der 3.558 Stellen (32 %) und 692 weitere Vergleichsstellen. In 2.117 der 3.558 Paare ist mindestens eine Seite korrigiert, in den übrigen heißt derselbe Wortlaut Verschiedenes oder die Stelle ist offen.
4. Korrigiert ist nur, was am Satz eindeutig ist, und nur das gelesene Wort selbst. Anders als bei der ersten Lesung sind die übrigen Stellen derselben Form im selben Text nicht nachgelesen. Sie stehen gezählt in `lemma-rest-2026-12-23.tsv`.
5. Eingetragen mit demselben Skript, `--verfahren "Vergleich gleicher Wortfolgen"`.

Auch diese Korrekturen hat kein Mensch geprüft.

## Die größten Gruppen der ersten Lesung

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

## Die größten Gruppen der zweiten Lesung

| Form | stand unter | steht jetzt unter | Wörter |
|---|---|---|---:|
| *sî* (sie) | *sîn* `lemma_5432` | *sie* `lemma_56116` (152, Femininum Singular), `lemma_5454` (76, Plural) | 228 |
| *strite* (Streit) | *strîten* `lemma_5818` | *strît* `lemma_5815` | 82 |
| *wart* (wurde) | *wesen* `lemma_7505` | *werden* `lemma_7489` | 50 |
| *an* (ohne) | *an* `lemma_199` | *âne* `lemma_13` | 50 |
| *wan* (Zweifel, Erwartung) | *wan* `lemma_7385` | *wân* `lemma_7336` | 41 |
| *hant* (haben) | *hant* `lemma_2640` | *haben* `lemma_2598` | 40 |

## Nicht geprüft

- **Das Pronomen *sî* unter dem Verb *sîn*.** Die Form steht im ganzen Korpus rund 9.000-mal unter `lemma_5432`, in vielen Texten (VIR, IW, WUT, FD, FLO) offenbar durchgehend, darunter echte Konjunktive („sei“). Das ist Stelle für Stelle zu lesen und ein eigenes Arbeitspaket.
- Die übrigen Gruppen in `lemma-rest-2026-12-23.tsv`.
- Fassungen desselben Werks (FD und FDS, NEI und NEIC, WRB und WRW, NBB, NLA, NLB und NLC) sind nicht eigens Zeile für Zeile verglichen.
- Drei Formen sind nur in einem Teil der Texte nachgelesen: *kume* in FDS, FBS, FLD, EKL, REN und TR, *nit* in FDS, FBS, FLD, NBB, NLA, REN und TR, *wan* in FDS, FLD und FBS.

## Nicht angefasst

- Formen mit eigenem Issue: #139 (Rest von GSP), #216, #371, #460, #461, #492, #560, #788, #797, dazu die Weingrüße (`BRE_*`). Eine Ausnahme ist `TRU_90700_5` *stat* („Ufer“): Das Wort steht jetzt unter `lemma_5712`, wie in #371 für diese Bedeutung entschieden.
- Wörter ohne Lemma.
- Ansatzfragen, die viele Stellen zugleich betreffen, etwa *sine* unter `lemma_8699`. Sie stehen mit Beispielen in der offenen Liste.
