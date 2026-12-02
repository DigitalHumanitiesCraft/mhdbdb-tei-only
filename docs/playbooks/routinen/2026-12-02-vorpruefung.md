Ergebnis des Laufs vom 2026-12-02 nach `docs/playbooks/VORPRUEFUNG.md`, auf dem Stand von #44 aus dem Lauf `issue-matrix.yml` vom 2026-12-01T22:48:44Z: 11 von 40 Fragen geprüft, 5 jünger als 14 Tage, 24 schon vorgeprüft.

Herkunft der Zahlen in dieser Zeile: `gh api repos/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/44 --jq .body`, Abschnitt „Für Katharina“ zwischen den PERSONEN-Markern: 40 Zeilen mit der Art `Entscheiden`, davon 35 mit `seit` vor dem 2026-11-18, also mehr als 14 Tage vor dem Laufdatum. Von diesen 35 stehen 24 mit demselben Kommentar-Link schon in `2026-11-18-vorpruefung.md`, und keins der 24 Tickets hat seit dem 2026-11-18 einen neuen Kommentar (`gh api "repos/.../issues/N/comments?since=2026-11-18T00:00:00Z"`, je 0 Kommentare mit `created_at` ab dem 18.11.). Übrig: 11. Datum des Stands: `gh api "repos/DigitalHumanitiesCraft/mhdbdb-tei-only/actions/workflows/issue-matrix.yml/runs?per_page=1" --jq '.workflow_runs[0].created_at'`. Offene PRs mit Kopf `claude/vorpruefung-*`: keine. Geprüfter Stand: `origin/main` = `ecbccea97`.

Gelaufen als monatliche Cloud-Routine. Geschrieben wurde nichts außer dieser Datei: kein Kommentar, kein Label, kein Ping. Jede Frage wurde gegen Thread, verlinkte Tickets, Commits, Daten und Doku gehalten. Die tragenden Befunde der Klasse 2 (die Vorlage zu `Nui | czig` in `ingest/wzb/WB-DEA/04_numeri.xml`, die FLG- und FLG1-Einträge in `works.xml`) und die Header-Stellen in NEIM und FB hat der Lauf zusätzlich selbst nachgesehen. Nicht lesbar waren der JSON-Anhang in #364 (GitHub-Anhang, 403) und der Vault `wachauer/mhdbdb-obsidian-vault` (für die Session nicht freigegeben); wo das zählt, steht es bei der Frage.

**Ergebnis:** Keine Frage ist anderswo ganz entschieden (Klasse 1: 0). Zwei sind aus den Quellen beantwortbar und lassen sich zu einer Bestätigung verkürzen, fünf enger fassen, vier bleiben offen.

## Übersicht

| Ticket | Klasse | Vorschlag |
|---|---|---|
| #486 | 2 | Die Daten entsprechen wörtlich ihrer Klarstellung vom 20.10.; die Frage wird zur Bestätigung fürs Schließen. Ihr „Korrigiere Zotero eigenständig“ vom 12.11. ist vermutlich ein Auftrag an uns. |
| #390 | 2 | Das zerrissene Wort ist laut Vorlage WB-DEA „fünf-“ plus „czig“ (Num 2,6: 54.400); „Nui“ ist eine Randnotiz. Beide Optionen der Frage treffen nicht. |
| #364 | 3 | Auf die Geltung von Alans Prüfung verkürzen (Präzedenz stat, #371); die 16 offenen Belege und die Neulemmata danach. |
| #358 | 3 | FB ist belegt (Seiten der Ausgabe Lachmann 1841); gefragt bleibt nur DIO. |
| #453 | 3 | Als Bestätigung „analog 260a“ stellen; der `<change>`-Eintrag im NEIM-Header sagt heute noch „offen“. |
| #609 | 3 | Das „ob“ hat sie am 20.10. entschieden; offen ist nur die Länge der Zitate. |
| #560 | 3 | HZU2-Währung und PKP-Platzhalter als Bestätigung, WVV/NEIM nach der #228-Regel; echte Restfrage ist das buchstabierte Alphabet. |
| #417 | 4 | offen lassen, eine Entscheidung über Pflegeaufwand in Zotero. |
| #216 | 4 | offen lassen, vier Leseentscheidungen, die weder Korpus noch Regel noch Edition treffen. |
| #447 | 4 | offen lassen, eine Handlung in ihrem eigenen Doc. |
| #141 | 4 | offen lassen; die Lizenz klärt Alan, und die Übergangslösung „wie NEI“ steht im Thread als Aufgabe für Alan, nicht als ihre Festlegung. |

