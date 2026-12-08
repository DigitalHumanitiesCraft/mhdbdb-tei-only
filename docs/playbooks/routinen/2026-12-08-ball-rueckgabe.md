Ergebnis des Laufs vom 2026-12-08 nach `docs/playbooks/BALL-RUECKGABE.md`, auf dem Stand von #44 aus dem Lauf `issue-matrix.yml` vom 2026-12-07T15:41:06Z: 2 von 2 Einträgen, keiner schon vorgelegt.

Herkunft der Zahlen in dieser Zeile: `gh api repos/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/44 --jq .body` (Zeile `| **Ball bei uns (2)** |` zwischen den MATRIX-Markern: #537 für Julia und #537 für Katharina), `gh api "repos/DigitalHumanitiesCraft/mhdbdb-tei-only/actions/workflows/issue-matrix.yml/runs?per_page=1" --jq '.workflow_runs[0].created_at'` für das Datum. Offene PRs mit Kopf `claude/ball-rueckgabe-*`: keine (offen ist nur `claude/262-apk-ingest`). Keiner der beiden Antwort-Links steht in einer früheren Ergebnisdatei (`grep -E '7281685381|7305504790' docs/playbooks/routinen/*ball*` gibt nichts aus). Stand `origin/main` beim Lauf: `63351a7`.

Gelaufen als wöchentliche Cloud-Routine. Geschrieben wurde nichts außer dieser Datei: kein Kommentar, kein Label, kein Ping.

## Übersicht

| Ticket | Person | Klasse | ein Satz |
|---|---|---|---|
| #537 | Julia | D | Julia nimmt die Liste mit Der Borte ab; `wait:julia` fällt weg, das Ticket bleibt offen wegen Katharinas Antwort. |
| #537 | Katharina | B | Katharina gibt die Greisenklage für das 2. Quartal 2027 frei (umsetzbar, Arbeitspaket unten) und fragt uns, ob #537 ein Dauerissue werden soll; darauf braucht es einen Vorschlag mit Fragezeile. |

Zusammen: A 0, B 1, C 0, D 1, Summe 2. Der Arbeitsauftrag zur Greisenklage steht als Anhang unter A, weil er an Katharinas B-Eintrag hängt und nicht für sich eingeordnet ist.

## Zum Posten (B)

Hinweis aus `CLAUDE.md` ("Who is on turn"): Eine Frage wird nur dann oben auf unseren letzten Kommentar editiert, wenn der neuer ist als ihre Antwort.

### #537 (Katharina)

Unser letzter Kommentar ist vom 27.11., Katharinas Antwort vom 01.12.: als **neuer Kommentar** posten, am besten im selben Zug wie der Merge des Arbeitspakets unten, damit er die Greisenklage schon als umgesetzt melden kann.

```
@wachauer Frage: Sollen wir #537 schließen und Freigaben für „Demnächst im Korpus“ künftig im jeweiligen Ingest-Ticket einholen?
```

Die Fragezeile hat ohne Anfangswort 110 Zeichen (nach dem Entfernen von `#`, das `frage_text()` in `scripts/audit/build-issue-matrix.py` vornimmt) und bleibt damit unter den 140, die es in ihre Liste übernimmt. Gemessen mit `len()` in Python auf dem Satz nach „Frage: “, ohne `#`.

Kontext darunter, postfertig (die erste Zeile nur, wenn das Arbeitspaket gemergt und deployt ist):

```
Die Greisenklage steht jetzt auf https://dhcraft.org/mhdbdb-tei-only/hilfe-demnaechst.html, mit dem 2. Quartal 2027, nach CoReMA und Der Borte (deine Freigabe nach Marco Heiles' Antwort vom 01.12.).

Zu deiner Frage nach einem Dauerissue: Ein eigenes Ticket brauchen wir dafür nicht mehr. Die Seite baut sich aus den offenen Ingest-Tickets, und sobald ein neues Ingest-Ticket dazukommt, öffnet der Monatslauf einen PR, der jedes Ingest-Ticket ohne Freigabe als „nicht freigegeben: #N“ nennt (zuletzt #778 am 02.12.). Daraus fragen wir im jeweiligen Ingest-Ticket, ob und mit welchem Quartal es genannt werden darf, so wie du es bei der Greisenklage in #651 schon gemacht hast. Als Dauerissue ist bei uns nur #44 gedacht; ein zweites würde nie fertig und stünde dauerhaft in deiner Liste.
```

Was die Antwort sagt und was die Quellen schon beantworten:

- **Katharinas Antwort ([01.12.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/537#issuecomment-7305504790))**: Marco Heiles erlaubt die Nennung der Greisenklage, Zeitraum „wahrscheinlich 2. Quartal 2027“; dazu ihre Frage „Sollen wir das hier als Dauerissue markieren und immer offen lassen oder wie handhaben wir das zukünftig?“. Dieselbe Freigabe steht ausführlicher in #651 ([01.12.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/651#issuecomment-7305936399)): „Die Greisenklage darf genannt werden, voraussichtlicher Zeitraum 2. Quartal 2027 … die Seite selbst wird über #537 nachgezogen.“
- **Noch nicht umgesetzt:** `data/demnaechst-zeitplan.json` auf `63351a7` führt unter `freigegeben` nur #139 und #141, #651 steht weder dort noch unter `nicht_freigegeben`. Die Live-Seite (`hilfe-demnaechst.html` Zeile 146) zeigt „Geplante Aufnahmen (2)“, CoReMA und Der Borte.
- **Commits seit der Antwort** (`git log origin/main --since=2026-11-30 -E --grep="#(537|651)([^0-9]|$)"`): `19a28de` (#778, Monatslauf 02.12.), `6c4c597` (#782, Weingrüße von der Seite genommen, stehen seit 27.11. im Korpus), `34c1d89` (#783, Selbsttest der Ordnungsregel in der CI). Keiner trägt die Greisenklage ein.
- **Der Weg ohne Dauerissue existiert schon:** `scripts/build-demnaechst.py` Zeile 191 schreibt `nicht freigegeben: #N` ins Build-Log, und der PR-Body von #778 listet 18 solche Zeilen, darunter #651 und die vier neuen Heiles-Tickets #769 bis #772 (`gh api repos/.../pulls/778 --jq .body`). Einen PR öffnet der Monatslauf nur, wenn sich ein Stand geändert hat (`.github/workflows/monthly-pages.yml`, Schritt „Auf Änderung prüfen“); ein neues Ingest-Ticket ändert `data/demnaechst-issues.json` und löst damit einen aus.
- **Warum kein `evergreen`:** `CLAUDE.md` (Issue Labels) führt das Flag für #44 allein, als einziges Ticket außerhalb der Achsen. Ein zweites bräuchte eine Regeländerung, die Christian treffen müsste.

Warum B und nicht A: Die Greisenklage ist entschieden, Katharinas eigene Frage aber nicht; die Antwort darauf ist ein Vorschlag, den sie annehmen oder ablehnen kann. Ohne Fragezeile an sie bliebe #537 nach dem Umsetzen weiter auf „Ball bei uns“.

**Labels nach dem Posten:** `auto:blocked`, `wait:kzw`, `area:docs`, `effort:medium` (also nur `wait:julia` weg, siehe D). Sagt Katharina ja, wird #537 geschlossen.

**Nebenbei, keine Frage dieses Laufs:** `data/demnaechst-zeitplan.json` sagt zu #262 „Zustimmung MWB Trier seit 27.11.2026 (#262), Nennung erst nach Freigabe durch KZW (#537)“, und #262 trägt `wait:kzw`; der Ingest läuft schon (offener Branch `claude/262-apk-ingest`). In #537 steht seit der Trierer Zustimmung vom 27.11. keine Frage dazu an Katharina (die Frage vom [18.10.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/537#issuecomment-6250386925) nannte #262, damals mit offener Rechtefrage). Wenn Christian die Apokalypse nennen will, gehört die Frage nach der Regel oben in #262, nicht in #537.

Belege: Thread vollständig gelesen, Body plus 15 Kommentare (`gh api --paginate .../issues/537/comments`); #651 Body plus 2 Kommentare.

## Zum Schließen oder Umlabeln (D)

### #537 (Julia)

**Vorschlag:** `wait:julia` entfernen. Nicht schließen (siehe B oben).

- **Julias Abnahme ([30.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/537#issuecomment-7281685381))**: „Passt wunderbar!“ auf die Abnahmefrage vom [27.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/537#issuecomment-7213536420) („Steht Der Borte jetzt auf ‚Demnächst im Korpus‘, in der Reihenfolge CoReMA, Weingrüße, Der Borte?“). Ihre Abnahme des Textvorschlags steht schon am [27.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/537#issuecomment-7211868802).
- **Seither geändert, ohne dass die Abnahme leidet:** #782 hat die Weingrüße von der Seite genommen, weil sie seit 27.11. im Korpus stehen. Die Reihenfolge der übrigen zwei ist die abgenommene. Eine neue Abnahme für das Entfernen ist nicht nötig; für die Greisenklage reicht ein Satz im Kommentar an Katharina oben.
- **Eine Antwort an Julia ist nicht nötig.** Die Bitte vom 27.11., das Issue bei Passen zu schließen, ist durch Katharinas spätere Antwort überholt.

## Auftrag für eine autonome Session (A)

Kein A-Eintrag aus diesem Lauf. Der folgende Anhang setzt den entschiedenen Teil aus Katharinas B-Eintrag um.

### Anhang zu #537: die Greisenklage auf „Demnächst im Korpus“

**Vorbedingung, Christians Wahl:** `scripts/build-demnaechst.py` blendet jedes Issue mit `wait:extern` aus, auch wenn es freigegeben ist (Docstring Zeile 24, `AUSSCHLUSS_LABEL` Zeile 64), und #651 trägt `wait:extern`. Ein Eintrag unter `freigegeben` allein bringt die Greisenklage also nicht auf die Seite. Zwei Wege, ohne Empfehlung dieses Laufs:

1. **#651 umlabeln.** Marcos offene Punkte aus dem Body (Lizenz, Herkunft je Transkription, Pilot, Konventionen) beantwortet der Kommentar vom [01.12.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/651#issuecomment-7305936399); nächster Schritt ist ein Zoom-Gespräch im Jänner 2027, Arbeit frühestens ab Februar 2027. Ob das noch eine Schuld von Marco ist (`wait:extern`), eine Verabredung, die Katharina führt (`wait:kzw`), oder ein Warten auf den Kalender (`auto:frozen` ohne `wait:*`, `CLAUDE.md`, Issue Labels), entscheidet Christian. So lief es bei #141: Der Borte erscheint, weil das Ticket `wait:kzw` trägt, nicht `wait:extern`.
2. **Die Regel ändern**, sodass ein ausdrücklich freigegebenes Issue auch mit `wait:extern` erscheint. Am [04.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/537#issuecomment-6624777080) schon als Möglichkeit genannt („Dafür müssten wir die Regel ändern“). Das berührt den Selbsttest (`build-demnaechst.py` Zeile 244, Fixture „Freigegeben, aber wartet extern“) und die Zählzeile „sichtbar“.

**Plan:**
- `data/demnaechst-zeitplan.json`: unter `freigegeben` nach #141 der Eintrag `"651": {"quartal": "2027-Q2", "titel": "Greisenklage"}`. Den Titel wählt die Session nach dem Muster der beiden anderen (Werktitel, ggf. Zusatz in Klammern); „Greisenklage (18 Zeugen, Edition Marco Heiles)“ wäre möglich, die Zahl der Zeugen ist laut #651 aber noch nicht als Aufnahmeumfang vereinbart und gehört deshalb nicht in den Titel.
- `python scripts/build-demnaechst.py` ohne `--offline` (Seite neu bauen). Das Skript liest die Labels aus dem eingefrorenen Stand `data/demnaechst-issues.json`, in dem #651 heute `wait:extern` trägt; bei Weg 1 wirkt das Umlabeln nur über einen frischen Abruf, und `data/demnaechst-issues.json` samt „Stand:“-Datum der Seite ändert sich dabei mit. Fällt der Abruf aus, bleibt der alte Stand liegen (Warnung „Issues nicht aktualisiert“, Exit 0).
- **Abnahme des Baus:** die Zählzeile sagt „sichtbar: 3“, keine Zeile `::warning::#651 trägt wait:extern`, und `grep -c Greisenklage hilfe-demnaechst.html` ist größer als 0. `--check` und `--selftest` allein reichen nicht: Der Reviewer dieses Laufs hat in einer Kopie #651 freigegeben und mit `--offline` gebaut, beide waren grün und die Greisenklage fehlte.
- Bei Weg 2 zusätzlich die Ausschlussregel in `scripts/build-demnaechst.py` samt Docstring und Selbsttest.
- `python scripts/audit/ci-lokal.py` vor dem Push; Chrome-Prüfung der Seite (oder die Zeile `Chrome-Prüfung nicht möglich` nach `CLAUDE.md`).

**Data-Change-Lifecycle:** greift nicht, weder `tei/` noch `authority-files/` werden berührt.

**Aufwand:** `effort:small`.

### Kickoff-Entwurf

Nach `docs/playbooks/KICKOFF-VORLAGE.md`. Der Betriebsvertrag wird beim Abschicken eingefügt, hier nur verwiesen.

```
1. Autorisierung: Issue-Session. Commits und Pushes auf einen claude/*-Branch, ein PR. main bleibt tabu. Die allgemeine Freigabe in CLAUDE.md reicht nicht weiter als dieser Kickoff.

2. Betriebsvertrag: [hier BETRIEBSVERTRAG.md vollständig einfügen]

3. Umfang: #537, der Anhang aus docs/playbooks/routinen/2026-12-08-ball-rueckgabe.md: die Greisenklage (#651) unter "freigegeben" in data/demnaechst-zeitplan.json, 2. Quartal 2027, nach #141; Seite ohne --offline neu bauen (bei Weg 1 ändern sich data/demnaechst-issues.json und das Datum der Seite mit, bei Weg 2 nicht). Abnahme: "sichtbar: 3" und die Greisenklage steht in hilfe-demnaechst.html. Plan und Belege stehen dort.

4. Weichen: npm test frei. python scripts/audit/ci-lokal.py vor dem Push.

5. Nicht anfassen: keine anderen Einträge in data/demnaechst-zeitplan.json (#262 bleibt unter nicht_freigegeben). Keine Labels, keine Kommentare in #537 oder #651; die Fragezeile an Katharina postet Christian.

6. Vorab entschieden: [Weg 1, #651 ist schon umgelabelt und trägt kein wait:extern mehr, ODER Weg 2, die wait:extern-Ausnahme gilt nicht für ausdrücklich freigegebene Issues; Christian wählt].

7. Notationsfallen: "2027-Q2" ist das Format der Datei; die Seite schreibt daraus "2. Quartal 2027".

8. Unbeschaffbarer Input führt zum dokumentierten Überspringen, nicht zum Warten und nicht zum Nachfragen.
```
