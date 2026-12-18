---
layout: post
title: "Welches Sprachmodell taggt Mittelhochdeutsch am besten? Ein ReM-v2.1-Benchmark zu Modellwahl, Kontextlänge und Thinking-Tiefe"
author: "Christian Steiner"
date: 2026-12-18
published: false

# Spezifische Metadaten für diesen Post
citation:
  type: "blog-post"
  container-title: "Digital Humanities Craft"
  URL: "https://dhcraft.org/excellence/blog/MHD-POS-Benchmark"
  language: "de"
  abstract: "Wie gut annotieren aktuelle Sprachmodelle historische Sprachstufen des Deutschen ohne Spezialtraining? In zwölf kontrollierten Durchläufen auf 7.531 handannotierten Tokens aus dem Referenzkorpus Mittelhochdeutsch (ReM v2.1) vergleichen wir neun konkrete Modellkonfigurationen (darunter gemini-4-carbon-low, gemini-4-neon-medium, gpt-6.3-astra, gpt-6.2-sol, claude-fable-5-2 und claude-opus-5-5-high). Im Volltext-Kontext erreicht gemini-4-carbon-low 92,46 % Genauigkeit (95,31 % ohne einen bekannten HiTS-zu-MHDBDB-Mapping-Konflikt), während hohes Thinking auf diplomatischer Schreibung in Timeouts läuft. Zugleich zeigen wir, warum isolierte CLI-Harnesses und feste Chunk-Größen Grundvoraussetzung für belastbare LLM-Benchmarks in den Digital Humanities sind."

dublin_core:
  creator: "Christian Steiner"
  publisher: "Digital Humanities Craft"
  subject: ["Applied Generative AI", "LLM", "Digital Humanities", "Middle High German", "POS Tagging", "Benchmarking", "Critical Expert in the Loop"]
  description: "Wie gut annotieren aktuelle Sprachmodelle historische Sprachstufen des Deutschen ohne Spezialtraining? In zwölf kontrollierten Durchläufen auf 7.531 handannotierten Tokens aus dem Referenzkorpus Mittelhochdeutsch (ReM v2.1) vergleichen wir neun konkrete Modellkonfigurationen zu Modellwahl, Kontextlänge, Thinking-Tiefe und CLI-Isolation."
  type: "Blogpost"
  format: "text/html"
  rights: "CC BY 4.0"
  language: "de"

coins_data:
  rft_type: "blogPost"

website_title: "Digital Humanities Craft"
website_type: "Blog"
short_title: "Welches Sprachmodell taggt Mittelhochdeutsch am besten?"
abstract: "Wie gut annotieren aktuelle Sprachmodelle historische Sprachstufen des Deutschen ohne Spezialtraining? In zwölf kontrollierten Durchläufen auf 7.531 handannotierten Tokens aus dem Referenzkorpus Mittelhochdeutsch (ReM v2.1) vergleichen wir neun konkrete Modellkonfigurationen (darunter gemini-4-carbon-low, gemini-4-neon-medium, gpt-6.3-astra, gpt-6.2-sol, claude-fable-5-2 und claude-opus-5-5-high). Im Volltext-Kontext erreicht gemini-4-carbon-low 92,46 % Genauigkeit (95,31 % ohne einen bekannten HiTS-zu-MHDBDB-Mapping-Konflikt), während hohes Thinking auf diplomatischer Schreibung in Timeouts läuft. Zugleich zeigen wir, warum isolierte CLI-Harnesses und feste Chunk-Größen Grundvoraussetzung für belastbare LLM-Benchmarks in den Digital Humanities sind."

schema_type: "BlogPosting"
keywords: ["Applied Generative AI", "LLM", "Digital Humanities", "Mittelhochdeutsch", "POS-Tagging", "Benchmark", "ReM", "MHDBDB", "Critical-Expert-in-the-Loop"]
---

In Diskussionen über große Sprachmodelle in der historischen Linguistik kursieren beeindruckende Zahlen. Ein trainierter TreeTagger liegt beim mittelhochdeutschen Part-of-Speech-Tagging bei rund 91 % Genauigkeit[^1], während informelle Versuche mit Frontier-LLMs auf normalisierten literarischen Texten oft nahe an 100 % herangerechnet werden. Vergleichen lassen sich diese Angaben kaum, weil sie auf unterschiedlichen Texten, verschiedenen Editionsprinzipien und inkompatiblen Tagsets beruhen. Für die praktische Arbeit an der Mittelhochdeutschen Begriffsdatenbank (MHDBDB)[^8] mit knapp 700 TEI-Texten brauchten wir eine belastbare Antwort auf eine schlichte Frage: Welches aktuelle Modell taggt Mittelhochdeutsch heute am zuverlässigsten, und in welcher Konfiguration?

