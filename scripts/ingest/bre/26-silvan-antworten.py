#!/usr/bin/env python3
"""26-silvan-antworten.py: Silvan Wagners Antworten zum Fragebogen (25-silvan-blatt.py) in die Korrekturtabelle
uebernehmen (BRE, #147).

Liest ingest/bre/pruefung/silvan-antworten.json (Export des Fragebogens vom 2026-11-28, Schema
mhdbdb-bre-147-silvan-v1) und haengt an ingest/bre/pruefung/lemma-korrekturen.tsv je Token eine Zeile an, dessen
@lemmaRef sich von der Antwort unterscheidet (Quelle "Silvan Wagner, Fragebogen 2026-11-28"). Mit --tabelle-aus
schreibt das Skript zusaetzlich eine Tabelle nur mit den neuen Zeilen, die 24-lemma-korrektur.py --tabelle
einmalig auf die schon korrigierten Zeugen anwendet.

Drei Antworten werden von Hand umgesetzt (UEBERSTEUERUNG):
  stel:  Silvan schreibt "nachstellen" (frei) und fuehrt aus, dass das Verb im Lexer nicht belegt ist und das
         einzelne Wort am besten zu stellen passt: lemma_5748.
  machstu: Silvans Wahl war lemma_3917 machen; KZW hat am 30.11.2026 entschieden, dass machen + du (Krasis) wie im
         uebrigen Korpus unter lemma_8551 machtestu steht.
  moss:  Silvan nennt "masse, stf." (frei); dafuer gibt es im Lexikon kein Lemma. Das Token bleibt, wie es ist,
         bis ein Lemma masse angelegt ist (Entscheidung beim Team).
PARALLELEN: Tokens mit derselben Formel oder Form in anderen Zeugen (Frisch 6, ir seyt 4, machstu in allen Schreibungen 71, davon 48 unter lemma_8551 machtestu; die Karte betrifft BRE_MGQ495_10r_9_1), die Silvan an
einer Stelle bestaetigt hat und die die Session nachzieht (Quelle "Session, Parallelstelle zu Silvans Antwort").
Alle anderen Karten tragen eine Lemma-Kennung als Antwort. Eine Karte ohne Antwort (status ungleich decided)
ist ein harter Fehler.

Aufruf: python -P -E scripts/ingest/bre/26-silvan-antworten.py [--trocken] [--tabelle-aus <tsv>]
"""
import argparse
import csv
import json
import sys
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bre_common as bc  # noqa: E402

