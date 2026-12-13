# Prüfpaket Weingrüße (#147)

Die Wörter der 18 Weingrüße-Zeugen in `ingest/bre/` haben maschinell drei Angaben bekommen: ein **Lemma** (welches Wort des Wörterbuchs ist das?), eine **Wortart** und eine **Bedeutung** (welche Bedeutung des Lemmas ist hier gemeint?). Wo das Lexikon nur eine Möglichkeit kennt, wurde sie ohne Prüfung übernommen. Wo es mehrere gibt, hat ein Sprachmodell (Claude Sonnet) am Satzzusammenhang entschieden und dazu angegeben, wie sicher es ist: `high`, `medium` oder `low`.

Dieses Paket enthält die Entscheidungen, bei denen ein Blick am meisten bringt: **alle** mit `low` und eine zufällige Auswahl von einem Fünftel der Entscheidungen mit `medium`. Was `high` ist, steht nicht darin. Wenn sich in der Auswahl viele Fehler finden, ist das ein Zeichen, dass auch die übrigen `medium`-Entscheidungen durchgesehen werden müssen.

## Die vier Dateien

| Datei | Zeilen | Was darin steht |
|---|---|---|
| `lemma.tsv` | 98 = 45 `low` + 53 von 262 `medium` | Lemma-Entscheidungen |
| `wortart.tsv` | 185 = 74 `low` + 111 von 554 `medium` | Wortart-Entscheidungen |
| `bedeutung.tsv` | 394 = 220 `low` + 174 von 870 `medium` | Bedeutungs-Entscheidungen |
| `lemma-verdacht.tsv` | 233 | Wörter, bei denen **keine** Bedeutung ihres Lemmas passte: Verdacht auf ein falsches Lemma |

Die Zahlen gibt `python -P -E scripts/ingest/bre/20-pruefpaket.py` aus. Eine Zeile kann für viele Wörter stehen (Spalte `belege`).

**`lemma-verdacht.tsv` ist die wichtigste Datei.** Wenn das Lexikon eine Schreibung nur unter einem einzigen Lemma kennt, hat die Maschine dieses Lemma ohne Blick auf den Satz gesetzt. Das geht schief, wenn dieselbe Schreibung hier ein anderes Wort ist: „dorffen“ steht im Lexikon unter *durfen* (dürfen), meint in den Weingrüßen aber Dörfer. Solche Fehler fallen erst auf, wenn keine Bedeutung des Lemmas passt. 190 der 233 Zeilen haben ihr Lemma auf diesem Weg bekommen (Spalte `sicherheit`: `Lemma: auto-single`). Hier bitte in `passt` eintragen, ob das **Lemma** stimmt, und in `korrektur` das richtige Lemma, wenn es eins gibt, sonst `kein Lemma`.

Die Dateien sind Tabellen (TSV, mit Tabulator getrennt). Sie lassen sich in Excel oder LibreOffice öffnen: Datei öffnen, Trennzeichen „Tabulator“, Zeichensatz UTF-8.

## Was in den Spalten steht

| Spalte | Bedeutung |
|---|---|
| `nr` | laufende Nummer, zum Verweisen in einer Rückmeldung |
| `art` | „einzelnes Wort“ oder „für alle N Belege dieser Form“: dann gilt die Entscheidung für jedes Vorkommen dieser Schreibung, gezeigt werden bis zu drei Beispiele |
| `wort` | die Wortform, wie sie im Zeugen steht |
| `zeuge`, `text` | Sigle des Zeugen und Titel des Weingrußes |
| `kontext` | fünf Wörter davor und danach, das Wort selbst in [eckigen Klammern], bei mehreren Beispielen durch ¶ getrennt |
| `zuweisung` | was die Maschine gewählt hat: Lemma mit Wortarten, Wortart, oder Bedeutung mit ihren Konzepten |
| `sicherheit` | `low` oder `medium` |
| `begruendung` | die Begründung des Modells, höchstens 15 Wörter |
| `andere_moeglichkeiten` | was das Lexikon sonst angeboten hätte |
| `belege` | für wie viele Wörter die Entscheidung gilt |
| `xml_id` | Kennung des Wortes in der TEI-Datei, zum Nachschlagen |
| `passt`, `korrektur`, `anmerkung` | **zum Ausfüllen** |