Zusammen: Klasse 1: 0, Klasse 2: 2, Klasse 3: 5, Klasse 4: 4, Summe 11.

**Zum Einsetzen der neuen Zeilen** (Klasse 2 und 3), Hinweis aus `CLAUDE.md` („Who is on turn“): Eine Frage wird nur dann oben auf unseren letzten Kommentar editiert, wenn der neuer ist als Katharinas letzte Antwort, sonst als neuer Kommentar gepostet. Bei allen sieben ist unser letzter Kommentar an sie neuer als ihr letzter; die Zeile „Zeitpunkte“ nennt je Frage die Daten. Bei #560 ist unser letzter Kommentar im Thread allerdings einer an Julia (siehe dort). Die neuen Zeilen bleiben samt Präfix unter den 140 Zeichen, die `frage_text()` in `scripts/audit/build-issue-matrix.py` übernimmt (gemessen mit Python `len()`), und enthalten keins der Zeichen, die es streicht (Stern, Unterstrich, Backtick, Raute, schließende spitze Klammer, `scripts/audit/build-issue-matrix.py` Zeile 473).

## Klasse 1: anderswo entschieden

Keine.

## Klasse 2: aus den Quellen beantwortbar

### #486 (seit 2026-11-13)
- Frage heute: Stehen Textumfang und Editionsangaben von FLG und FLG1 jetzt so, wie du es willst, sodass wir 486 schließen können? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/486#issuecomment-6860331416))
- Klasse: 2
- Belege:
  - Ihre Klarstellung vom [20.10.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/486#issuecomment-6296624302): „FLG: Buch 1–2. FLG1: Buch 3–7.“, dazu die Editionsnachweise in ihrem Wortlaut.
  - `authority-files/works.xml` auf `ecbccea97`: Zeile 1921 „Das fließende Licht der Gottheit (Buch 1-2 / Vollmann-Profe 1990)“, Zeile 1930 „Bd. I: Text (Buch 1-2)“, Zeile 1961 „(Buch 3-7 / Neumann MTU 1990)“, Zeile 1970 „Bd. I: Text (Buch 3-7)“ (`sed -n '1921p;1930p;1961p;1970p' authority-files/works.xml`).
  - `tei/FLG.tei.xml` nennt in der Notiz zusätzlich Bd. II (Untersuchungen, 1993), und der Harsch-Link geht auf die Adresse, die sie am [12.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/486#issuecomment-6824017497) geschickt hat.
  - Umgesetzt in `84dca208e` (#672) und `ea131613e` (#706). Auf unseren Stand vom 04.11. hat sie am 12.11. nur die beiden Nebenfragen beantwortet (Link, Zotero) und nichts beanstandet; eine ausdrückliche Zustimmung fehlt.
- Nebenbefund, bei uns: Am 12.11. schrieb sie „Korrigiere Zotero eigenständig.“ Unser Kommentar vom 13.11. las das als „Zotero korrigierst du selbst“. Der Kommentar vom [16.10.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/486#issuecomment-6216673994) zu FLG („Claude soll den vorhandenen Zotero-Eintrag bibliografisch sauber auf den verwendeten Textband von 1990 ausrichten“) spricht dafür, dass der Imperativ an uns geht. Die Ausnahme für die FLG1-Notiz steht weiter in `scripts/sync/enhance_works_with_zotero.py` (Zeile 115). Den Zotero-Stand selbst hat der Lauf nicht geprüft.
- Vorschlag: Die Frage zur Bestätigung verkürzen und den Zotero-Punkt richtigstellen. Ob geschlossen wird, entscheidet sie.
- Neue Zeile: `@wachauer Frage: Die FLG- und FLG1-Angaben entsprechen jetzt wörtlich deiner Klarstellung vom 20.10., dürfen wir das Ticket schließen?`
- Zeitpunkte: unser letzter Kommentar 2026-11-13, ihr letzter 2026-11-12.

### #390 (seit 2026-11-08)
- Frage heute: Soll Nui | czig in der Wenzelsbibel als „Nuinczig“ (Klaus' Wortform) oder als „Nuiczig“ (die beiden Hälften, wie sie im Text stehen) zusammengeführt werden? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/390#issuecomment-6724797694))
- Klasse: 2
- Belege:
  - Die Ingest-Vorlage `ingest/wzb/WB-DEA/04_numeri.xml` (um Zeile 16357, `grep -n "Nui"`) hat in dieser Reihenfolge: „Und alle czal ſeíner ſtreitenden vier vnd fŭnf-“ mit Trennstrich am Zeilenende, dann zwei `<seg ana="instruction_note">` mit „2ᵐraᵐ“ und „ii Nui“, dann `<pb n="132r"/>`, der Kolumnentitel `<fw ana="header">NUM</fw>`, dann „czig touſent vier hundert“.
  - Der Satz ist also „vier vnd fŭnf-|czig tousent vier hundert“, 54.400: die Zahl Issachars in Num 2,6 (dieselbe in Num 1,29). Die Randnotiz „ii“ passt zu Kapitel 2.
  - In `tei/WZB.tei.xml` (Zeilen 134204 bis 134212) steht `WZB_131vb_33_3` „funf“ heute an `lemma_7285` (fünf), danach „2ᵐraᵐ“, „ii“ (`WZB_131vb_35_0`, `lemma_13826`, DIG) und „Nui“. Das Ziel wäre `lemma_7289` (vünfzic), an dem in der WZB schon 44 Tokens hängen (`grep -c 'lemma_7289"' tei/WZB.tei.xml`).
  - Klaus' „Nuinczig“ erklärt sich daraus, dass seine Prüfseite ihm die Hälften als „Nui | czig“ vorgelegt hat.
- Vorschlag: Die Frage durch eine Bestätigung ersetzen: „funf“ und „czig“ werden zu „funfczig“ an `lemma_7289`, „Nui“, „ii“ und „2ᵐraᵐ“ gehen als Randnotiz in das Paket für Kolumnentitel und Marginalien. Die Entscheidung bleibt bei ihr.
- Neue Zeile: `@wachauer Frage: Ist Nui czig in Wahrheit funf czig (54.400, Num 2,6), mit Nui als Randnotiz wie in der Vorlage WB-DEA?`
- Zeitpunkte: unser letzter Kommentar 2026-11-08, ihr letzter 2026-10-12.

## Klasse 3: enger fassbar

### #364 (seit 2026-11-04)
- Frage heute: Dürfen wir die 31 Belege, die Alan auf der Prüfseite vom 23.09. einem vorhandenen Lemma zugeordnet hat, so umhängen, und entscheidest du die übrigen 35 Belege (neue Lemmata, offen gelassen oder nicht bearbeitet)? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/364#issuecomment-6624775538))
- Klasse: 3
- Belege:
  - Die Daten sind seit der Frage unverändert: 66 Tokens in 37 Dateien zeigen weiter auf die 35 IDs, die `lexicon.xml` nicht definiert; alle 35 stehen in `scripts/audit/lexicon-baseline.json`. Kein Commit nach dem 23.09. nennt #364.
  - Präzedenz: In #371 schrieb sie am [11.09.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/371#issuecomment-5632783552) „Die Belege werden gerade von Alan geprüft“, stellte am [15.09.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/371#issuecomment-5677967283) das JSON mit „Prüfer: Alan van Beek“ ein, und PR #456 setzte es ohne weitere Rückfrage um.
  - Unterschied: In #364 hat sie die Datei am [19.10.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/364#issuecomment-6265336677) ohne Text angehängt; eine Delegation an Alan steht für dieses Ticket nirgends. Den Anhang selbst konnte der Lauf nicht lesen (403); die Aufteilung der 66 Belege stammt aus unserem Kommentar vom 04.11.
- Vorschlag: Zuerst nur die Geltung von Alans Prüfung fragen; die offenen und unbearbeiteten Belege und die Neulemmata danach als Restfrage.
- Neue Zeile: `@wachauer Frage: Gilt Alans Prüfseite vom 23.09. wie seine stat-Prüfung als deine Entscheidung, sodass wir die 31 Belege umhängen?`
- Zeitpunkte: unser letzter Kommentar 2026-11-04, ihr letzter 2026-10-19.

### #358 (seit 2026-11-04)
- Frage heute: Sind die Seitenumbrüche in DIO (210 von 212 Einheiten mit 45 Versen, aus Julias Linecode-Seitenangaben) und FB (63 von 67 Einheiten mit 32 Versen) echte Seiten einer Handschrift oder Ausgabe, sodass sie als `<pb>` stehen bleiben? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/358#issuecomment-6624776347))
- Klasse: 3
- Belege:
  - FB: `tei/FB.tei.xml` Zeile 96 `<biblScope unit="page">594–660</biblScope>` zur Ausgabe „Hg. Karl Lachmann, Berlin 1841“; 67 `<pb>` von n="594" bis n="660". `docs/data/linecode-templates.csv`, Zeile FB: Linecode mit Seitenfeld und „Der Text ist ohne Satzzeichen und beginnt auf S. 594.“ Die Wort-IDs sind Seite plus Zeile (`FB_594001_0` bis `FB_660032_5`). Die FB-Seiten sind damit die Seiten der Ausgabe.
  - DIO: 212 `<pb>` von n="1" bis n="212", eingefügt in `795670240` (#26) aus den Linecode-Templates. Der Header nennt drei Vorlagen (Keller 1841, den E-Text von Harsch, die Göttinger Akademie-Ausgabe) und eine `note type="fidelity"`, nach der Zeilenumbrüche abweichen können. Auf welche Vorlage sich die Seitenzahlen beziehen, sagen die Quellen nicht.
- Vorschlag: FB als belegt melden (die `<pb>` bleiben), gefragt bleibt nur DIO.
- Neue Zeile: `@wachauer Frage: Sind die 212 Seitenumbrüche in DIO die Seiten der Ausgabe Keller 1841, sodass sie wie in FB als Seiten stehen bleiben?`
- Zeitpunkte: unser letzter Kommentar 2026-11-04, ihr letzter 2026-09-11.

### #453 (seit 2026-11-04)
- Frage heute: Sollen die beiden Zählbesonderheiten von C (Lied 9 ohne C 118 und 122, Lied 29 mit C 247a) als Anmerkung in die Konkordanz im Header von NEIM, oder reicht die Klärung hier und das Ticket kann geschlossen werden? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/453#issuecomment-6625715838))
- Klasse: 3
- Belege:
  - Präzedenz von ihr selbst, [08.10.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/453#issuecomment-6060041384): „Als Korrektur der Headerangabe ist daher ‚Lied 33 = C Str. 260a–265‘ belegt.“ Umgesetzt in `047dae093` (PR #558); `tei/NEIM.tei.xml` Zeile 105 „Lied 33 = C Str. 260a-265“. Für die Textnote am [15.10.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/453#issuecomment-6195267744): „Note muss nicht "260a" bekommen.“ Die C-Zählung gehört also in die Header-Konkordanz.
  - 247a ist dieselbe Art Besonderheit wie 260a; für „ohne 118, 122“ gibt es kein Vorbild.
  - Gegen „schließen ohne Eintrag“ spricht der Header selbst: `<change when="2026-10-10">` in Zeile 158 sagt „Die Abweichungen bei Lied 9 und Lied 29/30 sind offen.“
- Vorschlag: Als Bestätigung „analog 260a“ stellen; bei der Umsetzung den `<change>`-Eintrag nachziehen.
- Neue Zeile: `@wachauer Frage: Dürfen Lied 9 (ohne C 118, 122) und Lied 29 (mit C 247a) wie Lied 33 mit 260a so in die NEIM-Konkordanz?`
- Zeitpunkte: unser letzter Kommentar 2026-11-04, ihr letzter 2026-10-20.

### #609 (seit 2026-11-05)
- Frage heute: Sollen in den Explorer Textzitate aus der MHDBDB, und wenn ja, wie lang darf ein Zitat sein, wenn eine Textstelle sehr lang ist? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/609#issuecomment-6662815459))
- Klasse: 3
- Belege:
  - Das „ob“ ist entschieden, [20.10.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/609#issuecomment-6297056545): „Aus der MHDBDB müssen natürlich die Textzitate importiert werden.“
  - Eine Längenregel steht nirgends. Die Hauptsuche nimmt im KWIC 10 Wörter je Seite (`assets/js/app.js`, `kwicContextWords = 10`). In `playground/data/onama/argonauten.json` haben 158 Passagen eine Wortspanne, Median 30 Wörter, 130 davon höchstens 60 (Python über `realisierungen[].passagen[].wortspanne`, gemessen vom Prüf-Agenten).
  - Im selben Kommentar steht vor dieser Zeile eine `@juliahin Abnahme:` und danach eine zweite `@wachauer Frage:` (Vorschaubilder aus REALonline), die in #44 nicht erscheint.
- Vorschlag: Die Frage auf die Längenregel verkürzen, mit unserem Vorschlag als Bestätigung. Beim Edit die neue Zeile an die Stelle der bisherigen `@wachauer Frage:`-Zeile setzen, nicht vor die Abnahme.
- Neue Zeile: `@wachauer Frage: Passt für die Textzitate im ONAMA-Explorer: bis 60 Wörter ganz, darüber Anfang plus Link zur Leseansicht?`
- Zeitpunkte: unser letzter Kommentar 2026-11-05, ihr letzter 2026-10-20.

### #560 (seit 2026-11-08)
- Frage heute: Wie sollen Sigel (66), das buchstabenweise Alphabet (43) und die Währungskürzel in HZU2 (72) am Lemma abc behandelt werden? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/560#issuecomment-6722481021))
- Klasse: 3
- Belege (gemessen vom Prüf-Agenten mit Python über `tei/`, Stand `ecbccea97`, im Review nachgemessen):
  - Der Bestand hat sich verschoben: heute 765 Tokens in 48 Texten an `lemma_2` (bei der Frage 858 in 42), davon 523 in der WZB und 75 in HZU2, dazu 8 neue in Weingrüße-Zeugen (BRE_*).
  - HZU2: die 75 sind „d“ 53, „ß“ 19, „r“ 2, „k“ 1. 63 stehen direkt hinter einer römischen Zahl oder hinter „lib“, etwa HZU2_23514000000016_2 „raichen vi ß d . zu landtading“, 8 weitere hinter „ß“, „zwen“, „hb“ oder „n“, etwa HZU2_23514000000027_7 „vi ß vnd zwen d . zu wandel“. Die Stellung allein ist aber kein Bedeutungsbefund: zwei der 63 (HZU2_25814191214011_9 und _11) stehen in „anno millesimo quadringentesimo xviiii . d . d . in cons .“, also hinter einer Jahreszahl und vor keinem Betrag. Dazu kommen vier, die sicher keine Währung sind (etwa „jans der r“, „geben d em wirdigen“ als zerrissenes „dem“). Als Währung gelesen werden können damit 69 von 75. Präzedenz im selben Text: „phen“ in HZU2_7613310331006_6 „sechzig wienner phen“ hängt schon an `lemma_4633` (phenninc).
  - Sigel: von den 37 PKP-Tokens stehen 36 in der Formel „der guote sant n .“ (auch „guoten“, „guten“, „gute“) mit wechselndem Heiligen, etwa PKP_2591120230_8 „diu guote sant n .“, der 37. in „nothelfære sant n“; das N. ist der Platzhalter für den Heiligennamen, kein Sigel. Echte Editionssigel (WVV in `<supplied>`, NEIM „c str . 11 - 19“) fallen unter ihre Regel aus [#228, 28.07.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/228#issuecomment-5102006780): „nur die, die moderner editorischer Apparat sind. Beispielsweise "str", "c str. 1" oder "hs"“.
  - Alphabet: keine Entscheidung gefunden (Beispiele MR2 „so schryb ein b“, FR3 „daz erst ein a , b c d e genennet“, AMI „ich lere in daz a b c“).
- Vorschlag: HZU2 (d an phenninc, ß an schillinc, die sechs Ausreißer einzeln) und PKP als Bestätigung vorlegen, die Sigel nach der #228-Regel behandeln, nur das Alphabet als Restfrage stellen. Die Julia-Frage im selben Thread (iacinct, WZB) bleibt davon unberührt.
- Nebenbefund, bei uns: 9 „lib“ (Pfund) in HZU2 hängen an `lemma_3738` (lîp), etwa HZU2_23514000000087_22 „vmb xxxii lib d zu wanndel“.
- Neue Zeile: `@wachauer Frage: Dürfen d und ß in HZU2 an phenninc und schillinc, sant N. in PKP aus abc raus, und was gilt fürs buchstabierte Alphabet?`
- Zeitpunkte: unser letzter Kommentar an sie 2026-11-08, ihr letzter 2026-10-16. Danach stehen von uns vier Kommentare an Julia (13.11. und dreimal 27.11.); unser letzter Kommentar im Thread ist also der vom 27.11. an Julia. Die neue Zeile gehört deshalb in einen neuen Kommentar, nicht oben auf den vom 08.11.

## Klasse 4: bleibt offen

### #417 (seit 2026-11-13)
- Frage heute: Soll das Team in Zotero künftig Open Access und Themen einheitlich markieren, damit wir dafür ebenfalls Filter bauen können? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/417#issuecomment-6860620474))
- Klasse: 4
- Belege: Team- und Jahresfilter sind mit PR #705 gebaut und von Julia am [30.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/417#issuecomment-7281665462) abgenommen. Zu Open-Access- oder Themen-Tags steht nirgends eine Entscheidung; `data/zotero-publikationen.json` enthält weder Rechte noch Tags.
- Vorschlag: offen lassen. Ob das Team ein Merkmal und ein Schlagwortvokabular in Zotero pflegt, ist eine Entscheidung über Pflegeaufwand. Julias Anmerkung zum Zurücksetzen (Hard Refresh) liegt bei uns.
- Zeitpunkte: unser letzter Kommentar 2026-11-13, ihr letzter 2026-11-10.

### #216 (seit 2026-11-08)
- Frage heute: Sind WGA1186005, RLS1403041, FR130260304 und FR130010607 Personifikationen (NAM, "Frau Minne") oder normales Nomen? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/216#issuecomment-6725503169))
- Klasse: 4
- Belege: Die vier Stellen mit Kontext aus `tei/`: WGA „wænt spiln mit der vrouwen minne . / si vüert in hin über die boume“; RLS „die dâ minnen reine zuht , / frowen minne fruht ;“; FR1 „wer zeret brustlich vroun minne gut ?“; FR1 „daz dritte ist durch der hochsten vrouwen minne .“ Das Majuskel-Kriterium, das sie am [01.09.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/216#issuecomment-5495934912) zugelassen hat, ist in allen drei Texten stumm: keine *minne*-Form in WGA, RLS oder FR1 trägt `rend="upper_case_first_letter"`. `docs/POS-TAGSET.md` §8 nennt die vier ausdrücklich als offen bei ihr.
- Vorschlag: offen lassen, vier Leseentscheidungen, die die Quellen nicht treffen. Beim nächsten Edit die Stellen mit Sigle und Vers nennen statt mit xml:ids, die `frage_text()` ohne Unterstriche unlesbar macht.
- Zeitpunkte: unser letzter Kommentar 2026-11-08, ihr letzter 2026-09-01.

### #447 (seit 2026-11-06)
- Frage heute: Kannst du die Änderungsvorschläge in deinem Doc „KI-Workflow der MHDBDB Next“ annehmen oder ablehnen? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/447#issuecomment-6681575829))
- Klasse: 4
- Belege: Eine Handlung in ihrem eigenen Dokument, keine Sachfrage. Seit dem 01.11. nennt kein Commit #447; das Doc und der Vault waren für den Lauf nicht lesbar.
- Vorschlag: offen lassen.
- Zeitpunkte: unser letzter Kommentar 2026-11-06; im Thread hat sie nur den Body geschrieben (2026-09-17).

### #141 (seit 2026-11-17)
- Frage heute: Darf der mittelhochdeutsche Editionstext von "Der Borte" nach Ridder/Ziegeler (Schwabe 2020) unter CC BY 4.0 in die MHDBDB, oder behandeln wir ihn wie die anderen Editionen unter 25 Jahren (`availability status="restricted"`, no-print)? ([Kommentar](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/141#issuecomment-6960740064))
- Klasse: 4
- Belege:
  - Unser Kommentar vom [18.11.](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/141#issuecomment-6986262077) schreibt ihr zur Lizenzfrage nur zu, dass Alan sich darum kümmert und in den Ingest eingebunden wird („Katharina hat am 18.11. festgelegt, dass Alan sich um die Lizenzfrage … kümmert“). Der Satz „Bis zur Klärung wird für die Borte dieselbe Handhabung wie für NEI vorgesehen: Lesefassung ja, Druckfassung nein“ steht dort ohne Zuschreibung unter „Aufgaben für Alan“, Punkt 2. Eine Festlegung von ihr zur Übergangslösung ist damit nicht belegt.
  - Ihr „Borte ja“ vom [26.11. in #537](https://github.com/DigitalHumanitiesCraft/mhdbdb-tei-only/issues/537#issuecomment-7200431413) gibt die Ankündigung frei (PR #748), nicht die Lizenz. Eine Rückmeldung von Alan steht in keinem Thread. Die Rechtsfrage selbst hat der Lauf nicht beurteilt.
- Vorschlag: offen lassen. Die Lizenz hängt an Alans Klärung, und die Übergangslösung ist unser Vorschlag, nicht ihre Antwort; die Frage nach beiden Teilen bleibt, wie sie ist.
- Zeitpunkte: unser letzter Kommentar 2026-11-18 (er beginnt mit „@wachauer:“ ohne „Frage:“), ihr letzter 2026-11-11.
