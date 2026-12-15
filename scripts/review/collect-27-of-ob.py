#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Sammelt die Belege fuer #27: Woerter mit Text "of", Lemma ob (lemma_9329), pos CNJ.

Aufruf (der Ausgabeordner ist Pflicht und darf nicht im Repo liegen, ausser unter
temp/, das gitignoriert ist; die Root ist optional, Standard: dieses Repo):
    python scripts/review/collect-27-of-ob.py <ausgabeordner> [repo-root]

Treffer: jedes <w> in tei/*.tei.xml, dessen Text (getrimmt) genau "of" ist, dessen
@lemmaRef genau "lexicon.xml#lemma_9329" und dessen @pos genau "CNJ" ist.

Zweite Liste: jedes <w> mit Text (getrimmt) genau "of", das kein @lemmaRef hat oder
ein leeres. Gleiche Spalten wie belege.tsv, dazu pos (Wert von @pos, leer wenn keins)
nach wort. Gleiche Stellen- und Kontextlogik, gleiche Reihenfolge.

Schreibt belege.tsv, ohne-lemma.tsv und zaehlung.txt (zwei Bloecke) in den
Ausgabeordner; im Repo wird nichts geaendert. Eingecheckt sind
ingest/pos-disambig/27-of-ob/belege.tsv und ohne-lemma.tsv; wer sie erneuern will,
vergleicht und kopiert bewusst. Die Spalten entscheidung und anmerkung bleiben
leer, das Skript schlaegt keine Lesung vor.

Spalte stelle: Aus der xml:id laesst sich die Stelle nicht herleiten (LINECODE.md,
"xml:id <-> Linecode": nur Nullen entfernt, das Feldlayout ist je Text verschieden).
Deshalb steht dort die Kette der @n der umgebenden Elemente div, lg, l, p, ab, item
(aussen nach innen, "tag n", getrennt durch " > "). Hat ein Treffer keinen <l>
als Vorfahren (Prosa), kommt der letzte vorhergehende <lb n=...> im Dokument als
"lb n" ans Ende. Ist gar nichts davon vorhanden, steht ein Bindestrich.

Kontext: die 8 <w> vor und nach dem Treffer in Dokumentreihenfolge desselben Textes
(<pc> zaehlt nicht).
"""
import sys, os, re, glob, collections
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")

_HIER = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 2:
    sys.exit("FEHLER: Ausgabeordner fehlt. Aufruf: collect-27-of-ob.py <ausgabeordner> [repo-root]")
OUT = sys.argv[1]
REPO = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.dirname(_HIER))
_o, _r = os.path.realpath(OUT), os.path.realpath(REPO)
if (_o == _r or _o.startswith(_r + os.sep)) and not _o.startswith(os.path.join(_r, "temp") + os.sep):
    sys.exit("FEHLER: Ausgabeordner liegt im Repo (erlaubt nur unter temp/): " + OUT)
os.makedirs(OUT, exist_ok=True)

T = "{http://www.tei-c.org/ns/1.0}"
XML = "{http://www.w3.org/XML/1998/namespace}id"
LEMMA = "lexicon.xml#lemma_9329"
POS = "CNJ"
ERWARTET_TREFFER, ERWARTET_DATEIEN = 106, 17
ERWARTET_OL_TREFFER, ERWARTET_OL_DATEIEN = 139, 2
FENSTER = 8
STELLEN_TAGS = {T + t: t for t in ("div", "lg", "l", "p", "ab", "item")}


def text_of(el):
    return "".join(el.itertext()).strip()


def esc(s):
    return re.sub(r"[\t\r\n]+", " ", s or "")


def stelle(w):
    teile = []
    hat_l = False
    for a in reversed(list(w.iterancestors())):
        if a.tag in STELLEN_TAGS and a.get("n") is not None:
            teile.append("%s %s" % (STELLEN_TAGS[a.tag], a.get("n")))
        if a.tag == T + "l":
            hat_l = True
    if not hat_l:
        lbs = w.xpath("preceding::t:lb[@n][1]", namespaces={"t": T[1:-1]})
        if lbs:
            teile.append("lb %s" % lbs[0].get("n"))
    return " > ".join(teile) if teile else "-"


files = sorted(glob.glob(os.path.join(REPO, "tei", "*.tei.xml")))
assert len(files) > 600, len(files)
parser = etree.XMLParser(huge_tree=True)
rows = []
rows_ol = []
je_sigle = collections.Counter()
je_sigle_ol = collections.Counter()
nebeninfo = collections.Counter()
for f in files:
    sigle = os.path.basename(f)[: -len(".tei.xml")]
    try:
        root = etree.parse(f, parser).getroot()
    except etree.XMLSyntaxError as e:
        print("FEHLER: %s parst nicht: %s" % (f, e))
        sys.exit(2)
    seq = list(root.iter(T + "w"))

    def zeile(n, w, wort, xid):
        return {
            "sigle": sigle,
            "xml_id": xid,
            "stelle": stelle(w),
            "kontext_links": " ".join(text_of(x) for x in seq[max(0, n - FENSTER):n]),
            "wort": wort,
            "pos": w.get("pos") or "",
            "kontext_rechts": " ".join(text_of(x) for x in seq[n + 1:n + 1 + FENSTER]),
            "entscheidung": "",
            "anmerkung": "",
        }

    for n, w in enumerate(seq):
        ref = w.get("lemmaRef")
        ist_beleg = ref == LEMMA and w.get("pos") == POS
        ohne_lemma = ref is None or not ref.strip()
        if not ist_beleg and not ohne_lemma:
            continue
        wort = text_of(w)
        if ist_beleg and wort in ("ov", "op"):
            nebeninfo[wort] += 1
        if wort != "of":
            continue
        xid = w.get(XML)
        if not xid:
            print("FEHLER: Treffer ohne xml:id in %s (Position %d unter den w)" % (sigle, n))
            sys.exit(2)
        if ist_beleg:
            rows.append(zeile(n, w, wort, xid))
            je_sigle[sigle] += 1
        else:
            rows_ol.append(zeile(n, w, wort, xid))
            je_sigle_ol[sigle] += 1

cols = ["sigle", "xml_id", "stelle", "kontext_links", "wort", "kontext_rechts", "entscheidung", "anmerkung"]
cols_ol = cols[:5] + ["pos"] + cols[5:]
with open(os.path.join(OUT, "belege.tsv"), "w", encoding="utf-8", newline="") as fh:
    fh.write("\t".join(cols) + "\n")
    for r in rows:
        fh.write("\t".join(esc(r[c]) for c in cols) + "\n")
with open(os.path.join(OUT, "ohne-lemma.tsv"), "w", encoding="utf-8", newline="") as fh:
    fh.write("\t".join(cols_ol) + "\n")
    for r in rows_ol:
        fh.write("\t".join(esc(r[c]) for c in cols_ol) + "\n")

n_dateien = len(je_sigle)
n_dateien_ol = len(je_sigle_ol)
with open(os.path.join(OUT, "zaehlung.txt"), "w", encoding="utf-8", newline="") as fh:
    fh.write("Treffer (of, %s, %s): %d in %d von %d Dateien\n" % (LEMMA, POS, len(rows), n_dateien, len(files)))
    fh.write("Je Sigle:\n")
    for s in sorted(je_sigle):
        fh.write("  %s: %d\n" % (s, je_sigle[s]))
    fh.write("Nebeninfo (Text ov bzw. op mit %s und %s): ov=%d, op=%d\n" % (
        LEMMA, POS, nebeninfo["ov"], nebeninfo["op"]))
    fh.write("\nOhne Lemma (of, kein @lemmaRef oder leer): %d in %d von %d Dateien\n" % (
        len(rows_ol), n_dateien_ol, len(files)))
    fh.write("Je Sigle:\n")
    for s in sorted(je_sigle_ol):
        fh.write("  %s: %d\n" % (s, je_sigle_ol[s]))

print(open(os.path.join(OUT, "zaehlung.txt"), encoding="utf-8").read())
print("Treffer: %d in %d Dateien" % (len(rows), n_dateien))
print("Ohne Lemma: %d in %d Dateien" % (len(rows_ol), n_dateien_ol))
if (len(rows), n_dateien) != (ERWARTET_TREFFER, ERWARTET_DATEIEN):
    print("WARNUNG: erwartet %d Treffer in %d Dateien, gefunden %d in %d" % (
        ERWARTET_TREFFER, ERWARTET_DATEIEN, len(rows), n_dateien))
if (len(rows_ol), n_dateien_ol) != (ERWARTET_OL_TREFFER, ERWARTET_OL_DATEIEN):
    print("WARNUNG: erwartet %d Treffer ohne Lemma in %d Dateien, gefunden %d in %d" % (
        ERWARTET_OL_TREFFER, ERWARTET_OL_DATEIEN, len(rows_ol), n_dateien_ol))
