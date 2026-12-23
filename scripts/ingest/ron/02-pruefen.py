#!/usr/bin/env python3
"""02-pruefen.py: prueft Stufe 0 von Rontzier gegen die Quelle (#730).

Liest Quelle, ingest/ron/RON.tei.xml und die beiden Tabellen selbst ein und importiert
nichts aus 01-convert-fyndling-to-mhdbdb.py. Aus der Ausgabe wird der Zeichenstrom der
Quelle samt Umbruechen wiederhergestellt und Rezept fuer Rezept verglichen.
Exit 1, sobald eine Pruefung fehlschlaegt.

Aufruf: python -P -E scripts/ingest/ron/02-pruefen.py [--quelle <pfad>] [--ausgabe-dir <pfad>]
"""
import argparse
import concurrent.futures
import csv
import hashlib
import re
import sys
from pathlib import Path

from lxml import etree

REPO = Path(__file__).resolve().parents[3]
N = {"t": "http://www.tei-c.org/ns/1.0"}
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
SHA256 = "28a68047e91309debfad02365c0bef12c1674833cbceabca9c7f2af106cce369"
PUNKT = "/.,:()"
SIGLE = "RON"  # wie in 01-convert-fyndling-to-mhdbdb.py

# Angaben der Lieferung (#730, 07.12.2026)
SOLL = {"Rezepte": 2636, "unbelegte Nummern in 1 bis 2678": 49, "Unternummern": 7,
        "Seitenumbrueche": 542, "Zeilenumbrueche": 12435, "davon mit Worttrennung": 2660}
UNBELEGT = {*range(175, 191), 348, *range(1135, 1154), *range(1323, 1331), 1670, 1930, 2142, 2576, 2596}


def name(el):
    return etree.QName(el).localname


def strom_quelle(p):
    """<p> der Quelle -> Liste aus Zeichen und Umbruch-Tupeln, Leerraum als ein " "."""
    out = []

    def text(s):
        for c in s or "":
            if not c.isspace():
                out.append(c)
            elif out and out[-1] != " ":
                out.append(" ")
    text(p.text)
    for e in p:
        out.append((name(e), e.get("break") == "no", e.get("n"), e.get("facs")))
        text(e.tail)
    return out


def woerter(strom):
    """Zeichenstrom ohne Umbrueche -> Tokens: Leerraum trennt, jedes Satzzeichen steht allein."""
    s = "".join(x for x in strom if isinstance(x, str))
    for c in PUNKT:
        s = s.replace(c, f" {c} ")
    return s.split()


def strom_ausgabe(p, stellen, facs):
    """<p> der Ausgabe -> Zeichen (ohne Leerraum) und Umbruch-Tupel an ihrer Stelle in der Quelle."""
    out = []
    kinder = list(p)
    i = 0
    while i < len(kinder):
        e = kinder[i]
        i += 1
        art = name(e)
        if art == "pb":
            out.append(("pb", None, e.get("n"), facs.get(e.get("n"))))
        elif art == "lb":
            out.append(("lb", e.get("break") == "no", None, None))
        elif art == "pc":
            out.extend(e.text)
        elif art == "w":
            wort = list(e.text or "")
            for k in e:
                wort.append(("pb", True, k.get("n"), facs.get(k.get("n"))))
                wort.extend(k.tail or "")
            for stelle in stellen.pop(e.get(XML_ID), []):
                # Das zugehoerige <lb break="no"/> steht hinter dem Wort: zurueck an die Trennstelle
                if i >= len(kinder) or name(kinder[i]) != "lb" or kinder[i].get("break") != "no":
                    raise SystemExit(f"FEHLER: {e.get(XML_ID)}: Trennstelle ohne <lb break='no'/> dahinter")
                i += 1
                n_zeichen = pos = 0
                while n_zeichen < stelle or not isinstance(wort[pos], str):
                    n_zeichen += isinstance(wort[pos], str)
                    pos += 1
                wort.insert(pos, ("lb", True, None, None))
            out.extend(wort)
        else:
            out.append((f"unerwartet:{art}", None, None, None))
    return out


def seitenlage(a_div, a_ids):
    """Aus der Ausgabe: je <pb> (Seite, Rezept, Token, Zeichen vor dem Wechsel im Token)."""
    lage = []
    for d, rid in zip(a_div, a_ids):
        wartend = []
        for e in d.find("t:p", N):
            if name(e) == "pb":
                wartend.append(e.get("n"))
            elif name(e) in ("w", "pc"):
                lage += [(s, rid, e.get(XML_ID), "0") for s in wartend]
                wartend, davor = [], len(e.text or "")
                for k in e:
                    lage.append((k.get("n"), rid, e.get(XML_ID), str(davor)))
                    davor += len(k.tail or "")
        lage += [(s, rid, None, None) for s in wartend]
    return lage


