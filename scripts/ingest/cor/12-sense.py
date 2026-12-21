#!/usr/bin/env python3
"""12-sense.py: @ana (Bedeutung) an die lemmatisierten Woerter der CoReMA-Buecher, mechanischer Teil, #139.

Ohne Sprachmodell, nach dem Muster von scripts/ingest/bre/16-sense-assign.py: fuehrt lexicon.xml fuer das
Lemma genau einen <sense>, bekommt das Wort ihn. Bei mehreren bleibt das Wort ohne @ana, das entscheidet
ein spaeterer Schritt am Kontext. Anders als bei BRE gilt das auch fuer <w> in <head>, wie beim Lemma.

Ein schon gesetztes @ana muss zu einem Sense des Lemmas gehoeren, sonst harter Fehler. Wechselt
10-lemma.py das Lemma eines Worts, nimmt es @ana weg. Nach jedem assign und apply ist dieses Skript
deshalb noch einmal zu fahren, nach 11-corresp.py. Ein zweiter Lauf aendert nichts. Dazu traegt es
AENDERUNG in die revisionDesc ein, wenn sie fehlt.

Danach laufen scripts/sync/extract-variants.py --apply (ergaenzt sense/@ana in lexicon.xml, #753),
scripts/build-begriffshilfe.py und scripts/update-disambig-status-493.py --sigle <SIGLE> --apply.

Aufruf: python -P -E scripts/ingest/cor/12-sense.py --buch m11|alle [--trocken]
"""
import argparse
import collections
import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("cor", Path(__file__).resolve().parent / "11-corresp.py")
cor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cor)
lem, ba = cor.lem, cor.ba

AENDERUNG = ("2026-12-21", "Bedeutungen (ana) mechanisch gesetzt, wo das Lemma in lexicon.xml genau eine Bedeutung führt. "
                           "Lemmata mit mehreren Bedeutungen sind noch offen (#139, scripts/ingest/cor/12-sense.py).")


def setze_bedeutungen(baum, lexikon):
    z = collections.Counter()
    for w in baum.getroot().iter(ba.T + "w"):
        z["w"] += 1
        xid, ist, ref = w.get(ba.XML_ID), w.get("ana"), w.get("lemmaRef")
        if not ref:
            if ist:
                raise lem.HarterFehler(f"{xid}: @ana ohne @lemmaRef")
            continue
        lid = ref.split("#")[-1]
        if lid not in lexikon:
            raise lem.HarterFehler(f"{xid}: {ref} fehlt in lexicon.xml")
        z["Lemma"] += 1
        senses = [f"lexicon.xml#{s['id']}" for s in lexikon[lid]["senses"]]
        if ist and ist not in senses:
            raise lem.HarterFehler(f"{xid}: @ana {ist} gehoert nicht zu {lid}")
        z["eine" if len(senses) == 1 else "mehrere" if senses else "keine"] += 1
        if len(senses) == 1 and not ist:
            w.set("ana", senses[0])
            z["neu"] += 1
        z["ana"] += w.get("ana") is not None
    return z


def zeile(name, z):
    return (f"{name}: {z['Lemma']} von {z['w']} <w> mit Lemma, davon mit einer Bedeutung {z['eine']}, mit mehreren "
            f"{z['mehrere']}, ohne {z['keine']}; @ana {ba.prozent(z['ana'], z['Lemma'])}, neu gesetzt {z['neu']}")


def main():
    lem.ausgabe_utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--buch", choices=[*lem.BUECHER, "alle"], required=True)
    ap.add_argument("--trocken", action="store_true", help="nichts schreiben")
    a = ap.parse_args()
    lexikon, summe = ba.lade_lexikon(), collections.Counter()
    for buch in lem.BUECHER if a.buch == "alle" else [a.buch]:
        sigle = lem.BUECHER[buch]
        baum = ba.lies(lem.tei(sigle))
        z = setze_bedeutungen(baum, lexikon)
        cor.setze_aenderungen(baum, [AENDERUNG])
        if not a.trocken:
            ba.schreibe(baum, lem.tei(sigle))
        summe.update(z)
        print(zeile(sigle, z))
    if a.buch == "alle":
        print(zeile("zusammen", summe))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except lem.HarterFehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
