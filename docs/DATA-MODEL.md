# Data Model

This document describes the data sources, schemas, and transformation pipeline for the MHDBDB TEI Repository.

## Overview

The MHDBDB data architecture follows a three-stage flow:

```
[Source XML Files]
   ↓ Python Build Scripts
[Pre-Built JSON Indexes]
   ↓ Browser Fetch + Decompress
[Runtime Data Structures]
```

**Key Principle:** Pre-compute expensive operations (XML parsing, cross-reference resolution) at build time rather than runtime, reducing the authority download from 47.3 MB of XML to ~3.1 MB of compressed JSON (about 15×, see ADR-001 in DECISIONS.md).

## Source Data

### TEI Corpus Files

**Location:** `tei/` directory
**Format:** TEI P5 XML (UTF-8, namespace: `http://www.tei-c.org/ns/1.0`)

Each TEI file contains:
- TEI Header with bibliographic metadata
- Text body with word-level annotations
- Word elements (`<w>`) with `@lemmaRef`, `@ana`, and `@corresp` attributes

**Cross-reference pattern:**
```xml
<w xml:id="BRW_110040_5" lemmaRef="lexicon.xml#lemma_879" pos="NOM" ana="lexicon.xml#lemma_879_sense_1449" corresp="variants.xml#type_2786">brot</w>
```

### Authority Files

**Location:** `authority-files/` directory
**Format:** TEI P5 XML with custom MHDBDB schema

Eight authority files – seven content-bearing controlled vocabularies (in the authority index) plus one project-internal register of contributors:

- `persons.xml` - Authors and historical persons
- `works.xml` - Work and manuscript metadata
- `lexicon.xml` - Dictionary with tens of thousands of lemmata
- `concepts.xml` - Semantic concept taxonomy
- `genres.xml` - Literary genre classification
- `names.xml` - Proper names with semantic relations
- `variants.xml` - Orthographic variants extracted from corpus
- `contributors.xml` - MHDBDB team register (founders, coordination, editors); **not** part of the corpus index, but a project-internal authority source for the editor attribution in the TEI headers (see `docs/TEI-MODEL-AUTH-FILES.md §3.8` and `docs/TEI-MODEL.md §2.1bis`)

**Cross-reference patterns:**
- Person ↔ Work via `xml:id` and `@ref`
- Lemma → Concept via `<ptr target="concepts.xml#...">`
- Work → Genre via `<ptr target="genres.xml#..."/>`
- Orthographic variant → Lemma via `@corresp="lexicon.xml#..."`
- Corpus header → contributors via `<persName ref="contributors.xml#contrib_NNN">` and `<orgName ref="contributors.xml#mhdbdb-team">`

### Authority File XML Schemas

All files use namespace `xmlns="http://www.tei-c.org/ns/1.0"`.

#### lexicon.xml (~34 MB, 43,713 entries)

```xml
<TEI><text><body><div type="lexicon">
  <entry xml:id="lemma_{n}">
    <form type="lemma"><orth>{lemma text}</orth></form>
    <gramGrp>
      <pos>{POS tag}</pos>+              <!-- NUM, NOM, VRB, ADJ, ADV, PRP, NAM, ... -->
    </gramGrp>
    <etym type="morphological">?          <!-- optional: morphological decomposition -->
      <seg type="component" corresp="lexicon.xml#lemma_{n}">{text}</seg>+
    </etym>
    <sense xml:id="lemma_{n}_sense_{m}" ana="#type_{id} ...">+
      <ptr target="concepts.xml#concept_{id}"/>*
    </sense>
  </entry>+
</div></body></text></TEI>
```

Notes: Multiple `<pos>` per entry possible. Multiple `<sense>` per entry (verb entries often have 2+). `@ana` contains space-separated semantic type references.

#### persons.xml (~57 KB)

```xml
<TEI><text><body><listPerson>
  <person xml:id="person_{n}">
    <persName type="preferred">{canonical name}</persName>
    <persName type="alternative" xml:lang="{de|en}">?{alt name}</persName>*
    <idno type="GND">?{gnd-id}</idno>
    <idno type="wikidata">?{Q-id}</idno>
    <!-- No works list: person→work derived from works.xml <author @ref> at build time -->
  </person>+
</listPerson></body></text></TEI>
```

Notes: IDs are numeric (`person_N`) except `person_anonym`. GND and Wikidata are optional.

#### works.xml (~1.2 MB)

```xml
<TEI><text><body><listBibl>
  <bibl xml:id="work_{n}">
    <title xml:lang="de">{title}</title>
    <title xml:lang="de" type="alternate">?{alt title}</title>*
    <idno type="sigle">{sigle}</idno>+      <!-- one or more sigles per work -->
    <idno type="GND">?{gnd-url-or-id}</idno>
    <idno type="wikidata">?{wikidata-url-or-id}</idno>
    <idno type="handschriftencensus">?{url}</idno>
    <ptr target="genres.xml#genre_{hash}"/>*  <!-- genre label resolved from genres.xml -->
    <author ref="persons.xml#person_{id}">{name}</author>
    <relatedItem>
      <biblStruct type="{journalArticle|bookSection|book|web|document}" xml:id="{sigle}_{sigle}"
                  corresp="{zotero-url}" key="{sigle}">*
        <analytic>?                           <!-- present for articles/chapters -->
          <title level="a">{article title}</title>
          <author><name>{name}</name></author>
        </analytic>
        <monogr>                              <!-- always present -->
          <title level="m">{book/journal title}</title>
        <idno type="callNumber">?{sigle}</idno>
        <editor>?<forename>{first}</forename><surname>{last}</surname></editor>
        <imprint>
          <pubPlace>?{place}</pubPlace>
          <publisher>?{publisher}</publisher>
          <date>?{year}</date>
          <biblScope unit="page">?{pages}</biblScope>
        </imprint>
      </monogr>
        <series>?<title level="s">{series title}</title></series>
      </biblStruct>
    </relatedItem>
    <!-- digital intermediaries stand in the corpus headers, not here (ADR-012) -->
  </bibl>+
</listBibl></body></text></TEI>
```

Notes: Multiple sigles per work (editions). GND/Wikidata may be full URLs or bare IDs – build script extracts ID portion. Genres are bare `<ptr target="genres.xml#…"/>` pointers, one per genre, with no label in `works.xml`: the label and the hierarchy come from `genres.xml` (the de/en `<ref>` pairs of the migration are gone, TEI-MODEL-AUTH-FILES).

#### concepts.xml, genres.xml, names.xml (shared pattern)

```xml
<TEI><teiHeader>...<encodingDesc><classDecl>
  <taxonomy xml:id="mhdbdb-{concepts|genres|names}">
    <category xml:id="{type}_{id}">
      <catDesc>
        <term xml:lang="de">{German term}</term>
        <term xml:lang="en">{English term}</term>
        <term type="alternative" xml:lang="{de|en}">?{synonym}</term>*
        <ptr type="broader" target="#{type}_{parent_id}"/>*
      </catDesc>
    </category>+
  </taxonomy>
</classDecl></encodingDesc></teiHeader></TEI>
```

| File | ID format | Extra `<ptr>` types |
|------|-----------|-------------------|
| concepts.xml | `concept_{numeric}` | – |
| genres.xml | `genre_{hex}` | – (but many broader pointers, polyhierarchical) |
| names.xml | `name_{numeric}` | `exactMatch`, `closeMatch` → `concepts.xml#...` |

#### variants.xml (~18 MB, 259,635 variant forms)

```xml
<TEI><text><body><div type="orthographicVariants">
  <entry corresp="lexicon.xml#lemma_{n}">
    <form xml:id="type_{m}" n="{tokens}">{variant text}</form>+
  </entry>+
</div></body></text></TEI>
```

