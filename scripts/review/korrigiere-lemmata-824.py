#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Geprueften Lemmawechsel aus einer Liste in tei/ eintragen (#824).

Liest eine TSV mit den Spalten xml_id form lemma_alt lemma_neu pos_neu kontext
grund. Je Zeile werden am <w> gesetzt: @lemmaRef, @pos, @corresp (Typ der
Schreibung unter dem neuen Lemma in variants.xml, bei mehreren der haeufigste,
sonst eine neue Nummer) und @ana (nur wenn das neue Lemma genau eine Bedeutung
hat, sonst entfernt). Dazu kommt je Datei ein <change> in die revisionDesc.

Geaendert wird nur der Anfangstag des <w> als Text, der Rest der Datei bleibt
Byte fuer Byte gleich. Vor dem ersten Schreiben werden alle Zeilen geprueft:
unbekannte ID, andere Form, anderes altes Lemma, mehrteiliges @lemmaRef,
fehlendes Ziellemma oder doppelte ID brechen ab, ohne etwas zu schreiben.

Aufruf:
    python scripts/review/korrigiere-lemmata-824.py --liste ingest/review/824/x.tsv --datum 2026-12-18 --verfahren "Vergleich gleicher Wortfolgen" [--trocken]
"""
import argparse
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

from lxml import etree

REPO = Path(__file__).resolve().parents[2]
TEI = "{http://www.tei-c.org/ns/1.0}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
SPALTEN = ["xml_id", "form", "lemma_alt", "lemma_neu", "pos_neu", "kontext", "grund"]
TAGS = set("NOM NAM ADJ ADV DET ART POS PRO PRP NEG NUM SCNJ CCNJ CNJ IPA VRB VEX VEM INJ DIG".split())


def lies_lexikon():
    """Lemma -> Liste seiner Bedeutungen."""
    return {e.get(XML_ID): [s.get(XML_ID) for s in e.findall(TEI + "sense")]
            for e in etree.parse(str(REPO / "authority-files/lexicon.xml")).iter(TEI + "entry")}


def lies_varianten():
    """(Lemma, Schreibung klein) -> [(n, Typ)], dazu die hoechste Nummer."""
    typen, hoechste = defaultdict(list), 0
    for e in etree.parse(str(REPO / "authority-files/variants.xml")).iter(TEI + "entry"):
        ref = e.get("corresp") or e.get(XML_ID) or ""
        lemma = re.search(r"lemma_\w+", ref)
        for f in e.iter(TEI + "form"):
            tid = f.get(XML_ID)
            if not tid or not lemma:
                continue
            hoechste = max(hoechste, int(tid.split("_")[1]))
            typen[(lemma.group(), (f.text or "").strip().lower())].append((int(f.get("n", 0)), tid))
    return typen, hoechste


def datei_zu(xml_id, siglen):
    treffer = [s for s in siglen if xml_id.startswith(s + "_")]
    return max(treffer, key=len) if treffer else None


def attribut(tag, name, wert):
    """Setzt oder entfernt (wert None) ein Attribut im Anfangstag."""
    muster = re.compile(r'\s' + re.escape(name) + r'="[^"]*"')
    if wert is None:
        return muster.sub("", tag, count=1)
    neu = f' {name}="{wert}"'
    if muster.search(tag):
        return muster.sub(lambda _: neu, tag, count=1)
    anker = {"ana": "pos", "corresp": "ana" if ' ana="' in tag else "pos", "pos": "lemmaRef"}[name]
    return re.sub(r'(\s' + anker + r'="[^"]*")', lambda m: m.group(1) + neu, tag, count=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--liste", required=True, type=Path)
    ap.add_argument("--datum", required=True)
    ap.add_argument("--verfahren", required=True,
                    help='wie die Stellen gefunden wurden, steht so im <change>, z. B. "Vergleich gleicher Wortfolgen"')
    ap.add_argument("--trocken", action="store_true")
    a = ap.parse_args()

    with a.liste.open(encoding="utf-8", newline="") as f:
        leser = csv.DictReader(f, delimiter="\t")
        if leser.fieldnames != SPALTEN:
            sys.exit(f"Abbruch: Spalten {leser.fieldnames}, erwartet {SPALTEN}")
        zeilen = list(leser)
    if not zeilen:
        sys.exit("Abbruch: leere Liste")

    lexikon = lies_lexikon()
    typen, hoechste = lies_varianten()
    if not lexikon or not typen:
        sys.exit("Abbruch: Lexikon oder Varianten nicht gelesen")
    siglen = [p.name.replace(".tei.xml", "") for p in (REPO / "tei").glob("*.tei.xml")]

    fehler = [f"doppelt: {i}" for i, n in Counter(z["xml_id"] for z in zeilen).items() if n > 1]
    je_datei = defaultdict(list)
    for z in zeilen:
        sigle = datei_zu(z["xml_id"], siglen)
        if not sigle:
            fehler.append(f"{z['xml_id']}: keine Datei")
        elif z["lemma_neu"] not in lexikon:
            fehler.append(f"{z['xml_id']}: {z['lemma_neu']} fehlt im Lexikon")
        elif not z["pos_neu"] or not set(z["pos_neu"].split()) <= TAGS:
            fehler.append(f"{z['xml_id']}: Wortart {z['pos_neu']!r}")
        elif z["lemma_neu"] == z["lemma_alt"]:
            fehler.append(f"{z['xml_id']}: altes und neues Lemma gleich")
        else:
            je_datei[sigle].append(z)

    z_typ, neu_typ, texte = Counter(), {}, {}
    for sigle in sorted(je_datei):
        pfad = REPO / "tei" / f"{sigle}.tei.xml"
        text = pfad.read_bytes().decode("utf-8")
        gesucht = {z["xml_id"] for z in je_datei[sigle]}
        stellen = {m.group(1): m for m in re.finditer(r'<w xml:id="([^"]+)"[^>]*>', text) if m.group(1) in gesucht}
        ersatz = []
        for z in je_datei[sigle]:
            m = stellen.get(z["xml_id"])
            if not m:
                fehler.append(f"{z['xml_id']}: <w> nicht gefunden")
                continue
            tag = m.group()
            inhalt = text[m.end():text.index("</w>", m.end())]
            form = "".join(re.sub(r"<[^>]+>", "", inhalt).split())
            alt = re.search(r'lemmaRef="([^"]*)"', tag)
            if form != z["form"]:
                fehler.append(f"{z['xml_id']}: Form {form!r}, Liste {z['form']!r}")
            if not alt or alt.group(1) != f"lexicon.xml#{z['lemma_alt']}":
                fehler.append(f"{z['xml_id']}: lemmaRef {alt and alt.group(1)!r}, Liste {z['lemma_alt']}")
                continue
            schluessel = (z["lemma_neu"], form.lower())
            if typen.get(schluessel):
                typ = max(typen[schluessel], key=lambda x: (x[0], x[1]))[1]
                z_typ["vorhanden"] += 1
            else:
                typ = neu_typ.setdefault(schluessel, f"type_{hoechste + len(neu_typ) + 1}")
                z_typ["neu"] += 1
            sinne = lexikon[z["lemma_neu"]]
            ana = f"lexicon.xml#{sinne[0]}" if len(sinne) == 1 else None
            z_typ["mit ana" if ana else "ohne ana"] += 1
            neu = attribut(tag, "lemmaRef", f"lexicon.xml#{z['lemma_neu']}")
            neu = attribut(neu, "pos", z["pos_neu"])
            neu = attribut(neu, "ana", ana)
            neu = attribut(neu, "corresp", f"variants.xml#{typ}")
            ersatz.append((m.start(), m.end(), neu))
        teile, ab = [], 0
        for start, ende, neu in sorted(ersatz):
            teile += [text[ab:start], neu]
            ab = ende
        text = "".join(teile) + text[ab:]
        n = len(je_datei[sigle])
        wort = "eindeutig falsches Lemma" if n == 1 else "eindeutig falsche Lemmata"
        satz = (f"#824: {n} {wort} korrigiert, am Kontext gelesen "
                f"({a.verfahren}). Liste: {a.liste.as_posix()}.")
        text, k = re.subn(r"(<revisionDesc[^>]*>)(\r?\n\s*)",
                          lambda m: f'{m.group(1)}{m.group(2)}<change when="{a.datum}" who="#editor">'
                                    f"{escape(satz)}</change>{m.group(2)}", text, count=1)
        if k != 1:
            fehler.append(f"{sigle}: revisionDesc nicht gefunden")
        texte[pfad] = text

    if fehler:
        print("\n".join(fehler), file=sys.stderr)
        sys.exit(f"Abbruch: {len(fehler)} Fehler, nichts geschrieben")
    for text in texte.values():
        etree.fromstring(text.encode("utf-8"))
    if not a.trocken:
        for pfad, text in texte.items():
            pfad.write_bytes(text.encode("utf-8"))
    print(f"{len(zeilen)} Woerter in {len(texte)} Dateien, {dict(z_typ)}, neue Typen {len(neu_typ)}"
          + (", nichts geschrieben" if a.trocken else ""))


if __name__ == "__main__":
    main()
