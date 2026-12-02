#!/usr/bin/env python3
"""18-corresp.py: Phase 3, @corresp (Variantentyp) setzen (APK, #262; uebertragen aus scripts/ingest/bre/, BRE #147), Algorithmus wie
wzb-sense-assign.py.resolve_corresp und docs/DATA-MODEL.md -> Phase 3.

Fuer jedes <w> mit @lemmaRef und @ana:
    typen = Typen aus variants.xml, deren Form normalisiert gleich der Wortform ist und die zum
            @lemmaRef gehoeren, geschnitten mit der Typliste im @ana des Senses (lexicon.xml)
    Unter diesen Treffern gelten zuerst die, deren Typform genau gleich der Wortform ist (beide
    Seiten ba.falte(x.strip()).lower(), #768, wie scripts/ingest/bre/18-corresp.py); gibt es
    keinen solchen, gelten alle Treffer.
    genau 1 geltender Treffer -> @corresp = variants.xml#type_K
    0 Treffer       -> Form fehlt in variants.xml fuer diesen Sense (gezaehlt)
    >1 geltende Treffer -> nicht gesetzt (gezaehlt, phase3/corresp-mehrdeutig.tsv)

Welche Form zaehlt: ''.join(w.itertext()), also mit dem Text von <hi> (Initiale, Hochstellung,
Kursive, Sperrung), wie extract-variants.py, build-corpus-index.py und die Suche. Die Regel fuer
<supplied> stammt aus BRE (#147) und bleibt stehen; APK hat kein <supplied> (Stufe 0 erzeugt es
nicht), sie greift hier also nicht.

Ein vorhandenes @corresp, das der Einteilung widerspricht, ist ein harter Fehler. Mit --neu-bestimmen
wird es stattdessen nach der Einteilung ersetzt: entfernt, wenn sie keinen oder mehrere Typen ergibt,
umgesetzt, wenn sie genau einen anderen Typ ergibt. Ausgenommen ist @corresp auf einem Wort mit
<supplied>: das bleibt auch mit dem Flag ein harter Fehler. Jede Aenderung steht in
phase3/corresp-neu-bestimmt.tsv. Anlass: nach dem Merge von main mit #753 (mehr Typen je Sense in
lexicon.xml) widersprachen vorhandene Werte der Einteilung (Review-Bot, PR #724, Runde 5).
Hat phase3/corresp-neu-bestimmt.tsv schon Datenzeilen, bricht ein Lauf mit --neu-bestimmen (ohne
--trocken) vor jeder Aenderung ab: ein zweiter Lauf faende bei unveraenderten Normdaten keine
Widersprueche mehr und schriebe die Liste leer, auf die die change-Zeile im Header zeigt (seit
01.12.2026).

--trocken schreibt weder die TEI noch eine der beiden TSV-Dateien (seit 01.12.2026, vorher schrieb es
die TSV-Dateien auch trocken und ueberschrieb so die Liste, auf die die change-Zeile im Header zeigt).

Aufruf: python -P -E scripts/ingest/apk/18-corresp.py [--trocken] [--neu-bestimmen]
"""
import argparse
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apk_annot as ba  # noqa: E402
import apk_common as bc  # noqa: E402

MEHR_FELDER = ["xml_id", "form", "lemma_id", "sense_id", "typen"]


def genau(s):
    """Genaue Form (#768): gefaltet wie die Vergleichsform, aber ohne normalize_mhg."""
    return ba.falte(s.strip()).lower()
NEU_FELDER = ["xml_id", "form", "lemma_id", "sense_id", "alt", "neu", "typen"]


def main():
    bc.ausgabe_utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trocken", action="store_true")
    ap.add_argument("--neu-bestimmen", action="store_true",
                    help="widersprechendes @corresp nach der Einteilung ersetzen statt abbrechen "
                         "(nicht bei <supplied>)")
    a = ap.parse_args()
    neu_pfad = ba.PHASE3 / "corresp-neu-bestimmt.tsv"
    if a.neu_bestimmen and not a.trocken and neu_pfad.exists() and \
            len(neu_pfad.read_text(encoding="utf-8").splitlines()) > 1:
        raise bc.HarterFehler(f"{neu_pfad} hat schon Datenzeilen (die change-Zeile im Header zeigt darauf); "
                              f"erst bewusst verschieben, dann neu bestimmen")
    lex = ba.lade_lexikon()
    sense_typen = {s["id"]: s["typen"] for e in lex.values() for s in e["senses"]}
    _, typen = ba.lade_varianten()
    stat, mehr, neu = collections.Counter(), [], []
    for _, pfad in ba.zeugen_dateien():
        baum = ba.lies(pfad)
        for t in ba.tokens(baum):
            w = t["w"]
            if not (w.get("lemmaRef") and w.get("ana")):
                continue
            stat["mit_ana"] += 1
            # Einteilung unabhaengig vom vorhandenen @corresp, damit ein zweiter Lauf dieselben
            # Zahlen ausgibt; ein vorhandener Wert, der der Einteilung widerspricht, ist ein Fehler,
            # mit --neu-bestimmen wird er ersetzt (ausser bei <supplied>, das bleibt ein harter Fehler)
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
            if w.get("corresp") and w.get("corresp") != ziel:
                if not a.neu_bestimmen:
                    raise bc.HarterFehler(f"{t['id']}: @corresp {w.get('corresp')} != {ziel}")
                neu.append({"xml_id": t["id"], "form": t["form"], "lemma_id": lid, "sense_id": sid,
                            "alt": w.get("corresp"), "neu": ziel or "", "typen": " ".join(treffer)})
                del w.attrib["corresp"]
                stat["neu_umgesetzt" if ziel else "neu_entfernt"] += 1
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
        if a.neu_bestimmen:
            ba.schreibe_tsv(neu_pfad, NEU_FELDER, neu)
    n = stat["mit_ana"]
    print(f"<w> mit @lemmaRef und @ana: {n}")
    print(f"  @corresp gesetzt: {ba.prozent(stat['gesetzt'] + stat['schon'], n)}, davon schon vorhanden "
          f"{stat['schon']}, mit <expan> im Wort {stat['gesetzt_expan']}")
    print(f"  kein Typ (Form fuer diesen Sense nicht in variants.xml): {stat['kein']}")
    print(f"  mehrere Typen (nicht gesetzt, phase3/corresp-mehrdeutig.tsv): {stat['mehrdeutig']}")
    print(f"  ausgenommen, <supplied> im Wort: {stat['supplied']}")
    if a.neu_bestimmen:
        print(f"  neu bestimmt (phase3/corresp-neu-bestimmt.tsv): "
              f"{stat['neu_entfernt'] + stat['neu_umgesetzt']} "
              f"({stat['neu_entfernt']} entfernt + {stat['neu_umgesetzt']} umgesetzt; die umgesetzten zaehlen "
              f"oben unter 'gesetzt', die entfernten unter 'kein Typ' oder 'mehrere Typen')")
    print("(trocken: TEI und TSV nicht geschrieben)" if a.trocken else "TEI und TSV geschrieben")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except bc.HarterFehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
