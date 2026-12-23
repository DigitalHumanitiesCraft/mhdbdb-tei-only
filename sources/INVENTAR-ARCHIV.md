# Inventar des Legacy-Textarchivs

Verzeichnis dessen, was im MHDBDB-Textarchiv liegt und **nicht** im Repo ist. Zweck: wenn bei
einer Korpusfrage Unklarheit auftaucht, soll auffindbar sein, ob es dazu noch einen Scan, eine
Vorstufe, eine Lesefassung oder eine Editions-PDF gibt, ohne dass jemand 9 GB durchsucht oder
einen Druck aufschlägt. Seit 2026-09-22 stehen unten auch die Bestände, die **nicht** aus diesem
Archiv stammen und trotzdem außerhalb des Repositoriums liegen.

## Zugriff: alles liegt lokal bei KZW

> Das Archiv liegt **ausschließlich auf Katharina Zeppezauer-Wachauers OneDrive**, im
> MHDBDB-Sharefolder-Backup:
>
> ```
> MHDBDB_Inhaltliches/Texte/
> ```
>
> Kein Netzlaufwerk, kein Repo, kein Zenodo-Deposit, keine Online-Kopie. **Jeder Zugriff läuft
> über KZW.** Dieses Inventar ist der Katalog dazu: hier nachsehen, dann anfragen.

- **Stand:** aufgenommen 2026-07-30.
- **Umfang:** 19.808 Dateien, 9,1 GB.
- **Dateiweises Verzeichnis:** [`archiv-inventar.csv`](archiv-inventar.csv), 5.037 Zeilen.
  Enthält alles außer den 14.771 FineReader-Projektdateien. Spalten: `folder`, `file`, `ext`,
  `kategorie`, `bytes`, `geaendert`.
- **Was daraus im Repo ist:** 306 codierte Ingest-Dateien (26,0 MB) in
  [`linecode/`](linecode/) plus `legacy-tooling/linecode-generator.dot`, und seit 2026-11
  die Mantis-Textliste als CSV und Screenshot in
  [`mantis-textliste-2017/`](mantis-textliste-2017/README.md) (Inventarzeile 5008, das HTML
  selbst bleibt im Archiv). Alles andere nicht.

## Was drin ist, nach Kategorie

| Kategorie | Dateien | Größe | Im Repo? |
|---|---|---|---|
| OCR-Artefakte (`.frdat`, `.aux`, `.dat`, `.opt`, `.hdr`, `.lock`) | 14.771 | 7.446 MB | nein |
| Scans (`.tif`, `.jpg`, `.bmp`, `.png`) | 2.858 | 1.145 MB | nein |
| Text (`.txt`, `.doc`, `.rtf`, `.docx`, `.dot`, `.wbk`, `.xml`) | 1.936 | 358 MB | teilweise, siehe unten |
| PDF | 215 | 171 MB | nein |
| ZIP | 28 | 162 MB | nein |

82 % der Masse sind FineReader-Projektinnereien. Der eigentliche Inhalt ist klein.

## Ordnerübersicht

| Ordner | Dateien | Größe | Was drin ist |
|---|---|---|---|
| `ERLEDIGT` | 17.373 | 8.320 MB | abgearbeitete Texterfassung, Quelle der 302 codierten Dateien; eigene Untergliederung unten |
| `Neue Texte (zu bearbeiten)` | 772 | 375 MB | nie ingestierte Transkriptionen, Liedersaal, Zweter, Spruchdichter → #264, #265 |
| `Neue Texte Margret` | 801 | 174 MB | überschneidet sich stark mit dem vorigen, dazu Marner- und Mantel-Material |
| `Neue Texte Klaus` | 182 | 150 MB | **enthält 4 codierte Dateien** (im Repo), dazu Prosa- und Fachtexte → #266 |
| `Neue Texte Katharina` | 552 | 139 MB | Buch der Natur, Lucidarius, Seifried Helbling, Gloning-Kochtexte → #263 |
| `FnhdC` | 93 | 99 MB | Bonner Frühneuhochdeutschkorpus, **lizenzrechtlich gesperrt**, siehe unten |
| `(root)` | 3 | 21 MB | `Gesammtabenteuer_Band1.pdf`, `Ersetzungen.doc`, `linecode Generator.dot` |
| `Sonstiges` | 15 | 3 MB | Stuttgart/Braun-Zuarbeit, Todo-Listen 2014 und 2015 |
| `Sicherheitskopie Textliste MANTIS` | 16 | 0,1 MB | gespeicherte HTML-Ansicht der alten MantisBT-Textliste |
| `Scanarbeiten, Verwaltungstechnisches` | 1 | 0 MB | ein Word-Dokument |

