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
  abstract: "Wie gut bestimmen aktuelle LLMs historische Wortarten auf unnormalisierten mittelhochdeutschen Handschriften ohne Spezialtraining? In zwölf Durchläufen auf 7.531 handannotierten Wort-Tokens aus dem Referenzkorpus Mittelhochdeutsch (ReM v2.1) vergleiche ich neun Konfigurationen aus den Familien Gemini, GPT und Claude. Im Volltext-Modus erreicht gemini-4-carbon-low 92,46 % Genauigkeit (maximal 95,31 % ohne einen bekannten Hilfsverb-Konflikt zwischen zwei Tagsets), während hohe Thinking-Stufen bei den beiden getesteten Gemini-4-Varianten in Timeouts laufen. Der Beitrag zeigt an konkreten Handschriften-Belegen, warum knapp die Hälfte der gezählten Fehler aus Richtlinienunterschieden entsteht, wie Coding-CLIs Benchmarks durch versteckten Kontext verzerren können und wie zwei LLM-Familien im Konsens eine kleine Prüfliste für Fachleute liefern."

dublin_core:
  creator: "Christian Steiner"
  publisher: "Digital Humanities Craft"
  subject: ["Applied Generative AI", "LLM", "Digital Humanities", "Middle High German", "POS Tagging", "Benchmarking", "Critical Expert in the Loop"]
  description: "Zwölf Benchmark-Läufe mit Gemini, GPT und Claude auf 7.531 handannotierten Wort-Tokens aus mittelhochdeutschen Handschriften: Lehren zu Modellwahl, Kontextlänge, Thinking-Stufen, Tagset-Konflikten und CLI-Isolation."
  type: "Blogpost"
  format: "text/html"
  rights: "CC BY 4.0"
  language: "de"

coins_data:
  rft_type: "blogPost"

website_title: "Digital Humanities Craft"
website_type: "Blog"
short_title: "Mittelhochdeutsch taggen mit Frontier-LLMs"
abstract: "Wie gut bestimmen aktuelle LLMs historische Wortarten auf unnormalisierten mittelhochdeutschen Handschriften ohne Spezialtraining? In zwölf Durchläufen auf 7.531 handannotierten Wort-Tokens aus dem Referenzkorpus Mittelhochdeutsch (ReM v2.1) vergleiche ich neun Konfigurationen aus den Familien Gemini, GPT und Claude. Im Volltext-Modus erreicht gemini-4-carbon-low 92,46 % Genauigkeit (maximal 95,31 % ohne einen bekannten Hilfsverb-Konflikt zwischen zwei Tagsets), während hohe Thinking-Stufen bei den beiden getesteten Gemini-4-Varianten in Timeouts laufen. Der Beitrag zeigt an konkreten Handschriften-Belegen, warum knapp die Hälfte der gezählten Fehler aus Richtlinienunterschieden entsteht, wie Coding-CLIs Benchmarks durch versteckten Kontext verzerren können und wie zwei LLM-Familien im Konsens eine kleine Prüfliste für Fachleute liefern."

schema_type: "BlogPosting"
keywords: ["Applied Generative AI", "LLM", "Digital Humanities", "Mittelhochdeutsch", "POS-Tagging", "Benchmark", "ReM", "MHDBDB", "Critical-Expert-in-the-Loop"]
---

Ich hätte vor diesem Experiment wirklich nicht darauf gewettet, dass `gemini-4-carbon-low` am Ende ganz oben landet. Für meine Arbeit an der Mittelhochdeutschen Begriffsdatenbank (MHDBDB)[^1] mit knapp 700 TEI-Texten brauchte ich eine einfache, belastbare Antwort: Welches aktuelle LLM bestimmt historische Wortarten (Part-of-Speech, POS) heute am zuverlässigsten, und wie kann ich pragmatisch und mit dem niedrigstmöglichen finanziellen Aufwand automatisch taggen lassen?

Als historischer Orientierungswert galt bisher ein auf das Mittelhochdeutsche trainierter statistischer TreeTagger bei rund 91 % Genauigkeit[^2], allerdings auf anderen Texten und einem deutlich feineren Tagset. Für aktuelle LLMs fehlte bislang ein offener, reproduzierbarer Vergleich auf derselben historischen Textbasis. Deshalb habe ich meinen offenen [mhd-pos-tagging-benchmark](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark)[^3] gebaut und zwölf vollständige Durchläufe über neun Konfigurationen der Familien Gemini, GPT und Claude durchgeführt.

