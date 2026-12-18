---
layout: post
title: "Mittelhochdeutsch taggen mit Frontier-LLMs: Lehren aus einem Benchmark auf historischen Handschriften"
author: "Christian Steiner"
date: 2026-12-18
published: true

# Spezifische Metadaten für diesen Post
citation:
  type: "blog-post"
  container-title: "Digital Humanities Craft"
  URL: "https://dhcraft.org/excellence/blog/MHD-POS-Benchmark"
  language: "de"
  abstract: "Wie gut bestimmen aktuelle LLMs historische Wortarten auf unnormalisierten mittelhochdeutschen Handschriften ohne Spezialtraining? In 13 Hauptläufen (acht im 200-Token-Modus, fünf im Volltext) plus vier Wiederholungsläufen und einem lokalen Vergleichsmodell auf 7.531 handannotierten Wort-Tokens aus dem Referenzkorpus Mittelhochdeutsch (ReM v2.1) vergleiche ich aktuelle Konfigurationen von Gemini, GPT und Claude. Nach der Behebung eines Parser-Fehlers bei Zeilenumbrüchen liegen fünf Konfigurationen aller drei Familien statistisch gleichauf (92,34 bis 92,55 % bei 200 Wort-Tokens). Im Volltext erreicht gemini-4-neon-medium 92,91 % Rohgenauigkeit (95,60 % ohne die 310 Hilfsverb-Formen), mit claude-fable-5-2 nicht unterscheidbar daneben (92,84 % bzw. 95,53 %). Der Beitrag zeigt, wie groß die Lauf-zu-Lauf-Streuung ist (bis 0,41 Prozentpunkte), warum gut ein Drittel der Fehler aus dem Hilfsverb-Regelstreit stammt, weshalb neun von dreizehn Läufen nicht isoliert waren und was ein Zwei-Familien-Konsens leistet."

dublin_core:
  creator: "Christian Steiner"
  publisher: "Digital Humanities Craft"
  subject: ["Applied Generative AI", "LLM", "Digital Humanities", "Middle High German", "POS Tagging", "Benchmarking", "Critical Expert in the Loop"]
  description: "Benchmark mit Gemini 4, GPT-6, Claude 5 und einem lokalen Modell auf 7.531 handannotierten Wort-Tokens aus mittelhochdeutschen Handschriften: Lehren zu Modellwahl, Lauf-zu-Lauf-Streuung, Kontextlänge, Tagset-Konflikten und Harness-Isolation."
  type: "Blogpost"
  format: "text/html"
  rights: "CC BY 4.0"
  language: "de"

coins_data:
  rft_type: "blogPost"

website_title: "Digital Humanities Craft"
website_type: "Blog"
short_title: "Mittelhochdeutsch taggen mit Frontier-LLMs"
abstract: "Wie gut bestimmen aktuelle LLMs historische Wortarten auf unnormalisierten mittelhochdeutschen Handschriften ohne Spezialtraining? In 13 Hauptläufen (acht im 200-Token-Modus, fünf im Volltext) plus vier Wiederholungsläufen und einem lokalen Vergleichsmodell auf 7.531 handannotierten Wort-Tokens aus dem Referenzkorpus Mittelhochdeutsch (ReM v2.1) vergleiche ich aktuelle Konfigurationen von Gemini, GPT und Claude. Nach der Behebung eines Parser-Fehlers bei Zeilenumbrüchen liegen fünf Konfigurationen aller drei Familien statistisch gleichauf (92,34 bis 92,55 % bei 200 Wort-Tokens). Im Volltext erreicht gemini-4-neon-medium 92,91 % Rohgenauigkeit (95,60 % ohne die 310 Hilfsverb-Formen), mit claude-fable-5-2 nicht unterscheidbar daneben (92,84 % bzw. 95,53 %). Der Beitrag zeigt, wie groß die Lauf-zu-Lauf-Streuung ist (bis 0,41 Prozentpunkte), warum gut ein Drittel der Fehler aus dem Hilfsverb-Regelstreit stammt, weshalb neun von dreizehn Läufen nicht isoliert waren und was ein Zwei-Familien-Konsens leistet."

schema_type: "BlogPosting"
keywords: ["Applied Generative AI", "LLM", "Digital Humanities", "Mittelhochdeutsch", "POS-Tagging", "Benchmark", "ReM", "MHDBDB", "Critical-Expert-in-the-Loop"]
---

> **Versionshinweis (Welle 2, 18.12.2026):** Nach der Behebung eines Parser-Fehlers bei Zeilenumbrüchen wurden alle Hauptläufe im [Benchmark-Repository](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark) neu berechnet und um Volltext-Läufe für Claude, Wiederholungsmessungen und einen lokalen Vergleich ergänzt.

Ich hätte vor diesem Experiment nicht darauf gewettet, dass am Ende ausgerechnet das leichtere `gemini-4-carbon-low` in der Praxis die Nase vorn hat, allerdings nicht über die Genauigkeit, sondern über die Geschwindigkeit. Unter fünf aktuellen Konfigurationen aus allen drei großen Modellfamilien (Claude, Gemini und GPT), die sich beim Wortart-Tagging mittelhochdeutscher Handschriften in der Genauigkeit statistisch nicht unterscheiden lassen, war `gemini-4-carbon-low` an den Messtagen die schnellste. Dass das nicht mein erster Befund war, macht den Weg dorthin besonders lehrreich: In einer ersten Messrunde sah alles nach einem echten Genauigkeitsvorsprung für Gemini vor GPT und Claude aus, bis eine Nachprüfung einen Parser-Fehler bei Zeilenumbrüchen aufdeckte und die scheinbare Rangfolge zusammenbrach.

Für meine Arbeit an der Mittelhochdeutschen Begriffsdatenbank (MHDBDB)[^1] mit knapp 700 TEI-Texten brauchte ich eine einfache, belastbare Antwort: Welches aktuelle LLM bestimmt historische Wortarten (Part-of-Speech, POS) heute am zuverlässigsten, und wie kann ich pragmatisch und mit vertretbarem Aufwand automatisch taggen lassen? Als historischer Orientierungswert galt bisher ein auf das Mittelhochdeutsche trainierter statistischer TreeTagger bei rund 91 % Genauigkeit[^2], allerdings auf anderen Texten und einem deutlich feineren Tagset. Für aktuelle LLMs fehlte ein offener, reproduzierbarer Vergleich auf derselben historischen Textbasis. Deshalb habe ich den [mhd-pos-tagging-benchmark](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark)[^3] gebaut und in der nun bereinigten zweiten Welle 13 Hauptläufe (acht im 200-Token-Modus, fünf im Volltext), vier Wiederholungsläufe zur Streuungsmessung und einen Vergleichslauf mit einem lokalen Open-Weights-Modell durchgeführt.

