# Rontzier, Kunstbuch von mancherley Essen (1598): paratexts (delivered source, not normative)

> Not corpus data. Normative are only [`tei/`](../../tei/) and
> [`authority-files/`](../../authority-files/). This file is **not validated, not indexed,
> read by no build script** and never cited as evidence for the current data state. It is
> source material for the planned ingest in
> [#730](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/730).

## Provenance and licence

- **Content:** the paratexts of Frantz de Rontzier, *Kunstbuch von mancherley Essen*
  (Wolfenbüttel 1598, VD16 R 3016): title page, coat of arms, dedicatory preface, register
  and colophon. The recipe text itself is not in this file.
- **Transcribed and delivered by** Ralf René Vitasek
  ([ORCID 0009-0007-4677-5679](https://orcid.org/0009-0007-4677-5679), Fyndling.de) as an
  e-mail attachment to chsteiner on 2026-12-07. The file here is the attachment, unchanged.
- **Copy transcribed from:** Österreichische Nationalbibliothek, Alt Prunk *44.S.114, per
  the `COPY` line of the file header.
- **Licence:** CC BY 4.0, stated in the `LICENSE` line of the file header. The print of 1598
  is in the public domain.

The transcription rules and the meaning of every marker (`|SCAN:n|`, `##`, `{rot}`, `‹…›`, `⸗`,
`[Kolumnentitel]`, `[Kustode]`, `[Signatur]`, `[Abbildung]`, `[sic]`, `[?]`) are explained in the header lines of the file
itself and are not repeated here.

## File

| File | Bytes | SHA-256 |
|---|--:|---|
| `rontzier_paratexte.txt` | 23,861 | `2f64c70eb7368c947f719c8e0f7c9c8a99eaed335b8a66d5b55fce28f28808e5` |

UTF-8 without BOM, CRLF line endings. `sources/.gitattributes` sets
`rontzier/*.txt -text`, so the SHA-256 above can be checked on the blob. **Never edit the
file**: corrections go into the TEI at ingest, not into the source.

## Contents (measured on 2026-12-07)

- 722 lines: 10 header lines, then 25 `|SCAN:n|` blocks, scans 7 to 14 (title page, coat of
  arms, preface) and 553 to 569 (register, colophon).
- The register (scans 553 to 568) has 462 entries in three tab-separated columns: `Eſſen`
  (a number as printed), title, `Blat` (printed page number).
- 460 of the 462 entries carry a number in the `Eſſen` column, and these numbers sum to
  2,680. The two entries without a number are both "Wie man Obſt …" (file lines 669 and 707).
- 10 readings are marked `[?]` as uncertain, 4 places `[sic]` as printing errors (counted
  below the header, whose legend names each marker once).

**Settled on 2026-12-07:** the delivery note for the recipe text gives 2,678 as the sum of
that column, which is also the highest recipe id in the TEI (`ron-2678`). The column in this
file sums to 2,680. The transcriber explained the difference in
[#730](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/730) on 2026-12-07,
and his segmentation register (`protokoll/ron_register.tsv`, next section) records it: he set
"Gedempfft Ochſenfleiſch zumachen" (Blat 24) to 4 instead of the printed 8, because the text
has four recipes there, and gave each of the two "Wie man Obſt …" entries a 1. That is
2,680 − 4 + 1 + 1 = 2,678. The file in this folder stays as printed.

## Segmentation protocol (`protokoll/`)

Five tab-separated files in which the transcriber recorded how the recipe text was cut into
recipes and numbered, in the state the TEI was generated from. They are the protocol asked
for in #730. They do not explain every unassigned number: 10 of the 49 lie in groups that
have a row in `ron_partial.tsv` or `ron_print_skips.tsv` (1323 to 1330, 348, 2596), the other
39 lie in six groups without such a row (175 to 190, 1135 to 1153, 1670, 1930, 2142, 2576),
and the 7 sub-numbers (`ron-0961a` and so on) appear in none of the five files. The reason
for each unassigned number is in the transcriber's e-mail of 2026-12-07 (comment of 2026-12-07,
12:55 UTC, in #730), not in this repository.

- **Source:** the five code blocks of the comment by `neongrau` in #730 of 2026-12-07,
  15:13 UTC, taken from the comment text as `gh issue view 730 --json comments` returns it.
  Each block is saved as one file with LF line endings and a final newline. The comment is the
  original here, there is no separate attachment.
- **Licence:** the transcriber's release covers the transcription, under any licence the
  project needs (e-mail of 2026-11-23, recorded in the body of #730). The protocol is not
  named in it. He posted it publicly in #730 for this project.

| File | Lines | Bytes | SHA-256 | What it records |
|---|--:|--:|---|---|
| `ron_register.tsv` | 465 | 15,279 | `fc5e920dd1e49532532257819dfcc966a236c4003865c7ce327dc58433c93e49` | the printed register read from the scans, with the number range per group |
| `ron_partial.tsv` | 15 | 1,496 | `f92ae2fc13d80492ceb3499c234fead04a3df0f1e99023407e533ba388fd7986` | groups with an overridden recipe count or missing scan pages |
| `ron_print_skips.tsv` | 2 | 167 | `4761118c38d128997cfdcbca6a612381223cd18fcdc7cef22b1e5b484a3f0aab` | groups in which the print itself skips a number |
| `ron_heading_fixes.tsv` | 444 | 33,712 | `aa3bb8670a2ee6fbd738488bb92f88a6980df31f3af53e2340de7aa9aad649a8` | headings corrected against the scan |
| `ron_start_fixes.tsv` | 417 | 11,296 | `6bca1bf3636d15671160e1c14741ac9f7ff6a491abafd53718fd38647bd76df8` | recipe starts set or removed by hand |

Measured on 2026-12-13 against the TEI at the pinned commit (below): the `anzahl` column of
`ron_register.tsv` sums to 2,678 over 462 groups, three rows carry a reason for deviating
from the print, the group "Gedempfft" covers `ron-0081` to `ron-0084` and all four are in the
TEI, and `ron-1323` to `ron-1330` are among the 49 unassigned numbers (the printed 10 at
Blat 281 kept as number range for two recipes, as the transcriber states).

## Where the recipe text is

The converted draft (stage 0, no corpus text) is in [`ingest/ron/`](../../ingest/ron/README.md).
The source itself is not in this repository. The TEI of the whole book is public in `neongrau/fyndling-tei`,
pinned for #730 at commit `27a5b137e3c66fbf792c341fca1d27275df6aaf8`, file
`tei/books/rontzier.xml`. What was measured on it is recorded in the thread of #730.
