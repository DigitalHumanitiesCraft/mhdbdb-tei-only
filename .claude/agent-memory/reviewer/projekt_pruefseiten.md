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
- Formatprobe (23.12.2026, Fassung 1.1.0): nach dem Import WEITERARBEITEN und dann exportieren, nicht nur den Import-Rundlauf prüfen. `verdrahte()` hielt `z` in der Closure, `importieren()` tauschte `zustand.faelle` aus: jede Eingabe danach war weg, die Anzeige sagte "gespeichert", die Specs blieben grün. Schon erzeugte Seiten tragen die Fassung ihres Baus, dort also nachsehen (`git grep "var z = fall(f.id);"`).
- Sind mehrere erzeugte Seiten von Hand gleich geändert: Skript ab `var DATEN = window.__PRUEFDATEN__` je Seite hashen (am 23.12.2026 bei allen sieben Seiten der Fassung 1.0.0 gleich), dann reicht das Lesen einer Seite. Ob gespeicherte Stände fremde Fälle tragen können, sagt die Historie: Kennung und Menge der `id="fall-…"` je Commit vergleichen. Die übrigen Seiten mit Import (bre, silvan, 364, Klaus, 554) lesen `state` über delegierte Handler und haben den Closure-Fehler nicht.
- Diese Specs laufen ohne Server im Scratch: `git archive` der Seiten plus Spec, `node_modules` daneben kopieren, eigene Playwright-Config, `cli.js test -c`. Radios der golden-200-Seite per `evaluate(e => e.click())`, `check()` läuft dort in den Timeout.
- Alle Generatoren gegen eine neue Vorlage fahren, ohne den Worktree zu berühren: ein Wrapper, der `builtins.open` und `Path.write_text` ins Scratch umleitet und `runpy.run_path` ruft. `build-560-pruefseite.py` bricht seit den Korpuskorrekturen an seiner eigenen Zählung ab, das ist kein Befund an der Vorlage.
- Bricht eine Vorlagenänderung die Specs schon erzeugter Seiten? Sparse-Clone ins Scratch, Generator dort laufen lassen (370, 560-wortreste und 139 brauchen nur `scripts/`, `ingest/`, `authority-files/` und ihre TEI-Datei), eigene Playwright-Config ohne `webServer`, dann ihre Specs fahren. Nicht aus dem Spec-Text schließen: die Helferfunktion `exported()` steht in mehreren Tests einer Datei, und 139 exportiert ohne sie.
- Zahlen aus Rückläufen am angehängten JSON zählen, nicht am Threadsatz (#364: die 7 Einträge ohne Namen sind alle `unreviewed`, also unberührt).

**Archivierte Beispiele (#469):** `build-review-364.py` braucht über 10 min und 1,6 GB: nur im Hintergrund mit Logdatei. Beide Generatoren brechen per assert ab, wenn der Issue-Umfang nicht mehr stimmt. Regeneration bettet HEAD und heutiges Datum ein, Specs können datengebunden sein. Template gegen Archiv: difflib zeilenweise ohne die Zeile mit `id="review-data"`.

**build-526-pruefseite.py und build-370-pruefseite.py**
- 526-Probe ohne Worktree-Berührung: Quelltext lesen, `ROOT`/`sys.path` auf den Worktree, `ZIEL` ins Scratch ersetzen, `exec` unter `__name__ == '__main__'`. Der `print` am Ende wirft `ValueError` an `ZIEL.relative_to(ROOT)`, die Datei ist da schon geschrieben: diese Exception heißt „durchgelaufen", nicht „Gate".
- `pruefe_kandidaten()` prüft nur `orth`, nicht die Wortart. `fundstelle()` schrieb „Wort N" mit dem Suffix der xml:id (zählt `<w>` und `<pc>`), dieselbe Zeile steht in `build-370-pruefseite.py`. Dort verlangt `fundstelle()` außerdem `WZB_x_n_n$`, Split-Token-IDs (`WZB_165vb_33_1b`) lassen sie abbrechen.

**build-560-wortreste-pruefseite.py (#560)**
- `__PRUEFDATEN__` im HTML trägt keine `optionen`. Dafür den Generator exec'en (ROOT, sys.path ersetzen) und `g['render']` durch eine Funktion ersetzen, die `spec` abgreift und SystemExit wirft: schreibt nichts.
- `partner_token()` speist Option, Markierung, Hinweis und CSV `partner_*`, `token_davor/danach` bleiben bewusst prev/nxt: wer eines ändert, prüft die anderen. Die Spec hält je Karte Option gegen Hinweiszeile, die CSV ist ungedeckt.
- `partner_token()` läuft auch durch eine Kopfzeile (laufender Titel), die `suche_nachbar` überspringt: ein C-Fall an einem Spaltenwechsel wäre falsch.
- Regeneration ohne Worktree-Berührung: `ZIELORDNER = ...` per replace ins Scratch, Rest wie 526-Rezept. CSV kommt bitidentisch, HTML weicht nur in der Commit-Zeile ab.

**Anführungszeichen und Scope (#440):** Prüfseiten unter `ingest/` sind ausgelieferte Seiten, den Geltungsbereich vorher klären. Datierte Abfolge: `docs/playbooks/kickoffs/2026-09-21-kickoff-spur-b-pruefseite.md:92` schrieb U+201C vor und ist am selben Tag durchgestrichen worden („die Anfuehrungszeichen-Vorgabe ist ueberholt"). Es gelten gerade Zeichen.