Dafür haben wir unseren offenen `mhd-pos-tagging-benchmark`[^2] in zwölf vollständigen Durchläufen über neun konkrete Modellkonfigurationen gefahren (`gemini-4-carbon-low`, `gemini-4-neon-medium`, `gemini-4-neon-low`, `gemini-4-hydrogen-low`, `gemini-3.1-pro-preview`, `gpt-6.3-astra`, `gpt-6.2-sol`, `claude-fable-5-2` und `claude-opus-5-5-high`, ergänzt um Timeout-Tests auf `gemini-4-neon-high`, `gemini-4-carbon-high` und `gemini-4-carbon-medium`). Alle Läufe wurden auf denselben acht gepinnten Texten aus dem *Referenzkorpus Mittelhochdeutsch* (ReM v2.1)[^3] mit 7.531 auswertbaren Tokens in diplomatischer Handschriftenschreibung durchgeführt. Die Ergebnisse widerlegen gleich mehrere intuitive Annahmen über Frontier-LLMs: Das schnellste mittlere Gemini-4-Modell mit *niedrigem* Reasoning-Aufwand schlägt die deutlich langsameren High-Thinking-Varianten, ganzer Dokumentkontext bringt messbare Gewinne über Modellfamilien hinweg, und fast die Hälfte aller gezählten Fehler entsteht durch unterschiedliche Annotationsrichtlinien zwischen zwei Tagsets.

## Vom Bauchgefühl zum reproduzierbaren Benchmark

Das *Referenzkorpus Mittelhochdeutsch* in Version 2.1 liefert 406 lesbare CORA-XML-Dokumente mit 2.579.276 handannotierten Wort-Tokens im historischen Tagset HiTS[^4]. Anders als normalisierte Leseausgaben bewahrt das ReM diplomatische Schreibungen samt langem *s* (`ſ`), editorischen Klammern (`up[e]keit`), überschriebenen Diakritika und Zeilenumbruch-Markern (`be⸗`), während Klitika in eigene Annotationstokens aufgelöst sind. Für ein Sprachmodell ohne Spezialtraining ist das deutlich anspruchsvoller als geglätteter Editionstext.

In den realen ReM-Daten treten 73 verschiedene HiTS-Tags auf, darunter ein vierstufiges Suffixsystem für attributive, substituierende, adverbiale und nominalisierte Formen. Um Modelle auf das 19er-Zielschema der MHDBDB zu testen, übersetzt unsere Benchmark-Pipeline alle 73 Korpus-Tags über eine versionierte YAML-Brücke deterministisch auf 16 auswertbare MHDBDB-Wortarten (`NOM`, `NAM`, `ADJ`, `ADV`, `DET`, `POS`, `PRO`, `PRP`, `NEG`, `NUM`, `CCNJ`, `SCNJ`, `VRB`, `VEX`, `VEM`, `INJ`). Über das gesamte ReM deckt das Mapping 2.122.630 Tokens (82,3 %) ohne ein einziges ungemapptes Tag ab. Interpunktion (`$_`), unannotierte Stellen (`--`), Fremdsprachliches (`FM`) und explizit mehrdeutige Konjunktionen (`KO*`) bleiben aus der Bewertung herausgenommen.

<figure>
<img src="img/mhd-pos-pipeline.svg" alt="Pipeline des MHD-POS-Tagging-Benchmarks von ReM v2.1 CORA-XML über die HiTS-zu-MHDBDB-Brücke und isolierte CLI-Presets bis zur statistischen Auswertung">
<figcaption>Abbildung 1: Aufbau der Benchmark-Pipeline von den diplomatischen ReM-v2.1-Daten über das deterministische Tagset-Mapping und isolierte CLI-Aufrufe bis zur gepaarten Signifikanzprüfung.</figcaption>
</figure>

