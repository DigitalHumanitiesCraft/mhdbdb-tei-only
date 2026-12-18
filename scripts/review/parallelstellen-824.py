#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gleiche Wortfolge in mindestens zwei Texten, aber verschiedenes Lemma (#824).

Liest alle Dateien in tei/, aendert nichts. Schreibt eine TSV mit einer Zeile
je Token einer uneinheitlichen Wortfolge.

Messvorschrift: Form ist der Text des <w>, mit normalize_mhg gefaltet, langes s
als s. Eine Wortfolge sind --fenster Woerter davor, das Wort und ebenso viele
danach, in Dokumentordnung, innerhalb einer Datei. Sie zaehlt, wenn sie mit
einem lemmatisierten mittleren Wort in mindestens zwei Texten steht, und ist
uneinheitlich, wenn das mittlere Wort dabei mehr als einen Wert von @lemmaRef
traegt. Minderheit: jedes Token, dessen Lemma nicht das haeufigste der
Wortfolge ist (bei Gleichstand gilt die kleinste Lemma-ID als Mehrheit).

Aufruf:
    python scripts/review/parallelstellen-824.py --fenster 2 --out datei.tsv
"""
import argparse
import csv
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from lxml import etree

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
from mhg_normalizer import normalize_mhg  # noqa: E402

TEI = "{http://www.tei-c.org/ns/1.0}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
KONTEXT = 9


def lies(pfad):
    """Alle <w> einer Datei als (id, text, form, lemmaRef, pos)."""
    tokens = []
    for _, el in etree.iterparse(str(pfad), events=("end",), tag=TEI + "w"):
        text = "".join("".join(el.itertext()).split())
        form = normalize_mhg(text).replace("ſ", "s")
        lemma = " ".join(r.split("#")[-1] for r in (el.get("lemmaRef") or "").split())
        tokens.append((el.get(XML_ID) or "", text, form, lemma, el.get("pos") or ""))
        # itertext laeuft nur ueber das eigene Element, leeren ist sicher
        el.clear(keep_tail=True)
    return pfad.name.replace(".tei.xml", ""), tokens


def lemmata_lesen():
    namen = {}
    wurzel = etree.parse(str(REPO / "authority-files" / "lexicon.xml"))
    for e in wurzel.iter(TEI + "entry"):
        orth = e.find(".//" + TEI + "orth")
        if orth is None:
            orth = e.find(".//" + TEI + "form")
        pos = e.find(".//" + TEI + "pos")
        name = "".join(orth.itertext()).strip() if orth is not None else "?"
        art = "".join(pos.itertext()).strip() if pos is not None else ""
        namen[e.get(XML_ID)] = f"{name} {art}".strip()
    return namen


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fenster", type=int, default=2)
    ap.add_argument("--prozesse", type=int, default=6)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()

    pfade = sorted((REPO / "tei").glob("*.tei.xml"))
    with ProcessPoolExecutor(a.prozesse) as pool:
        texte = dict(pool.map(lies, pfade, chunksize=4))
    alle = sum(len(t) for t in texte.values())
    mit = sum(1 for t in texte.values() for w in t if w[3])
    print(f"Texte {len(texte)}, <w> {alle}, davon mit lemmaRef {mit}")
    if len(texte) != len(pfade) or not mit:
        sys.exit("Abbruch: nicht alle Texte gelesen oder kein lemmaRef gefunden")

    n = a.fenster
    folgen = defaultdict(list)
    for sigle, t in texte.items():
        formen = [w[2] for w in t]
        for i in range(n, len(t) - n):
            if t[i][3]:
                folgen[tuple(formen[i - n:i + n + 1])].append((sigle, i))
    mehrfach = {k: v for k, v in folgen.items() if len({s for s, _ in v}) > 1}
    del folgen
    uneinig = {}
    for k, v in mehrfach.items():
        zaehler = Counter(texte[s][i][3] for s, i in v)
        if len(zaehler) > 1:
            uneinig[k] = (v, zaehler)
    print(f"Wortfolgen in mindestens zwei Texten {len(mehrfach)}, "
          f"Tokens {sum(len(v) for v in mehrfach.values())}, "
          f"uneinheitlich {len(uneinig)}")

    namen = lemmata_lesen()
    minderheit = 0
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["folge", "rolle", "xml_id", "form", "lemma", "lemma_name",
                    "pos", "belege_lemma_in_folge", "kontext"])
        for nr, (k, (v, z)) in enumerate(sorted(uneinig.items()), 1):
            haupt = min(z, key=lambda x: (-z[x], x))
            for s, i in sorted(v, key=lambda x: (texte[x[0]][x[1]][3] == haupt, x)):
                t = texte[s]
                wid, text, _, lemma, pos = t[i]
                klein = lemma != haupt
                minderheit += klein
                links = " ".join(x[1] for x in t[max(0, i - KONTEXT):i])
                rechts = " ".join(x[1] for x in t[i + 1:i + 1 + KONTEXT])
                name = " + ".join(namen.get(x, "fehlt im Lexikon") for x in lemma.split())
                w.writerow([nr, "minderheit" if klein else "mehrheit", wid, text,
                            lemma, name, pos, z[lemma], f"{links} [{text}] {rechts}"])
    print(f"Tokens in der Minderheit {minderheit}, geschrieben {a.out}")


if __name__ == "__main__":
    main()