def gleich(a, b):
    """Umbruch-Tupel vergleichen; ein <pb> zwischen Woertern traegt in der Ausgabe kein break."""
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    return (a[0], a[2], a[3]) == (b[0], b[2], b[3]) and (a[1] == b[1] or (b[1] is None and not a[1]))


def validiere(pfad, schema):
    """-> (valide, erste Meldungen); laeuft in einem eigenen Prozess, das Laden von tei_all.rng dauert."""
    rng = etree.RelaxNG(etree.parse(str(REPO / "schema" / schema)))
    ok = rng.validate(etree.parse(str(pfad)))
    return ok, [f"Zeile {e.line}: {e.message}" for e in list(rng.error_log)[:3]]


def lies_tsv(pfad):
    with open(pfad, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quelle", type=Path, default=REPO / "temp" / "ron" / "rontzier.xml")
    ap.add_argument("--ausgabe-dir", type=Path, default=REPO / "ingest" / "ron")
    a = ap.parse_args()
    pfad = a.ausgabe_dir / f"{SIGLE}.tei.xml"
    with concurrent.futures.ProcessPoolExecutor(max_workers=2) as pool:
        schemata = {s: pool.submit(validiere, pfad, s) for s in ("mhdbdb.rng", "tei_all.rng")}
        return pruefe_alles(a, pfad, schemata)


def pruefe_alles(a, pfad, schemata):
    fehler = []

    def pruefe(was, ist, soll):
        print(f"{'ok  ' if ist == soll else 'ROT '} {was}: {ist}" + ("" if ist == soll else f", erwartet {soll}"))
        if ist != soll:
            fehler.append(was)

    pruefe("sha256 der Quelle", hashlib.sha256(a.quelle.read_bytes()).hexdigest(), SHA256)
    quelle = etree.parse(str(a.quelle)).getroot()
    aus = etree.parse(str(pfad)).getroot()

    # Zahlen: links die Quelle, rechts die Ausgabe, beide gegen die Lieferung
    q_div = quelle.xpath("t:text/t:body/t:div[@type='recipe']", namespaces=N)
    a_div = aus.xpath("t:text/t:body/t:div[@type='recipe']", namespaces=N)
    q_ids = [d.get(XML_ID) for d in q_div]
    a_ids = [re.sub(r"^(\d+)", lambda m: f"ron-{int(m[1]):04d}", d.get("n")) for d in a_div]
    for seite, ids in (("Quelle", q_ids), ("Ausgabe", a_ids)):
        nummern = {int(x[4:8]) for x in ids}
        pruefe(f"{seite}: Rezepte", len(ids), SOLL["Rezepte"])
        pruefe(f"{seite}: verschiedene Rezeptnummern", len(set(ids)), SOLL["Rezepte"])
        pruefe(f"{seite}: Unternummern", sum(len(x) > 8 for x in ids), SOLL["Unternummern"])
        unbelegt = set(range(1, 2679)) - nummern
        pruefe(f"{seite}: unbelegte Nummern in 1 bis 2678", len(unbelegt), SOLL["unbelegte Nummern in 1 bis 2678"])
        pruefe(f"{seite}: unbelegt sind genau die der Lieferung", unbelegt == UNBELEGT, True)
    pruefe("Rezepte in derselben Reihenfolge", a_ids == q_ids, True)
    for seite, wurzel, vor in (("Quelle", quelle, "//t:div[@type='original']"), ("Ausgabe", aus, "//t:body")):
        for was, pfad_x in (("Seitenumbrueche", "//t:pb"), ("Zeilenumbrueche", "//t:lb"),
                            ("davon mit Worttrennung", "//t:lb[@break='no']")):
            pruefe(f"{seite}: {was}", len(wurzel.xpath(vor + pfad_x, namespaces=N)), SOLL[was])

    # Tabellen
    t_umbruch = lies_tsv(a.ausgabe_dir / "umbrueche.tsv")
    t_seiten = lies_tsv(a.ausgabe_dir / "seiten.tsv")
    ids = aus.xpath("//t:text//@xml:id", namespaces=N)
    pruefe("doppelte xml:id im Text", len(ids) - len(set(ids)), 0)
    w_text = {w.get(XML_ID): "".join(w.itertext()) for w in aus.iter("{%s}w" % N["t"])}
    pruefe("umbrueche.tsv: Zeilen, deren vor + nach nicht das Wort ergibt", sum(
        w_text.get(z["wort"]) != z["vor"] + z["nach"] or len(z["vor"]) != int(z["stelle"])
        for z in t_umbruch), 0)
    pruefe("seiten.tsv: Zeilen", len(t_seiten), SOLL["Seitenumbrueche"])
    pruefe("seiten.tsv: Seiten ohne Bildverweis", [z["seite"] for z in t_seiten if not z["facs"]],
           ["531", "532", "535", "536"])
    soll_seiten = seitenlage(a_div, a_ids)
    pruefe(f"seiten.tsv: Seiten, deren Rezept, Token oder Stelle nicht zum <pb> passt ({len(soll_seiten)} <pb>)",
           [i[0] for i, s in zip(((z["seite"], z["rezept"], z["token"], z["stelle"]) for z in t_seiten),
                                 soll_seiten) if i != s][:5], [])
    pruefe("<pc>, deren join nicht zum Zeichen passt",
           sum(e.get("join") != ("right" if e.text == "(" else "left") for e in aus.iter("{%s}pc" % N["t"])), 0)

    # Zeichenrundlauf samt Umbruechen, Rezept fuer Rezept
    stellen = {}
    for z in t_umbruch:
        stellen.setdefault(z["wort"], []).append(int(z["stelle"]))
    facs = {z["seite"]: z["facs"] or None for z in t_seiten}
    ab_strom, ab_wort, n_zeichen, n_tokens = [], [], 0, 0
    for d_q, d_a, rid in zip(q_div, a_div, q_ids):
        soll = strom_quelle(d_q.find("t:div[@type='original']/t:p", N))
        ohne = [x for x in soll if x != " "]
        ist = strom_ausgabe(d_a.find("t:p", N), stellen, facs)
        n_zeichen += sum(isinstance(x, str) for x in ohne)
        if len(ohne) != len(ist) or not all(gleich(x, y) for x, y in zip(ohne, ist)):
            ab_strom.append(rid)
        toks = ["".join(e.itertext()) for e in d_a.iter("{%s}w" % N["t"], "{%s}pc" % N["t"])]
        n_tokens += len(toks)
        if toks != woerter(soll):
            ab_wort.append(rid)
    pruefe(f"Rezepte mit abweichenden Zeichen oder Umbruechen ({n_zeichen} Zeichen ohne Leerraum)", ab_strom[:5], [])
    pruefe(f"Rezepte mit abweichenden Wortgrenzen ({n_tokens} Tokens)", ab_wort[:5], [])
    pruefe("Trennstellen ohne Wort in der Ausgabe", len(stellen), 0)
    pruefe("Text ausserhalb von w und pc", sum(
        bool((e.tail or "").strip()) for e in aus.find("t:text", N).iter() if name(e.getparent()) != "w") + sum(
        bool((e.text or "").strip()) for e in aus.find("t:text", N).iter() if name(e) not in ("w", "pc")), 0)

    for schema, lauf in schemata.items():
        ok, meldungen = lauf.result()
        pruefe(f"valide gegen {schema}", ok, True)
        for m in meldungen:
            print(f"     {m}")

    # Auffaelligkeiten der Quelle: nichts geaendert, nur gemeldet (README.md daneben)
    verklebt = [(i, t) for i, t in w_text.items() if re.search(r"[a-z\u00df\u017f\u0364][A-Z]", t)]
    getrennt = [(z["wort"], f"{z['vor']}|{z['nach']}") for z in t_umbruch if z["nach"][0] in "\u0364\u0366\u0303"]
    modern = [(i, t) for i, t in w_text.items() if re.search("[\u00f6\u00fc]", t)]
    sonder = [(i, t) for i, t in w_text.items() if re.search("['\u2e17]", t)]
    for was, liste in (("Grossbuchstabe im Wort, vermutlich fehlendes Leerzeichen", verklebt),
                       ("Umbruch zwischen Buchstabe und ueberschriebenem Zeichen", getrennt),
                       ("modernes oe oder ue statt des ueberschriebenen e", modern),
                       ("Apostroph oder Doppelstrich im Wort", sonder)):
        print(f"info {was}: {len(liste)}: " + ", ".join(f"{i} {t}" for i, t in liste))
    print(f"info {len(w_text)} <w>, {n_tokens - len(w_text)} <pc>, davon Virgeln: "
          f"{sum(e.text == '/' for e in aus.iter('{%s}pc' % N['t']))}")
    print(f"VERDICT: {'ROT: ' + '; '.join(fehler) if fehler else 'gruen'}")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