## Was zu tun ist

Je Zeile in der Spalte `passt` eintragen:

- `ja`: die Zuweisung stimmt.
- `nein`: sie stimmt nicht. In `korrektur` dann die richtige Wahl, wenn sie unter `andere_moeglichkeiten` steht (die Kennung genügt, etwa `lemma_1517` oder `PRO`). Steht sie dort nicht, weil dem Lexikon das richtige Wort fehlt, genügt ein Hinweis in `anmerkung`.
- `?`: nicht zu entscheiden.

Leere Zeilen gelten als nicht geprüft. Die ausgefüllte Datei bitte im Issue #147 anhängen oder zurückschicken. Ein Skript, das die Korrekturen einspielt, gibt es noch nicht, es entsteht mit den ersten Rückmeldungen.

## Prüfseite statt Tabelle

`pruefseite.html` ist dasselbe Paket zum Prüfen im Browser: herunterladen und lokal öffnen, Internet braucht es nur für die Links. Sie zeigt aus `lemma-verdacht.tsv` die **vorgesichteten** Zeilen (nächster Absatz) und aus `lemma.tsv`, `wortart.tsv` und `bedeutung.tsv` je eine **Stichprobe von 50 Zeilen**, geschichtet nach `low` und `medium` im Verhältnis der Datei und mit dem festen Zufallswert 147 gezogen; die Seite nennt bei jeder Stichprobe den Nenner. Je Zeile stehen der Vers mit dem Wort und die Nachbarverse aus der TEI-Datei, der maschinelle Vorschlag mit Begründung, die anderen Möglichkeiten, „ja“ / „nein“ / „? Nicht zu entscheiden“ und die Felder Korrektur und Anmerkung. Der Arbeitsstand bleibt im Browser; zurück kommt der **JSON-Export**, dessen Felder `passt`, `korrektur` und `anmerkung` den Spalten oben entsprechen (Format im Docstring von `scripts/ingest/bre/22-pruefseite.py`, das die Seite neu baut).

### Vorgesichtet: `vorschlaege-verdacht.tsv`

Zu jeder der 233 Zeilen von `lemma-verdacht.tsv` hat die Session am 26.11.2026 ein Urteil vorgeschlagen (Spalte `urteil`: `ja` = Lemma stimmt, `nein` = Lemma falsch, `?` = nicht zu entscheiden; `korrektur` = das passende Lexikonlemma, `notiz` = Grund in eigenen Worten). Grundlage waren der Kontext, das Lexikon und die Übersetzung der Druckausgabe (Hirzel-Druckfahnen, lokal, nicht im Repository). Das ist eine **Durchsicht der Session, keine Prüfung**: ein maschineller Vorschlag, der nicht bestätigt ist. Die Maschinenentscheidungen unter `../phase1/` bis `../phase3/` sind davon unberührt und sind ohne die Druckausgabe entstanden.

Verteilung: 146 `nein`, 61 `ja`, 26 `?`. Die Prüfseite zeigt alle 26 `?` und zur Kontrolle der Urteile je 12 Zeilen mit `nein` und mit `ja` (Zufallswert 147). Finden sich in den Kontrollzeilen Fehler, gelten die übrigen Urteile als unsicher. Offen sind bei den Urteilen die Zuordnung von „wer“ (das Lexikon hat das Pronomen nur als `lemma_5961 swer`, `lemma_7482 wer` ist dort ein Substantiv; die sechs Zeilen haben deshalb keine Korrektur) und die Frage, ob `lemma_702` oder `lemma_712` für „Bier“ gilt. Die Spalte `grundlage` sagt, woher das Urteil kommt: `Druck` (147 Zeilen), wenn sich der Vers der Übersetzung der Druckausgabe sicher zuordnen ließ (Wortvergleich des Kontexts mit dem Leittext, Ähnlichkeit mindestens 0,7), sonst `Kontext` (86 Zeilen, keine sichere Zuordnung, darunter 6 Zeilen aus Pseudo-Weingrüßen und Vorspruch, zu denen der Abgleich keinen Abschnitt fand). Jedes Urteil wurde auch nach dem Kontext gefällt, die Übersetzung kam nur dazu. Ein Einspielskript für angenommene Urteile gibt es noch nicht.

