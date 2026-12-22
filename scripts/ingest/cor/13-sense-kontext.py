#!/usr/bin/env python3
"""13-sense-kontext.py: @ana (Bedeutung) fuer die mehrdeutigen Woerter der CoReMA-Buecher, am Kontext, #139.

12-sense.py setzt die Bedeutung, wo das Lemma genau eine hat. Hier geht es um die uebrigen: ein Sprachmodell
entscheidet je Lemma, sieht dabei aber alle Stellen des Buchs, nicht eine Auswahl. Schritte, je Buch:

  batches      Arbeitsdateien nach temp/cor-batches/ (gitignoriert), je Lemma eine Zeile mit den Bedeutungen und
               allen offenen Stellen, durchnummeriert. k= nennt, wie oft die aelteren Kochbuecher des Korpus (auch
               GSP) die Bedeutung an diesem Lemma tragen: ein Hinweis, keine Entscheidung. m11= zaehlt dasselbe in
               COR_M11, das als erstes Buch entschieden ist (fehlt bei M11 selbst)
  uebernehmen  Antworten aus temp/cor-entscheidungen/ pruefen -> ingest/cor/phase3/<SIGLE>.sense.tsv, eine Zeile je
               Wort. Ohne vollstaendige Antworten wird nichts geschrieben
  apply        die Tabelle als @ana ins TEI, vorher ueberschrieben mit <SIGLE>.sense-korrektur.tsv (je xml:id, mit
               dem Lemma, das danach gilt). Abstain und low bleiben ohne @ana: was unsicher ist, steht nur in der
               Tabelle. Ein Wort mit anderem Lemma oder anderem schon gesetzten @ana ist ein harter Fehler. Ein
               zweiter Lauf aendert nichts. Traegt aenderung() in die revisionDesc ein

Die Antworten zaehlen Stellen durch. Aendert eine Korrektur Lemmata, verschieben sich die Nummern, deshalb verweigert
uebernehmen, sobald es eine Korrekturdatei gibt.

Antwort je Lemma: eine Bedeutung fuer alle Stellen, dazu Ausnahmen als "3,7-9=<sense>:<confidence>; ...", statt
einer Bedeutung auch abstain. Anleitung: anleitungen/ANLEITUNG-sense.md. Nach apply laufen dieselben Folgeschritte
wie nach 12-sense.py (dort im Docstring).

Aufruf: python -P -E scripts/ingest/cor/13-sense-kontext.py <schritt> --buch m11 [--reviewer llm:<modell>]
"""
import argparse
import collections
import importlib.util
import re
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sense", HIER / "12-sense.py")
sense = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sense)
lem, ba, cor = sense.lem, sense.ba, sense.cor
sys.path.insert(0, str(HIER.parents[1]))
from corpus_files import corpus_files, tei_header  # noqa: E402

PHASE3 = lem.INGEST / "phase3"
KOCHBUCH = "genre_dd3d7dd7"
VORBILD = "COR_M11"
KONTEXT = 9
WOERTER = 300  # je Batch, ein Lemma wird nicht geteilt
RE_AUSNAHME = re.compile(r"^([\d,\- ]+)=([^:\s]+)(?::(high|medium|low))?$")
EINGABE = ["lemma_id", "lemma", "anzahl", "bedeutungen", "stellen"]
ANTWORT = ["lemma_id", "resolved_sense", "confidence", "ausnahmen", "begruendung"]
FELDER = ["xml_id", "form", "lemma_id", "lemma", "kontext", "resolved", "decision_type", "confidence", "reviewer",
          "begruendung"]
MODELLE = {"COR_BS1": "Claude Sonnet 5.5, Claude Opus 5.5, Claude Opus 5.6", "COR_GR1": "Claude Sonnet 5.5, Claude Opus 5.6"}  # sonst die ersten beiden
AENDERUNG = ("2026-12-21", "Bedeutungen (ana) am Kontext bestimmt, wo das Lemma in lexicon.xml mehrere hat, mit Sprachmodellen "
                           "({modelle}), noch nicht von Menschen geprüft. Unsichere Wörter sind "
                           "offen: ingest/cor/phase3/ (#139, scripts/ingest/cor/13-sense-kontext.py).")
