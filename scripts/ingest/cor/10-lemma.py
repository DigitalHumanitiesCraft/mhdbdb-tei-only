#!/usr/bin/env python3
"""10-lemma.py: Phase 1 (Lemma) fuer den CoReMA-Pilot, buchweise (#139).

Vorbild sind scripts/ingest/bre/10 bis 13; Normalisierung, Lexikon und TSV-Helfer kommen von dort
(bre_annot.py). Schritte, je Buch:

  assign       Auto-Match gegen variants.xml: genau ein Lemma -> @lemmaRef, mehrere ->
               <SIGLE>.lemma-pending.tsv, keines -> <SIGLE>.lemma-unmatched.tsv. Stufen nach der
               Haeufigkeit der normalisierten Form im Buch: >= 3 bulk, 2 instance, 1 hapax.
  batches      Arbeitsdateien fuer die LLM-Entscheidungen nach temp/cor-batches/ (gitignoriert)
  uebernehmen  Antworten aus temp/cor-entscheidungen/ pruefen -> <SIGLE>.lemma-bulk.tsv (je Form)
               und <SIGLE>.lemma-patch.tsv (je xml_id, geht vor)
  apply        Entscheidungen als @lemmaRef ins TEI und in die Pending-TSV
  messen       nur M11: gegen die Lemmata von GSP, derselben Handschrift nach der Ausgabe Hajek

AUSSCHLUSS: variants.xml ist aus dem Korpus abgeleitet. Fuer M11 enthaelt es ueber GSP und DES2
(work_205) die Loesungen, an denen gemessen wird. Deren Belege werden deshalb abgezogen, und ein
Paar Form/Lemma, das nur dort belegt ist, ist kein Kandidat. Das gilt auch fuer die
Kandidatenlisten der LLM-Entscheidungen.

Anders als bei BRE wird <w> in <head> mitlemmatisiert: die Rezepttitel gehoeren zum Text, und GSP
haelt es ebenso.

Aufruf: python -P -E scripts/ingest/cor/10-lemma.py <schritt> --buch m11
"""
import argparse
import collections
import difflib
import random
import re
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "bre"))
import bre_annot as ba  # noqa: E402
from bre_common import HarterFehler, ausgabe_utf8  # noqa: E402

REPO = HIER.parents[2]
INGEST = REPO / "ingest" / "cor"
PHASE1 = INGEST / "phase1"
BATCHES = REPO / "temp" / "cor-batches"
ANTWORTEN = REPO / "temp" / "cor-entscheidungen"
BUECHER = {"bs1": "COR_BS1", "gr1": "COR_GR1", "m11": "COR_M11", "w1": "COR_W1"}
AUSSCHLUSS = {"m11": ("GSP", "DES2")}
GOLD = {"m11": "GSP"}

RE_ROEMISCH = re.compile(r"^[IVXLCM]+$")
RE_LEMMA = re.compile(r"\b(lemma_\d+)\b")
LEMMA_ZAHL = "lemma_13826"
AUSSERHALB = "[außerhalb der Kandidaten] "
BATCH, MAX_BELEGE, SEED = 50, 12, 139

PENDING = ["xml_id", "form", "norm", "kontext", "anzahl", "stufe", "kandidaten", "resolved_lemma",
           "decision_type", "confidence", "reviewer", "begruendung"]
UNMATCHED = ["norm", "anzahl", "formen", "beispiel_xml_id", "beispiel_kontext"]
BULK = ["schluessel", "anzahl", "resolved", "decision_type", "confidence", "reviewer", "begruendung"]
PATCH = ["xml_id", "form", "resolved", "decision_type", "confidence", "reviewer", "begruendung", "quelle"]


def tsv(sigle, was):
    return PHASE1 / f"{sigle}.lemma-{was}.tsv"


def tei(sigle):
    return INGEST / f"{sigle}.tei.xml"


def stufe(n):
    return "bulk" if n >= 3 else ("instance" if n == 2 else "hapax")


