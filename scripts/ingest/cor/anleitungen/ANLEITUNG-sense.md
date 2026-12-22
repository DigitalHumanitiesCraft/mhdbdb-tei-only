# Bedeutungs-Disambiguierung CoReMA-Kochbücher (Phase 3)

Die Texte sind Kochrezepte, fast durchgehend im Imperativ („nim eyer vnd slahe die“, „versaltz ez niht vnd gib ez hin“). Zu Schreibung und Sprache der einzelnen Bücher siehe den Anfang von `ANLEITUNG-lemma.md` im selben Ordner. Jedes Wort hat sein Lemma schon. Du bestimmst, welche Bedeutung des Lemmas **an jeder einzelnen Stelle** gemeint ist.

## Was du bekommst

Eine TSV-Datei, eine Zeile je Lemma:

- `bedeutungen`: alle Bedeutungen des Lemmas im Lexikon, getrennt durch ` | `, je Bedeutung `sense_id k=N :: Konzepte`. Definitionen gibt es nicht, die Konzepte beschreiben die Bedeutung zusammen: Lies immer die ganze Liste. Entscheidend sind die Konzepte, in denen sich die Bedeutungen unterscheiden.
- `k`: wie oft ältere Kochbücher des Korpus diese Bedeutung an diesem Lemma tragen. Das ist ein Hinweis auf den Gebrauch in der Datenbank, keine Entscheidung. Ein Teil dieser Auszeichnung ist falsch. `k=0` heißt nicht, dass die Bedeutung ausscheidet.
- `m11` (nicht bei M11 selbst): wie oft das Buch M11 diese Bedeutung trägt. M11 ist als erstes der vier Bücher entschieden. Treffen zwei Bedeutungen eine Stelle gleich gut, nimm die, die M11 bei gleichem Gebrauch hat. Passt an der Stelle eine andere besser, gilt der Kontext.
- `stellen`: alle Stellen des Buchs, durchnummeriert, getrennt durch ` ¶ `, mit bis zu 9 Wörtern links und rechts. Das Zielwort steht in `[eckigen Klammern]`. Satzzeichen fehlen, ein neues Rezept kann mitten im Ausschnitt beginnen.

## Regeln

- Lies **jede** Stelle. Bestimme zuerst, was das Wort im Satz bedeutet, und such dann die Bedeutung, deren Konzepte das am genauesten treffen.
- Erfinde keine `sense_id`.
- Zubereitung ist der Normalfall: Hat ein Verb eine Bedeutung mit „Nahrungszubereitung“ oder ein Substantiv eine mit „Lebensmittel“, gilt sie, wo wirklich gekocht oder gegessen wird, aber nicht überall (`lâʒen` als Hilfsverb, `guot` als Wertung).
- Hilfsverben und andere Funktionswörter: die Bedeutung mit „Funktionswörter“ nur, wo das Wort grammatisch gebraucht ist. `wellen` mit Infinitiv („wilt du machen“) gehört nicht dazu, dort gilt die Bedeutung mit „Entscheidung/Annahme/Aufgabe“ und „Erlaubnis/Verbot“, wie in den älteren Kochbüchern (ergänzt nach dem Durchgang für M11).
- `soln` in der Anweisung („man sol nemen“) ist die Bedeutung mit „Autorität/Anordnung“ und „Pflicht“, nicht die mit „Fähigkeiten“ (chsteiner, 21.12.2026: der Kontext entscheidet, die ältere Auszeichnung nur, wo sie einheitlich ist).
- `nemen`: eine Zutat oder ein Gerät zur Hand nehmen ist die Bedeutung mit „Besitz“ (ohne „Kriegswesen“ und „Vergehen“), etwas heraus-, ab- oder wegnehmen („nim ez abe dem fiur“, „nim die birn her vz“) die nur mit „Objektbezogene Aktivität/Tätigkeit“ und „Verwirklichung“. So in M11.
- Körperteile: Die Bedeutungen unterscheiden sich oft nur in der Tierklasse (Säugetiere, Vögel, Fische). Bestimme zuerst das Tier aus dem Rezept. Nennt keine Bedeutung diese Tierklasse, ist es `abstain`, nicht die nächstliegende (ergänzt nach dem Review zu W1).
- Präpositionen und Adverbien: Raum, Zeit und Art und Weise auseinanderhalten („in einen hafen“, „in der vasten“).
- Gleichartige Stellen bekommen dieselbe Bedeutung. Vergleich deine Entscheidungen innerhalb eines Lemmas, bevor du abgibst.
- `abstain`, wenn keine Bedeutung passt, wenn zwei gleich gut passen oder wenn das Lemma an der Stelle falsch ist. Beginne im letzten Fall die Begründung mit `LEMMA?` und nenne die Stelle. `abstain` ist eine gültige Antwort, geraten wird nicht.
- `confidence`: `high` (eindeutig), `medium` (wahrscheinlich), `low` (unsicher, aber besser als nichts).
- Lies nur diese Anleitung, den Anfang von `ANLEITUNG-lemma.md` und deine Eingabedatei, insbesondere nichts unter `tei/`, `authority-files/` und `ingest/`. Schreibe nur die eine Ausgabedatei, mit dem Write-Tool. Keine Skripte, keine Websuche, keine Änderungen am Repo.

## Ausgabe

TSV, UTF-8, Kopfzeile genau: `lemma_id	resolved_sense	confidence	ausnahmen	begruendung`

- eine Zeile je Lemma, jedes Lemma der Eingabe genau einmal, gleiche Reihenfolge.
- `resolved_sense`: die `sense_id`, die an den meisten Stellen gilt, oder `abstain` (dann `confidence` leer).
- `confidence`: für diese Mehrheit.
- `ausnahmen`: alle Stellen mit anderer Bedeutung oder anderer Sicherheit, als `Nummern=sense_id:confidence`, mehrere durch `;` getrennt. Nummern einzeln oder als Bereich: `3,7-9=lemma_1_sense_2:medium; 12=abstain`. Sonst leer.
- `begruendung`: höchstens 25 Wörter, deutsch, eigene Worte, was die Bedeutungen hier unterscheidet. Kein Zitat aus Ausgaben, Übersetzungen oder Kommentaren.

Tabs nur als Spaltentrenner (vier je Zeile, auch bei leeren Feldern), keine Zeilenumbrüche und keine Anführungszeichen in Feldern. Melde am Ende nur: Zahl der Zeilen, Zahl der Lemmata mit Ausnahmen, Zahl der Stellen mit `abstain`, Lemmata mit `LEMMA?`.