Ein methodisches Detail war uns aus früheren Runden bereits bekannt: Zufällige Stichproben über `--subset` verschieben sich, sobald sich Parser oder Stratifizierung ändern. Deshalb sind alle zwölf Läufe über `--documents` fest auf exakt dieselben acht frühmittelhochdeutschen Dokumente gepinnt, auf denen schon unsere gecachte Baseline `gemini-3.1-pro-preview` aus dem März 2026 lief. Die Auswahl umfasst 8.741 Gesamt-Tokens (davon 7.531 auswertbar): drei Prosatexte (*Brieger Psalmenfragmente* `M040`, *Predigtfragmente* `M174`, *Pierpont Morgan-Bildbeischriften* `M255`), vier Verstexte (*Kaiserchronik A Fragment S* `M121S`, *Idsteiner Sprüche der Väter* `M114`, *Auslegung des Vaterunser* `M021`, *Pfaffe Lambrecht: Tobias* `M226`) sowie den *Bamberger Blutsegen* (`M033`) als Prosa-Vers-Mischform.

## Die Rangliste: Warum das leichteste Gemini-4-Carbon gewinnt

Jedes Modell erhielt denselben Zero-Shot-Systemprompt mit dem geschlossenen 16er-Tagset, sieben zentralen Abgrenzungsregeln und einem strikten JSON-Array-Vertrag. Bei der Standard-Chunkgröße von 200 Tokens pro Aufruf (`c200`, 42 Aufrufe pro Modell) lässt sich jeder Lauf eins zu eins mit dem März-2026-Wert von `gemini-3.1-pro-preview` (90,08 %) vergleichen. Als formale Untergrenze dient die Majority-Class-Baseline (`NOM`), die auf denselben 7.531 Tokens 18,97 % Accuracy erreicht.

| Rang | Modell | Chunk-Größe | CLI-Route | Accuracy | Macro-F1 | Ohne `VEX->VRB` | Laufzeit |
|---:|---|---:|---|---:|---:|---:|---:|
| 1 | `gemini-4-carbon-low` | 2.000 | `antigravity` | **92,46 %** | **0,8907** | **95,31 %** | 26m 41s |
| 2 | `gemini-4-neon-medium` | 2.000 | `antigravity` | 92,18 % | 0,8875 | 95,05 % | 20m 55s |
| 3 | `gemini-4-neon-medium` | 200 | `antigravity` | 92,09 % | 0,8863 | 94,94 % | 54m 04s |
| 4 | `gemini-4-carbon-low` | 200 | `antigravity` | 92,01 % | 0,8868 | 94,89 % | **8m 56s** |
| 5 | `gpt-6.3-astra` | 2.000 | `codex` | 91,87 % | 0,8773 | 94,78 % | **8m 56s** |
| 6 | `gemini-4-neon-low` | 200 | `antigravity` | 91,74 % | 0,8790 | 94,60 % | 22m 53s |
| 7 | `gpt-6.3-astra` | 200 | `codex` | 91,29 % | 0,8730 | 94,18 % | 14m 27s |
| 8 | `claude-fable-5-2` | 200 | `claude` (isoliert) | 91,16 % | 0,8681 | 94,06 % | 16m 42s |
| 9 | `gpt-6.2-sol` | 200 | `codex` | 90,65 % | 0,8632 | 93,53 % | 36m 08s |
| 10 | `gemini-4-hydrogen-low` | 200 | `antigravity` | 90,61 % | 0,8623 | 93,51 % | 11m 43s |
| 11 | `gemini-3.1-pro-preview` | 200 | gecacht (März 2026) | 90,08 % | 0,8604 | 92,96 % | gecacht |
| 12 | `claude-opus-5-5-high` | 200 | `antigravity` | 89,99 % | 0,8534 | 92,86 % | 21m 42s |

*Tabelle 1: Ergebnisse aller zwölf vollständigen Durchläufe auf den 8 gepinnten ReM-v2.1-Dokumenten (7.531 auswertbare Tokens). Die Spalte „Ohne `VEX->VRB`“ rechnet den dokumentierten Kopula-Konflikt zwischen HiTS und MHDBDB heraus.*

<figure>
<img src="img/mhd-pos-results.svg" alt="Zweipanel-Diagramm: Links Accuracy mit 95-Prozent-Wilson-Konfidenzintervallen für alle zwölf Läufe, rechts Laufzeit gegen Accuracy mit Pareto-Front">
<figcaption>Abbildung 2: Accuracy mit 95-%-Wilson-Konfidenzintervallen (links) und Verhältnis von Laufzeit zu Genauigkeit über alle elf zeitgemessenen Läufe (rechts). Rauten markieren Volltext-Läufe (<code>--chunk-size 2000</code>), Kreise 200-Token-Chunks.</figcaption>
</figure>

