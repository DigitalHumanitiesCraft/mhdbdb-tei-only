# MHDBDB TEI Target Model

Defines the normative TEI encoding for all texts in the MHDBDB corpus. New texts **must** conform to this model. Existing texts are migrated incrementally.

> **Audience:** This file is a technical reference specification, written primarily for development and automated tooling (precise, machine-oriented). A general introduction is offered by the help pages of the website, for example [Daten & Downloads](https://dhcraft.org/mhdbdb-tei-only/hilfe-daten.html) and [Eigene Texte beitragen](https://dhcraft.org/mhdbdb-tei-only/hilfe-daten-beitragen.html).

**Issue:** #32 (TEI schema)
**Schema:** `schema/mhdbdb.rnc` (RELAX NG compact, source of truth) + `schema/mhdbdb.rng` (generated via `trang`)
**Validated against:** TEI P5 version 4.11.0 (`tei_all.rng`, 18 Feb 2026)
**Maximal example:** `schema/examples/corpus.example.tei.xml` (validated against tei_all.rng)

---

## 1. Document Skeleton

Every TEI file follows this structure:

```xml
<?xml version='1.0' encoding='UTF-8'?>
<TEI xmlns="http://www.tei-c.org/ns/1.0" xml:id="{SIGLE}">
  <teiHeader>
    <!-- Section 2: Header -->
  </teiHeader>
  <text>
    <body>
      <!-- Section 3: Body (genre-specific) -->
    </body>
  </text>
</TEI>
```

**Rules:**
- Namespace: `http://www.tei-c.org/ns/1.0` (always)
- Encoding: UTF-8 (always)
- `@xml:id` on `<TEI>`: the text sigle (e.g., `ABG`, `WUT`, `SUB1`)
- Sigle format: uppercase letters + optional digits, no spaces

---

## 2. Header Template (`<teiHeader>`)

The header is already largely standardized across the corpus. This section documents the canonical structure.

### 2.1 `<fileDesc>`

```xml
<fileDesc>
  <titleStmt>
    <title xml:lang="de">{work title}</title>
    <author ref="#person_{id}">{author name}</author>
    <respStmt>
      <resp>digitale Zusammenführung, Annotation und semantische Klassifikation</resp>
      <orgName ref="contributors.xml#mhdbdb-team">MHDBDB-Team (vollständige Liste in contributors.xml)</orgName>
    </respStmt>
  </titleStmt>

  <publicationStmt>
    <!-- standard block: MHDBDB/Uni Salzburg, CC BY-NC-SA 4.0 -->
    <!-- largely identical; <availability> varies, see "Restricted availability" below -->
  </publicationStmt>

  <sourceDesc>
    <msDesc>
      <msIdentifier corresp="works.xml#work_{id}">
        <idno type="sigle">{SIGLE}</idno>
        <idno type="handschriftencensus">{HC no.}</idno>  <!-- optional, 356 texts (2026-12-18) -->
        <idno type="GND">{GND no.}</idno>                 <!-- optional, 218 texts (2026-12-18) -->
        <idno type="wikidata">{Q no.}</idno>              <!-- optional, 132 texts (2026-12-18), work level -->
        <idno type="mwb-sigle">{MWB short sigle}</idno>   <!-- optional, 19 texts -->
        <msName xml:lang="de">{work title}</msName>
      </msIdentifier>
      <additional>
        <listBibl>
          <!-- primary edition as <biblStruct> -->
          <biblStruct type="{book|bookSection}" xml:id="{SIGLE}_{SIGLE}"
                      corresp="{Zotero URI}" key="{SIGLE}">
            <!-- monogr or analytic+monogr -->
          </biblStruct>

          <!-- optional: digital intermediary -->
          <bibl type="digitalIntermediary" xml:id="{SIGLE}_etext_{name}"
                corresp="#{SIGLE}_{SIGLE}">
            <title>Elektronische Zwischenstufe ({Beschreibung})</title>
            <note type="provenance">...</note>
            <note type="fidelity">...</note>
          </bibl>
        </listBibl>
      </additional>
    </msDesc>
  </sourceDesc>
</fileDesc>
```

**Rules:**
- `<author ref>` points at the `<person>` entry in the same document (`profileDesc`), which in turn points at `persons.xml` via `@corresp`. One exception since #452: an author with `@ana="rejected"` is not a participant of the text and has no `<person>` entry there (CR: `#person_227` points nowhere inside the file, by design; `check-author-refs.py` skips it). An adapter (`@role`) keeps its entry
- `titleStmt/author` may repeat, and it may carry `@ana` (`disputed`, `uncertain`, `rejected`; none = accepted) and `@role="adapter"` (#452). The index takes as `text.author` the first author that is neither an adapter nor rejected. The evidence for a status is not copied into the header: it lives in the `<note type="attribution">` of the work in `works.xml` ([TEI-MODEL-AUTH-FILES.md §3.4](TEI-MODEL-AUTH-FILES.md#34-worksxml-register-of-works)). Three headers carry the attributes (CR rejected, BAX adapter, RHB disputed); HOF and VDH carry Stricker first and Anonym second, both without attributes
- `<msIdentifier corresp>` points at `works.xml` via fragment ID (`works.xml#work_{id}`)
- the primary edition is a `<biblStruct>` with a Zotero `corresp`; the exceptions are the 21 Weingrüße witnesses (`BRE_*`, #147), transcriptions from the Brevitas wiki, and the four CoReMA books (`COR_*`, #139), transcriptions from the CoReMA edition in GAMS, whose headers carry only the `<bibl type="digitalIntermediary">` (667 of 692 headers with a `<biblStruct>` on 2026-12-17). Since that `bibl` has no edition to point at, it carries no `@corresp` (decided 2026-12-01 in #147). The wiki page it cites is its own `<ref>`
- digital intermediaries as `<bibl type="digitalIntermediary">` (ADR-012)

**Excerpt texts (#134):** if the corpus text is a defined excerpt from a larger work (for example AK = "Buch von Akkon" inside the Steirische Reimchronik), the primary edition additionally carries `<biblScope unit="verse">{from}–{to}</biblScope>` in the `<imprint>` plus, optionally, `<note type="context">{contextual relation}</note>` on the `<biblStruct>`. The `unit="verse"` is the machine-readable excerpt signal: the reader then shows a banner plus "Ausschnitt" metadata (excerpt title from `<analytic>/<title>`). An `<analytic>` title alone marks NO excerpt: most headers carry one for ordinary edition data.

**Replaced texts (#139):** a text that a better witness replaces stays in `tei/` but no longer counts as corpus. Its header carries `<ref type="replacedBy" target="{SIGLE}.tei.xml">` at the end of `<publicationStmt>`, with a sentence saying why. The same pair stands in `ERSETZT` in `scripts/corpus_files.py`, which every build reads; `build-corpus-index.py` aborts when the two differ. The text then appears in no search, count, variant list or API index. `validate-corpus.py`, the cross-reference audit and the header synchronisation still cover it. The reading view opens it from an old link and shows a banner with a link to the successor. The only case is `GSP`, replaced by `COR_M11`, the CoReMA transcription of the same manuscript (chsteiner, 2026-12-21). To add one: header, `ERSETZT`, then the corpus checklist in [DATA-MODEL.md → Data-Change-Lifecycle](DATA-MODEL.md#data-change-lifecycle); types that only this text attested leave `variants.xml`, so their `@corresp` in the replaced file has to go as well.

**Restricted availability and `no-print` (#267):** the `<availability>` inside `<publicationStmt>` is not identical everywhere. Nine headers (HUB1, HUB2, MAI, MML, MRL, MRS, MSB1, NEI, RLS) carry `<availability status="restricted">`, a licence paragraph saying that "eine vollständige Fassung der Edition inkl. Apparat" cannot be offered, and `<ab type="display" n="no-print"/>`. The marker means: **the full text is offered for reading, but no printable or PDF version is generated from it**, so that the site does not replace buying the edition (KZW, 2026-09-10 in #267). That is a project decision, not a legal necessity; the legal basis for offering these texts at all is in [RESEARCH.md → Corpus Scope and Rights Basis](RESEARCH.md#corpus-scope-and-rights-basis). Nothing evaluates the marker today, because neither the site nor the reading view produces a print version (the only `@media print` rules sit in internal review pages); whoever builds a print or PDF export has to read it. Until 2026-09-23 the marker was called `excerpt-only`, which said the opposite of what the site does, and stood on ten texts: FR3 was released from the restriction on 2026-09-10 (the protection period of its edition has expired) and now carries the standard `<availability>`.

### 2.1bis Editor attribution and credits

Attribution of the people who worked on the MHDBDB runs centrally through `authority-files/contributors.xml` (see [`TEI-MODEL-AUTH-FILES.md`](TEI-MODEL-AUTH-FILES.md) §3.8). The corpus headers reference that register via `@ref`; the header spells out by name only what varies per file or has to be directly visible to readers.

**What goes where:**

| Information | Place in the header | Pattern |
|-------------|-----------------|--------|
| collective team attribution | `<titleStmt>/<respStmt>` | `<orgName ref="contributors.xml#mhdbdb-team">` |
| founders + coordinator (always the same, in every file since 2026-10-05; 692 of 692 on 2026-12-17) | `<publicationStmt>/<authority>` | `<persName role="founder\|coordinator" ref="contributors.xml#contrib_00X">` |
| prominent lead editor (only for JT/PUC/TKA/TKR/VTC) | second `<titleStmt>/<respStmt>` | `<name role="lead-editor" ref="contributors.xml#contrib_00X">` |
| a named contribution that is *not* a lead editorship (only WZB) | second `<titleStmt>/<respStmt>` | `<name ref="contributors.xml#contrib_00X">`, no `@role` |

Among contributors registered in `contributors.xml` the last row is unique and deliberate, not an omission (#315): WZB names Julia Hintersteiner for lemmatisation, POS annotation and sense disambiguation. Her entry in `contributors.xml` keeps `role="lead-editor"`, because that describes her role in the editorial process; the header does not repeat it, because `@role` there would state the status of the *text*. She decided this herself as the WZB editor on 2026-08-26. The four CoReMA headers (`COR_*`, #139) name the external source team (Astrid Böhm, Helmut W. Klug) in further `<respStmt>` with a plain `<name>` without `@ref`, because external providers are not recorded in `contributors.xml` (§12).

**Example (ABG after the 2026-04-14 migration):**

```xml
<titleStmt>
  <title xml:lang="de">Von abgescheidenheit (Traktat)</title>
  <author ref="#person_445">Meister Eckhart</author>
  <respStmt>
    <resp>digitale Zusammenführung, Annotation und semantische Klassifikation</resp>
    <orgName ref="contributors.xml#mhdbdb-team">MHDBDB-Team (vollständige Liste in contributors.xml)</orgName>
  </respStmt>
</titleStmt>
<publicationStmt>
  <!-- ... -->
  <authority>
    <persName role="coordinator" ref="contributors.xml#contrib_003">
      <forename>Katharina</forename><surname>Zeppezauer-Wachauer</surname>
    </persName>
    <persName role="founder" ref="contributors.xml#contrib_001">
      <forename>Klaus M.</forename><surname>Schmidt</surname>
    </persName>
    <persName role="founder" ref="contributors.xml#contrib_002">
      <forename>Horst</forename><surname>Pütz</surname>
    </persName>
  </authority>
  <!-- ... -->
</publicationStmt>
```

**Additional pattern for lead editors** (currently TKR/TKA/VTC/PUC with Brom, JT with Woesner):

```xml
<titleStmt>
  <title>...</title>
  <author>...</author>
  <respStmt>
    <resp>digitale Zusammenführung, Annotation und semantische Klassifikation</resp>
    <orgName ref="contributors.xml#mhdbdb-team">...</orgName>
  </respStmt>
  <respStmt>
    <resp>Hauptbearbeitung</resp>
    <name role="lead-editor" ref="contributors.xml#contrib_004">Vlastimil Brom</name>
  </respStmt>
</titleStmt>
```

**Rules:**
- `<orgName>`/`<persName>`/`<name>` ALWAYS carry the attribution information through `@ref`, never through inline text alone, for everyone recorded in `contributors.xml`. The visible text is frozen, the canonical source is `contributors.xml`.
- `@ref` on `<orgName>` is meant for organization records in `contributors.xml` (MHDBDB team, Digital Humanities Craft). For the homepage of an organization, `contributors.xml` uses the TEI-P5-idiomatic pattern `<org><idno type="URL">https://...</idno></org>` instead of `@ref`.
- The `<resp>` of the lead-editor `<respStmt>` reads `Hauptbearbeitung` in all five headers that carry one (JT, PUC, TKA, TKR, VTC). It means the preparation of the digital text, whether it was made from a manuscript, a facsimile or a printed edition. It says nothing about who edited the source: that is the `<editor>` in the edition record of the `sourceDesc`. Where the text rests on someone else's printed edition, a different name stands there (Nyholm in JT, Jireček and Emler in VTC). In PUC, TKA and TKR the edition record names Vlastimil Brom as well, because he transcribed PUC from the manuscript facsimile and edited the printed source of TKA and TKR himself (#237).
- `<persName role>` inside the `<authority>` block may only carry the fixed roles from the authority schema: `"founder" | "coordinator" | "lead-editor" | "editor"`.
- The further editors who worked on the existing texts are listed only in `contributors.xml`, NOT inline in the respective corpus header, to keep the header lean.

### 2.1a `<monogr>` element order

The content model of `<monogr>` in tei_all places the title in two ways (a third branch, `authority, idno`, does not occur here). If `<author>` or `<editor>` comes before the title, `<idno>` and `<editor>` may follow the title in either order. If the title comes first, every `<idno>` has to precede the first `<author>` or `<editor>`: `title, idno, editor` is valid, `title, editor, idno` and `title, author, idno` are not (probe against `schema/tei_all.rng`, 2026-10-20). Most headers carry `title, idno, editor, imprint`. Phase A2 corrected the files that broke this order (§10); on 2026-10-20 none of the 679 `<monogr>` in the corpus does.

### 2.2 `<encodingDesc>`

```xml
<encodingDesc>
  <projectDesc>
    <!-- standard block: MHDBDB description DE + EN -->
  </projectDesc>
  <editorialDecl>
    <!-- standard block: explanation of the local file references DE + EN -->
    <normalization>
      <!-- per-text notes in German: extent of the edition used, degree of
           disambiguation, capitalization (present in all 667 headers on 2026-10-20; the 21
           Weingrüße headers of #147 carry none, 671 of 692 on 2026-12-21) -->
    </normalization>
  </editorialDecl>
  <classDecl>
    <taxonomy xml:id="genres">
      <bibl>Genreklassifikation gemäß der Textreihentypologie
        <ptr target="https://www.mhdbdb.sbg.ac.at/textreihen"/>
      </bibl>
      <category xml:id="genre_{hash}" ana="parent" corresp="genres.xml#genre_{hash}">
        <!-- parent genre with glosses DE/EN -->
      </category>
      <category xml:id="genre_{hash}" corresp="genres.xml#genre_{hash}">
        <!-- specific genre with glosses DE/EN -->
      </category>
    </taxonomy>
  </classDecl>
</encodingDesc>
```

### 2.3 `<profileDesc>`

```xml
<profileDesc>
  <langUsage>
    <language ident="gmh">Mittelhochdeutsch (ca. 1050-1350)</language>
    <language ident="la">Latein</language>  <!-- where present -->
  </langUsage>
  <particDesc>
    <listPerson>
      <person xml:id="person_{id}" corresp="persons.xml#person_{id}">
        <persName type="preferred">{author name}</persName>
        <idno type="GND">{GND no.}</idno>          <!-- optional -->
        <idno type="wikidata">{Q no.}</idno>        <!-- optional -->
        <note type="works">{work_id1},{work_id2}</note>
      </person>
    </listPerson>
  </particDesc>
</profileDesc>
```

### 2.4 `<revisionDesc>`

```xml
<revisionDesc>
  <change when="{YYYY-MM-DD}" who="#{editor-id}">{description}</change>
</revisionDesc>
```

---

## 3. Body Structure (genre-specific)

### 3.1 Verse texts (epic, lyric)

**Target structure:**

```xml
<body>
  <div type="section" n="1">           <!-- optional: book/section -->
    <lg type="stanza" n="1">
      <l n="1">
        <w xml:id="..." ...>wort</w>
        <w xml:id="..." ...>wort</w>
      </l>
      <l n="2">...</l>
    </lg>
    <lg type="stanza" n="2">...</lg>
  </div>
</body>
```

**Rules:**
- lines of verse as `<l>` with `@n`
- stanzas as `<lg>` with `@n`. Allowed `@type` values: `stanza`
- optional enclosing `<div>` for books/sections
- for songs: `<div type="song">` > `<lg type="stanza">` > `<l>`
- caesuras as `<caesura/>` inside `<l>` (optional; dated count in 6.5)

**Current state:** most verse texts have `<l>` without an `<lg>` wrapper. There is no open ticket for adding the wrappers (#30, which carried it, was closed on 2026-06-09).

### 3.2 Prose texts

**Target structure:**

```xml
<body>
  <div type="chapter" n="1">
    <head>
      <w xml:id="..." ...>Kapiteltitel</w>
    </head>
    <p>
      <lb n="1"/>
      <w xml:id="..." ...>wort</w>
      <w xml:id="..." ...>wort</w>
      <lb n="2"/>
      <w xml:id="..." ...>wort</w>
    </p>
  </div>
</body>
```

**Rules:**
- paragraphs as `<p>`
- line breaks as `<lb/>` (line beginning) with `@n`
- chapters/sections as `<div type="chapter">` with `<head>`
- `<l>` is reserved for verse texts, `<lb/>` for prose line breaks
- **exception WZB:** the Wenzelsbibel is prose but uses `<l>` as a sentence unit, with the manuscript line in `<lb/>`; it is the only corpus file carrying both (measured 2026-10-18: `grep -l "<lb[ />]" tei/*.tei.xml | xargs grep -l "<l[ >]"` returns `WZB.tei.xml` alone). So a script that counts verse lines counts an `<l>` only in a text without `<lb/>`; otherwise the WZB sentences count as verses (#554: hungerc 41 instead of 39 verse lines, `scripts/review/messen-554-zahlen.py`)
- the 18 prose texts of the existing corpus have been migrated (`<l>` → `<lb/>`, phase C2; re-measured 2026-09-02), see [Section 8.1](#81-l-vs-lb-in-prose-migration)

### 3.3 Recipe texts (cookbooks, medical texts)

**Target structure:**

```xml
<body>
  <div type="recipe" n="1">
    <head>
      <w xml:id="..." ...>Rezepttitel</w>
    </head>
    <p>
      <lb n="1"/>
      <w xml:id="..." ...>wort</w>
      <w xml:id="..." ...>wort</w>
    </p>
  </div>
  <div type="recipe" n="2">...</div>
</body>
```

**Rules:**
- every recipe as `<div type="recipe">` with `@n` (recipe number from the edition)
- recipe title as `<head>` inside the `<div>`
- running text in `<p>` with `<lb/>` for line breaks

### 3.4 Mixed texts

Texts with both verse and prose sections use nested `<div>` elements:

```xml
<body>
  <div type="section" n="1">
    <!-- prose section -->
    <p>...</p>
  </div>
  <div type="section" n="2">
    <!-- verse section -->
    <lg type="stanza" n="1">
      <l n="1">...</l>
    </lg>
  </div>
</body>
```

### 3.5 `div/@type` values (audit)

The old database export brought 15 distinct values, as 1:1 translations (Julia's TEI documentation, June 2024). After the consolidation the corpus carries 7 (see the table below).

For the full list of accepted values see the table "All div/@type decisions in full" below.

**Design decision: `song` stays broad, no differentiation into `spruch`/`leich`**

Middle High German lyric scholarship distinguishes between Lied, Spruch and Leich. The question was whether future ingests should differentiate more finely. Decision: **no.**

1. **Unstable in the discipline:** the triad Lied/Spruch/Leich is a modern scholarly categorization, not a medieval self-description. The boundaries are contested in German studies: texts move between forms, assignments depend on the state of research (Hugo von Montfort, for example, is "Lied" or "Rede" depending on the edition).
2. **The information already has a better place:** the genre typology in `<classDecl>` holds 600+ genre labels. Minnelied, Spruchdichtung and Leich can be distinguished finely there as genre categories. `div/@type` marks the **structural unit** (= numbered lyric unit), not the genre.
3. **Consistency beats precision:** The existing `song` units would have to be reclassified (not scriptable, it needs philological case-by-case decisions). Every future ingest would have to be judged text by text.

In the MHDBDB model `song` means **"numbered lyric unit"**, deliberately broader than the scholarly terminology. Finer distinctions are made through the genre taxonomy in the header.

**Migration (decided):**

| Type | Count | Examples | Action |
|-----|-------|-----------|--------|
| `stanza` | 1,122 | LZT | ✓ migrated to `<lg type="stanza">` (#23, index v4.1.1); 0 `div type="stanza"` left in the corpus |
| `deed` | 300 | HZU, HZU2 | → `number` (the genre sits in the header; `deed` was a genre marker, not a structural type) |
| `part` | 176 | DL2, EHB | → `section` (identical use, leftover from the migration) |
| `sermon` | 113 | ADP, ECK | → `number` (the genre sits in the header; same as `deed`) |
| `subsection` | 3 | KVM | → `section` (nesting instead of a type of its own) |
| `§` | 7 | KVM | encoding artefact (Linecode conversion) → `section` |
| `sigil` | 9 | BOP | song sigles from the edition → `number` (same as deed/sermon) |

**Rationale for `deed`/`sermon` → `number`:** these `div` types mark no genre information (that comes from the `<classDecl>` taxonomy in the header) but numbered units (charter no. 1, sermon no. 2). The type `number` expresses the function correctly. An existing `@n` is kept.

**In addition: `note type="date"` and `note type="year"` in HZU/HZU2**

HZU (36 date notes + 19 year notes) and HZU2 (241 date notes + 100 year notes) carry dates inside charters:

```xml
<note type="year" n="1293"/>        <!-- year, unambiguous -->
<note type="date" n="24. Februar"/> <!-- plain-text format, Austrian German (Jaenner instead of Januar) -->
```

**History:** the `n` attribute on `<note type="date">` used to carry a compact MMDD encoding (last two digits = day, the rest = month: `"224"` = 24 February, `"1211"` = 11 December). The migration to plain text is done (as part of the phase D normalization in 2026-04, documented as #84). As of 2026-04-15 all 277 date notes in both files are in plain-text form; new ingests should use that form directly, not the old compact one.

**Further migrations (decided on 2026-04-09):**

| Type | Count | Examples | Action |
|-----|-------|-----------|--------|
| `paragraph` | 76 | BDK | → `number` (Katharina: "get rid of it, more trouble than use") |
| `volume` | 7 | FLG, FLG1 | → remove (obsolete, purely technical reasons; the metadata suffice) |

**`volume` special cases (FLG, FLG1, PL1-3):**

Katharina: "volume and part had purely obsolete technical reasons. This can move into the metadata."

- **FLG** (books 1-2) + **FLG1** (books 3-7): merging was **not recommended** because the editions were taken to differ. That premise no longer holds: both follow the same edition (Neumann, Bd. I: Text, ed. Vollmann-Profe, München 1990), and Harsch 2009 is only the digital source of FLG (KZW, 2026-10-16 and 2026-10-20, #486). Remove `div type="volume"`, keep the book numbers as `div type="section"`.
- **PL1/PL2/PL3** (Prosa-Lancelot): merging is **possible**, the structure is identical (same author, flat `<body><p>`), only the text differs. But: 822k `<w>` in total makes for a huge file. Separate files with `section` divs instead of `volume` is the more pragmatic option.

**All `div/@type` decisions in full:**

| Type | Count | Examples | Status |
|-----|-------|-----------|--------|
| **`song`** | 1,407 | BOP, BRH | ✓ accepted |
| **`chapter`** | 2,107 | AC1, BDK, PZ, WH | ✓ accepted |
| **`recipe`** | 1,490 | ABS, BRIX, COR_* | ✓ accepted |
| **`section`** | 781 | DL1, DL2, EHB, KVM | ✓ accepted (incl. ex-part/subsection/§) |
| **`number`** | 546 | HZU, ADP, BDK, BOP | ✓ accepted (incl. ex-deed/sermon/sigil/paragraph) |
| **`parallel`** | 51 | BRW, DES2, FR3 | ✓ accepted (parallel transmission) |
| **`colophon`** | 15 | ALX, APO | ✓ accepted (TEI has `<colophon>`, but `div type` is compatible) |

All numbers recounted on 2026-12-17 across every file in `tei/` (`div[@type]`, 6,397 in total, no further types). The recount of 2026-11-30 had given 5,379 (the end of this paragraph says what moved since), the one of 2026-08-09 across 667 files had given 5,143; against the count of 2026-07-30 only `chapter` had moved then, 1,640 → 2,107: #358 gave the Willehalm the 467 `<div type="chapter">` its thirty-line sections had never had. Until then all 14,002 of its `<l>` hung in a single `<p>` and the section number lived only in the word ids plus a `<pb n="77"/>`, which claimed a page beginning where 465 of the 467 units hold exactly 30 verses. The Parzival, same author and same convention, had encoded it as `<div>` from the start and carries no `<pb>` at all. Five of the seven values had been wrong before, and only three of the deviations go back to #236: `song` −13 and `parallel` +36 (FR3 rebuilds 23 equally ranked Töne into 10 Töne with 36 `div[@type="parallel"]`), `section` −36 from the same rehanging. `chapter` 604 → 1,640, `recipe` 452 → 606 and the rest of `section` had already drifted before that, presumably since the WZB ingest; they are corrected here as well, so that the table is not half right. Since then the 21 Weingrüße witnesses (#147, 2026-11-27) brought 236 `div[@type="section"]`, so `section` rose from 460 to 696 and the total from 5,143 to 5,379; the other six values are unchanged. On 2026-12-12 #358 gave five more texts the sections that had lived only in their word ids (§3.5b): `number` 498 → 546 (MR1 +15, of which 7 were untyped `<div>` before and 8 are new; MR2 +33, of which 1 was untyped and 32 are new), `song` 1,406 → 1,407 (SUB, one new `<div>`), total 5,379 → 5,428 (counted with a regular expression for `<div … type="…">` over the whole corpus of that day). On 2026-12-17 the four CoReMA books (#139) added 884 `recipe` (606 → 1,490) and 85 `section` (696 → 781), total 5,428 → 6,397.

**Stanza check (verified):** `div type="stanza"` historically existed only in LZT (1,122) and has been migrated to `lg type="stanza"` since #23/v4.1.1; currently **0** `div type="stanza"` in the corpus (LZT now uses `lg type="stanza"`).

### 3.5a Dreißiger and book boundaries in PZ and WH (#358)

Parzival (PZ) and Willehalm (WH) are cut into sections of thirty lines (Dreißiger), each one a `<div type="chapter">` whose `@n` is the running number of the Dreißiger (PZ 1–827, WH 1–467). Two attributes and one element make that readable:

```xml
<div type="chapter" subtype="dreissiger" n="58">
  <l n="1">…</l>
  …
  <milestone unit="book" n="II"/>   <!-- Buch II begins at 58,27, in the middle of the Dreißiger -->
  <l n="27">…</l>
```

- **`div/@subtype="dreissiger"`** sits on **every** `div type="chapter"` of PZ (827) and WH (467), and nowhere else. The schema value list is closed (`div.subtype` in `mhdbdb.rnc`), no GAP. The value names the unit of division; it does **not** guarantee thirty lines: PZ 257 has 32, WH 57 has 28 and the unfinished WH 467 has 24 (counted 2026-10-02, 826 + 1 and 465 + 2 of the Dreißiger).
- **`<milestone unit="book" n="I"/>` … `XVI`**, PZ only, 16 elements. Each is a **direct child of the chapter `div`**, immediately before the `<l>` that opens the book, never inside an `<lg>` and never inside a line (the schema allows `milestone` only as a child of `div`, deliberately not in `inline.model`). Books II, III and IV begin inside a Dreißiger (58,27, 116,5, 179,13), the other thirteen at the start of one. The boundary positions are the 16 rows of `ingest/parzival-buecher/grenzen.csv` (word id of the first word, source: Bartsch and Martin), the elements were inserted by `scripts/ingest/parzival-358/pz-wh-struktur.py`.
- `@unit` is a closed list with the single value `book`; a second unit is a schema change.

No effect on the indexes: the corpus index reads `<w>` and `<l>` in document order, so `data/corpus-index.json.gz` stays byte-identical (measured by rebuilding on a clean tree). The reading view renders each `<milestone unit="book">` as a heading „Buch N" (`bookHeadingHtml()` in `tei-text-reader.js`), placed before the label of the `<div>` when the book begins at its start.

### 3.5b Sections that lived only in the word ids: WRB, MR1, MR2, NAR, SUB (#358)

Five more texts counted their verses per section (`<l n>` restarts at 1) while the section stood only in the word ids (the field layout is in `docs/data/linecode-templates.csv`). `scripts/insert-sections-358.py` moved it into the markup on 2026-12-12 (decided by the project owner the same day). It touches structure only: no `<w>`, `<pc>`, `<l>`, `<head>` content or `xml:id` changed or moved, and the script aborts if the sequence of all other elements differs afterwards.

| Text | Field | Before | After |
|---|---|---|---|
| **WRB** | `ppa--hii`: leaf, column (1-4), line | 57 `<pb>`, no column | 226 `<cb n type="manuscript"/>`, one at every change of leaf/column (the text starts on leaf 1, column 3; 224 of them open at `l/@n="1"`, the two others, 24/2 and 26/1, open at `l/@n` 12 and 8 after the prose insertions) |
| **MR1** | `zzpppv----hk`: number (15) | 7 `<div>` without `@type`; Nos. 2-4 and 10-14 inside the `<p>` of their predecessor | 15 `<div type="number" n="1…15">`, the `<p>` split at the boundaries; a number's title line (`<supplied>` tokens) and a `<pb>` right before it move into the new `<div>` |
| **MR2** | `zzpppvl----ukh`: number (33, the last is the appendix) | one `<p>` in the body plus one `<div>` | 33 `<div type="number" n="1…33">`, each with one `<p>` whose children keep their indentation |
| **NAR** | `aaa---hk` | 118 `<div>` with `<head>` | `@n` on 113 of them, taken from the Roman numeral in the `<head>` (`110`, `110a`, `110b`, `111`, `112`), not from the field `aaa`, which disagrees with the numeral for exactly the four `<div>` from `110a` on (field values 111, 112, 113, 114 for `110a`, `110b`, `111`, `112`) |
| **SUB** | `uddss--h`: song (7), stanza (3 each) | 6 `<div type="song">`, song 3 inside the `<div>` of song 2 | `@n` on 21 `<lg>` (stanza in the song) and 7 `<div type="song">`, song 3 in a `<div>` of its own |

Decisions and things deliberately left alone:

- **No `@n` is invented.** Five NAR `<div>` carry no number in their `<head>` and stay without `@n`: the three of the front matter, `von nuwen funden` (its field value, 004, would be the missing No. 4 of the sequence 1-112) and the closing `deo gracias`. The reading view prints no label for a `<div>` without `@type`, so NAR looks unchanged.
- **Headings stay where they are.** MR1 No. 7 and MR2 No. 33 start with a `<head>` whose word ids belong to the previous number (a verse of No. 6; the explicit of No. 32). The `<head>` is not moved and no `<head>` was invented for the unheaded numbers. MR1 No. 1's number line (`1 . der minne gericht`, `<supplied>` tokens) sits in a `<p>` before the first `<div>` and stays outside every `<div>`, as does SUB's title `<p>`.
- **MR2's `<p>` is not optional.** A first version with the MR2 children directly in the `<div>`, as in WH, failed TEI-all (stage 1 of `validate-corpus.py`, one new failure outside the baseline): the number lines consist of `<hi>`, `<supplied>` and `<pc>`, which sit inside a `<p>` there.
- **Indexes:** the corpus index reads `<w>` and `<l>` in document order and `<div>`, `<lg>`, `<pb>` and `<cb>` are invisible to it (routing table in DATA-MODEL.md, first row; the build scripts contain none of these names). No rebuild and no version bump follow from this change by that table. The sequence of `<w>`, `<pc>` and `<l>` was compared before and after.

### 3.5c Section numbers in WUT (#358)

WUT (Ulrich von dem Türlin, Willehalm) counts its verses per section as well (`<l n>` restarts at 1), and its 346 `<lg type="stanza">` carried no number. The section stood only in the word ids (`WUT_34513_0` is section 345, verse 13). `scripts/ingest/wut/wut-abschnitte.py` set `@n` on every `<lg>` from the word ids on 2026-12-15 (text patch, no re-serialisation). Measured by the script before and after: the sequence of `<w>` and `<pc>` (70,228, with id and text), `<l>` (10,604), `<note>` and `<gap>` is unchanged, and the sections of the old Linecode export `WUT.txt` are the same 345.

- **Result:** 345 `<lg type="stanza" n="1…345">`, gapless and monotonic. The reading view prints "Strophe N" and the jump field takes `Abschnitt.Vers` (`345.13`).
- **Section 345 is one `<lg>`.** The last two `<lg>` of the old file both belonged to section 345 (verses 5-8, then 13-30 behind the note `(Verse 34509 - 34512 fehlen)`). They were merged so that no section 346 arises (KZW). A gap inside a section is not a `<lg>` of its own anywhere else in WUT either, and the note stays in `<l n="13">`.
- **Late section starts are gaps, not errors:** a section that begins at verse 5 or later follows a gap note (326 begins at verse 5 because 325,31 to 326,4 are missing).
- **Indexes:** none changes, as the routing table says for `<lg>`. Rebuilding the corpus index on the clean tree left `data/corpus-index.json.gz` byte-identical.
- The label "Strophe" is not settled for WUT. KZW clarifies it with Klaus.

---

## 4. Word element (`<w>`)

The `<w>` element is the central unit of annotation. In the target model all its attributes come from TEI P5 `att.linguistic` and `att.global.analytic` (since TEI 3.3.0, Jan 2018).

> **Status (phase B1/B2, 2026-04, completed):** the migrations `@meaningRef → @ana` and `@wordRef → @corresp` that were once needed have been carried out across the corpus (WZB included). There are **0** remaining `@meaningRef`/`@wordRef` attributes, every file uses `@ana` (2026-12-21), and no active JS or Python code reads the old names. §§4.1, 4.3 and 4.4 document the migrated model and the migration history; compare §10 "Earlier errors (all fixed by migration)".

**Before** (existing data up to phase B1/B2):
```xml
<w xml:id="{SIGLE}_{page}{line}_{pos}"
   lemmaRef="lexicon.xml#lemma_{id}"
   pos="{POS-Tags}"
   meaningRef="lexicon.xml#lemma_{id}_sense_{id}"
   wordRef="lexicon.xml#lemma_{id}_sense_{id}_type_{id}">visible text</w>
```

**Now** (TEI-conformant, migrated):
```xml
<w xml:id="{SIGLE}_{page}{line}_{pos}"
   lemmaRef="lexicon.xml#lemma_{id}"
   pos="{POS-Tag}"
   ana="lexicon.xml#lemma_{id}_sense_{id}"
   corresp="variants.xml#type_{id}">visible text</w>
```

### 4.1 Attributes

| Attribute | TEI status | Required | Current (audit) | Target |
|----------|------------|---------|-------------|------|
| `@xml:id` | standard (att.global) | yes | 9,282,982 (100%) | keep |
| `@lemmaRef` | **standard** (att.linguistic) | yes* | 7,391,273 (79.6%) | keep |
| `@pos` | **standard** (att.linguistic) | yes* | 7,406,168 (79.8%) | keep |
| `@ana` | **standard** (att.global.analytic) | no | ~5.9M (migrated from `@meaningRef`, phase B1) | keep |
| `@corresp` | **standard** (att.global) | no | ~7.5M (migrated from `@wordRef`, phase B2; URI → `variants.xml`) | keep |

Corpus at the time of the audit (#32, 2026-04, before WZB): 9,282,982 `<w>` elements in 666 files; 20.4% without `@lemmaRef` (unannotated words, skipped by the corpus index, see CONTRACTS.md sec. B). Current state: 691 files, 9,534,024 `<w>`, of which 7,647,081 with `@lemmaRef` and 1,886,943 without (19.79%), measured 2026-12-21 with `scripts/audit/quantify-unannotated-tokens.py` (on 2026-12-18, with GSP still in the corpus: 9,542,080, 7,653,496 and 1,888,584; on 2026-12-07, before the four CoReMA books of #139: 9,466,972, 7,578,794 and 1,888,178; on 2026-10-05, over 667 files before the 21 Weingrüße witnesses of #147: 9,431,311, 7,545,736 and 1,885,575; on 2026-07-31: 9,431,294, 7,532,982 and 1,898,312). The figure 9,432,130 from 2026-06-10 (Code4Lib article, #142) predates the token removals from #138 and #236.

> **Important:** `@lemmaRef` has been a standard attribute of the class `att.linguistic` since TEI P5 3.3.0 and did **not** have to be migrated. `@meaningRef` and `@wordRef` **were** the validation blockers (not TEI standard attributes); they were migrated corpus-wide to `@ana` and `@corresp` respectively (phase B1/B2, completed, 0 remaining occurrences).

### 4.1a Multi-word lemma units (#425)

**One lemma can span several consecutive `<w>`.** All of them carry the same `@lemmaRef` and the same `@ana`; each keeps its own `@pos` and its own `@corresp`, because part of speech and written form belong to the token, not to the unit.

```xml
<w xml:id="ER_800200_1" lemmaRef="lexicon.xml#lemma_3141" pos="NAM" ana="lexicon.xml#lemma_3141_sense_4974" corresp="variants.xml#type_30845">joie</w>
<w xml:id="ER_800200_2" lemmaRef="lexicon.xml#lemma_3141" pos="PRP" ana="lexicon.xml#lemma_3141_sense_4974" corresp="variants.xml#type_10786">de</w>
<w xml:id="ER_800200_3" lemmaRef="lexicon.xml#lemma_3141" pos="ART" ana="lexicon.xml#lemma_3141_sense_4974" corresp="variants.xml#type_30862">la</w>
<w xml:id="ER_800200_4" lemmaRef="lexicon.xml#lemma_3141" pos="NAM" ana="lexicon.xml#lemma_3141_sense_4974" corresp="variants.xml#type_371959">curt</w>
```

`lemma_3141` is *Joie de la Court*, the Erec place name. Known cases, measured on 2026-12-18:

| Lemma | Headword | Tokens | Texts |
|---|---|--:|--:|
| `lemma_20598` | Dolorose Garte | 92 | 4 |
| `lemma_49714` | hûsenblâter | 112 | 10 |
| `lemma_9250` | Schastel Marveile | 30 | 6 |
| `lemma_3141` | Joie de la Court | 12 | 4 |
| `lemma_9251` | Lît Marveile | 4 | 3 |

**The class is not restricted to proper names.** Until #363 all four known cases were multi-word names, which made the pattern look like a naming convention. `lemma_49714` *hûsenblâter* (the swim bladder of the sturgeon, the raw material of isinglass) is a common-noun compound, split across two `<w>` 52 times, in 35 cookbook recipes (2026-12-18). It entered the class by an editorial decision (KZW in #363: every spelling of this construction belongs to the fish bladder), not by a rule about names. Whether a construction is one lemma is decided philologically; the encoding then follows from this section.

**The same lemma carries the split and the univerbated spelling.** `lemma_9250` appears as two tokens in `CRO`, `JT`, `MNB`, `PZ` and `RVBR`, and as one token in `LGR` (`schahtelmarveil`) and again in `RVBR` (`schahtelmarveile`, `RVBR_16665_1`). `RVBR` is the one text that carries both spellings by itself, and `lemma_49714` does the same in `KDO`, `MBS5` and `SUB1`. The two one-token mentions in `COR_W1` are the bare `plater`, a shortened back-reference and not a second spelling. Both are correct; the encoding follows the manuscript, not the lemma.

**The tokens of a unit need not be siblings.** `RVBR_8923_1` sits inside a `<hi rend="upper_case_first_letter">` and `RVBR_8923_2` does not. "Consecutive `<w>` with the same `@lemmaRef`" holds in document order; an XPath on `l/w` misses this case.

**There is no wrapper element and none is planned.** The unit is expressed by the shared `@lemmaRef`, not by a `<seg>` or `<phr>` around the tokens. Anyone who wants the unit reads consecutive `<w>` with the same `@lemmaRef`.

**Consequence for counting:** a mention of a split unit counts as several tokens. `lemma_9250` has 30 tokens for 16 mentions, `lemma_49714` has 112 for 60 (2026-12-18). The position-counting contract is untouched by this (see [CONTRACTS.md sec. B](CONTRACTS.md#b-position-counting-contract)), but a frequency list is not: it overstates these lemmata.

### 4.2 `@xml:id` format

```
{SIGLE}_{page}{line}_{word position}

Examples:
  ABG_400001_0    (ABG, page 400, line 001, word 0)
  WUT_101_0       (WUT, line 101, word 0)
  WZB_1ra_6_5     (WZB, folio 1ra, line 6, word 5)
```

The format varies for historical reasons. New texts should use a consistent scheme. IDs have to be unique within a document.

### 4.3 Migration plan (completed, phase B1/B2)

> A historical plan. The migration was carried out corpus-wide in 2026-04 (WZB included); the table documents what was done.

| Attribute | TEI status | Action | Effort | Dependency |
|----------|------------|--------|---------|---------------|
| `@lemmaRef` | standard | **keep** | none | – |
| `@pos` | standard | **keep** | none | – |
| `@meaningRef` | not standard | **→ `@ana`** | small (rename) | playground JS (8 places, 2 of them critical) |
| `@wordRef` | not standard | **→ `@corresp`** | small (rename + URI correction) | see sec. 4.4 |

**Priority:** `@meaningRef` → `@ana` and `@wordRef` → `@corresp` are both needed for TEI conformance. Both are batch renames (change the attribute name). For `@wordRef` the URI has to be corrected as well (see sec. 4.4).

**Code adjustment `@meaningRef` → `@ana`** (✓ done): the active playground JS already reads `@ana` (querySelectorAll `[ana]`/`getAttribute('ana')`). There are **0** places in the active JS code that read `meaningRef`/`wordRef` (confirmed by grep across `assets/` + `playground/`, 2026-06-05). Python references only in the archived `scripts/_archived/tei-transformation.py` (not active), otherwise only in comments, in audits that look for the old names and in one-off WZB ingest scripts that strip them.

**`@lemma` deliberately not implemented:** TEI P5 allows `@lemma` (att.linguistic) as a human-readable base form directly on the word. We do not set it. Reasons:

- **Denormalization.** The source of truth for the base form is `lexicon.xml` → `<form type="lemma"><orth>`. `@lemma` would be a redundant copy next to `@lemmaRef`. That contradicts the principle from [TEI-MODEL-AUTH-FILES.md](TEI-MODEL-AUTH-FILES.md) sec. 2.2 ("bidirectional links: one direction is master, the other one is derived"), which holds for the authority files and is carried through here.
- **Data volume.** ~9.5M `<w>` elements × ~10 bytes → around 95 MB of additional raw XML across the corpus with no functional gain.
- **No consumer.** Neither `build-corpus-index.py` (which reads only `@lemmaRef` and extracts the ID) nor the JS renderer (`tei-text-reader.js`) reads `@lemma`. Displaying the base form happens in the browser through the authority index.
- **Sync risk.** Every orthographic correction in the lexicon would have to propagate into every corpus file, otherwise they drift apart.

The human-readable base form stays accessible through the lookup `@lemmaRef` → `lexicon.xml`: for debug inspection via `xmllint`/`grep`, for tooling via the authority index.

**WZB:** WZB is migrated as well and uses `@ana`.

### 4.4 `@wordRef` → `@corresp`: keeping the word-form reference (✓ completed)

> The migration is done; this section documents the reasoning (why it was not deleted) and the URI correction.

`@wordRef` was not a TEI standard attribute, but it carried **information that cannot be reconstructed** (hence the migration to `@corresp` instead of deletion):

- ~21% of the `<w>` elements **with** `@wordRef` have no `@meaningRef` (1,553,943 of 7,406,166): without a sense the lookup path sense→type is impossible
- 42 of 43,404 senses have types with identical form text: even with a sense, text matching is not unambiguous
- `@wordRef` is the only direct link from an attestation to its word form (type) in `variants.xml`

**Reference chain:**
```
@wordRef="lexicon.xml#lemma_2598_sense_77615_type_8717"  (before: synthetic URI)
    │
    ├─ lexicon.xml: <sense xml:id="lemma_2598_sense_77615" ana="#type_8717 ...">
    │
    └─ variants.xml: <form xml:id="type_8717" n="11885">hân</form>
```

**Migration (✓ completed):** `@wordRef` became `@corresp` (a standard attribute from `att.global`). The URI was corrected in the process, because the target sits in `variants.xml`, not in `lexicon.xml`:

```
before:  wordRef="lexicon.xml#lemma_2598_sense_77615_type_8717"  (synthetic, wrong file)
now:     corresp="variants.xml#type_8717"                        (direct, correct file)
```

**Implementation:** a batch transformation extracted the `type_{id}` part from the synthetic URI and set it as `variants.xml#type_{id}`. No active code read `@wordRef`, so no JS adjustment was needed.

---

## 5. POS tagset (19 tags)

The canonical tagset for all MHDBDB texts. Full reference (tag table, compound rules, legacy mapping, corpus distribution): [POS-TAGSET.md](POS-TAGSET.md). The operational disambiguation workflow is implemented as the agent skill `.gemini/skills/pos-disambiguator/`.

> **Note:** `ART` is not a valid tag. Articles are tagged `DET`.

| Tag | Name | Examples |
|-----|------|-----------|
| **NOM** | noun | acker, zit, minne |
| **NAM** | proper name | Uolrich, Wiene, Rhin, sant (before names) |
| **ADJ** | adjective | groz, schoene, guot |
| **ADV** | adverb | schone, vil, sere, gar |
| **DET** | determiner | der, diu, daz, ein, diser, jener, kein |
| **POS** | possessive pronoun | min, din, unser |
| **PRO** | pronoun | ich, ez, wir, relative pronouns |
| **PRP** | preposition | uf, zuo, under, durch |
| **NEG** | negation | nie, niht, nit, ne, en |
| **NUM** | numeral | zwo, dri |
| **CNJ** | conjunction (generic) | fallback where ambiguous |
| **SCNJ** | subordinating conj. | daz (subordinate clause), ob, swenne, sit |
| **CCNJ** | coordinating conj. | und, oder, aber, ouch |
| **IPA** | interrogative particle | wie (question), war (where to?) |
| **VRB** | full verb | liuhten, varn, machen |
| **VEX** | auxiliary verb | haben/sin/werden (with past participle) |
| **VEM** | modal verb | muezen, suln, kunnen |
| **INJ** | interjection | ahi, owe |
| **DIG** | numeral (Roman) | IX, XVII, III |

### 5.1 POS migration of the legacy data

The legacy data uses an older tagset (`ART` instead of `DET`, `CNJ` instead of `CCNJ`/`SCNJ`, `GRA` merged into `ADJ`). Full mapping table and the shares remaining in the corpus: [POS-TAGSET.md §3](POS-TAGSET.md#3-legacy-tags-older-stock). The CNJ differentiation (CCNJ vs. SCNJ) needs linguistic analysis and cannot be done mechanically.

### 5.2 Compound tags

Many `<w>` elements in the legacy data carry compound tags (about 28 % of the `@pos` values on 2026-10-20) (for example `pos="VRB VEX"`, `pos="ART NUM"`) that express ambiguity. The disambiguation workflow resolves them to a single tag; only genuine morphological fusions (for example `wiltu` = wilt + du -> `VEM PRO`) keep two tags. Rules and exceptions: [POS-TAGSET.md §2](POS-TAGSET.md#2-compound-tags).

---

## 6. Inline elements

### 6.0 Optional extensions (since 2026-05-08, PD-001)

With the ARITHMETIC ingest the following TEI P5 standard elements were taken into the schema as **optional** inline elements. They are allowed for every corpus but required for none. Corpora of lyric, sermons or recipes do not have to use them. Full reasoning in [DECISIONS.md § PD-001](DECISIONS.md).

| Category | Elements | Use |
|---|---|---|
| editorial | `<unclear>`, `<add>`, `<gap>`, `<abbr>`, `<expan>`, `<am>`, `<g>` | editions with a philological apparatus; `<unclear>` used to be present in the existing data as an italics marker |
| onomastics | `<roleName>`, `<occupation>`, `<placeName>`, `<persName>` (inline), `<person>` (inline) | person and place annotations in the body |
| arithmetic domain | `<unit>` (`@type` = `measurement\|weight\|length\|volume\|distance`), `<rs>` (`@type` = `currency\|goods`), `<figure>` | units of measurement, currencies, diagrams and calculation layout |

**Extensions to existing elements:**
- `<w>` may now contain `<hi>` (initial-letter pattern such as `<hi rend="initial">A</hi>in`)
- `<w>` may additionally contain `<expan>`, `<supplied>`, `<add>` and `<pb>` since KZW's decision of 2026-11-11 (#147, "Weg 1"): the Weingrüße transcriptions mark an expanded abbreviation (`v<expan>er</expan>stoppffen`), an editorial supplement, a later addition and a page break inside a word. The index builds read the word as text (`itertext()`, `textContent`), so counting and search are unaffected; the reading view shows the word text only, without the markup of these children (the minimal render policy under "Follow-up tasks" below applies to them as it does to `<hi>`)
- `<lb>` may carry `@break="no"` (TEI P5 standard for a word running across a line end)
- `<note>` may carry `@place` and contain `<p>`
- `<hi>` may again contain `<hi>` (a controlled exception to ADR-013, for Carina's struck-through fractions `<hi rend="line-through"><hi rend="superscript">2</hi>/<hi rend="subscript">3</hi></hi>`)

**`<div>/@type` enum extension** (for arithmetic-book corpora): in addition to the 7 standard values, 24 further ones (`outline`, `commodity_calculation`, `reckoning_example`, `fraction_calculation`, `regula_de_tri`, `addition`, `multiplication`, `division`, `subtraction` and others). Full list in `schema/mhdbdb.rnc` § `div.type.arithmetic`.

**Follow-up tasks** (after the ingest):
- connect `<unit>` and `<rs>` to the concept system via `@ana="concepts.xml#concept_NNNN"` (a mapping task to be done together with the contributors)
- keep the reading-view render policy minimal: show `<expan>` instead of `<abbr>`; rendering fractions, figures and calculations is a follow-up worth funding

### 6.1 Punctuation

**Before phase C1** (legacy data):
```xml
<seg xml:id="{SIGLE}_{page}{line}_{pos}" type="pc">,</seg>
```

**Target and current state** (TEI P5 has a dedicated element):
```xml
<pc join="left">.</pc>
```

TEI P5 provides `<pc>` (punctuation character) as the counterpart to `<w>`. It is a member of `att.linguistic` and therefore supports `@pos`, `@lemma` and so on, unlike `<seg type="pc">`. The `@join` attribute (`left`, `right`, `both`, `no`) governs whitespace adjacency.

**Migration (done, phase C1, §10):** a batch rename (`<seg type="pc">` → `<pc join="left|right">`, on 2026-10-20 1,325,044 `left` and 78,663 `right`); no `<seg type="pc">` is left in the corpus. The JS rendering treats `<pc>` as an inline element.

**Careful:** `&lt;` and `&gt;` inside `<seg type="pc">` (and inside `<pc>` in future) are correct XML entities (angle brackets in the source text), not bugs.

### 6.2 Highlighting

```xml
<hi rend="initial">
  <w xml:id="...">Wort</w>
</hi>

<hi rend="upper_case_first_letter">
  <w xml:id="...">Wort</w>
</hi>
```

`<hi rend="initial">` is a corpus convention and encodes decorated initials from manuscripts and prints.

**Audit: `hi/@rend` values (2026-04-08, 666 files, before WZB; the values move with every ingest):**

| Value | Count |
|------|-------|
| `initial` | 314,529 |
| `upper_case_first_letter` | 92,488 |
| `upper_case` | 7,953 |
| `bold` | 201 |
| `italic` | 124 |

**Optional improvement (DTABf model):** `@rendition` instead of `@rend`, with centralized definitions in `<tagsDecl>`:
```xml
<!-- in the header: -->
<rendition xml:id="in" scheme="css">font-size: 150%;</rendition>
<!-- in the text: -->
<hi rendition="#in"><w ...>Wort</w></hi>
```
Advantage: consistent, centrally managed rendition definitions instead of free-text values.

### 6.3 Page breaks

```xml
<pb n="{page number}"/>
<pb type="folio" n="{folio}"/>
<pb type="edition" n="{page number}"/>
```

### 6.4 Editorial supplements

```xml
<supplied>
  <w xml:id="...">ergaenztes Wort</w>
</supplied>
```

Only for parts of the text supplied by the editor. Do not misuse it for recipe titles or structural marking.

### 6.5 Caesura

```xml
<caesura/>
```

Marks a **metrical** caesura inside a line of verse (`<l>`). Measured on 2026-09-23, after the second #252 pass: 51,140 occurrences in 218 files, so not rare at all (an earlier version of this section said "5 files", which was low by a factor of 45).

`<caesura/>` says nothing about missing text. For that, see 6.5a.

### 6.5a Gap in the transmission

```xml
<l n="32"><gap reason="lost"/></l>
```

Marks text the edition could not supply. Measured on 2026-10-06: 1,943 occurrences in 114 files, all with `reason="lost"` (1,094 from the first pass, 846 from the second, 3 by hand). Since #147 there is one more, with `reason="illegible"` (`BRE_MGQ2370`).

**These used to be encoded as punctuation plus caesura** and were migrated in #252:

```xml
<!-- before -->
<l n="32">
  <pc xml:id="…_0" join="right">(</pc>
  <caesura xml:id="…_1"/>
  <pc xml:id="…_2" join="left">)</pc>
</l>
```

Two reasons for the change. `<caesura/>` denotes a metrical incision, not a missing passage, so the old encoding said the wrong thing; and a gap was only findable as a three-part serialization pattern, which made any analysis of transmission density impractical. The decision is KZW's, 2026-07-29, generalized to the whole set on 2026-09-10; the evidence is 290 of 324 cases resolving against a Linecode source carrying an omission marker, without a single counter-example. That evidence shows an omission marker in the source, not a gap in the manuscript: for none of the 104 gaps in `GWTK` does the apparatus of the edition (Koppitz 1926) attest one (99 times it says the manuscript has no gap there, the other five were posited by the editor; #252, 2026-10-06). Whether they keep `reason="lost"` is open with KZW.

**A second pass followed inside lines.** On 2026-09-22 KZW released the same pattern where it stands between words: 846 cases in 20 files, counted by the rule stated in the #252 thread on 2026-09-14 (a `<caesura/>` whose immediate element siblings are a `<pc>` with `(` on the left and a `<pc>` with `)` on the right, inside a block element that holds at least one `<w>` at any depth). 841 of them sit in `<l>`, 5 in `<p>` prose. Only the three elements of the pattern were replaced; the words, punctuation and speech marks around them stayed as they were. Script: `scripts/ingest/gap-252/migrate-inline-gap.py`, 2026-09-23.

**What the migration deliberately did not touch**, because a mechanical rule cannot decide it:

| Left as it is | Count | Why |
|---|--:|---|
| `<l>` with a caesura and visible text with at least one letter, but no `<w>` as a direct child (the words, if any, sit inside `<supplied>` or `<hi>`) | 9 in 6 files (measured 2026-10-06; 12 in 8 on 2026-09-10, three went with the second pass) | `FDS` carries the editorial note "(folgen Lied 34 bis Lied 37)"; `EIL`, `GWTK`, `JT`, `MAI` and `WDB` carry wording inside `<supplied>` or `<hi>`. A rule of "no `<w>` means a gap" would have deleted it |
| `<l>` with visible characters that are not the marker | 35 | 22 lines with speech marks only (`<` and `>`, which in `GWTK` and `BRF` are quotation marks, one of them with a full stop), 5 with a lone comma or colon, and 8 with a single bracket |
| `<l><hi><caesura/></hi></l>`, the caesura not a direct child | 2 in `MUG` | the migration looks at direct children only and does not see these. Whether the `<hi>` should go with them is a decision, not a script bug |

The `MUG` row is probably the same phenomenon as the migrated set, but saying so is a philological claim, not a mechanical one. **Open in #252**, as are the five lines with a lone comma or colon from the second row: they carry no bracket at all, KZW did not release them on 2026-09-22 and asked on 2026-10-02 for the editions to be checked first. The result of 2026-10-06: RVBR line 17224 is an empty space in the manuscript, the four in `GWTK` are not gaps of the manuscript. The encoding, and the edition pages for `MUG` (MF 1977, pp. 150 to 165), are with KZW.

The 8 single brackets form four pairs spanning several omitted verses (`SJH` lg179 n=6/7, `SUS` lg61 n=6/10, `SUS` lg127 n=7/8, `SVW` lg6 n=6/7); in `SUS` lg61 three now-migrated lines sit between them, so that omission is half encoded as gaps and half as a bracket. Three further lines carried the complete marker plus one extra character (`NEIC` lg3 n=14 `< ( )`, `NEIR` lg5 n=6 `( ) ,`, `SJH` lg168 n=13 `( ) !`); KZW released them on 2026-10-02, and they were migrated by hand on 2026-10-06 with the extra character kept.

The second row is the reason the criterion asks for the exact marker `( )` rather than for "brackets". An earlier version accepted angle brackets too and would have deleted the closing quotation mark of a speech in `GWTK` line 36, leaving the speech opened in line 35 unclosed.

`<gap/>` carries no `xml:id` in `schema/mhdbdb.rnc`, and the 1,339 ids of the replaced elements were verified to be referenced nowhere (neither index, none of the 2,742 API files) before they were dropped. The second pass dropped 2,538 more (three per case) and checked them the same way, against both indexes and every JSON file under `api/`.

The reading view renders a gap as `[…]` with the reason in the tooltip (`tei-text-reader.js`). Without that the migration would have made gaps machine-findable and invisible to readers, which is the opposite of the intent.

### 6.6 Numbers

```xml
<num>
  <w xml:id="..." pos="DIG">ccccvi</w>
</num>
```

Wraps `<w>` elements with numeric content (Roman numerals and the like). Rendered as `<span class="number">`.

### 6.7 Column breaks

```xml
<cb n="{column no.}"/>
```

Marks a column break. Rare (2,182 occurrences in 5 files on 2026-12-12: WZB 960, GWTK 823, WRB 226, EHB 114, CLV 59; WRB gained its 226 in #358, the other four counted 1,956 on 2026-10-05). Rendered as `[Sp. {n}]`. Where a column starts a leaf, the `<cb>` follows the `<pb>` (seen in EHB, CLV, GWTK, WZB and WRB). The 1,222 numbered `<cb type="manuscript">` of GWTK, EHB, CLV and WRB carry the column as a digit; WZB's 960 carry letters and no `@type` (all 960 measured on 2026-12-12). In WRB, the one text whose lines are numbered per column, the `<cb>` carries the column from the word ids (`ppa--hii`), `@type="manuscript"` like the three others, and the text begins with `<cb n="3"/>` because it starts on leaf 1, column 3 (its `<pb n="1"/>` sits in the `<head>`).

### 6.8 Known errors in the existing data

- None known on 2026-10-20. The one listed here before, the typo `<suppplied>`, was corrected to `<supplied>` in phase A3 (§10).

---

## 7. Authority file references

All references to controlled vocabularies use relative paths:

| Reference | TEI status | Target | Example |
|----------|------------|------|----------|
| `@lemmaRef` | standard | lexicon.xml | `lexicon.xml#lemma_879` |
| `@ana` | standard | lexicon.xml (sense) | `lexicon.xml#lemma_879_sense_1449` |
| ~~`@meaningRef`~~ (migrated, phase B1, 0 left) | not standard | lexicon.xml (sense) | → became `@ana` |
| `@corresp` | standard | variants.xml (type) | `variants.xml#type_8717` |
| ~~`@wordRef`~~ (migrated, phase B2, 0 left) | not standard | lexicon.xml (synthetic) | → became `@corresp` |
| `@ref` (author) | standard | document-internal `<person>` in profileDesc (-> persons.xml via `@corresp`) | `#person_445` |
| `@corresp` (msIdentifier) | standard | works.xml | `works.xml#work_89` |
| `@corresp` (genre) | standard | genres.xml | `genres.xml#genre_0480b285` |

**Integrity constraint:** all referenced IDs have to exist in the authority files. Checked by `scripts/audit/check-authority-cross-refs.py --check` (CI: `data-integrity.yml`); the known dangling IDs in `lexicon.xml` are a tolerated baseline (#115).

---

## 8. Decided migration points

### 8.1 `<l>` vs `<lb/>` in prose: migration

TEI P5 defines `<l>` as "a single line of **verse**" and uses the redefinition of `<l>` as a "typographic line" in chapter 24 (Conformance) as an **explicit counterexample** of non-conformance.

**Decision:** 18 prose texts are migrated from `<l>` to `<lb/>`. Three texts kept their `<l>` in #32 with the reason "verse composition". That classification was wrong (a mix-up with verse works of the same name by other authors) and was revised in 2026-07 (#143, KZW decision of 2026-06-12):

**Correction 2026-07 (#143): these 3 are prose as well, `<l>` → `<lb/>` converted:**

| Sigle | Title | Finding |
|-------|-------|--------|
| HMT | Buch von Troja (Hans Mair) | prose according to geschichtsquellen.de/werk/3419; the mix-up candidate was Konrad von Würzburg's verse Trojanerkrieg (rhyme rate 1.6%) |
| APO | Apollonius (Heinrich Steinhöwel, 1461) | prose translation (Terrahe edition); the mix-up candidate was Heinrich von Neustadt's "Apollonius von Tyrland" (rhyme rate 4.5%) |
| HH | Himmel und Hölle | early MHG rhythmic prose in short cola, not verse composition (rhyme rate 1.1%) |

The #143 heuristic named 17 candidates. Two of them (APO, HMT) stand in the table above and are converted; the other 15 (ALX, DIO, FB, FP, GWTK, MR1, MR2, PSG, PTS, RUD, TKA, TKR, WH, WLE, WRB) were checked on their content (rhyme sample 18-36%, word density) and are verse composition, so `<l>` stays correct there. (This figure said 17 until 2026-08-02, that is the size of the candidate list instead of the size of the remainder; the list of sigles was always 15 long. HH did not come out of that heuristic.)

**Migrated (`<l>` → `<lb/>`), phase C2:** these 18 files. The heading said „to be migrated" until 2026-09-02, which had been wrong since phase C2 and contradicted §10, where the same migration is listed twice as done. Re-measured 2026-09-02: none of the 18 carries a single `<l>` any more, every one of them carries `<lb>` (PL1 22,667, PL2 21,992, PL3 14,146 and so on down to REG with 14). Control value alongside, so an empty result cannot pass as a finding: the verse epic PZ still has 24,812 `<l>` and no `<lb>`.

| Sigle | Title | Group |
|-------|-------|--------|
| PL1 | Prosa-Lancelot | prose romance |
| PL2 | Prosa-Lancelot | prose romance |
| PL3 | Prosa-Lancelot | prose romance |
| FLG1 | Das fließende Licht der Gottheit (books 3-7) | mysticism |
| VTC | Vita Caroli Quarti Imperatoris | chronicle |
| NBU | Dat nuwe Boych | chronicle |
| PUC | Pulkava Chronik | chronicle |
| ESB | Engelthaler Schwesternbuch | chronicle |
| LUU | Lehre und Unterweisung | Bämler print 1476 |
| EHB | Ehbüchlein | Bämler print 1476 |
| EB1 | Erstes Ehbüchlein | Bämler print 1476 |
| EB2 | Zweites Ehbüchlein | Bämler print 1476 |
| MSP | Der menschen spiegel | Bämler print 1476 |
| PRJ | Processus juris | Bämler print 1476 |
| REG | Register der Augsburger Sittenlehre | Bämler print 1476 |
| ATF | Facetiae Latinae et Germanicae | other |
| SPH | Der Stein philosophorum | other |
| WGI | Der Welsche Gast (Prosavorrede) | other |

**Note:** the Bämler 1476 group (7 texts) stands out: two further texts from the same print (FAN, NST) already use `<lb/>` correctly.

**Migration:** `<l n="X">content</l>` → `<lb n="X"/>content`. JS adjustment: 2 places (`tei-text-reader.js`, `tei-manager.js`).

---

## 9. Ingest requirements

New texts have to meet the following minimum requirements:

### 9.1 Required (blocking)

- [ ] valid XML with the TEI namespace
- [ ] `<TEI @xml:id>` with a unique sigle
- [ ] `<teiHeader>` with `<titleStmt>`, `<publicationStmt>`, `<sourceDesc>` (template from sec. 2)
- [ ] `<author @ref>` points at an existing `persons.xml` entry (or a new entry is created)
- [ ] `<msIdentifier @corresp>` points at an existing `works.xml` entry (or a new entry is created)
- [ ] at least one genre via `<classDecl>/<taxonomy>`
- [ ] `<w>` elements with `@xml:id` (unique within the document)
- [ ] `<w @lemmaRef>` for every annotated word
- [ ] `@pos` with a valid tag from the 19-tag set (sec. 5)
- [ ] body structure conforming to the genre pattern (sec. 3)
- [ ] validation against `schema/mhdbdb.rnc` (stage 2, see 9.3)

### 9.2 Recommended (non-blocking)

- [ ] `@ana` for semantic search (reference to a sense in lexicon.xml)
- [ ] `<pb>` for page and folio references
- [ ] `<bibl type="digitalIntermediary">` for the provenance chain
- [ ] Handschriftencensus number in `<msIdentifier>`
- [ ] GND/Wikidata IDs for author and work

### 9.3 Validation pipeline (two stages)

```bash
# stage 1: TEI conformance (no illegal attributes/elements)
# schema/tei_all.rng sits in the repo (committed, TEI P5 4.11.0) -- no download needed
jing schema/tei_all.rng tei/{SIGLE}.tei.xml

# stage 2: MHDBDB conformance (stricter on some points, more permissive on the GAPs)
jing schema/mhdbdb.rnc tei/{SIGLE}.tei.xml

# 3. referential integrity (corpus -> authority): dangling @lemmaRef/@ana/@corresp/@ref/@target
python scripts/audit/check-authority-cross-refs.py --check

# 4. index rebuild
python scripts/build-corpus-index.py
python scripts/build-authority-index.py

# 5. tests
npm test
```

**Schema files:**
- `schema/mhdbdb.rnc`: source of truth (RELAX NG compact, hand-edited)
- `schema/mhdbdb.rng`: generated via `trang schema/mhdbdb.rnc schema/mhdbdb.rng` (for lxml/Python)
- `schema/tei_all.rng`: TEI P5 4.11.0 reference (committed, no download needed)

**No ODD:** the TEI ODD toolchain (stylesheets + Roma) has 60-80 open issues, depends on XSLT 2.0 (Saxon), and the Roma web interface is unstable. TEI conformance criterion 5 ("documented via ODD or **analogous documentation**") is met by this document (TEI-MODEL.md) and the RELAX NG schema together.

---

## 10. Validation baseline

### Corpus status (667 files, as of 2026-05-11)

| Metric | Value |
|--------|------|
| files | 667 (out of 675 original files: 9 disamb files merged into base; +1 WZB ingest 2026-05-08) |
| `<w>` elements | ~9.3M |
| `<pc>` elements | ~1.4M (migrated from `<seg type="pc">`) |
| `@ana` attributes | ~5.9M (migrated from `@meaningRef`) |
| `@corresp` attributes | ~7.5M (migrated from `@wordRef`) |
| unannotated `<w>` (no `@lemmaRef`) | ~1.9M (20.4%) |

A snapshot of 2026-05-11, kept as it stood. Since then the 21 Weingrüße witnesses (#147, 2026-11-27) and the four CoReMA books (#139, 2026-12-17) have joined, which makes 692 TEI documents in `tei/`: the 691 of the corpus and GSP, replaced since 2026-12-21 (§2.1) and still validated.

Migration scripts: run once in phases A-E, since the close of #32 they live in `scripts/_archived/` or in the git history.
Validation script: `scripts/audit/validate-corpus.py`, a two-stage RelaxNG validation (stage 1 `tei_all.rng`, stage 2 `mhdbdb.rng`/`mhdbdb-authority.rng`). The earlier structural Python check (5 checks) was retired on 2026-04-15 and is covered by `schema/mhdbdb.rnc`.

### Validation result (last full run 2026-12-17, #139)

**mhdbdb.rnc:** 692/692 valid against the project-specific schema (`schema/mhdbdb.rnc`).

**tei_all.rng:** 653/692 valid against TEI P5 4.11.0. 39 files deviate, and our custom schema accepts all of them. Most deviations have a GAP comment in the schema; the ones without are marked in the table (measured 2026-12-23). Categories:

| Category | Files | Count |
|-----------|---------|-------:|
| `@reason` on `<w>` (compound POS split such as `wiltu = wilt + du`) | ABS, AC1, AC2, AC3, ADP, AGS, ENE, FLG, FR1, FR3, JT, ROT | 12 |
| `<hi>` directly in block context without a wrapper | DAL, DBK, DBS, DKA, DKF, DKI, DKM, DKR | 8 |
| `<div>` in a position tei_all does not expect | DES2, DJEM, LVS, PUL, RDS, RDV, RVB | 7 |
| `<w>` directly in block context without a wrapper; in PKP (1 place) and PUC (13 places) also `<head>` after other content in the same `<div>`, no GAP comment | DDE, KAA, PKP, PUC | 4 |
| `<w>` directly in `<lg>`, after its last `<l>` (3 places, 18 words, no GAP comment) | FDS | 1 |
| `<p>` in an unexpected position | LZT | 1 |
| `<head>` after `<l>` in the same `<div>` (15 places, no GAP comment) | TKR | 1 |
| empty `<listPerson/>` in the header (no GAP comment; whether the author is added is an open modelling question for KZW, see `LEERE_LISTPERSON` in `check-author-refs.py`) | VOR | 1 |
| `<p>`, `<ab>` or `<head>` after a nested `<div>` (#139): the parent recipe goes on after the sub-recipe, and the segmentation of the source is kept (chsteiner, 2026-12-16) | COR_BS1, COR_GR1, COR_M11, COR_W1 | 4 |

The MHDBDB model is more permissive than strict tei_all on these points. Where a GAP comment stands in the schema, the deviation is deliberate and **not a bug**; where the table says "no GAP comment", no decision is on record. (The former feature doc `032-schema-followup.md` was deleted when the issue closed; details in the git history.)

**Note on WZB (ingested 2026-05-08):** the 667th file, added with the Wenzelsbibel, conforms to both stage 1 (tei_all) and stage 2 (mhdbdb) and therefore does not fall under the baseline. WZB uses none of the GAP patterns from the table above.

Earlier errors (all fixed by migration):

| Error | Fix |
|--------|----------|
| `@meaningRef` (5.9M) | → `@ana` (phase B1) |
| `@wordRef` (7.5M) | → `@corresp` (phase B2) |
| `<seg type="pc">` (1.4M) | → `<pc join="left\|right">` (phase C1) |
| `<l>` in 18 prose texts (86k) | → `<lb/>` (phase C2) |
| `<author>` after `<title>` in `<monogr>` | order corrected (phase A2) |
| `<suppplied>` typo | → `<supplied>` (phase A3) |

### TEI conformance: 5 criteria (TEI P5, chapter 24)

| # | Criterion | Status |
|---|-----------|--------|
| 1 | well-formed XML | ✓ |
| 2 | valid against the TEI schema | ✓ |
| 3 | conformant with the TEI abstract model | ✓ |
| 4 | correct TEI namespace | ✓ |
| 5 | documented via ODD or an equivalent | ✓ (TEI-MODEL.md + mhdbdb.rnc) |

**Two-stage validation:**
- **Stage 1:** `tei_all.rng` = the TEI P5 conformance test (criteria 1-4). Baseline: 653/692 green (653/688 until 2026-12-16, none of the four COR books validates; 632/667 until 2026-11-26, the 21 BRE witnesses validate).
- **Stage 2:** `mhdbdb.rnc` = the MHDBDB stamp. It covers all patterns in the existing data, including the 39 tei_all deviations (table above). Baseline: 692/692 green.

`mhdbdb.rnc` is **not a strict subset** of `tei_all.rng`: it is stricter on some points (enumerated `@type` values, more restrictive child elements) and more permissive on others (the GAPs). The two stages check different properties and are complementary, not redundant.

### Authority files status (8 files, entries counted 2026-12-18)

| File | Entries | Validation |
|-------|----------|-------------|
| lexicon.xml | 43,713 lemmata (+4 WZB 2026-05-08, +125 #115 stubs 2026-07-02, -1 hasenblâse #363 2026-09-10, -165 #228 2026-09-24, -3 #228 digits 2026-10-01, +1 briech #554 2026-10-15, +1 Minne #216 2026-11-08, +1 gesprinc #147 2026-11-27) | tei_all ✓ · mhdbdb-authority ✓ |
| variants.xml | 42,461 variant entries (259,635 forms) | tei_all ✓ · mhdbdb-authority ✓ |
| persons.xml | 211 persons | tei_all ✓ · mhdbdb-authority ✓ |
| works.xml | 609 works (+1 work_WZB, +1 work_WLK #237 2026-09-24, +21 work_BRE_* #147 2026-11-27, +3 work_COR_* #139 2026-12-17) | tei_all ✓ · mhdbdb-authority ✓ |
| concepts.xml | 568 categories | tei_all ✓ · mhdbdb-authority ✓ |
| genres.xml | 615 categories | tei_all ✓ · mhdbdb-authority ✓ |
| names.xml | 90 categories | tei_all ✓ · mhdbdb-authority ✓ |
| contributors.xml | 53 persons + 2 orgs (project-internal MHDBDB team register since #83) | tei_all ✓ · mhdbdb-authority ✓ |

Migration scripts: run once in phases F-K, since the close of #32 they live in `scripts/_archived/` or in the git history.
Schema: `schema/mhdbdb-authority.rnc` (source) → `schema/mhdbdb-authority.rng` (generated)

Clean-ups carried out:
- 3,422 genre `<ref>` → 870 `<ptr/>` (deduplicated, parent refs removed)
- 368 `<note type="identifiers">` unwrapped, 176× `gnd`→`GND`
- 209 denormalized `<listBibl>` removed from persons.xml
- 4 UUID person IDs → numeric, 1 person newly created (Schweizer Anonymus)
- 225 orphaned references removed (154 variants, 61+10 lexicon)
- Frauendienst/Frauenbuch split (work_6/work_7)

### Known encoding exceptions and open data gaps (#133)

A consolidated list of all deliberately non-normalized islands of data and of the known gaps. **Maintenance rule:** every new ingest and every new deliberate exception gets an entry here with its reason and tracking issue, otherwise shadow heterogeneity grows unseen (a finding of the documentation health check of 2026-06-05).

| Exception / gap | Affected | Reason | Status / tracking |
|------------------|-----------|-------|-------------------|
| schema GAPs 1 to 9, 11, 13 and 14 (`schema/mhdbdb.rnc`) | the corpus files in the category table above, except where it says "no GAP comment" | existing data; migration disproportionately expensive or semantically risky: documented exceptions to the data-before-schema rule | permanent; commented in the schema as GAP |
| ARI/PD-001 domain elements | 6 ARITHMETIC manuscripts (not yet in the corpus) | 12 non-schema element classes + 24 `div/@type` + 7 `hi/@rend` values from Carina's arithmetic books; without PD-001 they would fail stage-2 validation | decided 2026-05-08: domain tags go into the schema (DECISIONS.md § PD-001); the schema extension is on `main` since `b59350bb5` and the six converted files lie in `ingest/ari/`; only the ingest is pending, waiting on Carina's metadata → #92 |
| lexicon.xml backfill | remaining 395 dangling refs / 108 IDs (category B: sense curation, category C: typos/homographs) | the WZB forward ingest stamped lemma IDs into the corpus only; category A (125 entries) was stubbed on 2026-07-02 via `backfill-lexicon.py` | open → #115 (B/C curatorial, KZW/Julia) |
| CoReMA annotation | COR_BS1, COR_GR1, COR_M11, COR_W1 | no `@pos`; `@ana` on 74,265 of 74,702 lemmatized words (2026-12-21): everywhere the lemma has exactly one sense, the others in context; without it 437 uncertain ones (129 in COR_BS1, 161 in COR_GR1, 58 in COR_M11, 89 in COR_W1); 912 lemmatized words without `@corresp` (2026-12-23) | open → #139 |
| Weingrüße headers | 21 `BRE_*` texts | no `<biblStruct>` and no `<normalization>`: transcriptions from the Brevitas wiki, whose page the `<bibl type="digitalIntermediary">` cites; the bibliographic record stands in `works.xml` | the missing `<biblStruct>` decided 2026-12-01 (#147); for `<normalization>` there is no decision on record |
| WVV stanza anchors | WVV, 23 stanzas | unusual Linecode template, anchors missing (#23 follow-up) | **solved** 2026-07-08 (#110): the 4 open places contained 11 header-separated verse blocks, each is now an `<lg type="stanza">` of its own; WVV has 489 stanzas, token stream byte-identical |
| editorial `<div>` shell | HUG, KLA, PL1-PL3, MBS series | follow-up from the manual TEI review (#30) | **closed** 2026-11-13 (#138): VUS and RUR stay without a shell (KZW, 2026-11-11); the rest continues in #139 (MBS) and #470 (stanza numbers in the verse text) |
| prose policy `<l>` vs. `<lb/>` | 3 texts (APO, HMT, HH) | phase C2 converted 18 texts, for the remaining candidates the policy was unclear | **solved** 2026-07-03 (#143): the 3 are converted, the other candidates are verified verse composition and keep `<l>` (§8.1) |
| WZB `@meaningRef` (historical) | WZB | legacy annotation of the first delivery | **solved**: migrated to `@ana` |

---

## 11. Versioning

**Source of truth for the index versions.** All other promptotyping docs (DATA-MODEL.md, DEVELOPMENT.md, CONTRACTS.md, INDEX.md §Status, TEI-MODEL-AUTH-FILES.md) point at this table and name only generic placeholders in their code snippets (`X.Y.Z`, `"1.x.x"`). To maintain on every index bump: here, in `corpus-loader.js`, in the build script, in INDEX.md §Status (see memory `feedback_index_version_bump`).

| Artefact | Version | Date |
|----------|---------|-------|
| this document | 1.0.0 | 2026-04-10 |
| POS tagset | 1.0 (19 tags) | 2026-03 |
| Corpus Index | 4.5.6 | 2026-12-23 |
| Authority Index | 1.11.12 | 2026-12-23 |

The two schemas (`schema/mhdbdb.rnc`, `schema/mhdbdb-authority.rnc`) carry no version number; their history is `git log schema/`. Until 2026-11-30 this table listed versions for them (1.0.0 and 1.2.0) that no file carried and nobody maintained, which is why "authority schema 1.2.0" still appears next to #378 elsewhere.

---

## 12. Conventions for new ingests

When new texts are ingested, the following defaults hold for editor attribution and credits. They add to the minimum requirements from §9.

**Always the same (in every new file):**

1. **Authority block** in `<publicationStmt>/<authority>`: three entries in this order (coordinator first, then the founders chronologically):
   - `<persName role="coordinator" ref="contributors.xml#contrib_003"><forename>Katharina</forename><surname>Zeppezauer-Wachauer</surname></persName>`
   - `<persName role="founder" ref="contributors.xml#contrib_001"><forename>Klaus M.</forename><surname>Schmidt</surname></persName>`
   - `<persName role="founder" ref="contributors.xml#contrib_002"><forename>Horst</forename><surname>Pütz</surname></persName>`
2. **Collective team attribution** in `<titleStmt>/<respStmt>`:
   - `<orgName ref="contributors.xml#mhdbdb-team">MHDBDB-Team (vollständige Liste in contributors.xml)</orgName>`

These building blocks were set by the migration script `scripts/_archived/migrate-header-credits.py` on 2026-04-15, in every corpus file of that day; WZB was not yet among them. It received only the team attribution at the branch merge on 2026-05-06 (`48204f386`) and got the authority block on 2026-10-05, copied unchanged from the other files. Since then both building blocks are identical in every file (692 on 2026-12-17, the 21 Weingrüße of #147 and the four CoReMA books of #139 included). For new ingests simply copy them from an existing file or from `schema/examples/corpus.example.tei.xml`.

**Do not write the full contributor list into the header.** The editors who historically worked on the existing texts live in `contributors.xml` and are covered by the collective `mhdbdb-team` reference. The header stays lean.

**Specific lead editors in a new ingest:** if a new text has one or more lead editors in today's sense (as Brom has for TKR/TKA/VTC/PUC or Woesner for JT), then:

1. create a new `<person xml:id="contrib_NNN">` with `@role="lead-editor"` in `contributors.xml` (IDs continue from the last one assigned).
2. add a second `<respStmt>` next to the collective one in the new corpus header:

   ```xml
   <respStmt>
     <resp>Hauptbearbeitung</resp>
     <name role="lead-editor" ref="contributors.xml#contrib_NNN">Vorname Nachname</name>
   </respStmt>
   ```

3. run both validation stages: `contributors.xml` against `mhdbdb-authority.rng`, the new corpus header against `mhdbdb.rng`.

**Non-lead editors (single contributions):** anyone who worked on a single text as an editor but should not be visible as lead editor (`<resp>Hauptbearbeitung</resp>`) is recorded only in `contributors.xml` as `<person role="editor">`, without needing a separate `<respStmt>` in the corpus header. Visibility through the collective `mhdbdb-team` reference is enough.

**External providers of primary texts** (Harsch/Bibliotheca Augustana, Gloning/Kochbuchkorpus, Klug/Pflanzendissertation, or institutions such as Akademie Mainz / ETC Virginia / Kompetenzzentrum Trier / TITUS Frankfurt) are **not** recorded in `contributors.xml`: they are already documented in the `<sourceDesc>/<listBibl>/<bibl type="digitalIntermediary">/<respStmt>` of the respective corpus header (see ADR-012, issues #35-#40); the CoReMA books name them in the `titleStmt` as well. `contributors.xml` is deliberately limited to MHDBDB-internal participation.

---

## References

### Project-internal
- [CONTRACTS.md](CONTRACTS.md) -- cross-system contracts (position counting, normalization)
- [DATA-MODEL.md](DATA-MODEL.md) -- authority file schemas, index structure
- [ARCHITECTURE.md](ARCHITECTURE.md) -- technical components, data flow
- [POS-TAGSET.md](POS-TAGSET.md) -- the canonical `@pos` reference (tag table, compound rules, legacy mapping, corpus distribution). This is the citable source of truth, see §5
- `.gemini/skills/pos-disambiguator/SKILL.md` -- the operational disambiguation workflow as an agent skill. It documented the tagset too until POS-TAGSET.md was split out on 2026-06-17; for the tagset itself use that file
- `schema/examples/corpus.example.tei.xml` -- maximal corpus example (validated against tei_all.rng)
- `schema/examples/authority-*.example.xml` -- authority file examples (validated against tei_all.rng + mhdbdb-authority.rnc)
- `schema/tei_all.rng` -- TEI P5 4.11.0 RELAX NG schema (committed in the repo, no download needed)

### TEI P5 specification
- [att.linguistic](https://www.tei-c.org/release/doc/tei-p5-doc/en/html/ref-att.linguistic.html) -- `@lemma`, `@lemmaRef`, `@pos`, `@msd`, `@join`
- [att.global.analytic](https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-att.global.analytic.html) -- `@ana` (replaces `@meaningRef`)
- [element `<w>`](https://www.tei-c.org/release/doc/tei-p5-doc/en/html/ref-w.html) -- word element
- [element `<pc>`](https://www.tei-c.org/release/doc/tei-p5-doc/en/html/ref-pc.html) -- punctuation element (replaces `<seg type="pc">`)
- [element `<l>`](https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-l.html) -- "a single line of verse" (not for prose)
- [element `<lb/>`](https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-lb.html) -- "line beginning" (for line breaks)
- [chapter 24: Conformance](https://tei-c.org/release/doc/tei-p5-doc/en/html/USE.html) -- the 5 conformance criteria

### Comparable projects
- [DTABf (Deutsches Textarchiv)](https://www.deutschestextarchiv.de/doku/basisformat/) -- gold standard for historical German texts
- [MENOTA (Medieval Nordic Text Archive)](https://www.menota.org/HB3_ch11.xml) -- medieval texts with custom namespace extensions
- [ReM (Referenzkorpus Mittelhochdeutsch)](https://www.linguistics.rub.de/rem/) -- MHG corpus with the HiTS tagset