KORREKTUR = ["xml_id", "lemma_id", "resolved", "confidence", "reviewer", "begruendung"]


def aenderung(sigle):
    return AENDERUNG[0], AENDERUNG[1].format(modelle=MODELLE.get(sigle, "Claude Sonnet 5.5, Claude Opus 5.5"))


def tabelle(sigle, was="sense"):
    return PHASE3 / f"{sigle}.{was}.tsv"


def offene(baum, lexikon, mit_ana=False):
    """Lemma -> Woerter mit mehreren moeglichen Bedeutungen, in Textreihenfolge. mit_ana nimmt auch die schon
    entschiedenen mit: danach bleibt uebernehmen wiederholbar, wenn apply gelaufen ist."""
    out = collections.defaultdict(list)
    ba.KONTEXT = KONTEXT
    for t in ba.tokens(baum):
        lid = (t["w"].get("lemmaRef") or "").split("#")[-1]
        if lid and len(lexikon[lid]["senses"]) > 1 and (mit_ana or not t["w"].get("ana")):
            out[lid].append(t)
    return dict(sorted(out.items(), key=lambda x: (-len(x[1]), x[0])))


def belege_kochbuecher():
    """Bedeutung -> Zahl der Woerter in den aelteren Kochbuechern (Gattung im Header, ohne die vier Pilotbuecher)."""
    z, siglen = collections.Counter(), []
    for pfad in corpus_files(mit_ersetzten=True):
        sigle = pfad.name.removesuffix(".tei.xml")
        if sigle in lem.PILOT or not any(KOCHBUCH in (v or "") for e in tei_header(pfad).iter() for v in e.attrib.values()):
            continue
        siglen.append(sigle)
        for w in ba.lies(pfad).getroot().iter(ba.T + "w"):
            for ref in (w.get("ana") or "").split():
                z[ref.split("#")[-1]] += 1
    return z, siglen


def belege_vorbild():
    return collections.Counter(ref.split("#")[-1] for w in ba.lies(lem.tei(VORBILD)).getroot().iter(ba.T + "w")
                               for ref in (w.get("ana") or "").split())


def batches(sigle, a):
    lexikon = ba.lade_lexikon()
    konzepte = {k: re.sub(r" \([^()]*\)$", "", v) for k, v in ba.lade_konzepte().items()}
    k, siglen = belege_kochbuecher()
    m11 = belege_vorbild() if sigle != VORBILD else None
    pakete, voll = [[]], 0
    for lid, ts in offene(ba.lies(lem.tei(sigle)), lexikon).items():
        if voll and voll + len(ts) > WOERTER:
            pakete.append([])
            voll = 0
        voll += len(ts)
        pakete[-1].append({
            "lemma_id": lid, "lemma": f"{lexikon[lid]['orth']} [{'/'.join(lexikon[lid]['pos'])}]", "anzahl": len(ts),
            "bedeutungen": " | ".join(
                f"{s['id']} k={k[s['id']]}{'' if m11 is None else f' m11={m11[s['id']]}'} :: " + ("; ".join(konzepte.get(c, c) for c in s["konzepte"]) or "(ohne Konzept)")
                for s in lexikon[lid]["senses"]),
            "stellen": " ¶ ".join(f"{i}: {t['kontext']}" for i, t in enumerate(ts, 1))})
    for alt in lem.BATCHES.glob(f"{sigle}-sense-*.tsv"):
        alt.unlink()
    for i, p in enumerate(pakete, 1):
        ba.schreibe_tsv(lem.BATCHES / f"{sigle}-sense-{i:02d}.tsv", EINGABE, p)
        print(f"{sigle}-sense-{i:02d}.tsv: {len(p)} Lemmata, {sum(r['anzahl'] for r in p)} Woerter")
    print(f"k= aus {len(siglen)} Kochbuechern: {' '.join(siglen)}")