## Innerhalb von `ERLEDIGT/`

| Unterordner | Dateien | Größe | Inhalt |
|---|---|---|---|
| `Alte Texte` | 5.268 | 2.478 MB | 405 Textdateien (davon viele codiert, im Repo), 311 Scans, FineReader-Projekte `RF`, `SUW`, `ML1`–`ML26` |
| `MR1` | 1.492 | 3.711 MB | FineReader-Projekt, kein Text-Output |
| `FLG1` | 1.955 | 755 MB | FineReader-Projekt, kein Text-Output |
| `RVB1` | 5.205 | 547 MB | FineReader-Projekt, 9 Scans, 2 PDF |
| `König vom Odenwald` | 770 | 190 MB | 682 OCR-Artefakte, 58 Scans, 30 Text (inkl. `KVO.txt` codiert) |
| `Der Marner` | 242 | 103 MB | 236 Seitenscans, 6 Text (`MML`, `MRL`, `MRS` codiert) |
| `Heinrich von dem Türlin, Der Mantel` | 350 | 83 MB | FineReader-Projekt, 48 Scans |
| `Der Mantel`, `Der Mantel Bilder` | 349 | 83 MB | FineReader-Projekt und 47 Seitenscans |
| `Jenaer Meißner` | 80 | 56 MB | 78 Seitenscans, `DJEM` codiert |
| `Frauenlob_Bd2` | 310 | 55 MB | 196 Seiten-PDFs, 110 Scans, 4 RTF (eines davon codiert, im Repo) |
| `Textexport-Dateien_Feb2017` | 644 | 49 MB | Volltextexport 2017, siehe unten |
| `Der junge Meißner` | 91 | 19 MB | 87 Seitenscans, `DJUM` codiert |
| `Rumelant von Sachsen` | 139 | 12 MB | 134 Seitenscans, `RLS` codiert |
| `Tannhäuser` | 103 | 12 MB | 16 codierte Teilstücke plus Gesamtdatei, 50 Scans |
| `Freidank`, `Friedrich von Sonnenburg` | 92 | 20 MB | je Seitenscans plus RTF |
| `Neidhart-c` | 7 | 3 MB | 4 codierte Fassungen von `NEIC` |
| `SchweizerMinnesaengerCod` | 31 | 2 MB | 29 codierte Dateien, alle im Repo |
| `Kochrezepttextsammlungen` | 49 | 1 MB | Unterordner `fertig codiert` mit 15 codierten Dateien |
| `CvK_KLD_codiert` | 70 | 1 MB | 70 codierte Dateien (Carl von Kraus, KLD), alle im Repo |
| `Kaiserchronik`, `Tundalus` | 17 | 2 MB | `KAIS*.TXT` und `TUN`-Vorstufen, **nicht** codiert |

### Die großen OCR-Projekte sind als Rückfrageinstanz wertlos

`MR1` (3,7 GB), `FLG1`, `RVB1`, `Der Mantel`, `König vom Odenwald` und `Alte Texte/RF`, `SUW`,
`ML*` sind ABBYY-FineReader-Projektordner. Sie enthalten **keinen extrahierbaren Text**, nur
`batch.options.xml` und die internen `.frdat`-Container mit Seitenbild und Erkennungsergebnis.
Aufmachen geht nur mit FineReader.

Praktische Folge: das brauchbare Ergebnis liegt jeweils schon als korrigierter Text daneben. Wer
ein Seitenbild braucht, greift zu den `*Bilder`-Ordnern oder den PDFs.

### Seitenscans, nach Werk

Nutzbar, wenn eine Stelle im TEI zweifelhaft ist und der Druck geprüft werden muss.

| Werk | Scans | Ort (unter `ERLEDIGT/`) |
|---|---|---|
| Der Marner | 236 TIF | `Der Marner/Der Marner Bilder/` |
| Der Meißner (Jenaer Liederhandschrift) | 78 TIF | `Jenaer Meißner/Der Meißner der Jenaer Liederhandschrift Bilder/` |
| Rumelant von Sachsen | 134 TIF | `Rumelant von Sachsen/Rumelant  von Sachsen Bilder/` |
| Frauenlob Bd. 2 | 196 PDF (S. 152 ff.) + 110 TIF | `Frauenlob_Bd2/PDFs/`, `Frauenlob_Bd2/Frauenlob Ton X Bilder/` |
| Der junge Meißner | 87 TIF | `Der junge Meißner/Der Junge Meißner Bilder/` |
| Der Mantel | 47 TIF | `Der Mantel Bilder/`, `Heinrich von dem Türlin, Der Mantel/Der Mantel Bilder/` |
| Friedrich von Sonnenburg | 50 TIF | `Friedrich von Sonnenburg/friedrich von Sonnenburg Bilder/` |
| Freidank | 38 TIF | `Freidank/Freidank Bilder/` |
| König vom Odenwald | 58 | `König vom Odenwald/König vom Odenwald Bilder/` |
| Tannhäuser | 50 | `Tannhäuser/Tannhäuser Bilder/`, `Tannhäuser/Scans_unbearb/` |
| diverse | 311 | `Alte Texte/RF/`, `SUW/`, `ML1` bis `ML26` |
| Liedersaal | 160 MB ZIP | `Neue Texte (zu bearbeiten)/Liedersaal Scans_Originalbilder/Liedersaal I.zip` |