Bei identischer 200-Token-Chunkgröße belegen alle drei mittleren und großen Gemini-4-Varianten die Plätze 1 bis 3 und setzen sich klar von der Vorgängergeneration ab (`gemini-4-carbon-low` gewinnt +1,93 Prozentpunkte gegenüber `gemini-3.1-pro-preview`, gepaarter exakter McNemar-Test[^5] *p* < 0,000001). Gegenüber dem besten OpenAI-Modell (`gpt-6.3-astra`, 91,29 %, *p* = 0,00040) und dem besten Anthropic-Modell (`claude-fable-5-2`, 91,16 %, *p* = 0,000054) ist der Vorsprung ebenfalls hochsignifikant. Zwischen `gpt-6.3-astra` und `claude-fable-5-2` besteht dagegen kein statistisch belastbarer Unterschied (*p* = 0,540). Innerhalb der eigenen Familien gewinnt `gpt-6.3-astra` klar gegen `gpt-6.2-sol` (+0,64 Prozentpunkte, *p* = 0,00133) bei weniger als der halben Laufzeit, und `claude-fable-5-2` schlägt `claude-opus-5-5-high` um +1,17 Prozentpunkte (*p* < 0,000001), wobei die beiden Claude-Modelle über unterschiedliche CLI-Routen liefen.

Die eigentliche Überraschung liefert das Pareto-Diagramm in Abbildung 2 rechts: `gemini-4-carbon-low` liegt im `c200`-Modus nur sechs Tokens (0,08 Prozentpunkte) hinter dem deutlich schwereren `gemini-4-neon-medium` (*p* = 0,695, also statistisch gleichauf), führt beim Macro-F1 (0,8868 gegenüber 0,8863) und erledigt alle 42 Chunks in 8 Minuten 56 Sekunden - sechsmal schneller als `gemini-4-neon-medium` (54 Minuten 4 Sekunden). Erst der weitere Schritt hinunter auf `gemini-4-hydrogen-low` kostet deutlich Qualität (-1,39 Prozentpunkte, *p* < 0,000001) und war im Test sogar langsamer (11 Minuten 43 Sekunden).

## Mehr Thinking hilft nicht - ganzer Textkontext schon

In vielen Benchmarks gilt die Faustregel: mehr Reasoning-Tokens, bessere Ergebnisse. Beim diplomatischen mittelhochdeutschen POS-Tagging passiert das Gegenteil. Unter dem Standard-Timeout von 300 Sekunden pro 200-Token-Chunk schaffte `gemini-4-neon-high` zwar noch die 94 Tokens des *Bamberger Blutsegens* (`M033`) in 3 Minuten 34 Sekunden (90,43 %), lief dann aber bei `M174` dreimal hintereinander ins Timeout. `gemini-4-carbon-high` scheiterte sogar schon an `M033` (3/3 Timeouts), obwohl ein vier Wörter langer Kontroll-Prompt in 4,9 Sekunden beantwortet wurde. Auch `gemini-4-carbon-medium` kam nach `M033` (90,43 % in 1 Minute 34 Sekunden) nicht an `M174` vorbei.

Um auszuschließen, dass wir nur knapp an der 5-Minuten-Grenze kratzten, gaben wir `gemini-4-carbon-high` für einen eigenen Sondertest 900 Sekunden (15 Minuten) Zeit pro Chunk. Das Modell brauchte für die 94 Tokens von `M033` genau 308,3 Sekunden, kam auf exakt dieselben 90,43 % wie `carbon-medium` und `neon-medium`, und überschritt anschließend bei `M174` selbst die 15-Minuten-Marke. Vermutlich verbeißt sich hohes Thinking in diplomatische Sonderformen wie `up[e]keit` oder `be⸗`, ohne dass am Ende bessere Tags herauskommen (gemessen sind die Timeouts selbst, nicht die internen Thinking-Spuren).

Ganz anders wirkt sich das Vergrößern des Textkontexts aus. Im zweiten Block (`--chunk-size 2000`) übergaben wir jedes der acht Dokumente am Stück in einem einzigen Prompt - bis zu 1.619 Tokens im Fall der *Pierpont Morgan-Bildbeischriften* (`M255`). Kein einziger der 24 Whole-Document-Aufrufe brauchte einen Retry wegen verzählter Tags, und alle drei getesteten Modelle verbesserten sich:

- `gemini-4-carbon-low` stieg von 92,01 % auf **92,46 %** (+0,45 Prozentpunkte, Macro-F1 **0,8907**, 96 Fehler behoben gegenüber 62 neu entstandenen, McNemar *p* = 0,00845).
- `gpt-6.3-astra` sprang von 91,29 % auf **91,87 %** (+0,58 Prozentpunkte, 97 behoben gegenüber 53 neuen, *p* = 0,00041) und wurde dabei 38 % schneller (8m 56s statt 14m 27s).
- `gemini-4-neon-medium` erreichte **92,18 %** (+0,09 Prozentpunkte, *p* = 0,573) und verkürzte seine Laufzeit um 61 % von 54m 04s auf 20m 55s.

Für die Bewertungsmethodik hat das eine klare Konsequenz: Im Whole-Document-Modus zieht `gpt-6.3-astra` (91,87 %) an `gemini-4-neon-low` bei `c200` (91,74 %) vorbei und rückt auf 0,14 Prozentpunkte an `gemini-4-carbon-low` (`c200`) heran. Die Chunk-Größe wirkt als echter Confounder und verzerrt jede Vergleichstabelle, sobald sie zwischen Modellen variiert.

## Was die Modelle wirklich falsch machen: Philologie statt Blackbox

Eine bloße Prozentzahl wie 92,46 % verrät noch nicht, ob ein Sprachmodell an mittelhochdeutscher Grammatik scheitert oder an den Eigenheiten der Referenzannotation. In unserem besten Lauf (`gemini-4-carbon-low`, Volltext-Modus) weichen 568 von 7.531 Tokens vom gemappten ReM-Goldstandard ab. Ein Blick direkt in die Belege verschiebt das Bild deutlich.

<figure>
<img src="img/mhd-pos-errors.svg" alt="Gestapelter Balken zur Aufteilung der 568 Fehler von gemini-4-carbon-low im Volltext-Modus: 283 Tagset- und Richtlinienkonflikte (49,8 Prozent) gegenüber 285 sprachlichen Fehlern (50,2 Prozent)">
<figcaption>Abbildung 3: Zerlegung aller 568 Abweichungen im Spitzenlauf (<code>gemini-4-carbon-low</code>, <code>c2000</code>). Knapp die Hälfte entsteht aus dokumentierten Richtlinienkonflikten zwischen HiTS und MHDBDB.</figcaption>
</figure>

Der mit Abstand größte Block über sämtliche zwölf Durchläufe hinweg ist `VEX` als `VRB` vorhergesagt: 215 Tokens bei `gemini-4-carbon-low` (37,9 % aller Fehler) und 215 bis 219 Tokens bei jedem anderen getesteten Modell. Der Grund liegt im Tagset-Übergang. HiTS markiert sämtliche Formen von *sîn*, *werden* und *haben* lexikalisch als Hilfsverb (`VAFIN`, `VAINF`, `VAIMP`, `VAPP`, `VAPS`), auch wenn sie als Kopula (*er ist guot*) stehen. Unser statisches Phase-1-Mapping leitet alle fünf `VA*`-Tags auf `VEX` weiter, während die MHDBDB-Richtlinien und unser Benchmark-Prompt ausdrücklich vorschreiben, Kopula-*sîn* als Vollverb `VRB` zu taggen und `VEX` auf Hilfsverben mit Partizip II zu beschränken. Die Modelle befolgen also den Prompt (98,9 % bis 100 % Precision auf `VEX`, aber nur rund 30 % Recall). Rechnet man allein diesen bekannten Mapping-Konflikt heraus, erreicht `gemini-4-carbon-low` bereits **95,31 %** Zero-Shot-Genauigkeit auf rohem diplomatischem Text ohne Lexikonhilfe.

