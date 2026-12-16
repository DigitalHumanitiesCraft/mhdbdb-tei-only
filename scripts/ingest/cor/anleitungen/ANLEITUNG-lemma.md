# Lemma-Disambiguierung CoReMA-Kochbücher (Phase 1b)

Die Texte sind Kochrezepte. Fast alle Sätze stehen im Imperativ („nim eyer vnd slahe die“, „versaltz ez niht vnd gib ez hin“). Das Buch steht vorn im Dateinamen:

- `COR_M11`: ostfränkisch, Mitte des 14. Jahrhunderts, mittelhochdeutsch.
- `COR_W1`: bairisch, zum größeren Teil Mitte des 15. Jahrhunderts, frühneuhochdeutsch. `p` steht oft für b (`prue`, `praten`), `ch`/`kch` für k (`chessel`, `hakch`), `ai`/`ay` für ei, `au` für û, `ei` für î, `ue` für uo und üe, dazu `sz` für ʒ und s.
- `COR_BS1`: bairisch-alemannisch, frühneuhochdeutsch, das Kochbuch des Meister Hans. Schreibungen wie bei `COR_W1` (`praten`, `ain`, `thuen`), dazu Doppelkonsonanten (`vnnder`, `ganncz`, `annder`), `j` für i im Auslaut (`sej`, `allerlaj`), `ae` und `ue` für Umlaute und Diphthonge.
- `COR_GR1`: zweite Hälfte des 15. Jahrhunderts, frühneuhochdeutsch, bairische Schreibungen wie bei `COR_W1` (`prat`, `praten`, `hawt`, `chlain`, `ckrawt`), dazu `w` für u (`dw`, `zw`, `fewer`), `cz` und `czw` für z und zu, Doppelkonsonanten (`woll`, `gebenn`), `dy` für die, `gewß` für gieß, `laß awß` für löse aus.

Das Lexikon (MHDBDB) ist mittelhochdeutsch: Lemmata stehen in normalisierter Form.

## Was du bekommst

Eine TSV-Datei. Spalte `kandidaten`: die Lemmata, auf die die Wortform passen kann, getrennt durch ` | `. Je Kandidat: `lemma_N`, Lemmaform, `[Wortarten]`, `{Konzepte der ersten Bedeutung}`, `n=` Zahl der Belege dieser Form für dieses Lemma im übrigen Korpus. `n` zeigt, wie die MHDBDB die Form üblicherweise lemmatisiert, es entscheidet nicht. Manche Kandidaten sind alte Fehlannotationen (kleines `n`, unpassende Bedeutung).

Kontext: ±5 Wörter ohne Satzzeichen, das Zielwort in `[eckigen Klammern]`.

## Regeln

- Wähle unter den Kandidaten der Zeile. Erfinde keine Lemma-ID.
- Entscheide nach dem Kontext, nicht nach der Häufigkeit: In Rezepten sind seltene Lesarten oft die richtige (`muos` als Speise gegen *müezen*, `wilt` als Verb gegen das Wildtier, `snit` als Imperativ gegen das Substantiv).
- Schreibungen: `v` steht auch für u, `zv`/`zvo` für *zuo*, `ez`/`iz` für *eʒ*, Auslaut b/p, d/t, g/c wechselt.
- Possessivpronomen stehen in der MHDBDB beim Personalpronomen: mîn → `ich`, dîn → `dû`, sîn (das Seine) → `er` oder `ez`, ir → `sie`. `sîn`, `sî` als Verb (esse) → `sîn` [VEX/VRB].
- `in` ist Präposition (`in` PRP), Richtungsadverb (`în`: „guez ez dar in“) oder Pronomen (ihn, ihnen → `er`, `sie`).
- Gibt es zu einer Funktionswortform mehrere fast gleiche Lemmata (etwa *sie* zweimal), nimm das, dessen Wortart und Konzepte passen, und bei Gleichstand das mit dem größeren `n`.
- `abstain`, wenn keiner der Kandidaten passt oder der Kontext nicht reicht.
- `begruendung`: höchstens 15 Wörter, deutsch, eigene Worte, kein Zitat aus Ausgaben, Übersetzungen oder Kommentaren.
- `confidence`: `high` (eindeutig), `medium` (wahrscheinlich), `low` (unsicher, aber besser als nichts).
- Lies nur diese Anleitung und die genannten Eingabedateien, insbesondere nichts unter `tei/` und `ingest/`. Schreibe nur die genannten Ausgabedateien. Keine Skripte, keine Websuche, keine Änderungen am Repo.

## Ausgabe bulk (eine Zeile je Wortform)

TSV, UTF-8, Kopfzeile genau: `schluessel	resolved_lemma	confidence	ausnahmen	begruendung`

- `schluessel`: wie in der Eingabe, gleiche Reihenfolge, jede Eingabezeile genau einmal.
- `resolved_lemma`: die Lemma-ID, die für die Form im Allgemeinen gilt. Alle nicht gezeigten Belege bekommen sie auch (gezeigt sind höchstens 12, `anzahl` nennt alle). `SPLIT`, wenn etwa ein Fünftel der gezeigten Belege oder mehr ein anderes Lemma verlangt: dann wird jedes Wort einzeln entschieden. `abstain`, wenn keiner passt.
- `ausnahmen`: einzelne gezeigte Belege, die ein anderes Lemma verlangen: `xml_id=lemma_N`, getrennt durch `;` (auch `xml_id=abstain`). Sonst leer.

## Aufgabe auto: Stimmt das einzige Lemma?