PAKET = bc.INGEST_DIR / "pruefung"
ANTWORTEN = PAKET / "silvan-antworten.json"
TABELLE = PAKET / "lemma-korrekturen.tsv"
QUELLE = "Silvan Wagner, Fragebogen 2026-11-28"
T = "{http://www.tei-c.org/ns/1.0}"
XID = "{http://www.w3.org/XML/1998/namespace}id"
UEBERSTEUERUNG = {"stel": "lemma_5748", "moss": None, "machstu": "lemma_8551"}
NS = {"t": T[1:-1]}
# Parallelstellen: dieselbe Formel in anderen Zeugen, von Silvan an einer Stelle bestaetigt. Quelle "Session".
QUELLE_PARALLEL = "Session, Parallelstelle zu Silvans Antwort"
PARALLELEN = {
    # "Frisch mir mein lebern" (Weingruss), vrischen statt vrisch
    "lemma_65991": "BRE_CGM713_188r_3_0 BRE_CPG98_199ra_2_0 BRE_D1_2r_2_0 BRE_HS5339A_102r_3_0 BRE_MGQ2370_26r_3_0 BRE_MSCRM50_142r_3_0",
    # "ir drey bey einander seyt": sin, nicht sit
    "lemma_5432": "BRE_D2_0_156_6 BRE_D5_11_31_5 BRE_MGQ495_8r_3_5 BRE_MSCRM50_146r_16_4",
    # "So machstu das ich"
    # machstu = machen + du (Krasis, Silvans Antwort zu BRE_MGQ495_10r_9_1): alle 71 Belege der Form und der Schreibungen magstu, magst, machstü und machestu in denselben Versen (45 vorher unter magstu, 23 unter mügen, 3 unter machtestu)
    # magst (ohne -u) in denselben Versen: machen + du, wie machst sonst im Korpus
    "lemma_3917": (
        "BRE_D1_4v_22_1 BRE_D1_7r_6_1 BRE_GEORG1508_150v_6_1 BRE_GEORG1508_150v_10_1 BRE_GEORG1508_150v_12_1 "
        "BRE_GEORG1508_153r_12_1 BRE_GEORG1508_154v_12_2 BRE_GEORG1508_156r_4_1 BRE_GEORG1508_156r_6_1 "
        "BRE_GEORG1508_156r_10_1 BRE_MGQ2370_27r_20_1 BRE_MGQ2370_27v_4_1 BRE_MGQ2370_27v_6_1 "
        "BRE_MGQ2370_27v_8_1 BRE_MGQ2370_27v_10_1 BRE_MGQ2370_30r_14_1 BRE_MGQ2370_30r_16_1 "
        "BRE_MGQ2370_30r_18_1 BRE_MGQ2370_31r_4_2 BRE_MGQ2370_32r_18_1 BRE_MGQ2370_32r_20_1 "
        "BRE_MGQ2370_32r_22_1 BRE_MGQ2370_32r_24_1"
    ),
    # machstu, magstu, machstu-Umlaut und machestu (Krasis machen + du): seit 2026-11-30 unter machtestu (KZW), vorher lemma_3917
    "lemma_8551": (
        "BRE_CGM713_191v_9_1 BRE_CGM713_191v_11_1 BRE_COD13711_24v_2_1 BRE_D1_3r_16_1 BRE_D1_3r_18_1 "
        "BRE_D1_3v_26_1 BRE_D1_3v_30_1 BRE_D1_5r_7_1 BRE_D1_5v_13_1 BRE_D1_5v_16_1 BRE_D1_5v_18_1 "
        "BRE_D2_0_84_1 BRE_D2_0_86_1 BRE_D2_0_126_1 BRE_D2_0_204_1 BRE_D2_0_243_1 BRE_D2_0_246_1 "
        "BRE_D2_0_248_1 BRE_D3_8_24_1 BRE_D3_8_26_1 BRE_GEORG1508_154v_1_1 BRE_GUELF296_13r_15_1 "
        "BRE_GUELF296_13r_17_1 BRE_HS5339A_104r_11_1 BRE_HS5339A_104r_13_1 BRE_HS5339A_107r_6_1 "
        "BRE_HS5339A_107r_9_1 BRE_HS5339A_107v_8_1 BRE_HS5339A_107v_10_1 BRE_MERKEL966_105r_82_0 "
        "BRE_MGQ2370_27v_12_1 BRE_MGQ2370_30r_3_1 BRE_MS1590_121v_12_1 BRE_MS1590_121v_14_1 "
        "BRE_MS1590_124r_7_1 BRE_MS1590_124r_9_1 BRE_OCT145_202v_6_1 BRE_OCT145_203r_14_1 BRE_OCT145_206r_7_1 "
        "BRE_QUART564_137v_12_1 BRE_QUART564_137v_14_1 BRE_GEORG1508_154r_15_1 BRE_GEORG1508_154v_3_1 "
        "BRE_MGQ2370_30r_20_1 BRE_MGQ2370_30r_22_1 BRE_COD13711_24r_18_1 BRE_MSGER74_2v_7_1 "
        "BRE_MSGER74_2v_9_1"
    ),
}