Notes: Flat list of variants grouped by lemma cross-reference. Forms preserve MHG diacritics. At most one entry per lemma, and only for lemmata with corpus forms (`extract-variants.py` writes them from the corpus); multiple forms per entry. `@n` (required since the authority schema 1.2.0, #378) is the number of corpus tokens of this type under the entry's lemma, written by `extract-variants.py`. It is the only frequency in the authority layer and the sole input of the candidate ranking (Vorschrift B, ADR-021).

## Pre-Built Index Architecture

The project uses pre-built JSON indexes to avoid runtime XML parsing.

### Authority Index

**File:** `data/authority-index.json.gz`
**Size:** ~3 MB compressed
**Version:** current state in [TEI-MODEL.md §11](TEI-MODEL.md#11-versioning). Source in the code: `AUTHORITY_INDEX_VERSION` in `assets/js/lib/corpus-loader.js` and `'version'` in `scripts/build-authority-index.py`.

**Schema (illustrative; for the concrete version see the table in TEI-MODEL.md §11):**
```javascript
{
  version: "1.x.x",

  persons: [{
    id: "person_445",
    preferredName: "Meister Eckhart",
    gnd: "118528823",
    wikidata: "Q76548",
    works: "work_001,work_002",   // comma-separated string; normalized to an array only in the static JSON API (see API section)
    normalized: "meister eckhart",
    // optional, only where persons.xml carries persName[@type="alternative"]
    // (81 of 211 persons). Index-parallel: altNormalized[i] belongs to altNames[i].
    altNames: ["Charles IV"],           // e.g. person_1768 "Karl IV."
    altNormalized: ["charles iv"]
  }],

  works: [{
    id: "work_001",
    title: "Von der Abgeschiedenheit",
    titles: [{text, lang, type, ana}],  // objects, not strings: 1,147 across all works,
                                        // 510 of them carry @ana (as of 2026-08-03)
    sigle: "ABG",
    sigles: ["ABG"],
    author: "Meister Eckhart",
    authorRef: "persons.xml#person_445",  // with file prefix throughout, all 609 works.
                                          // The corpus index writes the same reference
                                          // as "#person_445", see the texts record below.
                                          // = the first author that counts (not an adapter,
                                          // not rejected), CONTRACTS.md F.6
    attributions: [                       // every <author> in document order (v1.9.22, #452)
      { ref: "persons.xml#person_1", name: "Konrad von Würzburg",
        status: "disputed",               // only where set: disputed | uncertain | rejected
        role: "adapter",                  // only where set
        note: "..." }                     // only where the work carries a <note type="attribution">
    ],
    gnd: "work GND",              // Added v1.1.0
    wikidata: "work Wikidata",    // Added v1.1.0
    genres: [{id: "genre_123", text: "Mystik"}],   // text = German label from genres.xml
    biblStructs: [{key, corresp, textContent}],
    handschriftencensus: "12345",
    normalized: "..."
  }],

  lemmata: [{
    id: "lemma_879",
    lemma: "brôt",
    pos: "N",             // first element of posAll, i.e. the most frequent corpus part of speech among the lexicon values (v1.9.24, #462; before: first <pos> in lexicon.xml)
    posAll: ["N"],        // all <pos> values of lexicon.xml; >1 entry for Multi-POS lemmata, e.g. salve = NOM+VRB (v1.6.0, #161); ordered by corpus frequency since v1.9.24, ties and lemmata without corpus tokens in lexicon order
    senseCount: 3,
    etymology: [{text: "brot", lemmaRef: "lemma_7779"}],
    senses: [{
      id: "lemma_879_sense_1",
      conceptIds: ["concept_1234"],
      // the three curated fields below exist only where lexicon.xml carries them
      // (#248, authority index 1.7.0; the *RespName fields are resolved from
      // contributors.xml, #270: comment 1.9.10, definition 1.9.15). As of 2026-10-20:
      // a comment on 138 senses of 134 lemmata (all but one from #554), a
      // definition on 2 senses, each with its @resp.
      definition: "...", definitionResp: "contributors.xml#contrib_003", definitionRespName: "Katharina Zeppezauer-Wachauer",
      comment: "...",    commentResp: "contributors.xml#contrib_003", commentRespName: "Katharina Zeppezauer-Wachauer"
    }],
    // likewise curated, a single lemma (lemma_37818 "Abba") as of 2026-10-20: the borrowing
    // chain from <etym type="borrowing">
    origin: {languages: [{name, code}], attribution: "...", resp: "...", respName: "..."},
    normalized: "brot",
    noCorpus: true        // v1.9.18: only where the lemma has no corpus attestation, else absent.
                          // Derived from corpus-index.lemmaIndex at build time (1,285 on 2026-10-02), not stored in lexicon.xml
  }],

  concepts: [{
    id: "concept_1234",
    termDE: "Nahrung",
    termEN: "Food",
    normalized: "...",                 // no broader/narrower fields — concept hierarchy is not stored in the index
    altDE: ["Speise", "Essen"],        // optional, only if <term type="alternative" xml:lang="de"> exists
    altEN: ["Sustenance"],              // optional, only if <term type="alternative" xml:lang="en"> exists
    altNormalized: ["speise", "essen"]  // optional, only if altDE exists (normalized via normalizeMHG)
  }],

  genres: [{
    id: "genre_123",
    termDE: "Mystische Prosa",
    termEN: "Mystical Prose",
    normalized: "...",
    parents: ["genre_456"],             // direct parents as ids, omitted on the two roots (v1.9.0, #361)
    altDE: ["Prosa der Mystik"],        // optional, only if <term type="alternative" xml:lang="de"> exists (v1.5.0)
    altEN: ["Mystic prose"],            // optional, analog (v1.5.0)
    altNormalized: ["prosa der mystik"] // optional, only if altDE exists (v1.5.0)
  }],

  names: [{
    id: "name_456",
    termDE: "Aristoteles",
    termEN: "Aristotle",
    conceptIds: ["concept_7890"],
    normalized: "..."
  }],

  variants: {
    "brot": "lemma_879",   // normalized form → lemma ID
    "brott": "lemma_879",
    // ... 236,123 mappings (2026-12-22). Where several lemmata claim a form
    // the value is the first candidate by Vorschrift B (v1.9.18, ADR-021, #378)
  },

  variantCandidates: {               // v1.9.18: only forms with more than one candidate
    "hab": ["lemma_2598", "lemma_2593", "lemma_2688"]   // ranked: corpus tokens of THIS form under the lemma
  },

  maps: {
    conceptToLemmas: {
      "concept_1234": ["lemma_879", ...]
    },
    genreToWorks: {
      "genre_123": ["work_001", ...]
    }
    // genreHierarchy was removed in v1.9.0 (#361), see genres[].parents above
  }
}
```

**Key features:**
- Normalized searchable text for all entities (MHG character conversion: â→a, ô→o, ü→ue)
- Performance maps pre-computed (conceptToLemmas, genreToWorks)
- Variants dictionary enables O(1) orthographic variant lookup; `variantCandidates` carries all candidates where a form is ambiguous
- **The authority build reads two files outside `authority-files/`**: `data/corpus-index.json.gz`, only for `lemma.noCorpus`, and `data/lemma-pos.json.gz` for `lemma.pos` and `lemma.posAll` (#462, aborts without it as well, so `build-lemma-pos.py` runs before it too). For the corpus index, it aborts if the file is missing, has no `lemmaIndex`, or carries a version other than the literal in `build-corpus-index.py` (a stale corpus index must not produce a silently wrong flag). Hence the order corpus index before authority index, which the CI freshness step already follows
- Separate GND/Wikidata identifiers for works vs authors (added during the authority migration; current authority-index version per TEI-MODEL.md §11)

### Corpus Index

**File:** `data/corpus-index.json.gz`
**Size:** ~40 MB compressed (it was ~34 MB before `lineStarts`/`lineEnds` were added)
**Version:** current state in [TEI-MODEL.md §11](TEI-MODEL.md#11-versioning). Source in the code: `INDEX_VERSION` in `assets/js/lib/corpus-loader.js` and `'version'` in `scripts/build-corpus-index.py` (which also carries the version history comment). For MAJOR/MINOR/PATCH semantics see below.

**Schema (illustrative; for the concrete version see the table in TEI-MODEL.md §11):**
```javascript
{
  version: "4.x.x",
  totalTexts: 691,
  totalLemmata: 42469,

  texts: [{
    id: "ABG",                       // sigle (primary identifier, used in URLs)
    filename: "ABG.tei.xml",
    title: "Von der Abgeschiedenheit",
    author: "Meister Eckhart",
    authorRef: "#person_445",        // verbatim from the TEI @ref: every text in this shape
                                     // author/authorRef: the first titleStmt author that is
                                     // neither adapter nor rejected (4.2.31, #452)
                                     // since #308 (WZB used to write "persons.xml#person_anonym")
    workRef: "works.xml#work_89",    // verbatim from msIdentifier/@corresp, with file prefix
    wordCount: 2996,                 // lemmatized tokens only (<w> with @lemmaRef), NOT all <w>
    words: ["lemma_879", ...],       // lemma IDs in document order; index = position
    lemmata: {                       // reverse map per text: lemma → positions
      "lemma_879": [0, 12, 47],
      "lemma_881": [3, 9]
    },
    lineStarts: [0, 8, 15, ...],     // word-index where each <l> starts (#47.3)
    lineEnds:   [7, 14, 22, ...]     // word-index where each <l> ends (inclusive)
  }],

  lemmaIndex: {                      // global reverse index: lemma → text sigles
    "lemma_879": ["ABG", "NBB", "PZ"],
    "lemma_881": ["NBB"]
  }
}
```

**Key features:**
- Document-level word indexing (removed paragraph-based indexing in 4.0.0)
- `words[i]` = lemma ID at position `i` (sequential, 0-indexed)
- Only words with `@lemmaRef` are indexed
- `lemmata` is the per-text reverse index (lemma → positions), enables O(1) lookup of "where does lemma X appear in text Y"
- `replacedTexts` (since 4.5.0, #139) lists the texts of `corpus_files.ERSETZT`: the same metadata as in `texts` without words and lemmata, plus `replacedBy`. On the site only the reading view reads it, so that an old link still opens the text, with a banner pointing to the successor. `build-api.py` writes one `texts/{id}.json` for each, outside `texts/index.json`
- `lemmaIndex` is the global reverse index (lemma → list of text sigles), enables fast "which texts contain lemma X" queries
- `lineStarts[]` / `lineEnds[]` (since 4.1.0): per text, the word indices of the `<l>` boundaries. Same length as the number of `<l>` carrying at least one indexed word. Empty arrays for prose texts without `<l>` (67/667 ≈ 10 % of the corpus, as of 2026-07-31; it was 64 until #143 turned three texts into prose). Enables „lemma at verse start / verse end" lookups in O(L) instead of O(W).
  **How the verse count is measured (as of 2026-08-02):** 1,356,748 boundaries across 600 texts, counted as the sum of the `lineStarts` lengths in the built index. The corpus itself carries 1,358,973 `<l>`; the difference is verses without a single lemmatized word, which produce no boundary. Both numbers are right, they measure different things.
- 100% word coverage from TEI `<body>` elements (words outside `<l>`, such as in `<head>`, `<note>`, `<fw>`, count in `words[]` but match no verse boundary)
- Supports accurate proximity search plus the verse position filter

**Why v4.0.0?** Removed paragraph-based indexing due to position misalignment between Python extraction and JavaScript parsing. Document-level indexing is simpler and more accurate.

**Why v4.1.0?** Per-text `lineStarts[]` / `lineEnds[]` for the #47.3 lemma search by verse position. Bumped as `schema-feature-add` (MINOR), not just `data-add` (PATCH).

**Everything beyond that is changelog and does not belong here.** The reasoning for each individual bump from v4.1.5 on hangs as a comment on the `'version'` constant in `scripts/build-corpus-index.py`, the current version is in [TEI-MODEL.md §11](TEI-MODEL.md#11-versioning), the older ones in the git history of this file. A schema document retelling every PATCH goes stale in a place nobody maintains (#318).

**Field name note:** the primary identifier is `id` (sigle), not `textId`. Older docs and some code paths may use `textId` – the canonical field in the index JSON is `id`.

**Version sync (critical):** the index version string has to be kept in sync with `INDEX_VERSION` in `assets/js/lib/corpus-loader.js` and the `'version'` constant in `scripts/build-corpus-index.py`. Otherwise the cache invalidation logic does not fire (see `docs/CONTRACTS.md` §IndexedDB). Guaranteed in CI via `.github/workflows/data-integrity.yml`; locally run `python scripts/audit/check-index-versions.py` before committing.

### Naming Index (#59)

**File:** `data/naming-index.json.gz` (~110 KB gz, v1.0.0)
**Build:** `python scripts/ingest/naming/01-fetch-and-build-index.py` (fetches from GitHub `lindabeutel/Naming-analysis@master`; `--source-dir` for offline use)
**Consumer:** only `playground/js/ui/tei/naming-explorer.js` (extended character naming, beta)

An external curated dataset (not corpus-derived): proper names, antonomasias and epithets per character for ENE/IW/ROL/TRO, from Linda Beutel-Thurow's doctoral project (DOI 10.5281/zenodo.21914259 as given in Linda's `CITATION.cff`, CC BY-NC-SA 4.0, v0.3.0-beta as of 2026-09-23). Around 10,500 records; the exact number moves, because a weekly cron rebuilds the index against Linda's repository (the PR series `chore/naming-index-update`). Current state: `python scripts/audit/check-naming-index.py`. Reference article on the dataset and its typology, published 2026-09-08: https://dhsalzburg.hypotheses.org/7501

**Citation and typology are guarded, not documented.** The version and DOI live in `QUELL_VERSION`/`QUELL_DOI` of the build script, and `pruefe_zitation` compares both against the `CITATION.cff` of the source state being built: a weekly rebuild against a newer release fails rather than shipping new data under the old citation. The module renders its visible attribution from `source` in the index, so there is no second copy to keep in step. Two further guards run on every build: `pruefe_instanztypen` compares Linda's `data/instance_types.json` against `BEKANNTE_INSTANZTYPEN` and is deliberately **asymmetric** (a type we do not know is fatal, a type of ours missing from the source is a hint, because the freshness gate replays historical source states that predate the file), and `pruefe_frontend_paritaet` reads `MARKER_KLASSEN` out of `naming-explorer.js` and demands a class for every known marker.

**Work-specific alias additions:** `scripts/ingest/naming/alias-overrides.json` (#59). A lemma counts as a proper name when it hits the character's name or one of its aliases; the aliases come from Linda's `lemma_normalization.json`, which normalizes across all works. An alias that holds in one work only would be wrong there, so it lives here instead and Linda's repository stays faithful to its source. Every entry names its reason, its date, where it was approved, and its `category`, which is mandatory and takes one of two values: `deck` for a cover name (its own fourth category, between proper name and antonomasia) or `eig` for a proper name that is merely missing from `lemma_normalization.json`. The difference is a philological statement, not a default a new entry may inherit in silence. The build merges the entry into that character's alias set in that work alone and fails hard on an unknown work name, character name or category, since a typo would otherwise sit in the file with no effect at all. The weekly rebuild carries the file along. Currently one entry: „Alexander" as the cover name of Paris in the Trojanerkrieg (approved by Linda, #59 comments of 2026-07-28 and 2026-08-10; affects exactly one record, V. 20665, and leaves the separate character Alexander of V. 13808 untouched).

**Deterministic build:** `generatedAt` is the committer date of the source commit (not the build time), gzip without mtime, so the same source state produces byte-identical output. The **auto-update workflow** `.github/workflows/naming-index-update.yml` builds on that: a weekly cron (Mondays 05:17 UTC), a rebuild, and on a `git diff` a PR with the build log and a source compare link. A rebuild that changes only `generatedAt`, `source.commit` and `source.ref` opens no PR unless an update PR is already open and has to be brought up to date (`check-naming-index.py --nur-metadaten`, after #728), so the pin stays on the older source commit until the data itself changes. Merge only after visual inspection (a gate against format drift in the externally curated source JSONs). In CI the build runs with `--require-commit` (#152): if the source commit cannot be resolved, the build fails hard instead of silently letting `generatedAt` fall back to build time (non-deterministic plus loss of provenance).

**CI gates (#152, in `data-integrity.yml`):** (1) a consistency check on every data PR: `source.commit` present and every `works[].sigle` exists as `tei/<SIG>.tei.xml` (a sigle rename would otherwise silently break the reader link in the playground). (2) rebuild-and-compare against the `source.commit` pinned in the index, only if naming paths changed (no external network dependency on every data PR).

```json
{
  "version": "1.0.0",
  "generatedAt": "...",
  "source": { "repo": "...", "ref": "master", "commit": "<sha>", "doi": "...", "citation": "...", "license": "..." },
  "works": [
    {
      "sigle": "IW",
      "bookName": "Iwein",
      "figures": {
        "Iwein": [
          { "v": "803", "ph": "herre Îwein", "who": "erz|fig|self", "by": "Keie?", "eig": ["Iwein"], "deck": ["..."], "ant": ["hêrre"], "epi": ["..."] }
        ]
      }
    }
  ]
}
```

Category derivation at build time: `Epitheta 1-5` becomes `epi`; `Bezeichnung 1-4` becomes `deck` on a `deck` override (checked first, being the work-specific and individually reasoned statement), `eig` if the lemma matches the character name (case-insensitively exact, or an alias from `lemma_normalization.json`, replicating Linda's `match_name_to_lemma`), otherwise `ant`. `who`: `erz` is the narrator, `fig` is character speech (`by` is the naming character), `self` is self-naming. Verse numbers (`v`) follow Linda's edition base, **not** the MHDBDB TEI counting, which is why there are no reader links.

**No version sync channel:** the index is loaded lazily through fetch plus pako, without an IndexedDB cache and without an entry in `corpus-loader.js`, so a rebuild is live with the commit (the #94 class of bugs is excluded by construction). Reason to update: new or updated data in the source repository, then a rebuild and a commit of the `.gz`.

### Horses Index (#193)

**File:** `data/horses-index.json.gz` (11 KB gz, 77 KB raw, v1.1.0)
**Build:** `python scripts/ingest/horses/03-build-index.py` (fetches the source once into the script directory, which is gitignored; `--dry-run` reports without writing)
**Consumer:** the curated playground view `playground/#horses` (#193, route contract in [CONTRACTS §D.6](CONTRACTS.md#d6-curated-dataset-route-playgroundhorses-193))

A second external curated dataset, and again not corpus-derived: Luise Borek's `arthurianHorses.xml`, an exemplary semantic encoding of the horses in five Arthurian works (hdl:tudatalib/3695.2, **CC0 1.0**, version 2 published 2026-10-01). Version 2 differs from version 1 (hdl:tudatalib/3695, 2023-01-18) in a single line: Borek corrected the transposed digit Er. 4118 to 4718 after we reported it in #193. The version 2 record lists both files under the same name, so the build pins the bitstream id, not the filename. Note that the file's own header still reads "Veröffentlichung unter CC-BY-SA wird angestrebt" and carries the date January 2017: that is the draft state, the repository licence governs.

13 horses (10 named, 3 unnamed), 346 attestations under 335 of Borek's verse numbers (336 verses in our corpus) in WH, PZ, ER, IW and TR, with Borek's inline annotations carried through: `event/@type` (care, intro, loss, combat, trans, communication, recognition, gift), `trait/@type` (quality, marking, color), `object/@type` (gear, armor, deco, weapon), `person/@role` (owner, claimant, rider), `state` (the horse's condition, untyped, wording only: `tôt`, `sere wunt`; 9 attestations), and the designation the horse appears under in the verse (`usg`, for instance `ors`). Until 2026-10-02 `state` was in the index but not shown in the view; Borek noticed in #193.

Three of Borek's markings sit where a naive walk misses them, and each occurs once: an `event` **inside** the `<l>` rather than around it (Pz. 549,7 carries its `care` that way), an `objectName` without an enclosing `object` (Wh. 77,14, the sword Schoyuse), and a `horseGrp` for a group of animals rather than this one horse (Pz. 474,3 compares `ein ors` with `den orsn`). All three would have vanished silently from any filter, which is why the build collects ancestors and descendants of a verse.

**Both citations are stored, and that is the point.** Borek's reference and our resolved target are two different statements, and for eight of the 346 attestations they diverge. Our Parzival follows Leitzmann (ATB 12, 7th ed. 1961), our Erec Leitzmann/Wolff (ATB 39, 3rd ed. 1963); **Borek names no edition at all**, her `sourceDesc` carries only the work's GND. The difference is therefore documentable but not resolvable, so a silent conversion to our counting would not be verifiable. What is verifiable is the wording, and that is what the build measures.

| `match` | meaning | count |
|---|---|---|
| `exact` | Borek's number hits our verse | 338 |
| `shifted` | displaced within a four-verse radius, wording proves identity (Pz. 339,24 to 339,28 sit two verses lower here; the second verse of the rhyme pair under Pz. 340,29 sits one lower) | 6 |
| `distant` | outside the radius but unambiguous (Pz. 604,18 and 604,19 are our 603,18 and 603,19) | 2 |
| `unresolved` | no candidate holding both threshold and margin: `target` is `null` and the view must not offer a jump | 0 |

Counted **per attestation**, in the build and in the report `02-map-citations.py` alike, measured 2026-10-02 against source version 2. Version 1 gave 337 / 6 / 3: Er. 4118 was `distant` until Borek corrected it to 4718. Eleven of Borek's verse numbers carry two attestations, hence 346 attestations under 335 numbers: ten are cited by two horses, and Pz. 340,29 twice by Gringuljete, since Borek gives both verses of a rhyme pair that number. Counted as verses of our corpus (`target`) it is 336, before and after the correction, because 4118 already resolved to `ER_471800`.

Comparison runs on the MHG-normalized letter string without word breaks (`difflib`), threshold 0.75, and a `distant` hit is only adopted with at least 0.15 margin over the runner-up. A word-set comparison was tried first and failed on orthography and word division (`ans grâles` against `an sgrâles`), reporting six verses as doubtful that were not. The rationale sits in `scripts/ingest/horses/mapping.py`, shared by the build and the report `02-map-citations.py` so the two cannot drift apart.

`target` is the **verse core** (`PZ_33926`), not the first word id: ongoing corpus corrections can change which `<w>` opens a verse, not where the verse sits. The frontend builds the anchor.

This is the point where #59 decided differently. The naming index builds **no** reader deep links because its verse counting diverges, and that remains right there. Here links are defensible, but only because every single citation was checked against the wording; a `target` without that check would silently hit the wrong verse.

**Deterministic build:** no build timestamp, gzip without mtime, and `source.sha256` pins the source state, so the same source plus the same corpus yields a byte-identical index. Rebuild after corpus changes to the five works: the resolution is measured against `tei/`.

```json
{
  "version": "1.1.0",
  "source": { "title": "...", "author": "Luise Borek", "handle": "hdl:tudatalib/3695.2",
              "licence": "CC0 1.0", "published": "2026-10-01", "sha256": "<hex>" },
  "horses": [
    { "id": "Gringuljete", "name": "Gringuljete", "named": true,
      "variants": ["Gringuljet", "Kringulet", "Gringalet"],
      "works": ["PZ", "ER"], "attestations": 120 }
  ],
  "attestations": [
    { "horse": "Gringuljete", "work": "PZ", "n": "339,24", "citation": "Pz. 339,24",
      "text": "dô hiez er gürten balde", "target": "PZ_33926", "match": "shifted", "score": 0.83,
      "events": [{ "type": "intro" }, { "type": "care" }],
      "persons": [{ "text": "er", "role": "owner", "ref": ["Gâwân"] }],
      "objects": [{ "type": "gear", "text": "gürten" }] }
  ]
}
```

**No version sync channel**, for the same reason as the naming index: lazy fetch, no IndexedDB cache, no entry in `corpus-loader.js`.

### ONAMA pilot package (#609)

Two plain JSON files under `playground/data/onama/`, both generated from the public ONAMA Turtle file by `scripts/ingest/onama/` (requires `rdflib`, input kept outside the repository) and neither edited by hand. They change nothing in `tei/` or `authority-files/`, and the TEI anchors are only read.

- `anker-abgleich.json`: the anchor comparison, one entry per `onama:TextPassage`. `eingaben` names both input commits (ONAMA corpus, MHDBDB). Each endpoint keeps its original string (`von.original`, `bis.original`) and records whether an exact `xml:id` match exists, the element type, the document index and the word position. A word position counts only `<w>` with a non-empty `@lemmaRef` and text (CONTRACTS.md §B); where an endpoint is not such a word (a `<pc>`, a `<caesura>`, or a `<w>` without `@lemmaRef`), `wortspanne` moves the start to the next and the end to the previous counted word. Status classes, one per passage: `wortanker` (both endpoints are `<w>` in document order), `nichtwort_anker`, `umgekehrt`, `nicht_gefunden`. Statements with `fromToken`/`toToken` on a resource that is not a `TextPassage` (Q67, placeholder `AXU_XXXX`) sit in `ausserhalb`, never in the passages.
- `argonauten.json`: the explorer package. Top-level keys `meta` (sources and commits, selection criterion, licence block, notes, statistics), `konzepte`, `realisierungen`, `entitaeten`, `funktionen`, `verben`, `sammlungen`, `randfaelle`, `ausgeschlossen`. Identifiers are the ONAMA object ids (`Q1045`), the full source URI is in `uri`; they are not Wikidata ids, and Wikidata and Iconclass equivalences are carried only as stored.
  - A **realisation** has `art` (`text` or `bild`), `quelle` (`TRO`, `TRY`, `OENB2773`, `REALONLINE`), `zuordnung` (`sammlung`, or `abgeleitet` when no collection is stored and the pictorial realisation is matched by concept and RO label only), `konzepte`, `handlung` (verb ids), `rollen`, `passagen` (text) or `bildlink` (picture), `vorher`/`nachher`/`gleichzeitig` (Fabula order within the excerpt) and `pruefstatus` (precedence `offen` over `abgeleitet` over `geprueft`: `offen` = anchor not found or reversed, text without a passage, picture without a link; `abgeleitet` = no collection stored or at least one passage with `umgerechnet: true`; `geprueft` = the rest, technically checked: collection-based assignment plus, for text, every passage with two counted word anchors in order, for a picture a stored link; never scholarly confirmation). Each entry in `passagen` carries `umgerechnet`, true where an endpoint is not a counted word and `wortspanne` was moved. The explorer applies the same precedence per passage: every passage with `umgerechnet` (`wortanker` or `nichtwort_anker`) shows `abgeleitet` (the `abgeleitet` badge colour) instead of "Anker geprüft" or "Endpunkt ist kein Wort", the latter kept as a small addition for `nichtwort_anker`, and the reading-view link appears only for a passage that is not `umgerechnet`.
  - A **role** is `{klasse, beteiligte, temporaere_funktionen}` with the explicit `rdf:type` of the role node (no inheritance). `temporaere_funktionen` hang on the role node; the entity's `allgemeine_funktionen` hang on the entity. The two are separate fields on purpose.
  - Counts are of resources (realisations), never of edges: forward and inverse edges (`next`/`previous`) are one relation.
- Selection: the concept Q1309 and everything reachable over `onama:narrower`; realisations from the collections TRO (Q271), TRY (Q272) and ÖNB cod. 2773 (Q1155) whose concept lies in that subtree, plus picture realisations without any collection whose concept lies in it and whose label starts with `RO ` (marked `abgeleitet`). Realisations that look relevant but fall outside are listed in `randfaelle` with the reason; they are not taken in.
- Reuse (ONAMA 2.0): the files are self-describing through `meta`; the reading view needs only `?textId=<sigle>&verseId=<xml:id>`. Licence block as stored: reuse under the MHDBDB licence (Katharina Zeppezauer-Wachauer, 2026-10-15); GitHub corpus and ontology CC BY-SA 4.0, website and parts of the final report CC BY-NC-SA.

## Data Processing Pipeline

### Build Scripts

**Location:** `scripts/` directory
**Language:** Python 3.13+ with lxml

Two core index builds and their validator; the whole chain (six builds, among them `extract-variants.py` and `build-lemma-pos.py`, which the authority build needs first) is `npm run build:data`, and what each one reads stands under "What the six builds read" below:

1. **`build-authority-index.py`** - Extract authority data from 7 content-bearing XML files (the 8th, `contributors.xml`, is deliberately not indexed, but since #270 it is read to resolve the author of a curated statement (comment, definition, origin explanation) to a name, see below)
   - Parse XML with lxml
   - Extract structured data for each entity type
   - Build performance maps (conceptToLemmas, genreToWorks)
   - Normalize searchable text
   - Variants dictionary built from `authority-files/variants.xml` (see *Variants regeneration* below)
   - Output: `data/authority-index.json.gz`

2. **`build-corpus-index.py`** - Extract word positions from TEI files
   - Scan `tei/` directory for all `.tei.xml` files
   - Extract metadata and words (logical selection `//tei:body//tei:w[@lemmaRef]`; implemented as a single-pass `etree.iterwalk` over `<body>`, see CONTRACTS §B)
   - Build words array with sequential positions
   - Output: `data/corpus-index.json.gz`

3. **`validate-indices.py`** - Structure checks on both indexes (a step of `data-integrity.yml`)
   - File readable, JSON valid, required fields and data types present
   - Version against the constant in `corpus-loader.js` and plausible statistics, both as a warning only (exit 0); the version gate is `check-index-versions.py`
   - Cross-references are checked elsewhere, see Cross-Reference Integrity

**Variants regeneration:** `authority-files/variants.xml` is consumed by `build-authority-index.py` but is itself **derived from the corpus** (one `<form xml:id="type_N" n="...">` per orthographic variant, grouped under the lemma it attests; `n` is its token count). Regenerate it with `python scripts/sync/extract-variants.py --apply` (reads current `@lemmaRef` + `@corresp`; xml:id uniqueness by majority vote) whenever the corpus gains new orthographic forms, then rebuild the authority index and bump its version if the rebuild shows a diff (routing table under Data-Change-Lifecycle). *Historical note:* the original extractor lived only on the archived `initial-data-wrangling` branch and read the pre-#32 `@wordRef`, so the file silently drifted by 64,287 forms until the maintained generator was added and `variants.xml` regenerated on 2026-05-29 (192,472 → 256,759 forms; #44/#115).

### Static JSON API (`api/`)

**Script:** `scripts/build-api.py` (alias: `npm run build:api`; also run by `npm run build:data`, and with it by `npm run build`)

Third derived layer beside the two indexes. Reads **only** the two pre-built indexes (`data/authority-index.json.gz` + `data/corpus-index.json.gz`), never the XML sources, and emits a static JSON API into `api/` (one file per record except the lemmata; record counts in `api/index.json`), served as plain files by GitHub Pages:

- `api/index.json` – root manifest (collection counts, source index versions)
- `api/lemmata/index.json` – full lemma records as one bundle (43,713 records, no individual files)
- `api/<coll>/{id}.json` + `api/<coll>/index.json` (summary list) for persons, works, concepts, genres, names, texts (texts stripped of the heavy `words`/`lemmata`/`lineStarts`/`lineEnds` arrays)
- every emitted file carries `"license": "CC BY-NC-SA 4.0"`; `persons.works` is normalized from comma-string to array

Build properties: deterministic on the #125 principle (no timestamps, compact JSON – same index state produces byte-identical output), pre-flight refuses a dirty `data/` (#100 pattern), wipes all `api/**/*.json` before writing (orphan protection; non-JSON files like the documentation page `api/index.html` are spared), ID-safety asserts before the wipe. CI-gated: the step "Freshness API (#45)" in `data-integrity.yml` rebuilds and compares. URL schema and field contracts: [CONTRACTS.md §G](CONTRACTS.md#g-static-json-api-contract-45).

### Build Script XPath Reference

| Script | Source File | XPath | Extracts |
|--------|-----------|-------|----------|
| `build-authority-index.py` | lexicon.xml | `//tei:entry` | All lemma entries |
| | | `.//tei:form[@type="lemma"]/tei:orth` | Lemma text |
| | | `.//tei:pos` | Part(s) of speech |
| | | `.//tei:etym[@type="morphological"]//tei:seg[@type="component"]` | Etymology components + `@corresp` |
| | | `.//tei:etym[@type="borrowing"]`, inside it `./tei:lang` and `./tei:note[@type="attribution"]` | `lemma.origin`: source languages (`@norm` → `code`), optional attribution including `@resp`, and since 1.9.15 (#270) `origin.respName`, resolved like `sense.commentRespName`. Curated, see below |
| | | `.//tei:sense` | Senses (with `@xml:id`; concept pointers per sense) |
| | | `.//tei:ptr[contains(@target,"concepts.xml#")]` *(relative to the `<sense>`)* | Concept pointers per sense |
| | | `./tei:def` *(relative to the `<sense>`)* | `sense.definition` + `sense.definitionResp` from `@resp`, and since 1.9.15 (#270) `sense.definitionRespName`, resolved like `sense.commentRespName`. Curated, see below |
| | | `./tei:note[@type="comment"]` *(relative to the `<sense>`)* | `sense.comment` + `sense.commentResp` from `@resp`, and since 1.9.10 (#270) `sense.commentRespName`, the `persName`/`orgName` of that id in `contributors.xml` (whitespace collapsed; an unknown id stops the build). Curated, see below |
| | persons.xml | `//tei:person` | Person records |
| | | `.//tei:persName[@type="preferred"]` | Canonical name |
| | | `./tei:persName[@type="alternative"]` | `person.altNames` + `person.altNormalized` (index-parallel). Deduplicated by exact text: wherever the German and English form coincide, the same string stands twice. `@xml:lang` is not indexed, and the parser does not key on it |
| | | `.//tei:idno[@type="GND"]` | GND identifier |
| | | `.//tei:idno[@type="wikidata"]` | Wikidata ID |
| | | (derived from works.xml `<author @ref>`, all of them, not only the first) | `person.works` (counting authors: not adapter, not rejected), `person.formerWorks` (`@ana="rejected"`), `person.adaptedWorks` (`@role="adapter"`); the last two only where non-empty. Built at index time |
| | works.xml | `.//tei:bibl` (fallback `.//work` for non-TEI sources) | Work records |
| | | `./tei:title` | All titles (with `@xml:lang`, `@type`, `@ana`). Every title object carries an `ana` key, most of them null (2026-10-05: 510 of 1,149 non-null) |
| | | `.//tei:idno[@type="sigle"]` | Sigles (may be multiple) |
| | | `.//tei:idno[@type="GND"]` | Work GND (extract ID from URL: strip `https://d-nb.info/gnd/`) |
| | | `.//tei:idno[@type="wikidata"]` | Work Wikidata (extract Q-ID from URL: strip `https://www.wikidata.org/entity/`) |
| | | `.//tei:idno[@type="handschriftencensus"]` | Handschriftencensus URL |
| | | `./tei:ptr[contains(@target,"genres.xml#")]` | Genre pointers (label from genres.xml lookup) |
| | | `./tei:author` (direct child only, see the note below the table) | `work.attributions`: every author with `@ref`, name, `@ana` → `status`, `@role` → `role`, and the text of the `./tei:note[@type="attribution"]` whose `@target` is the author's `@xml:id` → `note`. `work.author`/`authorRef` are the first author without `@role` and without `@ana="rejected"` (#452) |
| | | `.//tei:biblStruct` | `work.biblStructs`: `key` (`@key`), `corresp` (`@corresp`), `textContent` (flattened `itertext()`). Every element carries an `@type` and an `@xml:id`; **neither is read** |
| | concepts.xml | `//tei:category` (filter ID starts with `concept_`) | Concept entries |
| | genres.xml | `//tei:category` (filter ID starts with `genre_`) | Genre entries |
| | names.xml | `//tei:category` (filter ID starts with `name_`) | Name entries |
| | (all three) | `.//tei:catDesc//tei:term` (filter `@xml:lang`) | DE/EN labels. For concepts and genres additionally `@type="alternative"` → `altDE`/`altEN`/`altNormalized` (that is what index versions 1.3.0 and 1.5.0 were for). `names.xml` has no such handling: there the last `de` term overwrites the previous one, dormant today because no name category carries more than one |
| | genres.xml | `./tei:catDesc/tei:ptr[@type="broader"]` *(direct children throughout; the only reader is `parse_genres`, which reduces them to `parents`, #361)* | Genre hierarchy, 3,175 pointers |
| | genres.xml | `tei:catDesc/tei:term` *(direct child, first `de` wins)* in `_build_genre_names()` | `work.genres[].text`, the label shown for a genre pointer. Different axis **and** different selection logic from the `.//tei:catDesc//tei:term` row above |
| | names.xml | `.//tei:ptr[contains(@target,"concepts.xml#")]` | Concept cross-references |
| | variants.xml | `.//tei:entry` (TEI namespace hard-coded) | Variant groups |
| | | `.//tei:form` | Orthographic forms per lemma |
| `sync/extract-variants.py` | tei/*.tei.xml | `tei:w` with `@lemmaRef` + `@corresp`, via `iter()` over the **whole document** | Regenerates `variants.xml` from the corpus. Note the scope: `build-corpus-index.py` restricts itself to `<body>`, this one does not. Identical over the current data: measured 2026-09-02, all 9,431,311 `<w>` sit in `<body>`, and no file has a single one outside it. It is the equivalence that matters here, not the count, so re-measure both sides rather than trusting the number |
| | variants.xml | `tei:entry` + `./tei:form` | Diff against the previous state before writing |
| `build-corpus-index.py` | tei/*.tei.xml | `//tei:idno[@type="sigle"]/text()` | Sigle (fallback: filename without `.tei.xml`) |
| | | `//tei:titleStmt/tei:title` → `itertext()` + whitespace collapse | Title. **Not** `/text()`: that is the reading #228 removed, six titles carried a line break into `api/texts/*.json` |
| | | `//tei:titleStmt/tei:author[not(@role) and not(@ana="rejected")]`, the first one | Author name + `@ref` (an adapter and a rejected attribution are skipped, #452) |
| | | `//tei:msIdentifier` | `@corresp` → work reference |
| | | `//tei:body//tei:w[@lemmaRef]` *(logical; real code: single-pass `iterwalk`)* | All words with positions (see [CONTRACTS.md](CONTRACTS.md#b-position-counting-contract)) |
| | | `//tei:body//tei:l` *(in the same `iterwalk`)* | `lineStarts`/`lineEnds`, the word index of the first and last indexed `<w>` per verse |

#### Curated lexicon fields (#268, since authority index v1.7.0)

The three productions marked „curated" (`etym[@type="borrowing"]`, `def`, `note[@type="comment"]`) are the only ones in the lexicon carrying editorial prose instead of classification. The build writes the corresponding index fields **only where they actually stand in the XML**: empty keys on every lemma entry would inflate index and API for nothing. As of 2026-10-20 a comment stands on 134 lemmata, a definition on 2 and an origin on 1, so consumers have to treat the fields as optional, never as a promise per record. Normative: [CONTRACTS.md §G.3](CONTRACTS.md#g3-field-schemas). The `@resp` values land in the index unchanged as `contributors.xml#contrib_N`. Since authority index 1.9.10 (#270, ADR-018) the build also resolves the comment's `@resp` through `contributors.xml` and writes the display name next to it as `sense.commentRespName`; an id it cannot resolve stops the build. Since 1.9.15 it does the same for `definitionResp` (`sense.definitionRespName`) and `origin.resp` (`origin.respName`), with the same stop. `contributors.xml` itself is still not indexed as a collection.

#### Namespace Handling

Build scripts use `get_namespaces()` which handles TEI documents with or without explicit namespace prefix:

1. Read document's `nsmap`
2. If `None` key exists (default namespace), remap to `'tei'` prefix
3. Fallback: set `'tei'` = `'http://www.tei-c.org/ns/1.0'`

Source: `scripts/tei_namespaces.py` (`get_namespaces`, a shared lib since #171 F97; imported by `build-authority-index.py`)

**How far this robustness reaches.** It applies only to XPaths running through the `ns` parameter. Where the build uses `findall()` with a hardcoded `{http://www.tei-c.org/ns/1.0}`, there is no namespace-free branch: `.//tei:entry` in `variants.xml` and `.//tei:bibl` in `works.xml` find nothing in a document without the TEI namespace. Point 3 of the list above does not help there either, because in a namespace-free document it inserts exactly the TEI namespace. Both files are namespaced, so the case does not arise; but the robustness is narrower than the table used to claim (#293).

**Why `./tei:author` and not `.//tei:author`.** The author of a work is a direct child of the `<bibl>`. Since the Zotero sync every work in `works.xml` contains at least one `<biblStruct>`, except `work_WLK` (added 2026-09-24, its edition record follows with the next sync, #237), and nearly all of those carry `<author>` elements of their own: those are the authors of the **edition**, not of the work. For a work without its own `<author>` a descendant search would silently record the edition's author as the work's author. Measured on 2026-07-31: not a single entry is affected, all of them have a direct `<author>` child. The narrow path therefore costs nothing and rules the case out before it arises (#293).

#### Variant Dictionary Deduplication

When building the variants map, every lemma that claims a normalized variant form is kept (ADR-021, #378; until Authority Index 1.9.17 the first one in document order won and the rest were dropped silently). Per form and lemma the build sums `form/@n` of `variants.xml` and ranks the lemmata by that sum, highest first, ties by document order (the smaller lemma number). Two fields come out:

- `variants[form]` is the first candidate, so a consumer that holds one id per form keeps working;
- `variantCandidates[form]` lists all candidates in rank order and exists only for forms with more than one (4,976 of 234,264 on 2026-10-10). Candidates that have no entry in `lexicon.xml` are dropped while the form has one that does, so a dangling reference (#115) cannot outrank a real lemma; that is why 4,976 and not the 4,994 forms claimed by more than one lemma.

A missing or non-numeric `@n` aborts the build. Source: `build-authority-index.py`, `parse_variants()` (line anchors drift, so search for the function by name). The gate `scripts/audit/check-variants-flips.py` reports every form whose first candidate changes against the diff base (see the Data-Change-Lifecycle).

### Data Wrangling Scripts

**Location:** `scripts/sync/` (ongoing sync) and `scripts/audit/` (validation)

Scripts for enriching authority files with external data:

1. **`enhance_works_with_zotero.py`** - Sync Zotero bibliographic data
   - Fetch from Zotero API (group 5043625, collection 7JU362QV)
   - Extract ALL fields: title, edition, volume, issue, series, seriesNumber, authors, editors, place, publisher, date, pages, ISBN, notes
   - Transform titles to German Title Case (capitalize words except articles/prepositions)
   - Update works.xml with complete biblStruct elements
   - Three modes: live API, cache, offline
   - Two named exceptions to "the edition is whatever Zotero says": FLG is assigned by Zotero key (ATWPNQPS) instead of by call number, and FR3 keeps its `analytic` and `note` from `works.xml` (Zotero has no place for the supplement reference and the acknowledgement); both in [CONTRACTS.md F.4a](CONTRACTS.md#f4a-edition-evidence-zotero--worksxml--tei-header)

2. **`sync_tei_headers.py`** - Propagate authority metadata to TEI headers
   - Read authority file changes (only `works.xml` is implemented; persons, genres and concepts are declared stubs)
   - `--works` writes two things into each header, both by string replacement so that every other byte stays: the mirrored identifiers in the `msIdentifier` (#399) and the edition evidence in the `biblStruct` of the `listBibl` (#486)
   - The `biblStruct` writer changes only the text of changed leaf elements and inserts missing elements; elements that exist only in the header (text-specific additions such as AK, #134) and the order of the children stay as they are
   - `--works --check` is the gate: every element of the `works.xml` `biblStruct` has to be present in the header, and an element that exists only in the header has to be listed in `ERLAUBTE_ZUSAETZE` (see [CONTRACTS.md F.4a](CONTRACTS.md#f4a-edition-evidence-zotero--worksxml--tei-header))
   - Maintain intentional redundancy for accessibility

**Title Case Transformation:** Zotero stores titles in sentence case, but German bibliographic style requires Title Case. The script converts automatically:
- Capitalizes first word and words after colons
- Keeps German articles/prepositions lowercase (der, die, von, und, etc.)
- Capitalizes all other words
- Example: "Das stadtratsgedicht heinrichs von rang" → "Das Stadtratsgedicht Heinrichs von Rang"

### Browser Loading Pipeline

**Component:** `assets/js/lib/corpus-loader.js`

**Process:**
1. Check IndexedDB cache (30-day expiration for indices)
2. If expired or missing, fetch compressed index
3. Decompress with Pako (gzip)
4. Parse JSON
5. Store in IndexedDB with expiration timestamp
6. Populate runtime data structures

**Cache strategy:**
- Authority index: 30-day expiration (reference data)
- Corpus index: 30-day expiration (corpus data)
- TEI files: revalidated against the server on every load (conditional GET, #151); entries are purged after 30 days

## Data Relationships

### 3-Stage Lemma Resolution

Search resolves user input to lemma IDs through 3 stages with early return:

| Stage | Method | Return | Performance |
|-------|--------|--------|-------------|
| 1 | Exact match on normalized canonical form | 0..N (homographs) | O(n) scan |
| 2 | Variants dictionary lookup (normalized variant mappings, deduplicated from the raw forms; figures with a date in [CONTRACTS §C](CONTRACTS.md#c-3-stage-lemma-resolution-algorithm)) | 1..N: one lemma, or every candidate of an ambiguous form ranked by Vorschrift B (ADR-021) | O(1) hash |
| 3 | Bidirectional PREFIX fallback, sorted by length distance (#224) | 0..N (fuzzy) | O(n) scan |

Stage 2 is also asked when no stage-1 hit has a corpus attestation (#463, CONTRACTS §C); otherwise the first stage with a hit wins. **Full pseudocode with worked example:** see [CONTRACTS.md](CONTRACTS.md#c-3-stage-lemma-resolution-algorithm)

**Why 3 stages?** Historical spelling variations in Middle High German are extensive. Variants dictionary captures actual corpus attestations, while fallback handles edge cases.

### Cross-Reference Integrity

The authority build aborts on some unresolved references inside the authority files, for example when the `@resp` of a curated statement does not resolve in `contributors.xml`. The systematic check is done by two audits:
- **Corpus to authority files** (`@lemmaRef`, `@ana`, `@corresp`, `@ref`, `@target` in `tei/`): `scripts/audit/check-authority-cross-refs.py --check`, a step of `data-integrity.yml`. Every reference into variants, persons, works, concepts, genres and names has to resolve; dangling references into `lexicon.xml` pass only within the committed baseline `scripts/audit/lexicon-baseline.json` (#152 ratchet; the remainder is the open gap of #44/#115, see "Open gap" below).
- **Authority file to authority file** (every `@ref`, `@target`, `@corresp` and `@resp` between them): `scripts/audit/audit-authority-files.py`, run by hand, not in CI.

### Performance Maps

Two pre-computed maps accelerate common queries:

**conceptToLemmas:** Find all lemmata for a concept
- Avoids scanning entire lexicon
- Used in concept explorer

**genreToWorks:** Find all works in a genre
- Avoids scanning entire works list
- Used in genre explorer

A third map, `genreHierarchy`, held parent *names* for a genre until v1.9.0. It was
dropped in #361 in favour of `genres[].parents`, see the next section.

## Data Quality

### Known Issues

**Missing Identifiers:**
- Some works lack GND identifiers (historical: not all works have entries)
- Some persons lack Wikidata IDs (newer addition, ongoing enhancement)

**TEI Encoding:**
- Punctuation sometimes encoded as entities (`&lt;`, `&gt;` in `<pc>`)
- This is correct XML encoding, not a bug

**Genre hierarchy: a closure, not a tree.** `genres.xml` stores the relation as
`<ptr type="broader">`, and every category names *all* its ancestors, not just
the nearest ones: 615 categories carry 3,175 edges, all resolvable. This is a
faithful SKOS-style closure, but it cannot be displayed as a hierarchy, because
a shortcut edge (root → leaf) is indistinguishable from a real parent edge.
`build-authority-index.py` therefore computes the transitive reduction at build
time (`_direct_parents()`) and writes the result to `genres[].parents` as ids
(#361). Measured on 2026-08-10: 442 categories keep one direct parent, 139 keep
two, 29 keep three, 3 keep four, and 2 are roots (*Epik, Lyrik und Dramatik*,
*Wissensliteratur und Gebrauchsliteratur*). Tree depth is 9.

The result is a **DAG, not a tree**, and that is the data being right rather than
wrong: *Predigtmärlein* is both a *Märe* and a *Predigt*, *Monatsregimen* belongs
under *Kalender*, *Tagewählerei* and *Text zur Diätetik* at once. Any consumer
that assumes a single parent will silently drop one of the readings. Fully
expanded, the 615 categories occupy 1,167 tree positions.

### Validation

The index builds abort on specific inconsistencies (an unresolvable `@resp`, a `<form>` without a valid `@n`, a missing or outdated input index). `build-api.py` checks the id pattern, the case-insensitive uniqueness of the ids within each collection, and the required summary keys. `validate-indices.py` checks the structure of the finished indexes.

### Maintenance

**When to rebuild authority index:**
- Authority XML files modified
- Cross-references added/changed
- New GND/Wikidata identifiers added

**When to rebuild corpus index:**
- TEI files added/removed/modified
- Word annotations changed

**When to regenerate variants:**
- TEI corpus modified (new orthographic forms)
- Usually paired with corpus index rebuild

**Rebuild workflow:** the step sequence with every gate is the [Data-Change-Lifecycle](#data-change-lifecycle) below. `npm run build:data` runs its build steps in that order (the chain is spelled out in [DEVELOPMENT.md](DEVELOPMENT.md)).

**Cache invalidation:**
- Increment version number in build script
- Browser checks version and refetches if mismatch

---

## Ingest procedure (taking in new texts)

> Normative, internal procedural documentation (#132). It describes the phase pattern developed during the Wenzelsbibel ingest (#34, 2026-04) and reused for ARITHMETIC (#92) in a way that makes it **reconstructible without the scripts** (the rebuild test, `docs/playbooks/DOKU-CHECK.md`). Delimitation: `hilfe-daten-beitragen.html` is the user-facing guide for external contributors (#68); `scripts/ingest/<sigle>/README.md` documents the text-specific instantiation including its end state; this section is the pattern itself.

**The scripts are not plug and play.** For every new text the three canonical scripts (`wzb-auto-match.py`, `wzb-pos-assign.py`, `wzb-sense-assign.py`) are copied into `scripts/ingest/<sigle>/` as a template; sigle constants, paths and text-specific heuristics (spelling conventions, language stage) are adapted. See [`scripts/ingest/wzb/README.md`](../scripts/ingest/wzb/README.md).

### Before anything else: is the text in scope?

Two gates, both outside this document's technical concern and both able to stop an ingest before it starts:

- **Period.** The corpus covers texts written **before 1600**. Early New High German is included; anything markedly younger is not, whatever its quality. Decided 2026-09-10 (#263).
- **Rights.** The edition has to be one we may publish from, and material arriving under an outside license has to be compatible with our CC BY-NC-SA 4.0. CC BY-SA is **not** compatible, which is a common surprise.

Both are set out with their sources in [RESEARCH.md → Corpus Scope and Rights Basis](RESEARCH.md#corpus-scope-and-rights-basis). **Date the candidate first**: a text outside the period needs no rights clearance at all, so that is the cheaper order.

### Target state

By the end every lexical `<w>` carries four attributes:

```xml
<w xml:id="ALL_20100010_1"
   lemmaRef="lexicon.xml#lemma_722"
   ana="lexicon.xml#lemma_722_sense_1177"
   pos="VRB"
   corresp="variants.xml#type_2239">bitte</w>
```

| Attribute | Format | Phase | Meaning |
|---|---|---|---|
| `@lemmaRef` | `lexicon.xml#lemma_{N}` | 1 | lemma assignment |
| `@pos` | a tag from the 19-tag MHDBDB set (`NOM NAM ADJ ADV DET POS PRO PRP NEG NUM CNJ SCNJ CCNJ IPA VRB VEX VEM INJ DIG`; full reference in [POS-TAGSET.md](POS-TAGSET.md)) | 2 | part of speech (context-dependent for multi-POS lemmata) |
| `@ana` | `lexicon.xml#lemma_{N}_sense_{M}` | 3 | meaning (sense) |
| `@corresp` | `variants.xml#type_{K}` | 3 | orthographic variant form |

*Historical note:* during the WZB ingest the extension attributes `@meaningRef`/`@wordRef` were planned for a while (still visible in the feature doc for #34, in the git history). What holds in the end is the TEI-conformant `@ana`/`@corresp`; the scripts and `tei/WZB.tei.xml` use these exclusively.

### Overview of the phases

```
[source TEI / foreign format]
   ↓ Stage 0: schema conversion (mechanical)
[MHDBDB-conformant TEI, unannotated]
   ↓ structural cleanup + paratext policy (#66)
[only lexical <w> in the pipeline]
   ↓ Phase 1: lemmatization   (1a auto-match → 1b LLM/human disambiguation)
   ↓ Phase 2: POS tagging     (auto-inherit → LLM/human disambiguation)
   ↓ Phase 3: sense resolution (auto-assign → LLM/human disambiguation)
[fully annotated TEI]
   ↓ backward sync (lexicon.xml backfill, MANDATORY, CONTRACTS F.3)
   ↓ registration (works.xml, tei/) + Data-Change-Lifecycle (indexes, below)
[live in search and playground]
```

Every annotation phase follows the same three steps (**assign → resolve → apply**):

1. **Assign:** the script writes every unambiguously decidable case straight into the TEI and emits the ambiguous ones as a pending TSV.
2. **Resolve:** an LLM and/or a human fill the resolution columns in the TSV (`resolved_*`, `confidence`, `reviewer`). Two granularities: **bulk** (one decision per form or lemma, applying to all tokens) and **patch/instance** (a decision per `xml_id`, for minority exceptions and context-dependent cases).
3. **Apply:** the script writes the resolved TSV rows back into the TEI. Apply is **additive**, it never overwrites auto-assign results.

The TSVs are versioned along (audit trail) and split into chunks of about 50 rows for LLM batches (`wzb-split-tsv.py`). LLM decisions carry a `decision_type` taxonomy (`auto-single` / `bulk-llm` / `bulk-human` / `instance-llm` / `instance-human` / `abstain`); `abstain` is not written into the TEI. A human reviews every `confidence=low` row plus a sample of about 20 % of the `medium` ones.

**A modern translation is a source, and it is read before a question goes to a human** (#743, proposed by @wachauer in #147 on 2026-11-26). Where the rights note of a source names a New High German translation (see "To be settled per source in advance" under Stage 0), the resolve step reads it as context before a row goes on a list for a human. It settles many doubts on its own (so far shown for lemma suspicions, #742). Its limits: it follows the lead text of the edition, not every witness, and it is no word-by-word alignment, so a verse that cannot be matched with confidence gets no help from it. A verdict reached with it is still a proposal, and the TSV records what it rests on (in #742 a column saying whether the verse could be matched in the print edition or only the context was used). The rule asks nobody to search for a translation that the rights note does not name.

**A translation whose rights are not cleared stays out of everything that is published.** It is read where it lies and nowhere else. No wording from it goes into the repository, a commit message, a PR body or an issue comment, only our own verdicts in our own words. For the Weingrüße @wachauer ruled this out for the public repository and the website on 2026-11-11 (#147) and extended it to commits, PR texts and comments with her proposal of 2026-11-26. A reason column says at most "according to the translation of the print edition", without a quote (the wording of the kickoff `docs/playbooks/kickoffs/2026-11-17-nacht-147-weingruesse.md`). For the Weingrüße this is checked mechanically by `scripts/ingest/bre/druckfahnen-gate.py`: every six-word sequence of the protected text that is not also in the licensed wiki text or in the witnesses is looked for in the files under `ingest/bre/` and `scripts/ingest/bre/`, in every commit message and every added line of the commits since the merge base with `origin/main`, wherever the file lies, and in the texts named in `BRE_DRUCK_PRUEFE` (a PR body before it is sent). Shorter sequences, paraphrase and digits pass unseen. The gate runs only where the protected text lies (`BRE_DRUCK_QUELLEN` names the folder), so it runs on that machine before the push. A further protected source gets a loader of its own, the source-independent core is `scripts/audit/wortlaut_gate.py`.

### Stage 0: schema conversion (mechanical)

Foreign format to MHDBDB schema, fully scriptable (reference: `scripts/ingest/ari/01-convert-original-to-mhdbdb.py`):

- Remove the `tei:` prefix, move the elements into the default namespace `http://www.tei-c.org/ns/1.0`
- Normalize the tokenization: `<seg type="token">` becomes `<w>` (keeping the xml:id); `<seg type="pc">` becomes `<pc join="left|right">` by a predecessor heuristic (punctuation attaches to the preceding word, opening characters to the following one)
- A full header from the template (license, author, genre, particDesc; missing fields as TBD placeholders), `<TEI xml:id="{SIGLE}">`, xml-model PIs pointing at `mhdbdb.rng` and `tei_all.rng`
- **Do not silently transform away elements the schema does not know**, but leave them standing and escalate them as a pending decision (the PD-001 pattern, ADR-013 „Daten vor Schema"). During the ARI ingest this led to all 12 standard TEI P5 element classes being taken into the schema as optional elements.

To be settled per source in advance (example answers for ARI in `scripts/ingest/ari/README.md`): the sigle (`{PROJECT}_{SHORTNAME}`), **license compatibility** (ARI: the source's BY-SA is incompatible with BY-NC-SA, so BY-SA was adopted for data and annotations), author attribution (otherwise `person_anonym`), genre from `genres.xml`, and the edition record as a `<biblStruct>`. Also whether a modern translation exists and whether it is free. If it is not, it lies outside the repository (gitignored) with a line in `sources/INVENTAR-ARCHIV.md`, and the rule on translations in the resolve step above applies.

### Structural cleanup and paratext policy (#66)

> **Principle:** structural elements are encoded in TEI but excluded from the lexical annotation. Only linguistically relevant tokens go into the lemmatization. Where necessary, new lemmata are created instead of a generic fallback.

| Category | Treatment |
|---|---|
| Running headers (`<fw>`), `<surplus>` | strip the annotation, not lexical |
| Chapter apparatus (e.g. CAPITULUM plus a number) | `<head type="chapter" n="{arabic}">` as the first child of the `<div type="chapter">`; `<milestone unit="chapter" n="N"/>` at the original position in the text flow (TEI P5 allows no `<head>` inside `<l>`). The schema currently admits `<milestone>` only as a child of `<div>` with `unit="book"` (#358); the first ingest that needs `unit="chapter"` in the text flow extends `schema/mhdbdb.rnc` in its own PR. |
| Scribal marks, section initials | `<w>` becomes `<pc join="left">` |
| Roman numerals in the text flow | keep the `<w>`, `lemma_13826` (DIG) |
| Roman numerals as margin counting (stanza, chapter, verse numbers) | strip the annotation, remove the token; the counting belongs in `lg/@n` or the `@n` of the element concerned. Recognizable from the xml:id block: in the legacy Linecode the margin numeral sits in a subunit of its own (`SIG_30040_9` is the verse, `SIG_30041_0` the numeral), while a word of the text always sits in the block of its verse. `@pos="DIG"` is useless as a criterion: in HUG 108 of the 814 margin numerals carried no annotation at all (#138) |
| Foreign-language insertions (Latin, Old Czech …) | keep the `<w>`; assign an existing lemma or create a new language-specific one (e.g. `lemma_78628` for Old Czech glosses) |
| `<div>` hygiene | every `<div>` with an `@type` from the schema enum (`chapter`, `section`, `number`, `song`, `parallel`, `colophon`, `recipe`, plus the arithmetic types) |

### Phase 1: lemmatization

**Before the algorithm, one thing it cannot do.** The auto-match works token by token: one `<w>`, one form, one lemma. Some lemmata span **several consecutive `<w>`** (multi-word names such as *Joie de la Court*, `lemma_3141`, and since #363 the common-noun compound *hûsenblâter*, `lemma_49714`), and no per-token matcher will ever find those. They are assigned by hand, all tokens getting the same `@lemmaRef` and the same `@ana`, each keeping its own `@pos` and `@corresp`. The encoding is described in [TEI-MODEL.md sec. 4.1a](TEI-MODEL.md#41a-multi-word-lemma-units-425); do not invent a second one for a new text.

**1a auto-match** (canonical: `wzb-auto-match.py`), the algorithm:

```
lookup = {}                                  # normalized form → set(lemma_id)
for every <entry corresp="lexicon.xml#lemma_N"> in variants.xml:
    for every <form>: lookup[normalize_mhg(form)].add(lemma_N)

for every <w> in the text (the text content is the matching form):
    norm = normalize_mhg(form)
    candidates = lookup.get(norm)
    |candidates| == 1 → write @lemmaRef (matched)
    |candidates| == 0 → unmatched  → report
    |candidates| >  1 → ambiguous  → report
```

**Critical:** the MHG normalization (`â→a, ê→e, î→i, ô→o, û→u, ä→ae, ö→oe, ü→ue, ŏ→oe, ŭ→ue`, plus a/o/u + U+0364 → ae/oe/ue, #780) has to be applied to **both sides**, because `variants.xml` is not pre-normalized. Python side: `scripts/mhg_normalizer.py`, parity-tested against `assets/js/lib/text-normalizer.js` (`testing/tests/normalization-parity.spec.js`).

**1b disambiguation:** a pending TSV (`xml_id`, `form`, `context` of ±5 words, `match_type`, `candidate_lemmas`, `count`, `resolved_lemma`, `confidence`, `reviewer`), with tiers staggered by frequency: resolve high-frequency ambiguous forms in bulk (plus a patch file for minority readings), medium-frequency ones per instance with a human sample, and deliberately defer hapaxes and the unmatched long tail (an accepted coverage gap). Check unmatched real words against BMZ/Lexer ([Wörterbuchnetz API](https://api.woerterbuchnetz.de)); hand what cannot be resolved to the lexicon team as a frequency-sorted editorial list (`wzb-extract-unmatched.py`). **New lemmata come into being only through an editorial decision**, then a rerun (a closed loop).

### Phase 2: POS tagging

(canonical: `wzb-pos-assign.py`)

```
for every <w> with an @lemmaRef:
    pos_list = lexicon.xml entry → gramGrp/pos
    |pos_list| == 1 → write @pos (auto-inherit)
    |pos_list| >  1 → pending TSV (context decides, e.g. NOM against VRB)
```

Resolution as in 1b (bulk by lemma or form, instance by `xml_id`). QA: every `@pos` has to be in the 19-tag set; human sample of about 5 % per section.

### Phase 3: sense resolution (`@ana`, `@corresp`)

(canonical: `wzb-sense-assign.py`) Precondition: `@lemmaRef` is set, never `@ana` without `@lemmaRef`.

```
for every <w> with an @lemmaRef to lemma L:
    |senses(L)| == 1 → @ana = lexicon.xml#lemma_N_sense_M (auto-assign)
    |senses(L)| >  1 → pending TSV with the candidate senses
    |senses(L)| == 0 → skip + editorial flag (sense-less lemma, usually a backfill stub)

@corresp resolution (once @ana is set):
    types = variants.xml lookup of the word form  ∩  type list in the @ana of the sense
    exact form first (#768): if some of these types have exactly the word's spelling
        (lower-cased, BRE also folded), only they count, otherwise all of them
    exactly 1 hit → @corresp = variants.xml#type_K
    0 hits → the form is missing from variants.xml → editorial list; >1 → manual review
```

Candidate senses are presented to the LLM as `sense_id :: concept label DE (EN)` (the labels via `<sense>` → `<ptr target="concepts.xml#…">` → `catDesc/term`). Resolution is either bulk (one sense per lemma where the context of the work forces it, e.g. „bruoder" always meaning a blood relative in the Old Testament) or per instance; `abstain` is a legitimate decision and stays unannotated. **Reference value:** the majority-sense baseline over the annotated corpus was 66.7 % on 2026-04-24 (accuracy weighted by the WZB tokens pending then, `wzb-sense-baseline.py`, table in `ingest/wzb/phase3/wzb-sense-majority-baseline.tsv`); a full pre-registered evaluation protocol (stratification, metrics, blind review) sits in the git history of the feature doc for #34 and in `publications/BLOG-POST-WZB-PIPELINE.md`.

### Backward sync and registration (the mandatory closing steps)

1. **`lexicon.xml` backfill (MANDATORY, [CONTRACTS F.3](CONTRACTS.md#f-authority-source-rules)):** every pipeline minting new lemma or sense ids has to add them to `lexicon.xml` atomically (reference implementation: `scripts/sync/backfill-lexicon.py`, #115). Lemma stubs (form plus POS) can be generated from the corpus; the sense-to-concept assignment is curatorial (F.2, the team). The WZB pipeline was forward-only, and the result was 977 dangling refs, whose category A share was closed by a stub backfill on 2026-07-02 (#115, [ADR-015](DECISIONS.md#adr-015-authority-source-model-the-corpus-leads-ingest-needs-a-backward-sync)). Do not repeat that.
2. **Registration:** a `works.xml` entry (`work_{SIGLE}`, title, genre `<ptr>`, author `@ref`, authority ids), the TEI file into `tei/<SIGLE>.tei.xml`, header sync.
   **A genre the source brings along goes into `works.xml`, not only into the header.** Index, search and genre filter read the genre through the work (`msIdentifier/@corresp` to the genre `<ptr>` there); the header's `classDecl/taxonomy[@xml:id="genres"]` is read only as a fallback by the reading view. So the genre is mapped onto `genres.xml` ids, written as `<ptr>` on the work, and the header's main categories repeat exactly those ids (broader genres may follow with `ana="parent"`). `scripts/audit/check-header-genres.py --check` holds every header against its work in `data-integrity.yml` (#495).
3. **Derived layer:** `extract-variants.py --apply`, then the index rebuilds, then the version bump, then the tests. The binding step sequence is the [Data-Change-Lifecycle](#data-change-lifecycle) directly below.

### Coverage reference values and QA

| Corpus | Language stage | `@lemmaRef` | `@pos` | `@ana` |
|---|---|---|---|---|
| WZB (149,148 tokens, actual 2026-04-15) | MHG | 95.3 % | 95.3 % | 95.2 % |
| ARI (expected) | ENHG | ≥85 % | ≥90 % | – |

100 % is not the goal: the deferred long tail (hapaxes, rare proper names, Latin inflections) is an accepted and documented gap. Automatic checks after every phase: every `@lemmaRef` target id exists (after the backfill; the detector is `check-authority-cross-refs.py`), `@pos` is in the tagset, there is no `@ana` without a `@lemmaRef`, and `build-corpus-index.py` runs over the new text as a smoke test.

---

## Data-Change-Lifecycle

> This is an **active project with ongoing ingest** (see [INDEX.md → Current Phase](INDEX.md#current-phase)). The reader reads TEI live (`tei/<SIG>.tei.xml`) and shows edits immediately, BUT search, lemma counts and every index-backed feature are served from the pre-built `data/*.json.gz`. A data change is only „live" once the derived layer has been rebuilt, versioned and committed. These checklists are the binding step sequence; they replace the rebuild notes formerly scattered across several docs.

Legend for the status column: **CI** means automated (GitHub Actions) · **script** means a guard built into the script · **manual** means documented but not enforced.

**Since #125 (2026-06-12):** the index builds are deterministic (no `generatedAt`, a sorted glob, gzip without mtime), so a no-op rebuild from an unchanged source state produces **no diff** any more, which makes „rebuilding just to be safe" free. The CI gate `data-integrity.yml` rebuilds variants.xml, both indexes, the static JSON API (#45) and the concept-help download (#498) on every data PR and compares the content (decompressed for the indexes) against the committed state: forgotten rebuilds (steps 4 to 8) block the merge.

**Basic principles for the lifecycle** (an excerpt; the complete rules F.1 to F.3 are normative in [CONTRACTS.md → Authority Source Rules](CONTRACTS.md#f-authority-source-rules)):

1. **The corpus leads, the authority files follow.** `lexicon.xml` and `variants.xml` are derived indexes of the corpus annotation. If a `<w>` carries a `@lemmaRef` or `@ana` missing there, the corpus annotation is authoritative and the authority file has to be brought in line, never the other way round. (The single exception: an obvious typo in the corpus is corrected in the corpus.)
2. **Manual edits count exactly like an ingest.** This step sequence applies to EVERY corpus change, not only to a scripted ingest: a `@pos` corrected by hand, a newly set `@lemmaRef` or a variant annotation as well. The corpus is edited manually all the time (corrections, not just additions), and every such change triggers the same duty to follow up.

### Which steps apply to my change? (routing)

The two checklists below describe the **maximum case**. Not every change needs every step, and one single question decides: does the build read the changed place at all?

**What the six builds read:**

- `build-corpus-index.py` reads from `tei/` the file name and four header statements (the sigle from `idno[@type="sigle"]`, title, author including `@ref`, `msIdentifier/@corresp`), plus every `<w @lemmaRef>` with non-empty text inside `<body>` including document order, plus the `<l>` boundaries. Everything else in the TEI is invisible to it, in particular `@pos` and `@ana` as well as `<div>`, `<lg>`, `<pb>` and `<cb>`. XPaths: [Build Script XPath Reference](#build-script-xpath-reference).
- `extract-variants.py` reads from `tei/` only those `<w>` carrying **both** a `@lemmaRef` and a `@corresp="variants.xml#type_N"`, and from those the lemma id, the type id, the wording and (since #378) the number of such tokens per type, which it writes as `form/@n`. Plus the number of corpus files, which stands in the header of `variants.xml`. It also reads `sense/@ana` in `lexicon.xml`, and with `--apply` writes it too (step 5): it removes orphaned types and (since #753) adds every type that a `<w>` with `@ana` on the sense carries in `@corresp`, taken from the same corpus pass and without needing a `@lemmaRef`; it never removes a type that `variants.xml` still carries, even if no token attests it. `--check` measures that gap without writing anything. Of the six builds, it is the only one that can alter `lexicon.xml` after a `tei/` change.
- `build-authority-index.py` reads `authority-files/` (the seven indexed files including `variants.xml`; since #270 also `contributors.xml`, but only to resolve the authors of curated statements to names, which it writes as `sense.commentRespName`, `sense.definitionRespName` and `origin.respName`) and two files outside it: since #378 `data/corpus-index.json.gz`, for `lemma.noCorpus` only, and since #462 `data/lemma-pos.json.gz`. It does not read `tei/`; the part-of-speech counts behind `lemma.pos` and `lemma.posAll` come from `data/lemma-pos.json.gz` (#462, next entry), which it requires and aborts without. A missing, versionless or stale corpus index aborts it; the order corpus index, then authority index, is therefore binding. Unlike the corpus index, here the file decides rather than the element: any change of substance in one of the seven files requires the rebuild. Which markup ends up in the index is in the [Build Script XPath Reference](#build-script-xpath-reference).
- `build-lemma-pos.py` (#462) reads from `tei/` only `@lemmaRef` and `@pos` of every `<w>` inside `<body>` (regular expression, no parsing; about 12 s on 4 processes, measured on 2026-10-12) and writes `data/lemma-pos.json.gz`: per lemma, how many tokens carry each part of its `@pos` (compound tags such as `NOM ADJ` are split, every distinct part counts once per token, a token with several lemmata counts for each, a token without `@pos` counts nowhere). It is deterministic, so `--check` can rebuild in memory and compare with the committed file, which is what the CI step does. It exists so that the authority build stays decoupled from `tei/` (G3 of the run plan of 2026-10-10).
- `build-api.py` reads the two built `data/*.json.gz` exclusively, neither `tei/` nor `authority-files/`.
- `build-begriffshilfe.py` (#498) reads `authority-files/concepts.xml` and `authority-files/lexicon.xml` (senses with their concept pointers) and from `tei/` only `w/@ana`, by regular expression, to count the attestations per sense. It does not read the two built indexes. Its output `assets/downloads/mhdbdb-begriffshilfe.md` is deterministic (no date, no commit, LF), so the CI gate can compare it byte for byte. Because it reads `w/@ana`, a pure `@ana` change is the one corpus change below that needs a rebuild but no index rebuild and no version bump.

**Routing by type of change:**

| Changed | Steps needed | Build time |
|---|---|---|
| `tei/`: `@pos` on a `<w>` without `@lemmaRef` (it counts nowhere, see the next row); `<note>` in the header, the encoding description, `<respStmt>`; `<div>`, `<lg>`, `<pb>`, `<cb>`, comments, indentation outside `<w>`. Condition: the sequence of `<w>` and the `<l>` boundaries stay unchanged | no rebuild, and therefore no version bump either. What remains is step 2 (schema) and step 9 (cross-ref audit), then commit and push | 0 s |
| `tei/`: `@pos` on a `<w>` carrying a `@lemmaRef` (#462). Condition: the sequence of `<w>` and the `<l>` boundaries stay unchanged | step 5b (`build-lemma-pos.py`), then step 6 (authority index) and step 7 (API), plus step 2 and step 9. The corpus index does not change, so no corpus bump; the authority index gets its bump only if the rebuild shows a diff, which it does as soon as a lemma with several lexicon parts of speech changes its count order or its most frequent part | about 12 s plus about 17 s |
| `tei/`: `@ana` on `<w>`. Condition: the sequence of `<w>` and the `<l>` boundaries stay unchanged | step 5 (`extract-variants.py --apply`: a `<w>` that also carries `@corresp` brings its type into `sense/@ana` of `lexicon.xml`, #753; the four CoReMA books added 1,417 types on 2026-12-21, #139) and step 8 (`build-begriffshilfe.py`, which counts the attestations per sense from `w/@ana`), plus step 2 (schema) and step 9 (cross-ref audit), then commit and push, staging `authority-files/lexicon.xml` and `assets/downloads/mhdbdb-begriffshilfe.md` too. No index rebuild and no version bump: neither index reads `w/@ana` or `sense/@ana` | about 23 s plus about 25 s |
| `tei/`: `<l>` boundaries moved, or one of the four header statements changed. No `<w>` added, removed, or changed in wording, `@lemmaRef` or `@corresp` | the corpus checklist without steps 5, 6 and 8 | about 50 s |
| `tei/`: `@corresp` on `<w>` only (added, removed or retargeted). Condition: the sequence of `<w>`, their wording, `@lemmaRef` and the `<l>` boundaries stay unchanged | step 5 (`extract-variants.py --apply`: `@corresp` is what it reads, including the token counts `form/@n`), then step 6 (authority index) and step 7 (API), plus step 2 and step 9. `build-corpus-index.py` does not read `w/@corresp`, so step 4 and the corpus bump (step 3) are dropped; the authority index gets its bump only if the rebuild shows a diff (see "What `@n` costs" below) | about 23 s plus about 17 s |
| `tei/`: the stock of `<w>`, their wording or `@lemmaRef` touched; a file added or removed | the corpus checklist in full (step 8 included: the attestation counts of the Begriffshilfe move with the stock of `<w>`) | about 85 s plus about 25 s |
| `authority-files/contributors.xml` | the authority checklist except steps 1 and 5, and step 2 (the bump) only if the rebuild shows a diff: since #270 the authority index carries the name of every person a curated statement's `@resp` points at (`sense.commentRespName`, `sense.definitionRespName`, `origin.respName`). A change that touches none of those names leaves the index unchanged, the rebuild shows an empty diff, and then no bump is set (no bump without a change of content, see below). One more follow-up step: `python scripts/build-publikationen.py --offline`, because the filter of the Publikationen page assigns entries to team members by the names in this file (`--check` runs in `no-cdn-check.yml`, which now also triggers on this file) | about 17 s |
| `authority-files/lexicon.xml` or `authority-files/concepts.xml` | the authority checklist in full except step 1, step 5 included: the Begriffshilfe exports `concepts.xml` and counts senses from `lexicon.xml` | about 17 s plus about 25 s |
| One of the other indexed `authority-files/` (not `works.xml`, `lexicon.xml`, `concepts.xml`) | the authority checklist except steps 1 and 5 | about 17 s |
| `authority-files/works.xml` | the authority checklist in full except step 5 (`build-begriffshilfe.py` does not read `works.xml`) | about 17 s plus the Zotero run |

The version bump (corpus checklist step 3, authority checklist step 2) is dropped for every index the row does not rebuild, and for the authority index in the `@pos`, `@corresp` and `contributors.xml` rows when its rebuild shows no diff. Otherwise, as soon as an index is rebuilt, it is mandatory, because the browser invalidates its 30-day cache through the version number alone (#94). Since #154 `scripts/audit/check-index-version-bump.py` catches the forgotten bump: it compares the decompressed index content against the diff base and runs in `data-integrity.yml` deliberately **before** the rebuild step. One gap remains: without a determinable diff base (`workflow_dispatch`, a force push) the workflow skips the gate with a `notice`. The version statements in TEI-MODEL.md §11 and INDEX.md are covered by `check-index-versions.py`.

The converse also holds: do not set a bump without a change of content. It forces every returning person to reload the index although nothing changed, and no CI notices.

**A version number is a resource two open branches can claim at the same time, and nothing notices.** Before you bump, look at the open pull requests and take the next number above the highest one already claimed there. Neither gate covers this: `check-index-versions.py` checks that the five places agree **within one working state**, and the #154 bump gate checks only that a bump happened at all. Both are green on both sides of a collision. It happened on 2026-09-10: #363 was merged with corpus 4.2.14 and authority 1.9.4 while the open PR #416 had claimed exactly those two numbers in its rebase of 2026-09-09. Cost, measured with `git merge-tree`: eight conflicting files in the older PR, all of them the derived layer plus the version literals (`api/index.json`, `api/lemmata/index.json`, `corpus-loader.js`, both `data/*.json.gz`, `docs/INDEX.md`, `docs/TEI-MODEL.md`, both build scripts), and a renumber plus a full rebuild on someone else's branch. The source data merged cleanly, `lexicon.xml` included, because the two changes sat in different lemmata. The cheap version of the rule: `gh pr list` (or `list_pull_requests`) and one `grep` for `'version':` in the open heads, before the bump and not after.

Individual times, measured on 2026-07-31 over 667 corpus files on a Windows laptop with 16 cores, using the default of 8 parallel processes set in #284: `build-corpus-index.py` 46 s, `extract-variants.py --apply` 23 s, `build-authority-index.py` 12 s, `build-api.py` 4 s. Sequentially (`--jobs 1`) it was 184 s, 97 s, 12 s and 4 s, so 297 s in total instead of 85 s. On machines with fewer cores the value lies in between, the default being `min(8, cpu_count)`. Orders of magnitude for planning, not a guarantee. `build-begriffshilfe.py` (single-process pass over all 667 files) took 18 s on 2026-09-29 on the same laptop (second run, files cached); the tables above say about 25 s as a planning value.

A rebuild may be dropped, an inspection may not: `<div>`, `<lg>`, `<pb>` and `<cb>` are invisible to the indexes but not to the **reading view** (which renders chapter `<div>`, stanzas and page breaks, see #17/#101). Whoever changes something there looks at the text in the reader, even if the table says 0 s. The same holds for `@n`: the margin numbers and the `?verse=` deep links resolve directly against it (`data-n` in `tei-text-reader.js`). A renumbering therefore silently retargets every link already shared, at 0 s build time and without a CI signal.

**Two peculiarities of `variants.xml`** that can make the diff larger than expected, neither of them an error: a corpus file added or removed changes the file even if it contains not a single variant-bearing `<w>` (the file count sits in the header). And per type id the most frequent form in the **entire** corpus decides, so an intervention in one text can rewrite entries attested only in other texts.

**When in doubt, build.** Since #125 a rebuild from an unchanged source state produces no diff. Overestimating therefore costs waiting time only, underestimating produces silent drift. The table saves time where the case is clear, it does not replace building in a borderline case.

Whether step 5 is needed can be measured instead of guessed: run `extract-variants.py` **without** `--apply` and read the five semantic counters in its output (`added`, `removed`, `form text changed`, `lemma assignment changed`, `token count n changed`). All five at 0 means step 5 can be dropped (and nothing more: the counters see only `<w>` carrying both `@lemmaRef` and `@corresp`, so steps 5b, 6 and 8 still follow the table), provided no corpus file was added or removed: the file count in the header is the sixth condition and does not show up in the counters. The dry run costs the same scan, does not touch `variants.xml` and drops its result as `authority-files/variants.regen.xml`, which must not be committed. Do not decide via `--apply` plus `git status`: the script itself warns against that fallacy at this point, because a byte diff can also come from lxml serialization drift (the local version against the pin in `requirements.txt`) without anything having changed in substance.

**What `@n` costs (#378).** Since `variants.xml` carries the token count per form, every corpus change that adds, removes or re-annotates a `<w>` carrying `@corresp` also changes `variants.xml`: one `<form>` line per type id touched, plus the `<date>` line. Measured on 2026-10-02 by removing one `@corresp` each in three files: 3 lines (`token count n changed: 3`), the other four counters 0. A change that moves k annotated tokens therefore touches at most k lines, and an ingest of a new text touches as many lines as it has distinct types. The first regeneration after `@n` was introduced rewrote all 256,497 `<form>` lines (plus the date line), which is the bulk of the 1.9.18 diff and not a content change. Whether the **authority index** changes is a separate question: only if the new counts change the rank or the set of candidates of an ambiguous form, or a lemma gains its first or loses its last corpus attestation (`noCorpus`); otherwise the rebuild shows an empty diff and no bump is set.

**The flip gate (#378, ADR-021).** `scripts/audit/check-variants-flips.py --base <rev>` compares `variants` of the committed authority index with the diff base and fails on every form that now points at another lemma, because a single re-annotation can do that unseen (#367: one token gave `lemma_7338` the form `woren` against 111 verb attestations). A flip that is wanted (the ranking by Vorschrift B moved because a count moved) is acknowledged in `scripts/audit/variants-flips-ack.json`: `from` and `to` are the two index versions, `flips` the exact number, `reason` a sentence. The acknowledgement covers that one version pair only and expires with the next bump; the file is git-ignored like the other audit JSONs, so it is added with `git add -f`. The same gate checks that `variants[form]` equals the first entry of `variantCandidates[form]`. It runs in `data-integrity.yml` before the index rebuild, next to the bump gate. It reads two gzipped indexes and writes nothing.

### When `tei/` changes (scripted ingest, a new text OR a manual correction)

| # | Step | Breaks if forgotten | Status |
|---|---------|----------------------|--------|
| 1 | UTF-8, namespace `http://www.tei-c.org/ns/1.0`; position-bearing annotation on `<w @lemmaRef>` (only those count for positions) | the word is invisible to search, highlight positions are wrong | manual |
| 2 | Schema: `python scripts/audit/validate-corpus.py --sample <SIG>` | invalid TEI; `data-integrity.yml` catches it on PR/push | CI |
| 3 | Bump the version (the `'version'` dict literal in `build-*-index.py` plus `corpus-loader.js`), then `python scripts/audit/check-index-versions.py` | returning users keep the 30-day IndexedDB cache with the old index (#47.3/#94) | CI (consistency plus the #154 bump gate, see the routing section) |
| 4 | Corpus index: `python scripts/build-corpus-index.py` (the pre-flight aborts on a dirty tree, otherwise `--allow-dirty`) | search, hit counts, proximity, verse position and the playground analyses go stale; a new text is missing entirely | CI (freshness gate in data-integrity.yml) |
| 5 | **For new or vanished forms, and for every added, removed or re-annotated `<w>` carrying `@corresp` (it changes `form/@n`, #378):** `python scripts/sync/extract-variants.py --apply` (`variants.xml` is corpus-derived). The same run removes every `#type_N` from `sense/@ana` in `lexicon.xml` whose type the new `variants.xml` no longer carries, so a type that drops out takes its lexicon pointers with it. Since #753 it also adds to `sense/@ana` every type that a token pointing at the sense carries (K without L), sorted like the existing lists; whoever moves attestations between senses or adds a sense therefore needs this step too, because Phase 3 of the ingest scripts resolves `@corresp` through that list. `--check` writes nothing and exits 1 while K without L is not empty | new word forms do not resolve to their lemma (stage 2 resolution); the lemma page chips are incomplete; `sense/@ana` points at types that do not exist or lacks attested ones (no build reads it, so nothing else notices; Phase 3 of the ingest sets no `@corresp` for the missing ones) | CI (freshness gate on `variants.xml` and `lexicon.xml`, red on both directions; the cross-ref audit requires 0 orphaned tokens) |
| 5b | `python scripts/build-lemma-pos.py` (about 12 s; **for every added, removed or re-annotated `<w>` carrying a `@lemmaRef` and for every `@pos` change on such a `<w>`**, #462; it reads `@lemmaRef` and `@pos`, not the indexes, so its place among steps 4 to 5 is free but it has to precede step 6) | `lemma.pos` and `posAll` in the authority index count an outdated corpus; step 6 aborts on a missing file but cannot see a stale one | CI (freshness step in data-integrity.yml, `build-lemma-pos.py --check`) |
| 6 | After steps 5 and 5b: `python scripts/build-authority-index.py` (its pre-flight aborts on uncommitted changes under `authority-files/`, which step 5 usually leaves, so locally `--allow-dirty`) | the variant map in the index stays stale | CI (freshness gate) |
| 7 | Regenerate the API: `python scripts/build-api.py` (it reads both `data/*.json.gz`, hence after steps 4 and 6; the freshly built, still uncommitted indexes require `--allow-dirty` locally) | the static JSON API under `api/` serves stale or orphaned records | CI (freshness gate in data-integrity.yml) |
| 8 | Regenerate the Begriffshilfe: `python scripts/build-begriffshilfe.py` (about 25 s; it reads `concepts.xml`, the `sense/ptr` of `lexicon.xml` and `w/@ana`, not the indexes and not `variants.xml`, so its place in the order is free) | the downloadable concept help under `assets/downloads/` carries stale attestation counts or lemmata | CI (freshness gate in data-integrity.yml) |
| 9 | Cross-ref audit: `python scripts/audit/check-authority-cross-refs.py --check` | dangling refs (lemma or variant not found, empty panels) | CI (in `data-integrity.yml`) |
| 10 | `python scripts/validate-indices.py` plus `npm test` (needs no permission, see AGENTS.md) | structural index or frontend regression | `validate-indices.py` in CI (`data-integrity.yml`, since #653); `npm test` manual, plus nightly against `main` (`nightly-tests.yml`) |
| 11 | Commit **the TEI, the built `data/*.json.gz`, `api/`, `assets/downloads/mhdbdb-begriffshilfe.md` and the bumps together**, staging files by name (never `git add -A`, the working dir is shared) | production serves a stale search or an old cache | manual |
| 12 | Push to main, GitHub Pages deploys statically (~2 to 5 min, no Pages build) | it never reaches production; what is committed is what ships | CI (auto deploy) |

### When `authority-files/` changes

| # | Step | Breaks if forgotten | Status |
|---|---------|----------------------|--------|
| 1 | (`works.xml` only) `enhance_works_with_zotero.py` plus `sync_tei_headers.py --works` (with `--dry-run` first) | editor and bibliography plus headers go stale (only WorksSyncer is implemented, persons/genres/concepts are TODO stubs) | manual |
| 2 | Bump the version (`build-authority-index.py` plus `corpus-loader.js`) plus `check-index-versions.py` | a stale cache for up to 30 days | CI (consistency plus the #154 bump gate, see the routing section) |
| 3 | **Authority index: `python scripts/build-authority-index.py`** (the frontend reads ONLY the index, never the XML) | every authority change stays invisible until rebuild and commit (this is how the lexicon/variants drift went unnoticed) | CI (freshness gate in data-integrity.yml) |
| 4 | Regenerate the API: `python scripts/build-api.py` (after step 3; the freshly built, still uncommitted index requires `--allow-dirty` locally) | the static JSON API under `api/` serves stale authority records | CI (freshness gate in data-integrity.yml) |
| 5 | Regenerate the Begriffshilfe: `python scripts/build-begriffshilfe.py` (only for `concepts.xml` or `lexicon.xml`; about 25 s; it reads both files plus `w/@ana` in the corpus, not the indexes) | the downloadable concept help under `assets/downloads/` serves a stale concept system or stale sense counts | CI (freshness gate in data-integrity.yml) |
| 6 | Cross-ref audit `--check` plus schema `validate-corpus.py --fail-fast` | dangling refs or invalid XML | CI |
| 7 | Commit the built `data/authority-index.json.gz`, `api/`, `assets/downloads/mhdbdb-begriffshilfe.md` (if step 5 applied) and the bumps, by name | production serves the old index | manual |

**Decoupling:** a pure `authority-files/` change needs **no** corpus index rebuild (`build-corpus-index.py` does not read `authority-files/`). A pure `tei/` change needs the authority rebuild only if it forces a regeneration of `variants.xml` (step 5 into step 6): new or vanished forms, or since #378 any change of the token count `@n` of a type (the rebuild then often shows an empty index diff, and no bump is set), or since #462 if `data/lemma-pos.json.gz` changes (step 5b): a re-annotated `@lemmaRef` or `@pos` moves a count, and it shows in the authority index as soon as a lemma with several lexicon parts of speech changes its order. Which steps drop out in a given case is in the [routing table](#which-steps-apply-to-my-change-routing) above.

**Open gap (no trigger):** the curatorial remainder of the `lexicon.xml` backfill (395 dangling refs across 108 ids: category B is the sense-to-concept assignment on existing lemmata, category C is typos and homographs needing a corpus correction; #44/#115). **Cause:** the ingest pipelines (WZB phases 1b to 3, 2026-04/05) were pure forward pipelines without a lexicon follow-up; the automatable category A share (125 missing `<entry>`, 581 refs) was closed as stubs on 2026-07-02 via `scripts/sync/backfill-lexicon.py` (orth is the dominant corpus form, senses without a concept `<ptr>`, so the review of base form and concept stays curatorial). This is **not** a Salzburg re-export problem (the repository is the master) but a missing backward synchronization. Lemma stubs (form plus POS) can be generated from the corpus; the **sense-to-concept assignment is curatorial** (the team assigns the concept, it cannot be reconstructed from the corpus). Until the backfill lands, the cross-ref CI tolerates the legacy stock through an id-set ratchet (the committed `scripts/audit/lexicon-baseline.json`, #152): refs outside `lexicon.xml` break the build immediately, and so does every dangling lexicon id outside the baseline (even with a compensating backfill in the same PR); once a backfill has landed, run `--update-baseline` and commit the file diff along. `scripts/audit/check-lexicon-senses.py` detects sense-less lemmata locally. For the consequence for future ingests see [DECISIONS.md → ADR-015](DECISIONS.md#adr-015-authority-source-model-the-corpus-leads-ingest-needs-a-backward-sync).

---

For technical implementation, see [ARCHITECTURE.md](ARCHITECTURE.md).
For architecture decisions, see [DECISIONS.md](DECISIONS.md).