## Übernommene Lemma-Korrekturen: lemma-korrekturen.tsv

Am 26.11.2026 hat KZW 50 der 233 Verdachtsfälle auf der Prüfseite entschieden (24 Kontrollzeilen, alle gleich wie der Vorschlag der Session, dazu die 26 offenen). Danach hat sie die übrigen 183 Vorschläge der Session zur Übernahme freigegeben und im Chat sechs weitere Fälle (`wer`) und zwei (`quelen`) entschieden. `lemma-korrekturen.tsv` hält je Token (`xml_id`) das Altlemma, das neue Lemma und die Quelle fest: 347 Tokens (172 davon stehen in `lemma-verdacht.tsv`), davon 75 nach den Antworten von Silvan Wagner (28.11.2026, Abschnitt unten) und 78 Parallelstellen dazu (Quelle „Session, Parallelstelle zu Silvans Antwort“), 39 nach KZWs Entscheidung (23 Prüfseite, 8 Chat, 8 Tokens `gesprinc`), 2 nach ihrer Entscheidung vom 30.11.2026 (`mechstu`, `mechstü`), 120 nach dem freigegebenen Vorschlag der Session, 15 Nachkorrekturen der Session, 17 Parallelstellen (16 in B2, d4 und d6, eine in `BRE_OCT145`; 27.11.2026, Quelle „Session, Parallelstelle“) und eine Korrektur nach eigenem Urteil der Session (`BRE_MGQ495_8v_2_3`), alle 18 nicht von KZW freigegeben, für die die Freigabe nicht galt (siehe unten). `scripts/ingest/bre/24-lemma-korrektur.py` hat sie in die Zeugen übernommen. Bei der ersten Übernahme (155 Tokens, PR #745) fielen bei 107 Tokens `@pos` weg (`@ana` und `@corresp` waren bei diesen Tokens nicht gesetzt) und 20 Zeilen in `phase2/pos-patch.tsv` und 83 in `phase3/sense-patch.tsv`. Phase 2 und 3 sind für diese Tokens danach neu gelaufen (entschieden von der Session, `llm:claude-sonnet-5-5`, Zeilen in `phase2/pos-bulk.tsv`, `pos-patch.tsv`, `phase3/sense-bulk.tsv`, `sense-patch.tsv`); 14 Tokens ohne `@pos` und 10 ohne `@ana` bleiben (Hapaxe oder abstain). Nachkorrekturen der Session, bei der Durchsicht der Wortart und Bedeutung aufgefallen (Reviewer der Phase 2 und 3 hat die Paare gegen das Lexikon gelesen): `sannt` (nr 142, 143) stand zuerst unter `lemma_5107` (sant, Sand), richtig ist `lemma_18884` Sankt; `hayst` (nr 60) stand unter `lemma_18885` (heizen), richtig ist `lemma_2731` heiʒʒen; alle neun annotierten Belege von „an perg und an leiten/leyten“ (nr 81 und 33 bis 37 sowie drei weitere, die alle nicht in der Verdachtsliste standen, eines davon als Einsinn-Lemma liuten) standen unter `lemma_19575` (leite, Leitung), legen oder liuten, der Hang ist `lemma_3746` lîte (Reviewer, Lexikon geprüft). Dazu drei Parallelstellen korrigierter Verse in anderen Zeugen, die ebenfalls nicht in der Verdachtsliste standen: `BRE_D5_12_9_1` (nemen, jetzt name wie nr 106), `BRE_D2_0_315_8` (quâle, jetzt quellen wie nr 120 bis 122), `BRE_D3_8_15_0` (her, jetzt herre wie im Parallelvers von GEORG1508). Die Zeugen wurden einmalig mit `24 --tabelle` nachkorrigiert, die Tabelle im Repository trägt die Werte für einen Wiederaufbau ab Phase 1. `wer` als Pronomen steht im Korpus weit überwiegend unter `lemma_5961` (swer): 643 `<w>` mit `PRO IPA` in `tei/*.xml`, Zählung des Reviewers per lxml, so auch hier.

## Antworten von Silvan Wagner (Fragebogen, 28.11.2026)

Silvan Wagner hat alle 29 Karten des Fragebogens (`silvan-blatt.html`, gebaut mit `25-silvan-blatt.py`; 87 Belegstellen) beantwortet und die Datei zurückgeschickt (`silvan-antworten.json`). Bei 27 Karten wählt er ein Lemma aus den angebotenen Möglichkeiten. `26-silvan-antworten.py` hat seine Antworten als 75 Zeilen in `lemma-korrekturen.tsv` übernommen (Quelle „Silvan Wagner, Fragebogen 2026-11-28“); 11 Belege standen schon so (darunter alle neun `pencken`, die er unter banc bestätigt). Dieselben Formeln und Formen in anderen Zeugen hat die Session als 78 weitere Zeilen nachgezogen: „Frisch mir mein lebern“ (sechs Zeugen, vrischen), „ir drey bey einander seyt“ (vier, sîn) und die übrigen 68 Belege der Form `machstu` samt den Schreibungen `magstu` und `magst` in denselben Versen (machen + du, nach seiner Antwort zu `BRE_MGQ495_10r_9_1`; 45 standen unter magstu (lemma_8550) und 23 unter mügen (lemma_4240), 5 davon im selben Vers wie seine Karte, die übrigen in anderen Versen, aber mit „du machst“ gemeint; die Zuordnung unter machen ist seit 30.11.2026 für die Formen mit -u durch machtestu ersetzt, siehe unten). `BRE_MSCRM50_144v_13_1` („Gelobt seyt“) bleibt unentschieden. Damit sind die offenen Punkte `reucht` (rîchen), `denest` (dannoch), `bespreng` (gesprinc) und `leitten` (lîte) aus der Liste davor beantwortet.

Zwei Antworten waren keine Lemma-Kennung:
- `stel` (3 Belege): Silvan nennt „nachstellen“ und schreibt, das Verb sei im Lexer nicht belegt, „stellen“ passe als einzelnes Wort am besten. Umgesetzt als `lemma_5748` stellen.
- `moß` in `BRE_D1_7r_2_4`: Silvan meint „masse, stf.“ (Verweis auf DWB und Lexer). Dafür gibt es im Lexikon kein Lemma, das Token bleibt unter `lemma_11184` mâz, bis ein Lemma „masse“ angelegt ist (Entscheidung beim Team).

Entscheidung KZW vom 30.11.2026: die Form `machstu` (machen + du, Krasis) wird wie im übrigen Korpus unter `lemma_8551` machtestu geführt, nicht unter machen. Das betrifft 51 Tokens, 48 davon über Zeilen von `lemma-korrekturen.tsv` (45 Parallelstellen, Silvans Karte `machstu` und die beiden `mechstu`/`mechstü` in `BRE_HS5339A_113r_6_1` und `BRE_COD13711_27v_18_1`); `machstü` in `BRE_COD13711_24r_18_1` und `machestu` in `BRE_MSGER74_2v_7_1` und `_9_1` stehen schon in Phase 1 unter machtestu, PR #765 hatte sie auf machen gezogen, die Zeilen sind entfernt, Sense `lemma_8551_sense_6181` (bewirken, herstellen). Die 23 Belege `magst` (ohne -u) bleiben unter machen. Offene Hinweise aus der Durchsicht: `machstus` (`BRE_HS5339A_106r_5_1`, `BRE_MGQ2370_29r_17_1`, ohne Lemma); `dienst` in `BRE_D3_11_26_1` und `BRE_D5_11_22_1` („so dienst du mir zu tisch“) steht als Substantiv dienest, gemeint ist vermutlich das Verb dienen (kein Sense passt, Bedeutung bleibt offen). Die Fragen waren nach der Wortform gebaut: dieselbe Stelle in anderer Schreibung (zwei `bencken`, sieben weitere `mas`-Belege unter mâz) hat Silvan nicht gesehen.

Aufruf: `python -P -E scripts/ingest/bre/24-lemma-korrektur.py --trocken`. Ein zweiter Lauf bricht mit einem harten Fehler ab, weil das Altlemma nicht mehr dasteht.

### Vorschlagstabelle und Übernahme

`vorschlaege-verdacht.tsv` ist der eingefrorene Stand der Vorschläge der Session vom 26.11.2026 und wird nicht mehr verändert. Maßgeblich ist `lemma-korrekturen.tsv`. Je Verdachtsnummer verglichen (Spalte `korrektur` der Vorschläge gegen Spalte `neu` der Korrekturen, Skript im Scratchpad der Session, nicht im Repository) weichen 19 von 233 Nummern ab:

- Nachkorrekturen der Session, weil der Vorschlag nicht stimmte: nr 33 bis 37 und 81 (`lemma_19575` leite ist Leitung, der Hang ist `lemma_3746` lîte), nr 60 (`hayst`: `lemma_2731` heiʒʒen statt `lemma_18885` heizen), nr 142 und 143 (`sannt`: `lemma_18884` Sankt statt `lemma_5107` Sand).
- Entscheidungen von KZW, die einen Vorschlag ohne Lemma ergänzen: nr 103 (`lemma_11184` mâz), nr 123 und 124 (`lemma_20221` quellen), nr 212 bis 214 und 216 bis 218 (`wer` als Pronomen, `lemma_5961` swer).
- Kennung nachgetragen: nr 223 (Vorschlag nannte `wiʒʒen` ohne Kennung, `lemma_7672`).

Nr 15 und 16 (`denest`) und nr 70 und 71 (`reucht`) waren am 27.11.2026 noch offen und sind seit Silvans Fragebogen vom 28.11.2026 entschieden (`lemma_1077` dannoch und `lemma_4875` rîchen, siehe oben). Nr 156 bis 163 (`gespreng`, `gespring`) und `BRE_D6_7_20_6` (derselbe Vers, in d6 erst später annotiert) stehen seit dem 27.11.2026 unter dem neuen Lemma `lemma_79831` gesprinc (drei Bedeutungen, Konzepte wie bei brunne, ursprinc und Getränke; die Session hat sie angelegt, die Konzeptzuordnung ist kuratorisch und sollte ein Mensch ansehen).

## Was dieses Paket nicht zeigt

- Wörter, für die das Lexikon gar kein Lemma kennt. Sie stehen nach Häufigkeit sortiert in `../phase1/lemma-unmatched.tsv` und sind eine Liste für das Lexikonteam, keine Prüfaufgabe.
- Entscheidungen, bei denen das Modell keine der Möglichkeiten für richtig hielt (`abstain`). Diese Wörter haben die Angabe nicht bekommen, sie stehen in den Tabellen unter `../phase1/` bis `../phase3/`.
- Formen mit mehreren Möglichkeiten, die nur einmal vorkommen (Hapaxe): sie wurden bewusst nicht entschieden und haben die Angabe nicht.
- Wortarten, die das Lexikon für ein Lemma nicht vorsieht. Häufigster Fall: „zu“ als Gradwort („zu vil“) oder Verbteil („zu lauffen“) wäre ein Adverb, das Lemma *zuo* kannte aber nur Konjunktion und Präposition. Solche Wörter haben keine Wortart bekommen. Nachtrag 13.12.2026 (#789): *zuo* führt jetzt auch `ADV`, 120 der 150 Wörter haben es bekommen, 30 unsichere stehen ohne Wortart als Liste in #789.

Die Paralleltexte der anderen Zeugen stehen auf den Einzeltextseiten des [Brevitas-Wikis](https://wiki.brevitas.org/wiki/Dokumentation_Edition_Weingr%C3%BC%C3%9Fe). Die Druckfassung wurde für die maschinellen Entscheidungen nicht verwendet.

Erzeugt von `scripts/ingest/bre/20-pruefpaket.py` (fester Zufallswert 147, das Paket ist reproduzierbar).
