---
layout: post
title: "Mittelhochdeutsch taggen mit Frontier-LLMs: Lehren aus zwölf Benchmark-Läufen auf historischen Handschriften"
author: "Christian Steiner"
date: 2026-12-18
published: false

# Spezifische Metadaten für diesen Post
citation:
  type: "blog-post"
  container-title: "Digital Humanities Craft"
  URL: "https://dhcraft.org/excellence/blog/MHD-POS-Benchmark"
  language: "de"
  abstract: "Wie gut bestimmen aktuelle LLMs historische Wortarten auf unnormalisierten mittelhochdeutschen Handschriften ohne Spezialtraining? In zwölf Durchläufen auf 7.531 handannotierten Wort-Tokens aus dem Referenzkorpus Mittelhochdeutsch (ReM v2.1) vergleiche ich neun Konfigurationen aus den Familien Gemini, GPT und Claude. Im Volltext-Modus erreicht gemini-4-carbon-low 92,46 % Genauigkeit (95,11 % ohne die 310 Hilfsverb-Formen des Korpus), während hohe Thinking-Stufen bei den beiden getesteten Gemini-4-Varianten in Timeouts laufen. Der Beitrag zeigt an konkreten Handschriften-Belegen, warum knapp die Hälfte der gezählten Abweichungen aus Richtlinienunterschieden entsteht, warum nur eines von drei getesteten Agentic Harnesses wirklich isoliert war und wie zwei LLM-Familien im Konsens eine kleine Prüfliste für Fachleute liefern."

dublin_core:
  creator: "Christian Steiner"
  publisher: "Digital Humanities Craft"
  subject: ["Applied Generative AI", "LLM", "Digital Humanities", "Middle High German", "POS Tagging", "Benchmarking", "Critical Expert in the Loop"]
  description: "Zwölf Benchmark-Läufe mit Gemini, GPT und Claude auf 7.531 handannotierten Wort-Tokens aus mittelhochdeutschen Handschriften: Lehren zu Modellwahl, Kontextlänge, Thinking-Stufen, Tagset-Konflikten und Harness-Isolation."
  type: "Blogpost"
  format: "text/html"
  rights: "CC BY 4.0"
  language: "de"

coins_data:
  rft_type: "blogPost"

website_title: "Digital Humanities Craft"
website_type: "Blog"
short_title: "Mittelhochdeutsch taggen mit Frontier-LLMs"
abstract: "Wie gut bestimmen aktuelle LLMs historische Wortarten auf unnormalisierten mittelhochdeutschen Handschriften ohne Spezialtraining? In zwölf Durchläufen auf 7.531 handannotierten Wort-Tokens aus dem Referenzkorpus Mittelhochdeutsch (ReM v2.1) vergleiche ich neun Konfigurationen aus den Familien Gemini, GPT und Claude. Im Volltext-Modus erreicht gemini-4-carbon-low 92,46 % Genauigkeit (95,11 % ohne die 310 Hilfsverb-Formen des Korpus), während hohe Thinking-Stufen bei den beiden getesteten Gemini-4-Varianten in Timeouts laufen. Der Beitrag zeigt an konkreten Handschriften-Belegen, warum knapp die Hälfte der gezählten Abweichungen aus Richtlinienunterschieden entsteht, warum nur eines von drei getesteten Agentic Harnesses wirklich isoliert war und wie zwei LLM-Familien im Konsens eine kleine Prüfliste für Fachleute liefern."

schema_type: "BlogPosting"
keywords: ["Applied Generative AI", "LLM", "Digital Humanities", "Mittelhochdeutsch", "POS-Tagging", "Benchmark", "ReM", "MHDBDB", "Critical-Expert-in-the-Loop"]
---

Ich hätte vor diesem Experiment wirklich nicht darauf gewettet, dass `gemini-4-carbon-low` am Ende ganz oben landet. Für meine Arbeit an der Mittelhochdeutschen Begriffsdatenbank (MHDBDB)[^1] mit knapp 700 TEI-Texten brauchte ich eine einfache, belastbare Antwort: Welches aktuelle LLM bestimmt historische Wortarten (Part-of-Speech, POS) heute am zuverlässigsten, und wie kann ich pragmatisch und mit dem niedrigstmöglichen finanziellen Aufwand automatisch taggen lassen?

Als historischer Orientierungswert galt bisher ein auf das Mittelhochdeutsche trainierter statistischer TreeTagger bei rund 91 % Genauigkeit[^2], allerdings auf anderen Texten und einem deutlich feineren Tagset. Für aktuelle LLMs fehlte bislang ein offener, reproduzierbarer Vergleich auf derselben historischen Textbasis. Deshalb habe ich einen offenen [mhd-pos-tagging-benchmark](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark)[^3] gebaut und zwölf vollständige Durchläufe über neun Konfigurationen der Familien Gemini, GPT und Claude durchgeführt.

