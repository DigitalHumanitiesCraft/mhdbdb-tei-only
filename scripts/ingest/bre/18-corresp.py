#!/usr/bin/env python3
"""18-corresp.py: Phase 3, @corresp (Variantentyp) setzen (BRE, #147), Algorithmus wie
wzb-sense-assign.py.resolve_corresp und docs/DATA-MODEL.md -> Phase 3 (seit #768 beide mit
genauer Form zuerst).

Fuer jedes <w> mit @lemmaRef und @ana:
    typen = Typen aus variants.xml, deren Form normalisiert gleich der Wortform ist und die zum
            @lemmaRef gehoeren, geschnitten mit der Typliste im @ana des Senses (lexicon.xml)
    Unter diesen Treffern gelten zuerst die, deren Typform genau gleich der Wortform ist (beide
    Seiten ba.falte(x.strip()).lower(), #768 01.12.2026: hat und hat mit Zirkumflex fallen
    normalisiert zusammen); gibt es keinen solchen, gelten alle Treffer wie bisher.
    genau 1 geltender Treffer -> @corresp = variants.xml#type_K; ein vorhandener anderer Wert, der
                       unter den normalisierten Treffern ist, wird umgeschrieben und in
                       phase3/corresp-umgeschrieben.tsv festgehalten (#768, entschieden 01.12.2026)
    0 Treffer       -> Form fehlt in variants.xml fuer diesen Sense (gezaehlt)
    >1 geltende Treffer -> nicht gesetzt (gezaehlt, phase3/corresp-mehrdeutig.tsv); steht schon ein
                       Wert und ist er einer der Treffer, bleibt er (gezaehlt, nicht in der TSV,
                       #147 01.12.2026)

Welche Form zaehlt (Hinweis vom 2026-11-08 in #147): die aufgeloeste Form, ''.join(w.itertext()),
also mit dem Text von <expan>, <add> und <hi>. Die Graphie der Abkuerzung selbst ist nicht
ueberliefert: das Wiki schreibt nur die Aufloesung in Klammern, Stufe 0 macht daraus <expan>
ohne <abbr>. Es gibt im TEI also keine andere Form als die aufgeloeste, und extract-variants.py,
build-corpus-index.py und die Suche lesen ebenfalls itertext. Ausgenommen sind Woerter mit
<supplied>: deren ergaenzte Buchstaben stehen nicht in der Handschrift, die Form waere eine
Form des Herausgebers, keine Variante des Schreibers. Begruendung auch im README.

--trocken schreibt weder die TEI noch phase3/corresp-mehrdeutig.tsv noch
phase3/corresp-umgeschrieben.tsv (seit 01.12.2026, vorher schrieb es die TSV-Datei auch trocken).
corresp-umgeschrieben.tsv wird nur geschrieben, wenn der Lauf etwas umgeschrieben hat: ein zweiter
Lauf loescht das Protokoll des ersten nicht.

Aufruf: python -P -E scripts/ingest/bre/18-corresp.py [--trocken]
"""
import argparse
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bre_annot as ba  # noqa: E402
import bre_common as bc  # noqa: E402

MEHR_FELDER = ["xml_id", "form", "lemma_id", "sense_id", "typen"]
UMG_FELDER = ["xml_id", "form", "lemma_id", "sense_id", "alt", "neu"]


def genau(s):
    """Genaue Form (#768): gefaltet wie die Vergleichsform, aber ohne normalize_mhg."""
    return ba.falte(s.strip()).lower()


