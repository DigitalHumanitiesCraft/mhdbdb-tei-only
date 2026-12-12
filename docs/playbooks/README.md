# Playbooks: Verfahren für autonome Sessions

Wiederverwendbare Session-Verfahren, dauerhaft und nicht ticket-gebunden. Sie gehören **nicht** zu den 15 promptotyping-Dokumenten (siehe `docs/INDEX.md`) und sind deshalb auch von deren Sprachregel ausgenommen: hier steht Deutsch, weil es Arbeitsnotizen sind.

**Der Satz, der über allem steht: keine dieser Dateien autorisiert irgendetwas.** Eine Session läuft erst nach einem Kickoff-Prompt von chsteiner. Wer ein Playbook liest und daraufhin anfängt zu arbeiten, hat es falsch gelesen.

## Was hier liegt, in Lesereihenfolge

| Datei | Inhalt |
|---|---|
| [`BETRIEBSVERTRAG.md`](BETRIEBSVERTRAG.md) | Die 17 Regeln, die für **alle** autonomen Sessions gleich gelten: was ohne Freigabe tabu bleibt, wie gestaged und kommuniziert wird, was vor jedem Push passiert, was in ein Ticket wandert. Wird beim Kickoff wörtlich in den Prompt kopiert. |
| [`KICKOFF-VORLAGE.md`](KICKOFF-VORLAGE.md) | Die 8 Bausteine eines Kickoff-Prompts. Kein Generator: der Prompt wird von Hand zusammengesetzt. |
| [`MASTERPLAN-AUTONOME-ISSUE-SESSION.md`](MASTERPLAN-AUTONOME-ISSUE-SESSION.md) | Issues abarbeiten, in Wellen, je ein Arbeitspaket. Enthält in §2.1 das Verifikations-Handwerk: die 26 Regeln, die in der Praxis Fehler gefangen haben, welche alle Gates passiert hatten. Die werden auch von den beiden anderen Playbooks zitiert. |
| [`MASTERPLAN-AUTONOME-MERGE-SESSION.md`](MASTERPLAN-AUTONOME-MERGE-SESSION.md) | Offene PRs prüfen und mergen, mit Merge-Gates und Pilot-PR. |
| [`MASTERPLAN-AUTONOME-CAREARBEIT-SESSION.md`](MASTERPLAN-AUTONOME-CAREARBEIT-SESSION.md) | Repo-Pflege statt Feature-Arbeit: toter Code, Zähler-Drift, Health-Check. |
| [`DOKU-CHECK.md`](DOKU-CHECK.md) | Der Doku-Health-Check: Fälligkeit, Prüfliste, Befundregeln, Ergebnis als PR. Soll wöchentlich als Claude-Code-Routine laufen, sobald er fällig ist (#641), und läuft auf Zuruf. |
| [`BALL-RUECKGABE.md`](BALL-RUECKGABE.md) | Tickets, auf denen eine Antwort von Katharina, Julia oder Linda liegt („Ball bei uns“ in #44): je Eintrag Plan, neue Frage, Abnahme oder Schließen, als Ergebnisdatei unter `routinen/` im PR. Soll wöchentlich als Claude-Code-Routine laufen. |
| [`ANTWORT-UMSETZUNG.md`](ANTWORT-UMSETZUNG.md) | Aus derselben Liste „Ball bei uns“ nur die Einträge, die eine Antwort von Katharina, Julia oder Linda allein entscheidet: umsetzen, prüfen und den eigenen PR mergen. Datenänderungen mergt sie mit nachzuholender Chrome-Prüfung, Änderungen am Frontend bleiben als offener PR liegen. Soll werktäglich als Claude-Code-Routine laufen (chsteiner, 12.12.2026). |
| [`VORPRUEFUNG.md`](VORPRUEFUNG.md) | Katharinas offene Fragen gegen Threads, Daten und Doku halten: anderswo entschieden, aus den Quellen beantwortbar, enger fassbar oder offen. Soll monatlich als Claude-Code-Routine laufen. |
| [`MASTERPLAN-EINZEL-LEMMA-KURATION.md`](MASTERPLAN-EINZEL-LEMMA-KURATION.md) | Ein einzelnes Lemma kuratieren, in vier Stufen mit genau einer Stopp-Stelle. Aus #269, nach dem Fall „Abba" (PR #268, 20 Dateien für ein Wort). Welche Stufe gilt, entscheidet eine einzige Frage: passt die Annotation ins bestehende Datenmodell? |
| `routinen/` | Die Ergebnisdateien der Routinen aus `BALL-RUECKGABE.md` und `VORPRUEFUNG.md`, `JJJJ-MM-TT-<routine>.md` mit dem Laufdatum. Vorlagen für Christian, keine abgeschickten Aufträge. Sie werden nie umbenannt, weil der nächste Lauf an ihnen erkennt, was schon vorgelegt ist. Ein Kickoff-Entwurf darin wird beim Abschicken wie jeder Kickoff unter `kickoffs/` abgelegt. Der Ordner entsteht mit der ersten Datei. |
| [`kickoffs/`](kickoffs/) | Der **Wortlaut** abgeschickter Kickoff-Prompts, `JJJJ-MM-TT-<name>.md`, seit dem 2026-09-01. Protokolle, keine Vorlagen: jede Datei sagt das in ihrer ersten Zeile, weil der darin kopierte Betriebsvertrag ab dem Tag des Abschickens altert. Sie werden nicht gepflegt und nicht zitiert. **Ausnahme:** eine Datei mit `FORTSETZUNG-`-Präfix ist ein vorbereiteter, noch nicht abgeschickter Auftrag. Sie darf bis zum Abschicken gepflegt werden und wird dabei auf das Datumsschema umbenannt. |

Die drei Masterpläne haben einen bleibenden und einen session-spezifischen Teil. Der session-spezifische wird pro Lauf neu befüllt und danach geleert; die Git-History ist das Archiv. Nach jeder Session: Lehren einarbeiten, Kernwissen ins `JOURNAL.md`.

## Warum der Vertrag eine eigene Datei ist

Bis zum 2026-08-05 stand er in allen drei Masterplänen gleichzeitig. Das Verbot von `git add -A` an vier Stellen, und das Merge-Playbook schrieb ihn ab mit dem Vermerk, er sei „unverändert aus dem Issue-Session-Vertrag", was er nach einer Weile nicht mehr war. Kopien driften: derselbe Mechanismus hatte dazu geführt, dass ein Playbook zur Ergebnisquelle eines Testlaufs das Gegenteil dessen anwies, was ein anderes als gemessenen Fehlschlag dokumentierte.