def nachschlagewerk(ausschluss):
    """norm -> {lemma: Korpusbelege}, ohne die Belege der Texte in ausschluss."""
    voll, _ = ba.lade_varianten()
    if not ausschluss:
        return {n: dict(c) for n, c in voll.items()}, 0
    ab = collections.Counter()
    for sigle in ausschluss:
        pfad = REPO / "tei" / f"{sigle}.tei.xml"
        if not pfad.is_file():
            raise HarterFehler(f"AUSSCHLUSS: {pfad} fehlt")
        for w in ba.lies(pfad).getroot().iter(ba.T + "w"):
            for ref in (w.get("lemmaRef") or "").split():
                ab[(ba.norm(ba.wort(w)), ref.split("#")[-1])] += 1
    out, weg = collections.defaultdict(dict), 0
    for n, c in voll.items():
        for lid, anzahl in c.items():
            rest = anzahl - ab[(n, lid)]
            if rest < 0:
                raise HarterFehler(f"{n} {lid}: {ab[(n, lid)]} Belege in {ausschluss}, variants.xml "
                                   f"kennt {anzahl}: variants.xml ist nicht auf dem Stand von tei/")
            if rest == 0 and ab[(n, lid)]:
                weg += 1
            else:
                out[n][lid] = rest
    return dict(out), weg


def kandidat(form, lex):
    """-> (eindeutiges Lemma oder None, Kandidaten {lemma: n})."""
    if RE_ROEMISCH.match(form):
        return LEMMA_ZAHL, {}
    k = lex.get(ba.norm(form), {})
    return (next(iter(k)) if len(k) == 1 else None), k


def assign(buch, sigle, a):
    lex, weg = nachschlagewerk(AUSSCHLUSS.get(buch, ()))
    lexikon, konzepte = ba.lade_lexikon(), ba.lade_konzepte()
    baum = ba.lies(tei(sigle))
    pending, ohne, z = [], collections.defaultdict(list), collections.Counter()
    for t in ba.tokens(baum):
        z["w"] += 1
        eindeutig, kand = kandidat(t["form"], lex)
        ist = t["w"].get("lemmaRef")
        if eindeutig:
            if eindeutig not in lexikon:
                raise HarterFehler(f"{t['id']}: {eindeutig} fehlt in lexicon.xml")
            ziel = f"lexicon.xml#{eindeutig}"
            if ist and ist != ziel:
                raise HarterFehler(f"{t['id']}: @lemmaRef {ist} != {ziel}")
            t["w"].set("lemmaRef", ziel)
            z["eindeutig"] += 1
        elif kand:
            z["mehrdeutig"] += 1
            pending.append({"xml_id": t["id"], "form": t["form"], "norm": ba.norm(t["form"]),
                            "kontext": t["kontext"], "kandidaten": " | ".join(
                                f"{ba.lemma_label(lid, lexikon, konzepte)} n={n}"
                                for lid, n in sorted(kand.items(), key=lambda x: (-x[1], x[0])))})
        else:
            if ist:
                raise HarterFehler(f"{t['id']}: @lemmaRef {ist} ohne Kandidat")
            z["ohne"] += 1
            ohne[ba.norm(t["form"])].append(t)
    je_form = collections.Counter(p["norm"] for p in pending)
    for p in pending:
        p["anzahl"], p["stufe"] = je_form[p["norm"]], stufe(je_form[p["norm"]])
    pending.sort(key=lambda p: (-p["anzahl"], p["norm"], p["xml_id"]))
    if not a.trocken:
        ba.schreibe_tsv(tsv(sigle, "pending"), PENDING, pending)
        ba.schreibe_tsv(tsv(sigle, "unmatched"), UNMATCHED, [
            {"norm": n, "anzahl": len(ts), "formen": " ".join(sorted({t["form"] for t in ts})),
             "beispiel_xml_id": ts[0]["id"], "beispiel_kontext": ts[0]["kontext"]}
            for n, ts in sorted(ohne.items(), key=lambda x: (-len(x[1]), x[0]))])
        ba.schreibe(baum, tei(sigle))
    print(f"{sigle}: {z['w']} <w>; aus dem Nachschlagewerk genommen: {weg} Paare Form/Lemma, die nur in "
          f"{', '.join(AUSSCHLUSS.get(buch, ())) or '(kein Ausschluss)'} belegt sind")
    print(f"  eindeutig {ba.prozent(z['eindeutig'], z['w'])}")
    print(f"  mehrdeutig {ba.prozent(z['mehrdeutig'], z['w'])} in {len(je_form)} Formen: " + ", ".join(
        f"{s} {sum(c for c in je_form.values() if stufe(c) == s)} Woerter/"
        f"{sum(1 for c in je_form.values() if stufe(c) == s)} Formen" for s in ("bulk", "instance", "hapax")))
    print(f"  ohne Treffer {ba.prozent(z['ohne'], z['w'])} in {len(ohne)} Formen")


def beleg(p):
    return f"{p['xml_id']}: {p['kontext']}"


