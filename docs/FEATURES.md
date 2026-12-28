# Features

This document describes user-facing functionality of the MHDBDB TEI Repository, organized by interface (Main Site vs Playground).

## Main Site Features

The main site provides a streamlined interface optimized for students and general users.

### Single Lemma Search

Search for Middle High German words across the corpus with automatic normalization and variant resolution.

**How it works:**
- User enters search term
- System normalizes MHG characters (â→a, ô→o, ü→ue)
- Resolves orthographic variants (e.g., "brot", "brott" → "brôt")
- Searches across selected texts
- **Lemma number as input (#467):** `4086` or `lemma_4086` means exactly that lemma, bypassing the variant resolution; the lemma appears in the info box even without hits in the selection, an unknown number finds nothing (CONTRACTS §C.1.2)
- **Multi-lemma disambiguation:** When search resolves to multiple lemmata, results are deduplicated by text with all matched lemmata displayed
- **Ambiguous written forms (#378, ADR-021):** A form that several lemmata attest (`hab`: *haben*, *habe* and *heben*) resolves to all of them, and the info box says so: „Diese Schreibform kann zu mehreren Lemmata gehören. Die Lemmata stehen in der Reihenfolge, wie häufig diese Schreibform im Korpus beim jeweiligen Lemma belegt ist." Nothing is decided for the reader by a tie-break (CONTRACTS §C)
- Returns results with match counts aggregated across lemmata

**Visual design:**
- Blue info box showing all matched lemmata as badges
- White result cards showing title, sigle, author
- Match count with lemma indicator (e.g., "2399 Treffer (2 Lemmata)")
- Auto-scroll to results with offset for sticky header

### KWIC concordance in the search results (#129)

An expandable keyword-in-context concordance per matching text, with line references (suggested by K.M. Schmidt).

**How it works:**
- „Belege anzeigen" in the result card (list view) or the chevron column (table view)
- The TEI is loaded on demand (through the reader cache), `assets/js/search/kwic-service.js` extracts the citations
- Configurable context window (5/10/15/20 words per side, default 10)
- Line reference per citation: verse (`<l n>`) before prose line (`<lb n>`) before page (`<pb n>`)
- Display cap of 100 citations per text (the total is stated)
- Clicking a citation opens the reading view at exactly that occurrence (`targetPosition`)
- Position counting in parity with CONTRACTS §B (only `<w>` with `@lemmaRef`); hit matching exact via `lemmaRefMatchesId` (§B.1)
- **Citation export (#203):** the button „Belege (CSV)" in the panel header exports ALL occurrences of the text (no display cap, current context width) as CSV (UTF-8 BOM): columns `Vers/Zeile | Kontext davor | Keyword | Kontext danach`; file name `mhdbdb-belege-<lemma>-<sigle>-<datum>.csv`

### Table view of the search results (#114)

A switchable result presentation, list against table, for the question „how does a lemma spread across the corpus" (a user request carried over from the old MHDBDB).

**How it works:**
- Toggle in the results header, the choice persists in `localStorage` (`mhdbdb-results-view`)
- Sortable columns: title (with sigle prefix), author, hits, frequency per 10k words, keyness (LL), words, plus the citation column (KWIC #129)
- The results header shows `N von X ausgewählten Texten · M Treffer gesamt` (in the list view as well; X is the search space at the time of the search, #204)
- **Total row** (sticky `<tfoot>`): sum of hits, overall frequency, sum of words across all result texts
- **Keyness (LL):** signed log-likelihood (Dunning 1993) of the hit frequency in the text against the rest of the whole corpus; values ≥ 10.83 (p<0.001) are marked bold and in the brand color, meaning a keyword of that text (reference: Linda's naming-analysis). The reference corpus is always every text of the corpus index, independent of the text selection; contingency table and signing are normative in [CONTRACTS §H.1](CONTRACTS.md#h1-keyness-signed-log-likelihood-114)
- **Types and dictionary links:** for each resolved lemma (max. 3) the lemma panel shows the spellings from the variants dictionary (expandable; MHG-normalized search forms, not original graphies, and labelled as such) plus asynchronously loaded deep links into five dictionaries (MWB, Lexer, Lexer-Nachträge, Benecke/Müller/Zarncke, Findebuch) through the shared, session-cached client `assets/js/lib/woerterbuchnetz.js` (#258, CONTRACTS §D.2). The sigle appears once per dictionary and carries the full title as a tooltip; up to three entries are linked per dictionary, with a grammatical note to tell homographs apart
- Export: TSV to clipboard („Kopieren") plus CSV download (UTF-8 BOM, RFC 4180 quoting), respecting the current sorting; the total row is deliberately not exported
- Clicking a row opens the reader (switching to the list layout automatically; the localStorage preference stays `table`)

### Text Selection Interface

Include/exclude specific texts from search corpus.

**How it works:**
- The selection list stands in the search column and is always visible
- See all texts with checkboxes (all checked by default)
- Filter by title, sigle, or author
- **Genre suggestions (#433):** typing a genre name into the filter field offers matching genres; a click selects exactly the texts of that genre, subgenres included. Unlike the filter text itself, this changes the selection
- Bulk actions: „Alle" / „Keine" / „Nur diese" (the filtered ones only, shown while a filter is active)
- Search respects selected texts
- **Filter is not selection, and that is now guarded (#204):** the filter only hides rows, it does not change the selection. If a wider selection was searched while a filter was active, a note appears above the results with a one-click correction („Nur die M gefilterten Texte durchsuchen"); the zero-hit box names both term and search space („0 Treffer für ‚X' in N ausgewählten Texten")

**Use cases:**
- Genre-specific search (select only mystical prose)
- Author-specific search (select all Meister Eckhart works)
- Comparative analysis across selected authors

### Reading View

Full-text immersive reader with multi-lemma highlighting and rich metadata.

**Key features:**
- **Multi-lemma highlighting:** Up to 5 lemmas with distinct colors (red, blue, green, yellow, purple)
- **Rich metadata panel:** Work details, author info, bibliographic references
- **Edition navigation:** Navigate between related editions (sigles) of same work while preserving highlights
- **TEI structural rendering:** Full support for structural elements (headings, divisions, stanzas, page/column breaks, caesuras, editor insertions)
- **Wikidata integration:** Automatic image fetching with attribution
- **Dual identifiers:** Separate GND/Wikidata for work vs author
- **Attribution status (#452):** the author line shows every attribution that counts with its status, e.g. „Anonym; Konrad von Würzburg (umstritten)" (RHB). A *Bearbeiter* (BAX) and a rejected attribution (Bligger von Steinach at CR) stand in the metadata panel under „Bearbeiter" and „Frühere Zuschreibungen", the evidence as tooltip; neither counts as author. The result table and its CSV carry the same line. Rules: [CONTRACTS.md F.6](CONTRACTS.md#f6-attribution-status-which-author-a-reader-sees-452)
- **Context navigation:** Prev/next buttons to jump between occurrences
- **Jump to a verse (#655, wish of Linda Beutel-Thurow):** a field „Zu Vers" in the reading header. Where the numeric `<l @n>` of a text are unique, a plain number jumps (ROL 5579). Where they repeat, the input is section and verse, `339.26`, keyed by the `@n` of the nearest `<div>`, or failing that the nearest `<div>` or `<lg>`; every numeric verse must then have such a section. Where neither key is unique, and in texts without numeric verse numbers, the field stays hidden: no guessing between several candidates (decided by chsteiner on 2026-11-04). Measured on 2026-11-04 over the 667 texts: 378 plain, 9 by `<div>`, 71 by `<div>` or `<lg>`, 209 without the field. The counting runs on the rendered text in `assets/js/lib/verse-jump.js`; the jump reuses the highlight pulse of the deep links
- **Back to the start of the text (#138):** a round jump button at the bottom right, as soon as the panel header has scrolled out of the viewport; it jumps back to title and metadata, not to the top of the page
- **Verse numbering per counting range (#138):** the visible margin numbering restarts at 1 in every `<div>` that begins its own **continuous** count at `n="1"`. Two conditions make the criterion: the first numeric `<l>` carries `n="1"`, and the 1 occurs exactly once inside the `<div>`. Lines of an embedded parallel witness (`div[@type="parallel"]` inside another `<div>`) do not count towards this: every witness is measured on its own lines only (#250, see below). Of 8,530 `<div>`s in the corpus 3,429 meet the first condition, of which **2,238 in 160 texts** qualify (1,364 `chapter`, 252 `song`, 156 without `@type`, 392 `section`, 21 `parallel`, 53 `number`). This makes **2,073 additional margin numbers in 71 texts** visible. The largest case is PZ (Parzival) with +826, followed by WH (+466, which entered this statistic only with the Willehalm rebuild in #358), FR3 (+136), CHH (+53), TKR (+40) and HUG (+39, Julia's original case). Measured 2026-12-17: the four CoReMA books (#139) raise only the total, because they are prose and have no `<l>`. The basis is `python scripts/audit/count-verse-numbering-resets.py`, which rebuilds the render order and compares „with reset" against „without reset"; since #302 it carries the witness separation, so every number in this paragraph is reproducible.

  **Witness separation (#250, as of 2026-07-31):** since the Frauenlob rebuild (#236) FR3 carries a `div[@type="parallel"]` inside the `div[@type="section"]` of the base witness. Both witnesses start at `n="1"`, so the subtree of the `section` contained two ones, the `section` failed the second condition, and the visible 1 wandered from the base witness to the parallel one. **19 of the 127** FR3 `section`s were affected. Since the witness separation the base witness gets its 1 back and the parallel witness keeps its own. Measuring across all 667 texts shows the effect in FR3 only: 19 `section`s qualify in addition, not a single one loses its qualification, and the 21 qualifying `parallel` divs stay unchanged. DES2 and PKP also have nested `parallel` divs and do not change.

  The second condition is the actual protection: texts with **stanza-local** counting inside a `<div>` deliberately get no anchor. It discards 1,191 `<div>`s in 103 texts corpus-wide and thereby prevents 1,007 unmotivated margin ones. NLA (Nibelungenlied ms. A) is the textbook case: 38 untyped `<div>`s in which every stanza starts at 1 again and which render no heading at all for lack of `@type`/`@n`; without the condition the text would get exactly 38 additional margin ones, that is the #127 regression through `<div>` instead of through `<lg>`. NBB is structurally untouched by the change, because the text contains no `<div>` elements
- **URL parameters:** `?textId=ABG&lemmaIds=879,7532&position=310`
- **URL state of the corpus search (#434):** what the search page itself writes into the address is the search term and the open text, nothing else: `?search=minne` after a search, `?search=minne&textId=ABG` once a text is open, with `&position=310` when it was opened from a KWIC hit. A search replaces the current history entry; opening a text adds one, so the browser's back button closes the reading panel and leaves the hit list as it was, and forward reopens the text. Reload, bookmark and a copied address restore search and text (search first, then the text, highlighted from the hits). Text selection, filters, page and sort order are not in the address. An incoming deep link (`?textId=ABG&lemmaIds=879,7532&position=310`) keeps its address as handed over, including `lemmaIds`, `verse` and `verseId`, until the next search rewrites it. A text opened from a sigle link inside the reading panel is not a history step yet
- **Excerpt context (#134):** texts with `biblScope unit="verse"` in the header (excerpts of a larger work, e.g. AK from the Steirische Reimchronik) show a visible banner above the text plus an „Ausschnitt" metadata section (excerpt, whole work, verse range, context); see TEI-MODEL.md §2.1
- **Replaced texts (#139):** a text that a better witness has replaced (today `GSP`, replaced by `COR_M11`) opens only through old links and carries a banner above the text naming and linking its successor; it is in neither the search nor the text list
- **Editorial interventions (#250):** an expandable metadata section with the statements from the `<editorialDecl>` of the text, in document order. It carries the note that where the MHDBDB intervened in the text, the printed edition is authoritative for quotation. The clearest case is FR3: there the two appendices of the edition are swapped (appendix I counted as XV) and an error in the editors' verse numbering is corrected. Not shown is the repository boilerplate about resolving local file references, which 666 headers carry word for word in German and English; after that filter every text keeps at least one paragraph (1 to 43, as of 2026-10-08), except the 21 Weingrüße witnesses (#147), which therefore show no such section (2026-12-21). A text without any paragraph shows no section; CEFB, GWTK and KVO were such texts until #493 added the statement on semantic disambiguation to their headers, the four CoReMA books (#139) until 2026-12-21 for the same reason. Numbers reproducible via `python scripts/audit/count-editorial-notes-and-div-heads.py`
- **Thirty-verse sections and books (#358):** a `<div type="chapter" subtype="dreissiger">` (PZ, WH) is labelled „Strophe N" instead of „Kapitel N" (KZW, 2026-09-11, after Alan's check against Leitzmann); `type` stays `chapter`, so the numbering restart and the `verseId` deep links are untouched, and `div type="chapter"` without that subtype keeps „Kapitel N". `<milestone unit="book" n="II"/>` renders as a heading „Buch II" at its position (Books II, III and IV of the Parzival begin inside a thirty-verse section, which is why they are milestones and not enclosing divs). A book that begins at the start of a section is shown above that section's „Strophe N" label, not below it
- **Section label above an own heading (#250):** if a typed `<div>` carries a `<head>` of its own, the synthetic label („Lied 5", „Rezept 1") becomes the superordinate line of that heading instead of a second heading of equal rank next to it. This affects 1,948 of the 6,397 typed `<div>`s in 57 texts (403 `song`, 320 `chapter`, 916 `recipe`, 80 `number`, 229 `section`), led by COR_BS1 (289), COR_W1 (274), NEI and NEIC (124 each), COR_M11 (100), WZB (97) and KBL4/SUB1 (66 each). Counted on 2026-12-17, the Weingrüße (#147), the MR1/MR2 sections (#358) and the four CoReMA books (#139: 969 `<div>`s, 672 of them with a `<head>`) included; on 2026-09-08 it was 1,097 of 5,143 in 35 texts, and the 21 witnesses added 236 `section` to the denominator and 171 of them with a `<head>`, in 16 texts, to the numerator. Before #358 gave the Willehalm its 467 typed `<div>`s the denominator stood at 4,676; the numerator was untouched by that, because WH carries no `<head>` at all. The label stays visible because the `<head>` carries the number from `@n` in only 7 of these cases (a chance hit in BRE_MSCRM50, `n="7"` and a marginal note „7tr" in the `<head>`, and six number divs of MR1 whose `<head>` begins with the number), not otherwise (AC1: `n="1"` and „das i capitel", ABS: `n="1"` and „basteten ."), and 1783 of the divs have an `@n`. Suppressing it would remove the only visible count of the section. The exception is MR1, where in 14 of the 15 number divs the first word is the number itself (six times in the `<head>`, eight times in the first `<p>`), so the reading view shows it twice since #358, as label and in the text. Whether the label goes there is open in #358

**TEI elements rendered:**
- Text structure: `<head>`, `<p>`, `<div>`, `<lg>` (stanzas), `<l>` (verse lines)
- Layout markers: `<pb>` (page breaks), `<lb>` (line breaks), `<cb>` (column breaks)
- Verse elements: `<caesura>` (metrical pauses)
- Editorial markup: `<hi>` (highlighting with @rend), `<supplied>` (editor insertions)
- Special elements: `<num>` (numbers), `<pc>` (punctuation with `@join`), `<gap>` (transmission gaps as „[…]"), `<milestone>` (verse markers, book headings, #358), `<note type="date|year">` (badges)
- Not rendered: `<note type="transcription">` and `<note type="editorial">`, the transcription notes of the Weingrüße (KZW, 2026-11-27, #147/#760), and likewise `<note type="editorial-de">` and `<note type="editorial-en">`, the editorial notes of the CoReMA books (#139); 99 in 18 files on 2026-12-17. They stay in the TEI but not in the reading text

**Visual design:**
- Side-by-side 3-column grid (search + results + reading)
- Readable serif font with comfortable line height
- Expandable/collapsible metadata sections
- Fixed navigation controls (responsive positioning)
- Distinct visual treatment for verse vs prose (indentation, line breaks)

### Dictionary, the A–Z register (#117)

A conventional dictionary entry page (`woerterbuch.html`) for all 43,713 lemma pages.

**How it works:**
- An A–Z index bar (plus `#` for numeric lemmata) with the entry count per letter as a tooltip
- Bucketing over the `normalized` field of the authority index (NFD fallback for initial `ë`/`ú`)
- Pagination at 200 entries within the letter, sorted alphabetically (`Intl.Collator('de')`)
- Every entry (lemma plus POS badge) links to the persistent lemma page `lemma/?id=N`
- Deep links through URL state: `woerterbuch.html?buchstabe=s&seite=3`
- Reachable from the header menu item „Wörterbuch" on every page
- Pure word components (#228): an entry without any corpus attestation that another entry names in its etymology (`seg type="component"`) carries the short tag „nur als Wortbestandteil" (full sentence as tooltip). The status is derived, never stored: `noCorpus: true` on the lemma in the authority index (set by the build only for lemmata without a corpus attestation, since 1.9.18) plus the `etymology[].lemmaRef` of all other lemmata, one shared rule in `assets/js/lib/component-only.js`. The tag describes the state of coverage and does not confirm that the recorded decomposition is correct (KZW, 2026-10-01)

**Naming decision:** „Wörterbuch" instead of „Lemmata" (the playground's technical term) or „Wortindex" (old MHDBDB; mentioned in the page subtitle as a bridge), reasoned in issue #117.

### TEI File Caching

Cache large TEI files in browser storage for faster subsequent loads.

**How it works:**
- Every opened TEI file is cached in IndexedDB after first download (no size threshold)
- The first load per session revalidates against the server via conditional GET (ETag / Last-Modified, #151): unchanged files are served from cache after a 304 roundtrip, updated files re-download immediately; repeat loads in the same session skip the network entirely
- Subsequent loads skip the multi-MB transfer (~100-200ms vs 3-5 seconds); network failures, server errors and timeouts fall back to the cached copy

## Playground Features

The playground provides advanced research tools for medievalists and digital humanities researchers.

### Authority File Exploration

Browse and search the controlled vocabularies with consistent interface patterns.

**IDs as input (#545):** every search field below also takes the entry's id, in the forms `concept_12040000`, `12040000`, `#concept_12040000` or `concepts.xml#concept_12040000`, so the suggestions of the Begriffshilfe (which names concepts by id) can be looked up directly. The id hit is added on top of the text hits rather than replacing them, and an id with another register's prefix finds nothing. Shared helper: `assets/js/lib/authority-id-input.js`. The concept distribution takes the same forms.

**Person Explorer:**
- Search by author name
- Display: Name, GND/Wikidata links, work count, and where they exist the counts of works as *Bearbeiter* and of earlier attributions (#452)
- Action: View all works by author, a disputed attribution marked „(umstritten)"; adaptations and earlier attributions are listed apart, never among the works the person wrote

**Work Explorer:**
- Search by title, sigle, or author (every author that counts finds the work, #452)
- Display: Title, sigle, authors with attribution status, adapter, earlier attributions, genres, GND/Wikidata (work-specific), bibliographic references

**Lemma Explorer:** two named modes, switchable in the header, routed as `#lemmata` and `#lemmata&mode=component`

*Lemma suchen* (default):
- Search by lemma (normalized MHG)
- Display: Lemma, POS, sense count, etymology, full sense definitions with concepts
- Lemma titles link to persistent lemma pages (`/lemma/{id}`)
- Action „Belege suchen" (#58): hands that lemma to the multi-lemma search in document mode, with its id pinned via the `ids` route parameter, so a homograph group cannot swap the lemma on the way. Both render paths carry the button, which is why they share one `lemmaItemButtons()`

*Wortbestandteil suchen* (#239, word-component search for compounds):
- Searches the lemma list, not the corpus: the result is a vocabulary survey, not a concordance
- Results grouped by where the component sits: word-final (the head of a determinative compound, expanded), word-initial (expanded), word-medial (collapsed by default, most false hits live there)
- Matching runs on the normalized form, display keeps the original. The input additionally resolves through the variants list, which is what lets „wein" reach `wîn` and thus `ôsterwîn`; without that bridge nothing would match, because `normalizeMHG("wein")` is `wein` and `normalizeMHG("ôsterwîn")` is `osterwin`. The header names both forms
- Minimum input length 3, enforced on the bridged form as well
- Selected lemmata (including the base word itself) can be handed to the multi-lemma search as a set; the selected forms stay listed next to the counter even while the filter is off (#251, #619)
- Two layers. The default is a character scan, which is why „win" also hits `winter`, `gewinnen`, and why the `-swîn` (pig) compounds sit next to the `-wîn` (wine) ones. On top of it, hits whose `lemma.etymology[]` names one of the target lemmata as a morphological component are badged „belegte Wortbildung", and a checkbox narrows the list to those. That data is curated in `lexicon.xml` (`<etym type="morphological">`, ~62 % of the lemmata) and already ships in the authority index, so the filter needs no new build step. It separates exactly the cases the character scan cannot: `wiltswîn` lists `swîn`, not `wîn`, and `winter` lists nothing. The remaining ~38 % without recorded word formation are reachable only through the character scan, which is why that stays the default
- Group order also drives the 200-per-group cap: badged hits first, then sense count, then alphabetical. A purely alphabetical cut would show an arbitrary prefix for frequent components like `lich`
- Stage 1 to 3 of the regular resolution are untouched (ADR-016)

**Concept Explorer:**
- Search by concept term (German or English)
- Display: Term, hierarchy (broader/narrower), associated lemmata
- Action: Navigate hierarchy, view all lemmata for concept
- Below the search field and in the zero-hit message, a link to the help page „Passende Begriffe finden" (Begriffshilfe, #498; see below)

**Genre Explorer:**
- Resting state is the typology as an expandable tree, from its two roots
  (*Epik, Lyrik und Dramatik*, *Wissensliteratur und Gebrauchsliteratur*),
  9 levels deep. Each node names the works of its whole branch and, where fewer, how many are assigned to it directly (#433); branches leading to no work at all are dimmed and labelled, because
  480 of the 615 categories are in that position (#361; 2026-11-30, counted over
  `genres[].parents` and `works[].genres` of the authority index)
- The 171 categories with more than one parent are shown at every one of those
  positions, and each position opens and closes on its own. A *Predigtmärlein*
  is a *Märe* and a *Predigt*, and the tree says both
- The #119 filter applies to the tree as well, and there it drops the empty
  branches rather than dimming them: 1,167 tree positions become 248, behind
  them the 135 categories that lead anywhere (2026-11-30, same count). Dropping cannot tear the tree
  apart, because a parent's work set is the superset of every child branch;
  both roots survive. Since #433 the checkbox means the same in both views: the category has works somewhere in its branch. Until then the result list counted only works assigned directly, which #433 revised after KZW's decision of 2026-09-15 that subgenres always come along; „Werke anzeigen" now lists the whole branch
- Detail panel per category: every root-to-category path (up to 9), plus the works of its whole branch, with the number assigned directly
- Search by genre term steps in front of the tree; a hit names its path
  (`Epik, Lyrik und Dramatik › Kurzdichtung › Märe`) instead of the unordered
  " UND " chain of all ancestors that stood there until #361
- Action: view all works in a genre, or all authors

**Name Explorer:**
- Search by proper name
- Display: Name, related concepts
- Action: View concept relationships

### TEI Text Analysis

Corpus-wide text analysis using pre-built indexes. The analysis tools have playground entries of their own (multi-lemma offers document, proximity and verse mode in one entry), all of them in place in the results panel as form plus body (except multi-lemma, which is a modal). The curated external datasets described at the end of this section, character naming (#59), arthurian horses (#193) and the ONAMA narrative explorer (#609), are listed separately: with #194 they moved into a group of their own, "Experimentelle Forschungsdaten".

**Which tools the corpus selection governs (#204).** The text selection in the Corpus Browser (Step 1) is the analysis basis for these tools: multi-lemma search plus co-occurrence ranking, verse-position search, concept distribution, lemma distribution, word frequency, text statistics, verse-ending profile. Some tools stand apart, each for a stated reason, and each says so in its own header:

- **Hapax legomena** stays corpus-wide. Whether a lemma occurs exactly once can only be established against the whole corpus, so a selection would change the definition rather than the scope. "Beitrag pro Text" shows which text contributes which rarities.
- **Text comparison** picks its two texts itself; the Step 1 selection does not narrow its dropdowns.
- **Rhyme dictionary** has its own text filter field and stays corpus-wide through the thunk. Filtering twice, once visibly and once not, is the very confusion #204 is about. Instead, when Step 1 holds exactly one text, its sigle is written into that visible field, where it can be read and deleted. An exact sigle there beats title and author substrings, so `CR` means Moriz von Craûn and not additionally Diu Crone.

**Selection changes while a tool is open (#442).** The selection-dependent tools show a warning above their panel when the selected text IDs change. The existing result stays visible until the user chooses "Neu berechnen"; changing checkboxes does not launch an analysis. Recalculation preserves the tool's search parameters. Restoring the original selection removes the warning, as does navigating to another tool. A selection change during an asynchronous calculation also leaves the warning visible. A tool holding no result shows no warning: the panel tools with a search field (lemma distribution, verse position, concept distribution, cooccurrence ranking) display an empty form until a search has run, and a warning over an empty form would claim a result that was never computed; the same holds after a search that found no lemma or concept. The null finding counts as a result and is stamped, because "no occurrences in the selected texts" is a statement about that selection. So is "Kein Text ausgewählt": checking a text again brings back the warning and "Neu berechnen".

Until 2026-09 only the multi-lemma search read the selection at all; the other tools always received all texts while the counter next to them read "1 / 667 Texte aktiv". The split now runs through two thunks in `playground-main.js` (`selectedTextsThunk` and `corpusTextsThunk`), and an empty selection is reported as such instead of as a loading state (`ui/tei/corpus-scope.js`).

**Multi-Lemma Document Search:**
- Input multiple lemmata (space-separated or one per line)
- Find texts containing ALL lemmata (anywhere in document)
- Automatic variant resolution
- A lemma number (`879`, `lemma_879`) is taken as that id in all three modes; its chip shows the lemma it resolves to (`lemma_879 = brôt`) or „unbekannte Lemma-Nummer" (#467)
- Results: one card per matching text with the attestation count, per lemma when several are searched
- A card expands into its attestations (#58): verse or line, a few words of context, the searched word highlighted, grouped per lemma in its colour, at most 50 per lemma with a note giving the total; each row opens the reading view at that position. „Gesamten Text öffnen“ on every card opens the whole text with all searched lemmata highlighted. The TEI is loaded only when the card is expanded. Since 2026-10-18 only the card's header and the hint below it toggle it and show the hand for toggling (#630, #633); a click into the attestations leaves the card open, and each attestation row is a link of its own. The header is a button reachable with Tab; Enter or Space toggles it in every search mode (#633), and a long list of attestations scrolls inside the card (#619)

**Multi-Lemma Proximity Search:**
- Input multiple lemmata
- Set max distance (1-50 words, default 10)
- Find co-occurrences within distance
- Automatic variant resolution
- Results: Context snippets with color-coded highlighting
- Click result → open main site reading view with URL parameters

**Multi-lemma search „Im selben Vers" (#106 point 8):**
- Co-occurrence restricted to a shared `<l>` (syntactically tighter than the word window of the proximity search)
- Data basis: `lineStarts[]`/`lineEnds[]` from corpus index v4.1.0+, no new build step
- Verse texts only (621 of 691); prose is skipped automatically
- Hits name the verse number; expand and reader deep link as in the proximity search
- URL routing: `#multi-lemma&lemmata=…&mode=verse`

**Lemma search by verse position (#47.3):**
- A single lemma plus a position choice (verse start or verse end, verse end by default)
- Finds lemmata sitting exactly at the first or last `<w>` of an `<l>`
- Use case: rhyme analysis, stylistics of verse endings („how often does Wolfram rhyme on `minne`?")
- Hit list with the share per text („54 % of all `minne` occurrences in Tristan sit at the verse end"). Numerator and denominator both come from `text.lemmata`, so the ratio holds up even for tokens with multiple lemma references, unlike the rhyme pressure of the verse-ending profile: [CONTRACTS §H.5](CONTRACTS.md#h5-normalized-figures-in-the-remaining-tools)
- Verse texts only (621 of 691, about 90 % of the corpus); prose is skipped automatically
- Clicking a hit opens the reading view with highlighting

**Word frequency analysis (#88):**
- Top-N lemmata over the selected texts or per text (selection-aware since #204; a scope pointing at a text that has since left the selection falls back to the full selection)
- POS-based stopword filter (DET, ART, POS, PRO, PRP, CCNJ, SCNJ, CNJ, NEG, IPA, VEX, VEM): removes frequent function words, brings content-bearing lemmata forward
- Absolute or relative frequency
- Sorting by frequency or alphabetically

**True hapax legomena (#196):**
- Lemmata (not word forms) with a corpus-wide total frequency ≤ n (hapax/dis/tris, 1 by default), to be distinguished from the per-text hapax rate of the text statistics (#89). Counting rule and filter order are normative in [CONTRACTS §H.2](CONTRACTS.md#h2-hapax-legomena-196)
- Data path: one aggregation pass over `text.lemmata` of all texts (the word frequency analysis pattern); per lemma the first ≤3 occurrences (`textId` plus word position) are carried along, the verse number via binary search over `lineStarts[]`
- **Facet precedence (the same for all three default filters):** a part of speech chosen explicitly in the POS facet overrides the filter of the same name (NAM, NUM, any POS from `FUNCTION_WORD_POS`); the affected checkbox then renders `disabled` and dimmed. Without this rule the facet returns an empty list without comment
- Filters: hide proper names (NAM, on by default, 28 % of the hapaxes), hide numerals (on by default, applies only to pure NUM, not to multiple parts of speech such as `zwispeltic` ADJ/NUM. The trigger was the three numeral lemmata 42/46/49, which stood alphabetically at ranks 1 to 3, see #228), hide function words (the shared `FUNCTION_WORD_POS` set from word-frequency.js), POS facet, initial-letter facet (on `lemma.normalized`)
- Per entry: lemma link to the lemma page, PoS badges, occurrence(s) as a reader deep link (`korpus.html?textId=&lemmaIds=&position=`), a details expander with concept chips and a lazy lookup against the Wörterbuchnetz (five dictionaries via the shared client `assets/js/lib/woerterbuchnetz.js`, #258, CONTRACTS §D.2), which answers „a true MHG hapax, or only a corpus hapax?". The negative finding names the dictionaries it queried, because the reading „true hapax" hangs on exactly that list
- Lemma ids without an authority entry are shown with a badge (curation finds, 99 of them as of 2026-07)
- Tab „Beitrag pro Text": rarities per text, absolute and per 1,000 tokens, sortable
- CSV export of the filtered list (UTF-8 BOM, semicolon); pagination at 100 entries
- A deliberate limit: no freely chosen subcorpus (hapax relative to a text selection), a follow-up candidate noted in #196, which is closed (2026-07-29); no open ticket carries it

**Text statistics (#89, selection UI #136):**
- Per text: token count, lemma diversity (unique / total), hapax rate, average lemma frequency
- Corpus overview as a sortable table
- Stylistic indicator: high lemma diversity in short texts means lexically rich. **Careful when comparing across texts:** the figure is a type-token ratio and falls with text length for purely mathematical reasons, so the column sometimes sorts by length rather than by richness of vocabulary. Counting rule and bases are normative in [CONTRACTS §H.5](CONTRACTS.md#h5-normalized-figures-in-the-remaining-tools)
- Building a subset: a checkbox per row plus a master checkbox, „Nur Auswahl anzeigen", a selection counter; the selection survives sorting

**Lemma distribution (#90):**
- A single lemma gives a bar chart across the selected texts (selection-aware since #204)
- Top-N bars in the chart, the rest as an expandable table
- Absolute or relative frequency (per 1000 tokens; the base of the rate is in [CONTRACTS §H.5](CONTRACTS.md#h5-normalized-figures-in-the-remaining-tools))
- Clicking a bar or a sigle opens the reading view with highlighting

**Concept distribution (#47 R2, with autocomplete #113):**
- A single concept (German, English, or a `concept_xxxxx` id) gives a bar chart across the selected texts (selection-aware since #204)
- Aggregates every lemma whose `senses[*].conceptIds` contains the concept
- Data path: concept → senses → lemmata → texts (summing occurrences per text); the base of the mode „Relativ (pro 1000)" is in [CONTRACTS §H.5](CONTRACTS.md#h5-normalized-figures-in-the-remaining-tools)
- Alternative concept candidates are shown (e.g. „love" offers Intimität and Liebe/Zuneigung)
- An expandable „zugeordnete Lemmata" section for validating the concept selection
- Clicking a hit opens the reading view
- A **live autocomplete dropdown** in the concept input (max. 8 suggestions, arrow navigation, Enter selects and searches, Escape closes), the same pattern as DWDS or Google search
- Below the intro and in the „Kein Begriff gefunden" box, a link to the Begriffshilfe (#498)

**Text comparison (#108):**
- Choose two texts through dropdown menus (all 691 sigles with title and author)
- Three lemma sets are computed: only in A, in both, only in B
- Per lemma: frequency in A, frequency in B, absolute difference |A−B|
- Sorting by frequency, difference or alphabetically, plus a substring filter on the lemma name
- An A↔B swap button for the mirrored perspective
- Data path: pure set operations on `Object.keys(text.lemmata)`, no new index fields
- Use cases: „which lemmata does PZ share with JT?", „evidence for borrowed verses (shared rare lemmata between otherwise unconnected texts)", „lemma profiles per work"
- Clicking a frequency number opens the reading view of that text with highlighting

**Co-occurrence ranking (#107):**
- DWDS-style „which lemmata occur most often near X?"
- An input lemma plus a context window (±3 to 25 words, ±10 by default) gives a ranked table of the top-N partner lemmata
- The POS filter is essential: the default „Inhaltswörter" (NOM/VRB/ADJ/ADV) keeps stopwords (der/und/ich/daz/er) from dominating the list; „nur Nomen", „nur Verben", „nur Adjektive" and „alle" are available too
- Data path: a window scan over `text.words[pos±w]` for every position in `text.lemmata[X]`
- Async chunking (a MessageChannel yield every 30 ms) keeps the UI responsive even for frequent lemmata; switching the POS filter needs no recompute (rawCounts are cached)
- Use cases: „what typically stands near `êre`?" (tuon, sprechen, got, herre), „which adjectives accompany `wîp`?"
- Clicking a partner opens the multi-lemma search prefilled with both lemmata and the current distance; clicking a lemma opens the lemma page

**Rhyme dictionary (#106, minimal variant):**
- „Which lemmata rhyme on X?": an input lemma plus an optional text/author filter (exact sigle or a substring of title/author) gives a ranked table of rhyme partner lemmata
- Data path: a scan over `text.lineEnds[]` (corpus index v4.1.x); the candidates are the lemmata of the immediately neighboring verse endings (±1 verse, assuming couplet rhyme)
- Rhyme heuristic: a three-letter suffix match on the MHG-normalized lemma forms (two letters only if both forms are ≤4 characters, which finds `wîp : lîp` and `tac : slac` without letting short words like `en`/`dô` flood long target lemmata); an identical rhyme (a lemma on itself) is counted once only. The full counting rule including the asymmetry between target and partner side: [CONTRACTS §H.3](CONTRACTS.md#h3-rhyme-dictionary-106)
- Per partner: the number of rhyme pairs, texts as sigle chips with their pair count, and „→ Belege" expands the counted verse pairs inside the table: both verses as full `<l>` content (lazily fetched TEI; the highlight mapping runs over the CONTRACTS §B position counting, so that `lineEnds[]` positions point at the right words), marked rhyme words, the verse number from `<l n>`, a reader deep link (`position=`); paginated at 10, with a cap of 1000 stored verse pairs per partner. (Previously only a link into the proximity mode of the multi-lemma search at distance 15, which also showed co-occurrences away from the verse endings, so not rhymes; KZW report 2026-07-09)
- Async chunking plus an abort token (the #107 pattern), prose (empty `lineEnds`) is skipped
- Deliberate limits of the minimal variant (issue #106): lemma-based instead of token-based (the rhyming inflected form may differ), structural instead of phonetic, and alternating rhymes (ABAB) escape the ±1 scan; an original-token variant would need an index extension (`lineEndWords[]`), phonetic classification is follow-up work in #109

**Verse-ending profile (#106 point 2):**
- The top-N most frequent lemmata at the verse end, with a selectable scope: all selected texts, an author (optgroup) or a single text. Selection-aware since #204, and a scope whose text or author has left the selection falls back to the full selection
- Data path: `text.words[lineEnds[i]]` per verse (corpus index v4.1.x), no new build step
- Columns: verse-ending occurrences (absolute), the share of all verse endings in the scope, and **rhyme pressure**, the share of a lemma's occurrences that sit at the verse end against all of them (#106 point 3: a high value means rhyme-driven, a low one semantically motivated). Numerator and denominator are both scope-local and come from different index fields, which would skew the figure as soon as there are tokens with multiple lemma references (there are none today): [CONTRACTS §H.4](CONTRACTS.md#h4-verse-ending-profile-and-reim-druck-106-points-2-and-3)
- Function word filter (the same POS set as word frequency and hapax), lemma links to the lemma pages
- Verse texts only (empty `lineEnds` are skipped); the use case from the issue: comparing the rhyme style of Wolfram, Hartmann and Gottfried

**Extended character naming (#59, beta):**
- Curated naming practices beyond the proper name, for four works (ENE, IW, ROL, TRO), from Linda Beutel-Thurow's doctoral project Naming-analysis
- Choose a work, then a character (sorted by number of attestations), then lemmata in four categories: proper names, cover names, antonomasias („der rîter" for Iwein), epithets („der küene"). The **cover name** names the character the way a name does without being her name; it comes from the curated overrides only and shows up as a tab and a summary tile in the works where it occurs, currently for Alexander as the name Paris goes under in the Trojanerkrieg (Linda Beutel-Thurow, #59 comment of 2026-08-10: „not as 'proper name' but as 'cover name'")
- Per lemma: frequency plus expandable attestations with verse number, naming phrase and speaker (narrator / character speech with the naming character / self-naming)
- **Three perspectives on the same records** (Linda Beutel-Thurow, #59 comment of 2026-07-29 for the first two, #420 for the third). Every record carries three things: who is named, who does the naming, and with which lemma. Each of the three is an entry point:
  - *named character*: pick a character, then narrow by naming instance („how is Iwein named, and which of that is Lunete speaking?"). The sub-filter offers the narrator, self-naming, all character speech, and each namer individually, each with its count
  - *naming instance*: pick a namer, and the lemmata come grouped by the character named („which namings for whom does Iwein use in the Iwein?" is Linda's own example). The narrator is one of the selectable namers, and a character's self-namings count towards that character as namer. Called *instance* rather than *character* on both sides since 2026-08-10, because the narrator is in the list and is not a character (Linda's wording)
  - *lemma*: pick a lemma, and the table lists the characters it names, with the attribution split out per character (narrator / character speech / self-naming) and two more columns saying in how many of those namings the lemma stood as a naming variant and as an epithet. This is the counter-direction to the first perspective and unreachable through it without walking every character of the work: in the Rolandslied `helt` falls 78 times on 22 characters, 61 of them from the narrator, while `hêrre` falls 222 times on 23 characters, 167 of them in character speech. Same material, opposite picture (Linda's own examples in #420)
- **Counting rule of the lemma perspective, and it is Linda's:** one row of the source is **one** naming. It counts once for the character named even when the lemma stands in several columns of that row. The two group columns count how many of those namings had the lemma in that group, so their sum can exceed the number of namings; in the Trojanerkrieg `got` names Jupiter 17 times, 17 as a naming variant and 1 of those additionally as an epithet. That overlap is rare: in the whole index exactly **three** records carry the same lemma in both groups (IW `der`, ROL `der`, TRO `got`; ENE none). Not to be confused with the 23 to 90 lemmata per work that stand in both groups across *different* records, where the two columns simply add up to the namings. The share column refers to the namings currently displayed, not to all of the lemma in the work; the reference is in the column header. That is the one deviation from Linda's spec, and it only concerns the speaker sub-filter, which her spec does not have: for the category tabs her `total_mentions` is the scope's total as well. The column does **not** reliably add up to 100, because the rounding happens per row: `helt` in the Rolandslied sums to 98 and `hêrre` to 95, and Linda's own reference file does the same for `helt`. Of 433 lemmata with at least two characters, 244 hit exactly 100; the range is 91 to 121 (measured 2026-09-23 with the module's `Math.round`; the earlier 247 and 89 to 109 came from Python's `round()`, which rounds halves to even)
- **Parity with Linda's reference implementation is measured, not assumed.** Her published dataset `figures_by_lemma_helt_naming_variants.json` (Naming-analysis v0.3.0-beta) gives Ruolant 34 mentions, 31 by the narrator, 3 in character speech, 0 self-namings, 34 as naming variant, 0 as epithet, 44 percent share. Our view computes the same seven values from the index pinned at v0.3.0-beta (and did so already at v0.2.2-beta), and the spec pins them (`naming-explorer.spec.js`). Her scopes `naming_variants` and `epithets` are our category groups: naming variant is proper name plus cover name plus antonomasia (her columns „Bezeichnung 1-4"), epithet is „Epitheta 1-5". Our categories are the finer cut, so the four category tabs can do her three scopes and more
- The source notation stays visible, and since 2026-08-11 it is a typology of eight instance types with six markers rather than the two interchangeable signs it used to be: square brackets for a collective (`[haiden]`), angle brackets for a role figure or a member of a collective (`<hirte>`), braces for an instance that is not a person (`{Inschrift}`), ` & ` for a group (`Pallas & Juno`), a degree sign for a disembodied instance (`°diu stimme`), and a leading `#` for a person merely quoted (`#David`). No marker means an individual figure or the narrator. Role figure and collective member share their marker and are not distinguishable by pattern, which the module states instead of assigning one of them. The normative source is `data/instance_types.json` in Linda's repository, and the build fails if a type or marker appears there that the module does not carry. No distribution figures here: the weekly auto-update moves the source state without reading this file, and the module derives the legend from the loaded index at runtime, naming only the classes the selected work actually carries. The grouping key that used to cut the notation off is gone; cutting would be wrong, since `#David` and an acting David would become the same namer
- The lemma filter is MHG-normalized („tore" finds `tôre`) and diacritic-folded („neve" finds `nëve`, „kunic" finds `künic`, #525)
- Reader deep links for ROL and TRO: verse numbers link into the reading view via `korpus.html?textId=<SIG>&verse=<n>` (jumping to the verse line with a highlight pulse). The verse counting of these two works coincides with the MHDBDB TEI counting (Linda Beutel-Thurow, #59 comment of 2026-06-11; TRO spot check verified 4 of 4). ENE and IW follow different edition counts and deliberately stay without links
- Attribution visible in the module, rendered from `source` in the index rather than written out a second time, so a version bump moves it: as of 2026-09-23 Beutel-Thurow, L. (2026). Naming-analysis (v0.3.0-beta), DOI 10.5281/zenodo.21914259, CC BY-NC-SA 4.0 (the DOI as Linda's `CITATION.cff` gives it for this release). A build guard (`pruefe_zitation`) compares version and DOI against the `CITATION.cff` of the source state and fails on a mismatch, since the weekly rebuild would otherwise ship new data under an old citation
- Data basis: `data/naming-index.json.gz` (~110 KB), built via `scripts/ingest/naming/01-fetch-and-build-index.py`, lazily loaded without an IndexedDB cache. One work-specific alias addition sits on our side in `scripts/ingest/naming/alias-overrides.json`: „Alexander" is the name Paris goes under in the Trojanerkrieg, so the naming names him rather than describing him, and it counts as a cover name there. Linda's `lemma_normalization.json` normalizes across all works and would carry the alias into places where it is wrong (approved by Linda, #59 comments of 2026-07-28 for the alias and 2026-08-10 for the category; affects exactly one record, TRO V. 20665)

**Arthurian horses (#193, beta):**
- Curated encoding of the horses in five works (WH, PZ, ER, IW, TR) from Luise Borek's exemplary study: 13 horses (10 named, 3 unnamed), 346 attestations
- Choose a horse; the table gives every attestation with Borek's wording and what she marked there: the event (intro, combat, care, loss, transfer, communication, recognition, gift), traits (colour, marking, quality), gear, the horse's condition (`state`, since 2026-10-02: wounded, dead, cut in half), and owner or rider. The event buttons filter the attestations
- The summary names the works, the traits and gear attested, the characters involved, and the horse's spelling variants (Gringuljete alone has six)
- **Both citations are shown, and Borek's is the visible one.** Her verse reference is the citable one and stays verbatim; our resolved verse only drives the link. For eight of the 346 attestations the two diverge (the view counts them from the index), because our Parzival follows Leitzmann (ATB 12) while Borek names no edition at all. Those attestations carry an asterisk with the reason; the link still lands on the right verse, since every citation was matched on wording
- Reader deep links via `korpus.html?textId=<SIG>&verseId=<wordId>`, the word-id route added for this feature (#193). `?verse=<l n>` would not do: in PZ the `@n` counts only inside the thirty-line section, in WH the section number did not exist in the TEI at all when this was built (it became `<div type="chapter">` in #358, and the `@n` there now counts inside the section just as in PZ), and the Ambraser insert in ER sits as one `<l n="4629">` covering the cores 462900 to 462957, that is 57 verses in a single element. The reading view therefore renders every `<l>` with `data-core`, the numeric part of its first word id, plus `data-core-max` wherever an `<l>` spans more than one verse; the jump falls back to that range, so the ten Ambraser attestations land on the passage even though their line does not exist as its own element
- Attribution visible in the module, year and handle rendered from `source` in the index: as of 2026-10-02 Borek, L. (2026). Exemplarische Auszeichnung arthurischer Pferde, hdl:tudatalib/3695.2, CC0 1.0
- The route `playground/#horses` is a stable, citable address (CONTRACTS.md §D.6), promised so that Borek can name it in her TUdatalib record
- Data basis: `data/horses-index.json.gz` (11 KB), built via `scripts/ingest/horses/03-build-index.py`, lazily loaded without an IndexedDB cache

**ONAMA narrative explorer, Argonaut saga (#609, beta):**
- A curated, selective excerpt of the ONAMA annotations (Ontology of Narratives of the Middle Ages, Salzburg 2019 to 2021): the story of Jason and the Golden Fleece in Konrad's *Trojanischer Krieg* (TRO), Herbort's *Liet von Troye* (TRY) and pictures from REALonline. Selection criterion and counts in the package itself (`meta.auswahl`, `meta.statistik`); as of 2026-10-18 it holds 179 realisations
- Entry via thing, action (verb), participating entity or concept; a hit is a concept with its realisations. Concept (abstract), realisation (concrete in a text or picture), role, general function (on the entity) and temporary function (on the role node) are kept apart in the interface
- Every text passage shows the anchors exactly as ONAMA stores them, a check status against the TEI, the word span in MHDBDB positions and, for checked anchors, a link into the reading view (`?verseId=`, opens the start of the passage). A span is marked "umgerechnet" where an endpoint is not a word carrying a `@lemmaRef`; such a passage counts as "abgeleitet", not as checked, and has no link into the reading view (#629). "Technically checked" means collection-based assignment plus, for text, two counted word anchors in order (a picture: a stored picture link), not scholarly confirmed
- The interface states that the stock is selective and names the data version (ONAMA corpus, ontology and MHDBDB commits). Edge cases outside the criterion are listed, not silently taken in; pictures are linked, never embedded
- Route `playground/#onama`. Data basis `playground/data/onama/argonauten.json` (plus `anker-abgleich.json`), built by `scripts/ingest/onama/`; format in DATA-MODEL.md → ONAMA pilot package

These three sit in the playground's third group, **Experimentelle Forschungsdaten** (#194), which collects curated datasets from external research projects. Every entry there carries a beta badge, its own prebuilt index, and visible attribution naming author or project, origin and work coverage.

**CSV export (#448).** Every tool whose result is a table, except the later ONAMA explorer (#609), has a "CSV-Export" button: word frequency, verse-ending profile, text statistics, co-occurrence ranking, rhyme dictionary, text comparison, verse-position search, character naming (both table forms) and arthurian horses. The file carries the whole set behind the table, with the current filters: where the table stops at top-N or a display limit, the file does not, and the button's tooltip says what is in it. Format as on the main site (comma, RFC 4180 quoting only where needed, CRLF, UTF-8 with BOM), from the shared helper `assets/js/lib/csv-export.js`. Hapax legomena keeps its older export with semicolons. No export for the tools whose result is a chart (concept distribution, lemma distribution); the naming export leaves out the expandable attestations and keeps one row per table row.

**Multi-lemma export (#448).** The multi-lemma search has a "CSV-Export" and an "XLSX-Export" button above its results, in all three modes. One row per attestation, all hits of the search and not the up to 50 shown per text: in the proximity and verse modes a row is one hit window (sigle, title, author, verse or line, the `xml:id`s and surface forms of the matched words, the context, and in proximity mode the distance), in document mode a row is every single attestation of every searched lemma in the matching texts, with ten words of context on each side. The `xml:id` column is there because the verse number alone is not a unique locus in strophic texts (BUH counts per section, so `<l n="12">` occurs three times there). Every row repeats the search (mode, window, lemmata with their ids) and the text selection as it stood when the search ran. Wording and loci live only in the TEI, so the export loads every affected file (four in parallel, with a "Lade Texte … n / m" counter) and reads it through `collectPositionTokens` in `assets/js/search/kwic-service.js`, which counts positions by CONTRACTS §B like the index; if a position in the TEI carries a different lemma than the index says, the export stops with an error instead of writing a wrong row. The XLSX file has a second sheet "Suche" with the parameters, the index version and the licence, and comes from `assets/js/lib/xlsx-export.js`, written in-house because a CDN library is not allowed here.

**Cross-platform workflow:**
1. Perform analysis in playground
2. Find interesting result (co-occurrence, peak in distribution, top lemma at a verse ending, etc.)
3. Click result
4. Opens main site reading view with relevant lemmata highlighted
5. Auto-scroll to exact position

### Shareable URLs

All playground views are bookmarkable and shareable via hash-based URLs.

**How it works:**
- Each view has a URL fragment (e.g., `#authors`, `#lemmata`, `#multi-lemma`)
- Search state preserved via `q` parameter (e.g., `#lemmata&q=minne`)
- Detail drill-down via `show` parameter
- Multi-lemma search fully serialized: `#multi-lemma&lemmata=minne,êre&mode=proximity&dist=10`
- Optional `ids`, paired positionally with `lemmata`, pins the resolution to exact lemma ids instead of deriving them from the written forms (#58): `#multi-lemma&lemmata=minne&ids=4130&mode=document`. The lemma explorer sets it, hand-typed terms never carry one
- Sharing a URL reproduces the exact view state

### Search Normalization

Consistent search behavior across the authority explorers, the analysis tools and the curated datasets via Middle High German character normalization.

**Normalization rules:**
- Long vowels: â→a, ê→e, î→i, ô→o, û→u
- Umlauts: ä→ae, ö→oe, ü→ue; the breve umlauts of the Wenzelsbibel: ŏ→oe, ŭ→ue (#224); the superscript e of the Weingrüße prints and manuscripts after a/o/u: aͤ→ae, oͤ→oe, uͤ→ue (#780)
- Ligatures: æ→ae, œ→oe

**Implementation:**
- Shared utility: `assets/js/lib/text-normalizer.js`
- Applied to all search inputs and indexed data
- Enables consistent matching across orthographic variations

**Note:** Normalization handles **character variations**, variants.xml handles **spelling variations**. Both used together for comprehensive search coverage.

## Lemma Page Features

Persistent pages for individual lemmata, accessible at `/lemma/{numericId}`. These URLs are stable external identifiers used by Wörterbuchnetz, MWB, and Wikidata (P9351).

### Dictionaries (#73, extended in #258)

A section „Wörterbücher" with deep links into five Middle High German dictionaries of the Wörterbuchnetz: MWB, Lexer, Lexer-Nachträge, Benecke/Müller/Zarncke and Findebuch. The lemma page is the page for going deeper and therefore the only surface that spells the sigle out: one heading with the full title per dictionary, below it every entry as a card with its grammatical note (unabridged, unlike the compact search panel). Dictionaries without a hit do not appear.

### Curated statements and their author (#270)

Where a lemma carries curated prose from `lexicon.xml` (origin, a stated meaning, a philological comment), the lemma page shows it above the concept chips of the sense. Since authority index 1.9.10 a comment names its author: the label reads „Kommentar von Katharina Zeppezauer-Wachauer" instead of „Kommentar", resolved at build time from the comment's `@resp` (ADR-018). The playground's Lemma Explorer shows the same label. „von" names the authorship, not a separate review (KZW, 2026-09-23). Since 1.9.15 a stated meaning and an origin explanation name their author the same way, „Definition von …" and „Herkunftserklärung von …" (KZW, 2026-09-25); where no author is stored, no label appears. As of 2026-09-30 one lemma carries all three (`lemma_37818` Abba). A comment of more than 600 characters is shortened to six lines with „Weiterlesen", on the lemma page and in the Lemma Explorer, unless it fits into six lines anyway (`assets/js/lib/collapsible-text.js`, #619).

### Pure word components (#228)

Under the title block, a lemma page shows „Als Wortbestandteil erfasst; kein eigenständiger Beleg im aktuellen Korpus." for exactly those entries the dictionary tags as „nur als Wortbestandteil" (same rule, see Dictionary above). The Belegstellen section stays hidden for them, as for any lemma without attestations.

### What „Im Korpus suchen" searches (#698)

The button „Im Korpus suchen" opens the corpus search, and a line under it says what that search does. For a lemma whose headword is a word, the search goes by the spelling, so attestations of further lemmata with the same spelling come along (three-stage resolution, CONTRACTS §C); the line says so and names the lemma id as the input that finds only this lemma. For a lemma whose headword would itself be read as a lemma id (a numeral), the search goes by the id, and the line says it searches exactly this lemma (`korpusSuchbegriff` in `lemma/lemma-page.js`).

### Similar Lemmata

Concept-based similarity section on each lemma page.

**How it works:**
- Scans all 43,713 lemmata for shared concept references (pre-built `sense.conceptIds` in the authority index, extracted at build time from `<sense>`/`<ptr target="concepts.xml#...">`)
- Ranks by concept overlap with the current lemma
- Displays top 50 as clickable chip links
- Performance: client-side full scan over all lemmata (sub-100 ms in practice)

**Use cases:**
- Explore semantic neighborhoods (e.g., from "minne" discover related terms for love, devotion, affection)
- Navigate between conceptually related lemmata without knowing the exact term

## JSON API for Programmatic Access (#45)

Static JSON API under `/api/`, served directly by GitHub Pages – stable, citable URLs for every authority record and text.

**What it offers:**
- Root manifest at [`api/index.json`](https://dhcraft.org/mhdbdb-tei-only/api/index.json) listing all collections with counts
- Individual records (`api/persons/person_445.json`, `api/works/work_WZB.json`, ...) plus a summary `index.json` per collection (persons, works, concepts, genres, names, texts)
- Lemmata as a single bundle (`api/lemmata/index.json`, 43,713 full records) instead of 43k individual files
- Every file carries its license (`CC BY-NC-SA 4.0`)

**Documentation:** human-readable docs page at [`api/index.html`](https://dhcraft.org/mhdbdb-tei-only/api/index.html) (German), linked from `hilfe-daten.html`.

**Target audience:** external projects that already reference MHDBDB lemma pages (MWB, Wörterbuchnetz, Wikidata P9351) and researchers who want machine-readable access without cloning the repo or parsing the gzipped indexes.

## Begriffshilfe: From One's Own Topic to Existing Concepts (#498)

A researcher arrives with a topic of their own (the test case was „Wachsamkeit") that is not a concept in the MHDBDB concept system. The help page [`hilfe-begriffe-finden.html`](../hilfe-begriffe-finden.html) offers a Markdown file to download and upload into any AI chat, together with the sentence „Bitte bearbeite den Arbeitsauftrag in der Datei. Mein Thema: …".

**What the file contains:** a fixed task for the AI (suggest existing concepts with their ids, mark context-dependent search paths, invent nothing, ask back when no topic is given) and the complete concept table: per concept its hierarchy, the number of senses and lemmata, the most frequent lemmata under it, and for larger concepts the most frequent co-occurring concepts. The co-concept column is what made the difference in the test of 2026-09-29: only this variant led the models from „Wachsamkeit" to Aufmerksamkeit plus Kriegswesen.

**What it is not:** a search. The AI returns suggestions, which the user looks up in the Concept Explorer and checks against the attestations; there is no AND query over two concepts.

**Links in the answer (since 2026-10-19):** the task gives the AI exactly two URL patterns, `playground/#concepts&q=<ID>` per suggested concept and `playground/#multi-lemma&lemmata=<Lemma1>,<Lemma2>&dist=<Abstand>` for a pair of lemmata it proposes as a proximity search. Only spellings that appear in the "Häufigste Lemmata" column may go into a lemma link, because the multi-lemma search resolves a written form to its first match without saying so; spellings with a space (they break a Markdown link) or made only of digits (the search reads them as a lemma number) are excluded too. The pair link finds two words near each other in the text, which is not the concept intersection of #546. The occasion was an external test in ChatGPT (#498): the model proposed lemma pairs with distances but could not run them, and the reader had to type each search by hand. Since 2026-12-28 the task also asks for every address a second time as plain text in code formatting: Gemini wrapped each clickable link into a Google search (`google.com/search?q=…`), so a click never reached the playground, while the unwrapped address opened the right search (#498).

**How it stays current:** `scripts/build-begriffshilfe.py` writes `assets/downloads/mhdbdb-begriffshilfe.md` deterministically from `concepts.xml`, `lexicon.xml` and `w/@ana`, it is part of `npm run build:data`, and a CI freshness check turns red when the committed file no longer matches the data (see [DATA-MODEL.md → Data-Change-Lifecycle](DATA-MODEL.md#data-change-lifecycle)).

Linked from the help hub, the playground guide, the Concept Explorer and the concept distribution.

## Text-series typology subsite (#93)

The former website of the MHDBDB text-series typology, a controlled SKOS vocabulary by Katharina Zeppezauer-Wachauer and Marco Heiles, lives under [`textreihen/`](../textreihen/index.html). Reached from the site footer and from a tile on the help hub; there is no menu entry.

- **Contents of the old site:** About, How To, Use cases, Outreach, the two posts (call for collaboration, poster), the bibliography with its literature search, and the download of the data, each on a page of its own, with authorship, publication references and funding notice kept.
- **SKOS browser (`textreihen/browser.html`):** collapsible hierarchy with search over labels in all languages, alternative labels and ids, and a detail panel per category (labels, editorial note, parents, children, all paths from the root, id, dates). A category with several direct parents stands under every one of them (193 of 618; "Beschwörung" has 12). A category can be called directly: `browser.html#c_624b0297`. Historical URIs are shown as identifiers only.
- **Data state:** the SKOS data of the original repository, commit `86c233f08`, licence CC BY 4.0. It is **not** reconciled with `genres.xml`, which the MHDBDB keeps as its own TEI data state; the page "Gattungs-Explorer in MHDBDB Next" says so and links to the [Genre Explorer](#authority-file-exploration).
- **Bibliography:** 190 entries from the public Zotero group, filterable by text and by text-series tag; static, rebuilt with `scripts/build-textreihen-bibliography.py`.
- **Images:** all images of the content pages, the start image and the seven logos of the partners and funders are carried over (reuse confirmed by KZW on 2026-10-13). The logos, which stood in the footer of every page of the old site, appear once on the start page next to the funding notice.

## Help subpages: Publikationen and Demnächst im Korpus (#417, #537)

Two subpages of the help area, each reached from a tile on the help hub, with no menu entry; "Publikationen" also from the footer.

- **Publikationen (`hilfe-publikationen.html`):** two sections from the public Zotero group 5043625, "Eigene Publikationen" (collection `WB4HTUGC`) and "Erwähnende Publikationen" (`Z2N4SWWI`). Per entry the title, authors and year, and a DOI link or, without a valid DOI, the entry's web address; an entry with neither shows "kein Link hinterlegt" (87 of 293 on 2026-10-18, counted on the built page). The page is built from the frozen state `data/zotero-publikationen.json` and never queries Zotero in the browser. Above the lists: a box with a prominent link to the Zotero library, and a client-side filter by team member (names from `authority-files/contributors.xml`, matched on first and last name in the author, editor and contributor roles; only members with a hit are offered) and by year range (entries without a year drop out once a year is set). There is no Open Access filter, because the Zotero data carries no reliable marker for it (#417). The section "Eigene Publikationen" tells readers to contact the team by e-mail for a non-public publication they need for their own research.
- **Demnächst im Korpus (`hilfe-demnaechst.html`):** the planned ingests, taken from the open issues with the label `ingest`. Only issues released under `freigegeben` in `data/demnaechst-zeitplan.json` appear (chsteiner, 2026-10-18); an issue without an entry stays invisible and is counted in the build log as "nicht freigegeben: #N". The release alone decides, also for an issue that waits on an external party (`wait:extern`): until 2026-12-13 such an issue stayed hidden even when released (chsteiner, 2026-12-13, #651). Texts with an open rights question are named only after the release (KZW, #537, 2026-10-08); the issues held back, with their reason and, where there is one, a proposed quarter and title, sit under `nicht_freigegeben` (e.g. #262, #263, #264, #265, #266). Each entry carries a quarter (`2027-Q1`) or a span of quarters (`2026-Q4/2027-Q1`, sorted by its start; entries in the same quarter keep their order under `freigegeben`, which is KZW's order from #537, 2026-10-21) from that file, or "Zeitpunkt offen"; the page says that times are estimates. While the file carries `"vorschlag": true`, the page also says the quarters are not yet agreed.
- **Upkeep:** `.github/workflows/monthly-pages.yml` refreshes both states on the 1st of the month (or by hand via `workflow_dispatch`) and opens a PR when something changed. A Zotero or GitHub outage leaves the old state in place and fails nothing, while an unexpected response format is a hard error (exit 1, #627); if only one collection fails, the others may still produce a PR, the failed section keeps its old date, and the warning stands in the build log of the PR body.

## Project page (`projekte.html`)

One card per project of the MHDBDB (funding, term, role of the MHDBDB, team, links, an image with its credit), in three groups: running, starting soon ("Startet demnächst"), completed. Linked from the footer and from a tile in the documentation section of the start page. The cards are set by hand in the HTML (own stylesheet `assets/css/projekte.css`, images under `assets/images/projekte/` and `textreihen/img/`); status and term are not computed, so a project that starts or ends needs its card moved by hand.

---

For technical implementation, see [ARCHITECTURE.md](ARCHITECTURE.md).
For data structures, see [DATA-MODEL.md](DATA-MODEL.md).
For development workflow, see [DEVELOPMENT.md](DEVELOPMENT.md).
