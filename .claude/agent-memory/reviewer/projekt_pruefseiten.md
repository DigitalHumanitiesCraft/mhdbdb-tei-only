---
name: projekt-pruefseiten
description: Prüfseiten-Generatoren und archivierte Beispiele
metadata:
  type: project
---
**review_page.py / build-359-page.py (#359, #443)**
- Das Zitat-Gate `zitate_pruefen` liest nur `begruendung`. `kurz`, `nebenbefund`, `stichprobe`, `vorschlag.*` tragen auch Backtick-Zitate und laufen ungeprüft.
- `kurz`, `vorschlag.text`, `unsicherheit`, `beleg_hinweis` gehen über `e()`, nicht `markup()`: Backticks roh im HTML. Welche Felder ausgezeichnet werden, entscheiden die `markup()`-Aufrufe im Generator, `HTML_FELDER` ist nur die Deklaration, die das Gate liest. Wechselt ein Feld auf `markup()`: in `render()` nach seiner Textkopie in DATEN suchen (JSON-Export, Bericht).
- `collect-359-evidence.py` ohne `--write` nachfahren: Quelltext je Rev per `git show` ins Scratch, importlib, `REPO/AUTH_INDEX/OUT_DIR/CROSSCHECK` umsetzen, `lade_faelle()` und `scan()` beider Fassungen auf demselben Korpus vergleichen. Das trennt Diff-Wirkung von Eingangsdrift.
- Einziger `kontextart`-Leser ist `fundstelle()`, sie bricht bei unbekannter `kontextart` ab, aber nur für gezeigte Belege und nicht unter `--pruefen` (kehrt vor `bau_fall` zurück). WZB-Belege stehen nicht auf der Seite (ANZEIGE_CAP). Die 359-Seite hat kein CI-Gate.
- Proben: `render` per `inspect.getsource` + replace + `exec` mutieren, Seite bitidentisch regenerieren (ZIEL nach Temp). BELEGE aus dem HTML: `re.search(r'const BELEGE = (\[.*?\]);\n', html, re.S)` plus json gegen `faelle.csv` (`;`).

**Archivierte Beispiele (#469):** `build-review-364.py` braucht über 10 min und 1,6 GB: nur im Hintergrund mit Logdatei. Beide Generatoren brechen per assert ab, wenn der Issue-Umfang nicht mehr stimmt. Regeneration bettet HEAD und heutiges Datum ein, Specs können datengebunden sein. Template gegen Archiv: difflib zeilenweise ohne die Zeile mit `id="review-data"`.

**build-526-pruefseite.py und build-370-pruefseite.py**
- 526-Probe ohne Worktree-Berührung: Quelltext lesen, `ROOT`/`sys.path` auf den Worktree, `ZIEL` ins Scratch ersetzen, `exec` unter `__name__ == '__main__'`. Der `print` am Ende wirft `ValueError` an `ZIEL.relative_to(ROOT)`, die Datei ist da schon geschrieben: diese Exception heißt „durchgelaufen", nicht „Gate".
- `pruefe_kandidaten()` prüft nur `orth`, nicht die Wortart. `fundstelle()` schrieb „Wort N" mit dem Suffix der xml:id (zählt `<w>` und `<pc>`), dieselbe Zeile steht in `build-370-pruefseite.py`. Dort verlangt `fundstelle()` außerdem `WZB_x_n_n$`, Split-Token-IDs (`WZB_165vb_33_1b`) lassen sie abbrechen.

**build-560-wortreste-pruefseite.py (#560, Runde 1 am 12.12.2026)**
- `__PRUEFDATEN__` im HTML trägt nur `kopfText/frage/vorschlagText/belegHtml`, keine `optionen`. Für Optionen und Hinweise den Generator exec'en (ROOT, sys.path ersetzen) und `g['render']` durch eine Funktion ersetzen, die `spec` abgreift und SystemExit wirft: schreibt nichts. Seite ist bis auf die Commit-Zeile im Datenstand reproduzierbar.
- Partner einer Option (`partner_option`) und ‹›-Markierung (`markiert` = prev/nxt) werden getrennt berechnet: ein Fix an der einen zieht die andere nicht mit. In Runde 1 markierten 5 C-Karten ein Satzzeichen als Nachbarteil, während die Option das Wort dahinter nannte. Seit 2abc553e6 (Runde 2) speist `partner_token()` Option, Markierung, Hinweis und CSV `partner_*`, `token_davor/danach` bleiben bewusst prev/nxt.
- `partner_token()` läuft durch alle gezeigten Zeilen, auch eine Kopfzeile (laufender Titel), die `suche_nachbar` überspringt. Am Stand 2abc553e6 liegt kein C-Fall an einem Spaltenwechsel: latent. Seit c67d44a0f (Runde 3) prüft die Spec je Karte, dass Option und Hinweiszeile („Wort davor: x,“) dasselbe Wort nennen (18 Paare, statisch aus den Radio-`value`s im HTML gezählt); CSV bleibt ungedeckt.
- Regeneration ohne Worktree-Berührung: `ZIELORDNER = ...` per replace ins Scratch, Rest wie 526-Rezept. CSV kommt bitidentisch, HTML weicht nur in der Commit-Zeile ab. Alternative (Runde 3): Sparse-Clone mit `scripts/review/ tei/WZB.tei.xml authority-files/lexicon.xml ingest/wzb/560-wortreste/`, Patterns ohne führenden Slash (querschnitt_git, trotzdem wieder falsch gemacht), Skript direkt laufen lassen, `git diff --word-diff` zeigt nur den Commit-Hash.
- Spec-Test 2 prüft nur Optionen mit Klammer (Gruppe C). Mutation „Satzzeichen-Prüfung in `suche_nachbar` raus“ wird trotzdem rot, aber nur über `some('nächsten Wort')`, weil die 5 Karten dann nach B wandern: zufällig, nicht über die behauptete Eigenschaft.

**Anführungszeichen und Scope (#440):** Prüfseiten unter `ingest/` sind ausgelieferte Seiten, den Geltungsbereich vorher klären. Datierte Abfolge: `docs/playbooks/kickoffs/2026-09-21-kickoff-spur-b-pruefseite.md:92` schrieb U+201C vor und ist am selben Tag durchgestrichen worden („die Anfuehrungszeichen-Vorgabe ist ueberholt"). Es gelten gerade Zeichen.
