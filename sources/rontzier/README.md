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

**Open:** the delivery note for the recipe text gives 2,678 as the sum of that column, which
is also the highest recipe id in the TEI (`ron-2678`). The column in this file sums to 2,680.
The difference of 2 is not explained yet. It is a question for the transcriber and has to be
settled before the register is used to check the recipe count.

## Where the recipe text is

Not in this repository. The TEI of the whole book is public in `neongrau/fyndling-tei`,
pinned for #730 at commit `27a5b137e3c66fbf792c341fca1d27275df6aaf8`, file
`tei/books/rontzier.xml`. What was measured on it is recorded in the thread of #730.
