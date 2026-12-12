---
name: querschnitt-review-fallen
description: Wiederkehrende Denkfallen im Review
metadata:
  type: project
---
**Was der Diff nicht zeigt**
- #397-Frage: was macht der Fix wahr, woran hing etwas am Gegenteil? Schreiber und Kopien suchen. Neuer Dateityp: Endungslisten der Gates greppen und prüfen, ob der Fall den Zweig erreicht (ein `continue` davor macht ihn tot). Ein „der Konsistenz halber" mitgeänderter Nachbarzweig ist der Ort, an dem #397 trifft.
- Das Dokument, das die Änderung motiviert, beschreibt oft das alte Verhalten: nach dem Auslöser greppen, nicht nur nach dem Bezeichner.
- Ein Datenfix, der einen offenen Fall erledigt, lässt `docs/ROADMAP.md` und die README unter `ingest/<fall>/` stehen: die IDs über beide greppen.
- **Lemma-Auflösung (CONTRACTS §C) hat Spiegel:** `scripts/audit/compare-findebuch-resolution-259.py` `resolve()`, `scripts/audit/measure-stage3-resolution.py`, `docs/DATA-MODEL.md`, Skripttabelle in `docs/DEVELOPMENT.md`, `hilfe-korpussuche.html`, `hilfe-playground.html`, ADR-016 in `docs/DECISIONS.md`. Bei jeder Regeländerung alle greppen, auch nach dem Beispielwort. Korrigiert ein Fix eine Skriptmeldung, die argparse-`help=` daneben mitlesen.
- Fix an einem Feldleser: über `assets/` UND `playground/` greppen, auch in Template-Strings.
- Bekommt nur ein Teil der Skripte einen Guard, stimmt der Sammelsatz der Tabelle nicht mehr (`scripts/review/README.md`): je Zeile `grep -c realpath <skript>`.

**Gates und Ausnahmen**
- Benannte Ausnahme: greift sie an der Bedingung oder am Namen? Am Namen schaltet sie die Prüfung ab. Prüft das Gate den Wert oder nur zwei Stellen desselben Autors?
- Vor Klasse A über eine Invariante die Basis mitmessen: hält sie dort nicht, ist es Vorbestand.
- Zahlen stehen oft mehrfach: nach dem Gate-Lauf `grep -rn` über die alte Zahl.
- Ein nachgetragener Ausnahmesatz erbt den Geltungsbereich seines Absatzes: jedes dort genannte Skript in-process mit kaputter Antwort sondieren.
- Harter Fehler NACH dem ersten Schreibvorgang ist kein Guard: Zeile des `raise SystemExit` gegen die des ersten `write_text`.
- Zwei Fälligkeiten mit Vorrang: setzt der Vorrang-Lauf den Marker der anderen Art zurück, ohne deren Prüfung zu leisten?
- **Assertion gegen die eigene Obermenge** (`expect(teil).toBeLessThanOrEqual(ober)`) kann nicht fehlschlagen, wenn die Teilmenge per Konstruktion darin liegt. Soll sie belegen, dass das Prüfmaterial den Fall enthält, muss sie strikt sein.

**Prompt, JOURNAL, Threads**
- Zahlen im Prompt stammen oft aus Verdichtungen: im Thread nachlesen (UTC), wachsende Zahlen nur als damals <= jetzt. Personennamen gegen contributors.xml.
- „Ich habe selbst nachgemessen" wiederholt meine Methode: eigene Vorrundenbefunde mit einer ANDEREN Messung prüfen.
- **Der Laufplan (`docs/playbooks/kickoffs/<datum>-lauf.md`) bewegt sich nach dem Abzweig:** `git diff <basis> origin/main` darauf, vor dem Bericht erneut `git fetch`. „origin/main hat seither nur X geändert" selbst per `git log <basis>..origin/main --stat` messen, nach jedem Rebase die Gates erneut.
- Kickoffs und JOURNAL sind datierte Protokolle, ein Zitat einer später geänderten Regel ist kein Befund. Die `CLAUDE.md` im Session-Kontext kann älter sein als HEAD: per `git grep` messen.
- **Eine Freigabe aus einem Kickoff ist laufgebunden:** zitiert Regeltext sie als stehende, den Scope im Kickoff nachlesen.
- Eine Regel aus einem Issue-Kommentar hat eine zweite Quelle, die Label-Ereignisse der Autorin danach (`gh api .../issues/N/timeline`). Label-Vorschläge setzt die Koordination oft Minuten nach dem Commit um, das ist kein Befund an der Datei.
- Text für eine Datei, die ein paralleler Branch ändert: erst `git diff origin/main...<branch> -- <datei>`.
- Fix gegen ein nacktes `#N` (Fremd-Issue) auch in der Commit Message des Fixes nachprüfen: `git log --format=%B <basis>..HEAD | grep -n -E '(^|[^/a-z0-9])#[0-9]+'`, Treffer mit `gh issue view N --repo <dieses>` gegenhalten.
- Eine Belegzeile, die ein Zitat findet, belegt das Zitat: bei einer Verdichtung den Primärkommentar öffnen. Antwortet eine neue Fundstelle auf einen Zuschreibungsbefund, die ganze zitierte Tabelle lesen, nicht nur die genannten Zeilen, und `git grep` über Kickoffs nach Gegenfällen.
- **Textvorschlag eines Menschen „wörtlich übernehmen":** Wortlaut UND Absatzfolge prüfen (Kommentar per `gh api repos/<o>/<r>/issues/comments/<id> --jq .body`, an Leerzeilen splitten, Whitespace normalisieren, `find()`-Reihenfolge im Seitentext). `meta description`/`og:description` behalten oft den alten Wortlaut.
- **Lizenz- oder Freigabesatz mit Belegzeile „zitiert X wörtlich"**: Thread per `--json comments` ziehen und nach `freigeg|Nachnutz|Lizenz` über ALLE Kommentare suchen (Python mit `PYTHONIOENCODING=utf-8`). Am 19.11.2026 (#262) stand im genannten Kommentar kein Zitat mehr: KZW hatte es am Vorabend selbst herausgelöscht. Fehlt ein Zitat, die Edit-History lesen (`gh api graphql`, `userContentEdits { editedAt editor { login } diff }` auf die `node_id` des Kommentars): ein vom Menschen entferntes Zitat ist kein Beleg mehr und wird nicht zurückgeholt.
- **Ball-Rückgabe:** jede Bedingungsverzweigung im Plan gegen den Thread halten (hat KZW X schon bestätigt?). Eine ihr zur Wahl gestellte Option ist nach einer Gegenfrage nicht gewählt.
- **Rundenzählung im Commit/PR-Body:** Runde 1 ist voll, Runde 2 die ERSTE schmale. „Nach der zweiten schmalen Runde ohne weitere Runde gepusht" nach Runde 2 ist falsch (PR #785, 12.12.2026): schmale Runden im Body zählen, `grep -n -i schmal` über `git log --format=%B <basis>..<ziel>`.
- „Seit <Entscheidungsdatum> ist X" in einem Fix-PR datiert den Zustand auf die Entscheidung, nicht auf den Merge: gegen `git show origin/main:<datei>` halten.

