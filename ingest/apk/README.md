# Hesler-Apokalypse (APK) zur Ansicht (#262)

Die Apokalypse Heinrichs von Hesler in der Fassung des Mittelhochdeutschen Textarchivs (MHGTA, heute im Textarchiv des MWB unter `HeslApk`), umgesetzt in das TEI der MHDBDB und maschinell annotiert. **Das ist ein Entwurf zur Ansicht, nicht Teil des Korpus.** Nichts davon steht in `tei/` oder in den Normdaten, nichts ist auf der Website zu sehen. Das MWB in Trier (Ute Recker-Hamm) hat der Aufnahme am 27.11.2026 zugestimmt.

## Was hier liegt

| Datei | Inhalt |
|---|---|
| `APK.tei.xml` | der ganze Text, 23.254 Verse in 415 Abschnitten, mit den Seiten der Ausgabe Helm (1907) und den Blatt- und Spaltenangaben der Danziger Handschrift, jedes Wort mit Lemma, Wortart und Bedeutung, soweit sie gesetzt werden konnten |
| `normdaten-vorschlag.md` | Werkeintrag und Heinrich von Hesler als Person, entschieden am 07.12.2026 und noch nicht geschrieben: Person mit GND und Wikidata, Werk mit GND und Handschriftencensus |
| `pruefung/` | Prüfpaket für die maschinellen Zuweisungen (Anleitung in `pruefung/README.md`) |
| `phase1/` bis `phase3/` | die Entscheidungstabellen von Lemma, Wortart und Bedeutung, Grundlage für einen Nachlauf |

Wie die Vorlage abgebildet ist und warum, steht in `scripts/ingest/apk/README.md`. Die Vorlage `apk_free.xml` selbst liegt nicht im Repository.

## Stand

| Angabe | Wörter mit Angabe | Anteil |
|---|---|---|
| Lemma (`@lemmaRef`) | 110.255 | 95,4 % |
| Wortart (`@pos`) | 94.685 | 81,9 % |
| Bedeutung (`@ana`) | 100.598 | 87,0 % |
| Variantentyp (`@corresp`) | 97.817 | 84,6 % |

Bezugsgröße sind die 115.566 Wörter im Text ohne die Rubrik am Anfang. Die Zahlen gibt `python -P -E scripts/ingest/apk/21-abdeckung.py` aus, Stand 02.12.2026, nach dem Nachlauf von Phase 1 bis 3 für die ergänzten übergeschriebenen Vokale.

- **Lemma:** Ohne Lemma sind 5.311 Wörter (Aufschlüsselung in der Ausgabe von `21-abdeckung.py`). Bei 4.767 kennt das Lexikon die Schreibung nicht (oft ostmitteldeutsche Formen, Liste in `phase1/lemma-unmatched.tsv`, die außerdem `APK_3541_3` mit seinem von Hand gesetzten Lemma führt). 334 sind mehrdeutig und kommen nur einmal vor. 210 weitere sind mehrdeutig und ohne Lemma geblieben (im Lauf vom 19.11. waren es 207, bei denen kein Vorschlag des Lexikons passte).
- **Wortart und Bedeutung:** 13.925 Wörter (Wortart) und 9.014 Wörter (Bedeutung) gehören zu Schreibungen, die im Text unterschiedlich gebraucht werden. Sie müssten einzeln entschieden werden. Das ist noch nicht geschehen und läuft erst nach der Prüfung durch KZW und dem Einspielen ihrer Lemma-Korrekturen, weil ein Teil der Bedeutungsgruppen nach den Begründungen der Modellentscheidungen auf falsche Lemmata zurückgeht (chsteiner, 07.12.2026).
- **Variantentyp:** Er wird nur gesetzt, wenn das Variantenverzeichnis für Schreibung und Bedeutung genau einen Typ kennt. Unter mehreren Typen gilt zuerst der mit genau der Schreibung des Wortes (#768). Bei 17 Wörtern bleiben mehrere, bei 2.764 kennt es keinen (`18-corresp.py`). Stand der Normdaten ist `main` vom 01.12.2026, nach #753: dabei sind 1.014 vorher gesetzte Typen entfallen, weil damals mehrere passten (`phase3/corresp-neu-bestimmt.tsv`). Der Lauf vom 02.12.2026 hat 34.387 Typen neu gesetzt, 34.382 davon erst durch die Regel aus #768.

Neue Lemmata oder Bedeutungen sind nicht angelegt worden.

## Offen

- **Normdaten:** Werk und Person stehen im Header als Platzhalter `TBD`. Die Einträge sind entschieden (chsteiner, 07.12.2026, `normdaten-vorschlag.md`) und werden beim Schritt nach `tei/` geschrieben. Die Gattung ist gesetzt (KZW, 01.12.2026: Bibeldichtung, dazu Exegetischer Text).
- **Prüfung der maschinellen Zuweisungen** über `pruefung/`, durch KZW.
- **V. 13295 `crn cewis`:** Lesung offen (Frage an KZW in #262).

Die Zustimmung des MWB Trier liegt seit dem 27.11.2026 vor. Die Fragen zur Abbildung der Vorlage hat KZW am 01.12.2026 entschieden (`scripts/ingest/apk/README.md`, Abschnitt „Fragen an die Fachseite“).
