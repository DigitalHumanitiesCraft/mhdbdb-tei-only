# #27: „of“ unter dem Lemma *ob*, Prüfliste

Arbeitsnotiz zu #27, Stand 15.12.2026. **Kein Token ist geändert**, `tei/` und `lexicon.xml` bleiben, wie sie sind. Die Liste bereitet die Durchsicht vor, die der Kommentar vom 12.12.2026 in #27 (Befund 2) vor jedem CNJ-Durchgang verlangt: „Die Liste braucht eine Durchsicht, bevor ein Durchgang diese Wörter anfasst.“ Ob und wie der CNJ-Durchgang startet, ist die offene Frage vom 12.12. an KZW und wird hier nicht vorweggenommen.

## Was gezählt ist

Ein `<w>` in `tei/*.tei.xml` mit Text genau `of`, `@lemmaRef` genau `lexicon.xml#lemma_9329` (*ob*, Konjunktion) und `@pos` genau `CNJ`. Das zweite Lemma mit der Schreibung *ob*, `lemma_67820` (PRP), ist nicht gemeint.

```
python scripts/review/collect-27-of-ob.py <Ausgabeordner außerhalb des Repos>
Treffer: 106 in 17 Dateien
```

Am 15.12.2026 (Korpus auf `main` `a78ff3dea`) zwei Läufe, byte-identisch. Je Sigle: DJEM 37, NBU 16, ROT 10, AXK 9, EIL 8, MSV 4, TKR 4, PKP 3, PL1 3, MSG 2, MVL 2, PL2 2, VER 2, ADP 1, FR3 1, HZU2 1, VSN 1 (`zaehlung.txt` des Skripts). Das Lemma trägt mit `CNJ` noch weitere Schreibungen, die nicht in dieser Liste stehen (gezählt am selben Tag: zwölf neben `of`, am häufigsten `ob`). Als Nebeninfo zählt das Skript nur `ov` (3) und `op` (1).

Daneben liegt eine zweite Liste, `ohne-lemma.tsv`: die `<w>` mit Text genau `of`, die gar kein `@lemmaRef` tragen (oder ein leeres), am 15.12.2026 139 in 2 Dateien (MR2 103, BRW 36). Sie fallen nicht unter Befund 2 vom 12.12.2026 in #27, die Liste liegt nur bereit, es gibt dazu keine Vorschläge und keine Frage. Die beiden Texte sind zu großen Teilen nicht lemmatisiert (am selben Tag ohne `@lemmaRef`: MR2 15.776 von 51.728 `<w>`, BRW 4.391 von 12.541). Ein Durchgang über diese 139 gehört deshalb eher zur Lemmatisierung dieser Texte als zu #27.

## Dateien

| Datei | Inhalt | Herkunft |
|---|---|---|
| `belege.tsv` | 106 Belege: Sigle, xml:id, Stelle (Kette der `@n` von `div`, `lg`, `l`, `p`, `ab`, `item`, in Prosa dazu das letzte `<lb n>`), acht Wörter Kontext links und rechts, leere Spalten `entscheidung` und `anmerkung` | mechanisch, `scripts/review/collect-27-of-ob.py`, bewusst hierher kopiert |
| `ohne-lemma.tsv` | 139 `<w>` mit Text `of` ohne `@lemmaRef`: gleiche Spalten wie `belege.tsv`, dazu `pos` nach `wort` (bei allen 139 leer), leere Spalten `entscheidung` und `anmerkung` | mechanisch, `scripts/review/collect-27-of-ob.py` im selben Lauf, bewusst hierher kopiert. Keine Vorschläge |
| `vorschlaege.tsv` | je Beleg ein Lesungsvorschlag mit Sicherheit und Begründung | **maschinell vorbereitet (Sprachmodell, 15.12.2026), nicht geprüft. KZW entscheidet.** |

`vorschlag` in `vorschlaege.tsv`:

| Wert | heißt | Anzahl |
|---|---|--:|
| `ûf` | Präposition oder Adverb *ûf* („auf“), also falsches Lemma | 59 |
| `ob` | Konjunktion *ob*, Lemma stimmt | 28 |
| `oder` | disjunktives *oder* (ripuarisch, mittelniederländisch „of“), Lemma wäre `lemma_4470` | 13 |
| `ab` | mittelniederländisch „of“ = *ab(e)* | 1 |
| `offen` | nicht entscheidbar: Latein (ADP), verderbte oder abgekürzte Stellen, mehrdeutige Formeln | 5 |

Die Begründungen stützen sich auf Satzbau und auf die Schreibsprache des Textes, etwa: DJEM schreibt die Konjunktion sonst „ob“ und *ûf* fast nur „of“, NBU schreibt *ûf* „vp“, ROT schreibt *ûf* „vf/uf/up“. Diese Zählungen hat das Modell gemacht. Nachgesehen ist nur der Kontext von drei Belegen in `belege.tsv` (`DJEM_170205_2`, `ROT_43680_0`, `NBU_443330_4`), sie stützen den jeweiligen Vorschlag.

## Was danach kommt

Entscheidet KZW die Belege, ändert ein eigener Batch Lemma und Wortart nur an den entschiedenen Stellen, mit Data-Change-Lifecycle (`docs/DATA-MODEL.md`). Bis dahin bleibt jedes „of“ an *ob* und `CNJ`.
