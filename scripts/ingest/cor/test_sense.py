#!/usr/bin/env python3
"""test_sense.py: Mini-Fixtures fuer 13-sense-kontext.py (#139), gegen einen Temp-Ordner mit erfundenem Lexikon.

Aufruf: python -P -E scripts/ingest/cor/test_sense.py
"""
import argparse
import collections
import contextlib
import importlib.util
import io
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("kon", HIER / "13-sense-kontext.py")
kon = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kon)
lem, ba = kon.lem, kon.ba
NS = 'xmlns="http://www.tei-c.org/ns/1.0"'
REV = "<teiHeader><revisionDesc>\n  <change>alt</change>\n</revisionDesc></teiHeader>"
KOPF = "\t".join(kon.ANTWORT)
SIGLE = "COR_M11"
# lemma_1 hat zwei Bedeutungen, lemma_2 drei, lemma_3 eine
SENSES = {"lemma_1": ["s11", "s12"], "lemma_2": ["s21", "s22", "s23"], "lemma_3": ["s31"]}
WOERTER = [("nim", "lemma_1", None), ("saltz", "lemma_3", "s31"), ("nim", "lemma_1", None), ("vnd", "lemma_2", None),
           ("xx", None, None), ("nim", "lemma_1", None), ("nim", "lemma_1", None)]


@contextlib.contextmanager
def umgebung():
    ws = "".join(f'<w xml:id="x_{i}"' + (f' lemmaRef="lexicon.xml#{lid}"' if lid else "")
                 + (f' ana="lexicon.xml#{ana}"' if ana else "") + f">{f}</w>" for i, (f, lid, ana) in enumerate(WOERTER, 1))
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "tei").mkdir()
        (d / "antworten").mkdir()
        (d / "tei" / f"{SIGLE}.tei.xml").write_text(f"<TEI {NS}>{REV}<text><body><p>{ws}</p></body></text></TEI>", encoding="utf-8")
        lem.REPO, lem.BATCHES, lem.ANTWORTEN, kon.PHASE3 = d, d / "batches", d / "antworten", d / "phase3"
        ba.lade_lexikon = lambda: {lid: {"orth": lid, "pos": ["VRB"], "senses": [{"id": s, "konzepte": ["c1"]} for s in ss]}
                                   for lid, ss in SENSES.items()}
        ba.lade_konzepte = lambda: {"c1": "Zeit (Time)"}
        kon.belege_kochbuecher = lambda: (collections.Counter({"s12": 7}), ["ABS"])
        yield d


def schritt(name, reviewer="llm:test"):
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        kon.SCHRITTE[name](SIGLE, argparse.Namespace(reviewer=reviewer))
    return aus.getvalue()


def antwort(d, *zeilen):
    (d / "antworten" / f"{SIGLE}-sense-01.tsv").write_text("\n".join((KOPF, *("\t".join(z) for z in zeilen))) + "\n",
                                                           encoding="utf-8")


def fehler(name, **kw):
    try:
        schritt(name, **kw)
    except lem.HarterFehler as e:
        return str(e)
    raise AssertionError(f"{name}: harter Fehler erwartet")


def anas(d):
    return [(w.get("ana") or "").split("#")[-1] for w in ba.lies(d / "tei" / f"{SIGLE}.tei.xml").getroot().iter(ba.T + "w")]


EINS = ("lemma_1", "s11", "high", "2,4=s12:medium", "warum")
ZWEI = ("lemma_2", "s22", "medium", "", "")


def test_batches_zeigen_jede_offene_stelle():
    with umgebung():
        schritt("batches")
        z = ba.lies_tsv(lem.BATCHES / f"{SIGLE}-sense-01.tsv", kon.EINGABE)
        assert [(r["lemma_id"], r["anzahl"]) for r in z] == [("lemma_1", "4"), ("lemma_2", "1")], z
        assert z[0]["bedeutungen"] == "s11 k=0 :: Zeit | s12 k=7 :: Zeit", z[0]
        assert z[0]["stellen"].split(" ¶ ")[1] == "2: nim saltz [nim] vnd xx nim nim", z[0]


def test_batches_anderer_buecher_zeigen_m11():
    with umgebung() as d:
        antwort(d, EINS, ZWEI)
        schritt("uebernehmen")
        m11 = d / "tei" / f"{SIGLE}.tei.xml"
        (d / "tei" / "COR_W1.tei.xml").write_bytes(m11.read_bytes())
        schritt("apply")
        with contextlib.redirect_stdout(io.StringIO()):
            kon.batches("COR_W1", None)
        z = ba.lies_tsv(lem.BATCHES / "COR_W1-sense-01.tsv", kon.EINGABE)
        assert z[0]["bedeutungen"] == "s11 k=0 m11=2 :: Zeit | s12 k=7 m11=2 :: Zeit", z[0]


