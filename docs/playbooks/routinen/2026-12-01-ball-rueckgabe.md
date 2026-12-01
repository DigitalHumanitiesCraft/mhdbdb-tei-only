Ergebnis des Laufs vom 2026-12-01 nach `docs/playbooks/BALL-RUECKGABE.md`, auf dem Stand von #44 aus dem Lauf `issue-matrix.yml` vom 2026-11-30T15:42:30Z: 3 von 3 Einträgen, keiner schon vorgelegt.

Herkunft der Zahlen in dieser Zeile: `gh api repos/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/44 --jq .body` (Zeile `| **Ball bei uns (3)** |` zwischen den MATRIX-Markern: #147 für Katharina, #498 und #417 für Julia), `gh api "repos/DigitalHumanitiesCraft/mhdbdb-tei-only/actions/workflows/issue-matrix.yml/runs?per_page=1" --jq '.workflow_runs[0].created_at'` für das Datum. Offene PRs mit Kopf `claude/ball-rueckgabe-*`: keine (offen ist nur `claude/262-apk-ingest`). Keiner der drei Antwort-Links steht in `2026-11-03-`, `2026-11-17-` oder `2026-11-18-ball-rueckgabe.md` (`grep -E '7213785520|7281607059|7281665462' docs/playbooks/routinen/*ball*` gibt nichts aus). Stand `origin/main` beim Lauf: `c43ebef75`.

Gelaufen als wöchentliche Cloud-Routine. Geschrieben wurde nichts außer dieser Datei: kein Kommentar, kein Label, kein Ping.

## Übersicht

| Ticket | Person | Klasse | ein Satz |
|---|---|---|---|
| #147 | Katharina | D | Ihre Antwort (#742 gemergt) ist erledigt und weit überholt; Katharina schuldet nichts, die Labels `auto:blocked` und `wait:kzw` stimmen nicht mehr. Ein Arbeitspaket für unseren eigenen Befund vom 30.11. steht im Anhang. |
| #498 | Julia | B | Julia meldet, dass ein Klick auf den Begriffslink in Gemini eine Google-Suche ohne Treffer liefert; den Multi-Lemma-Link, nach dem wir zweimal gefragt haben, nennt sie nicht. |
| #417 | Julia | D | Julia nimmt die Filter ab; `wait:julia` fällt weg, das Ticket wartet nur noch auf Katharinas Antwort vom 13.11. (Open Access, Themen). |

Zusammen: A 0, B 1, C 0, D 2, Summe 3.

## Zum Posten (B)

Hinweis aus `CLAUDE.md` ("Who is on turn"): Eine Frage wird nur dann oben auf unseren letzten Kommentar editiert, wenn der neuer ist als ihre Antwort.

### #498 (Julia)

Unser letzter Kommentar ist vom 13.11., Julias Antwort vom 30.11.: als **neuer Kommentar** posten.

```
@juliahin Frage: Kannst du in der Antwort von Gemini den Link zur Multi-Lemma-Suche markieren, kopieren und hier als Text einfügen, statt ihn anzuklicken?
```

Die Fragezeile hat ohne Anfangswort 137 Zeichen und bleibt damit unter den 140, die `frage_text()` in `scripts/audit/build-issue-matrix.py` in ihre Liste übernimmt.

Kontext darunter, postfertig:

```
Danke fürs Wiederholen. Der Link in deiner Meldung (`#concepts&q=concept_21011000`) ist genau so gebaut, wie die Begriffshilfe es verlangt. Die Meldung „Es wurden keine mit deiner Suchanfrage … übereinstimmenden Dokumente gefunden“ kommt von der Google-Suche: Gemini schickt einen angeklickten Link offenbar als Suchbegriff an Google, statt ihn zu öffnen. Das passt zu deinem Test vom 19.10., bei dem kopierte Links im Browser gingen.

Offen ist nur noch die Multi-Lemma-Suche, die damals auch kopiert nicht ging. Dafür brauchen wir den Link als Text, also markieren und kopieren, nicht klicken. Hat Gemini diesmal keinen Multi-Lemma-Link ausgegeben, reicht ein kurzes „keiner dabei“.
```

Was die Antwort sagt und was die Quellen schon beantworten:

- **Julias Antwort ([30.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/498#issuecomment-7281607059))** gibt den Begriffslink `https://dhcraft.org/mhdbdb-tei-only/playground/#concepts&q=concept_21011000` und die Meldung, die nach dem Klick erschien. Der Wortlaut „Es wurden keine mit deiner Suchanfrage … übereinstimmenden Dokumente gefunden“ ist die Leerseite der Google-Suche, nicht eine Meldung des Playgrounds.
- **Der Link folgt der Vorlage:** `assets/downloads/mhdbdb-begriffshilfe.md` Zeile 37 gibt genau `https://dhcraft.org/mhdbdb-tei-only/playground/#concepts&q=<ID>` vor. `concept_21011000` ist „Weiblich/Frau“, den schon der externe Praxistest vom Oktober nannte (Kommentar vom [19.10.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/498#issuecomment-6265398419)).
- **Dass Links im Gemini-Chat nicht direkt öffnen**, hat Julia schon am [19.10.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/498#issuecomment-6266574913) gemeldet, und unsere Frage vom [04.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/498#issuecomment-6624775913) hat es der Oberfläche von Gemini zugeschrieben. Die neue Antwort zeigt, wie: als Google-Suche.
- **Der Playground öffnet einen richtig gebauten Multi-Lemma-Link** (am [08.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/498#issuecomment-6722881630) in Chrome geprüft), und `&amp;` statt `&` geht seit #686. Ohne den Link der KI bleibt offen, ob Gemini ihn anders baut.
- **Kein Commit seit der Antwort:** `git log HEAD --since=2026-11-30 -E --grep="#498([^0-9]|$)"` gibt nichts aus.

Warum B: Gefragt hatten wir zweimal (04.11., 13.11.) nach dem Multi-Lemma-Link. Die Antwort betrifft den Begriffslink und erklärt sich aus der Gemini-Oberfläche; zur Multi-Lemma-Suche sagt sie nichts. Ob sie geht, ist weiter offen.

**Falls Julia wieder keinen Link liefern kann:** Christian kann den Test selbst mit Gemini Flash fahren (Prüfschritte im Kommentar vom 19.10.) und den Link als Text sichern. Ist die Multi-Lemma-Suche dann in Ordnung, ist die Abnahme vom 19.10. erledigt und das Ticket kann zu.

**Labels:** stimmen für die Frage (`auto:blocked`, `wait:julia`, `area:frontend`, `effort:large`). `effort:large` beschreibt die Begriffshilfe von September, nicht die offene Abnahme; ein Umlabeln lohnt sich erst, wenn das Ticket nicht ohnehin bald zugeht.

Belege: Thread vollständig gelesen, Body plus 16 Kommentare (`gh api --paginate .../issues/498/comments`).

## Zum Schließen oder Umlabeln (D)

### #417 (Julia)

**Vorschlag:** `wait:julia` entfernen. `auto:blocked`, `wait:kzw`, `area:frontend` und `effort:medium` bleiben. Nicht schließen.

- **Julias Abnahme ([30.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/417#issuecomment-7281665462))**: „Ja, das funktioniert alles.“ Das beantwortet die Abnahmefrage vom [13.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/417#issuecomment-6860620474) (Filter nach Teammitglied und Jahr, Zotero-Link oben). Die Seite selbst hat sie schon am [19.10.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/417#issuecomment-6266928500) abgenommen.
- **Ihre Bemerkung „Zurücksetzen macht einen hard refresh“** ist kein Fehler: `assets/js/publikationen-filter.js` leert beim Klick auf „Zurücksetzen“ Teammitglied, „Jahr von“ und „bis“ und wendet den Filter neu an, ohne die Seite neu zu laden. Dass danach keine Auswahl stehen bleibt, ist Prüfschritt 4 vom 13.11. („alles steht wieder da“). Eine Antwort darauf ist nicht nötig.
- **Warum nicht schließen:** Im selben Kommentar vom 13.11. steht `@wachauer Frage: Soll das Team in Zotero künftig Open Access und Themen einheitlich markieren, damit wir dafür ebenfalls Filter bauen können?`. Katharina hat danach in #417 nicht geschrieben (letzter Kommentar von ihr: 10.11.). Die Frage steht also in ihrer Liste und braucht kein neues Posting.
- **Möglich, nicht vorgeschlagen:** Die Frage nach Open Access und Themen in ein eigenes Ticket auslagern und #417 dann schließen, weil der gebaute Teil abgenommen ist. Das ist Christians Entscheidung; sie spart ein offenes Ticket, kostet aber einen Umzug der Frage, die Katharina schon in ihrer Liste hat.
- **Kein Commit seit der Antwort:** `git log HEAD --since=2026-11-30 -E --grep="#417([^0-9]|$)"` gibt nichts aus. Die letzten Commits zu #417 sind `8c05ace08` (#705) und `2fd066d43` (Fehlerjournal), beide vom 13.11.

Belege: Thread vollständig gelesen, Body plus 13 Kommentare (`gh api --paginate .../issues/417/comments`).

### #147 (Katharina)

**Vorschlag:** `auto:blocked` durch `auto:pair` ersetzen und `wait:kzw` entfernen. `ingest`, `area:data` und `effort:large` bleiben. Nicht schließen. `auto:pair` und nicht `auto:full`, weil das Arbeitspaket im Anhang vorab eine Wahl von Christian braucht und Druckfahnen-Gate und Chrome-Prüfung seinen Rechner brauchen (`CLAUDE.md`, „Issue Labels“). Ohne das Umlabeln bleibt #147 auf „Ball bei uns“, weil `scripts/audit/build-issue-matrix.py` die Einträge nach den vorhandenen `wait:*`-Labels zuordnet, und ab dem Lauf vom 05.12. wird der Tageslauf rot (das Skript vergleicht das Antwortdatum 2026-11-27 strikt mit heute minus 7 Tage).

Katharinas Antwort vom [27.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/147#issuecomment-7213785520) beantwortet unsere Frage vom [27.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/147#issuecomment-7212486624) (Merge von #742): gemergt als `2c59a1b1e`. Seither ist auf `main` zu #147 gelandet (`git log HEAD --since=2026-11-27 -E --grep="#147([^0-9]|$)"`):

| Commit | PR | Inhalt |
|---|---|---|
| `4b5425c0e` | #751 | B2, d4 und d6 annotiert, 17 weitere Lemma-Korrekturen |
| `08754ed7c` | #758 | 21 Zeugen in `tei/` registriert, Lemma `gesprinc`, Indexe 4.3.0 und 1.10.0 |
| `eba550c1f` | #760 | Lesetext blendet Anmerkungen der Transkriptionen aus |
| `7d667c407` | #765 | Fragebogen für Silvan Wagner, seine 75 Antworten und Parallelstellen, Indexe 4.3.1 und 1.10.1 |
| `c43ebef75` | #766 | `machstu` unter `machtestu` (Entscheidung KZW 30.11.), Indexe 4.3.2 und 1.10.2 |

Auf der Liste steht #147 nur, weil keiner unserer Kommentare danach eine Fragezeile an Katharina trägt. Unser letzter Kommentar ([30.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/147#issuecomment-7271028382), Befund aus dem Doku-Check) sagt ausdrücklich: „Für KZW entsteht keine neue Frage, das Paket liegt bei uns.“ Ihre Antwort entscheidet also nichts mehr, was offen wäre (deshalb nicht A), und sie wirft keine Folgefrage auf (deshalb nicht B). Was bleibt, ist der falsche Zustand der Labels: D.

## Auftrag für eine autonome Session (A)

Keiner aus diesem Lauf. Der folgende Anhang ist kein A-Eintrag, sondern ein Entwurf für unseren eigenen Befund in #147 vom 30.11. Abschicken lässt er sich erst, wenn #147 nicht mehr `auto:blocked` ist (Vorschlag oben unter D) und Christian den Weg gewählt hat.

### Anhang zu #147: den Editionsverweis der 21 Weingruß-Header auflösen

**Befund vom 30.11., nachgemessen:** In allen 21 `tei/BRE_*.tei.xml` trägt `bibl[@type="digitalIntermediary"]` `corresp="#BRE_X_BRE_X"`, und kein `<biblStruct>` steht im Header (`grep -L '<biblStruct' tei/*.tei.xml` listet genau die 21 BRE-Dateien, sonst keine).

**Neu gegenüber dem Kommentar vom 30.11.:** Das Ziel gibt es schon, nur nicht im Header. `authority-files/works.xml` trägt je Zeuge unter `relatedItem` ein `<biblStruct type="web" xml:id="BRE_X_BRE_X" key="BRE_X">` für die Seite im Brevitas-Wiki (etwa Zeile 23738 für `BRE_CGM216`, mit Wiki-URL samt `oldid`, Datum der Revision und Lizenzhinweis). Bei 666 der 667 übrigen Texte steht dasselbe `biblStruct` zusätzlich im Header unter `msDesc/additional/listBibl`, und dorthin zeigt der Verweis: `tei/ABG.tei.xml` Zeile 58 `<biblStruct type="bookSection" xml:id="ABG_ABG" …>`, gleich lautend in `works.xml` Zeile 23064. **Die Ausnahme ist WZB, ausgerechnet das Vorbild des Skriptkommentars unten:** Im Header von `tei/WZB.tei.xml` steht das `biblStruct` `WB-DEA` der Digitalen Edition, das web-`biblStruct` `WZB_WZB` steht nur in `works.xml` (Zeile 24424; `grep -c WZB_WZB tei/WZB.tei.xml` gibt 0 aus). Gemessen vom Reviewer dieses Laufs per lxml, die WZB-Zeile von der Session nachgemessen. `scripts/ingest/bre/23-normdaten.py` setzt den Wert bewusst so (`soll_b = f"#{sigle}_{sigle}"  # wie WZB_WZB: xml:id des biblStruct im Werkeintrag`), hat aber das `biblStruct` nicht in den Header kopiert.

**Was schon entschieden ist:** Gemeint ist das `biblStruct` der Wiki-Seite, das schon in `works.xml` steht, nicht eines der Hirzel-Druckausgabe. Die Druckausgabe in den Header zu nehmen, hätte Katharinas Entscheidung vom [24.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/147#issuecomment-7128831889) widersprochen („Überlieferung, Ausgaben, Übersetzungen und Forschung nehmen wir nicht in den TEI-Header auf … stattdessen wird je Zeuge auf die Seite im Brevitas-Wiki verwiesen“). Der Kommentar vom 30.11. sprach vom „`<biblStruct>` für die Edition“ und von der abgehakten Checkliste im Body („`<biblStruct>` für Hirzel-Edition“); beides ist mit dem 24.11. überholt. Das Paket darf das Hirzel-`biblStruct` deshalb **nicht** anlegen.

**Vorab zu treffende Entscheidung (für den Kickoff, Abschnitt 6 der Vorlage):** zwei vertretbare Wege, ohne Empfehlung dieses Laufs.
1. **Das `biblStruct` aus `works.xml` in den Header kopieren**, wie bei 666 der 667 übrigen Texte. Dann löst der Verweis auf. Dagegen: WZB, das Vorbild, hält das web-`biblStruct` gerade nicht im Header, und der Header wiederholte Autor, URL mit `oldid` und Revisionsdatum, die der `digitalIntermediary`-`bibl` schon trägt (`tei/BRE_CGM216.tei.xml` Zeilen 51 bis 59 gegen `works.xml` Zeilen 23738 bis 23749). Ob das unter Katharinas „nicht aufblähen“ vom 24.11. fällt, entscheidet sie, nicht dieser Lauf; im Zweifel ist das eine Frage an sie, bevor das Paket losgeht. `docs/TEI-MODEL.md` Zeile 100 nennt die 21 BRE-Zeugen heute als Ausnahme („whose header carries only the `<bibl type="digitalIntermediary">`“, 667 von 688); die Ausnahme und die Zahl fallen dann weg.
2. Den Verweis `@corresp` entfernen. Das Schema lässt ihn weg (`schema/mhdbdb.rnc`, `bibl`: `attribute corresp { text }?`), die Ausnahme in TEI-MODEL.md bliebe und bekäme einen Satz zum fehlenden Verweis.

Hat ein `biblStruct` im Header eine Wirkung im Frontend oder im Index, ist das bei Weg 1 eine sichtbare Änderung; das prüft die Session zuerst (Leseansicht, Metadatenpanel, `scripts/build-corpus-index.py`, `scripts/build-api.py`) und schreibt das Ergebnis in den PR.

**Dateien:** die 21 `tei/BRE_*.tei.xml` (nur der Header); `scripts/ingest/bre/23-normdaten.py` (bei Weg 1 das Kopieren, idempotent, mit derselben Prüfung auf unerwartete Werte wie die übrigen Schritte); `scripts/ingest/bre/test_bre.py` (der Normdaten-Test bei Zeile 569 prüft heute nur `@corresp`); `docs/TEI-MODEL.md` Zeile 100.

**Data-Change-Lifecycle:** greift, weil `tei/` geändert wird (`docs/DATA-MODEL.md` → Data-Change-Lifecycle; Indexe, API, Begriffshilfe, `variants.xml` nach Maßgabe dessen, was der Header berührt). `python scripts/audit/ci-lokal.py --lang` im Hintergrund. Das Druckfahnen-Gate braucht für diesen Diff keine Quellen, weil nur Wiki-Angaben aus `works.xml` bewegt werden; ob `ci-lokal.py` es trotzdem auslöst, sagt das Skript.

**Aufwand:** `effort:small` (ein Skriptschritt, 21 Header, eine Doku-Zeile).

### Was offen bleibt und kein Arbeitspaket für diese Session ist

Diese Punkte stehen hier, damit Christian sie beim Kickoff ausschließen oder selbst erledigen kann. Keiner ist eine neue Frage an Katharina.

- **Druckfahnen-Gate für #751, #758, #765 und #766 nicht gelaufen.** Die Commit-Texte sagen es selbst: `4b5425c0e` (#751) und `08754ed7c` (#758) „Quellen auf diesem Rechner nicht vorhanden“, `7d667c407` (#765) und `c43ebef75` (#766) „Druckfahnen-Gate nicht gelaufen (Quellen fehlen auf dem Rechner)“. Zuletzt gelaufen ist es am 27.11. auf Christians Rechner für die Stände bis #747 und #742 ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/147#issuecomment-7212486624)). Das kann nur jemand mit `sources/weingruesse/` nachholen (`sources/INVENTAR-ARCHIV.md`, Zeile zu `weingruesse/`); eine Cloud-Session hat die Quellen nicht.
- **Chrome-Prüfung nicht möglich** steht in den Commits `08754ed7c` (#758), `eba550c1f` (#760), `7d667c407` (#765) und `c43ebef75` (#766). Nachholen kann es eine Session mit Claude in Chrome (`CLAUDE.md`, "Frontend work is verified in Chrome").
- **Offene Lemma-Hinweise** aus `ingest/bre/pruefung/README.md` Zeile 71: `machstus` (`BRE_HS5339A_106r_5_1`, `BRE_MGQ2370_29r_17_1`, ohne Lemma) und `dienst` in `BRE_D3_11_26_1` und `BRE_D5_11_22_1` (steht als Substantiv dienest, vermutlich Verb dienen). Dazu `BRE_MSCRM50_144v_13_1` („Gelobt seyt“, Zeile 65) unentschieden und die kuratorische Konzeptzuordnung von `lemma_79831` gesprinc (Zeile 83). Das sind Fälle für die abschließende Prüfseite für Silvan aus dem Plan vom [26.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/147#issuecomment-7199893693), nicht für eine Frage jetzt.
- **`18-corresp.py` läuft auf `main` nicht durch** (Commit-Text von `7d667c407`). Ohne Fehlermeldung im Commit; ein eigener Blick lohnt vor der nächsten Annotation.
- **Sprachstufe** hängt weiter an #118 (Header: „Sprachstufe offen, #118“).

Belege: Thread vollständig gelesen, Body plus 24 Kommentare (`gh api --paginate .../issues/147/comments`); Header von `tei/BRE_CGM216.tei.xml` und `works.xml` ab Zeile 23732 auf `c43ebef75` gelesen.

### Kickoff-Entwurf

Nach `docs/playbooks/KICKOFF-VORLAGE.md`. Der Betriebsvertrag wird beim Abschicken eingefügt, hier nur verwiesen.

```
1. Autorisierung: Issue-Session. Commits und Pushes auf einen claude/*-Branch, ein PR. main bleibt tabu. Die allgemeine Freigabe in CLAUDE.md reicht nicht weiter als dieser Kickoff.

2. Betriebsvertrag: [hier BETRIEBSVERTRAG.md vollständig einfügen]

3. Umfang (Vorbedingung: #147 ist nicht mehr auto:blocked, siehe D-Vorschlag in derselben Datei): #147, der Anhang aus docs/playbooks/routinen/2026-12-01-ball-rueckgabe.md: den Verweis bibl[@type="digitalIntermediary"]/@corresp="#BRE_X_BRE_X" in den 21 Headern tei/BRE_*.tei.xml auflösen. Plan, Dateien und Belege stehen dort.

4. Weichen: npm test frei. Data-Change-Lifecycle aus docs/DATA-MODEL.md vollständig, python scripts/audit/ci-lokal.py --lang im Hintergrund.

5. Nicht anfassen: kein biblStruct der Hirzel-Druckausgabe (Entscheidung KZW 24.11.2026 in #147: keine Ausgaben im Header). Keine Lemma-, Wortart- oder Bedeutungsänderung an den Zeugen. Nichts aus sources/weingruesse/. Die übrigen offenen Punkte von #147 (Druckfahnen-Gate, Chrome-Prüfung, machstus, dienst, 18-corresp.py, #118).

6. Vorab entschieden: [Weg 1, das biblStruct aus works.xml in den Header kopieren, ODER Weg 2, @corresp entfernen; Christian wählt]. Vorher prüfen und im PR berichten, ob ein biblStruct im Header Leseansicht, Metadatenpanel, Corpus-Index oder API ändert.

7. Notationsfallen: Die Befundnummern "nr 15" usw. in ingest/bre/pruefung/README.md sind Verdachtsnummern, keine Issue-Nummern.

8. Unbeschaffbarer Input führt zum dokumentierten Überspringen, nicht zum Warten und nicht zum Nachfragen.
```