Auch unter den übrigen 353 Abweichungen finden sich vier klassische Richtlinienkonflikte zwischen HiTS und MHDBDB. Vor Eigennamen taggt das ReM alle 18 Fälle von *sant* bzw. abgekürztem *S.* oder *[ſ]a* (*"S Peter"*, *"S P[aulus]"*, *"[ſ]a gre[gor]iꝰ"*) als attributives Adjektiv (`ADJA`), während unser Prompt vor Namen ausdrücklich `NAM` verlangt. Über fünf Texte verteilt (`M021`: 4, `M114`: 4, `M255`: 3, `M226`: 2, `M121S`: 1) behalten 14 frühmittelhochdeutsche Negationsformen (*nicht*, *nit*, *nieht*, *nihtis*, etwa *"welle wir nicht"* in `M255`) im ReM ihr etymologisches Nomen-Tag `NA`, während der Prompt alle *niht*-Varianten auf `NEG` legt. Dazu kommen unter den 22 `ADJ`-gegen-`NOM`-Fällen 18 substantivierte Adjektive (`ADJS`, etwa *"allen ſinen heiligen"*) und unter den 14 `NOM`-gegen-`VRB`-Fällen vor allem 8 flektierte Infinitive nach *ze* wie *"ze quomen"* und *"ze helphanne"* (neben 6 echten Nomen wie *worhte* in `M121S`). Zusammen mit den 215 Kopula-Belegen erklären diese 58 bestätigten Richtlinienkonflikte 273 von 568 Abweichungen (48,1 %, als Obergrenze über die fünf Fehlerpaare insgesamt bis zu 283 Fälle bzw. 49,8 %).

Wo die Sprachmodelle wirklich an grammatische Grenzen stoßen, zeigt ein Blick auf die Gattungen und auf den schwierigsten Einzeltext. Alle zwölf Läufe schneiden auf Prosa um 2,74 bis 4,69 Prozentpunkte besser ab als auf gereimten Versen. Der mit Abstand härteste Text ist `M114` (*Idsteiner Sprüche der Väter*, rheinfränkische Spruchdichtung), auf dem kein Modell über 88,43 % hinauskommt (gegenüber bis zu 95,31 % auf `M255`). Die 152 Fehler von `gemini-4-carbon-low` in `M114` haben drei klare Ursachen: 60 Kopula- und Besitzverben (`VEX` gegen `VRB` in knappen Sentenzen wie *"du habis ni so"*), 22 rheinfränkische Demonstrativa (`dir`, `deme`, `der` vor Nomen wie *"an dir ſtrazin"* oder *"wider deme lobe"*, im ReM fast durchweg - 21 von 22 - als `DDS` annotiert) und unter den 9 `ADV`-gegen-`PRP`-Fällen 8 getrennt geschriebene Pronominaladverbien (*"war umbe"*, *"da uone"*, *"da mide"*), bei denen das ReM den zweiten Teil als `PAVAP` (`ADV`) führt, während die Modelle isoliertes *umbe*, *uone* oder *mide* als Präposition (`PRP`) lesen. Daneben bleibt die bidirektionale Grenze zwischen Determinativ (`DET`) und Pronomen (`PRO`, 61 Fälle im Gesamtkorpus) bei Formen wie *der*, *diser*, *alle* und *manec* die zentrale echte Mehrdeutigkeit.

## Die versteckte Falle beim CLI-Benchmarking: Agentic Harnesses

Ein wesentlicher praktischer Vorteil unseres Setups ist das Budget: Alle elf neuen Läufe entstanden ohne direkte API-Kosten über bestehende CLI-Abos (`agy` für Antigravity, `codex` für OpenAI und `claude` für Anthropic). Genau dieser Weg birgt aber eine Falle, die auf unserem Blog unter dem Stichwort *AI ≠ ChatGPT ≠ Frontier-LLM* bereits Thema war. Moderne Coding-CLIs sind keine nackten Modell-Endpunkte, sondern agentische Harnesses. Ohne explizite Isolation laden sie `CLAUDE.md`, `AGENTS.md`, Skills, Hooks und Tool-Definitionen in jeden einzelnen Request.

Wie drastisch das eine Messung verfälscht, haben wir an unserem eigenen Setup zweimal direkt nachgemessen. Im August 2026 genügte ein normaler Aufruf von `claude -p` im Benchmark-Verzeichnis, damit das Modell Fragen über das eigene Testkorpus und Tagset aus der Repo-Dokumentation beantworten konnte - bei **25.782 Input-Tokens** Harness-Overhead pro Chunk. Ein leeres temporäres Arbeitsverzeichnis zusammen mit `--tools "" --strict-mcp-config --disable-slash-commands` senkte diesen Overhead auf 1.814 Tokens (Faktor 14). Als wir im Dezember 2026 vor dem großen Lauf einen kurzen Probe-Call an `claude-fable-5-2` schickten, fiel das zweite Leck auf: Selbst in einem leeren Temp-Verzeichnis lud Claude Code weiterhin benutzerweite Regeln und Skills aus `~/.claude/` nach und erzeugte **16.079 Input-Tokens** Overhead pro Aufruf. Erst das zusätzliche Flag `--setting-sources ""` drückte den Wert auf **607 Tokens** (Faktor 26) und schloss jede Kontamination durch persönliche Konfigurationsdateien aus, während die OAuth-Abo-Anmeldung normal weiterlief.

