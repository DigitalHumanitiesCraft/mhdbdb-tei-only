"""#768: vorhandene @corresp in tei/WZB.tei.xml nach der Regel "genaue Form zuerst" umschreiben.

Einmaliges Skript. Die Regel steht in resolve_corresp (wzb-sense-assign.py, wzb-sense-apply.py):
unter den Typen mit normalisiert gleicher Form, gleichem Lemma und einem Platz in der Typliste
des Senses (sense/@ana in lexicon.xml) gelten zuerst die, deren Typform genau gleich der
Wortform ist (NFC, stripped, klein geschrieben, ohne normalize_mhg); gibt es keinen, gelten alle.
Genau ein geltender Typ ist das Ziel.

Angefasst wird nur ein <w> mit @lemmaRef, @ana und einem @corresp, das heute MEHR als einen
normalisierten Treffer hat (nur dort kann sich das Ziel aendern). Dort gilt:
  Wert gleich Ziel                   -> schon richtig, unberuehrt
  Wert anders, unter den Treffern    -> umgeschrieben (Liste: ingest/wzb/768-corresp-genau/umgeschrieben.tsv)
  Wert nicht unter den Treffern      -> harter Fehler (nichts geschrieben)
  kein eindeutiges Ziel              -> Wert bleibt (gezaehlt)
Ein <w> ohne @corresp wird nicht gesetzt, nur gezaehlt (soll 0 sein: Messung 01.12.2026).

SCHREIBWEISE wie wzb-corresp-apply.py: tei/WZB.tei.xml mischt CRLF mit reinen LF-Zeilen, deshalb
Byte-Ersetzung am Start-Tag des <w>, keine Serialisierung ueber lxml; das Zeilenendenpaar wird
vor und nach dem Lauf verglichen.

Aufruf:
    python -P -E scripts/ingest/wzb/wzb-corresp-genau.py --trocken   # nichts geschrieben
    python -P -E scripts/ingest/wzb/wzb-corresp-genau.py             # schreibt WZB und die TSV
"""
import argparse
import csv
import importlib.util
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

from lxml import etree

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[2]
WZB = ROOT / "tei" / "WZB.tei.xml"
LEX = ROOT / "authority-files" / "lexicon.xml"
VAR = ROOT / "authority-files" / "variants.xml"
OUT = ROOT / "ingest" / "wzb" / "768-corresp-genau" / "umgeschrieben.tsv"
FELDER = ["xml_id", "form", "lemma_id", "sense_id", "alt", "neu"]

TEI = "{http://www.tei-c.org/ns/1.0}"
XMLID = "{http://www.w3.org/XML/1998/namespace}id"

# Dieselben Indexe und dieselbe Regel wie in wzb-sense-apply.py, nicht neu geschrieben.
_spec = importlib.util.spec_from_file_location("sense_apply", HIER / "wzb-sense-apply.py")
sa = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sa)


def zeilenenden(data):
    crlf = data.count(b"\r\n")
    return crlf, data.count(b"\n") - crlf


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trocken", action="store_true")
    a = ap.parse_args()

    sense_ana = sa.build_sense_ana_index(LEX)
    var_index = sa.build_variant_index(VAR)
    body = etree.parse(str(WZB)).find(f".//{TEI}body")

    stat = Counter()
    umg = []   # dict-Zeilen fuer die TSV
    neu_wert = {}   # xml_id -> neuer Typ
    for w in body.iter(TEI + "w"):
        if not (w.get("lemmaRef") and w.get("ana")):
            continue
        stat["mit_ana"] += 1
        form = (w.text or "").strip()
        lid = w.get("lemmaRef").split("#")[-1]
        sid = w.get("ana").split("#")[-1]
        typen = sense_ana.get(sid, set())
        norm = sa.normalize_mhg(form.lower())
        treffer = {tid: tf for tid, tl, tf in var_index.get(norm, []) if tl == lid and tid in typen}
        if len(treffer) < 2:
            continue
        stat["mehrdeutig_normalisiert"] += 1
        ziel = sa.resolve_corresp(form, lid, sid, sense_ana, var_index)
        ist = w.get("corresp")
        if not ist:
            stat["ohne_wert_unberuehrt"] += 1
            continue
        alt = ist.split("#")[-1]
        if not ist.startswith("variants.xml#") or " " in ist.strip() or alt not in treffer:
            raise SystemExit(f"FEHLER: {w.get(XMLID)}: @corresp {ist!r} nicht unter den Treffern "
                             f"{sorted(treffer)}, nichts geschrieben")
        if ziel is None:
            stat["bleibt_mehrdeutig"] += 1
        elif ziel == alt:
            stat["schon_richtig"] += 1
        else:
            stat["umgeschrieben"] += 1
            neu_wert[w.get(XMLID)] = (alt, ziel)
            umg.append({"xml_id": w.get(XMLID), "form": form, "lemma_id": lid, "sense_id": sid,
                        "alt": alt, "neu": ziel})

    print(f"<w> mit @lemmaRef und @ana: {stat['mit_ana']}")
    print(f"  heute mehrere normalisierte Treffer: {stat['mehrdeutig_normalisiert']}")
    print(f"  davon umgeschrieben: {stat['umgeschrieben']}")
    print(f"  davon schon richtig: {stat['schon_richtig']}")
    print(f"  davon bleibt mehrdeutig (Wert bleibt): {stat['bleibt_mehrdeutig']}")
    print(f"  davon ohne @corresp (unberuehrt, soll 0 sein): {stat['ohne_wert_unberuehrt']}")
    sehen = Counter((z["form"], z["alt"], z["neu"]) for z in umg)
    for (f, al, ne), c in sehen.most_common(5):
        print(f"    {c:5d}  {f}: {al} -> {ne}")
    if a.trocken:
        print("(trocken: TEI und TSV nicht geschrieben)")
        return

    roh = WZB.read_bytes()
    vor = zeilenenden(roh)
    text = roh.decode("utf-8")
    w_tag = re.compile(r"<w\s([^>]*?)(/?)>")
    id_attr = re.compile(r'xml:id="([^"]+)"')
    corr = re.compile(r'corresp="variants\.xml#([^"]+)"')
    geaendert = 0

    def ersetze(m):
        nonlocal geaendert
        attrs = m.group(1)
        mi = id_attr.search(attrs)
        if mi is None or mi.group(1) not in neu_wert:
            return m.group(0)
        alt, neu = neu_wert[mi.group(1)]
        mc = corr.search(attrs)
        if mc is None or mc.group(1) != alt:
            raise SystemExit(f"FEHLER: {mi.group(1)}: @corresp im Text nicht {alt}, nichts geschrieben")
        geaendert += 1
        attrs = attrs[:mc.start()] + f'corresp="variants.xml#{neu}"' + attrs[mc.end():]
        return f"<w {attrs}{m.group(2)}>"

    text = w_tag.sub(ersetze, text)
    if geaendert != len(neu_wert):
        raise SystemExit(f"FEHLER: {geaendert} ersetzt, aber {len(neu_wert)} Ziele, nichts geschrieben")
    neu_roh = text.encode("utf-8")
    if zeilenenden(neu_roh) != vor:
        raise SystemExit("FEHLER: Zeilenenden haben sich geaendert, nichts geschrieben")
    WZB.write_bytes(neu_roh)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=FELDER, delimiter="\t", lineterminator="\n")
        wr.writeheader()
        wr.writerows(umg)
    print(f"geschrieben: {geaendert} @corresp umgeschrieben, Liste {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