Als Goldstandard dient das *Referenzkorpus Mittelhochdeutsch* (ReM v2.1)[^4] im Austauschformat [CorA-XML](https://cora.readthedocs.io/en/latest/). Es bewahrt diplomatische Handschriftenschreibung samt langem *s* (`ſ`), Ergänzungsklammern (`up[e]keit`), Diakritika und Zeilenumbruch-Markern (`be⸗`), während zusammengezogene Formen wie `anſine` in einzelne Wort-Tokens aufgelöst sind. Eine kurze Begriffsklärung vorweg: Wenn im Folgenden von *Wort-Tokens* im Korpus die Rede ist, sind linguistische Worteinheiten gemeint, nicht die Subwort-Tokens, mit denen ein LLM intern Text zerlegt und abrechnet (im Abschnitt zur CLI-Isolation tauchen später auch diese *LLM-Input-Tokens* auf). Ein kurzer Ausschnitt aus der *Kaiserchronik A* zeigt, was jedes LLM tatsächlich sieht:

- **Eingabe:** `1. druhte`, `2. ſi`, `3. an`, `4. ſine`, `5. bruſte` *(„drückte sie an seine Brust“, handschriftlich `anſine`)*
- **Ausgabe:** `["VRB", "PRO", "PRP", "POS", "NOM"]` *(Vollverb, Pronomen, Präposition, Possessivum, Substantiv)*

Alle zwölf Läufe arbeiteten auf denselben acht festen ReM-Texten mit 7.531 auswertbaren Wort-Tokens[^5]. Eine versionierte YAML-Zuordnungstabelle[^6] übersetzt alle 73 im ReM vorkommenden HiTS-Tags[^7] deterministisch auf 16 auswertbare MHDBDB-Wortarten[^8]. Jedes LLM erhielt denselben Instruktionstext und musste ausschließlich eine reine JSON-Liste mit exakt einem Tag pro Wort zurückgeben (bei Abweichungen wiederholt der Parser den Aufruf bis zu dreimal).

<figure>
<img src="img/mhd-pos-pipeline.svg" alt="Pipeline des MHD-POS-Tagging-Benchmarks von ReM v2.1 CorA-XML über die HiTS-zu-MHDBDB-Zuordnung und isolierte CLI-Aufrufe bis zur Auswertung">
<figcaption>Abbildung 1: Aufbau der Benchmark-Pipeline von den diplomatischen ReM-v2.1-Daten über die deterministische Tagset-Zuordnung und CLI-Aufrufe bis zur statistischen Auswertung.</figcaption>
</figure>

## Was die zwölf Läufe zeigen

Zur Einordnung der Namen: Bei Gemini 4 stehen `hydrogen`, `carbon` und `neon` für klein, mittel und groß. Die Zusätze `-low`, `-medium` und `-high` regeln die *Thinking-Stufe*, also wie viele interne Zwischenschritte das LLM vor der Antwort durchrechnet (andere Anbieter nennen das auch häufig *Reasoning*, und der Fachterminus dafür lautet *Test-Time Compute*[^9]). Dazu kommen zwei OpenAI-LLMs (`gpt-6.2-sol`, `gpt-6.3-astra`), zwei Anthropic-LLMs (`claude-fable-5-2`, `claude-opus-5-5-high`) und meine gespeicherte Referenz `gemini-3.1-pro-preview` vom März 2026.

Um die elf neuen Läufe ohne hohe API-Einzelabrechnung durchzuführen, habe ich die LLMs über bestehende Kommandozeilen-Abos (*Abo-CLIs* wie Claude Code, Codex und Antigravity) angesprochen. Die Spalte `CLI-Route` in Tabelle 1 hält fest, über welches dieser Werkzeuge ein Modell jeweils lief (warum das methodisch wichtig ist, zeige ich weiter unten).

| Rang | Modell | Abschnittslänge | CLI-Route | Genauigkeit | Macro-F1 | Ohne Hilfsverb-Konflikt | Laufzeit |
|---:|---|---:|---|---:|---:|---:|---:|
| 1 | `gemini-4-carbon-low` | Volltext (bis 2.000) | `antigravity` | **92,46 %** | **0,8907** | **95,31 %** | 26m 41s |
| 2 | `gemini-4-neon-medium` | Volltext (bis 2.000) | `antigravity` | 92,18 % | 0,8875 | 95,05 % | 20m 55s |
| 3 | `gemini-4-neon-medium` | 200 Wort-Tokens | `antigravity` | 92,09 % | 0,8863 | 94,94 % | 54m 04s |
| 4 | `gemini-4-carbon-low` | 200 Wort-Tokens | `antigravity` | 92,01 % | 0,8868 | 94,89 % | **8m 56s** |
| 5 | `gpt-6.3-astra` | Volltext (bis 2.000) | `codex` | 91,87 % | 0,8773 | 94,78 % | **8m 56s** |
| 6 | `gemini-4-neon-low` | 200 Wort-Tokens | `antigravity` | 91,74 % | 0,8790 | 94,60 % | 22m 53s |
| 7 | `gpt-6.3-astra` | 200 Wort-Tokens | `codex` | 91,29 % | 0,8730 | 94,18 % | 14m 27s |
| 8 | `claude-fable-5-2` | 200 Wort-Tokens | `claude` | 91,16 % | 0,8681 | 94,06 % | 16m 42s |
| 9 | `gpt-6.2-sol` | 200 Wort-Tokens | `codex` | 90,65 % | 0,8632 | 93,53 % | 36m 08s |
| 10 | `gemini-4-hydrogen-low` | 200 Wort-Tokens | `antigravity` | 90,61 % | 0,8623 | 93,51 % | 11m 43s |
| 11 | `gemini-3.1-pro-preview` | 200 Wort-Tokens | gecacht (März 2026) | 90,08 % | 0,8604 | 92,96 % | gecacht |
| 12 | `claude-opus-5-5-high` | 200 Wort-Tokens | `antigravity` | 89,99 % | 0,8534 | 92,86 % | 21m 42s |

*Tabelle 1: Alle zwölf Läufe auf denselben acht ReM-Texten (7.531 Wort-Tokens, Mehrheitsklassen-Baseline blind als Substantiv: 18,97 %). `Macro-F1` gewichtet alle 16 Wortarten gleich. `CLI-Route` nennt das verwendete Kommandozeilen-Werkzeug (`gecacht`: gespeicherte März-Vorhersagen ohne neue Laufzeitmessung). „Ohne Hilfsverb-Konflikt“ rechnet pauschal alle `VEX`-gegen-`VRB`-Abweichungen heraus (Maximalwert).*

<figure>
<img src="img/mhd-pos-results.svg" alt="Zweipanel-Diagramm: Links Genauigkeit mit 95-Prozent-Wilson-Konfidenzintervallen für alle zwölf Läufe, rechts gemessene Gesamtlaufzeit gegen Genauigkeit mit Pareto-Front">
<figcaption>Abbildung 2: Genauigkeit mit 95-%-Wilson-Konfidenzintervallen (links, gestrichelte Linie = März-Referenz 90,08 %) und gemessene Gesamtlaufzeit gegen Genauigkeit (rechts). Kreise = 200-Token-Abschnitte (<code>c200</code>), Rauten = Volltext (<code>c2000</code>).</figcaption>
</figure>

Bei identischen 200-Token-Abschnitten (42 Aufrufe pro Durchlauf) belegen die drei mittleren und großen Gemini-4-Konfigurationen die Plätze 1 bis 3. Gegenüber dem Vorgängermodell `gemini-3.1-pro-preview` gewinnt `gemini-4-carbon-low` knapp zwei Prozentpunkte (+1,93 Prozentpunkte) und liegt vor OpenAI (`gpt-6.3-astra`) und Anthropic (`claude-fable-5-2`), die untereinander gleichauf liegen[^10].

Die auffälligste Zahl liegt in der Laufzeitspalte des 200-Token-Modus: `gemini-4-carbon-low` weicht dort nur um sechs Wörter vom schwereren `gemini-4-neon-medium` ab, erledigt den gesamten Lauf aber in knapp neun Minuten statt 54 Minuten. Erst der weitere Schritt hinunter auf das kleinste Modell `gemini-4-hydrogen-low` kostet spürbar Qualität (-1,39 Prozentpunkte) und war am Messtag sogar langsamer. Genau das zeigt, was die Laufzeit-Achse in Abbildung 2 rechts misst: die gesamte Laufzeit von Start bis Ende im jeweiligen Abo-CLI samt Programmstart, Routing und Wartezeiten beim Anbieter, nicht die reine Rechenzeit des Modells.

Ein wichtiger Vorbehalt gehört direkt neben die Rangliste: Im Volltext-Modus liegt `gemini-4-carbon-low` (92,46 %) zwar knapp vor `gemini-4-neon-medium` (92,18 %), der Unterschied beträgt aber nur 21 Wörter auf 7.531 Wort-Tokens. Bei einem einzelnen Durchlauf kann so ein kleiner Abstand genauso gut Zufall sein (statistisch nicht belastbar, *p* = 0,094). Auch `gpt-6.3-astra` kommt im Volltext auf 91,87 % und war dabei dreimal so schnell wie `gemini-4-carbon-low` im Volltext.

## Warum mehr Thinking an Grenzen stößt und ganzer Textkontext hilft

Bei Mathematik-, Logik- und Programmieraufgaben liefern mehr interne Zwischenschritte oft bessere Ergebnisse. Beim seriellen POS-Tagging diplomatischer Handschriften kippt dieser Effekt schnell. Bei `gemini-4-neon` bringt der Schritt von `low` auf `medium` (200-Token-Abschnitte) nur +0,35 Prozentpunkte bei mehr als doppelter Laufzeit (54 statt 23 Minuten). Höhere Stufen scheiterten praktisch komplett: `gemini-4-carbon-medium` sowie die beiden getesteten `high`-Varianten (`neon-high` und `carbon-high`, `hydrogen-high` lief nicht) kamen nicht über den nur 94 Wörter langen *Bamberger Blutsegen* hinaus und liefen beim zweiten Text (*Predigtfragmente*) dreimal hintereinander ins 5-Minuten-Timeout. Selbst in einem Sondertest mit 15 Minuten (900 Sekunden) Timeout brauchte `gemini-4-carbon-high` für die 94 Wörter ca. fünf Minuten (308 Sekunden), erreichte exakt dieselben 90,43 % wie `low` und `medium` und brach am zweiten Text erneut nach 15 Minuten ab. Für ein Korpus mit 700 Texten sind solche Hänger ein Ausschlusskriterium. Vermutlich hält sich das lange interne Prüfen zu lange an diplomatischen Sonderformen wie `up[e]keit` oder `be⸗` auf (gemessen sind die Timeouts selbst, nicht interne Denkspuren).

Ganz anders wirkt der Textkontext. Übergab ich jedes der acht Dokumente am Stück im Volltext-Modus (bis zu 1.619 Wort-Tokens bei den *Pierpont Morgan-Bildbeischriften*), liefen alle 24 Aufrufe ohne einzigen Zählfehler durch, und alle drei getesteten LLMs verbesserten sich: `gemini-4-carbon-low` um +0,45 Prozentpunkte auf 92,46 %, `gpt-6.3-astra` um +0,58 Prozentpunkte auf 91,87 % und `gemini-4-neon-medium` um +0,09 Prozentpunkte auf 92,18 %.

Ein echter Satz aus den *Pierpont Morgan-Bildbeischriften* macht den Grund sofort greifbar. Genau nach Wort 200 schnitt der 200-Token-Modus mitten durch eine Satzverbindung:

> *„rebecca irme ſun iacob ein moſ **daz** | er z vor ſinen vat͛ trage“*  
> *(„Rebekka [bereitet] ihrem Sohn Jakob ein Mus, **damit** er es vor seinen Vater trage“, handschriftlich `erz`, aufgelöst in `er` + `z`)*

Ohne den folgenden Nebensatz tippten im 200-Token-Modus sowohl `gemini-4-carbon-low` als auch `gpt-6.3-astra` fälschlich auf Pronomen (`PRO`). Im Volltext sahen beide den ganzen Satz und korrigierten `daz` sofort auf unterordnende Konjunktion (`SCNJ`).

Während `gpt-6.3-astra` (-38 %) und `gemini-4-neon-medium` (-61 %) im Volltext zugleich deutlich schneller wurden, brauchte `gemini-4-carbon-low` dort deutlich länger (27 statt 9 Minuten). Warum ausgerechnet `carbon-low` langsamer statt schneller wurde, lässt sich aus den Abo-CLI-Läufen nicht direkt ablesen: Während `astra` und `neon` stark davon profitieren, dass nur noch 8 statt 42 einzelne Aufrufe gestartet werden, könnten bei `carbon-low` längere Ausgabesequenzen, mehr internes Thinking auf langen Eingaben oder schwankende Wartezeiten beim Anbieter diesen Vorteil wieder aufgezehrt haben - ein Effekt, den man im eigenen Setup mitmessen sollte. Methodisch entscheidend ist die Verschiebung im Ranking: Im Volltext zieht `gpt-6.3-astra` (91,87 %) an `gemini-4-neon-low` (200 Wort-Tokens, 91,74 %) vorbei und rückt auf 0,13 Prozentpunkte an `gemini-4-carbon-low` (200 Wort-Tokens) heran. Die Abschnittslänge wirkt damit als verzerrende Einflussgröße (*Confounder*).

## Fast die Hälfte der Fehler ist ein Regelstreit

Im besten Lauf (`gemini-4-carbon-low`, Volltext) weichen 568 von 7.531 Wort-Tokens vom gemappten ReM-Goldstandard ab. Ein Blick direkt in die Belege verschiebt das Bild.

<figure>
<img src="img/mhd-pos-errors.svg" alt="Gestapelter Balken zur Aufteilung der 568 Fehler von gemini-4-carbon-low im Volltext-Modus: 273 Tagset- und Richtlinienkonflikte (48,1 Prozent) gegenüber 295 sprachlichen Fehlern (51,9 Prozent)">
<figcaption>Abbildung 3: Zerlegung aller 568 Abweichungen im Spitzenlauf (<code>gemini-4-carbon-low</code>, Volltext). Knapp die Hälfte entsteht aus dokumentierten Regelunterschieden zwischen HiTS und MHDBDB.</figcaption>
</figure>

Der größte Fehlerblock in jedem einzelnen Lauf ist Hilfsverb (`VEX`) als Vollverb (`VRB`) getaggt: 215 Wort-Tokens bei `gemini-4-carbon-low` (37,9 % aller Abweichungen) und 215 bis 219 bei allen übrigen LLMs. Ein Satzpaar erklärt das Muster:

- *„er **ist** komen“* („er ist gekommen“): in HiTS und MHDBDB ein Hilfsverb (`VEX`).
- *„er **ist** guot“* („er ist gut“): in HiTS weiterhin als Hilfsverb-Form klassifiziert, in der MHDBDB dagegen ein Vollverb (`VRB`).

HiTS markiert sämtliche Formen von *sîn*/*wësen* („sein“), *haben* und *wërden* wortartbezogen als Hilfsverb, auch als Kopula oder Besitzverb. Meine statische 1:1-Zuordnung leitet sie alle auf `VEX` weiter, während MHDBDB und Benchmark-Prompt `VEX` auf Hilfsverben mit Partizip II beschränken. Die 215 Fälle verteilen sich nach ReM-Lemma auf 162 Formen von *sîn*/*wësen*, 35 von *haben* und 18 von *wërden*. Rechnet man diesen Block pauschal heraus, erreicht `gemini-4-carbon-low` maximal 95,31 % Genauigkeit - ein Idealwert, weil einzelne echte Hilfsverb-Fehler dabei mitgutgeschrieben werden und nicht manuell aussortiert wurden.

Vier weitere dokumentierte Regelunterschiede kommen dazu[^11]: 18 Fälle von *sant*/*S.* vor Namen (*„S Peter“*, „Sankt Peter“: im ReM Adjektiv, im Prompt Eigenname), 14 frühmittelhochdeutsche Negationsformen (*„welle wir nicht“*, „wollen wir nicht“: im ReM historisches Substantiv „kein Ding“, in der MHDBDB Negation), 18 substantivierte Adjektive (*„allen ſinen heiligen“*, „allen seinen Heiligen“) und 8 flektierte Infinitive nach *ze* (*„ze helphanne“*, „zu helfen“). Zusammen erklären 273 von 568 Abweichungen (48,1 %) reine Richtlinienunterschiede zwischen beiden Tagsets.

Wo die LLMs tatsächlich sprachlich stolpern, zeigen Gattung und Einzeltext. Prosa liegt in allen zwölf Läufen 2,7 bis 4,7 Prozentpunkte vor gereimter Versdichtung. Der schwierigste Text in elf von zwölf Läufen sind die *Idsteiner Sprüche der Väter* (88,35 % im Spitzenlauf bei 152 Abweichungen, maximal 88,43 % über alle Läufe)[^12]. Neben 60 weiteren Fällen des bekannten Hilfsverb-Konflikts (*„du habis ni so“*, „du hast nicht so“, und *„er wird cranc“*, „er wird schwach“) fallen dort zwei echte sprachliche Hürden auf: getrennt geschriebene Pronominaladverbien wie *„war umbe“* („warum“) oder *„da uone“* („davon“), deren zweiten Teil die LLMs als eigenständige Präposition lesen, und rheinfränkische Demonstrativa vor Substantiven wie *„an dir ſtrazin“* („auf dieser Straße“) oder *„wider deme lobe“* („gegen das Lob“). Im Gesamtkorpus bleibt genau diese Grenze zwischen Determinativ (`DET`) und Pronomen (`PRO`) bei Formen wie *der*, *diser*, *alle* und *manec* („mancher“, 61 Fälle) die häufigste echte Mehrdeutigkeit.

## Die eigene CLI-Falle: Wenn die Arbeitsumgebung heimlich mitschreibt

Alle elf neuen Durchläufe liefen über bestehende Abo-CLIs (`claude`, `codex`, Antigravity-CLI `agy`) statt über direkte API-Abrechnung. Das macht große Vergleiche in den DH bezahlbar, birgt aber eine zentrale Falle: Ein direkter API-Aufruf schickt nur den eigentlichen Prompt ans LLM. Coding-CLIs sind dagegen komplette Programmier-Assistenten (*Agenten-Umgebungen*), die standardmäßig lokale Projektdateien (`CLAUDE.md`, `AGENTS.md`), Benutzerregeln, Skills und Werkzeuge automatisch in jede Anfrage mitsenden[^13]. Ohne Abschaltung würden zwei Forschende auf ihren jeweiligen Rechnern denselben Benchmark mit völlig unterschiedlichem Hintergrundkontext ausführen.

Bei Claude Code stieß ich nacheinander auf zwei Kontaminations-Ebenen: Im August 2026 beantwortete `claude -p` im Projektordner eine Kontrollfrage über das eigene Testkorpus aus der Repo-Doku und sendete 25.782 LLM-Input-Tokens Overhead mit. In einem leeren temporären Verzeichnis mit `--tools "" --strict-mcp-config` sank der Wert auf 1.814 LLM-Input-Tokens (im ausgelieferten Preset mit `--disable-slash-commands` auf 2.602), und auf die Kontrollfrage antwortete das Modell wie erwartet `NO-CONTEXT`[^14]. Bis Dezember wuchs mein persönliches Regel- und Skill-Setup unter `~/.claude/` stark an, und ein Vorab-Test an `claude-fable-5-2` zeigte selbst im leeren Verzeichnis wieder 16.079 LLM-Input-Tokens Overhead. Erst `--setting-sources ""` schaltete `user`-, `project`- und `local`-Konfigurationen ab und drückte den Wert auf 607 LLM-Input-Tokens.

Methodisch sauber formuliert: Der Sprung von 16.079 auf 607 LLM-Input-Tokens zeigt den Wegfall der geladenen Regel- und Skill-Blöcke, ist ohne eigene Gegenprobe aber kein formaler Beweis für null Rest-Kontext. Ein kleiner CLI-Grundrahmen von rund 600 LLM-Input-Tokens bleibt, weil `--bare` den Abo-Login abschaltet:

```bash
claude -p --output-format json --model claude-fable-5-2 \
  --tools "" --strict-mcp-config --disable-slash-commands \
  --setting-sources "" --system-prompt "$SYSTEM_PROMPT"
```

Alle drei CLI-Presets (Antigravity, Codex, Claude Code) starten in einem frischen leeren Verzeichnis und liegen öffentlich in [cli_presets.py](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/src/mhd_pos_benchmark/adapters/cli_presets.py) zum Nachprüfen bereit. Die Token-Messungen, die Kontrollfrage und die automatisierten Flag-Tests decken bisher allerdings nur Claude Code ab. Für Antigravity und Codex fehlen entsprechende Benutzer-Isolationsflags und Overhead-Messungen bisher. Deshalb dokumentiert Tabelle 1 zu jeder Modell-ID die CLI-Route, und der Abstand zwischen `claude-fable-5-2` (`claude`) und `claude-opus-5-5-high` (`antigravity`) vermischt Modell und Wrapper. Diese Lücke schließe ich derzeit direkt im Benchmark-Repository.

## Zwei LLMs im Doppelpack und was dieser Test nicht beweist

Für ein langfristiges Korpusprojekt wie die MHDBDB zählt am Ende ein verlässlicher *Critical-Expert-in-the-Loop*-Workflow[^15]. Koppelt man meine beiden stärksten Volltext-LLMs aus unterschiedlichen Familien (`gemini-4-carbon-low` und `gpt-6.3-astra`), vergeben beide auf 97,6 % der Wort-Tokens (7.352 von 7.531) exakt dasselbe Tag - bei 93,4 % Rohgenauigkeit und maximal 96,3 % bereinigter Genauigkeit. Nur 2,4 % (179 Wörter) erzeugen Dissens[^16], und genau dort sammeln sich die echten philologischen Streitfälle (Adjektiv vs. Substantiv, Adverb vs. Präposition, Determinativ vs. Pronomen). Weil im Konsens bereinigt noch rund 3,7 % gemeinsame Fehler bleiben (roh 6,6 %), bleibt eine kleine menschliche Stichprobe sinnvoll, die eigentliche Prüfliste schrumpft aber drastisch.

Was dieser Benchmark ausdrücklich nicht beweist:

- Statistik auf korrelierten Wort-Tokens: McNemar-Tests und Wilson-Intervalle setzen unabhängige Beobachtungen voraus, während Wörter innerhalb von Sätzen und Dokumenten korreliert sind (knappe *p*-Werte fallen ohne Block-Bootstrap und Mehrfachtest-Korrektur zu optimistisch aus).
- Einzelläufe und Abo-CLIs: Jede Konfiguration lief einmal ohne feste Decoding-Parameter (`temperature=0`, Seed), und die gemessene Gesamtlaufzeit enthält Plattformrauschen.
- Unvollständige Matrix und Isolation: `claude-fable-5-2` bekam noch keinen Volltext-Lauf, und Benutzer-Ebenen-Isolation wurde bisher nur für `claude` gemessen.
- Korpuszuschnitt und Datenkontamination: Soweit im ReM datiert, stammen die acht Werke aus dem 11./12. Jahrhundert (drei sind undatiert), während die Handschriften für 70,6 % der Wort-Tokens aus dem 13. Jahrhundert stammen. Geistliche Texte dominieren, höfische Epik und Fachprosa fehlen noch, und da ReM v2.1 seit 2024 offen im Netz liegt, ist Trainingsdaten-Kontamination nicht auszuschließen.
- Indirekte Baselines: TreeTagger und historische Encoder wie GHisBERT[^17] liefen noch nicht im selben Setup mit, und die menschliche Inter-Annotator-Übereinstimmung im ReM ist für diese acht Texte unbekannt.

Für eigene DH-Projekte mit historischen Texten nehme ich vier robuste Praxiserfahrungen mit:

1. Ganze Dokumente schlagen willkürliche 200-Token-Schnitte, und die Abschnittslänge muss im Vergleich konstant bleiben.
2. Hohe Thinking-Stufen sollte man auf historischer Orthographie zuerst an einem kleinen Text auf Timeouts testen.
3. Bevor Ranglisten entscheiden, trennt eine Belegprüfung Richtlinienkonflikte von echten Sprachfehlern.
4. Bei Coding-CLIs gehören Isolation, offene Presets und die Dokumentation der CLI-Route zur Methodenbeschreibung.

In der MHDBDB, wo TEI-Verweise auf das Wörterbuch (`@lemmaRef`) die möglichen Wortarten bereits eingrenzen, setze ich genau auf dieses Zusammenspiel: `gemini-4-carbon-low` im Volltext-Modus als Haupt-Tagger, ein zweites LLM aus einer anderen Familie für Streitfälle und menschliche Kontrolle auf der kleinen Restmenge.

## Selbst ausprobieren und nachnutzen

Der gesamte Benchmark steht offen unter CC BY-NC-SA 4.0 im GitHub-Repository [DigitalHumanitiesCraft/mhd-pos-tagging-benchmark](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark) bereit - inklusive der deterministischen HiTS-zu-MHDBDB-Zuordnung, aller isolierten CLI-Presets, dem Prompt-Template und 179 automatisierten Tests. Wer eigene LLMs oder eigene historische Texte gegen das ReM prüfen möchte, kann das Setup direkt lokal ausführen und erweitern. In Kürze ergänze ich das Repository außerdem um ein interaktives Web-Frontend, mit dem sich Ranglisten, Fehlerpaare und konkrete Handschriften-Belege direkt im Browser vergleichen lassen.

<details>
<summary>Zum Nachrechnen: vollständiger Benchmark-Prompt und technische Übergabe</summary>

Alle LLMs erhielten denselben aufgabenspezifischen Instruktionstext aus [prompt_template.py](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/src/mhd_pos_benchmark/adapters/prompt_template.py). Claude Code übergibt diesen Block getrennt über `--system-prompt`, während die CLIs von Antigravity und Codex ihn aus Kompatibilitätsgründen als `REFERENCE`-Abschnitt hinter die nummerierte Wortliste in den normalen Prompt einbetten.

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
[^5]: Die acht fest über `--documents` ausgewählten ReM-Texte umfassen 8.741 Gesamt-Wort-Tokens (7.531 auswertbar, 1.210 ausgeschlossen): drei Prosatexte (*Brieger Psalmenfragmente* `M040`, *Predigtfragmente* `M174`, *Pierpont Morgan-Bildbeischriften* `M255`), vier Verstexte (*Kaiserchronik A Fragment S* `M121S`, *Idsteiner Sprüche der Väter* `M114`, *Auslegung des Vaterunser* `M021`, *Pfaffe Lambrecht: Tobias* `M226`) und den *Bamberger Blutsegen* (`M033`) als Prosa-Vers-Mischform.
[^6]: Vollständige Zuordnungstabelle unter [hits_to_mhdbdb.yaml](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/src/mhd_pos_benchmark/mapping/hits_to_mhdbdb.yaml) und Dokumentation unter [TAGSET-MAPPING.md](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/docs/TAGSET-MAPPING.md).
[^7]: Dipper, S., Donhauser, K., Klein, T., Linde, S., Müller, S. und Wegera, K.-P. (2013). HiTS: ein Tagset für historische Sprachstufen des Deutschen. *Journal for Language Technology and Computational Linguistics (JLCL)*, 28(1): 85–137.
[^8]: Im Gesamtkorpus (406 Dokumente, 2.579.276 Wort-Tokens) deckt die Zuordnung 2.122.630 Wort-Tokens (82,3 %) ohne ungemapptes Tag ab. Bewusst ausgeschlossen sind Interpunktion (`$_`), unannotierte Stellen (`--`), Fremdsprachliches (`FM`) und explizit mehrdeutige Konjunktionen (`KO*`). Drei der 19 MHDBDB-Kategorien (`CNJ`, `IPA`, `DIG`) haben keine direkte statische Entsprechung in HiTS und gehören nicht zum geschlossenen 16er-Ausgabeset.
[^9]: Zum Paradigma des *Test-Time Compute* (mehr Rechenzeit bei der Antwortgenerierung statt größerer Modellgewichte) siehe Snell, C., Lee, J., Xu, K. und Kumar, A. (2024). Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters. *arXiv:2408.03314*, [https://arxiv.org/abs/2408.03314](https://arxiv.org/abs/2408.03314), sowie die Einordnung von Reasoning-Modellen im DHCraft-Beitrag [System 1.42](https://dhcraft.org/excellence/blog/System1-42/).
[^10]: Die als Orientierung genannten Signifikanzangaben stammen aus exakten zweiseitigen Binomial-McNemar-Tests auf den 7.531 gepaarten Token-Vorhersagen (McNemar, Q., 1947, *Psychometrika*, 12(2): 153–157; Konfidenzintervalle in Abbildung 2 nach Wilson, E. B., 1927, *JASA*, 22(158): 209–212). Ausgewählte Paarungen im 200-Token-Modus: `carbon-low` vs. `neon-medium` (*p* = 0,695), `neon-medium` vs. `neon-low` (*p* = 0,016), `gpt-6.3-astra` vs. `claude-fable-5-2` (*p* = 0,540).
[^11]: Im Detail betreffen die 58 bestätigten weiteren Richtlinienkonflikte im Spitzenlauf: 18× *sant*/*S.* (`ADJA` im ReM vs. `NAM` im Prompt, verteilt auf `M255`, `M174`, `M121S`, `M114`), 14× *niht*-Varianten (`NA` vs. `NEG` über fünf Texte), 18 substantivierte Adjektive (`ADJS` vs. `NOM` unter 22 `ADJ`-gegen-`NOM`-Fällen) sowie 8 flektierte Infinitive nach *ze* (`NA` vs. `VRB` unter 14 `NOM`-gegen-`VRB`-Fällen, neben 6 echten Substantiven wie *worhte*, „Furcht“). Zählt man alle fünf Fehlerpaare insgesamt als Maximalwert, ergeben sich bis zu 283 Fälle (49,8 %).
[^12]: Nur in einem Lauf (`gpt-6.2-sol`) lag der kurze 94-Wörter-*Bamberger Blutsegen* (84,04 %) unter den *Idsteiner Sprüchen der Väter* (85,98 %). In den *Idsteiner Sprüchen* annotiert das ReM 21 von 22 betroffenen Demonstrativa vor Nomen als substituierendes Demonstrativum (`DDS`) und 8 von 9 `ADV`-gegen-`PRP`-Fällen als getrennt geschriebenen Pronominaladverb-Teil (`PAVAP`).
[^13]: Zur Unterscheidung zwischen isoliertem LLM und umgebender Tool-Schicht siehe [Asymmetric Amplification](https://dhcraft.org/excellence/blog/Asymmetric-Amplification/#understanding-llms--tooling-overview--ai--chatgpt--frontier-llm--llm--open-source--open-weights).
[^14]: Alle vier Rohmessungen der Claude-Code-Isolation sind in `docs/JOURNAL.md` sowie im Isolation-Commit `e7932ca` dokumentiert (der Alias `fable` löste am 17.12.2026 zu `claude-fable-5-2` auf).
[^15]: Zum Konzept des *Critical-Expert-in-the-Loop* siehe [Promptotyping mit Claude Sonnet 4](https://dhcraft.org/excellence/blog/Critical-Vibing-Claude-4).
[^16]: In den 179 Dissensfällen liegt `gemini-4-carbon-low` 99-mal richtig, `gpt-6.3-astra` 55-mal, und 25-mal verfehlen beide den Goldstandard (häufigste Paare: `ADJ`/`NOM` 25, `ADV`/`PRP` 25, `DET`/`PRO` 23). Bei 200-Token-Abschnitten erreicht `gemini-4-carbon-low` + `claude-fable-5-2` 96,12 % Konsens (maximal 96,53 % bereinigte Genauigkeit) bei 292 Dissensfällen.
[^17]: Beck, C. und Köllner, M. (2023). GHisBERT: Training BERT from scratch for lexical semantic investigations across historical German language stages. *Proceedings of LChange @ ACL 2023*, S. 33–45.