```bash
claude -p --output-format json --model claude-fable-5-2 \
  --tools "" --strict-mcp-config --disable-slash-commands \
  --setting-sources "" --system-prompt "$SYSTEM_PROMPT"
```

Der Fix steht inzwischen mit eigenem Regressionstest im `claude`-Preset des Benchmark-Repos (`e7932ca`). Für wissenschaftliche Nachvollziehbarkeit notieren wir zudem bei jedem Wert sowohl die aus dem Tool gelesene versionierte Modell-ID (der Alias `fable` löste am 17.12.2026 zu `claude-fable-5-2` auf) als auch die genaue CLI-Route, über die das Modell angesprochen wurde.

## Critical-Expert-in-the-Loop in Zahlen: Konsens als Triage

Für ein langfristiges Korpusprojekt wie die MHDBDB geht es bei solchen Benchmarks kaum um vollautonome Annotation ohne menschliche Prüfung. Gefragt ist ein verlässlicher *Critical-Expert-in-the-Loop*-Workflow[^6]: hohe Präzision bei Routinefällen, kombiniert mit einer möglichst kleinen, gezielten Warteschlange für philologische Entscheidungen.

Genau das lässt sich über einen Zwei-Familien-Konsens direkt beziffern. Lässt man unsere beiden stärksten Volltext-Modelle aus unterschiedlichen Modellfamilien unabhängig über die acht Texte laufen (`gemini-4-carbon-low` und `gpt-6.3-astra`), vergeben beide auf **7.352 von 7.531 Tokens (97,62 %)** exakt dasselbe Tag. Auf dieser Konsensmenge steigt die Rohgenauigkeit auf **93,36 %** und die um den `VEX`-Konflikt bereinigte Genauigkeit auf **96,29 %**. Nur **179 Tokens (2,38 %)** erzeugen Dissens zwischen beiden Modellen. In dieser kompakten Prüfmenge liegt `gemini-4-carbon-low` 99-mal richtig, `gpt-6.3-astra` 55-mal, und 25-mal verfehlen beide den Goldstandard. Die häufigsten Dissenspaare (`ADJ`/`NOM` 25, `ADV`/`PRP` 25, `DET`/`PRO` 23) treffen punktgenau jene grammatischen Grenzzonen, in denen Fachwissenschaftler:innen tatsächlich gebraucht werden. Ein ähnliches Bild zeigt bei `c200` die Paarung aus `gemini-4-carbon-low` und `claude-fable-5-2` (96,12 % Konsens bei **96,53 %** bereinigter Konsensgenauigkeit und 292 Dissensfällen).

Fünf Grenzen dieser Auswertung bleiben offen und bestimmen die nächsten Schritte. Erstens lief jede Konfiguration nur einmal pro Dokument, und Platz 1 (`gemini-4-carbon-low`, 92,46 %) unterscheidet sich von Platz 2 (`gemini-4-neon-medium`, 92,18 %) statistisch nicht signifikant (*p* = 0,094). Zweitens stammen unsere acht gepinnten Texte aus dem 11. und 12. Jahrhundert und haben ein starkes Übergewicht geistlicher Prosa und Dichtung. Klassische höfische Epik, Minnesang sowie spätmittelalterliche Rechts- und Fachprosa des 13. und 14. Jahrhunderts fehlen in diesem Split noch. Drittens liefen im selben Harness noch kein klassischer TreeTagger und kein historisch vortrainierter Encoder wie GHisBERT[^7] mit, sodass der Vergleich mit Schulz und Ketschik (2019) vorerst indirekt bleibt. Viertens braucht ein fairer Vergleich über Tagset-Grenzen hinweg eine kontextsensitive Phase-2-Abbildung für Kopula-*sîn* und `KO*`-Konjunktionen. Fünftens kennen wir die Inter-Annotator-Konsistenz innerhalb des ReM selbst für diese acht Texte nicht.