Vollständige Editions-PDFs: `ERLEDIGT/Appolonius-cpg154.pdf` (86 MB),
`ERLEDIGT/Reinfrid von Braunschweig.pdf` (13 MB), `ERLEDIGT/Hugo-von-Montfort_EdHofmeister.pdf`,
`ERLEDIGT/Lamprecht von Regensbg.pdf`, `Neue Texte Katharina/Seifried Helbling/Seifried_Helbling_von_Karajan.pdf`
(7,9 MB), `Neue Texte Margret/NLL Hs d.pdf`.

**Und direkt in `Texte/`: `Gesammtabenteuer_Band1.pdf`** (22 MB), von der Hagens GA Bd. 1. Genau
der Band, dessen Fehlen #236 zunächst blockiert hatte. Für künftige GA-Fragen der erste Griff.

## Volltextexport Februar 2017

`ERLEDIGT/Textexport-Dateien_Feb2017/`, 644 Dateien, 49 MB. Eine Datei je Sigle, reiner Lesetext
**ohne** Linecode, Stand 2017-02-24. 639 von 640 Sigeln stehen bereits als TEI im Repo, nur `VSP`
nicht; umgekehrt fehlen die 28 späteren Zugänge wie WZB.

Wert liegt in der **unabhängigen Gegenprobe** für Struktur- und Umfangsfragen: in #236 hat der
Export die Verszahlen aller 13 GA-Abschnitte von FR1 bestätigt, ohne den Druck zu bemühen.
Dieselbe Prüfung dürfte bei #23, #228 und künftigen Ingest-Issues wieder gebraucht werden.

**Nicht aufgenommen.** In #248 ist das eine eigene, noch offene Entscheidung. Solange sie aussteht,
läuft der Zugriff über KZW lokal.

## Codierte Dateien, die nur als Word-Datei existieren

Für vier Korpustexte liegt eine codierte Fassung im Archiv, aber nur im Word-Binärformat.
`.doc`/`.dot`/`.wbk` sind weder diffbar noch reviewbar, und eine Extraktion wäre ein abgeleitetes
Artefakt und keine Quelle. Deshalb bewusst **nicht** aufgenommen, aber hier verzeichnet, damit die
Lücke nicht unsichtbar bleibt.

| Datei (unter `ERLEDIGT/`) | Größe | Codes | Korpustext | Codierte `.txt` vorhanden? |
|---|---|---|---|---|
| `OsvoWo.doc`, `OvW.doc` | je 0,98 MB | 7.575 | `OVW` / `OSW`, Oswald von Wolkenstein | nein |
| `MSG-Endfassg.doc` | 0,46 MB | 4.511 | `MSG`, Mönch von Salzburg, geistliche Lieder | nein |
| `MSW-Endfassg.dot` | 0,30 MB | 2.246 | `MSW`, Mönch von Salzburg, weltliche Lieder | nein |
| `RVBR-backup.doc` | 2,08 MB | 27.627 | `RVBR` | ja, `linecode/erledigt/rvbr.txt` |
| `MR2.doc` | 0,73 MB | 8.986 | `MR2` | ja |
| `Alte Texte/Backup of ADP.wbk` | 0,69 MB | 8.417 | `ADP` | ja |
| `Rumelant von Sachsen_cod_02.doc` | 0,26 MB | 1.844 | `RLS` | ja |

Spalte „Codes" ist die Zahl der gefundenen Linecode-Ziffernfolgen im Rohbytestrom, ermittelt mit
`scripts/ingest/legacy-sources/02-scan-binaries.py`. Die einzige codierte Nicht-`.txt`-Datei, die
aufgenommen ist, ist `Frauenlob_Bd2-codiert.rtf`: RTF ist ein Textformat, das Git behandeln kann.

