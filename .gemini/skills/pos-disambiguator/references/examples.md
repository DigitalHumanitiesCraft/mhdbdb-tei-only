# Worked Examples (PoS-Disambiguierung)

Alle Beispiele nutzen das verbindliche TSV-Ausgabeformat (`xml_id`, `new_pos`, `reason_attr`, `confidence`, `flag`, `rationale`) und das 19er-Tagset aus `docs/POS-TAGSET.md`.

---

## 1. *daz* (4-Weg-Unterscheidung: DET vs. deiktisches DET vs. SCNJ vs. PRO)

| Kontext | Analyse | Ausgabezeile (TSV) |
|---|---|---|
| *daz kint ist guot* | *daz* vor Nomen *kint* (attribuierend) | `ABC_10001_0	DET		high		Artikel vor Nomen kint` |
| *unum est necessarium, daz ist als vil gesprochen* | Verweist deiktisch auf Vorhergehendes im Hauptsatz | `ABC_10002_0	DET		high		deiktisches daz im Hauptsatz` |
| *ich weiz daz er kumt* | Leitet Nebensatz mit Verbendstellung ein | `ABC_10003_0	SCNJ		high		subordinierende Konjunktion nach weiz` |
| *er nam daz und gie hin* | Steht allein als Objekt ohne Nomen (substituierend) | `ABC_10004_0	PRO		high		alleinstehendes Pronomen, Objekt zu nam` |

---

## 2. *als* und *wie* (ADV komparativ vs. SCNJ vs. IPA)

| Kontext | Analyse | Ausgabezeile (TSV) |
|---|---|---|
| *er ist grœzer als sîn bruoder* | Vergleichspartikel nach Komparativ (nicht `KOKOM`, nicht `CNJ`) | `ABC_20001_0	ADV		high		Vergleichspartikel nach grœzer` |
| *als er daz sach, dô gie er hin* | Temporaler Nebensatzeinleiter | `ABC_20002_0	SCNJ		high		temporale Subordination` |
| *wie tuost du daz?* | Direkte Frage | `ABC_20003_0	IPA		high		direktes Fragewort wie` |
| *ich weiz wie er daz tet* | Indirekter Fragesatz / Subordination | `ABC_20004_0	SCNJ		high		indirekter Nebensatz nach weiz` |

---

## 3. *haben / sîn / werden* (VRB vs. VEX)

| Kontext | Analyse | Ausgabezeile (TSV) |
|---|---|---|
| *ich hân ein schœnez hûs* | Kein Partizip II, lexikalische Bedeutung Besitz | `ABC_30001_0	VRB		high		Vollverb Besitz ohne Partizip II` |
| *wâ ist dîn krône der diemüetekeit* | Kopula/Existenzverb ohne Partizip II (Alans FLG-Befund) | `ABC_30002_0	VRB		high		Vollverb/Kopula ohne Partizip II` |
| *ich hân den man gesehen* | Mit Partizip II *gesehen* (Perfekt) | `ABC_30003_0	VEX		high		Hilfsverb mit Partizip II gesehen` |

---

## 4. Negation und *âne* (Alans ADP/FLG-Befunde)

| Kontext | Analyse | Ausgabezeile (TSV) |
|---|---|---|
| *ne vil ensanc er niht* | Verstärkte MHD-Negation; *niht* immer `NEG`, nie `PRO` | `ABC_40001_0	NEG		high		Satznegationspartikel niht` |
| *ich bin âne houbtsünde* | *âne* unter Negationslemma zählt nach §1 zu `NEG` | `ABC_40002_0	NEG		high		Negation âne (ohne)` |
| *ich engetar* | Proklitisches *en-* am Vollverb bleibt `VRB` | `ABC_40003_0	VRB		high		Vollverb mit proklitischem en-` |

---

## 5. Konjunktionen und direkte Fragewörter (Alans FLG-Befunde)

| Kontext | Analyse | Ausgabezeile (TSV) |
|---|---|---|
| *dâ muoz si für nieman bitten noch vrâgen* | Koordinierende Konjunktion -> `CCNJ`, nicht `CNJ` | `ABC_50001_0	CCNJ		high		koordinierende Konjunktion noch` |
| *was hilfet, daz man ein îtel vaz vil bindet?* | Direktes Fragewort -> `IPA`, nicht `PRO` | `ABC_50002_0	IPA		high		direktes Fragewort was` |

---

## 6. Doppeltags (`docs/POS-TAGSET.md §2` und `#387`)

| Kontext | Analyse | Ausgabezeile (TSV) |
|---|---|---|
| *wiltu mir helfen?* | Echte Enklise Modalverb + Pronomen (`a+b`-Notation) | `ABC_60001_0	VEM PRO	wilt+du	high		Enklise Modalverb wilt + Pronomen du` |
| *er gie zer tür* | Präposition + Determinativ (`a+b`-Notation) | `ABC_60002_0	PRP DET	ze+der	high		Verschmelzung Präposition ze + Artikel der` |
| *ein swînendez frô* | Eindeutige Substantivierung unter Adjektiv-Lemma (`#387`) | `FR2_419020_7	NOM		high		eindeutig substantiviertes Adjektiv` |
| *gein trûrec frô* | Adjektiv und Substantivierung im Kontext unentscheidbar (`#387`, Prosa) | `FR1_5092110_2	ADJ NOM	adjektivische und substantivische Lesung unentscheidbar	low		Lesung offen zwischen ADJ und NOM` |

---

## 7. Sonderfälle: `lemma_suspect` und `abstain`

| Kontext | Analyse | Ausgabezeile (TSV) |
|---|---|---|
| *er stuont of dem berge* (im Corpus fälschlich unter `ob` / `CNJ`) | Wort ist hier Präposition *ûf*, Lemma im Bestand vermutlich falsch | `ABC_70001_0	PRP		high	lemma_suspect	Präposition ûf, Lemma ob vermutlich falsch` |
| *...unde war...* (verderbtes Fragment) | Kontext lässt keine sichere Entscheidung zu | `ABC_70002_0			low	abstain	Fragment ohne Satzkontext, nicht entscheidbar` |
