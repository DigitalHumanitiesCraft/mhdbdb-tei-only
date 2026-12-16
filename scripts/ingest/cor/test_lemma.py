#!/usr/bin/env python3
"""test_lemma.py: Mini-Fixtures fuer 10-lemma.py und die Ueberschreibsperre in 01 (#139).

Das Skript laeuft gegen einen Temp-Ordner mit erfundenem Nachschlagewerk, Lexikon und Text.
Aufruf: python -P -E scripts/ingest/cor/test_lemma.py
"""
import argparse
import contextlib
import importlib.util
import io
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent


def lade(name, datei):
    spec = importlib.util.spec_from_file_location(name, HIER / datei)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


lem = lade("lem", "10-lemma.py")
conv = lade("conv", "01-convert-corema-to-mhdbdb.py")
ba = lem.ba
NS = 'xmlns="http://www.tei-c.org/ns/1.0"'

# form -> {lemma: Belege im ganzen Korpus}, darin GSP: muos/lemma_2 3x, hecht/lemma_4 1x
VARIANTEN = {"muos": {"lemma_1": 5, "lemma_2": 3}, "hecht": {"lemma_4": 1}, "nim": {"lemma_3": 9},
             "in": {"lemma_5": 4, "lemma_6": 2}, "snit": {"lemma_7": 1, "lemma_8": 1},
             "lauch": {"lemma_7": 1, "lemma_8": 1}}


def text(worte, refs=None):
    refs = refs or {}
    ws = "".join(f'<w xml:id="x_{i}"' + (f' lemmaRef="lexicon.xml#{refs[i]}"' if i in refs else "") + f">{w}</w>"
                 for i, w in enumerate(worte.split(), 1))
    return f"<TEI {NS}><text><body><div><head>{ws}</head></div></body></text></TEI>"


@contextlib.contextmanager
def umgebung(worte, gsp="muos muos muos hecht", gsp_refs=None):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "tei").mkdir()
        (d / "cor").mkdir()
        (d / "tei" / "GSP.tei.xml").write_text(
            text(gsp, gsp_refs or {1: "lemma_2", 2: "lemma_2", 3: "lemma_2", 4: "lemma_4"}), encoding="utf-8")
        (d / "tei" / "DES2.tei.xml").write_text(text("nim"), encoding="utf-8")
        (d / "cor" / "COR_M11.tei.xml").write_text(text(worte), encoding="utf-8")
        lem.REPO, lem.INGEST, lem.PHASE1 = d, d / "cor", d / "cor" / "phase1"
        lem.BATCHES, lem.ANTWORTEN = d / "batches", d / "antworten"
        lem.ANTWORTEN.mkdir()
        ba.lade_varianten = lambda: ({n: dict(c) for n, c in VARIANTEN.items()}, {})
        ba.lade_lexikon = lambda: {f"lemma_{i}": {"orth": f"l{i}", "pos": ["NOM"], "senses": []}
                                   for i in list(range(1, 10)) + [13826]}
        ba.lade_konzepte = dict
        yield d


def schritt(name, **kw):
    a = argparse.Namespace(**{"trocken": False, "stufe": "bulk", "reviewer": "llm:test", **kw})
    aus = io.StringIO()
    with contextlib.redirect_stdout(aus):
        lem.SCHRITTE[name]("m11", "COR_M11", a)
    return aus.getvalue()


def fehler(name, **kw):
    try:
        schritt(name, **kw)
    except lem.HarterFehler as e:
        return str(e)
    raise AssertionError(f"{name}: harter Fehler erwartet")


def refs(d):
    return {w.get(ba.XML_ID): w.get("lemmaRef", "").split("#")[-1]
            for w in ba.lies(d / "cor" / "COR_M11.tei.xml").getroot().iter(ba.T + "w")}


def antwort(d, datei, kopf, *zeilen):
    (d / "antworten" / datei).write_text("\n".join("\t".join(z) for z in (kopf,) + zeilen) + "\n", encoding="utf-8")


K_BULK = ("schluessel", "resolved_lemma", "confidence", "ausnahmen", "begruendung")
K_INST = ("xml_id", "resolved_lemma", "confidence", "begruendung")


def test_ausschluss_nimmt_die_loesungen_heraus():
    with umgebung("nim muos hecht IX"):
        lex, weg = lem.nachschlagewerk(("GSP", "DES2"))
        assert weg == 2 and lex["muos"] == {"lemma_1": 5} and "hecht" not in lex, lex
        assert lem.nachschlagewerk(())[0]["muos"] == {"lemma_1": 5, "lemma_2": 3}
    with umgebung("nim") as d:
        schritt("assign")
        assert refs(d) == {"x_1": "lemma_3"}


def test_ausschluss_teilweise_belegt():
    with umgebung("in", gsp="in", gsp_refs={1: "lemma_5"}):
        assert lem.nachschlagewerk(("GSP",))[0]["in"] == {"lemma_5": 3, "lemma_6": 2}
    with umgebung("in", gsp="in in in", gsp_refs={1: "lemma_6", 2: "lemma_6", 3: "lemma_6"}):
        assert "variants.xml ist nicht auf dem Stand" in fehler("assign")


