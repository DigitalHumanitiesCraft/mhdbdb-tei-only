---
layout: post
title: "Mittelhochdeutsch taggen mit Frontier-LLMs: Lehren aus zwölf Benchmark-Läufen auf historischen Handschriften"
author: "Christian Steiner"
date: 2026-12-18
published: true

# Spezifische Metadaten für diesen Post
citation:
  type: "blog-post"
  container-title: "Digital Humanities Craft"
  URL: "https://dhcraft.org/excellence/blog/MHD-POS-Benchmark"
  language: "de"
  abstract: "Wie gut bestimmen aktuelle Sprachmodelle historische Wortarten auf unnormalisierten mittelhochdeutschen Handschriften ohne Spezialtraining? In zwölf Durchläufen auf 7.531 handannotierten Tokens aus dem Referenzkorpus Mittelhochdeutsch (ReM v2.1) vergleichen wir neun Konfigurationen aus den Familien Gemini 4, GPT-6 und Claude 5. Im Volltext-Modus erreicht gemini-4-carbon-low 92,46 % Genauigkeit (bis zu 95,31 % als obere Schranke ohne einen bekannten Hilfsverb-Konflikt zwischen zwei Tagsets), während hohe Thinking-Stufen bei den beiden getesteten Gemini-4-Varianten in Timeouts laufen. Der Beitrag zeigt an konkreten Handschriften-Belegen, warum knapp die Hälfte der gezählten Fehler aus Richtlinienunterschieden entsteht, wie Coding-CLIs Benchmarks durch versteckten Kontext verzerren können und wie zwei Modellfamilien im Konsens eine kleine Prüfliste für Fachleute liefern."

dublin_core:
  creator: "Christian Steiner"
  publisher: "Digital Humanities Craft"
  subject: ["Applied Generative AI", "LLM", "Digital Humanities", "Middle High German", "POS Tagging", "Benchmarking", "Critical Expert in the Loop"]
  description: "Zwölf Benchmark-Läufe mit Gemini 4, GPT-6 und Claude 5 auf 7.531 handannotierten Tokens aus mittelhochdeutschen Handschriften: Lehren zu Modellwahl, Kontextlänge, Thinking-Stufen, Tagset-Konflikten und CLI-Isolation."
  type: "Blogpost"
  format: "text/html"
  rights: "CC BY 4.0"
  language: "de"

coins_data:
  rft_type: "blogPost"

website_title: "Digital Humanities Craft"
website_type: "Blog"
short_title: "Mittelhochdeutsch taggen mit Frontier-LLMs"
abstract: "Wie gut bestimmen aktuelle Sprachmodelle historische Wortarten auf unnormalisierten mittelhochdeutschen Handschriften ohne Spezialtraining? In zwölf Durchläufen auf 7.531 handannotierten Tokens aus dem Referenzkorpus Mittelhochdeutsch (ReM v2.1) vergleichen wir neun Konfigurationen aus den Familien Gemini 4, GPT-6 und Claude 5. Im Volltext-Modus erreicht gemini-4-carbon-low 92,46 % Genauigkeit (bis zu 95,31 % als obere Schranke ohne einen bekannten Hilfsverb-Konflikt zwischen zwei Tagsets), während hohe Thinking-Stufen bei den beiden getesteten Gemini-4-Varianten in Timeouts laufen. Der Beitrag zeigt an konkreten Handschriften-Belegen, warum knapp die Hälfte der gezählten Fehler aus Richtlinienunterschieden entsteht, wie Coding-CLIs Benchmarks durch versteckten Kontext verzerren können und wie zwei Modellfamilien im Konsens eine kleine Prüfliste für Fachleute liefern."

schema_type: "BlogPosting"
keywords: ["Applied Generative AI", "LLM", "Digital Humanities", "Mittelhochdeutsch", "POS-Tagging", "Benchmark", "ReM", "MHDBDB", "Critical-Expert-in-the-Loop"]
---

Ich hätte vor diesem Versuch nicht darauf gewettet, dass `gemini-4-carbon-low` am Ende ganz oben landet. Für die produktive Arbeit an der Mittelhochdeutschen Begriffsdatenbank (MHDBDB)[^1] mit knapp 700 TEI-Texten brauchten wir eine einfache, belastbare Antwort: Welches aktuelle Sprachmodell bestimmt historische Wortarten (Part-of-Speech, POS) heute am zuverlässigsten, und in welcher Einstellung?

Aus der historischen Linguistik gab es bisher vor allem einen klassischen Orientierungswert: Ein auf das Mittelhochdeutsche trainierter statistischer TreeTagger erreicht rund 91 % Genauigkeit[^2], allerdings auf anderen Texten und einem deutlich feineren Tagset als dem der MHDBDB. Daneben kursieren informelle Versuche mit großen Sprachmodellen auf geglätteten Leseausgaben, die sich mangels gleicher Textbasis kaum vergleichen lassen. Deshalb haben wir unseren offenen `mhd-pos-tagging-benchmark`[^3] gebaut und zwölf vollständige Läufe über neun Konfigurationen der Modellfamilien Gemini 4, GPT-6 und Claude 5 gefahren.