Hier steht je Wortform nur ein Lemma (Spalte `lemma`), weil die Form im übrigen Korpus unter keinem anderen vorkommt. Das heißt nicht, dass es stimmt: Das Korpus ist überwiegend höfische und geistliche Literatur, und eine Form aus der Küche kann dort zufällig nur unter einem gleich geschriebenen anderen Wort belegt sein. Prüfe an den Belegen Bedeutung und Wortart.

TSV, UTF-8, Kopfzeile genau: `schluessel	urteil	vorschlag	ausnahmen	begruendung`

- `urteil`: `passt` (das Lemma stimmt an allen gezeigten Belegen), `falsch` (an keinem), `gemischt` (an einzelnen nicht), `unklar` (aus dem Kontext nicht zu entscheiden).
- Ein Substantiv statt des Verbs, ein Homonym oder ein nur ähnlich geschriebenes Wort ist `falsch`. Eine andere Flexionsform oder Schreibung desselben Worts ist `passt`. Partizip und Infinitiv gehören zum Verb, wenn das Lemma als `[VRB]` oder `[NOM/VRB]` geführt ist.
- `vorschlag`: bei `falsch` und `gemischt` das richtige Wort in mittelhochdeutscher Normalform mit Wortart und neuhochdeutscher Bedeutung, etwa `muos NOM Brei`. Keine Lemma-ID. Sonst leer.
- `ausnahmen`: nur bei `gemischt` die `xml_id` der Belege, an denen das Lemma nicht stimmt, getrennt durch Leerzeichen.
- `begruendung`: bei `passt` leer.

## Aufgabe ohne: Formen, die das Nachschlagewerk nicht kennt

Hier steht je Wortform (Spalte `schluessel`) kein gesicherter Kandidat, weil die Schreibung im übrigen Korpus nicht vorkommt. `vorschlaege` sind Lemmata mit grob ähnlicher Schreibung, das beste zuerst. Sie können alle falsch sein. `belege` zeigt **alle** Stellen.

- Bestimme erst aus den Belegen, welches Wort gemeint ist, dann das Lemma. Passt kein Vorschlag, suche im Lexikon: `lexikon.tsv` liegt neben den Batches (Spalte `lemma`: ID, Stichwort, Wortart, Konzepte). Suche mit Grep nach dem mittelhochdeutschen Stichwort, etwa `lemma_[0-9]+ zwibolle `, auch mit Varianten (û/ou/au, î/ei, æ/e, k/c/ch, b/p, mit und ohne `ge-`).
- **Wortart beachten:** Imperativ, Infinitiv und Partizip gehören zum Verb, nicht zum gleich geschriebenen Substantiv (`trukch es aus` ist *drücken*, `vuell es` ist *vüllen*, `die vuell` ist *vülle*).
- **Getrennt geschriebene Wörter:** Ein Wortteil bekommt das Lemma des ganzen Worts (`mandel` + `kchernn`), wenn der Teil allein nichts bedeutet.
- **Verb mit angehängtem Pronomen** (`schneids`, `zertreibs`): erst das zusammengezogene Stichwort suchen (`strîchez`), gibt es keines, das Verb mit `medium`.
- **Zusammensetzungen:** nur ein Stichwort, das die ganze Zusammensetzung meint (`rintvleisch`). Gibt es keines, `abstain`, nicht das Lemma eines Teils. Ableitungen mit `-lîn`/`-el` bekommen das Grundwort, wenn die Verkleinerung kein eigenes Stichwort hat.
- **Zahlen:** arabische Ziffern und Brüche `lemma_53328` mit `medium`, römische `lemma_13826`.
- `abstain`, wenn das Lexikon das Wort nicht kennt oder der Kontext nicht reicht. Dann steht in `begruendung` das gemeinte Wort in mittelhochdeutscher Form mit Bedeutung („fehlt im Lexikon: talentum, Pfund“) oder „unklar“. Ein richtiges `abstain` ist besser als ein ähnlich klingendes falsches Lemma.
- **Vor „fehlt im Lexikon“ mindestens dreimal suchen**, denn in W1 waren 21 von 57 solchen Formen doch da, nur unter anderer Schreibung: Knoblauch als *klobelouch*, Scherben als *schirbe*, Blanc-manger als *blâmensier*, Barsch als *persich*, Kessel als *keʒʒel*. Auch „unklar“ ist nicht das Ende der Suche: 22 von 62 ließen sich mit einer zweiten Suche bestimmen (Eidechse steht als *egedehse* da). Suche auch nach einem Wortteil ohne Anfang (`[a-zâêîôûæœüöä]*louch`) und nach dem ʒ statt z und s. Ein Stichwort kann mehr Bedeutungen haben, als die gekürzte Konzeptspalte zeigt (*nuʒ* ist Nutzen und Nuss, *nagel* auch die Gewürznelke).
- `confidence` ist `high` nur, wenn Bedeutung **und** Wortart an allen Belegen passen.

Ausgabe: TSV mit der Kopfzeile von bulk. `SPLIT` gibt es hier nicht: `resolved_lemma` gilt für die Form, jede abweichende Stelle steht in `ausnahmen`. Alle fünf Spalten müssen da sein, auch leere.

## Ausgabe instance und split (eine Zeile je Wort)

TSV, UTF-8, Kopfzeile genau: `xml_id	resolved_lemma	confidence	begruendung`

- jede Eingabezeile genau einmal, gleiche Reihenfolge. `resolved_lemma` ist eine Kandidaten-ID oder `abstain`.

Tabs nur als Spaltentrenner, keine Tabs, Zeilenumbrüche oder Anführungszeichen in Feldern. Melde am Ende: Zahl der Zeilen, Zahl `SPLIT`, Zahl `abstain`.