def main():
    bc.ausgabe_utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trocken", action="store_true")
    a = ap.parse_args()
    lex = ba.lade_lexikon()
    sense_typen = {s["id"]: s["typen"] for e in lex.values() for s in e["senses"]}
    _, typen = ba.lade_varianten()
    stat, mehr, umg = collections.Counter(), [], []
    for _, pfad in ba.zeugen_dateien():
        baum = ba.lies(pfad)
        for t in ba.tokens(baum):
            w = t["w"]
            if not (w.get("lemmaRef") and w.get("ana")):
                continue
            stat["mit_ana"] += 1
            # Einteilung unabhaengig vom vorhandenen @corresp, damit ein zweiter Lauf dieselben
            # Zahlen ausgibt; ein vorhandener Wert, der der Einteilung widerspricht, ist ein Fehler,
            # ausser er ist unter den normalisierten Treffern: dann wird er bei eindeutigem Ziel
            # umgeschrieben (#768), ohne eindeutiges Ziel bleibt er (#147), siehe unten
            if w.find(f".//{ba.T}supplied") is not None:
                if w.get("corresp"):
                    raise bc.HarterFehler(f"{t['id']}: @corresp auf einem Wort mit <supplied>")
                stat["supplied"] += 1
                continue
            lid = w.get("lemmaRef").split("#")[-1]
            sid = w.get("ana").split("#")[-1]
            formen = {tid: tf for tid, tl, tf in typen.get(ba.norm(t["form"]), [])
                      if tl == lid and tid in sense_typen.get(sid, set())}
            treffer = sorted(formen)
            # genaue Form zuerst (#768), erst ohne solchen Treffer gelten alle normalisierten
            gleich = [tid for tid in treffer if genau(formen[tid]) == genau(t["form"])]
            gelten = gleich or treffer
            ziel = f"variants.xml#{gelten[0]}" if len(gelten) == 1 else None
            ist = w.get("corresp")
            if ist and ist != ziel:
                alt = ist.split("#")[-1]
                if ziel and alt in formen:
                    # Der vorhandene Wert war einer der normalisierten Treffer, die neue Regel
                    # waehlt einen anderen (hat statt hat mit Zirkumflex): umschreiben (#768)
                    umg.append({"xml_id": t["id"], "form": t["form"], "lemma_id": lid,
                                "sense_id": sid, "alt": alt, "neu": gelten[0]})
                    w.set("corresp", ziel)
                    stat["umgeschrieben"] += 1
                    if w.find(f".//{ba.T}expan") is not None:
                        stat["gesetzt_expan"] += 1
                    continue
                # Ohne eindeutiges Ziel bleibt ein vorhandener Wert unter mehreren Treffern stehen (#147,
                # 01.12.2026): die Typliste eines Senses kann nach dem Setzen wachsen (hat und hat
                # mit Zirkumflex unter lemma_2598_sense_77622 seit #758), normalisiert fallen sie zusammen.
                if ziel is None and alt in formen:
                    stat["mehrdeutig_behalten"] += 1
                    continue
                raise bc.HarterFehler(f"{t['id']}: @corresp {ist} != {ziel}")
            if ziel:
                if w.get("corresp"):
                    stat["schon"] += 1
                else:
                    w.set("corresp", ziel)
                    stat["gesetzt"] += 1
                if w.find(f".//{ba.T}expan") is not None:
                    stat["gesetzt_expan"] += 1
            elif treffer:
                stat["mehrdeutig"] += 1
                mehr.append({"xml_id": t["id"], "form": t["form"], "lemma_id": lid, "sense_id": sid,
                             "typen": " ".join(gelten)})
            else:
                stat["kein"] += 1
        if not a.trocken:
            ba.schreibe(baum, pfad)
    if not a.trocken:
        ba.schreibe_tsv(ba.PHASE3 / "corresp-mehrdeutig.tsv", MEHR_FELDER, mehr)
        if umg:
            ba.schreibe_tsv(ba.PHASE3 / "corresp-umgeschrieben.tsv", UMG_FELDER, umg)
    n = stat["mit_ana"]
    print(f"<w> mit @lemmaRef und @ana: {n}")
    gesetzt = stat["gesetzt"] + stat["schon"] + stat["umgeschrieben"]
    print(f"  @corresp gesetzt: {ba.prozent(gesetzt, n)} ({stat['gesetzt']} neu + {stat['schon']} schon "
          f"vorhanden + {stat['umgeschrieben']} umgeschrieben), mit <expan> im Wort {stat['gesetzt_expan']}")
    print(f"  davon umgeschrieben (genaue Form zuerst, phase3/corresp-umgeschrieben.tsv): "
          f"{stat['umgeschrieben']}")
    print(f"  kein Typ (Form fuer diesen Sense nicht in variants.xml): {stat['kein']}")
    print(f"  mehrere Typen (nicht gesetzt, phase3/corresp-mehrdeutig.tsv): {stat['mehrdeutig']}")
    print(f"  mehrere Typen, vorhandener Wert ist einer davon und bleibt: {stat['mehrdeutig_behalten']}")
    print(f"  ausgenommen, <supplied> im Wort: {stat['supplied']}")
    print("(trocken: TEI und TSV nicht geschrieben)" if a.trocken else "TEI und TSV geschrieben")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except bc.HarterFehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