Als Referenz dient das *Referenzkorpus Mittelhochdeutsch* (ReM v2.1)[^4], das 406 diplomatisch transkribierte Texte im Format [CorA-XML](https://cora.readthedocs.io/en/latest/) (einem XML-Austauschformat für historische Korpora) mit rund 2,58 Millionen handannotierten Tokens bereitstellt. Anders als moderne Leseausgaben bewahrt das ReM die historische Schreibung samt langem *s* (`ſ`), editorischen Ergänzungsklammern (`up[e]keit`), überschriebenen Diakritika und Zeilenumbruch-Markern (`be⸗`), während zusammengezogene Formen wie handschriftliches `anſine` in einzelne Annotationstokens aufgelöst werden. Ein kurzer Ausschnitt aus der *Kaiserchronik A* zeigt, was ein Sprachmodell dabei tatsächlich vor sich hat:

- **Handschriften-Tokens:** `1. druhte`, `2. ſi`, `3. an`, `4. ſine`, `5. bruſte` *(„drückte sie an seine Brust“, handschriftlich `anſine`)*
- **Erwartete Ausgabe:** `["VRB", "PRO", "PRP", "POS", "NOM"]` *(Vollverb, Pronomen, Präposition, Possessivum, Substantiv)*

Alle zwölf Läufe arbeiteten auf denselben acht fest ausgewählten ReM-Texten mit 7.531 auswertbaren Tokens[^5]. Über eine versionierte Zuordnungstabelle im YAML-Format[^6] werden sämtliche 73 im ReM vorkommenden Tags des historischen HiTS-Schemas[^7] deterministisch auf 16 auswertbare Wortarten der MHDBDB abgebildet[^8]. Jedes Modell erhielt denselben aufgabenspezifischen Instruktionstext samt der festen Vorgabe, ausschließlich eine reine JSON-Liste mit genau einem Tag pro Wort zurückzugeben (stimmt die Anzahl oder ein Tag nicht, verwirft der Parser die Antwort und wiederholt den Aufruf bis zu dreimal). Der vollständige Prompt steht am Ende dieses Beitrags zum Aufklappen.

<figure>
<img src="img/mhd-pos-pipeline.svg" alt="Pipeline des MHD-POS-Tagging-Benchmarks von ReM v2.1 CorA-XML über die HiTS-zu-MHDBDB-Zuordnung und isolierte CLI-Aufrufe bis zur Auswertung">
<figcaption>Abbildung 1: Aufbau der Benchmark-Pipeline von den diplomatischen ReM-v2.1-Daten über die deterministische Tagset-Zuordnung und CLI-Aufrufe bis zur statistischen Auswertung.</figcaption>
</figure>

## Was die zwölf Läufe zeigen

Zum schnellen Einordnen der Modellnamen: Bei Gemini 4 stehen `hydrogen`, `carbon` und `neon` für die drei Größenstufen (klein, mittel, groß), und die Zusätze `-low`, `-medium` und `-high` regeln die *Thinking-Stufe*, also wie viele interne Zwischenschritte das Modell vor der Antwort durchrechnen darf (andere Anbieter nennen diesen Mechanismus *Reasoning* oder *Test-Time Compute*). Dazu kommen zwei OpenAI-Modelle (`gpt-6.2-sol`, `gpt-6.3-astra`), zwei Anthropic-Modelle (`claude-fable-5-2`, `claude-opus-5-5-high`) sowie unsere gespeicherte Referenzmessung vom März 2026 mit der Vorgängergeneration `gemini-3.1-pro-preview`.

| Rang | Modell | Abschnittslänge | CLI-Route | Genauigkeit | Macro-F1 | Ohne Hilfsverb-Konflikt | Laufzeit |
|---:|---|---:|---|---:|---:|---:|---:|
| 1 | `gemini-4-carbon-low` | Volltext (bis 2.000) | `antigravity` | **92,46 %** | **0,8907** | **95,31 %** | 26m 41s |
| 2 | `gemini-4-neon-medium` | Volltext (bis 2.000) | `antigravity` | 92,18 % | 0,8875 | 95,05 % | 20m 55s |
| 3 | `gemini-4-neon-medium` | 200 Tokens | `antigravity` | 92,09 % | 0,8863 | 94,94 % | 54m 04s |
| 4 | `gemini-4-carbon-low` | 200 Tokens | `antigravity` | 92,01 % | 0,8868 | 94,89 % | **8m 56s** |
| 5 | `gpt-6.3-astra` | Volltext (bis 2.000) | `codex` | 91,87 % | 0,8773 | 94,78 % | **8m 56s** |
| 6 | `gemini-4-neon-low` | 200 Tokens | `antigravity` | 91,74 % | 0,8790 | 94,60 % | 22m 53s |
| 7 | `gpt-6.3-astra` | 200 Tokens | `codex` | 91,29 % | 0,8730 | 94,18 % | 14m 27s |
| 8 | `claude-fable-5-2` | 200 Tokens | `claude` | 91,16 % | 0,8681 | 94,06 % | 16m 42s |
| 9 | `gpt-6.2-sol` | 200 Tokens | `codex` | 90,65 % | 0,8632 | 93,53 % | 36m 08s |
| 10 | `gemini-4-hydrogen-low` | 200 Tokens | `antigravity` | 90,61 % | 0,8623 | 93,51 % | 11m 43s |
| 11 | `gemini-3.1-pro-preview` | 200 Tokens | gecacht (März 2026) | 90,08 % | 0,8604 | 92,96 % | gecacht |
| 12 | `claude-opus-5-5-high` | 200 Tokens | `antigravity` | 89,99 % | 0,8534 | 92,86 % | 21m 42s |

*Tabelle 1: Ergebnisse aller zwölf Durchläufe auf denselben acht ReM-v2.1-Texten (7.531 auswertbare Tokens). Eine einfache Mehrheitsklassen-Baseline, die jedes Wort blind als Substantiv taggt, erreicht 18,97 %. `Macro-F1` gewichtet alle 16 Wortarten gleich stark, sodass auch seltene Klassen ins Gewicht fallen. `CLI-Route` dokumentiert das verwendete Kommandozeilen-Werkzeug (`gecacht` bedeutet Auswertung gespeicherter Vorhersagen vom März 2026 ohne neue Laufzeitmessung). Die Spalte „Ohne Hilfsverb-Konflikt“ rechnet pauschal alle Abweichungen zwischen Hilfsverb (`VEX`) und Vollverb (`VRB`) heraus und bildet damit eine obere Schranke.*

<figure>
<img src="img/mhd-pos-results.svg" alt="Zweipanel-Diagramm: Links Genauigkeit mit 95-Prozent-Wilson-Konfidenzintervallen für alle zwölf Läufe, rechts gemessene End-to-End-Laufzeit gegen Genauigkeit mit Pareto-Front">
<figcaption>Abbildung 2: Genauigkeit mit 95-%-Wilson-Konfidenzintervallen (links, die gestrichelte vertikale Linie markiert die März-2026-Referenz von 90,08 %) und gemessene End-to-End-Laufzeit gegen Genauigkeit über alle elf zeitgemessenen Läufe (rechts). Kreise stehen für 200-Token-Abschnitte (<code>c200</code>), Rauten für ganze Dokumente (<code>c2000</code>).</figcaption>
</figure>

Bei der Standard-Aufteilung in 200-Token-Abschnitte (42 Aufrufe pro Durchlauf) belegen die drei mittleren und großen Gemini-4-Konfigurationen die ersten Plätze. Gegenüber dem Vorgängermodell `gemini-3.1-pro-preview` (90,08 %) gewinnt `gemini-4-carbon-low` knapp zwei Prozentpunkte (+1,93 Prozentpunkte) und liegt vor den führenden OpenAI- und Anthropic-Läufen (`gpt-6.3-astra` bei 91,29 %, `claude-fable-5-2` bei 91,16 %, die untereinander gleichauf sind)[^9].

Überrascht hat vor allem das Verhältnis aus Qualität und Geschwindigkeit im 200-Token-Modus: `gemini-4-carbon-low` weicht dort nur um sechs Tokens (0,08 Prozentpunkte) vom schwereren `gemini-4-neon-medium` ab, erledigt alle 42 Aufrufe aber in knapp neun Minuten statt 54 Minuten. Erst der weitere Schritt hinunter auf das kleinste Modell `gemini-4-hydrogen-low` kostet spürbar Qualität (-1,39 Prozentpunkte). Dass `hydrogen-low` im Test trotzdem länger brauchte als `carbon-low` (knapp zwölf gegenüber neun Minuten), ist zugleich ein wichtiger Hinweis auf die Laufzeit-Achse in Abbildung 2 rechts: Gemessen wird hier die End-to-End-Wanduhrzeit im jeweiligen Abo-CLI am Messtag, inklusive Startzeit, Routing und Warteschlangen, nicht reine Modelllatenz.

Und noch eine notwendige Einschränkung gleich an der Rangliste: Im Volltext-Modus liegt `gemini-4-carbon-low` mit 92,46 % zwar numerisch vor `gemini-4-neon-medium` (92,18 %), bei einmaligem Durchlauf ist dieser Abstand statistisch aber nicht abgesichert (gepaarter McNemar-Test *p* = 0,094). Auch `gpt-6.3-astra` rückt im Volltext-Modus bis auf 91,87 % heran und war am Messtag dreimal so schnell wie `carbon-low` im Volltext.

## Warum mehr Thinking stecken bleibt und ganzer Textkontext hilft

Bei Mathematik-, Logik- und Programmieraufgaben gilt oft: mehr interne Rechenschritte vor der Antwort, bessere Ergebnisse. Beim seriellen POS-Tagging diplomatischer Handschriften stößt dieses Prinzip schnell an Grenzen. Innerhalb von `gemini-4-neon` bringt der Schritt von `low` auf `medium` im 200-Token-Modus zwar +0,35 Prozentpunkte, verdoppelt aber mehr als die Laufzeit (54 statt 23 Minuten). Noch deutlicher wird das Problem bei höheren Thinking-Stufen: Sowohl `gemini-4-carbon-medium` als auch die beiden getesteten `high`-Varianten (`gemini-4-neon-high` und `gemini-4-carbon-high`, `hydrogen-high` lief nicht) kamen über den ersten, nur 94 Tokens kurzen Text (*Bamberger Blutsegen*) nicht hinaus und liefen beim zweiten Text (*Predigtfragmente*) dreimal hintereinander ins 5-Minuten-Timeout.

Um sicherzugehen, dass wir nicht knapp an der 5-Minuten-Grenze scheiterten, bekam `gemini-4-carbon-high` in einem Sondertest 15 Minuten (900 Sekunden) Zeit pro 200-Token-Abschnitt. Das Modell brauchte für die 94 Tokens des *Bamberger Blutsegens* gut fünf Minuten (308 Sekunden), traf exakt dieselben 90,43 % wie `low` und `medium` und überschritt beim zweiten Text auch die 15-Minuten-Marke. Für ein Korpusprojekt mit 700 Texten sind solche Timeouts ein Ausschlusskriterium. Vermutlich verheddert sich das lange interne Prüfen an diplomatischen Sonderformen wie `up[e]keit` oder `be⸗`, ohne dass bessere Wortarten entstehen (gemessen haben wir die Timeouts selbst, nicht interne Denkspuren).

Ganz anders verhielt sich die zweite Stellschraube: der Textkontext. Statt Dokumente in 200-Token-Häppchen zu zerschneiden, übergaben wir im Volltext-Modus jedes der acht Dokumente am Stück (bis zu 1.619 Tokens bei den *Pierpont Morgan-Bildbeischriften*). Keiner der 24 Volltext-Aufrufe brauchte eine Wiederholung wegen verzählter Tags, und alle drei getesteten Modelle gewannen an Genauigkeit: `gemini-4-carbon-low` stieg um +0,45 Prozentpunkte auf 92,46 %, `gpt-6.3-astra` um +0,58 Prozentpunkte auf 91,87 % und `gemini-4-neon-medium` um +0,09 Prozentpunkte auf 92,18 %.

Ein echter Satz aus den *Pierpont Morgan-Bildbeischriften* zeigt in zwei Sekunden, warum das passiert. Genau an Token Nummer 200 schnitt der 200-Token-Modus mitten durch eine Satzverbindung:

> *„rebecca irme ſun iacob ein moſ **daz** | er z vor ſinen vat͛ trage“*  
> *(„Rebekka [bereitet] ihrem Sohn Jakob ein Mus, **damit** er es vor seinen Vater trage“, handschriftlich `erz`, aufgelöst in `er` + `z`)*

Weil der Abschnitt genau hinter `daz` abbrach und der folgende Nebensatz erst im nächsten Aufruf kam, tippten im 200-Token-Modus sowohl `gemini-4-carbon-low` als auch `gpt-6.3-astra` auf ein Pronomen (`PRO`). Im Volltext-Modus sahen beide den ganzen Satz und korrigierten `daz` sofort auf unterordnende Konjunktion (`SCNJ`).

Auffällig bei der Laufzeit: Während `gpt-6.3-astra` (-38 %) und `gemini-4-neon-medium` (-61 %) im Volltext erheblich schneller wurden, brauchte `gemini-4-carbon-low` im Volltext deutlich länger (knapp 27 statt 9 Minuten). Wie stark sich größere Eingaben auf die Dauer auswirken, hängt also stark von Modell und CLI-Route ab und sollte vor großen Läufen immer kurz gemessen werden. Methodisch entscheidend bleibt das Ranking-Ergebnis: Im Volltext zieht `gpt-6.3-astra` (91,87 %) an `gemini-4-neon-low` im 200-Token-Modus (91,74 %) vorbei und rückt auf 0,13 Prozentpunkte an `gemini-4-carbon-low` (200 Tokens) heran. Die Abschnittslänge wirkt damit als verzerrende Einflussgröße (*Confounder*): Vergleiche mit unterschiedlichen Chunk-Größen lassen sich nicht sauber gegenüberstellen.

## Fast die Hälfte der Fehler ist ein Regelstreit

Im besten Lauf (`gemini-4-carbon-low`, Volltext) weichen 568 von 7.531 Tokens vom gemappten ReM-Goldstandard ab. Schaut man direkt in die Belege, verschiebt sich der Befund erheblich.

<figure>
<img src="img/mhd-pos-errors.svg" alt="Gestapelter Balken zur Aufteilung der 568 Fehler von gemini-4-carbon-low im Volltext-Modus: 273 Tagset- und Richtlinienkonflikte (48,1 Prozent) gegenüber 295 sprachlichen Fehlern (51,9 Prozent)">
<figcaption>Abbildung 3: Zerlegung aller 568 Abweichungen im Spitzenlauf (<code>gemini-4-carbon-low</code>, Volltext). Knapp die Hälfte entsteht aus dokumentierten Regelunterschieden zwischen HiTS und MHDBDB.</figcaption>
</figure>

Der mit Abstand größte Fehlerblock über alle zwölf Durchläufe hinweg ist Hilfsverb (`VEX`) als Vollverb (`VRB`) getaggt: 215 Tokens bei `gemini-4-carbon-low` (37,9 % aller Abweichungen) und 215 bis 219 Tokens bei jedem anderen getesteten Modell. Der Grund lässt sich an einem einzigen Satzpaar sehen:

- *„er **ist** komen“* („er ist gekommen“): in HiTS und MHDBDB ein Hilfsverb (`VEX`).
- *„er **ist** guot“* („er ist gut“): in HiTS weiterhin als Hilfsverb-Form klassifiziert, in der MHDBDB dagegen ein Vollverb (`VRB`).

HiTS markiert sämtliche Formen von *sîn*/*wësen* („sein“), *haben* und *wërden* wortartbezogen als Hilfsverb, selbst wenn sie als Kopula oder Besitzverb stehen. Unsere statische 1:1-Zuordnung leitet alle diese Tags auf `VEX` weiter, während die MHDBDB-Richtlinien und unser Benchmark-Prompt ausdrücklich vorschreiben, `VEX` auf Hilfsverben mit Partizip II zu beschränken. Die 215 betroffenen Tokens verteilen sich nach ReM-Lemma auf 162 Formen von *sîn*/*wësen*, 35 von *haben* und 18 von *wërden*. Die Modelle befolgen hier also genau unsere Regel. Rechnet man diese 215 Fälle pauschal heraus, erreicht `gemini-4-carbon-low` bis zu 95,31 % Genauigkeit auf rohem Handschriftentext. Da bei dieser pauschalen Gutschrift einzelne echte Hilfsverb-Fehler nicht manuell aussortiert wurden, ist dieser Wert als obere Schranke zu lesen.

Vier weitere bekannte Richtlinienkonflikte zwischen ReM und MHDBDB kommen hinzu[^10]: Vor Eigennamen taggt das ReM alle 18 Fälle von *sant* oder abgekürztem *S.* (etwa *„S Peter“*, „Sankt Peter“) als Adjektiv, während unser Prompt vor Namen Eigenname (`NAM`) verlangt. Bei 14 frühmittelhochdeutschen Negationsformen wie *„welle wir nicht“* („wollen wir nicht“) behält das ReM das historische Substantiv-Tag bei (etymologisch „kein Ding“), während die MHDBDB sie als Negation (`NEG`) führt. Dazu kommen 18 substantivierte Adjektive wie *„allen ſinen heiligen“* („allen seinen Heiligen“) und 8 flektierte Infinitive nach *ze* wie *„ze helphanne“* („zu helfen“). Zusammen erklären 273 von 568 Abweichungen (48,1 %) reine Regelunterschiede zwischen den beiden Annotationssystemen.

Wo die Sprachmodelle tatsächlich sprachlich unsicher werden, zeigt der Blick auf Gattungen und den härtesten Einzeltext. Alle zwölf Läufe schneiden auf Prosa um 2,7 bis 4,7 Prozentpunkte besser ab als auf gereimter Versdichtung. Der schwierigste Text in elf von zwölf Läufen sind die *Idsteiner Sprüche der Väter* (rheinfränkische Spruchdichtung: 88,35 % im Spitzenlauf mit 152 Abweichungen, maximal 88,43 % über alle Läufe)[^11]. Neben 60 weiteren Fällen des bekannten Hilfsverb-Konflikts (*„du habis ni so“*, „du hast nicht so“, und *„er wird cranc“*, „er wird schwach“) treten dort zwei echte sprachliche Hürden deutlich hervor: getrennt geschriebene Pronominaladverbien wie *„war umbe“* („warum“) oder *„da uone“* („davon“), deren zweiten Teil die Modelle als eigenständige Präposition lesen, sowie rheinfränkische Demonstrativa vor Substantiven wie *„an dir ſtrazin“* („auf dieser Straße“) und *„wider deme lobe“* („gegen das Lob“). Im Gesamtkorpus bleibt genau diese Grenze zwischen Determinativ (`DET`) und Pronomen (`PRO`) bei Formen wie *der*, *diser*, *alle* und *manec* („mancher“, 61 Fälle) die häufigste echte sprachliche Mehrdeutigkeit.

## Die eigene CLI-Falle: Wenn die Arbeitsumgebung heimlich mitschreibt

Alle elf neuen Durchläufe entstanden ohne direkte API-Rechnung über bestehende Kommandozeilen-Abos (`claude` für Anthropic, `codex` für OpenAI und die Antigravity-CLI `agy` für Google und `claude-opus-5-5-high`). Für geisteswissenschaftliche Projekte mit knappem API-Budget ist das attraktiv, bringt aber eine methodische Falle mit sich: Ein direkter API-Aufruf schickt genau den eigentlichen Prompt ans Modell. Moderne Coding-CLIs sind dagegen komplette Programmier-Assistenten (*Agenten-Umgebungen*), die im Standardbetrieb stillschweigend lokale Projektdateien (`CLAUDE.md`, `AGENTS.md`), persönliche Benutzerregeln, Skills und Werkzeuge in jede Anfrage laden[^12].

Würden zwei Forschende denselben Benchmark ohne Abschaltung auf ihren jeweiligen Rechnern starten, bekäme dasselbe Sprachmodell jeweils einen anderen Kontext geliefert. Wie stark das durchschlägt, zeigte sich bei uns bei Claude Code auf zwei getrennten Ebenen.

Auf der Projekt-Ebene (dem Arbeitsverzeichnis) genügte im August 2026 ein normaler Aufruf von `claude -p` im Benchmark-Ordner, damit das Modell eine Kontrollfrage über das eigene Testkorpus aus der Projektdokumentation beantworten konnte, bei 25.782 Input-Tokens Overhead pro Abschnitt. Nach dem Wechsel in ein leeres temporäres Arbeitsverzeichnis und dem Abschalten von Werkzeugen und externen Tool-Anbindungen (`--tools "" --strict-mcp-config`) fiel der Overhead auf 1.814 Tokens (im ausgelieferten Preset mit `--disable-slash-commands` auf 2.602 Tokens), und auf dieselbe Kontrollfrage antwortete das Modell wie erwartet `NO-CONTEXT`[^13].

Auf der Benutzer-Ebene (`~/.claude/`) trat später ein zweiter Effekt auf: Bis zum großen Dezember-Lauf war das persönliche Regel- und Skill-Setup im Home-Verzeichnis stark angewachsen. Ein kurzer Vorab-Test an `claude-fable-5-2` zeigte, dass Claude Code diese globalen Benutzerdateien selbst im leeren Arbeitsverzeichnis wieder nachlud und 16.079 Input-Tokens Overhead pro Aufruf erzeugte. Das zusätzliche Flag `--setting-sources ""` weist Claude Code an, keine `user`-, `project`- oder `local`-Konfigurationen einzulesen, und drückte den gemessenen Wert auf 607 Tokens.

Wichtig ist hier methodische Ehrlichkeit: Der Rückgang von 16.079 auf 607 Tokens belegt, dass die großen Regel- und Skill-Blöcke aus dem Prompt verschwunden sind, ersetzt aber ohne eigene Gegenprobe keinen formalen Beweis für null Rest-Kontext. Ein kleiner CLI-Grundrahmen von rund 600 Tokens bleibt erhalten, weil das komplett nackte `--bare`-Flag die Abo-Anmeldung sperrt. Der bereinigte Aufruf für Claude Code sieht damit so aus:

```bash
claude -p --output-format json --model claude-fable-5-2 \
  --tools "" --strict-mcp-config --disable-slash-commands \
  --setting-sources "" --system-prompt "$SYSTEM_PROMPT"
```

Dabei schalten `--tools ""` und `--strict-mcp-config` eingebaute Werkzeuge und MCP-Server ab, `--disable-slash-commands` blendet Befehls-Skills aus und `--setting-sources ""` verhindert das Nachladen von Projekt- und Benutzerdateien. Alle drei CLI-Konfigurationen (Antigravity, Codex, Claude Code) liegen öffentlich im Repository unter [cli_presets.py](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/src/mhd_pos_benchmark/adapters/cli_presets.py) zum Nachprüfen bereit und starten jeden Lauf in einem frischen, leeren Verzeichnis. Die beiden Token-Messungen, die `NO-CONTEXT`-Kontrollfrage und die automatisierten Flag-Tests gelten bisher jedoch nur für Claude Code. Für Antigravity und Codex fehlen vergleichbare Flags gegen globale Benutzerdateien und eigene Overhead-Messungen bisher. Genau deshalb nennen wir in Tabelle 1 zu jeder versionierten Modell-ID die verwendete CLI-Route, und genau deshalb vermischt der Abstand zwischen `claude-fable-5-2` (`claude`) und `claude-opus-5-5-high` (`antigravity`) Modell und Wrapper.

## Zwei Modelle im Doppelpack und was dieser Test nicht beweist

Für ein langfristiges Korpusprojekt wie die MHDBDB zählt am Ende ein verlässlicher *Critical-Expert-in-the-Loop*-Workflow[^14]: Routinefälle automatisch vorsortieren und den fachlichen Blick gezielt auf die wenigen echten Streitfälle lenken.

Genau das lässt sich mit einem Zwei-Familien-Konsens beziffern. Lässt man unsere beiden stärksten Volltext-Modelle aus unterschiedlichen Familien unabhängig über die acht Texte laufen (`gemini-4-carbon-low` und `gpt-6.3-astra`), vergeben beide auf 97,6 % der Tokens (7.352 von 7.531) exakt dasselbe Tag. Auf dieser Konsensmenge steigt die Rohgenauigkeit auf 93,4 % und die um den Hilfsverb-Konflikt bereinigte Obergrenze auf 96,3 %. Nur 2,4 % (179 Tokens) erzeugen Dissens zwischen beiden Modellen[^15]. In dieser kompakten Prüfmenge ballen sich genau jene grammatischen Grenzzonen (Adjektiv vs. Substantiv, Adverb vs. Präposition, Determinativ vs. Pronomen), für die philologische Expertise tatsächlich gebraucht wird. Weil im Konsens bereinigt noch rund 3,7 % gemeinsame Fehler bleiben (roh 6,6 %), bleibt eine kleine menschliche Stichprobe sinnvoll, die eigentliche Prüfliste schrumpft aber drastisch.

Genauso wichtig wie die Zahlen ist, was dieser Benchmark ausdrücklich nicht beweist:

- Statistik auf korrelierten Tokens: Gepaarte McNemar-Tests und Wilson-Intervalle setzen unabhängige Beobachtungen voraus. Tokens innerhalb desselben Satzes, Dokuments und Volltext-Aufrufs sind aber korreliert, und bei vielen paarweisen Vergleichen ohne Mehrfachtest-Korrektur fallen knappe *p*-Werte systematisch zu optimistisch aus. Ein gepaarter Bootstrap auf Satz- oder Dokumentebene wäre hier das strengere Verfahren.
- Einzelläufe und Abo-CLIs: Jede Konfiguration lief nur einmal pro Dokument, ohne explizite Decoding-Parameter (`temperature=0`, Seed) setzen zu können. Serverseitiges Routing und Plattformrauschen beeinflussen sowohl Varianz als auch gemessene Wanduhrzeit.
- Unvollständige Matrix und Isolation: `claude-fable-5-2` erhielt noch keinen Volltext-Lauf, und die Isolation der Benutzer-Ebene wurde bisher nur für `claude` gemessen, nicht für `antigravity` und `codex`.
- Korpuszuschnitt und Datenkontamination: Soweit im ReM datiert, stammen die acht Werke aus dem 11. und 12. Jahrhundert (drei sind undatiert), während die überliefernden Handschriften für 70,6 % der Tokens (5.319 von 7.531) aus dem 13. Jahrhundert stammen. Geistliche Prosa und Dichtung dominieren, höfische Epik, Minnesang und spätmittelalterliche Fachprosa fehlen noch. Weil ReM v2.1 seit 2024 offen unter CC BY-SA 4.0 im Netz liegt, lässt sich Trainingsdaten-Kontamination nicht ausschließen.
- Indirekte Baselines: Weder der klassische TreeTagger noch ein historisch vortrainiertes Sprachmodell wie GHisBERT[^16] liefen im selben Setup mit, und die menschliche Inter-Annotator-Übereinstimmung innerhalb des ReM selbst ist für diese acht Texte nicht bekannt.

Für eigene DH-Projekte mit historischen Texten bleiben trotzdem vier robuste Praxiserfahrungen stehen. Ganze Dokumente oder zusammenhängende Texteinheiten lohnen sich fast immer gegenüber willkürlichen 200-Token-Schnitten, und im Vergleich muss die Abschnittslänge streng konstant bleiben. Hohe Thinking-Stufen sollte man auf historischer Orthographie erst an einem kleinen Probetext auf Timeouts testen, bevor man skaliert. Bevor eine Rangliste Entscheidungen lenkt, gehört eine stichprobenartige Belegprüfung dazu, um Richtlinienkonflikte von echten Sprachfehlern zu trennen. Und wer über Coding-CLIs evaluiert, muss die Arbeitsumgebung isolieren, nachprüfbare Presets mitliefern und Modell-ID samt CLI-Route offen dokumentieren. In der MHDBDB, wo TEI-Verweise auf das Wörterbuch (`@lemmaRef`) die möglichen Wortarten ohnehin schon stark eingrenzen, setzen wir auf genau dieses Zusammenspiel: `gemini-4-carbon-low` im Volltext-Modus als Haupt-Tagger, ein Modell aus einer zweiten Familie für Streitfälle und menschliche Kontrolle auf der kleinen Restmenge.

<details>
<summary>Zum Nachrechnen: vollständiger Benchmark-Prompt und technische Übergabe</summary>

Alle Modelle erhielten denselben aufgabenspezifischen Instruktionstext aus [prompt_template.py](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/src/mhd_pos_benchmark/adapters/prompt_template.py) (es handelt sich um unseren eigenen Benchmark-Prompt, nicht um den unveränderlichen Grund-Systemprompt einer Chat-App). Claude Code übergibt diesen Block getrennt über `--system-prompt`, während die CLIs von Antigravity und Codex ihn aus Kompatibilitätsgründen als `REFERENCE`-Abschnitt hinter die nummerierte Wortliste in den normalen Prompt einbetten.

```text
You are a specialist in Middle High German (MHG) linguistics. Your task is to assign a Part-of-Speech tag to each word in a MHG text.

## Valid Tags (closed set — use ONLY these)

| Tag  | Category                  | Examples                              |
|------|---------------------------|---------------------------------------|
| NOM  | Noun                      | acker, zît, minne                     |
| NAM  | Proper noun               | Uolrîch, Wiene, sant (before names)  |
| ADJ  | Adjective                 | grôz, schoene, guot                   |
| ADV  | Adverb                    | schone, vil, sêre, als (comparative)  |
| DET  | Determiner                | der, diu, daz, ein, diser, jener      |
| POS  | Possessive                | mîn, dîn, unser                       |
| PRO  | Pronoun                   | ich, ez, wir, relative pronouns       |
| PRP  | Preposition               | ûf, zuo, under, durch                 |
| NEG  | Negation                  | niht, nit, ne, en, âne                |
| NUM  | Numeral                   | zwô, drî                              |
| SCNJ | Subordinating conjunction | daz (clause), ob, swenne              |
| CCNJ | Coordinating conjunction  | und, oder, aber, ouch                 |
| VRB  | Full verb                 | liuhten, varn, machen                 |
| VEX  | Auxiliary verb            | haben/sîn/werden + Partizip II        |
| VEM  | Modal verb                | müezen, suln, kunnen                  |
| INJ  | Interjection              | ahî, owê, jâ, nein                   |

## Critical Distinctions

- **DET vs PRO**: DET modifies a noun (der man), PRO replaces a noun (der = he).
- **DET vs SCNJ**: daz + noun → DET; daz introducing verb-final clause → SCNJ.
- **VRB vs VEX**: VEX only with Partizip II (hât gesehen). Copula sîn + ADJ/NOM → VRB.
- **NEG**: niht, nit, nich, ne, en are ALWAYS NEG, never PRO.
- **NAM**: sant before proper names → NAM, not ADJ.
- **ADV**: comparative als/wie → ADV, not conjunction. vür wâr → ADV.
- **POS**: mîn, dîn, sîn, unser → POS (separate class, not DET).

## Output Format

Return ONLY a JSON array of tags, one per word, in the same order as the input. No explanations, no markdown, no extra text. Example:

Input:
1. sô
2. sprach
3. der
4. rîter
Output: ["ADV", "VRB", "DET", "NOM"]
```

</details>

[^1]: Zeppezauer-Wachauer, K. und Schmidt, K. M. (2026). *Mittelhochdeutsche Begriffsdatenbank (MHDBDB): TEI-XML Repository. Mittelhochdeutsche Texte mit semantischen Annotationen* (Version 1.1.0). Universität Salzburg und Digital Humanities Craft. DOI: [10.5281/zenodo.20627656](https://doi.org/10.5281/zenodo.20627656), Web: [https://mhdbdb.plus.ac.at/](https://mhdbdb.plus.ac.at/) und [https://dhcraft.org/mhdbdb-tei-only/](https://dhcraft.org/mhdbdb-tei-only/).
[^2]: Schulz, S. und Ketschik, N. (2019). From 0 to 10 million annotated words: Part-of-Speech-Tagging for Middle High German. *Language Resources and Evaluation*, 53(4): 837–863. Zur Einordnung historischer Textnormalisierung und bestehender Deutsch-NLP-Pipelines siehe auch Bollmann, M. (2019), *NAACL-HLT 2019*, S. 3885–3898, sowie Ortmann, K., Roussel, A. und Dipper, S. (2019), *KONVENS 2019*, S. 212–222.
[^3]: Code, HiTS-zu-MHDBDB-Zuordnung, CLI-Presets und Test-Suite (179 Tests) unter [mhd-pos-tagging-benchmark](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark) (CC BY-NC-SA 4.0). Methodisch orientiert sich das Design an den EvaLatin-Kampagnen: Sprugnoli, R., Passarotti, M., Cecchini, F. M. und Pellegrini, M. (2020). Overview of the EvaLatin 2020 Evaluation Campaign. *LT4HALA @ LREC 2020*, S. 105–110.
[^4]: Roussel, A., Klein, T., Dipper, S., Wegera, K.-P. und Wich-Reif, C. (2024). *Referenzkorpus Mittelhochdeutsch (1050–1350), Version 2.1*. ISLRN 937-948-254-174-0. CC BY-SA 4.0. [https://www.linguistics.rub.de/rem/](https://www.linguistics.rub.de/rem/). Zur ReM-spezifischen Struktur der CorA-XML-Dateien siehe außerdem [CORA-XML-FORMAT.md](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/docs/CORA-XML-FORMAT.md).
[^5]: Die acht fest über `--documents` ausgewählten ReM-Texte umfassen 8.741 Gesamt-Tokens (7.531 auswertbar, 1.210 ausgeschlossen): drei Prosatexte (*Brieger Psalmenfragmente* `M040`, *Predigtfragmente* `M174`, *Pierpont Morgan-Bildbeischriften* `M255`), vier Verstexte (*Kaiserchronik A Fragment S* `M121S`, *Idsteiner Sprüche der Väter* `M114`, *Auslegung des Vaterunser* `M021`, *Pfaffe Lambrecht: Tobias* `M226`) und den *Bamberger Blutsegen* (`M033`) als Prosa-Vers-Mischform. Eine feste Auswahl statt zufälliger Stichproben verhindert Verschiebungen bei Parser-Änderungen.
[^6]: Vollständige Zuordnungstabelle unter [hits_to_mhdbdb.yaml](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/src/mhd_pos_benchmark/mapping/hits_to_mhdbdb.yaml) und Dokumentation unter [TAGSET-MAPPING.md](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/docs/TAGSET-MAPPING.md).
[^7]: Dipper, S., Donhauser, K., Klein, T., Linde, S., Müller, S. und Wegera, K.-P. (2013). HiTS: ein Tagset für historische Sprachstufen des Deutschen. *Journal for Language Technology and Computational Linguistics (JLCL)*, 28(1): 85–137.
[^8]: Im Gesamtkorpus deckt die Zuordnung 2.122.630 von 2.579.276 Tokens (82,3 %) ohne ein einziges ungemapptes Tag ab. Bewusst ausgeschlossen sind Interpunktion (`$_`), unannotierte Stellen (`--`), Fremdsprachliches (`FM`) und explizit mehrdeutige Konjunktionen (`KO*`). Drei der 19 MHDBDB-Kategorien (`CNJ`, `IPA`, `DIG`) haben keine direkte statische Entsprechung in HiTS und gehören daher nicht zum geschlossenen 16er-Ausgabeset.
[^9]: Die im Artikel als Orientierung genannten Signifikanzangaben stammen aus exakten zweiseitigen Binomial-McNemar-Tests auf den 7.531 gepaarten Token-Vorhersagen (McNemar, Q., 1947, *Psychometrika*, 12(2): 153–157; Konfidenzintervalle in Abbildung 2 nach Wilson, E. B., 1927, *JASA*, 22(158): 209–212). Zur statistischen Einschränkung wegen Token-Korrelation siehe den letzten Abschnitt. Ausgewählte Paarungen im 200-Token-Modus: `carbon-low` vs. `neon-medium` (*p* = 0,695), `neon-medium` vs. `neon-low` (*p* = 0,016), `gpt-6.3-astra` vs. `claude-fable-5-2` (*p* = 0,540).
[^10]: Im Detail betreffen die 58 bestätigten weiteren Richtlinienkonflikte im Spitzenlauf: 18× *sant*/*S.* (`ADJA` im ReM vs. `NAM` im Prompt, verteilt auf `M255`, `M174`, `M121S`, `M114`), 14× *niht*-Varianten (`NA` vs. `NEG` über fünf Texte), 18 substantivierte Adjektive (`ADJS` vs. `NOM` unter 22 `ADJ`-gegen-`NOM`-Fällen) sowie 8 flektierte Infinitive nach *ze* (`NA` vs. `VRB` unter 14 `NOM`-gegen-`VRB`-Fällen, neben 6 echten Substantiven wie *worhte*, „Furcht“). Zählt man alle fünf Fehlerpaare insgesamt als Obergrenze, ergeben sich bis zu 283 Fälle (49,8 %).
[^11]: Nur in einem Lauf (`gpt-6.2-sol`) lag der kurze 94-Token-*Bamberger Blutsegen* (84,04 %) unter den *Idsteiner Sprüchen der Väter* (85,98 %). In den *Idsteiner Sprüchen* annotiert das ReM 21 von 22 betroffenen Demonstrativa vor Nomen als substituierendes Demonstrativum (`DDS`) und 8 von 9 `ADV`-gegen-`PRP`-Fällen als getrennt geschriebenen Pronominaladverb-Teil (`PAVAP`).
[^12]: Zur Unterscheidung zwischen isoliertem Sprachmodell und umgebender Tool-Schicht siehe auch unseren früheren Beitrag [Asymmetric Amplification](https://dhcraft.org/excellence/blog/Asymmetric-Amplification/#understanding-llms--tooling-overview--ai--chatgpt--frontier-llm--llm--open-source--open-weights).
[^13]: Alle vier Rohmessungen der Claude-Code-Isolation sind im Entwicklungsjournal des Repositories (`docs/JOURNAL.md`) sowie im Isolation-Commit `e7932ca` dokumentiert (der Alias `fable` löste am 17.12.2026 zu `claude-fable-5-2` auf).
[^14]: Zum Konzept des *Critical-Expert-in-the-Loop* siehe auch [Promptotyping mit Claude Sonnet 4](https://dhcraft.org/excellence/blog/Critical-Vibing-Claude-4).
[^15]: In den 179 Dissensfällen des Volltext-Paars liegt `gemini-4-carbon-low` 99-mal richtig, `gpt-6.3-astra` 55-mal, und 25-mal verfehlen beide den Goldstandard (häufigste Paare: `ADJ`/`NOM` 25, `ADV`/`PRP` 25, `DET`/`PRO` 23). Bei 200-Token-Abschnitten erreicht die Paarung `gemini-4-carbon-low` + `claude-fable-5-2` 96,12 % Konsens (96,53 % bereinigte Obergrenze) bei 292 Dissensfällen.
[^16]: Beck, C. und Köllner, M. (2023). GHisBERT: Training BERT from scratch for lexical semantic investigations across historical German language stages. *Proceedings of LChange @ ACL 2023*, S. 33–45.