def main():
    bc.ausgabe_utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trocken", action="store_true")
    ap.add_argument("--tabelle-aus", type=Path)
    a = ap.parse_args()
    d = json.loads(ANTWORTEN.read_text(encoding="utf-8"))
    if d.get("schema") != "mhdbdb-bre-147-silvan-v1" or d.get("issue") != 147:
        raise bc.HarterFehler("silvan-antworten.json: falsches Schema")
    lex = {e.get(XID): e.findtext("t:form/t:orth", namespaces=NS)
           for e in etree.parse(str(bc.REPO / "authority-files" / "lexicon.xml")).iterfind(".//t:entry", NS)}
    zeuge = {sig: z for z, (_, sig) in bc.ZEUGEN.items()}
    tokens = {}
    for pfad in sorted(bc.TEI_DIR.glob("BRE_*.tei.xml")):
        for w in etree.parse(str(pfad)).getroot().iter(T + "w"):
            tokens[w.get(XID)] = (w, pfad.name.removesuffix(".tei.xml"))
    with open(TABELLE, encoding="utf-8", newline="") as f:
        r = csv.DictReader(f, delimiter="\t")
        felder = r.fieldnames
        zeilen = list(r)
    schon = {z["xml_id"] for z in zeilen}
    neu_zeilen, gleich, offen = [], 0, []
    for k in d["decisions"]:
        if k["status"] != "decided":
            raise bc.HarterFehler(f"Karte {k['id']}: Antwort nicht festgehalten ({k['status']})")
        ziel = UEBERSTEUERUNG[k["id"]] if k["id"] in UEBERSTEUERUNG else k["wahl"]
        if ziel is None:
            offen.append(k["id"])
            continue
        if not ziel.startswith("lemma_") or ziel not in lex:
            raise bc.HarterFehler(f"Karte {k['id']}: {ziel!r} ist keine Lemma-Kennung des Lexikons")
        for x in k["xml_id"].split():
            if x not in tokens:
                raise bc.HarterFehler(f"Karte {k['id']}: {x} steht in keiner Datei unter tei/")
            w, sigle = tokens[x]
            ist = (w.get("lemmaRef") or "").split("#")[-1]
            if ist == ziel:
                gleich += 1
                continue
            if x in schon:
                raise bc.HarterFehler(f"{x} steht schon in lemma-korrekturen.tsv")
            notiz = f"Antwort zur Karte {k['id']}"
            if k["anmerkung"].strip():
                notiz += ": " + " ".join(k["anmerkung"].split())
            neu_zeilen.append({"xml_id": x, "wort": "".join(w.itertext()).strip(), "zeuge": zeuge.get(sigle, ""),
                               "nr": "", "alt": ist, "neu": ziel, "neu_form": lex[ziel], "quelle": QUELLE,
                               "notiz": notiz})
    for ziel, ids in PARALLELEN.items():
        if ziel not in lex:
            raise bc.HarterFehler(f"Parallelstelle: {ziel} nicht im Lexikon")
        for x in ids.split():
            if x not in tokens:
                raise bc.HarterFehler(f"Parallelstelle {x} steht in keiner Datei unter tei/")
            w, sigle = tokens[x]
            ist = (w.get("lemmaRef") or "").split("#")[-1]
            if ist == ziel:
                gleich += 1
                continue
            if x in schon or any(n["xml_id"] == x for n in neu_zeilen):
                raise bc.HarterFehler(f"{x} steht schon in lemma-korrekturen.tsv")
            neu_zeilen.append({"xml_id": x, "wort": "".join(w.itertext()).strip(), "zeuge": zeuge.get(sigle, ""),
                               "nr": "", "alt": ist, "neu": ziel, "neu_form": lex[ziel], "quelle": QUELLE_PARALLEL,
                               "notiz": "gleiche Form oder Formel wie die von Silvan beantwortete Stelle"})
    print(f"Karten {len(d['decisions'])}, Tokens mit neuem Lemma {len(neu_zeilen)}, schon so {gleich}, "
          f"offen (kein Lemma im Lexikon): {offen}")
    if a.trocken:
        return 0
    with open(TABELLE, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=felder, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(zeilen + neu_zeilen)
    if a.tabelle_aus:
        with open(a.tabelle_aus, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=felder, delimiter="\t", lineterminator="\n")
            w.writeheader()
            w.writerows(neu_zeilen)
    print(f"angehaengt: {len(neu_zeilen)} Zeilen, jetzt {len(zeilen) + len(neu_zeilen)}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except bc.HarterFehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