**Prüfmaterial für KZW**
- „Handarbeit", „Handurteil", „manuell" heißen für die Leserin „ein Mensch hat es gelesen". Bei Agenten-Urteilen `grep -n -i "hand\|manuell"` über README, Docstrings, Spalten (Umbruch „von\nHand").
- Workflow-Agenten flicken Eingaben in place, bevor das Skript läuft, das „jede Korrektur meldet" (#603): Job-Verzeichnis nach `fix*.py`/`korr*.py` listen.
- Eine vorgefilterte Spalte sagt nichts über das Weggefilterte: am rohen `@ana` im TEI messen, nicht an einer TSV desselben Vorlaufs.
- **Eine Liste, die „vollständig" zu KZW soll, aber nur ab einer Heuristik-Threshold ausgibt**, an der verworfenen Menge prüfen: feste Formeln greppen (`alpha et o`, `et cetera`), dazu die Form des Zielworts selbst. Gegenrichtung: eine Handliste „eindeutig lateinischer" Formen, die vor dem Score entscheidet, je Form an allen Kontexten lesen (`leo` unter `lewe` ist mhd.).
- CSVs für KZW unter `ingest/foreign-lang/` haben `utf-8-sig` und `;`: eine neue Liste dort mit den Geschwistern vergleichen.
- **Sammlung aus Quellen, die der Agent nicht gelesen hat (#702, 27.11.2026):** drei Proben tragen. (1) „folgt KZWs Abschnitt N" gegen die Werte der Spalte halten, nicht gegen die Paraphrase im README. (2) „weder die Diss. noch …" ist eine Aussage über das Ungelesene: nur „KZWs Kommentar nennt keine" ist belegbar. (3) „die Suche trifft nur X" selbst über alle `<w>` je Datei als Tokenstrom nachfahren (Regex über den Join, nicht Zeile für Zeile): dort fand sich AC2 neben NEIM. Modalwörter der Quelle („mögliche", „als Möglichkeit") gegen die Zusammenfassung halten. (4) Runde 2: nimmt ein Fix eine Zeile anderer Herkunft auf (Agentenfund statt KZW), die Methodensätze greppen, die über „die neuen Zeilen" sprechen („folgt bei den neuen Zeilen KZWs Beschreibung"): die neue Zeile fällt in deren Menge und macht sie falsch.

**Fehlerjournal**
- `claude-code-setup/hooks/lehren-zaehlen.py` liest dieses Journal seit dem 19.11.2026 (Format `### Fehler N (rot), …`, chsteiner/claude-code-setup#151; `--ohne-ausgang fehlerjournal.md`), ordnet aber 50 von 106 keiner Gruppe zu (Stand 19.11.2026, Liste im Output unter „Nicht zugeordnet“, drei Gründe: 34 „kein Lehren-Absatz“ (1–6, 8–35), 8 mit `CLAUDE.md`, die er kennt, aber als mehrdeutig führt (Abhilfe ist eine Gruppe im Rückverweis, kein Eintrag in `DATEI_ZU_LEHRE`), 8 „keine bekannte Fundstelle“, etwa `docs/DATA-MODEL.md`, ein Skill oder „Eintrag N“). Für diese Ketten weiter von Hand per `grep -n -o "Die letzte Zeile zu dieser Lehre ist Eintrag [0-9]*"`, rückwärts, Umbruch beachten. Nummernsprünge (je Task reserviert) sind kein Befund.
- Ein Kettenpointer, der sich „ungeprüft" nennt, ist eine Behauptung. Ab der dritten Zeile zu einer Lesson ist der Mechanismus fällig, „künftig X" ist keine Aussetzung. Eine Aussetzung steht als Satz in der Regel (`grep -i ausgesetzt rules/<regel>.md rules/belege/<regel>.md`), eine fehlende ist nicht automatisch eine Lücke (für `mengen.md` entschied `claude-code-setup` #66 dagegen, vorher #53, #64, #66 lesen).
