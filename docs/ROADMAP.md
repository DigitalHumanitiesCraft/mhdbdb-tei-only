# Roadmap

Strategic priorities for the MHDBDB TEI Repository. Last full pass 2026-10-05, latest partial update 2026-12-23 (doc check). Which line changed when is in `git log docs/ROADMAP.md`, not here: a list of partial updates in this header would be a chronicle like the "Recently Completed" table #316 removed.

See [Issue #44](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/44) for the full triage matrix with per-issue status.

## Now: decisions dominate

**Measured 2026-12-23 over all open issues: 83 open, the evergreen #44 and 82
others. Of those 82: 64 `auto:blocked`, 8 `auto:frozen`, 6 `auto:pair` and 4
`auto:full`.** Seventy-two of the eighty-two wait for a person or a date, so the
backlog is mainly a decision backlog. (On 2026-10-05 a session could move 24 of
89, most of them `auto:checkin`, a label merged into `auto:pair` on 2026-11-04.)
The numbers change with every ticket, so re-measure them (`gh issue list --state
open --limit 300 --json labels`, or the daily matrix in #44) rather than quoting
this paragraph.

**The annotation series have reached their target values, and what is left of
them are decisions plus a few named repairs.**

- `stat` (#369) applied 7,760 of 7,855 cases and held back 95. KZW's review of
  those 95 (#371, 2026-09-15) was applied with PR #456 on 2026-09-21: 76 tokens
  annotated. Measured on 2026-10-05, 19 tokens of the forms `stat`, `stât`,
  `stät`, `stát` still carry no `@lemmaRef`, in 13 files. They are the 17 cases
  KZW left open and the 2 that would need a new lemma, and both groups sit with
  her. #371 waits on her decision on them (question of 2026-09-21).
- `minne` (#216) applied 5,435 tokens and held back 1,547. The NAM lemma
  "Minne" (`lemma_79830`, 321 tokens in 55 texts, the seven WVV address cases
  among them), the repair case `MR2_27022210102100_5` and the rule in
  POS-TAGSET.md §8 followed on 2026-11-08 with #691. Still open: four reading
  cases with KZW, the three *minne* after *frô* in RVBR (held back by #691; the
  *frô* tokens themselves carry `lemma_7260` since 2026-09-07) and the `GWTK`
  suspects.
- Series 3 (`sere`, `not`, `nam`, `leit` and the rest of the list from PR #210)
  does not start while two series wait on editorial feedback.

**#28 (foreign language) has its pre-check done and both announced steps
of its own.** On 2026-09-23 the 26 lemmata with more than 500 attestations were checked
against corpus context, existing annotation and a dictionary each: 16 borrowed,
1 Latin quotation word, 7 not foreign at all, 2 uncertain. One question went to
KZW: does "UR no" from 2026-07-29 also hold for the origin layer in the lexicon?
Two steps were announced in the same comment as not waiting for that answer.
One is done: the unattested sense copies at `engebrechen` and `gebrechenhaft`
(KZW's decision of 2026-09-10) were removed on 2026-10-09, authority index
1.9.21. The other followed on 2026-11-08 with #687: the list of Latin attestations
for layer A (`ingest/foreign-lang/28-schicht-a-belegliste.csv`). Ready-made Latin
gloss lists do not exist, so the glosses would be hand work (Julia, 2026-11-12); the
question on layer B is still with KZW.

**Some tickets carry no work of ours any more, only an acceptance or one
answer:** #251 and #58 had their remaining work merged on 2026-10-18 (#619
shows the selected word forms for #251; #619, #630 and #633 changed the
document search cards for #58); #251 waits on Julia's acceptance, Julia accepted #58 on 2026-10-19, and each has one
question to KZW: for #251 whether the counter question of 2026-07-30 can be
dropped, for #58 where the link to the full text sits on the card. #193 was
closed on 2026-10-05 with release v1.1.0.

**Redundancy in the TEI headers is generated rather than maintained since
#399.** For `handschriftencensus`, `GND` and `wikidata` `works.xml` is the master
and `scripts/sync/sync_tei_headers.py --works --check` gates the mirror in
`data-integrity.yml`; on 2026-10-05 it reported 667 of 667 files in agreement.
The contract is [CONTRACTS §F.4](CONTRACTS.md#f4-work-identity-worksxml-leads-the-tei-header-mirrors).
`mwb-sigle` stayed header-owned, because the MWB assigns its sigles per
manuscript redaction while `works.xml` knows identifiers per work only; #404
decided on 2026-10-09 to keep it that way.

**What lies with KZW is generated at the top of #44** since 2026-10-09, with
each open question as a link. The hand-kept triage #406 that stood here before
was closed that day.

## Next: pings to people

**Who is waiting on whom is generated daily into the body of
[#44](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/44)**, from the
`wait:*` labels, by `scripts/audit/build-issue-matrix.py`. Read it there. A
hand-maintained copy stood here until 2026-09-02 and drifted, as an ungenerated
copy of a generated list does.

One row does not fit into #44 and therefore stays here, because it has no issue to
carry a label:

- **Putting Brom and Nieser in touch** (chsteiner, to Vlastimil Brom and Florian
  Nieser). Brom asked about own or fine-tuned language models on MHDBDB data;
  ParzivAI is the nearest answer and interesting for both sides. State of play in
  [RESEARCH.md → Downstream Reuse and Related Projects](RESEARCH.md#downstream-reuse-and-related-projects)

## Waiting for KZW: the POS workflow

**#27** (POS workflow) and **#18** (multi-lemma plus PoS search) have been
`auto:blocked` on KZW since December 2026. In #27 she has the measurement for the
pass over the undifferentiated CNJ tokens (2026-12-12) and four questions of rule
for the part-of-speech pass (2026-12-17). #18 depends on #27: measured on
2026-08-10, 28.4 percent of the 7,532,982 position-counted tokens carried a
compound tag.

## Frozen

**#63** (update of the concept system) is `auto:frozen` until 2027-05-01, the start of the character project whose work package 4 is the revision of the concept system (2026-10-10). The gaps from #498 and #423 stay noted in the issue.

## Future: needs design, or waiting for a trigger

| # | What | Key question |
|---|------|-------------|
| #92 | ARITHMETIC ingest: stage 0 is built and the six manuscripts are converted in `ingest/ari/`, the schema extension (PD-001) is on `main` | Carina's metadata per manuscript, open since 2026-05-16 |
| #139 | ingest the CoReMA corpus: pilot of Bs1, GR1, M11 and W1 as proposed by Helmut Klug; H2 left the pilot on 2026-10-09 and nothing replaces it, the sigles stay `COR_*` (both chsteiner, 2026-11-05); stage 0 is built in `ingest/cor/` (#689, 2026-11-08), licence CC BY 4.0 (#695); all four books carry lemmata since 2026-12-16 and are in `tei/` since 2026-12-17 (GSP replaced by `COR_M11` and out of search and counts since 2026-12-21); new variant types since 2026-12-17 (#831), 912 words still without `@corresp` (2026-12-23); `@ana` since 2026-12-21 where the lemma has exactly one sense, and the others in context (74,265 of 74,702 words together, 437 uncertain ones left open; chsteiner, 2026-12-21), after which CoReMA counts as finished for the order of the next cookbooks (chsteiner, 2026-12-18), and separately `@pos` | Julia: the sample of 50 senses from M11 (asked 2026-12-22). KZW: the wording of the note on machine annotation, the open GSP forms, and the review packages with the undecided words |
| #141 | Borte ingest: Alan's metadata arrived on 2026-11-11 and are complete against the required fields (2026-11-13) | whether the edition text (Ridder/Ziegeler 2020) may go in under CC BY 4.0 or stays `restricted` (asked 2026-11-17); KZW has handed that question and the ingest, as a teaching project, to Alan (2026-11-18) |
| #118 | language stages in the TEI headers: the two first-ranked sources of the concept are empty (no header dating, only print years in `works.xml`), the virgule marks 16 texts as a calibration set | KZW's two remaining questions (2026-10-21): are the thresholds 1350/1450 tenable, and which source wins when Verfasserlexikon, edition and Handschriftencensus disagree; the format questions are decided. The dating is no mechanical procurement, because the headers carry Handschriftencensus work ids, not manuscript ids (correction of 2026-10-21) |
| #109 | FWF single project (deep corpus analysis, NER pipeline, phonetic rhyme analysis, visualizations): proposal by KZW, small budget, max. 50 % external funds | whether the proposal has been submitted and still needs technical clarifications from us (asked 2026-10-09) |

**Index size and a splitting strategy** stands here without an issue number, and
that is deliberate: the budget question of #111 is **decided and gated**, and the
issue is closed. [ADR-019](DECISIONS.md) sets 50 MB gz / 200 MB raw for the corpus
index, `scripts/audit/check-index-budget.py` measures it in `data-integrity.yml`.
Measured 2026-10-05: 42.22 MB gz, **84 percent** of the budget, 7.78 MB of
headroom. No field is pre-selected. ADR-019 fixes only the rule for choosing: the
breached axis names the field (gz → `texts[].lemmata`, raw → `texts[].words`). The
next trigger is a feature, not a date: #27 and #109 breach the budget in every
combination of their estimates.

It sits outside the table for the same reason as the paragraph above: a row in a
table whose first column is `#` has to carry a number, and this point no longer
does. Writing prose into that column instead would leave `pruefe_roadmap()`
structurally blind to the row, and a gate that a text edit can switch off is worse
than a formatting inconsistency.

## What is finished lives in the JOURNAL

This file looks forward. What is completed stands chronologically and with
reasoning in [JOURNAL.md](JOURNAL.md), older entries in
[journal-archive.md](journal-archive.md). Until 2026-08-02 a table „Recently
Completed" stood here as well; keeping a second chronicle next to the JOURNAL
did not work and was given up (#316).

The same happened again on a smaller scale and was cleaned up on 2026-10-05: two
sections from July (the search semantics session of 2026-07-29 and the post-merge
care after 2026-07-08) had stayed here as retrospectives. Their content is in
journal-archive.md under 2026-07-08, 2026-07-09, 2026-07-29 and 2026-07-31.

## Strategic Direction

1. **TEI model consolidation done** – the target model (#32) is fully implemented, the #32 follow-up is complete at 17/17 (P1-5 with 3 context-specific enum patterns for `idno/@type`, plus the WZB shelfmark, the stage 1 PI cleanup, the CI push trigger). Both schemas written (`mhdbdb.rnc`, `mhdbdb-authority.rnc`), every corpus and authority file validated (CI, `data-integrity.yml`). Target models: [TEI-MODEL.md](TEI-MODEL.md) + [TEI-MODEL-AUTH-FILES.md](TEI-MODEL-AUTH-FILES.md). Architecture Decision Record: [ADR-013 "Data Consolidation Before Schema Relaxation"](DECISIONS.md#adr-013-data-consolidation-before-schema-relaxation).

2. **TEI data quality** – the structural fixes of the first half of 2026 (#23, #26, #30, #85, #110) and the Wenzelsbibel ingest (#34) are closed. The active workstreams are the content-word homograph series (#216, and #371 after `stat` #369 was closed on 2026-10-10), corpus cleanup tickets such as #252, #390 and #470, and the ingests waiting in the table above (#92, #139, #141).

3. **Playground TEI text analysis** – release 1 (#87 to #90) was closed on 2026-05-11, and the concept distribution of release 2 is live (`concept-distribution.js`, see FEATURES.md). Release 3 (POS shares) depends on #27 and waits with it.

4. **FAIR data and citability** – the static JSON API (#45) and the Zenodo concept DOI (#91) make MHDBDB data externally citable and programmatically accessible. Two versions are archived under it: v1.0.0 (2026-06-10) and v1.1.0 (2026-10-05). This enables external collaborations (MWB, Wörterbuchnetz, a ZfdG submission).

5. **Frontend refinements** – reader (#17 ✅), UI polish (#20 ✅), the reading view render policy (#101 ✅ 2026-05-12, Julia) and lemma linking to MWB and Lexer (#73 ✅ 2026-05-12) are complete. The dead-code cleanup of the upload UI is done (#314, 2026-07-31): about 2,200 lines across 19 files, three of them entirely.

6. **Advanced search** – PoS-based search (#18) waits with #27 for KZW; foreign language search (#28) is in its data phase, see „Now".