Wenn `OVW`, `OSW`, `MSG` oder `MSW` einmal eine Struktur-Diagnose brauchen: Word-Datei bei KZW
anfordern, in UTF-8-Text konvertieren und erst dann als Quelle behandeln. Alternativ liefert ein
frischer Export aus dem Alt-MHDBDB dieselbe Information sauberer, siehe
[`docs/LINECODE.md`](../docs/LINECODE.md) → „Live exports from MHDBDB-old".

## Lizenzsperre: das Bonner Frühneuhochdeutschkorpus

`FnhdC/` enthält das **Bonner Frühneuhochdeutschkorpus** von korpora.org: 40 Texte als XML plus
Originalfassungen in cp437, 99 MB, dazu Bibliographie und DTDs. Das mitgelieferte README ist
eindeutig:

> „Die Textsammlung kann für wissenschaftliche, nichtkommerzielle Zwecke verwendet werden, sofern
> auf die Quelle verwiesen wird. […] **Eine Weiterverbreitung ist nicht gestattet.**"

Zusätzlich verlangen die Bedingungen, dass Publikationen, die auf den Daten beruhen, unaufgefordert
gemeldet werden. **Nichts davon darf ins Repo**, und ein Ingest wäre eine Weiterverbreitung.

Daraus folgt eine konkrete Falle: **zwei Dateien in `Neue Texte Klaus/` stammen aus diesem
Korpus**, ohne das im Namen zu zeigen.