def nummern(text, n, ort):
    out = []
    for teil in filter(None, (x.strip() for x in text.split(","))):
        a, _, b = teil.partition("-")
        try:
            von, bis = int(a), int(b or a)
        except ValueError:
            raise lem.HarterFehler(f"{ort}: Nummer {teil!r}") from None
        if not 1 <= von <= bis <= n:
            raise lem.HarterFehler(f"{ort}: {teil!r} liegt nicht in 1 bis {n}")
        out += range(von, bis + 1)
    if not out:
        raise lem.HarterFehler(f"{ort}: Ausnahme ohne Nummer")
    return out


def entscheide(r, ts, senses, reviewer, ort):
    """Eine Antwortzeile -> je Wort (resolved, confidence)."""
    def pruefe(res, conf):
        if res == "abstain":
            return "", ""
        if res not in senses:
            raise lem.HarterFehler(f"{ort}: {res!r} ist keine Bedeutung dieses Lemmas")
        if conf not in ba.CONFIDENCE:
            raise lem.HarterFehler(f"{ort}: confidence {conf!r}")
        return res, conf
    je = [pruefe(r["resolved_sense"].strip(), r["confidence"].strip())] * len(ts)
    gesehen = set()
    for aus in filter(None, (x.strip() for x in r["ausnahmen"].split(";"))):
        m = RE_AUSNAHME.match(aus)
        if not m:
            raise lem.HarterFehler(f"{ort}: Ausnahme {aus!r} nicht lesbar")
        for i in nummern(m[1], len(ts), ort):
            if i in gesehen:
                raise lem.HarterFehler(f"{ort}: Stelle {i} doppelt")
            gesehen.add(i)
            je[i - 1] = pruefe(m[2], m[3] or r["confidence"].strip())
    return [{"resolved": res, "confidence": conf, "decision_type": "instance-llm" if res else "abstain",
             "reviewer": reviewer, "begruendung": r["begruendung"].strip()} for res, conf in je]


def uebernehmen(sigle, a):
    if not a.reviewer or not ba.RE_REVIEWER.match(a.reviewer):
        raise lem.HarterFehler("--reviewer llm:<modell> fehlt")
    if tabelle(sigle, "sense-korrektur").is_file():
        raise lem.HarterFehler(f"{tabelle(sigle, 'sense-korrektur').name} gibt es schon, die Nummern der Antworten koennen "
                               "verschoben sein")
    lexikon = ba.lade_lexikon()
    gruppen, zeilen, fertig = offene(ba.lies(lem.tei(sigle)), lexikon, mit_ana=True), [], set()
    for pfad in sorted(lem.ANTWORTEN.glob(f"{sigle}-sense-*.tsv")):
        for i, r in enumerate(ba.lies_tsv(pfad, ANTWORT), 2):
            ort, lid = f"{pfad.name}:{i}", r["lemma_id"]
            if None in r.values() or None in r:
                raise lem.HarterFehler(f"{ort}: falsche Spaltenzahl")
            if lid not in gruppen or lid in fertig:
                raise lem.HarterFehler(f"{ort}: {lid!r} ist nicht offen oder doppelt")
            fertig.add(lid)
            ids = {s["id"] for s in lexikon[lid]["senses"]}
            for t, e in zip(gruppen[lid], entscheide(r, gruppen[lid], ids, a.reviewer, ort), strict=True):
                zeilen.append({"xml_id": t["id"], "form": t["form"], "lemma_id": lid, "lemma": lexikon[lid]["orth"],
                               "kontext": t["kontext"], **e})
    if set(gruppen) - fertig:
        raise lem.HarterFehler(f"{len(set(gruppen) - fertig)} von {len(gruppen)} Lemmata ohne Antwort, "
                               f"z.B. {sorted(set(gruppen) - fertig)[:3]}")
    ba.schreibe_tsv(tabelle(sigle), FELDER, zeilen)
    z = collections.Counter(r["confidence"] or "abstain" for r in zeilen)
    print(f"{sigle}: {len(zeilen)} Woerter in {len(fertig)} Lemmata entschieden: "
          + ", ".join(f"{n} {ba.prozent(z[n], len(zeilen))}" for n in ("high", "medium", "low", "abstain")))