def test_assign_teilt_ein():
    with umgebung("nim muos hecht IX in in in snit snit lauch") as d:
        schritt("assign")
        assert refs(d) == {"x_1": "lemma_3", "x_2": "lemma_1", "x_3": "", "x_4": "lemma_13826", "x_5": "",
                           "x_6": "", "x_7": "", "x_8": "", "x_9": "", "x_10": ""}
        stufen = {p["norm"]: p["stufe"] for p in ba.lies_tsv(lem.tsv("COR_M11", "pending"), lem.PENDING)}
        assert stufen == {"in": "bulk", "snit": "instance", "lauch": "hapax"}
        assert [u["norm"] for u in ba.lies_tsv(lem.tsv("COR_M11", "unmatched"))] == ["hecht"]


def test_entscheidungen_bis_ins_tei():
    with umgebung("nim in in in snit snit lauch") as d:
        schritt("assign")
        antwort(d, "COR_M11-bulk-01.tsv", K_BULK, ("in", "lemma_5", "high", "x_3=lemma_6; x_4=abstain", "Praeposition"))
        antwort(d, "COR_M11-instance-01.tsv", K_INST, ("x_5", "lemma_7", "high", "a"), ("x_6", "lemma_9", "high", "b"))
        schritt("uebernehmen")
        patch = {p["xml_id"]: p for p in ba.lies_tsv(lem.tsv("COR_M11", "patch"), lem.PATCH)}
        assert patch["x_6"]["confidence"] == "low" and patch["x_6"]["begruendung"].startswith(lem.AUSSERHALB)
        schritt("apply")
        soll = {"x_1": "lemma_3", "x_2": "lemma_5", "x_3": "lemma_6", "x_4": "", "x_5": "lemma_7",
                "x_6": "lemma_9", "x_7": ""}
        assert refs(d) == soll, refs(d)
        schritt("assign")
        schritt("apply")
        assert refs(d) == soll, "zweiter Lauf aendert nichts"


def test_split():
    with umgebung("in in in") as d:
        schritt("assign")
        antwort(d, "COR_M11-bulk-01.tsv", K_BULK, ("in", "SPLIT", "", "", ""))
        schritt("uebernehmen")
        assert "ohne Entscheidung am Wort" in fehler("apply")
        antwort(d, "COR_M11-split-01.tsv", K_INST, ("x_1", "lemma_5", "high", "a"), ("x_2", "lemma_6", "low", "b"),
                ("x_3", "abstain", "", "c"))
        schritt("uebernehmen")
        schritt("apply")
        assert refs(d) == {"x_1": "lemma_5", "x_2": "lemma_6", "x_3": ""}


def test_schlechte_antworten():
    for zeile, erwartet in [
            (("in", "lemma_99", "high", "", ""), "weder Kandidat noch in lexicon.xml"),
            (("in", "lemma_5", "sicher", "", ""), "confidence"),
            (("muos", "lemma_5", "high", "", ""), "keine Bulk-Gruppe"),
            (("in", "lemma_5", "high", "x_1=lemma_6", ""), "Ausnahme 'x_1' gehoert nicht zu"),
            (("in", "lemma_5", "high", "", "SPLIT waere moeglich"), "Begruendung beginnt mit SPLIT")]:
        with umgebung("nim in in in") as d:
            schritt("assign")
            antwort(d, "COR_M11-bulk-01.tsv", K_BULK, zeile)
            assert erwartet in fehler("uebernehmen"), erwartet
    with umgebung("in in in snit snit") as d:
        schritt("assign")
        antwort(d, "COR_M11-bulk-01.tsv", K_BULK, ("in", "lemma_5", "high", "", ""))
        assert "instance: 2 ohne Entscheidung" in fehler("uebernehmen")


def test_messen():
    with umgebung("nim nim hecht in", gsp="nim nim hecht in",
                  gsp_refs={1: "lemma_3", 2: "lemma_9", 3: "lemma_4"}) as d:
        schritt("assign")
        aus = schritt("messen")
        assert "3 Woerter formgleich und dort lemmatisiert" in aus, aus
        assert "gleich 1/2 (50.0 %) der lemmatisierten, anders 1, ohne Lemma 1" in aus, aus
        abw = ba.lies_tsv(d / "cor" / "phase1" / "COR_M11.lemma-abweichungen-GSP.tsv")
        assert [(r["form"], r["art"], r["beispiel_xml_id"]) for r in abw] == [("nim", "auto", "x_2")]


def test_sperre_in_01():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        conv.sperre(["m11"], d, False)
        (d / "COR_M11.tei.xml").write_text(text("nim"), encoding="utf-8")
        conv.sperre(["m11"], d, False)
        (d / "COR_M11.tei.xml").write_text(text("nim", {1: "lemma_3"}), encoding="utf-8")
        conv.sperre(["bs1", "m11"], d, True)
        conv.sperre(["bs1"], d, False)
        try:
            conv.sperre(["bs1", "m11"], d, False)
        except conv.HarterFehler as e:
            assert "COR_M11" in str(e)
        else:
            raise AssertionError("annotierte Datei: harter Fehler erwartet")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    echt = (lem.REPO, lem.INGEST, lem.PHASE1, lem.BATCHES, lem.ANTWORTEN)
    n = 0
    for name, f in sorted(globals().items()):
        if name.startswith("test_") and callable(f):
            f()
            n += 1
            print(f"ok {name}")
    lem.REPO, lem.INGEST, lem.PHASE1, lem.BATCHES, lem.ANTWORTEN = echt
    print(f"VERDICT: {n} Tests gruen")


if __name__ == "__main__":
    main()