Als Goldstandard dient das *Referenzkorpus Mittelhochdeutsch* (ReM v2.1)[^4] im Austauschformat [CorA-XML](https://cora.readthedocs.io/en/latest/). Es bewahrt diplomatische Handschriftenschreibung samt langem *s* (`ſ`), Ergänzungsklammern (`up[e]keit`) und Diakritika, während zusammengezogene Formen wie `anſine` in einzelne Wort-Tokens aufgelöst sind. Eine kurze Begriffsklärung vorweg: Wenn im Folgenden von *Wort-Tokens* im Korpus die Rede ist, sind linguistische Worteinheiten gemeint, nicht die Subwort-Tokens, mit denen ein LLM intern Text zerlegt und abrechnet (im Abschnitt zur Harness-Isolation tauchen später auch diese *LLM-Input-Tokens* auf). Ein kurzer Ausschnitt aus der *Kaiserchronik A* zeigt das Eingabeformat am vollständigen Satz:

- **Eingabe:** `1. druhte`, `2. ſi`, `3. an`, `4. ſine`, `5. bruſte` *(„drückte sie an seine Brust“, handschriftlich `anſine`)*
- **Ausgabe:** `["VRB", "PRO", "PRP", "POS", "NOM"]` *(Vollverb, Pronomen, Präposition, Possessivum, Substantiv)*

Die ersten zwölf Läufe einer früheren Fassung dieses Benchmarks hatten hier noch einen versteckten Parser-Fehler: Bei 235 von 7.531 Wort-Tokens (3,12 %), die in der Handschrift über einen Zeilenumbruch laufen, übergab das Skript nur den ersten Wortteil (`heili` statt `heiligo`, `uor` statt `uordûhta`, `be⸗` statt `be⸗[uan]gen`). Alle hier gezeigten Läufe der zweiten Welle erhalten die vollständige Wortform, und wie stark dieser eine Bug die frühere Rangfolge verzerrt hatte, lässt sich im direkten Vorher-Nachher-Vergleich genau beziffern.

Alle Läufe arbeiteten auf denselben acht festen ReM-Texten mit 7.531 auswertbaren Wort-Tokens[^5]. Eine versionierte YAML-Zuordnungstabelle[^6] übersetzt alle 73 im ReM vorkommenden HiTS-Tags[^7] deterministisch auf 16 auswertbare MHDBDB-Wortarten[^8]. Jedes LLM erhielt denselben Instruktionstext und musste ausschließlich eine reine JSON-Liste mit exakt einem Tag pro Wort zurückgeben (bei Abweichungen wiederholt der Parser den Aufruf bis zu dreimal).

<figure style="margin:1.5rem 0;">
<img src="img/mhd-pos-pipeline.svg" alt="Pipeline des MHD-POS-Tagging-Benchmarks von ReM v2.1 CorA-XML über die HiTS-zu-MHDBDB-Zuordnung und Agentic Harnesses bis zur statistischen Auswertung">
<figcaption class="image-caption">Abbildung 1: Aufbau der Benchmark-Pipeline von den diplomatischen ReM-v2.1-Daten über die deterministische Tagset-Zuordnung und Agentic Harnesses (vollständig isoliert nur bei Claude Code) bis zur statistischen Auswertung.</figcaption>
</figure>

## Was die neuen Läufe zeigen

Zur Einordnung der Namen: Bei Gemini 4 stehen `carbon` und `neon` für die mittlere und große Modellstufe. Die Zusätze `-low`, `-medium` und `-high` regeln die *Thinking-Stufe*, also wie viele interne Zwischenschritte das LLM vor der Antwort durchrechnet (andere Anbieter nennen das auch häufig *Reasoning*, der Fachterminus lautet *Test-Time Compute*[^9]). Dazu kommen zwei OpenAI-LLMs (`gpt-6.2-sol`, `gpt-6.3-astra`) und zwei Anthropic-LLMs (`claude-fable-5-2`, `claude-opus-5-5`). Das kleinste Gemini-Modell (`gemini-4-hydrogen-low`) und eine ältere März-Referenz (`gemini-3.1-pro-preview`) liefen in Welle 2 nicht erneut mit und fallen daher aus den Haupttabellen.

Um die 13 Hauptläufe ohne hohe API-Einzelabrechnung durchzuführen, habe ich die Frontier-LLMs über Agentic Harnesses angesprochen: Kommandozeilen-Werkzeuge wie Claude Code, Codex und Antigravity, die ein LLM mit eigenen Anweisungen und Tools umgeben. Angemeldet habe ich mich dort jeweils mit einem bestehenden Abo statt über die API. Die Spalte `Harness` hält fest, über welches Werkzeug ein Modell lief (warum das methodisch entscheidend ist, zeige ich weiter unten). Weil die Abschnittslänge die Ergebnisse beeinflusst, trenne ich den Standardvergleich (200 Wort-Tokens pro Aufruf) und den Volltext-Modus (ganzes Dokument) in zwei eigene Tabellen ohne durchlaufende Rangnummern.

**Standardvergleich (200 Wort-Tokens pro Aufruf, 42 Aufrufe je Lauf)**

| Modell | Harness | Roh | F1 | Ohne Hilfsverb | Zeit |
|---|---|---:|---:|---:|---:|
| `claude-fable-5-2` | Claude Code | **92,55&nbsp;%** | 0,8848 | **95,22&nbsp;%** | 19,1&nbsp;min |
| `gemini-4-carbon-low` | Antigravity | 92,54&nbsp;% | 0,8847 | 95,21&nbsp;% | **13,8&nbsp;min** |
| `gemini-4-neon-medium` | Antigravity | 92,47&nbsp;% | **0,8918** | 95,13&nbsp;% | 51,2&nbsp;min |
| `gemini-4-neon-low` | Antigravity | 92,46&nbsp;% | 0,8833 | 95,11&nbsp;% | 19,8&nbsp;min |
| `gpt-6.3-astra` | Codex (medium) | 92,34&nbsp;% | 0,8820 | 94,99&nbsp;% | 17,0&nbsp;min |
| `gpt-6.2-sol` | Codex (medium) | 91,90&nbsp;% | 0,8781 | 94,53&nbsp;% | 35,9&nbsp;min |
| `claude-opus-5-5` | Claude Code (high) | 91,89&nbsp;% | 0,8769 | 94,52&nbsp;% | 14,3&nbsp;min |
| `claude-opus-5-5-high` | Antigravity | 91,34&nbsp;% | 0,8725 | 93,96&nbsp;% | 20,0&nbsp;min |

**Volltext-Modus (ganzes Dokument bis 2.000 Wort-Tokens, 8 Aufrufe je Lauf)**

| Modell | Harness | Roh | F1 | Ohne Hilfsverb | Zeit |
|---|---|---:|---:|---:|---:|
| `gemini-4-neon-medium` | Antigravity | **92,91&nbsp;%** | **0,8924** | **95,60&nbsp;%** | 19,7&nbsp;min |
| `claude-fable-5-2` | Claude Code | 92,84&nbsp;% | 0,8874 | 95,53&nbsp;% | 15,2&nbsp;min |
| `gemini-4-carbon-low` | Antigravity | 92,60&nbsp;% | 0,8901 | 95,28&nbsp;% | **3,8&nbsp;min** |
| `gpt-6.3-astra` | Codex (medium) | 92,50&nbsp;% | 0,8863 | 95,18&nbsp;% | 9,2&nbsp;min |
| `claude-opus-5-5` | Claude Code (high) | 92,29&nbsp;% | 0,8837 | 94,93&nbsp;% | 11,3&nbsp;min |

<p class="image-caption" style="margin-top:0.5rem;text-align:left;">Tabelle 1: Alle 13 Hauptläufe der zweiten Welle auf denselben acht ReM-Texten (7.531 Wort-Tokens, Mehrheitsklassen-Baseline blind als Substantiv: 18,97 %). <code>Roh</code>: Rohgenauigkeit, <code>F1</code>: Macro-F1 gleichgewichtet über alle 16 Wortarten, <code>Ohne Hilfsverb</code>: annahmefreie Genauigkeit auf den 7.221 Wort-Tokens ohne die 310 Hilfsverb-Formen des Korpus. <code>Zeit</code>: protokollierte Laufzeit der Modellaufrufe aus <code>run_metadata.json</code> (kein Lauf hatte einen Timeout). Im Volltext stehen für <code>claude-fable-5-2</code> und <code>gemini-4-carbon-low</code> jeweils Lauf 1 von 3 (Mittelwerte über drei Läufe: 92,86 % und 92,82 %).</p>

<figure style="margin:1.5rem 0;">
<img src="img/mhd-pos-results.svg" alt="Zweipanel-Diagramm: Oben Genauigkeit mit 95-Prozent-Wilson-Konfidenzintervallen für alle 13 Läufe der zweiten Welle, unten gemessene Gesamtlaufzeit gegen Genauigkeit mit Pareto-Front">
<figcaption class="image-caption">Abbildung 2: Genauigkeit mit 95-%-Wilson-Konfidenzintervallen (oben) und protokollierte Gesamtlaufzeit im Agentic Harness gegen Genauigkeit (unten) für alle 13 Hauptläufe. Kreise = 200-Token-Abschnitte, Rauten = Volltext.</figcaption>
</figure>

Für eine belastbare Einordnung wurden alle Paarvergleiche auf drei Ebenen gerechnet: exakter McNemar-Test auf einzelnen Wort-Tokens, gepaarter Cluster-Bootstrap über die 756 ReM-Sätze (10.000 Resamples) und Holm-Bonferroni-Korrektur innerhalb jeder Abschnittslänge[^10]. Das Bild ist deutlich nüchterner als jede rohe Rangliste:

- Im **200-Token-Modus** überstehen nur 9 von 28 Paaren beide Ebenen (*p* < 0,05). Fünf davon sind schlicht die fünf Spitzenläufe gegen das Schlusslicht `claude-opus-5-5-high` über Antigravity (+1,00 bis +1,21 Prozentpunkte). Die übrigen vier trennen `claude-fable-5-2` von `claude-opus-5-5` (+0,66) und `gpt-6.2-sol` (+0,65) sowie `gemini-4-neon-low` und `gemini-4-carbon-low` von `claude-opus-5-5` (+0,57 und +0,65). Unter den fünf stärksten Konfigurationen (92,34 bis 92,55 %) hält kein einziges der zehn Paare (Abstände 0,01 bis 0,21 Prozentpunkte, kleinstes unkorrigiertes *p* = 0,24).
- Im **Volltext-Modus** überstehen 3 von 10 Paaren die Korrektur: `gemini-4-neon-medium` und `claude-fable-5-2` liegen vor `claude-opus-5-5` (+0,62 und +0,56 Prozentpunkte), und `gemini-4-neon-medium` liegt vor `gpt-6.3-astra` (+0,41 Prozentpunkte). Ohne die 310 Hilfsverb-Formen halten exakt dieselben 9 und 3 Paare.

Wie vorsichtig man selbst mit 0,41 Prozentpunkten Abstand umgehen muss, zeigt die neue Wiederholungsmessung. Zwei Spitzenmodelle liefen je dreimal im Volltext über dieselben acht Dokumente:

| Modell (Volltext) | Lauf 1 | Lauf 2 | Lauf 3 | Mittel | Spannweite | Identisch in 3/3 |
|---|---:|---:|---:|---:|---:|---:|
| `claude-fable-5-2` | 92,84&nbsp;% | 92,95&nbsp;% | 92,78&nbsp;% | 92,86&nbsp;% | 0,17&nbsp;Pkt. | 98,66&nbsp;% |
| `gemini-4-carbon-low` | 92,60&nbsp;% | 92,83&nbsp;% | 93,02&nbsp;% | 92,82&nbsp;% | 0,41&nbsp;Pkt. | 97,70&nbsp;% |

<p class="image-caption" style="margin-top:0.5rem;text-align:left;">Tabelle 2: Lauf-zu-Lauf-Streuung bei drei identischen Volltext-Durchläufen (7.531 Wort-Tokens). Identische Vergabe in allen drei Läufen: 7.430 von 7.531 Wort-Tokens bei <code>claude-fable-5-2</code> und 7.358 bei <code>gemini-4-carbon-low</code>.</p>

Zwei Läufe desselben Modells weichen bei `claude-fable-5-2` auf 61 bis 72 Wort-Tokens voneinander ab, bei `gemini-4-carbon-low` auf 100 bis 138. Rechnet man den üblichen Paartest zwischen Lauf 1 und Lauf 3 von `gemini-4-carbon-low`, liefert er *p* = 0,0046 (unkorrigiert) für exakt dasselbe LLM. Abstände unter rund einem halben Prozentpunkt sind mit einem Einzellauf schlicht nicht belegbar. Damit fällt auch der rechnerisch signifikante Vorsprung von `gemini-4-neon-medium` vor `gpt-6.3-astra` im Volltext (+0,41 Punkte) genau in die Größenordnung der gemessenen Eigenstreuung.

Wenn sich fünf Konfigurationen in der Genauigkeit nicht sauber trennen lassen, entscheidet im Arbeitsalltag die Laufzeit, und hier liegt `gemini-4-carbon-low` in beiden Modi vorn: 3,8 Minuten im Volltext für alle acht Dokumente (gegenüber 9,2 Minuten für `gpt-6.3-astra`, 11,3 für `claude-opus-5-5`, 15,2 für `claude-fable-5-2` und 19,7 für `gemini-4-neon-medium`) und 13,8 Minuten bei 200 Wort-Tokens. Zu diesem Tempo-Vorteil gehören allerdings drei ehrliche Zusätze: Erstens schwankt die Laufzeit selbst stark (`gemini-4-carbon-low` brauchte in den drei Volltext-Läufen 3,8, 10,8 und 3,8 Minuten, in der Dezember-Runde für dieselbe Aufgabe sogar 27 Minuten), weil Abbildung 2 immer Rechenzeit plus wechselnde Wartezeiten beim Anbieter an einem Messtag abbildet. Zweitens streut `carbon-low` von Lauf zu Lauf stärker als `claude-fable-5-2` (0,41 statt 0,17 Punkte). Drittens sind Kontingente nicht mitgemessen: Mein Wochenlimit für die Gemini-Modelle war am Messtag nach wenigen Läufen aufgebraucht.

Wie weit liegen Frontier-LLMs damit vor einem lokalen Open-Weights-Modell auf Alltagshardware? Als Referenz lief `qwen2.5:14b` über Ollama auf einem Laptop mit 8 GB Grafikspeicher und erreichte 62,65 % Genauigkeit (4.718 von 7.531 Wort-Tokens, Macro-F1 0,5654, Laufzeit 99,7 Minuten, gegenüber 18,97 % Mehrheitsklassen-Baseline). Der Wert ist allerdings nur mit drei Einschränkungen vergleichbar: Wegen Zählfehlern auf längeren Listen musste die Abschnittslänge auf 20 statt 200 Wort-Tokens gesenkt werden, 34 Abschnitte lieferten auch nach drei Versuchen die falsche Tag-Anzahl und wurden halbiert (381 Chunks wurden so in 415 Teilen getaggt), und das Modell lief bei Temperatur 0 direkt über die Ollama-API ohne Agentic Harness. Für unnormalisierte Handschriften im Zero-Shot-Verfahren klafft zwischen 14B-Lokalmodellen und den Frontier-Familien derzeit noch eine Lücke von rund 30 Prozentpunkten.

## Thinking, Kontextlänge und was der Parser-Fix verändert hat

Der direkte Vergleich zwischen der Dezember-Runde (mit abgeschnittenen Zeilenumbruch-Wörtern) und der bereinigten zweiten Welle zeigt, wie empfindlich Benchmark-Ranglisten auf kleine Pipeline-Fehler reagieren. Im 200-Token-Modus stiegen alle sieben erneut gemessenen Konfigurationen um +0,39 bis +1,39 Prozentpunkte, am stärksten gerade jene, die zuvor zurücklagen: `claude-fable-5-2` sprang von 91,16 auf 92,55 % (+1,39), `claude-opus-5-5-high` von 89,99 auf 91,34 % (+1,35), `gpt-6.2-sol` von 90,65 auf 91,90 % (+1,25) und `gpt-6.3-astra` von 91,29 auf 92,34 % (+1,05), während `gemini-4-neon-low` (+0,72), `gemini-4-carbon-low` (+0,53) und `gemini-4-neon-medium` (+0,39) moderater zulegten. Auf den 235 vormals gekürzten Wort-Tokens liegen jetzt alle Läufe bei 90 bis 94 % statt 64 bis 82 %. Ihre Spannweite schrumpfte dort von 14,5 auf 2,1 Prozentpunkte und über das gesamte Korpus von 2,10 auf 1,21 Prozentpunkte. Die abgeschnittenen Wortanfänge hatten die Modelle ungleich getroffen, sodass ein erheblicher Teil der früheren Rangfolge bloß maß, welches LLM eine mittelhochdeutsche Silbe besser errät. Vollständig isolieren lässt sich der Parser-Anteil allerdings nicht, weil sich in der zweiten Welle auch die übrigen 7.296 Wort-Tokens leicht bewegten (durch normale Lauf-zu-Lauf-Streuung und ein bereinigtes Codex-Setup ohne Nutzerkonfiguration).

Bei den **Thinking-Stufen** bleibt der Befund aus den früheren Proben unverändert: Mehr interne Zwischenschritte zahlen sich beim seriellen Wortart-Tagging nicht aus. Bei `gemini-4-neon` im 200-Token-Modus liegen `medium` (92,47 %) und `low` (92,46 %) um genau 0,01 Prozentpunkte auseinander, während sich die Laufzeit mehr als verdoppelt (51,2 statt 19,8 Minuten). Noch höhere Stufen scheiterten in den Dezember-Proben praktisch an Timeouts: `gemini-4-carbon-medium` sowie `neon-high` und `carbon-high` (`hydrogen-high` lief nicht) kamen nicht über den nur 94 Wörter langen *Bamberger Blutsegen* hinaus und brachen am zweiten Text (*Predigtfragmente*) dreimal hintereinander nach fünf Minuten ab. Selbst mit einem 15-Minuten-Timeout brauchte `gemini-4-carbon-high` für die 94 Wörter rund fünf Minuten (308 Sekunden) und brach am zweiten Text erneut ab. In den 13 neuen Hauptläufen der zweiten Welle trat kein einziger Timeout mehr auf. (Ein früherer Verdacht aus dem ersten Audit, identische Vorhersagen mehrerer Läufe auf dem 94-Wörter-Kurztext deuteten auf ignorierte Thinking-Flags hin, ließ sich inzwischen ausräumen: Auf diesem sehr kurzen Text liefern 18 eingefrorene Läufe über Carbon, Neon und Fable hinweg exakt dieselben 94 Tags.)

Beim **Volltext-Kontext** fällt der Gewinn mit vollständigen Wortformen deutlich kleiner aus als ursprünglich gedacht. Übergibt man jedes der acht Dokumente am Stück (bis zu 1.619 Wort-Tokens bei den *Pierpont Morgan-Bildbeischriften*), gewinnen zwar alle fünf getesteten Modelle, im Mittel aber nur noch +0,27 Prozentpunkte: `gemini-4-neon-medium` +0,44 (*p* = 0,0012), `claude-opus-5-5` +0,40 (*p* = 0,013), `claude-fable-5-2` +0,29 (*p* = 0,018), `gpt-6.3-astra` +0,16 (*p* = 0,33) und `gemini-4-carbon-low` +0,07 (*p* = 0,75). Der frühere starke Sprung von `gpt-6.3-astra` (+0,58 Punkte bzw. 44 Tokens) stammte zu 27 von 44 Tokens aus den 235 gekürzten Wörtern: Mehr Kontext hatte dem Modell vor allem geholfen, abgebrochene Silben zu rekonstruieren. Mit ganzen Wörtern übersteigt nur noch `gemini-4-neon-medium` (+0,44) die bei `carbon-low` gemessene Eigenstreuung (0,41), und das knapp.

Dass ganze Sätze im Einzelfall trotzdem helfen, zeigt weiterhin ein echter Schnitt aus den *Pierpont Morgan-Bildbeischriften* genau nach Wort 200:

> *„rebecca irme ſun iacob ein moſ **daz** | er z vor ſinen vat͛ trage“*  
> *(„Rebekka [bereitet] ihrem Sohn Jakob ein Mus, **damit** er es vor seinen Vater trage“, handschriftlich `erz`, aufgelöst in `er` + `z`)*

Ohne den folgenden Nebensatz tippten im 200-Token-Modus sowohl `gemini-4-carbon-low` als auch `claude-fable-5-2` fälschlich auf Pronomen (`PRO`). Im Volltext sahen beide den ganzen Satz und korrigierten `daz` sofort auf unterordnende Konjunktion (`SCNJ`). Zugleich liefen in der zweiten Welle alle fünf Volltext-Läufe deutlich schneller als ihre jeweiligen 200-Token-Pendants (8 statt 42 Einzelaufrufe), weil die lange Wartezeit aus der früheren Momentaufnahme wegfiel.

## Gut ein Drittel der Fehler ist ein Regelstreit

Im stärksten Volltext-Lauf (`gemini-4-neon-medium`, 92,91 %) weichen 534 von 7.531 Wort-Tokens vom gemappten ReM-Goldstandard ab. Ein Blick direkt in die Belege verschiebt das Bild.

<figure style="margin:1.5rem 0;">
<img src="img/mhd-pos-errors.svg" alt="Gestapelter Balken zur Aufteilung der 534 Fehler von gemini-4-neon-medium im Volltext-Modus: 211 Hilfsverb-Konflikte laut Heuristik und 55 weitere Tagset-Regeln (zusammen 266 bzw. 49,8 Prozent) gegenüber 268 sprachlichen Fehlern und Übrigen (50,2 Prozent)">
<figcaption class="image-caption">Abbildung 3: Zerlegung aller 534 Abweichungen im stärksten Volltext-Lauf (<code>gemini-4-neon-medium</code>). Allein der Hilfsverb-Konflikt macht über alle 13 Läufe 33 bis 40 % der gezählten Fehler aus. Zusammen mit vier weiteren Tagset-Regeln kommt der Spitzenlauf laut Heuristik auf 266 von 534 Abweichungen (49,8 %).</figcaption>
</figure>

Der mit Abstand größte Einzelblock in jedem Lauf ist Hilfsverb (`VEX`) als Vollverb (`VRB`) getaggt: 212 bis 216 der 310 Hilfsverb-Formen des Korpus über alle 13 Hauptläufe, also 33 bis 40 % der gezählten Fehler (bei `gemini-4-neon-medium` im Volltext 216 von 534 bzw. 40,4 %). Ein Satzpaar erklärt das Muster:

- *„er **ist** komen“* („er ist gekommen“): in HiTS und MHDBDB ein Hilfsverb (`VEX`).
- *„er **ist** guot“* („er ist gut“): in HiTS weiterhin als Hilfsverb-Form klassifiziert, in der MHDBDB dagegen ein Vollverb (`VRB`).

HiTS markiert sämtliche Formen von *sîn*/*wësen* („sein“), *haben* und *wërden* wortartbezogen als Hilfsverb, auch als Kopula oder Besitzverb. Meine statische 1:1-Zuordnung leitet sie alle auf `VEX` weiter, während MHDBDB und Benchmark-Prompt `VEX` auf Hilfsverben mit Partizip II beschränken. Im Spitzenlauf verteilen sich die 216 Fälle auf 161 Formen von *sîn*/*wësen*, 35 von *haben* und 20 von *wërden*. Eine automatische Satz-Heuristik im Benchmark-Repo (`mhd-bench vex-audit`, kein Handlabel) prüft anhand der ReM-Satzgrenzen, ob im selben Satz ein Partizip II steht: Nach der strengeren Regel A fallen von den 216 Fällen 211 auf Kopula oder Vollverb, nur 2 auf echte Hilfsverben und 3 auf offene Fälle[^11]. Die annahmefreie Genauigkeit ohne sämtliche 310 Hilfsverb-Formen (auf den übrigen 7.221 Wort-Tokens) liegt bei `gemini-4-neon-medium` bei 95,60 % (mit `claude-fable-5-2` bei 95,53 % direkt daneben, unter Regel A erreicht der Spitzenlauf 95,68 %, unter Regel B 95,32 %). Eine Handannotation der 310 Belege steht weiterhin aus.

Vier weitere dokumentierte Regelunterschiede kommen im Spitzenlauf hinzu[^12]: 19 Fälle von *sant*/*S.* vor Namen (*„S Peter“*, „Sankt Peter“: im ReM Adjektiv, im Prompt Eigenname), 14 frühmittelhochdeutsche Negationsformen (*„welle wir nicht“*, „wollen wir nicht“: im ReM historisches Substantiv „kein Ding“, in der MHDBDB Negation), 13 substantivierte Adjektive (*„allen ſinen heiligen“*, „allen seinen Heiligen“) und 9 flektierte Infinitive nach *ze* (*„ze helphanne“*, „zu helfen“). Zusammen mit den 211 heuristisch als Kopula oder Vollverb bestimmten Fällen entfallen im Spitzenlauf 266 von 534 Abweichungen (49,8 %) auf solche Richtlinienunterschiede zwischen beiden Tagsets.

Wo die LLMs tatsächlich sprachlich stolpern, zeigen Gattung und Einzeltext. Prosa liegt in allen 13 Hauptläufen 2,2 bis 3,8 Prozentpunkte vor gereimter Versdichtung. Der schwierigste Text in sämtlichen 13 Läufen sind die *Idsteiner Sprüche der Väter* (86,21 bis 89,12 %, im Spitzenlauf 89,12 % bei 142 Abweichungen)[^13]. Neben 61 weiteren Fällen des Hilfsverb-Konflikts (*„du habis ni so“*, „du hast nicht so“, und *„er wird cranc“*, „er wird schwach“) fallen dort zwei echte sprachliche Hürden auf: getrennt geschriebene Pronominaladverbien wie *„war umbe“* („warum“) oder *„da uone“* („davon“), deren zweiten Teil die LLMs als eigenständige Präposition lesen, und rheinfränkische Demonstrativa vor Substantiven wie *„an dir ſtrazin“* („auf dieser Straße“) oder *„wider deme lobe“* („gegen das Lob“). Im Gesamtkorpus bleibt genau diese Grenze zwischen Determinativ (`DET`) und Pronomen (`PRO`) bei Formen wie *der*, *diser*, *alle* und *manec* („mancher“, 59 Fälle im Spitzenlauf) die häufigste echte Mehrdeutigkeit.

## Die eigene Harness-Falle: Neun von dreizehn Läufen sind nicht isoliert

Alle 13 Frontier-Läufe liefen über Agentic Harnesses im Abo (`claude`, `codex`, Antigravity-CLI `agy`) statt über direkte API-Abrechnung. Das macht umfangreiche Vergleiche in den DH bezahlbar, birgt aber eine gravierende Falle: Ein direkter API-Aufruf schickt nur den eigentlichen Prompt ans LLM. Agentic Harnesses sind dagegen komplette Programmier-Assistenten, die standardmäßig lokale Projektdateien (`CLAUDE.md`, `AGENTS.md`), Benutzerregeln, Skills und Werkzeuge automatisch in jede Anfrage mitsenden[^14]. Ohne wirksame Abschaltung führen zwei Forschende auf ihren Rechnern denselben Benchmark mit völlig unterschiedlichem Hintergrundkontext aus.

Bei Claude Code stieß ich nacheinander auf zwei Kontaminations-Ebenen: Im August 2026 beantwortete `claude -p` im Projektordner eine Kontrollfrage über das eigene Testkorpus aus der Repo-Doku und sendete 25.782 LLM-Input-Tokens Overhead mit. In einem leeren temporären Verzeichnis mit `--tools "" --strict-mcp-config` sank der Wert auf 1.814 LLM-Input-Tokens (im ausgelieferten Preset mit `--disable-slash-commands` auf 2.602), und auf die Kontrollfrage antwortete das Modell wie erwartet `NO-CONTEXT`[^15]. Bis Dezember wuchs mein persönliches Regel- und Skill-Setup unter `~/.claude/` stark an, und ein Vorab-Test an `claude-fable-5-2` zeigte selbst im leeren Verzeichnis wieder 16.079 LLM-Input-Tokens Overhead. Erst `--setting-sources ""` schaltete `user`-, `project`- und `local`-Konfigurationen ab und drückte den Wert auf 607 bis 741 LLM-Input-Tokens (gegenüber über 58.000 ohne Preset):

```bash
claude -p --output-format json --model claude-fable-5-2 \
  --tools "" --strict-mcp-config --disable-slash-commands \
  --setting-sources "" --system-prompt "$SYSTEM_PROMPT"
```

Eine gezielte Dreifach-Sonde am 18.12.2026 über alle drei Presets (Projektdatei, globale Benutzer-Anweisungen, Dateischreib-Tools) zeigte jedoch, dass nur Claude Code tatsächlich isoliert ist (Projektdatei: nein, Benutzer-Anweisungen: nein, Dateischreiben: nein). Von den 13 Hauptläufen in Tabelle 1 sind damit nur vier isoliert (die vier Läufe über Claude Code) und neun nicht (sechs über Antigravity, drei über Codex). Eine zusätzliche Messung über `codex exec --json` beziffert den Overhead bei Codex direkt: Selbst für eine Frage aus einem einzigen Satz schickt der Codex-Harness 13.558 bis 14.327 LLM-Input-Tokens mit. In Welle 2 läuft Codex zwar ohne Nutzerkonfiguration und mit explizit festgesetzter Thinking-Stufe `medium` (wodurch Schreib-Tools entfallen und die frühere undokumentierte Übernahme aus der persönlichen Konfiguration verschwindet), meine globale `AGENTS.md` lädt es aber weiterhin. Für `agy` gibt es derzeit gar kein wirksames Flag gegen globale Benutzerregeln, und es meldet in diesem Modus keine Input-Tokenzahl. Nach Abschluss der neuen Läufe wurde die Sonde nicht erneut ausgeführt. Alle Presets liegen offen in [cli_presets.py](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/src/mhd_pos_benchmark/adapters/cli_presets.py) bereit.

Lässt sich testen, ob der Harness selbst das Ergebnis verschiebt? In Welle 2 lief dasselbe Modell (`claude-opus-5-5`) im 200-Token-Modus einmal über Claude Code mit `--effort high` (isoliert) und einmal über Antigravity (`claude-opus-5-5-high`, nicht isoliert). Über Claude Code erreichte es 91,89 %, über Antigravity 91,34 % (+0,54 Prozentpunkte, 214 abweichende Wort-Tokens: 118 gewonnen, 77 verloren, 19 von falsch zu anders falsch). Unkorrigiert ergibt das *p* = 0,0041, nach Holm-Korrektur über alle 28 Paare (*p* = 0,061) hält der Unterschied nicht. Der Befund verlangt Vorsicht: Beide Wege unterscheiden sich in mehreren Punkten zugleich (Isolation, globale Anweisungsdatei, und es ist nicht gemessen, ob die beiden Thinking-Stufen identisch sind, zumal ein Kurztest auf einem Dokument bei Claude Code mit und ohne `--effort high` identisch auslief). Die Differenz liegt zwar über der größten gemessenen Lauf-zu-Lauf-Streuung (0,41 Punkte), jene stammt aber von anderen Modellen, und hier gibt es nur einen Lauf je Weg. Ein Harness-Effekt ist damit weder bewiesen noch ausgeschlossen.

## Zwei LLMs im Doppelpack und was dieser Test nicht beweist

Für ein langfristiges Korpusprojekt wie die MHDBDB zählt am Ende ein verlässlicher *Critical-Expert-in-the-Loop*-Workflow[^16]. Koppelt man das bereits früher betrachtete Volltext-Paar aus zwei Familien (`gemini-4-carbon-low` und `gpt-6.3-astra`), vergeben beide in Welle 2 auf 97,52 % der Wort-Tokens (7.344 von 7.531) exakt dasselbe Tag. Auf dieser Konsensmenge liegen sie bei 93,86 % Rohgenauigkeit (6.893 richtig, von den 451 gemeinsamen Abweichungen sind allein 213 der bekannte Hilfsverb-Konflikt). Nur 187 Wort-Tokens (2,48 %) erzeugen Dissens[^17], und das Verhältnis ist mit 81 nur von Gemini richtig getaggten gegenüber 73 nur von GPT richtig getaggten Fällen (33 beide falsch) spürbar ausgeglichener als vor dem Parser-Fix (99 zu 55). Kombiniert man die beiden stärksten Volltext-Läufe (`gemini-4-neon-medium` und `claude-fable-5-2`), schrumpft die Dissensliste sogar auf 138 Wort-Tokens (98,17 % Konsens, 6.940 von 7.393 richtig, im Dissens 57 zu 52 zu 29).

Die neue Wiederholungsmessung zwingt hier aber zu einer ehrlichen Einordnung: Zwei Durchläufe von `gemini-4-carbon-low` stimmen schon untereinander auf 98,17 bis 98,67 % der Wort-Tokens überein, zwei Durchläufe von `claude-fable-5-2` auf 99,04 bis 99,19 %. Zwei verschiedene Modellfamilien stimmen also kaum weniger stark überein als ein einzelnes LLM mit sich selbst. Ob die Dissensliste zweier Familien tatsächlich mehr echte philologische Fehler aufspürt als die Menge der Wörter, die bei wiederholtem Durchlauf eines einzelnen Modells kippen, ist noch nicht untersucht.

Was dieser Benchmark ausdrücklich nicht beweist:

- Abstände unter rund einem halben Prozentpunkt: Die Lauf-zu-Lauf-Streuung ist jetzt für zwei Modelle im Volltext gemessen (bis 0,41 Punkte), für die übrigen Modelle und im 200-Token-Modus gar nicht. Eine feine Rangfolge unter den fünf Spitzenmodellen ist nicht belegbar.
- Fehlende Isolation bei neun von dreizehn Hauptläufen: Nur Claude Code lief nachweislich isoliert. Codex und Antigravity luden globale Benutzer-Anweisungen, die Isolationssonde wurde nach den Läufen nicht wiederholt, und ob `--effort high` bei Claude Code das interne Thinking verändert, ist nicht geprüft.
- Kleine Textbasis und Stichprobengrenze: Satz-Bootstrap (756 Sätze) und Holm-Korrektur sind gerechnet, auf der Ebene der nur acht Texte trägt eine Mehrfachtest-Korrektur aber nicht (ein einzelner Text kann Abstände kippen). Zudem sind die acht Texte keine entworfene Stichprobe, sondern die acht Texte einer Zufallsauswahl, die ein früher Lauf abschloss (kein Text hat mehr als 1.775 Wort-Tokens). Soweit im ReM datiert, stammen die Werke aus dem 11./12. Jahrhundert (drei sind undatiert), während die Handschriften für 70,6 % der Wort-Tokens aus dem 13. Jahrhundert stammen. Geistliche Texte dominieren, höfische Epik und Fachprosa fehlen, und da ReM v2.1 seit 2024 offen im Netz liegt, ist Trainingsdaten-Kontamination nicht auszuschließen.
- Agentic Harnesses im Abo: Ohne feste API-Parameter (`temperature=0`, Seed) schwanken Antworten von Lauf zu Lauf, die Laufzeiten enthalten Plattformrauschen, und Kontingent- oder Wochenlimits sind nicht mitgemessen (das Gemini-Wochenlimit war nach wenigen Läufen erschöpft). (Der frühere Parser-Fehler bei den 235 gekürzten Zeilenumbruch-Wörtern ist in diesen Läufen behoben.)
- Indirekte Baselines: TreeTagger und historische Encoder wie GHisBERT[^18] liefen nicht im selben Setup mit, und die menschliche Inter-Annotator-Übereinstimmung im ReM ist für diese acht Texte unbekannt.

Für eigene DH-Projekte mit historischen Texten nehme ich vier robuste Praxiserfahrungen mit:

1. **Ein Parser-Bug kann eine ganze Rangfolge erfinden:** Bevor Modellunterschiede interpretiert werden, lohnt sich ein kritischer Blick auf Eingabe-Artefakte und auf die Eigenstreuung wiederholter Läufe.
2. **Volltext ist schneller und schadet nie:** Ganze Dokumente brachten bei allen fünf getesteten Modellen leicht bessere Werte (wenn auch meist innerhalb der Lauf-zu-Lauf-Streuung) und reduzierten in Welle 2 durchweg die Laufzeit.
3. **Belegprüfung schlägt Rohzahl:** Erst eine Zerlegung nach Fehlertypen (und eine Satz-Heuristik für bekannte Tagset-Konflikte) trennt Richtlinienstreit von echten sprachlichen Hürden.
4. **Isolation muss man messen statt annehmen:** Ein leeres Verzeichnis allein isoliert keinen Agentic Harness, und selbst ein Ein-Satz-Prompt kann über 14.000 LLM-Input-Tokens Overhead mitschleppen.

In der MHDBDB, wo TEI-Verweise auf das Wörterbuch (`@lemmaRef`) die möglichen Wortarten bereits eingrenzen, ist die Wahl damit angenehm entspannt: Statt einem vermeintlichen Einzelsieger hinterherzulaufen, reicht ein schnelles Volltext-LLM aus der Spitzengruppe (wie `gemini-4-carbon-low` oder `claude-fable-5-2`) als Haupt-Tagger, abgesichert durch einen zweiten Durchlauf oder ein zweites LLM aus einer anderen Familie und menschliche Prüfung auf der kleinen Restmenge.

## Selbst ausprobieren und nachnutzen

Der gesamte Benchmark steht offen unter CC BY-NC-SA 4.0 im GitHub-Repository [DigitalHumanitiesCraft/mhd-pos-tagging-benchmark](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark) bereit: inklusive der deterministischen HiTS-zu-MHDBDB-Zuordnung, aller Presets (wobei nur Claude Code vollständig isoliert ist), der Analyse-Befehle (`mhd-bench compare --stats` für Satz-Bootstrap und Holm-Korrektur sowie `mhd-bench vex-audit` für die Hilfsverb-Heuristik), der eingefrorenen Vorhersagen der zweiten Welle (`runs/v2-2026-12/`, Commit `9d54cad`) samt Reproduktions-Skript (`scripts/reproduce_v2_2026_12.sh`) sowie der archivierten ersten Runde (`runs/paper-2026-12/`). Wer eigene LLMs oder eigene historische Texte gegen das ReM prüfen möchte, kann das Setup lokal ausführen und jede Zahl ohne eigenen Modellaufruf nachrechnen. Ein interaktives Web-Frontend zum Erkunden der Ergebnisse, Fehlerpaare und Handschriften-Belege direkt im Browser ist in Arbeit.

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
[^3]: Code, HiTS-zu-MHDBDB-Zuordnung, Presets, eingefrorene Vorhersagen (`runs/v2-2026-12/` mit `scripts/reproduce_v2_2026_12.sh`, archivierte erste Runde unter `runs/paper-2026-12/`) und Test-Suite unter [mhd-pos-tagging-benchmark](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark) (CC BY-NC-SA 4.0, Welle 2 auf `main` ab Commit `9d54cad`). Methodisch orientiert sich das Design an den EvaLatin-Kampagnen: Sprugnoli, R., Passarotti, M., Cecchini, F. M. und Pellegrini, M. (2020). Overview of the EvaLatin 2020 Evaluation Campaign. *LT4HALA @ LREC 2020*, S. 105–110.
[^4]: Roussel, A., Klein, T., Dipper, S., Wegera, K.-P. und Wich-Reif, C. (2024). *Referenzkorpus Mittelhochdeutsch (1050–1350), Version 2.1*. ISLRN 937-948-254-174-0. CC BY-SA 4.0. [https://www.linguistics.rub.de/rem/](https://www.linguistics.rub.de/rem/). Zur ReM-spezifischen Struktur der CorA-XML-Dateien siehe außerdem [CORA-XML-FORMAT.md](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/docs/CORA-XML-FORMAT.md).
[^5]: Die acht fest über `--documents` ausgewählten ReM-Texte umfassen 8.741 Gesamt-Wort-Tokens (7.531 auswertbar, 1.210 ausgeschlossen): drei Prosatexte (*Brieger Psalmenfragmente* `M040`, *Predigtfragmente* `M174`, *Pierpont Morgan-Bildbeischriften* `M255`), vier Verstexte (*Kaiserchronik A Fragment S* `M121S`, *Idsteiner Sprüche der Väter* `M114`, *Auslegung des Vaterunser* `M021`, *Pfaffe Lambrecht: Tobias* `M226`) und den *Bamberger Blutsegen* (`M033`) als Prosa-Vers-Mischform.
[^6]: Vollständige Zuordnungstabelle unter [hits_to_mhdbdb.yaml](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/src/mhd_pos_benchmark/mapping/hits_to_mhdbdb.yaml) und Dokumentation unter [TAGSET-MAPPING.md](https://github.com/DigitalHumanitiesCraft/mhd-pos-tagging-benchmark/blob/main/docs/TAGSET-MAPPING.md).
[^7]: Dipper, S., Donhauser, K., Klein, T., Linde, S., Müller, S. und Wegera, K.-P. (2013). HiTS: ein Tagset für historische Sprachstufen des Deutschen. *Journal for Language Technology and Computational Linguistics (JLCL)*, 28(1): 85–137.
[^8]: Im Gesamtkorpus (406 Dokumente, 2.579.276 Wort-Tokens) deckt die Zuordnung 2.122.630 Wort-Tokens (82,3 %) ohne ungemapptes Tag ab. Bewusst ausgeschlossen sind Interpunktion (`$_`), unannotierte Stellen (`--`), Fremdsprachliches (`FM`) und explizit mehrdeutige Konjunktionen (`KO*`). Drei der 19 MHDBDB-Kategorien (`CNJ`, `IPA`, `DIG`) haben keine direkte statische Entsprechung in HiTS und gehören nicht zum geschlossenen 16er-Ausgabeset.
[^9]: Zum Paradigma des *Test-Time Compute* (mehr Rechenzeit bei der Antwortgenerierung statt größerer Modellgewichte) siehe Snell, C., Lee, J., Xu, K. und Kumar, A. (2024). Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters. *arXiv:2408.03314*, [https://arxiv.org/abs/2408.03314](https://arxiv.org/abs/2408.03314), sowie die Einordnung von Reasoning-Modellen im DHCraft-Beitrag [System 1.42](https://dhcraft.org/excellence/blog/System1-42/).
[^10]: Alle Paarvergleiche wurden auf drei Ebenen gerechnet: exakter Binomial-McNemar-Test auf den 7.531 Wort-Tokens (McNemar, Q., 1947, *Psychometrika*, 12(2): 153–157; Konfidenzintervalle in Abbildung 2 nach Wilson, E. B., 1927, *JASA*, 22(158): 209–212), gepaarter Cluster-Bootstrap über 756 ReM-Sätze (10.000 Resamples, innerhalb der Texte gezogen) und Holm-Bonferroni-Korrektur innerhalb jeder Abschnittslänge (200-Token-Abschnitte: 9 von 28 Paaren halten; Volltext: 3 von 10 Paaren halten). Alle Einzelwerte liegen im Benchmark-Repository unter `docs/analysis/v2-2026-12/`.
[^11]: Die 310 Hilfsverb-Formen (`VA*`) der acht Texte teilen sich nach der strengeren Satz-Heuristik (Regel A: jedes der 97 Partizipien II beansprucht die nächste Hilfsverb-Form) auf 216 Kopula/Vollverb, 90 echte Hilfsverben und 4 offene Fälle (nach der weiteren Regel B, also irgendein Partizip II im Satz, auf 189, 118 und 3, wobei beide Regeln bei 28 von 310 Fällen uneins sind).
[^12]: Im Detail betreffen die 55 weiteren dokumentierten Richtlinienkonflikte im Spitzenlauf (`gemini-4-neon-medium`, Volltext): 19× *sant*/*S.* (`ADJA` im ReM vs. `NAM` im Prompt), 14× *niht*-Varianten (`NA` vs. `NEG`), 13 substantivierte Adjektive (`ADJS` vs. `NOM`) sowie 9 flektierte Infinitive nach *ze* (`NA` vs. `VRB`, unter 11 `NOM`-gegen-`VRB`-Fällen).
[^13]: In den *Idsteiner Sprüchen der Väter* (`M114`) annotiert das ReM im Spitzenlauf alle 21 betroffenen Demonstrativa vor Nomen als substituierendes Demonstrativum (`DDS`) und alle 10 `ADV`-gegen-`PRP`-Fälle als getrennt geschriebenen Pronominaladverb-Teil (`PAVAP`).
[^14]: Zur Unterscheidung zwischen isoliertem LLM und umgebender Tool-Schicht siehe [Asymmetric Amplification](https://dhcraft.org/excellence/blog/Asymmetric-Amplification/#understanding-llms--tooling-overview--ai--chatgpt--frontier-llm--llm--open-source--open-weights).
[^15]: Alle Rohmessungen der Claude-Code-Isolation, die Codex-Input-Tokenmessung über `codex exec --json` sowie die Dreifach-Sonde vom 18.12.2026 sind im Entwicklungsjournal (`docs/JOURNAL.md`, Einträge vom 18.12.2026) und in `docs/isolation-probe-2026-12-18.json` im Benchmark-Repository dokumentiert.
[^16]: Zum Konzept des *Critical-Expert-in-the-Loop* siehe [Promptotyping mit Claude Sonnet 4](https://dhcraft.org/excellence/blog/Critical-Vibing-Claude-4).
[^17]: In den 187 Dissensfällen zwischen `gemini-4-carbon-low` und `gpt-6.3-astra` (Volltext) liegt Gemini 81-mal richtig, GPT 73-mal, und 33-mal verfehlen beide den Goldstandard. Bei den beiden stärksten Volltext-Läufen (`gemini-4-neon-medium` und `claude-fable-5-2`) liegt Gemini in den 138 Dissensfällen 57-mal richtig, Claude 52-mal, und 29-mal verfehlen beide den Goldstandard.
[^18]: Beck, C. und Köllner, M. (2023). GHisBERT: Training BERT from scratch for lexical semantic investigations across historical German language stages. *Proceedings of LChange @ ACL 2023*, S. 33–45.