def korrigiert(sigle):
    """Die Tabelle, ueberschrieben mit der Korrekturdatei, dazu die Zahl der Korrekturen."""
    zeilen, pfad, korr = ba.lies_tsv(tabelle(sigle), FELDER), tabelle(sigle, "sense-korrektur"), {}
    for i, r in enumerate(ba.lies_tsv(pfad, KORREKTUR) if pfad.is_file() else [], 2):
        if r["xml_id"] in korr:
            raise lem.HarterFehler(f"{pfad.name}:{i}: {r['xml_id']} doppelt")
        korr[r["xml_id"]] = {**r, "decision_type": "instance-llm" if r["resolved"] else "abstain"}
    if set(korr) - {r["xml_id"] for r in zeilen}:
        raise lem.HarterFehler(f"{pfad.name}: {sorted(set(korr) - {r['xml_id'] for r in zeilen})[:3]} stehen nicht in der "
                               "Tabelle")
    return [{**r, **korr.get(r["xml_id"], {})} for r in zeilen], len(korr)


def apply(sigle, a):
    lexikon, baum, z = ba.lade_lexikon(), ba.lies(lem.tei(sigle)), collections.Counter()
    ws = {w.get(ba.XML_ID): w for w in baum.getroot().iter(ba.T + "w")}
    zeilen, n_korr = korrigiert(sigle)
    for i, r in enumerate(zeilen, 2):
        ort, w = f"{tabelle(sigle).name}:{i}", ws.get(r["xml_id"])
        if w is None or w.get("lemmaRef") != f"lexicon.xml#{r['lemma_id']}":
            raise lem.HarterFehler(f"{ort}: {r['xml_id']} fehlt oder traegt nicht mehr {r['lemma_id']}")
        ba.pruefe_entscheidung(r, ort)
        if not r["resolved"] or r["confidence"] == "low":
            z["low" if r["resolved"] else "abstain"] += 1
            if w.get("ana"):
                raise lem.HarterFehler(f"{ort}: {r['xml_id']} ist unentschieden, traegt aber @ana {w.get('ana')}")
            continue
        if r["resolved"] not in {s["id"] for s in lexikon[r["lemma_id"]]["senses"]}:
            raise lem.HarterFehler(f"{ort}: {r['resolved']} gehoert nicht zu {r['lemma_id']}")
        ziel = f"lexicon.xml#{r['resolved']}"
        if w.get("ana") not in (None, ziel):
            raise lem.HarterFehler(f"{ort}: @ana {w.get('ana')} steht schon, Tabelle sagt {ziel}")
        z["schon" if w.get("ana") else "neu"] += 1
        w.set("ana", ziel)
    cor.setze_aenderungen(baum, [aenderung(sigle)])
    ba.schreibe(baum, lem.tei(sigle))
    print(f"{sigle}: {z['neu'] + z['schon']} von {sum(z.values())} Woertern der Tabelle mit @ana, neu {z['neu']}, "
          f"abstain {z['abstain']}, low {z['low']}; korrigiert {n_korr}")


SCHRITTE = {"batches": batches, "uebernehmen": uebernehmen, "apply": apply}


def main():
    lem.ausgabe_utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("schritt", choices=SCHRITTE)
    ap.add_argument("--buch", choices=list(lem.BUECHER), required=True)
    ap.add_argument("--reviewer", help="llm:<modell>, nur bei uebernehmen")
    a = ap.parse_args()
    SCHRITTE[a.schritt](lem.BUECHER[a.buch], a)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except lem.HarterFehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