def batches(buch, sigle, a):
    pending = ba.lies_tsv(tsv(sigle, "pending"), PENDING)
    if a.stufe == "split":
        bulk = ba.lies_tsv(tsv(sigle, "bulk"), BULK)
        split = {b["schluessel"] for b in bulk if b["begruendung"].startswith("SPLIT")}
        zeilen = [p for p in pending if p["norm"] in split]
    else:
        zeilen = [p for p in pending if p["stufe"] == a.stufe]
    if a.stufe == "bulk":
        gruppen, rng, out = collections.OrderedDict(), random.Random(SEED), []
        for p in zeilen:
            gruppen.setdefault(p["norm"], []).append(p)
        for n, ps in gruppen.items():
            probe = ps if len(ps) <= MAX_BELEGE else sorted(rng.sample(ps, MAX_BELEGE), key=lambda p: p["xml_id"])
            out.append({"schluessel": n, "anzahl": len(ps), "kandidaten": ps[0]["kandidaten"],
                        "belege": " ¶ ".join(beleg(p) for p in probe)})
        felder = ["schluessel", "anzahl", "kandidaten", "belege"]
    else:
        out, felder = zeilen, ["xml_id", "form", "kontext", "kandidaten"]
    n = 0
    for n, i in enumerate(range(0, len(out), BATCH), 1):
        ba.schreibe_tsv(BATCHES / f"{sigle}-{a.stufe}-{n:02d}.tsv", felder, out[i:i + BATCH])
    print(f"{sigle} {a.stufe}: {len(out)} Zeilen in {n} Batches nach {BATCHES}")


def entscheidung(res, kand, conf, begr, reviewer, lexikon, ort, typ):
    """Eine LLM-Antwort pruefen. Ein Lemma ausserhalb der Kandidaten ist nur zulaessig, wenn es in
    lexicon.xml steht, und wird auf low gesetzt und markiert."""
    if res == "abstain":
        return {"resolved": "", "decision_type": "abstain", "confidence": "", "reviewer": reviewer,
                "begruendung": begr}
    if conf not in ba.CONFIDENCE:
        raise HarterFehler(f"{ort}: confidence {conf!r}")
    if res not in kand:
        if res not in lexikon:
            raise HarterFehler(f"{ort}: {res!r} ist weder Kandidat noch in lexicon.xml")
        conf, begr = "low", AUSSERHALB + begr
    return {"resolved": res, "decision_type": typ, "confidence": conf, "reviewer": reviewer, "begruendung": begr}


