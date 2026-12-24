---
name: projekt-playground-frontend
description: Hauptseite und Playground: Suchpfad, Ergebniskarten, Reader, Werkzeugzustand
metadata:
  type: project
---
**Hash bis innerHTML:** router.js `parseHash` -> `handleMultiLemmaRoute` (IDs nur bei `/^\d+$/`) -> `MultiLemmaSearchUI.executeSearch` -> tei-ui.js `display*` -> ui-helpers.js `displaySummaryResults`/`displayHinweis`. `mode` per Whitelist, `dist` per parseInt, `q` nur in `input.value`. Roh gerendert: concept-explorer.js `searchTerm`, lemma-explorer.js `componentText`.

**Suche und Nummernpfad**
- `fetch` sitzt in ui-helpers.js (`enrichFileResults`), nicht in multi-lemma-search.js. „Bis zu 50 Fundstellen je Karte" = tei-ui.js `fileResults.slice(0, 50)`.
- Nummer als Eingabe: `assets/js/lib/lemma-id-input.js` `parseLemmaIdInput` für search-engine.js `resolveSearchTerm` und tei-ui.js `resolveLemmaIds`.
- **Ziffernlemmata:** Prüfbeispiel `1` (lemma_1 *a* gegen lemma_53328, auf das alle Ziffernschlüssel des Wörterbuchs zeigen). Jede Übergabe per Schreibform (`korpus.html?search=`, Varianten-Chips, `lemmata=`) landet beim Nummern-Lemma, Übergaben per `ids=` sind gepinnt. Linkmuster der Begriffshilfe ebenso auf Leerzeichen und `1` prüfen, Generator mit `--out <scratch>` und `cmp`.
- **ID-Eingabe in den Registern und der Begriffs-Verteilung** (`authority-id-input.js`): in den Registern ADDITIV vor den Texttreffern, in concept-distribution `resolveQuery` ERSETZEND. ID-Formen sind uneinheitlich (hex, `work_WZB`, UUIDs, `person_anonym`): vor einem Befund zählen.
- Gleicher-Hash-Falle: die Lemmaliste eines Begriffs (`showLemmasWithConcept`) rendert nur unter `#concepts` und `#names`. Der Begriffshilfe-Download (`build-begriffshilfe.py`, byte-gleich gegatet) beschreibt das Suchfeld des Begriffe-Explorers: den Satz gegen das Verhalten halten.
- Dokumentsuche: Karte `.result-summary-dokument`, Fundstellen lazy über `dokument-belege.js`, Links mit `position=<§B-Position>`, der Reader zählt in `processWord` gleich.