Als Goldstandard dient das *Referenzkorpus Mittelhochdeutsch* (ReM v2.1)[^4] im Austauschformat [CorA-XML](https://cora.readthedocs.io/en/latest/). Es bewahrt diplomatische Handschriftenschreibung samt langem *s* (`ſ`), Ergänzungsklammern (`up[e]keit`) und Diakritika, während zusammengezogene Formen wie `anſine` in einzelne Wort-Tokens aufgelöst sind. Eine kurze Begriffsklärung vorweg: Wenn im Folgenden von *Wort-Tokens* im Korpus die Rede ist, sind linguistische Worteinheiten gemeint, nicht die Subwort-Tokens, mit denen ein LLM intern Text zerlegt und abrechnet (im Abschnitt zur Harness-Isolation tauchen später auch diese *LLM-Input-Tokens* auf). Ein kurzer Ausschnitt aus der *Kaiserchronik A* zeigt das Eingabeformat am vollständigen Satz:

- **Eingabe:** `1. druhte`, `2. ſi`, `3. an`, `4. ſine`, `5. bruſte` *(„drückte sie an seine Brust“, handschriftlich `anſine`)*
- **Ausgabe:** `["VRB", "PRO", "PRP", "POS", "NOM"]` *(Vollverb, Pronomen, Präposition, Possessivum, Substantiv)*

Eine wichtige Einschränkung zur Eingabe fiel erst bei der späteren Nachprüfung im Parser auf: Bei Wörtern, die in der Handschrift über einen Zeilenumbruch laufen, übergab der Parser nur den ersten Wortteil (`heili` statt `heiligo`, `uor` statt `uordûhta`, `be⸗` statt `be⸗[uan]gen`). Das betrifft 235 der 7.531 Wort-Tokens (3,12 %) quer über alle acht Texte. Auf diesen Wortfragmenten liegen die zwölf Läufe bei 64,3 bis 81,7 %, auf den übrigen 7.296 vollständigen Wörtern bei 90,8 bis 92,8 %. Alle Gesamtwerte unten sind deshalb untere Schätzungen, und ein Teil der gemessenen Modellunterschiede spiegelt wider, wie gut ein LLM ein Wort aus seiner ersten Silbe errät.

Alle zwölf Läufe arbeiteten auf denselben acht festen ReM-Texten mit 7.531 auswertbaren Wort-Tokens[^5]. Eine versionierte YAML-Zuordnungstabelle[^6] übersetzt alle 73 im ReM vorkommenden HiTS-Tags[^7] deterministisch auf 16 auswertbare MHDBDB-Wortarten[^8]. Jedes LLM erhielt denselben Instruktionstext und musste ausschließlich eine reine JSON-Liste mit exakt einem Tag pro Wort zurückgeben (bei Abweichungen wiederholt der Parser den Aufruf bis zu dreimal).

<figure style="margin:1.5rem 0;">
<img src="img/mhd-pos-pipeline.svg" alt="Pipeline des MHD-POS-Tagging-Benchmarks von ReM v2.1 CorA-XML über die HiTS-zu-MHDBDB-Zuordnung und Harness-Aufrufe bis zur Auswertung">
<figcaption class="image-caption">Abbildung 1: Aufbau der Benchmark-Pipeline von den diplomatischen ReM-v2.1-Daten über die deterministische Tagset-Zuordnung und Harness-Aufrufe (vollständig isoliert nur bei Claude Code) bis zur statistischen Auswertung.</figcaption>
</figure>

## Was die zwölf Läufe zeigen

Zur Einordnung der Namen: Bei Gemini 4 stehen `hydrogen`, `carbon` und `neon` für klein, mittel und groß. Die Zusätze `-low`, `-medium` und `-high` regeln die *Thinking-Stufe*, also wie viele interne Zwischenschritte das LLM vor der Antwort durchrechnet (andere Anbieter nennen das auch häufig *Reasoning*, und der Fachterminus dafür lautet *Test-Time Compute*[^9]). Dazu kommen zwei OpenAI-LLMs (`gpt-6.2-sol`, `gpt-6.3-astra`), zwei Anthropic-LLMs (`claude-fable-5-2`, `claude-opus-5-5-high`) und meine gespeicherte Referenz `gemini-3.1-pro-preview` vom März 2026.

Um die elf neuen Läufe ohne hohe API-Einzelabrechnung durchzuführen, habe ich die LLMs über Agentic Harnesses angesprochen: Kommandozeilen-Werkzeuge wie Claude Code, Codex und Antigravity, die ein LLM mit eigenen Anweisungen und Tools umgeben. Angemeldet habe ich mich dort jeweils mit einem bestehenden Abo, statt über die API abzurechnen. Die Spalte `Harness` hält fest, über welches dieser Werkzeuge ein Modell jeweils lief (warum das methodisch entscheidend ist, zeige ich weiter unten). Weil die Abschnittslänge die Ergebnisse nachweislich beeinflusst, trenne ich die Standardläufe (200 Wort-Tokens pro Aufruf) und die Volltext-Läufe (ganzes Dokument) in zwei getrennte Tabellen ohne durchlaufende Rangnummern.

**Standardvergleich (200 Wort-Tokens pro Aufruf, 42 Aufrufe je Lauf)**

| Modell | Harness | Roh | F1 | Ohne Hilfsverb | Zeit |
|---|---|---:|---:|---:|---:|
| `gemini-4-neon-medium` | `antigravity` | **92,09&nbsp;%** | 0,8863 | **94,72&nbsp;%** | 54m&nbsp;04s |
| `gemini-4-carbon-low` | `antigravity` | 92,01&nbsp;% | **0,8868** | 94,67&nbsp;% | **8m&nbsp;56s** |
| `gemini-4-neon-low` | `antigravity` | 91,74&nbsp;% | 0,8790 | 94,38&nbsp;% | 22m&nbsp;53s |
| `gpt-6.3-astra` | `codex` | 91,29&nbsp;% | 0,8730 | 93,95&nbsp;% | 14m&nbsp;27s |
| `claude-fable-5-2` | `claude` | 91,16&nbsp;% | 0,8681 | 93,84&nbsp;% | 16m&nbsp;42s |
| `gpt-6.2-sol` | `codex` | 90,65&nbsp;% | 0,8632 | 93,27&nbsp;% | 36m&nbsp;08s |
| `gemini-4-hydrogen-low` | `antigravity` | 90,61&nbsp;% | 0,8623 | 93,23&nbsp;% | 11m&nbsp;43s |
| `gemini-3.1-pro-preview` | gecacht | 90,08&nbsp;% | 0,8604 | 92,70&nbsp;% | gecacht |
| `claude-opus-5-5-high` | `antigravity` | 89,99&nbsp;% | 0,8534 | 92,60&nbsp;% | 21m&nbsp;42s |

**Volltext-Modus (ganzes Dokument bis 2.000 Wort-Tokens, 8 Aufrufe je Lauf)**

| Modell | Harness | Roh | F1 | Ohne Hilfsverb | Zeit |
|---|---|---:|---:|---:|---:|
| `gemini-4-carbon-low` | `antigravity` | **92,46&nbsp;%** | **0,8907** | **95,11&nbsp;%** | 26m&nbsp;41s |
| `gemini-4-neon-medium` | `antigravity` | 92,18&nbsp;% | 0,8875 | 94,83&nbsp;% | 20m&nbsp;55s |
| `gpt-6.3-astra` | `codex` | 91,87&nbsp;% | 0,8773 | 94,56&nbsp;% | **8m&nbsp;56s** |

<p class="image-caption" style="margin-top:0.5rem;text-align:left;">Tabelle 1: Alle zwölf Läufe auf denselben acht ReM-Texten (7.531 Wort-Tokens, Mehrheitsklassen-Baseline blind als Substantiv: 18,97 %). <code>Harness</code>: verwendeter Agentic Harness (<code>gecacht</code>: gespeicherte März-2026-Vorhersagen ohne Laufzeitmessung). <code>Roh</code>: Rohgenauigkeit, <code>F1</code>: Macro-F1 gleichgewichtet über alle 16 Wortarten, <code>Ohne Hilfsverb</code>: annahmefreie Genauigkeit auf den 7.221 Wort-Tokens ohne die 310 Hilfsverb-Formen des Korpus. Die Zeiten stammen aus den Protokollen der Auswertungssitzung (zweimal exakt 8m 56s ist belegt, künftige Läufe schreiben automatisch eine <code>run_metadata.json</code>).</p>

<figure style="margin:1.5rem 0;">
<img src="img/mhd-pos-results.svg" alt="Zweipanel-Diagramm: Oben Genauigkeit mit 95-Prozent-Wilson-Konfidenzintervallen für alle zwölf Läufe, unten gemessene Gesamtlaufzeit gegen Genauigkeit mit Pareto-Front">
<figcaption class="image-caption">Abbildung 2: Genauigkeit mit 95-%-Wilson-Konfidenzintervallen (oben, gestrichelte Linie = März-Referenz 90,08 %) und gemessene Gesamtlaufzeit gegen Genauigkeit (unten). Kreise = 200-Token-Abschnitte, Rauten = Volltext.</figcaption>
</figure>

Für eine strengere statistische Einordnung wurden alle Paarvergleiche nicht nur auf einzelnen Wort-Tokens (McNemar-Test), sondern auch per gepaartem Satz-Bootstrap (756 ReM-Sätze, 10.000 Resamples) und mit Holm-Bonferroni-Korrektur für Mehrfachtests geprüft[^10]. Im 200-Token-Modus überstehen 22 von 31 ursprünglich signifikanten Paaren beide Korrekturen. Das ergibt ein klareres Bild als rohe Rangzahlen: Die drei mittleren und großen Gemini-4-Läufe (`neon-medium`, `carbon-low`, `neon-low`) sind untereinander nicht belastbar unterscheidbar. Gegenüber `gpt-6.3-astra` und `claude-fable-5-2` (die untereinander gleichauf liegen, *p* = 0,54) halten nur die Vorsprünge von `neon-medium` und `carbon-low`, nicht der von `neon-low`. Im unteren Feld (`gpt-6.2-sol`, `gemini-4-hydrogen-low`, `gemini-3.1-pro-preview`, `claude-opus-5-5-high`) übersteht kein einziger Abstand die Korrektur. Gegenüber dem Vorgängermodell `gemini-3.1-pro-preview` gewinnt `gemini-4-carbon-low` im 200-Token-Modus knapp zwei Prozentpunkte (+1,93 Prozentpunkte).

Die auffälligste Zahl liegt in der Laufzeitspalte des 200-Token-Modus: `gemini-4-carbon-low` weicht dort nur um sechs Wörter vom schwereren `gemini-4-neon-medium` ab, erledigt den gesamten Lauf aber in knapp neun Minuten statt 54 Minuten. Erst der weitere Schritt hinunter auf das kleinste Modell `gemini-4-hydrogen-low` kostet spürbar Qualität (-1,39 Prozentpunkte) und war am Messtag sogar langsamer. Genau das zeigt, was die Laufzeit-Achse in Abbildung 2 unten misst: die gesamte Laufzeit von Start bis Ende im jeweiligen Agentic Harness samt Programmstart, Routing und Wartezeiten beim Anbieter, nicht die reine Rechenzeit des Modells.

Ein wichtiger Vorbehalt gehört direkt neben die Volltext-Tabelle: Im Volltext-Modus liegt `gemini-4-carbon-low` (92,46 %) zwar knapp vor `gemini-4-neon-medium` (92,18 %), der Unterschied beträgt aber nur 21 Wörter auf 7.531 Wort-Tokens. Bei einem einzelnen Durchlauf kann so ein kleiner Abstand genauso gut Zufall sein (statistisch nicht belastbar, *p* = 0,094). Belastbar im Volltext hält nur der Vorsprung von `gemini-4-carbon-low` vor `gpt-6.3-astra` (91,87 %), das am Messtag allerdings dreimal so schnell lief wie `carbon-low` im Volltext.

## Warum mehr Thinking an Grenzen stößt und ganzer Textkontext hilft

Bei Mathematik-, Logik- und Programmieraufgaben liefern mehr interne Zwischenschritte oft bessere Ergebnisse. Beim seriellen POS-Tagging diplomatischer Handschriften brachte mehr Thinking in meinen Läufen keinen nachweisbaren Vorteil. Bei `gemini-4-neon` (200-Token-Abschnitte) übersteht der kleine rechnerische Unterschied zwischen `medium` und `low` (+0,35 Prozentpunkte, unkorrigiert *p* = 0,016) die Holm-Korrektur nicht (*p* = 0,14), verdoppelt aber mehr als die Laufzeit (54 statt 23 Minuten). Höhere Stufen scheiterten praktisch an Timeouts: `gemini-4-carbon-medium` sowie die beiden getesteten `high`-Varianten (`neon-high` und `carbon-high`, `hydrogen-high` lief nicht) kamen nicht über den nur 94 Wörter langen *Bamberger Blutsegen* hinaus und liefen beim zweiten Text (*Predigtfragmente*) dreimal hintereinander ins 5-Minuten-Timeout. Selbst in einem Sondertest mit 15 Minuten (900 Sekunden) Timeout brauchte `gemini-4-carbon-high` für die 94 Wörter ca. fünf Minuten (308 Sekunden) und brach am zweiten Text erneut nach 15 Minuten ab. Für ein Korpus mit 700 Texten sind solche Hänger ein Ausschlusskriterium. Vermutlich hält sich das lange interne Prüfen an diplomatischen Sonderformen wie `up[e]keit` oder abgeschnittenen Wortfragmenten wie `be⸗` auf (gemessen sind nur die Timeouts selbst, nicht interne Denkspuren, und auf dem 94-Wörter-Einzeltext gaben alle acht großen Gemini-4-Konfigurationen zudem identische Vorhersagen aus, sodass dieser Einzeltext keinen eigenen Genauigkeitsvergleich trägt).

Ganz anders wirkt der Textkontext. Übergab ich jedes der acht Dokumente am Stück im Volltext-Modus (bis zu 1.619 Wort-Tokens bei den *Pierpont Morgan-Bildbeischriften*), liefen alle 24 Aufrufe ohne einzigen Zählfehler durch. Für zwei der drei getesteten LLMs übersteht der Volltext-Gewinn sowohl Satz-Bootstrap als auch Holm-Korrektur: `gpt-6.3-astra` stieg um +0,58 Prozentpunkte auf 91,87 % und `gemini-4-carbon-low` um +0,45 Prozentpunkte auf 92,46 %. Bei `gemini-4-neon-medium` blieb der Zuwachs von +0,09 Prozentpunkten statistisch unauffällig (*p* = 0,57).

Ein echter Satz aus den *Pierpont Morgan-Bildbeischriften* macht den Grund sofort greifbar. Genau nach Wort 200 schnitt der 200-Token-Modus mitten durch eine Satzverbindung:

> *„rebecca irme ſun iacob ein moſ **daz** | er z vor ſinen vat͛ trage“*  
> *(„Rebekka [bereitet] ihrem Sohn Jakob ein Mus, **damit** er es vor seinen Vater trage“, handschriftlich `erz`, aufgelöst in `er` + `z`)*

Ohne den folgenden Nebensatz tippten im 200-Token-Modus sowohl `gemini-4-carbon-low` als auch `gpt-6.3-astra` fälschlich auf Pronomen (`PRO`). Im Volltext sahen beide den ganzen Satz und korrigierten `daz` sofort auf unterordnende Konjunktion (`SCNJ`).

Während `gpt-6.3-astra` (-38 %) und `gemini-4-neon-medium` (-61 %) im Volltext zugleich deutlich schneller wurden, brauchte `gemini-4-carbon-low` dort deutlich länger (27 statt 9 Minuten). Warum ausgerechnet `carbon-low` langsamer statt schneller wurde, lässt sich aus den Harness-Läufen nicht direkt ablesen: Während `astra` und `neon` stark davon profitieren, dass nur noch 8 statt 42 einzelne Aufrufe gestartet werden, könnten bei `carbon-low` längere Ausgabesequenzen, mehr internes Thinking auf langen Eingaben oder schwankende Wartezeiten beim Anbieter diesen Vorteil wieder aufgezehrt haben - ein Effekt, den man im eigenen Setup mitmessen sollte. Methodisch entscheidend ist die Verschiebung im Ranking: Im Volltext zieht `gpt-6.3-astra` (91,87 %) an `gemini-4-neon-low` (200 Wort-Tokens, 91,74 %) vorbei und rückt auf 0,13 Prozentpunkte an `gemini-4-carbon-low` (200 Wort-Tokens) heran. Die Abschnittslänge wirkt damit als verzerrende Einflussgröße (*Confounder*).

## Fast die Hälfte der Fehler ist ein Regelstreit

Im besten Lauf (`gemini-4-carbon-low`, Volltext) weichen 568 von 7.531 Wort-Tokens vom gemappten ReM-Goldstandard ab. Ein Blick direkt in die Belege verschiebt das Bild.

<figure style="margin:1.5rem 0;">
<img src="img/mhd-pos-errors.svg" alt="Gestapelter Balken zur Aufteilung der 568 Fehler von gemini-4-carbon-low im Volltext-Modus: 268 Regelkonflikte laut Heuristik (47,2 Prozent) gegenüber 300 sprachlichen Fehlern und Übrigen (52,8 Prozent)">
<figcaption class="image-caption">Abbildung 3: Zerlegung aller 568 Abweichungen im Spitzenlauf (<code>gemini-4-carbon-low</code>, Volltext). Laut Satz-Heuristik entsteht knapp die Hälfte (47,2 %) aus dokumentierten Regelunterschieden zwischen HiTS und MHDBDB.</figcaption>
</figure>

Der größte Fehlerblock in jedem einzelnen Lauf ist Hilfsverb (`VEX`) als Vollverb (`VRB`) getaggt: 215 Wort-Tokens bei `gemini-4-carbon-low` (37,9 % aller Abweichungen) und 215 bis 219 bei allen übrigen LLMs. Ein Satzpaar erklärt das Muster:

- *„er **ist** komen“* („er ist gekommen“): in HiTS und MHDBDB ein Hilfsverb (`VEX`).
- *„er **ist** guot“* („er ist gut“): in HiTS weiterhin als Hilfsverb-Form klassifiziert, in der MHDBDB dagegen ein Vollverb (`VRB`).

HiTS markiert sämtliche Formen von *sîn*/*wësen* („sein“), *haben* und *wërden* wortartbezogen als Hilfsverb, auch als Kopula oder Besitzverb. Meine statische 1:1-Zuordnung leitet sie alle auf `VEX` weiter, während MHDBDB und Benchmark-Prompt `VEX` auf Hilfsverben mit Partizip II beschränken. Die 215 Fälle verteilen sich nach ReM-Lemma auf 162 Formen von *sîn*/*wësen*, 35 von *haben* und 18 von *wërden*. Eine automatische Satz-Heuristik im Benchmark-Repo (`mhd-bench vex-audit`, kein Handlabel) prüft anhand der ReM-Satzgrenzen, ob im selben Satz ein Partizip II steht: Nach der strengeren Regel (jedes der 97 Partizipien II beansprucht die nächste Hilfsverb-Form) fallen von den 215 Fällen im Spitzenlauf 210 auf Kopula oder Vollverb, nur 2 auf echte Hilfsverben und 3 auf offene Fälle (über alle zwölf Läufe 206 bis 211 Kopula/Vollverb und 2 bis 8 echte Hilfsverben)[^11]. Die annahmefreie Genauigkeit ohne sämtliche 310 Hilfsverb-Formen (auf den übrigen 7.221 Wort-Tokens) liegt im Spitzenlauf bei 95,11 % (Spanne je nach Auswertungsregel: 94,85 % bei weiter Regel, 95,20 % bei strenger Regel, 95,31 % bei pauschaler Gutschrift aller 215 Fälle).

Vier weitere dokumentierte Regelunterschiede kommen dazu[^12]: 18 Fälle von *sant*/*S.* vor Namen (*„S Peter“*, „Sankt Peter“: im ReM Adjektiv, im Prompt Eigenname), 14 frühmittelhochdeutsche Negationsformen (*„welle wir nicht“*, „wollen wir nicht“: im ReM historisches Substantiv „kein Ding“, in der MHDBDB Negation), 18 substantivierte Adjektive (*„allen ſinen heiligen“*, „allen seinen Heiligen“) und 8 flektierte Infinitive nach *ze* (*„ze helphanne“*, „zu helfen“). Zusammen mit den 210 heuristisch als Kopula/Vollverb bestimmten Fällen erklären 268 von 568 Abweichungen (47,2 %, pauschal bis 273 bzw. 48,1 %) reine Richtlinienunterschiede zwischen beiden Tagsets.

Wo die LLMs tatsächlich sprachlich stolpern, zeigen Gattung und Einzeltext. Prosa liegt in allen zwölf Läufen 2,7 bis 4,7 Prozentpunkte vor gereimter Versdichtung. Der schwierigste Text in elf von zwölf Läufen sind die *Idsteiner Sprüche der Väter* (88,35 % im Spitzenlauf bei 152 Abweichungen, maximal 88,43 % über alle Läufe)[^13]. Neben 60 weiteren Fällen des bekannten Hilfsverb-Konflikts (*„du habis ni so“*, „du hast nicht so“, und *„er wird cranc“*, „er wird schwach“) fallen dort zwei echte sprachliche Hürden auf: getrennt geschriebene Pronominaladverbien wie *„war umbe“* („warum“) oder *„da uone“* („davon“), deren zweiten Teil die LLMs als eigenständige Präposition lesen, und rheinfränkische Demonstrativa vor Substantiven wie *„an dir ſtrazin“* („auf dieser Straße“) oder *„wider deme lobe“* („gegen das Lob“). Im Gesamtkorpus bleibt genau diese Grenze zwischen Determinativ (`DET`) und Pronomen (`PRO`) bei Formen wie *der*, *diser*, *alle* und *manec* („mancher“, 61 Fälle) die häufigste echte Mehrdeutigkeit.

## Die eigene Harness-Falle: Zehn von zwölf Läufen waren nicht isoliert

Alle elf neuen Durchläufe liefen über Agentic Harnesses im Abo (`claude`, `codex`, Antigravity-CLI `agy`) statt über direkte API-Abrechnung. Das macht große Vergleiche in den DH bezahlbar, birgt aber eine gravierende Falle: Ein direkter API-Aufruf schickt nur den eigentlichen Prompt ans LLM. Agentic Harnesses sind dagegen komplette Programmier-Assistenten, die standardmäßig lokale Projektdateien (`CLAUDE.md`, `AGENTS.md`), Benutzerregeln, Skills und Werkzeuge automatisch in jede Anfrage mitsenden[^14]. Ohne wirksame Abschaltung führen zwei Forschende auf ihren Rechnern denselben Benchmark mit völlig unterschiedlichem Hintergrundkontext aus.

Bei Claude Code stieß ich nacheinander auf zwei Kontaminations-Ebenen: Im August 2026 beantwortete `claude -p` im Projektordner eine Kontrollfrage über das eigene Testkorpus aus der Repo-Doku und sendete 25.782 LLM-Input-Tokens Overhead mit. In einem leeren temporären Verzeichnis mit `--tools "" --strict-mcp-config` sank der Wert auf 1.814 LLM-Input-Tokens (im ausgelieferten Preset mit `--disable-slash-commands` auf 2.602), und auf die Kontrollfrage antwortete das Modell wie erwartet `NO-CONTEXT`[^15]. Bis Dezember wuchs mein persönliches Regel- und Skill-Setup unter `~/.claude/` stark an, und ein Vorab-Test an `claude-fable-5-2` zeigte selbst im leeren Verzeichnis wieder 16.079 LLM-Input-Tokens Overhead. Erst `--setting-sources ""` schaltete `user`-, `project`- und `local`-Konfigurationen ab und drückte den Wert auf 607 bis 741 LLM-Input-Tokens (gegenüber über 58.000 ohne Preset):

```bash
claude -p --output-format json --model claude-fable-5-2 \
  --tools "" --strict-mcp-config --disable-slash-commands \
  --setting-sources "" --system-prompt "$SYSTEM_PROMPT"
```

Eine gezielte Dreifach-Sonde am 18.12.2026 über alle drei CLI-Presets (Projektdatei, globale Benutzer-Anweisungen, Dateischreib-Tools) brachte dann die unangenehmste Entdeckung des ganzen Projekts: Nur `claude` war tatsächlich isoliert (Projektdatei: nein, Benutzer-Anweisungen: nein, Dateischreiben: nein). Sowohl `codex` als auch `antigravity` luden trotz leerem Arbeitsverzeichnis meine globale Benutzer-Anweisungsdatei (`AGENTS.md` bzw. `GEMINI.md`) in jeden Aufruf und gaben dem LLM Schreib-Werkzeuge. Das betrifft zehn der zwölf Läufe in Tabelle 1 (sieben über `antigravity`, drei über `codex`, wobei Projektdateien dort nur deshalb nicht gelesen wurden, weil der Ordner leer war, nicht durch ein Flag).

Im Benchmark-Repo ließ sich diese Lücke nur teilweise schließen: `codex` läuft inzwischen mit `--ignore-user-config --ignore-rules`, womit Schreib-Tools wegfallen, `AGENTS.md` lädt es aber weiterhin. Für `agy` existiert derzeit kein wirksames Flag gegen globale Benutzerregeln. Die Sonde beweist allerdings nur, dass der Benutzer-Kontext geladen wurde, nicht ob oder wie stark sich dadurch ein Genauigkeitswert verschoben hat (`codex` und `agy` geben in diesem Modus auch keine Input-Tokenzahl aus). Dennoch gilt: Der Vergleich zwischen `claude-fable-5-2` (isoliert) und allen zehn anderen Dezember-Läufen vermischt Modell, Wrapper und geladene Benutzer-Anweisungen. Alle Presets liegen offen in [cli_presets.py](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/src/mhd_pos_benchmark/adapters/cli_presets.py) zum Nachprüfen bereit.

## Zwei LLMs im Doppelpack und was dieser Test nicht beweist

Für ein langfristiges Korpusprojekt wie die MHDBDB zählt am Ende ein verlässlicher *Critical-Expert-in-the-Loop*-Workflow[^16]. Koppelt man meine beiden stärksten Volltext-LLMs aus unterschiedlichen Familien (`gemini-4-carbon-low` und `gpt-6.3-astra`), vergeben beide auf 97,6 % der Wort-Tokens (7.352 von 7.531) exakt dasselbe Tag - bei 93,4 % Rohgenauigkeit und maximal 96,3 % pauschal bereinigter Genauigkeit. Nur 2,4 % (179 Wörter) erzeugen Dissens[^17], und genau dort sammeln sich die echten philologischen Streitfälle (Adjektiv vs. Substantiv, Adverb vs. Präposition, Determinativ vs. Pronomen). Weil im Konsens bereinigt noch rund 3,7 % gemeinsame Fehler bleiben (roh 6,6 %), bleibt eine kleine menschliche Stichprobe sinnvoll, die eigentliche Prüfliste schrumpft aber drastisch.

Was dieser Benchmark ausdrücklich nicht beweist:

- Fehlende Isolation bei zehn von zwölf Läufen: Nur `claude` lief nachweislich isoliert. `antigravity` und `codex` luden globale Benutzer-Anweisungen und stellten Tools bereit, und die drei GPT-Läufe übernahmen zusätzlich die Thinking-Stufe `medium` aus meiner persönlichen Codex-Konfiguration.
- Abgeschnittene Wörter (3,12 %): 235 von 7.531 Wort-Tokens erreichten die LLMs durch Zeilenumbruch-Trennung nur als Wortanfang, sodass alle Genauigkeiten untere Schätzungen sind.
- Kleine Textbasis und Stichprobengrenze: Satz-Bootstrap (756 Sätze) und Holm-Korrektur sind gerechnet, auf der Ebene der nur acht Texte trägt eine Mehrfachtest-Korrektur aber nicht (ein einzelner Text kann Abstände kippen). Zudem sind die acht Texte keine entworfene Stichprobe, sondern die 8 von 10 Texten einer Zufallsauswahl, die der März-Lauf abschloss (die zwei längsten fielen weg, kein Text hat mehr als 1.775 Wort-Tokens). Soweit im ReM datiert, stammen die Werke aus dem 11./12. Jahrhundert (drei sind undatiert), während die Handschriften für 70,6 % der Wort-Tokens aus dem 13. Jahrhundert stammen. Geistliche Texte dominieren, höfische Epik und Fachprosa fehlen, und da ReM v2.1 seit 2024 offen im Netz liegt, ist Trainingsdaten-Kontamination nicht auszuschließen.
- Einzelläufe, Agentic Harnesses im Abo und fehlender Claude-Volltext: Jede Konfiguration lief einmal ohne feste Decoding-Parameter (`temperature=0`, Seed), Route und Temperatur des März-Laufs sind nicht protokolliert, die Laufzeiten enthalten Plattformrauschen, und `claude-fable-5-2` bekam noch keinen Volltext-Lauf.
- Indirekte Baselines: TreeTagger und historische Encoder wie GHisBERT[^18] liefen noch nicht im selben Setup mit, und die menschliche Inter-Annotator-Übereinstimmung im ReM ist für diese acht Texte unbekannt.

Für eigene DH-Projekte mit historischen Texten nehme ich vier robuste Praxiserfahrungen mit:

1. Ganze Dokumente übertrafen bei zwei von drei getesteten LLMs willkürliche 200-Token-Schnitte nachweislich, und die Abschnittslänge muss im Vergleich strikt konstant bleiben.
2. Hohe Thinking-Stufen sollte man auf historischer Orthographie zuerst an einem kleinen Text auf Timeouts testen.
3. Bevor Ranglisten entscheiden, trennt eine Belegprüfung (und idealerweise eine Satz-Heuristik) Richtlinienkonflikte von echten Sprachfehlern.
4. Bei Agentic Harnesses muss man Isolation für jedes Werkzeug einzeln messen statt annehmen: Ein leeres Verzeichnis allein isoliert kein LLM.

In der MHDBDB, wo TEI-Verweise auf das Wörterbuch (`@lemmaRef`) die möglichen Wortarten bereits eingrenzen, setze ich genau auf dieses Zusammenspiel: `gemini-4-carbon-low` im Volltext-Modus als Haupt-Tagger, ein zweites LLM aus einer anderen Familie für Streitfälle und menschliche Kontrolle auf der kleinen Restmenge.

## Selbst ausprobieren und nachnutzen

Der gesamte Benchmark steht offen unter CC BY-NC-SA 4.0 im GitHub-Repository [DigitalHumanitiesCraft/mhd-pos-tagging-benchmark](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark) bereit - inklusive der deterministischen HiTS-zu-MHDBDB-Zuordnung, aller CLI-Presets (wobei nur `claude` vollständig isoliert ist), der Analyse-Befehle (`mhd-bench compare --stats` für Satz-Bootstrap und Holm-Korrektur sowie `mhd-bench vex-audit` für die Hilfsverb-Heuristik), der eingefrorenen Vorhersagen der zwölf Läufe (`runs/paper-2026-12/`) samt Reproduktions-Skript (`scripts/reproduce_paper_2026_12.sh`) und einer umfangreichen Test-Suite. Wer eigene LLMs oder eigene historische Texte gegen das ReM prüfen möchte, kann das Setup direkt lokal ausführen und alle Zahlen ohne eigenen Modellaufruf nachrechnen. Ein interaktives Web-Frontend zum Erkunden der Ranglisten, Fehlerpaare und Handschriften-Belege direkt im Browser ist bereits in Arbeit.

<details>
<summary>Zum Nachrechnen: vollständiger Benchmark-Prompt und technische Übergabe</summary>

Alle LLMs erhielten denselben aufgabenspezifischen Instruktionstext aus [prompt_template.py](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/src/mhd_pos_benchmark/adapters/prompt_template.py). Claude Code übergibt diesen Block getrennt über `--system-prompt`, während die Harnesses von Antigravity und Codex ihn aus Kompatibilitätsgründen als `REFERENCE`-Abschnitt hinter die nummerierte Wortliste in den normalen Prompt einbetten.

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
[^3]: Code, HiTS-zu-MHDBDB-Zuordnung, CLI-Presets, eingefrorene Vorhersagen und Test-Suite unter [mhd-pos-tagging-benchmark](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark) (CC BY-NC-SA 4.0). Methodisch orientiert sich das Design an den EvaLatin-Kampagnen: Sprugnoli, R., Passarotti, M., Cecchini, F. M. und Pellegrini, M. (2020). Overview of the EvaLatin 2020 Evaluation Campaign. *LT4HALA @ LREC 2020*, S. 105–110.
[^4]: Roussel, A., Klein, T., Dipper, S., Wegera, K.-P. und Wich-Reif, C. (2024). *Referenzkorpus Mittelhochdeutsch (1050–1350), Version 2.1*. ISLRN 937-948-254-174-0. CC BY-SA 4.0. [https://www.linguistics.rub.de/rem/](https://www.linguistics.rub.de/rem/). Zur ReM-spezifischen Struktur der CorA-XML-Dateien siehe außerdem [CORA-XML-FORMAT.md](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/docs/CORA-XML-FORMAT.md).
[^5]: Die acht fest über `--documents` ausgewählten ReM-Texte umfassen 8.741 Gesamt-Wort-Tokens (7.531 auswertbar, 1.210 ausgeschlossen): drei Prosatexte (*Brieger Psalmenfragmente* `M040`, *Predigtfragmente* `M174`, *Pierpont Morgan-Bildbeischriften* `M255`), vier Verstexte (*Kaiserchronik A Fragment S* `M121S`, *Idsteiner Sprüche der Väter* `M114`, *Auslegung des Vaterunser* `M021`, *Pfaffe Lambrecht: Tobias* `M226`) und den *Bamberger Blutsegen* (`M033`) als Prosa-Vers-Mischform.
[^6]: Vollständige Zuordnungstabelle unter [hits_to_mhdbdb.yaml](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/src/mhd_pos_benchmark/mapping/hits_to_mhdbdb.yaml) und Dokumentation unter [TAGSET-MAPPING.md](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/docs/TAGSET-MAPPING.md).
[^7]: Dipper, S., Donhauser, K., Klein, T., Linde, S., Müller, S. und Wegera, K.-P. (2013). HiTS: ein Tagset für historische Sprachstufen des Deutschen. *Journal for Language Technology and Computational Linguistics (JLCL)*, 28(1): 85–137.
[^8]: Im Gesamtkorpus (406 Dokumente, 2.579.276 Wort-Tokens) deckt die Zuordnung 2.122.630 Wort-Tokens (82,3 %) ohne ungemapptes Tag ab. Bewusst ausgeschlossen sind Interpunktion (`$_`), unannotierte Stellen (`--`), Fremdsprachliches (`FM`) und explizit mehrdeutige Konjunktionen (`KO*`). Drei der 19 MHDBDB-Kategorien (`CNJ`, `IPA`, `DIG`) haben keine direkte statische Entsprechung in HiTS und gehören nicht zum geschlossenen 16er-Ausgabeset.
[^9]: Zum Paradigma des *Test-Time Compute* (mehr Rechenzeit bei der Antwortgenerierung statt größerer Modellgewichte) siehe Snell, C., Lee, J., Xu, K. und Kumar, A. (2024). Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters. *arXiv:2408.03314*, [https://arxiv.org/abs/2408.03314](https://arxiv.org/abs/2408.03314), sowie die Einordnung von Reasoning-Modellen im DHCraft-Beitrag [System 1.42](https://dhcraft.org/excellence/blog/System1-42/).
[^10]: Alle Paarvergleiche wurden auf drei Ebenen gerechnet: exakter Binomial-McNemar-Test auf den 7.531 Wort-Tokens (McNemar, Q., 1947, *Psychometrika*, 12(2): 153–157; Konfidenzintervalle in Abbildung 2 nach Wilson, E. B., 1927, *JASA*, 22(158): 209–212), gepaarter Cluster-Bootstrap über 756 ReM-Sätze (10.000 Resamples, innerhalb der Texte gezogen) und Holm-Bonferroni-Korrektur innerhalb dreier fester Vergleichsfamilien (200-Token-Abschnitte: 22 von 31 unkorrigiert signifikanten Paaren halten; Volltext: 1 von 3 hält; Volltext gegen 200 beim selben Modell: 2 von 3 halten).
[^11]: Die 310 Hilfsverb-Formen (`VA*`) der acht Texte teilen sich nach der strengeren Satz-Heuristik auf 216 Kopula/Vollverb, 90 echte Hilfsverben und 4 offene Fälle (nach der weiteren Regel - irgendein Partizip II im Satz - 189, 118 und 3, wobei beide Regeln bei 28 von 310 Fällen uneins sind).
[^12]: Im Detail betreffen die 58 bestätigten weiteren Richtlinienkonflikte im Spitzenlauf: 18× *sant*/*S.* (`ADJA` im ReM vs. `NAM` im Prompt, verteilt auf `M255`, `M174`, `M121S`, `M114`), 14× *niht*-Varianten (`NA` vs. `NEG` über fünf Texte), 18 substantivierte Adjektive (`ADJS` vs. `NOM` unter 22 `ADJ`-gegen-`NOM`-Fällen) sowie 8 flektierte Infinitive nach *ze* (`NA` vs. `VRB` unter 14 `NOM`-gegen-`VRB`-Fällen, neben 6 echten Substantiven wie *worhte*, „Furcht“).
[^13]: Nur in einem Lauf (`gpt-6.2-sol`) lag der kurze 94-Wörter-*Bamberger Blutsegen* (84,04 %) unter den *Idsteiner Sprüchen der Väter* (85,98 %). In den *Idsteiner Sprüchen* annotiert das ReM 21 von 22 betroffenen Demonstrativa vor Nomen als substituierendes Demonstrativum (`DDS`) und 8 von 9 `ADV`-gegen-`PRP`-Fällen als getrennt geschriebenen Pronominaladverb-Teil (`PAVAP`).
[^14]: Zur Unterscheidung zwischen isoliertem LLM und umgebender Tool-Schicht siehe [Asymmetric Amplification](https://dhcraft.org/excellence/blog/Asymmetric-Amplification/#understanding-llms--tooling-overview--ai--chatgpt--frontier-llm--llm--open-source--open-weights).
[^15]: Alle Rohmessungen der Claude-Code-Isolation sowie die Dreifach-Sonde vom 18.12.2026 für alle drei Harnesses sind im Entwicklungsjournal (`docs/JOURNAL.md`) und in `docs/isolation-probe-2026-12-18.json` im Benchmark-Repository dokumentiert (Commit `e7932ca` bzw. Welle-1-Update, der Alias `fable` löste am 17.12.2026 zu `claude-fable-5-2` auf).
[^16]: Zum Konzept des *Critical-Expert-in-the-Loop* siehe [Promptotyping mit Claude Sonnet 4](https://dhcraft.org/excellence/blog/Critical-Vibing-Claude-4).
[^17]: In den 179 Dissensfällen liegt `gemini-4-carbon-low` 99-mal richtig, `gpt-6.3-astra` 55-mal, und 25-mal verfehlen beide den Goldstandard (häufigste Paare: `ADJ`/`NOM` 25, `ADV`/`PRP` 25, `DET`/`PRO` 23). Bei 200-Token-Abschnitten erreicht `gemini-4-carbon-low` + `claude-fable-5-2` 96,12 % Konsens (maximal 96,53 % pauschal bereinigte Genauigkeit) bei 292 Dissensfällen.
[^18]: Beck, C. und Köllner, M. (2023). GHisBERT: Training BERT from scratch for lexical semantic investigations across historical German language stages. *Proceedings of LChange @ ACL 2023*, S. 33–45.