def uebernehmen(buch, sigle, a):
    if not a.reviewer or not ba.RE_REVIEWER.match(a.reviewer):
        raise HarterFehler("--reviewer llm:<modell> fehlt")
    lexikon = set(ba.lade_lexikon())
    pending = {p["xml_id"]: p for p in ba.lies_tsv(tsv(sigle, "pending"), PENDING)}
    gruppen = collections.defaultdict(list)
    for p in pending.values():
        gruppen[p["norm"]].append(p)
    bulk, patch = {}, {}

    for pfad in sorted(ANTWORTEN.glob(f"{sigle}-bulk-*.tsv")):
        for i, r in enumerate(ba.lies_tsv(pfad, ["schluessel", "resolved_lemma", "confidence", "ausnahmen",
                                                 "begruendung"]), 2):
            ort, n = f"{pfad.name}:{i}", r["schluessel"]
            if n not in gruppen or gruppen[n][0]["stufe"] != "bulk" or n in bulk:
                raise HarterFehler(f"{ort}: {n!r} ist keine Bulk-Gruppe oder doppelt entschieden")
            kand = set(RE_LEMMA.findall(gruppen[n][0]["kandidaten"]))
            res, begr = r["resolved_lemma"].strip(), r["begruendung"].strip()
            if res == "SPLIT":
                e = entscheidung("abstain", kand, "", "SPLIT: je Wort entschieden", a.reviewer, lexikon, ort, "")
            else:
                if begr.startswith("SPLIT"):
                    raise HarterFehler(f"{ort}: Begruendung beginnt mit SPLIT, die Entscheidung ist {res}")
                e = entscheidung(res, kand, r["confidence"], begr, a.reviewer, lexikon, ort, "bulk-llm")
                for aus in filter(None, (x.strip() for x in r["ausnahmen"].split(";"))):
                    xid, _, lid = (x.strip() for x in aus.partition("="))
                    if xid not in pending or pending[xid]["norm"] != n or xid in patch:
                        raise HarterFehler(f"{ort}: Ausnahme {xid!r} gehoert nicht zu {n!r} oder ist doppelt")
                    patch[xid] = {"xml_id": xid, "form": pending[xid]["form"], "quelle": "bulk-ausnahme",
                                  **entscheidung(lid, kand, r["confidence"], "Ausnahme zur Bulk-Entscheidung",
                                                 a.reviewer, lexikon, f"{ort} {xid}", "instance-llm")}
            bulk[n] = {"schluessel": n, "anzahl": len(gruppen[n]), **e}
    split = {n for n, b in bulk.items() if b["begruendung"].startswith("SPLIT")}

    for quelle in ("instance", "split"):
        for pfad in sorted(ANTWORTEN.glob(f"{sigle}-{quelle}-*.tsv")):
            for i, r in enumerate(ba.lies_tsv(pfad, ["xml_id", "resolved_lemma", "confidence",
                                                     "begruendung"]), 2):
                ort, xid = f"{pfad.name}:{i}", r["xml_id"]
                p = pending.get(xid)
                if p is None or xid in patch or not (p["stufe"] == "instance" if quelle == "instance"
                                                     else p["norm"] in split):
                    raise HarterFehler(f"{ort}: {xid!r} unbekannt, doppelt oder nicht Stufe {quelle}")
                patch[xid] = {"xml_id": xid, "form": p["form"], "quelle": quelle, **entscheidung(
                    r["resolved_lemma"].strip(), set(RE_LEMMA.findall(p["kandidaten"])), r["confidence"],
                    r["begruendung"].strip(), a.reviewer, lexikon, ort, "instance-llm")}

    offen = {"bulk": [n for n, ps in gruppen.items() if ps[0]["stufe"] == "bulk" and n not in bulk],
             "instance": [x for x, p in pending.items() if p["stufe"] == "instance" and x not in patch],
             "split": [x for x, p in pending.items() if p["norm"] in split and x not in patch]}
    ba.schreibe_tsv(tsv(sigle, "bulk"), BULK, sorted(bulk.values(), key=lambda b: (-b["anzahl"], b["schluessel"])))
    ba.schreibe_tsv(tsv(sigle, "patch"), PATCH, sorted(patch.values(), key=lambda p: p["xml_id"]))
    q = collections.Counter(p["quelle"] for p in patch.values())
    print(f"{sigle}: {len(bulk)} Formen entschieden, davon SPLIT {len(split)}, abstain "
          f"{sum(1 for b in bulk.values() if b['decision_type'] == 'abstain') - len(split)}; "
          f"{len(patch)} Woerter einzeln (" + ", ".join(f"{k} {v}" for k, v in sorted(q.items())) + ")")
    print("  noch offen: " + ", ".join(f"{k} {len(v)}" for k, v in offen.items()))
    for k in ("bulk", "instance"):
        if offen[k]:
            raise HarterFehler(f"{k}: {len(offen[k])} ohne Entscheidung, z.B. {offen[k][:3]}")


def apply(buch, sigle, a):
    pending = ba.lies_tsv(tsv(sigle, "pending"), PENDING)
    bulk = {b["schluessel"]: b for b in ba.lies_tsv(tsv(sigle, "bulk"), BULK)}
    patch = {p["xml_id"]: p for p in ba.lies_tsv(tsv(sigle, "patch"), PATCH)}
    if set(patch) - {p["xml_id"] for p in pending}:
        raise HarterFehler("Patch-Zeilen ohne Wort in der Pending-TSV")
    ziel, z = {}, collections.Counter()
    for p in pending:
        e = patch.get(p["xml_id"]) or (bulk.get(p["norm"]) if p["stufe"] == "bulk" else None)
        if e is None:
            if p["stufe"] != "hapax":
                raise HarterFehler(f"{p['xml_id']}: Stufe {p['stufe']} ohne Entscheidung")
            z["hapax offen"] += 1
            continue
        if e["begruendung"].startswith("SPLIT"):
            raise HarterFehler(f"{p['xml_id']}: SPLIT-Gruppe {p['norm']!r} ohne Entscheidung am Wort")
        ba.pruefe_entscheidung(e, p["xml_id"])
        p.update(resolved_lemma=e["resolved"], **{k: e[k] for k in PENDING[8:]})
        z[e["decision_type"]] += 1
        if e["resolved"]:
            ziel[p["xml_id"]] = f"lexicon.xml#{e['resolved']}"
    baum = ba.lies(tei(sigle))
    je_id = {w.get(ba.XML_ID): w for w in baum.getroot().iter(ba.T + "w")}
    for xid, ref in ziel.items():
        w = je_id[xid]
        if w.get("lemmaRef") not in (None, ref):
            raise HarterFehler(f"{xid}: @lemmaRef {w.get('lemmaRef')} != {ref}")
        w.set("lemmaRef", ref)
    if not a.trocken:
        ba.schreibe(baum, tei(sigle))
        ba.schreibe_tsv(tsv(sigle, "pending"), PENDING, pending)
    gesamt = sum(1 for w in je_id.values() if w.get("lemmaRef"))
    print(f"{sigle}: {len(ziel)} von {len(pending)} mehrdeutigen Woertern gesetzt ("
          + ", ".join(f"{k} {v}" for k, v in sorted(z.items())) + ")")
    print(f"  @lemmaRef gesamt: {ba.prozent(gesamt, len(je_id))}")