**Hilfetext über die Suche prüfen (#579)**
- Ohne Browser nachfahrbar: in Node `window = globalThis`, `playground = { authorityManager, teiManager, corpusData }` mit `includedTexts` aller Texte setzen, dann `TEIExplorer.resolveLemmaIds` und `searchMultipleLemmasUsingIndex` rufen. Die Module laden ohne DOM, wenn `document.querySelector`/`getElementById` null liefern.
- Typische falsche Allaussagen: „in Prosa findet der Vers-Modus nichts" (WZB ist Prosa mit `<l>` und liefert Treffer), „listet alle Lemmata" (Explorer schneidet alphabetisch bei `maxResults: 50`), „Schreibform genügt" (`matches[0]`, Gegenbeispiel `las` -> lâzen), „Versangabe ablesen" (Leseansicht zeigt nur die erste und jede fünfte Nummer), Zählung nur in PZ/WH abschnittsweise.
- Neue Tailwind-Klassen im HTML gegen `assets/css/tailwind-output.css` greppen: committetes Build-Artefakt, in CI nicht gegatet.

**Ergebniskarten (`setupSummaryExpansion`, ui-helpers.js)**
- Der Listener hängt an der ganzen `<article>`, umgeklappt wird nur bei Klick in `.summary-header, .summary-expand-hint`. Padding ist tote Zone, obwohl `cursor: pointer` und Hover-Lift an der ganzen Karte hängen. Spec-Klick `x: 10` liegt im Padding.
- Zeiger- und „nur"-Aussagen am gerenderten Zustand messen (`setContent` plus echtes `style.css`).
- `role=button` auf `.summary-header` macht den ganzen Kopfinhalt zum Namen, ein Link darin ist verschachtelt interaktiv: per `ariaSnapshot()` messen, `getByRole('link')` bleibt grün.
- **Spezifität gegen die Touch-Ausnahme:** `@media (pointer: coarse)` nimmt Hover mit `.result-summary:hover` (0,2,0) zurück. Hover-Regeln mit `:not(.x)` oder `:has(...)` haben (0,3,0) und schlagen sie (`:where()` senkt). `box-shadow:none` im Hover löscht auch das `shadow-sm` der Ruhe.
- Der Hinweistext ist über `aria-labelledby` Teil des Knopfnamens: jeden Pfad prüfen, der ihn zurücksetzt. Der Guard `!fileResults[0].text` ist bei Nähe- und Vers-Ergebnissen immer wahr (`tei-manager.js` legt nie `text` an).

**Scrollen (#554):** Lemmaseite und Playground haben den sticky `<header>` aus `_nav.html`. Der Lemma-Explorer scrollt das Fenster, `#resultsContainer` bleibt bei `scrollTop` 0. Ausfallprobe: `Element.prototype.scrollIntoView` per `page.evaluate` stummschalten.

**Reader ohne `position`** springt nach 600 ms zum ersten Beleg: „öffnet sich am Anfang" ist dann falsch.

**Layout messen nach `innerHTML`** ist auf der Lemmaseite wirkungslos, solange `#lemmaContent` `hidden` trägt (`renderLemma` läuft vor dem Aufdecken). Aufrufpfad bis zum `classList.remove('hidden')` verfolgen. Schwellen-Specs mit null Zeilen Marge prüfen bei anderer Schrift (Linux-CI) still nichts.

**Laufende Versnummern (Index statt `l/@n`)** zeigen genau zwei Werkzeuge: Hapax (`verseForPosition`) und die Suche „Im selben Vers" (`verseN`, „Gemeinsam in Vers N"). Gezählt werden nur Verse mit mindestens einem lemmatisierten Wort. Reimwörterbuch, KWIC und Reader nennen `l/@n`. Ein Wort außerhalb jedes `<l>` bekäme bei Hapax die Nummer des Verses davor, die Vers-Suche findet es gar nicht. **Hapax zeigt nur Lemmata mit Korpusfrequenz ≤ 3** (`FREQ_OPTIONS`): vor „stand dort unter Nummer N" die Korpusfrequenz der Wörter zählen. Bei FDS (23.12.2026) hatte Runde 1 den Satz aus dem Code gefolgert, keins der 15 Wörter konnte je erscheinen.

**Korpusauswahl (#204):** `selectedTextsThunk` liefert nur die Auswahl, Instanzzustand (`state.scope`, `state.result`, `this.selected`) überlebt die Verengung: `this.state`/`this._*` je Werkzeug durchgehen. `_corpusAgg` (Hapax) und `_textById` (Reim) hängen am ungefilterten Thunk. Leer-Guard (#539): Werkzeuge mit Suchfeld löschen, die ohne stempeln.

**Lesepanel (#434):** populateModal setzt vier Kopffelder, `showEmptyState` leert nur Titel und Body: neue Schließpfade gegen alle vier halten. `lastSearchTerm` wird vor dem `try` gesetzt.

**Singular/Plural-Fundlisten (#643):** eine Suche nach `${n} Belege` verpasst ein Adjektiv dazwischen (horses-explorer `Die ${n} angezeigten Belege`, im Tooltip) und den Dativ (`${a} von ${b} Belegen`, rhyme-dictionary bei `minCount` 1). Andere Nomen derselben Ansicht (`Lemmata`, `Reimpartner`) mitprüfen. Erreichbarkeit von n=1 am Index zählen (`data/naming-index.json.gz`, `data/horses-index.json.gz`), nicht behaupten. Neuer Faltungs-Aufruf auf MHD-Text: CONTRACTS.md §Fold nennt die Ausnahmen einzeln.

**Footer, Logos, SEO:** Footer-Quelle `includes/_footer.html`. Alle Seiten in `PAGES` von `build-pages.py` tragen Chrome und SEO, `404.html` nur Matomo. Wer eine Seite zwischen den Listen verschiebt: `docs/DECISIONS.md` ADR-004 (Clear-Cache-Satz) und `docs/ARCHITECTURE.md` API-Abschnitt nennen die Seitenmengen mit. og:description wird aus `name="description"` kopiert: eine ungegatete Zahl dort steht doppelt.
