# scripts/review

Generatoren für **kuratorische Prüfseiten**: einzelne HTML-Dateien, die man an
eine Fachwissenschaftlerin verschickt und die sie ohne Installation im Browser
öffnet, um Belegstellen zu beurteilen und die Antworten zurückzuschicken. Dazu
Skripte, die **Prüflisten als TSV** erzeugen (unten, Vorgänge #462, #603, #554);
deren Ausgabe liegt unter `ingest/<bereich>/<vorgang>/`.

Angelegt am 21.09.2026 für #443 (das Format) und #359 (die erste Anwendung).

| Datei | Rolle |
|---|---|
| `review_page.py` | **Das Format aus #443.** Nimmt eine Fallliste entgegen und gibt eine fertige HTML-Seite zurück. Kennt keinen Vorgang und keine Daten |
| `build-443-muster.py` | #443: die Musterseite `examples/review-pages/443-muster.html` aus drei erledigten Fällen von #359, zum Ausprobieren und als Gegenstand von `review-443-muster.spec.js`. **Nach jeder Änderung an `review_page.py` neu erzeugen**; `--pruefen` meldet eine Abweichung |
| `collect-359-evidence.py` | Holt die Belegstellen für #359 aus den 667 TEI-Dateien |
| `build-359-page.py` | Setzt Belege und Bewertungen zur Seite für #359 zusammen |
| `find-370-nachtrag.py` | #370 Punkt 2: die WZB-Paare ohne `@corresp`, die seit der Arbeitsliste vom 31.08. dazugekommen sind |
| `collect-370-evidence.py` | #370 Punkt 2: Belege, Kontext und Konkurrenzlemmata je Paar nach `ingest/wzb/370-corresp/evidenz.json` |
| `build-370-entscheidungen.py` | #370 Punkt 2: `entscheidungen.csv` aus Evidenz und den Handurteilen in `urteile-manuell.csv` |
| `build-370-pruefseite.py` | #370 Punkt 2: die Prüfseite `pruefseite-370.html` für die PRUEFSEITE-Paare |
| `build-526-pruefseite.py` | #526 Punkt 4: die Prüfseite `ingest/pos-disambig/526-breve-wn/pruefseite-526.html` für die WZB-Breve-Tokens, die #536 nicht annotiert hat. Die Kandidaten stehen im Skript und werden beim Lauf gegen `lexicon.xml` geprüft |
| `build-560-pruefseite.py` | #560 Frage 6: die Prüfseite `ingest/wzb/370-corresp/pruefseite-560-abc.html` für die ganzen Wörter am Lemma `abc` (41 Schreibungen aus `abc-befunde.csv`), eine Karte je Schreibung mit allen Belegen. Gruppen und Kandidaten stehen im Skript und werden beim Lauf gegen `lexicon.xml` und das TEI geprüft |
| `build-560-wortreste-pruefseite.py` | #560: die Prüfseite `ingest/wzb/560-wortreste/pruefseite-560-wortreste.html` samt `faelle.csv` für die Wortreste am Lemma `abc` (`ber`, `be`, `dei`, `nen`, `ner`, `st`, `te`), eine Karte je Token mit dem Vers (Zeile davor und danach, Zeilenwechsel sichtbar) und dem Nachbarteil. Wo der Nachbarteil eindeutig ist, steht dazu die verbundene Form und, wenn Regel E ein einheitliches Lemma findet, ein gekennzeichneter Vorschlag; sonst nennt die Karte die möglichen Partner davor und danach und schlägt nichts vor. Die Fälle ermittelt das Skript aus `tei/WZB.tei.xml` und bricht ab, wenn die Zahl je Form von der Erwartung abweicht |
| `build-139-pruefseite.py` | #139: die Prüfseite `ingest/cor/phase3/pruefseite-139-m11.html` samt `faelle-139-m11.csv`: 50 zufällig gezogene Wörter aus COR_M11, deren Bedeutung (`@ana`) ein Sprachmodell am Kontext gewählt hat, je Lemma höchstens zwei. Sie sucht Fehlermuster, eine Fehlerquote für das Buch gibt sie nicht her |

Dazu kommen Skripte vom 16.10.2026, die **Prüflisten als TSV** statt Prüfseiten erzeugen. Sie benutzen `review_page.py` nicht. Die Skripte, die Dateien erzeugen (`collect-462-pos.py`, `collect-27-of-ob.py`, `vorsortieren-603.py`, `zotero-abgleich-554.py`, `klug-links-554.py`), verlangen einen Ausgabeordner außerhalb des Repos oder in einem Unterordner von `temp/` (gitignoriert), schreiben nur dorthin und brechen bei jedem anderen Ordner im Repo ab (`zotero-abgleich-554.py` nimmt auch `temp/` selbst). `stichprobe2-603.py` und `ana-603.py` haben diese Sperre nicht: sie lesen den Ordner, den man ihnen gibt, und `stichprobe2-603.py` schreibt seine Stichprobe dorthin; man gibt ihnen den Ausgabeordner von `vorsortieren-603.py`. Die eingecheckten Dateien erneuert man, indem man die Ausgabe vergleicht und bewusst kopiert. Wo die eingecheckte Fassung liegt, steht in der Rolle:

| Datei | Rolle |
|---|---|
| `collect-462-pos.py` | #462: Korpusbelege der 25 Lemmata, bei denen Lexikon und Korpus in der Wortart auseinanderliegen, in den Ausgabeordner (`belege.tsv`, dazu `lexikon.json` und `zaehlung.txt`); eingecheckt ist `ingest/pos-disambig/462-pos/belege.tsv` |
| `collect-27-of-ob.py` | #27: alle Wörter mit Text `of`, Lemma `ob` (`lemma_9329`) und `@pos` `CNJ` mit je 8 Wörtern Kontext und der Stelle (Kette der `@n` der umgebenden Elemente) in den Ausgabeordner (`belege.tsv` mit leeren Spalten `entscheidung` und `anmerkung`, dazu `ohne-lemma.tsv` mit den `of` ganz ohne `@lemmaRef` und einer Spalte `pos`, und `zaehlung.txt`). Eingecheckt sind `ingest/pos-disambig/27-of-ob/belege.tsv` und `ohne-lemma.tsv`. Weicht die Trefferzahl von 106 in 17 Dateien oder von 139 in 2 Dateien ab, warnt das Skript |
| `vorsortieren-603.py` | #603: Belege der Bedeutungen mit `concept_21111000` nach Tier, Mensch oder unklar vorsortiert, Regeln T1/T2/M1-M3 (M1 mit ich, wir, ir; `dû` ist kein Auslöser, siehe README dort); liest die Eingabe `agent-faelle.tsv` aus `ingest/review/603-ernaehrung/`, wo auch die eingecheckten Ausgaben liegen |
| `stichprobe2-603.py` | #603: zweite Stichprobe (Klasse `tier` ohne Mensch-Treffer), liest die große Ausgabe von `vorsortieren-603.py` |
| `ana-603.py` | #603: Kennzahlen zu den Bedeutungen aus `senses-21111000.tsv` und `lemmata-ohne-ana.tsv` auf der Konsole |
| `zotero-abgleich-554.py` | #554: Abgleich der Literatur aus `literatur.tsv` gegen zwei Zotero-Gruppen; eingecheckt ist `ingest/glossar-554/zotero-abgleich.tsv`. **Braucht das Netz** (Zotero-API) |
| `klug-links-554.py` | #554: Klug-Verweise. Phase 1 holt Pflanzenseiten (**Netz**) und schreibt ein Dossier; Phase 2 (`--nur-urteile`, ohne Netz) schreibt `klug-links.tsv` aus `klug-urteile.tsv` (beide eingecheckt unter `ingest/glossar-554/`); `--aus <Ordner>` ist Pflicht, falsche Urteile oder Doppelte brechen ab |

Vom Lauf am 18.10.2026 kommen fünf Skripte dazu, drei für die zweite Lesung zu #603 und zwei Messungen. Aufruf, Eingaben und Ausgaben stehen jeweils im Docstring:

| Datei | Rolle |
|---|---|
| `stapel-603.py` | #603: Lesestapel mit weitem Kontext aus dem TEI, ohne die Klasse der Vorsortierung; fehlt eine `w_id` im TEI, bricht der Lauf ab |
| `verbinden-lesung-603.py` | #603: verbindet die Urteile der Lesenden über `nr` mit der Eingabe und prüft sie; ein Formfehler oder eine Zeile ohne Urteil endet mit Exit 1 ohne Ausgabedatei |
| `auswerten-lesung-603.py` | #603: fügt die Teile zusammen und zählt je Bedeutung und Lemma für die Konzeptfrage |
| `messen-461-sense3004.py` | #461: wie viele der Belege an `lemma_1958_sense_3004` einen lebenden Körper meinen; die Einstufung steht als Leseurteil im Skript, das Skript prüft die Menge |
| `messen-554-zahlen.py` | #554: heutige Trefferzahlen für die Glossarkommentare am heutigen Korpus; zählt `<l>` nur in Texten ohne `<lb/>` (WZB-Regel aus `docs/TEI-MODEL.md` §3.2) |

Am 18.12.2026 kommen zwei Skripte für #824 dazu, die falsche Lemmata suchen und geprüfte Korrekturen eintragen:

| Datei | Rolle |
|---|---|
| `parallelstellen-824.py` | #824: sucht gleiche Wortfolgen in verschiedenen Texten, in denen ein Wort verschiedene Lemmata trägt, als TSV. Das Ergebnis ist eine Leseliste, keine Korrekturliste |
| `korrigiere-lemmata-824.py` | #824: trägt eine geprüfte Korrekturliste in `tei/` ein (`@lemmaRef`, `@pos`, `@corresp`, `@ana`, `<change>`). **Ändert den Korpus**; ein Listenfehler bricht vor dem ersten Schreiben ab, `--trocken` schreibt nichts, `--verfahren` sagt im `<change>`, wie die Stellen gefunden wurden. Listen unter `ingest/review/824/` |

Bei allen Gruppen liegen Material und Ausgabe nicht hier, sondern neben ihren
Daten, etwa für #359 unter
[`ingest/review/359-borek/`](../../ingest/review/359-borek/README.md) und für
#603 unter [`ingest/review/603-ernaehrung/`](../../ingest/review/603-ernaehrung/README.md):
erzeugte Artefakte gehören neben ihre Daten und nicht neben ihren Generator.

## Die eine Entscheidung, die das Format trägt

**Die Seite trägt ihre Daten eingebettet und lädt nichts nach.** KZW im Body von
#443: „Für mich ist die einzelne HTML-Datei, die man verschickt und ohne
Installation im Browser öffnet, weiterhin das gewünschte Grundformat.“ Eine
nachladende Seite scheitert unter `file://` an CORS, also genau in der Lage,
für die sie gebaut ist.

Der Preis ist, dass die Seite altert. Die Antwort darauf ist der Generator und
nicht ein Nachladeweg: ändern sich die Daten, wird die Seite neu erzeugt. Der
Datenstand steht deshalb sichtbar im Kopf jeder Seite.

Aus derselben Entscheidung folgt, dass hier **nichts** aus `assets/` oder
`playground/` benutzt wird. Die Farben, Abstände und Icons kommen aus
`docs/DESIGN.md` und stehen wörtlich in `review_page.py`, statt importiert zu
werden. Eine Datei mit einer Abhängigkeit auf das Repositorium ist keine Datei,
die man verschicken kann.

## Eine neue Prüfseite bauen

`review_page.render(spec)` erwartet ein Wörterbuch mit diesen Pflichtfeldern:

| Feld | Inhalt |
|---|---|
| `kennung` | Kurzname der Seite. Steht im Export und verhindert, dass ein fremder Export eingelesen wird |
| `titel`, `untertitel` | Kopf der Seite |
| `vorgang` | Die Ticketnummer, etwa `#359` |
| `anleitung` | Absätze der Prüfanleitung (HTML erlaubt) |
| `datenstand` | Paare aus Beschriftung und Wert. **Ohne diese Angabe lässt sich später nicht feststellen, worauf eine Antwort sich bezog** |
| `gruppen` | Abschnitte mit `id`, `titel`, `beschreibung` |
| `faelle` | Die Karten, siehe unten |

Optional: `vorab` (ein Block über dem Datenstand, für das, was vor allen Karten
gelesen werden muss) und `fuss`.

Ein Fall braucht `id`, `gruppe`, `kopf`, `frage`, `belege`, `optionen` und
darf `merkmale`, `vorschlag` und `beleg_hinweis` tragen. Fehlt ein Pflichtfeld
oder ist eine `id` doppelt, bricht `render` ab.

**Die Prosafelder sind HTML und werden nicht escaped.** Welche das sind, sagt
`HTML_FELDER` und `HTML_FELDER_VORSCHLAG` in `review_page.py`. Der Generator
ist für beides zuständig: escapen, was Text ist, und auszeichnen, was
Auszeichnung braucht. Diese Trennung ist die einzige Stelle des Formats, an der
man etwas falsch machen kann, ohne dass es auffällt, deshalb hält `render` sie
nach: **ein Rückwärtsstrich in einem HTML-Feld bricht den Lauf ab**, denn dort
steht dann eine Auszeichnung, die niemand gesetzt hat. In der ersten Runde zu
#443 sind auf diesem Weg **52 Rückwärtsstriche auf 20 Zeilen** in den sichtbaren
Text geraten (das ganze Dokument trug 58 auf 22 Zeilen, die übrigen sind
JavaScript), während die Nachbarfelder daneben richtig gesetzt waren.

**Und der Rückweg braucht eine zweite Prüfung.** Ein Feld, das Auszeichnung
bekommt, lebt als Text weiter: `vorschlagText` geht in die eingebetteten Daten,
von dort in den JSON-Export und in den lesbaren Bericht, der ihn escapet.
`_pruefe_textfelder` lehnt deshalb Markup in jedem Feld ab, das als Text
exportiert wird. Ohne diese Prüfung fände die Fachwissenschaftlerin in ihrer
eigenen Rückgabe wörtlich `<span class="mono">hurt</span>`.

**Diese Prüfung hat eine bekannte Lücke, und sie steht hier, statt behoben zu
sein.** Sie sucht nach einem Muster, und ein Muster kann ein geschriebenes
`<pc>` nicht von einem durchgerutschten `<span>` unterscheiden: wer in einer
Begründung ein TEI-Element nennt, bekommt einen Abbruch mit einer Meldung, die
in die falsche Richtung weist. In den 45 Fällen von #359 tritt das nicht auf,
gemessen sind null Treffer über alle drei Textfelder.

**Der Versuch, sie durch einen Vergleich mit der Quelle zu ersetzen, ist
zurückgenommen worden, und der Grund gehört zur Lücke dazu.** Der Vergleich
leitete den erwarteten Wert mit demselben Ausdruck aus derselben Quelle ab, den
der Generator benutzt, und konnte deshalb nur melden, dass beide Stellen
auseinanderlaufen, nichts über den Inhalt. Vor allem verlor er die Eigenschaft,
auf die es ankommt: dass ein `<span>` in einem Textfeld **immer** falsch ist,
gleich woher es stammt. Ein ausgezeichnetes Feld, das nicht in `HTML_FELDER`
steht, lief damit durch, also genau das Fehlerbild, gegen das die Prüfung
gebaut war.

**Wer sie eines Tages schärfen will, hat den kürzeren Weg hier:** `markup()`
erzeugt genau drei Zeichenketten, `<span class="zit">`, `<span class="mono">`
und `<b>`. Auf diese drei zu prüfen statt auf ein Muster hat keinen Fehlalarm
bei `<pc>`, und die eine Annahme, die dann bleibt, steht an derselben Funktion,
die das Markup erzeugt.

**Die Antwortoptionen bringt jeder Fall selbst mit.** Das ist Alans erster
Punkt aus #443: eine Liste, die für alle Fälle dieselbe ist, besteht zum
größten Teil aus Möglichkeiten, die nicht zutreffen. Die freie Antwort hängt
das Format an jede Karte, unabhängig von den Optionen.

## Was das Format zusichert

- **Drei Bearbeitungsstände**: unbearbeitet, entschieden, geprüft und offen.
  Der dritte ist eine vollwertige Rückmeldung und bleibt im Export erhalten
  (Alans dritter Punkt).
- **Der Kommentar hängt an keiner Antwort**, ist immer sichtbar, vier Zeilen
  hoch und vergrößerbar (Alans zweiter Punkt).
- **Ein Maschinenvorschlag ist als solcher bezeichnet**, mit Begründung und
  Unsicherheit, und die Seite sagt an jeder Karte, dass er keine Entscheidung
  ist. Es gibt keine Sammelaktion, die viele Fälle auf einen Wert setzt.
- **Gespeichert wird im Browser**, mit sichtbarer Anzeige. Die Anzeige kennt
  drei Zustände, darunter „Browser speichert nicht“: unter `file://` kann
  `localStorage` je nach Browsereinstellung fehlschlagen, und dann muss die
  Seite es sagen statt es zu verschweigen.
- **Zurück kommt JSON und ein lesbarer HTML-Bericht.** Der Import liest nur
  einen Export derselben Kennung ein und sagt, was er ersetzt hat. Gezählt
  werden dabei auf beiden Seiten die **bearbeiteten** Fälle: der Export
  schreibt jeden Fall der Seite, auch den unberührten, und eine Meldung, die
  immer dieselbe Zahl nennt, ist keine.

Seit Fassung 1.1.0 (23.12.2026), aus KZWs Wünschen vom 23.09. und den Rückläufen:

- **Dunkel ist voreingestellt**, mit Umschalter. Gedruckt wird hell.
- **Ein kurzer, leiser Ton**, wenn ein Fall fertig wird, mit Knopf zum
  Abschalten. Er kommt nicht beim Umentscheiden, Zurücksetzen oder Import.
- **Eine Eingabe ohne Bearbeitungsstand fällt auf.** In #390 waren Wortform und
  Kommentar eingetragen, der Bestätigungsklick fehlte. Die Karte sagt es, der
  Export fragt nach und trägt je Fall `eingabeOhneStand`.
- **Der Export fragt nach, wenn der Name fehlt**, weil sich die Rückgabe sonst
  niemandem zuordnen lässt. Beide Rückfragen lassen sich übergehen.
- **Der Bericht enthält die Daten des JSON-Exports** und lässt sich wie dieser
  einlesen. In #390 kam nur der Bericht zurück.
- **Nach einem Import lässt sich weiterarbeiten.** In Fassung 1.0.0 ging jede
  Eingabe nach einem Import still verloren, bis die Seite neu geladen wurde.

**Schon erzeugte Seiten tragen die Fassung, mit der sie gebaut wurden.** Sie
sind nicht neu gebaut: Auf einigen liegt eine offene Frage, und ein Neubau
würde auch ihren Datenstand ändern. Wer eine davon neu baut, trägt in ihrer
Spec vor dem Export einen Namen ein (`review-370.spec.js` und
`review-560-wortreste.spec.js` tun das im ersten Test nicht).

## Was beim Bauen zu beachten ist

- **Keine externen Verweise.** Kein CDN, kein Tailwind, keine Schriftart aus
  dem Netz. `scripts/audit/check-no-cdn.py` prüft die ausgelieferten Seiten,
  aber nicht diese; die Prüfung dafür gehört in den jeweiligen Generator.
- **Keine Emoji.** Heroicons als inline SVG, wie im ganzen Projekt.
- **Echte Umlaute, keine Em-Dashes.** Der Text dieser Seiten ist
  benutzersichtbare deutsche Prosa, auch wenn er aus einer JSON-Datei kommt.
  Die ASCII-Konvention der Skriptkommentare gilt hier nicht.
- **Daten in `<script>` müssen `</` maskieren.** `review_page._json_inline`
  tut das; ein Belegtext mit `</script>` darin würde die Seite sonst zerlegen.