Für die produktive PoS-Disambiguierung in der MHDBDB - wo `@lemmaRef`-Verweise die möglichen Wortarten ohnehin schon stark eingrenzen und die meisten Texte vollständig ins Context Window passen - ergibt sich aus den Messungen eine klare Architektur: `gemini-4-carbon-low` im Volltext-Modus als Standard-Tagger, kombiniert mit einem Modell aus einer zweiten Familie (`gpt-6.3-astra` oder `claude-fable-5-2`) für unsichere und geflaggte Eskalationen, gefolgt von menschlicher Stichprobenprüfung. Als Nächstes erweitern wir das gepinnte Benchmark-Set auf das 13. und 14. Jahrhundert und nehmen eine trainierte historische Encoder-Baseline in denselben Harness auf.

[^1]: Schulz, S. und Ketschik, N. (2019). From 0 to 10 million annotated words: Part-of-Speech-Tagging for Middle High German. *Language Resources and Evaluation*, 53(4): 837–863. Zur Einordnung historischer Textnormalisierung und bestehender Deutsch-NLP-Pipelines siehe auch Bollmann, M. (2019), *NAACL-HLT 2019*, S. 3885–3898, sowie Ortmann, K., Roussel, A. und Dipper, S. (2019), *KONVENS 2019*, S. 212–222.
[^2]: Code, HiTS-zu-MHDBDB-Mapping, CLI-Isolationspresets und Testsuite (179 Tests) unter [mhd-pos-tagging-benchmark](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark) (CC BY-NC-SA 4.0). Methodisch orientiert sich der Benchmark an den EvaLatin-Kampagnen: Sprugnoli, R., Passarotti, M., Cecchini, F. M. und Pellegrini, M. (2020). Overview of the EvaLatin 2020 Evaluation Campaign. *LT4HALA @ LREC 2020*, S. 105–110.
[^3]: Roussel, A., Klein, T., Dipper, S., Wegera, K.-P. und Wich-Reif, C. (2024). *Referenzkorpus Mittelhochdeutsch (1050–1350), Version 2.1*. ISLRN 937-948-254-174-0. CC BY-SA 4.0. [https://www.linguistics.rub.de/rem/](https://www.linguistics.rub.de/rem/)
[^4]: Dipper, S., Donhauser, K., Klein, T., Linde, S., Müller, S. und Wegera, K.-P. (2013). HiTS: ein Tagset für historische Sprachstufen des Deutschen. *Journal for Language Technology and Computational Linguistics (JLCL)*, 28(1): 85–137.
[^5]: Alle Signifikanzangaben stammen aus exakten zweiseitigen Binomial-McNemar-Tests über alle 7.531 gepaarten Token-Vorhersagen (McNemar, Q., 1947, *Psychometrika*, 12(2): 153–157). Die Konfidenzintervalle in Abbildung 2 sind 95-%-Wilson-Score-Intervalle (Wilson, E. B., 1927, *JASA*, 22(158): 209–212).
[^6]: Zum Konzept des *Critical-Expert-in-the-Loop* und zu *Context Engineering* siehe auch die früheren Beiträge im DHCraft-Excellence-Blog, insbesondere [Promptotyping mit Claude Sonnet 4](https://dhcraft.org/excellence/blog/Critical-Vibing-Claude-4) und [Asymmetric Amplification](https://dhcraft.org/excellence/blog/Asymmetric-Amplification).
[^7]: Beck, C. und Köllner, M. (2023). GHisBERT: Training BERT from scratch for lexical semantic investigations across historical German language stages. *Proceedings of LChange @ ACL 2023*, S. 33–45.
[^8]: Zeppezauer-Wachauer, K. und Schmidt, K. M. (2026). *Mittelhochdeutsche Begriffsdatenbank (MHDBDB): TEI-XML Repository. Mittelhochdeutsche Texte mit semantischen Annotationen* (Version 1.1.0). Universität Salzburg und Digital Humanities Craft. DOI: [10.5281/zenodo.20627656](https://doi.org/10.5281/zenodo.20627656), Web: [https://mhdbdb.plus.ac.at/](https://mhdbdb.plus.ac.at/) und [https://dhcraft.org/mhdbdb-tei-only/](https://dhcraft.org/mhdbdb-tei-only/).