def test_von_der_antwort_ins_tei():
    with umgebung() as d:
        antwort(d, EINS, ZWEI)
        assert "5 Woerter in 2 Lemmata" in schritt("uebernehmen")
        erste = kon.tabelle(SIGLE).read_bytes()
        assert "neu 5, abstain 0" in schritt("apply")
        assert anas(d) == ["s11", "s31", "s12", "s22", "", "s11", "s12"], anas(d)
        assert "neu 0" in schritt("apply")
        rev = ba.lies(d / "tei" / f"{SIGLE}.tei.xml").getroot().find(f".//{ba.T}revisionDesc")
        assert [c.text for c in rev] == ["alt", kon.aenderung(SIGLE)[1]], [c.text for c in rev]
        assert "mit Sprachmodellen (Claude Sonnet 5.5, Claude Opus 5.5), noch" in rev[-1].text, rev[-1].text
        assert "Claude Opus 5.5, Claude Opus 5.6), noch" in kon.aenderung("COR_BS1")[1], kon.aenderung("COR_BS1")
        schritt("uebernehmen")  # auch nach apply noch dieselbe Tabelle
        assert kon.tabelle(SIGLE).read_bytes() == erste


def test_abstain_setzt_nichts():
    with umgebung() as d:
        antwort(d, ("lemma_1", "abstain", "", "3-4=s12:high", ""), ("lemma_2", "s22", "high", "1=abstain", ""))
        schritt("uebernehmen")
        assert "abstain 3" in schritt("apply")
        assert anas(d) == ["", "s31", "", "", "", "s12", "s12"], anas(d)


def test_low_bleibt_ohne_ana():
    with umgebung() as d:
        antwort(d, ("lemma_1", "s11", "low", "1=s12:high", ""), ZWEI)
        schritt("uebernehmen")
        assert "neu 2, abstain 0, low 3" in schritt("apply")
        assert anas(d) == ["s12", "s31", "", "s22", "", "", ""], anas(d)


def korrektur(d, *zeilen):
    (d / "phase3" / f"{SIGLE}.sense-korrektur.tsv").write_text(
        "\n".join(("\t".join(kon.KORREKTUR), *("\t".join(z) for z in zeilen))) + "\n", encoding="utf-8")


def test_korrektur_geht_vor():
    with umgebung() as d:
        antwort(d, EINS, ZWEI)
        schritt("uebernehmen")
        p = d / "tei" / f"{SIGLE}.tei.xml"
        # x_4 bekommt ein anderes Lemma, x_1 eine andere Bedeutung, x_3 keine mehr
        p.write_text(p.read_text(encoding="utf-8").replace('"x_4" lemmaRef="lexicon.xml#lemma_2"', '"x_4" lemmaRef="lexicon.xml#lemma_1"'),
                     encoding="utf-8")
        korrektur(d, ("x_4", "lemma_1", "s12", "high", "llm:test", ""), ("x_1", "lemma_1", "s12", "high", "llm:test", ""),
                  ("x_3", "lemma_1", "", "", "llm:test", ""))
        assert "korrigiert 3" in schritt("apply")
        assert anas(d) == ["s12", "s31", "", "s12", "", "s11", "s12"], anas(d)
        assert "verschoben" in fehler("uebernehmen")
        korrektur(d, ("x_2", "lemma_3", "s31", "high", "llm:test", ""))
        assert "nicht in der" in fehler("apply")
        korrektur(d, *[("x_1", "lemma_1", "s12", "high", "llm:test", "")] * 2)
        assert "doppelt" in fehler("apply")


def test_falsche_antworten_sind_harte_fehler():
    with umgebung() as d:
        for zeilen, meldung in (
                ((EINS,), "1 von 2 Lemmata ohne Antwort"),
                ((EINS, EINS, ZWEI), "nicht offen oder doppelt"),
                ((EINS, ("lemma_3", "s31", "high", "", "")), "nicht offen oder doppelt"),
                ((("lemma_1", "s21", "high", "", ""), ZWEI), "keine Bedeutung dieses Lemmas"),
                ((("lemma_1", "s11", "sicher", "", ""), ZWEI), "confidence"),
                ((("lemma_1", "s11", "high", "5=s12:low", ""), ZWEI), "nicht in 1 bis 4"),
                ((("lemma_1", "s11", "high", "1-2=s12:low; 2=abstain", ""), ZWEI), "Stelle 2 doppelt"),
                ((("lemma_1", "s11", "high", "3 ist s12", ""), ZWEI), "nicht lesbar"),
                ((("lemma_1", "s11", "high", ""), ZWEI), "Spaltenzahl")):
            antwort(d, *zeilen)
            assert meldung in fehler("uebernehmen"), meldung
            assert not kon.tabelle(SIGLE).exists()
        assert "--reviewer" in fehler("uebernehmen", reviewer=None)


def test_apply_haelt_an_wenn_sich_der_text_geaendert_hat():
    for alt, neu, meldung in ((' lemmaRef="lexicon.xml#lemma_2"', ' lemmaRef="lexicon.xml#lemma_3"', "traegt nicht mehr"),
                              (' lemmaRef="lexicon.xml#lemma_2"', ' lemmaRef="lexicon.xml#lemma_2" ana="lexicon.xml#s21"', "steht schon")):
        with umgebung() as d:
            antwort(d, EINS, ZWEI)
            schritt("uebernehmen")
            p = d / "tei" / f"{SIGLE}.tei.xml"
            p.write_text(p.read_text(encoding="utf-8").replace(alt, neu), encoding="utf-8")
            vorher = p.read_bytes()
            assert meldung in fehler("apply"), meldung
            assert p.read_bytes() == vorher


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for name, f in tests:
        f()
        print(f"ok {name}")
    print(f"VERDICT: {len(tests)} Tests gruen")


if __name__ == "__main__":
    main()