def messen(buch, sigle, a):
    """Vergleich mit den Lemmata der Parallele an allen formgleich ausgerichteten Woertern."""
    if buch not in GOLD:
        raise HarterFehler(f"messen: keine lemmatisierte Parallele fuer {buch}")
    gold_tok = ba.tokens(ba.lies(REPO / "tei" / f"{GOLD[buch]}.tei.xml"))
    tok = ba.tokens(ba.lies(tei(sigle)))
    pending = {p["xml_id"]: p for p in ba.lies_tsv(tsv(sigle, "pending"), PENDING)}
    lexikon = ba.lade_lexikon()
    sm = difflib.SequenceMatcher(None, [t["form"].lower() for t in gold_tok],
                                 [t["form"].lower() for t in tok], autojunk=False)
    z, abw = collections.Counter(), collections.defaultdict(list)
    for op, i1, i2, j1, _ in sm.get_opcodes():
        if op != "equal":
            continue
        for k in range(i2 - i1):
            gold = {r.split("#")[-1] for r in (gold_tok[i1 + k]["w"].get("lemmaRef") or "").split()}
            if not gold:
                continue
            t = tok[j1 + k]
            ist = (t["w"].get("lemmaRef") or "").split("#")[-1]
            p = pending.get(t["id"])
            art = (p["decision_type"] or p["stufe"]) if p else ("auto" if ist else "ohne Treffer")
            conf = p["confidence"] if p and ist else ""
            urteil = "offen" if not ist else ("gleich" if ist in gold else "anders")
            for schl in ((art, ""), (art, conf), ("alle", "")) if conf else ((art, ""), ("alle", "")):
                z[schl + (urteil,)] += 1
            if urteil == "anders":
                g = sorted(gold)
                abw[(ba.norm(t["form"]), ist, " ".join(g), art)].append(t)
    ba.schreibe_tsv(PHASE1 / f"{sigle}.lemma-abweichungen-{GOLD[buch]}.tsv",
                    ["form", "anzahl", "hier", "parallele", "art", "beispiel_xml_id", "beispiel_kontext"],
                    [{"form": f, "anzahl": len(ts), "hier": ba.lemma_label(ist, lexikon),
                      "parallele": " | ".join(ba.lemma_label(g, lexikon) for g in gold.split()), "art": art,
                      "beispiel_xml_id": ts[0]["id"], "beispiel_kontext": ts[0]["kontext"]}
                     for (f, ist, gold, art), ts in sorted(abw.items(), key=lambda x: (-len(x[1]), x[0]))])
    n = sum(v for (art, conf, _), v in z.items() if art == "alle")
    print(f"{sigle} gegen {GOLD[buch]}: {n} Woerter formgleich und dort lemmatisiert")
    for art, conf in sorted({(x, y) for x, y, _ in z}, key=lambda s: (s[0] == "alle", s)):
        g, u, o = (z[(art, conf, x)] for x in ("gleich", "anders", "offen"))
        print(f"  {(art + ' ' + conf).strip():22} {g + u + o:5} Woerter: gleich {ba.prozent(g, g + u)} der "
              f"lemmatisierten, anders {u}, ohne Lemma {o}")
    print(f"  Abweichungen: {sum(len(t) for t in abw.values())} Woerter in {len(abw)} Zeilen")


SCHRITTE = {"assign": assign, "batches": batches, "uebernehmen": uebernehmen, "apply": apply, "messen": messen}


def main():
    ausgabe_utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("schritt", choices=list(SCHRITTE))
    ap.add_argument("--buch", choices=list(BUECHER), required=True)
    ap.add_argument("--stufe", choices=["bulk", "instance", "split"], default="bulk", help="nur batches")
    ap.add_argument("--reviewer", help="nur uebernehmen: llm:<modell>")
    ap.add_argument("--trocken", action="store_true", help="assign, apply: nichts schreiben")
    a = ap.parse_args()
    SCHRITTE[a.schritt](a.buch, BUECHER[a.buch], a)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except HarterFehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