- `Durandus.txt` ist gar kein Text, sondern das **Quellenverzeichnis** des FNHD-Korpus
  („QUELLENVERZEICHNIS des FNHD-Korpusses mit Verweisen auf die HTML-Versionen der Einzeltexte").
- `BuchAltväter.txt` beginnt mit „Text 121: [ Buch Altväter, Stuttgart 14. Jahrhundert ]", also
  mit der FnhdC-Textnummer.

Wer die beiden für freie Rohtexte hält und einspeist, verletzt die Nutzungsbedingungen.

Deshalb ist die Sperre nicht nur hier beschrieben, sondern in `03-build-sources.py` als
Ausschlussliste durchgesetzt (`EXCLUDE_PREFIXES`, `EXCLUDE_FILES`), die übersprungene Pfade
protokolliert. Nötig wurde das mit dem Wechsel der Archivwurzel auf `Texte/`: seither scannt
`01-scan-linecode.py` den Ordner mit, und bis dahin verhinderte nur der Zufall, dass dort
nichts wie ein Linecode aussieht, eine Aufnahme.

## Vier `.TXT`-Konvolute sind OCR-Rohtext, nicht Transkription

In `Neue Texte Klaus/` und `Neue Texte Katharina/`: `LUCIDARIUS/LUC*.TXT` (8 Dateien),
`Basler Alexander/ALEX*.TXT` (6), `GRAL/GRAL*.TXT` (7), `HELIAND/HEL*.TXT` (12). Alle mit
eingestreuten Seitenzahlen und typischem Erkennungsrauschen („CoUea Ällmacht. Cebd um seinen
Beistand"), nicht codiert, nicht bereinigt. `HELIAND` ist außerdem **altsächsisch** und damit
außerhalb des MHG-Scope. Der Lucidarius wäre inhaltlich reizvoll (fehlt im Korpus), bräuchte aber
eine Neuerfassung, keine Übernahme.

## Ingest-Kandidaten: als Issues erfasst

Was im Archiv liegt und im Korpus fehlt, ist gegen `tei/` und `authority-files/works.xml` geprüft
und in vier Issues mit Label `future plans` festgehalten, damit es nicht nur hier steht:

| Issue | Inhalt |
|---|---|
| [#262](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/262) | **Apokalypse Heinrichs von Hesler**, `Neue Texte Klaus/apk_free.xml`. Fertiges TEI.2 aus dem Trier/Virginia-MHGTA, Header sagt „publicly accessible due to 70 years time limit". Der beste Kandidat des Archivs |
| [#263](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/263) | **15 frühneuhochdeutsche Koch- und Diätetik-Texte** in Editionen von Thomas Gloning, `Neue Texte Katharina/Thomas-Gloning-eTexte/`. Bezug zu CoReMA (#139), Rückfrage bei Gloning nötig |
| [#264](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/264) | **Lyrik und Spruchdichtung** (Sammel): Liedersaal-Laßberg mit rund 120 Stücken darunter 18 Teichner-Gedichte und 23 Konstanzer Liebesbriefe, Wartburgstreit, fünf kleinere Spruchdichter, Meister Sigeher, Baldemann, Wizlav, Mügelns „Der Tum", Klara Hätzlerin, Anna von Köln |
| [#265](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/265) | **Reinmar von Zweter**, vollständige RTF-Transkription. Eigenes Issue, weil prominenter Einzelautor; Editionsgrundlage Roethe 1887 ist der Haken |
| [#266](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/266) | **Prosa, Chroniken, Fachtexte** (Sammel): Goldene Bulle in 4 Handschriften, Düringische Chronik, Dukus Horant, Nibelungen Hs. k, Johanniterhandschrift A94, Niclas von Wyle, Roriczer, Ellenbog, Hospitalregeln, Katharinenlegende. Enthält auch die FnhdC-Warnung |

Gemeinsamer Befund über alle vier: **das Material ist da, die Editionsgrundlage ist meist das
19. Jahrhundert, und nichts davon ist codiert.** Es gäbe also keinen Join gegen Bestandsdaten,
jeder Posten wäre ein vollständiger Ingest samt Annotationsschicht. Deshalb `future plans` und
nicht `claude-ready`.

## Pipeline-Dokumentation, klein und leicht zu überblicken

Kein Text, aber Belege dafür, wie der Alt-Ingest gearbeitet hat.

- **`linecode Generator.dot`** (73 KB, direkt in `Texte/`) – die Word-Vorlage, mit der die
  Linecodes erzeugt wurden. **Ins Repo aufgenommen** als
  [`legacy-tooling/linecode-generator.dot`](legacy-tooling/), weil LINECODE.md festhält, dass die
  Gegenrichtung (Linecode nach TEI) nicht erhalten ist. Das hier ist die Erzeugungsseite.
- `Neue Texte Klaus/Import-Korrekt/` – `differences` (25 KB) ist ein Diff des Alt-Imports gegen den
  Druck (Ulrich von Liechtenstein, Frauendienst, ed. Spechtler 1987) und zeigt, was die Pipeline
  still normalisiert hat, bis hinunter zu `'` gegen `‘`. Dazu `Ersetzungen.doc`, `Korrekturen.doc`.
- `Ersetzungen.doc` (direkt in `Texte/`, 40 KB) und eine zweite Fassung in
  `Neue Texte (zu bearbeiten)/` (46 KB).
- `Sicherheitskopie Textliste MANTIS/` – gespeicherte HTML-Ansicht der alten
  MantisBT-Textliste, also die historische Textplanung. Seit 2026-11 als CSV und Screenshot
  in [`mantis-textliste-2017/`](mantis-textliste-2017/README.md), Desiderata in #710.
- `ERLEDIGT/Todo-Liste_9-2013.doc`, `Sonstiges/Todo-Liste_20140117.doc`,
  `Sonstiges/Todo-Liste_20150114.doc` – was damals geplant war.
- `Sonstiges/Stuttgart_Braun/` – die `*_CodeDel.docx`-Dateien (DJEM, DJUM, FR2, MML, RLS, WLE,
  WVV) sind code-gelöschte Lesefassungen, dazu die RTF-Originale. Provenienz der
  Stuttgart/Braun-Zuarbeit.

Diese Posten sind bewusst **nicht** ins Repo kopiert (außer dem Generator): sie sind Word-Binaries
und dokumentieren Prozess, nicht Daten. Wer sie braucht, fragt bei KZW an.

## Sonstiges, worauf man stoßen kann

- **Doppelte Ablagen.** `ERLEDIGT/Alte Texte/Carl von Kraus/<SIG> (1).txt` und
  `ERLEDIGT/CvK_KLD_codiert/<SIG>.txt` überschneiden sich. Zehn Paare sind byte-identisch und
  wurden beim Aufnehmen entdoppelt (Spalte `dubletten_im_archiv` im Manifest). Der Rest
  unterscheidet sich und ist doppelt aufgenommen. Ebenso überschneiden sich
  `Neue Texte (zu bearbeiten)` und `Neue Texte Margret` stark.
- **`OVB.txt.bak`, `TA_komplett.txt.bak`.** Backup-Stände. `TA_komplett.txt.bak` ist inhaltlich
  eigenständig und liegt als `linecode/erledigt/tannhauser/ta_komplett-bak.txt` im Repo, weil
  `*.bak` repoweit gitignored ist.
- **Metadaten-Schnipsel.** `Vita_Caroli_Metadata.txt`, `Vita_Caroli_Namen.txt`,
  `Tutsch-kronik-Metadaten.txt`, `Lyrik-Corpus Info.doc`, `Codierungsschema WvV.doc`. Klein, teils
  aufschlussreich für Metadatenfragen, nicht aufgenommen.
- **`ERLEDIGT/Alte Texte/CvKraus - Tanja/`.** RTF-Fassungen der KLD-Texte aus einer
  Hilfskraft-Zuarbeit, nicht codiert.
- **Julias Handover** (`OUTDATED-Texte-mit-Linecode/` mit 291 Texten, `TEXT_DATA_TABLE.xlsx`,
  `Zusammenfassung-Linecode2TEI.pdf`) liegt **nicht** hier, sondern in einem eigenen
  Handover-Ordner, ebenfalls bei KZW. Überschneidet sich inhaltlich mit `linecode/`, ist aber ein
  anderer Stand. Siehe [`docs/LINECODE.md`](../docs/LINECODE.md) → „Source Material".

## Was mit dem Rest passieren soll

Für die 9 GB ist Git das falsche Werkzeug: GitHub blockt Einzeldateien über 100 MB und warnt ab
1 GB Repo-Größe, und Git ist permanent. Der in #248 vorgeschlagene Weg ist ein Zenodo-Deposit mit
eingeschränktem Zugriff; eine DOI besteht bereits
([10.5281/zenodo.20627656](https://doi.org/10.5281/zenodo.20627656)).

Nach dem OCR-Befund wäre der sinnvolle Zuschnitt **Scans und PDFs, also 1,3 GB statt 9 GB**: die
FineReader-Artefakte enthalten keinen eigenen Inhalt. Der FnhdC-Ordner müsste ohnehin
ausgenommen werden. Entschieden ist das noch nicht. Bis dahin gilt: Archiv bleibt lokal bei KZW,
dieses Inventar ist der Zugriffsweg.

## Bestände im DHCraft-Drive

Fremdmaterial ohne offene Lizenz, deshalb außerhalb des Repositoriums, aber anders als das Archiv
ohne Anfrage erreichbar. Konto **office@dhcraft.org**, Ordner `Projekte/mhdbdb/extern/`
([Link](https://drive.google.com/drive/folders/120fF4kdvRbxlQLzKYxauThtgnui3EtLo)), Stand
2026-09-22, die APK-Zeile 2026-11-19, die Weingrüße-Zeile 2026-11-26, die Dump-Zeile 2026-12-18, die txtLc-Zeile 2026-12-15. Die ersten beiden stammen
nicht aus dem Archiv, der dritte ist eine Kopie daraus. Der vierte ist eine Kopie von
`sources/weingruesse/` aus dem Main Worktree auf Christians Rechner. PDF und Zip hat Silvan Wagner
am 23.10.2026 geschickt, `docling/` ist deren Umwandlung (`sources/README.md`). Der fünfte sind
Dumps der MHDBDB old, als Kopien im Drive: zwei Archive und ein Ordner mit XML-Dateien. Der sechste ist ein Paket, das KZW selbst hochgeladen hat, daneben ihre Bestandsaufnahme dazu, vom office-Konto hochgeladen. Das Paket stammt aus ihrem OneDrive (`Softwareentwicklung/`), nicht aus der Archivwurzel `MHDBDB_Inhaltliches/Texte/`. Anders als die übrigen fünf liegt es nicht nur außerhalb des Repositoriums: 664 seiner 666 Dateien stehen auch in `sources/linecode-export/`. Im Drive liegt es als vollständiges Paket mit MAI und NEI.

**Ordnung seit 18.12.2026:** In `extern/` liegt eine `INDEX.md`, die jeden Bestand beschreibt. Wer dort etwas ablegt oder verschiebt, trägt es in ihr nach. Die Dateinamen sind unverändert, die Tabelle unten nennt sie ohne die neuen Ordner:

- `alte-mhdbdb/datenbank-sicherung-2025/`: die Dump-Zeile, auch KZWs Ordner `SQL Dump März 2025/`. Dazu `Ontologie.zip` (dhPLUS-Ontologien, 750.163 Bytes, SHA-256 `72836e3f5410eaa7e3dfbf190a54c2609a651caf236edd53faa3dcac8e36855d`, an der lokalen Vorlage gemessen), am 18.12.2026 von chsteiner hochgeladen.
- `alte-mhdbdb/linecode-export-2026/`: die txtLc-Zeile.
- `quellen-dritter/`: `findebuch-trier-1998/` (darin `woerterbuchnetz2015/` und das Original-Zip), `hugo-von-montfort/`, `hesler-apokalypse-2002/` und `weingruesse-wagner-2023/` (bis dahin `weingruesse/`).

| Bestand | Umfang | Lizenz | gebraucht von |
|---|---|---|---|
| `woerterbuchnetz2015/FindeB/P5/` (Trierer Findebuch, von KZW am 30.07.2026 geliefert) plus das Original-Zip | 22 XML, 27.106.707 Bytes | Copyright 1998 Universität Trier, **keine offene Lizenz** ([#259](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/259)) | `scripts/audit/compare-findebuch-resolution-259.py`, lokale Arbeitskopie unter `~/.cache/mhdbdb/` |
| `10.1515_9783110890587.pdf` (Hugo von Montfort: Das poetische Werk) | 29.312.370 Bytes | De Gruyter | nichts. Liegt auch noch in `data/audit/`, wird im Repo nirgends erwähnt, gehört der Bibliografie nach zu `tei/HUG.tei.xml` |
| `apk_free.xml` (Apokalypse Heinrichs von Hesler, TEI.2 aus dem MHGTA, Kopie von `Neue Texte Klaus/apk_free.xml`, am 19.11.2026 hochgeladen) | 1.565.852 Bytes, SHA-256 in `sources/README.md` | Trier/Virginia 2002, Ute Recker-Hamm (MWB Trier) sieht den fertigen Ingest ([#262](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/262)) | Stufe 0 des APK-Ingests, lokale Kopie unter `sources/hesler-apokalypse/` (gitignoriert) |
| `weingruesse/`: `wagner-2023-weingruesse-druckfahnen.pdf` (Druckfahnen der Hirzel-Ausgabe der Weingrüße mit Text, Übersetzung und Kommentar), `Transkriptionen.zip` (Silvan Wagners Word-Transkriptionen von 2022), `docling/` (deren Umwandlung), am 26.11.2026 hochgeladen | 44 Dateien, 7.966.184 Bytes: PDF 2.591.482, Zip 754.759, `docling/` 4.619.943 in 42 Dateien (lokal gemessen und gegen das `fileSize` der Uploads geprüft, 26.11.2026) | Verlagsrechte ungeklärt ([#147](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/147)) | Kontext für die Annotation der Weingrüße, das Druckfahnen-Gate `scripts/ingest/bre/druckfahnen-gate.py` (auch aus `test_bre.py`), lokale Arbeitskopie unter `sources/weingruesse/` (gitignoriert) |
| `mhdbdb_04.03.2025.tar.gz` (SQL-Dump der MHDBDB old vom März 2025) und `data-graph_09042025.zip` (Graph-Export vom April 2025, nicht geöffnet), am 12.12.2026 im Drive aus dem geteilten Relaunch-Ordner kopiert, dessen Dateien privaten Konten von KZW und Julia gehören. Dazu `MHDBDB_XML_Export (Kopie office, 2026-12-18)/`, am 18.12.2026 kopiert aus `extern/SQL Dump März 2025/`. Diesen Ordner hat KZW am 15.12.2026 direkt nach `extern/` hochgeladen (Eigentümerin ihr privates Konto), ein gleichnamiger vom März 2025 liegt im Relaunch-Ordner. Dazu `export_20250220.nt.gz` (graphDB-Export vom Februar 2025, N-Triples) und `dhplus-config.ttl` (Konfiguration des GraphDB-Repositorys), am 18.12.2026 von chsteiner hochgeladen | Archive: 2 Dateien, 2.459.106.175 Bytes: 119.132.651 und 2.339.973.524 (`fileSize` der Kopien, gleich dem der Vorlagen). `MHDBDB_XML_Export`: 36 XML, 2.758.029.803 Bytes, jede Datei gleich groß wie ihre Vorlage. Für Archive und XML keine Prüfsumme, die Dateien sind nicht heruntergeladen. `export_20250220.nt.gz`: 7.259.412.877 Bytes, SHA-256 `12e3d2027e3d0592c268436bf0441a26b24eb4f7c12eea49ba8ff4229af25bf8`, entpackt ohne Fehler zu 56.827.591.526 Bytes in 329.400.363 Zeilen. `dhplus-config.ttl`: 1.855 Bytes, SHA-256 `0938d98900a175b5737570e9d3f71d19df59ff7bcba5e3d495af75d4e66b6f73`. Beide an der lokalen Vorlage gemessen, die Uploads sind gleich groß | CC BY-NC-SA 4.0 für einen späteren Deposit, bis dahin privat (KZW am 16.11.2026 in [#195](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/195)) | nichts. Sicherung vor der Abschaltung der MHDBDB old. Ein Ordner `Oracle_XML_Export/` liegt ebenfalls in `extern/SQL Dump März 2025/`, ohne eigene Kopie. Er hat dieselben 36 Dateinamen mit denselben Größen wie `MHDBDB_XML_Export`, und zwei der 36 sind am 18.12.2026 verglichen und prüfsummengleich (`WORDLINKS.xml`, `AUTHOR.xml`). Vermutlich ist er derselbe Export unter zweitem Namen, die übrigen 34 sind nicht verglichen. Von den zwei graphDB-Exporten vom Februar 2025, die KZW am 16.11.2026 genannt hat, ist `export_20250220.nt.gz` nach Datum und Größe einer. Der andere wird nicht gebraucht (chsteiner, 23.12.2026), sein Inhalt ist nicht verglichen |
| `txtLc-export-666-2026-12-15.zip` (conversionTools-Tokenexport, von KZW am 15.12.2026 hochgeladen, Eigentümerin ihr privates Konto), daneben ihre Bestandsaufnahme `linecode-inventory-2026-12-15.zip` (vom office-Konto hochgeladen) | 38.724.125 Bytes, 666 Dateien plus `manifest-sha256.csv` und `README.txt`. Bestandsaufnahme 126.252 Bytes, sha256 `ab38c2907147371f06a2ec35aabcf19555bf668c0c80d59c5439b3c6ec028649` | wie `sources/linecode/`. MAI und NEI nicht für das öffentliche Repo freigegeben | `scripts/ingest/legacy-sources/05-import-txtlc-export.py`, 664 Dateien davon in `sources/linecode-export/` |

**Für die Dump-Dateien gilt:** nichts davon in ein Repositorium und nichts nach Zenodo, solange KZW die Veröffentlichung aufschiebt (#195). Vor einem Deposit
sind alle Dumps, auch das SQL-Archiv, auf personenbezogene Daten zu prüfen, vor allem Konten, Sitzungen und Logs.

**Die Auflage aus #259 gilt für die ersten beiden:** nichts davon in ein Repositorium, einen Commit, einen
Issue-Kommentar oder an einen externen Dienst. Aggregierte Zahlen über **unsere** Daten sind frei,
Trierer Wortformen nicht; eine Befundliste mit fremden Schreibungen wird neu erzeugt statt
abgelegt.

**Für `apk_free.xml` gilt eine eigene Auflage:** die Rohdatei kommt nicht ins Repositorium, bevor
Ute Recker-Hamm den fertigen Ingest gesehen hat (#262).

**Für `weingruesse/` gilt:** kein Wortlaut daraus in ein Repositorium, einen Commit, einen
PR-Text, einen Issue-Kommentar oder auf die Website (KZW am 11.11.2026 für Repository und Website,
am 26.11.2026 erweitert auf Commits, PR-Texte und Kommentare, Regel in
[#743](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/743)). Auch KZWs Session
hat die Übersetzung benutzt (#742). Wo ihre Arbeitskopie liegt, ist nicht festgehalten, das Gate
findet sie über `BRE_DRUCK_QUELLEN=<ordner>`.

**Beim Hantieren:** `G:\Meine Ablage` ist **nicht** dieses Konto (am 22.09.2026 einmal
verwechselt, `fehlerjournal.md` Eintrag 64). Der Drive-Connector lädt per Dateireferenz hoch: `create_file`
nimmt in `base64Content` eine Referenz `sha256:<hash>:<absoluter Pfad>` statt des Inhalts
(gemessen am 19.11.2026 mit `apk_free.xml`, 1.565.852 Bytes). Wo die Größengrenze liegt, ist nicht
gemessen. Bytezahlen prüft man im Drive über
`search_files` mit `parentId` und dem Feld `fileSize`, lokal mit
`find <pfad> -type f -printf '%s\n' | awk '{s+=$1} END {print s, NR}'`.

**Im Repo, aber ohne sein Original:** der WordPress-Export des Glossars Kochbuchforschung liegt
bereinigt unter [`glossar-kochbuchforschung/`](glossar-kochbuchforschung/README.md) (#554). Das
Original (5.791.014 Bytes, SHA-256 in der dortigen README) trägt Mailadressen, Logins und eine
Telefonnummer. Es hing als Anhang an einem Kommentar in
[#423](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/423), der deshalb am
2026-10-10 gelöscht wurde; KZWs Freigabe daraus steht wörtlich in der README. Wer das Original
braucht, fragt KZW, es kommt in kein Repositorium.

Bewusst **nicht** dort: die fyndling-Lieferung in `temp/` (Stand 18.08.2026), bis
[#376](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/376) die Lizenz klärt.
Von ihren 990 Formen tragen 754 CoReMA-Transkriptionen, aber 234 stehen unter `kkm`, `saw` und
`wbd`, also den drei Quellen, deren Transkription Thomas Gloning gehört. Ebenfalls nicht dort:
`proposals/`, ohne Zweitkopie nach Entscheidung vom 22.09.2026.
