#!/usr/bin/env python3
"""test_lemma.py: Mini-Fixtures fuer 10-lemma.py, 11-corresp.py, 12-sense.py und die Ueberschreibsperre in 01 (#139).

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


sen = lade("sen", "12-sense.py")
cor = sen.cor
sta = lade("sta", "../../update-disambig-status-493.py")
lem = cor.lem
conv = lade("conv", "01-convert-corema-to-mhdbdb.py")
ba = lem.ba
NS = 'xmlns="http://www.tei-c.org/ns/1.0"'

# form -> {lemma: Belege im ganzen Korpus}, darin GSP: muos/lemma_2 3x, hecht/lemma_4 1x
VARIANTEN = {"muos": {"lemma_1": 5, "lemma_2": 3}, "hecht": {"lemma_4": 1}, "nim": {"lemma_3": 9},
             "in": {"lemma_5": 4, "lemma_6": 2}, "snit": {"lemma_7": 1, "lemma_8": 1},
             "lauch": {"lemma_7": 1, "lemma_8": 1}, "peter": {"lemma_9": 21}}


def text(worte, refs=None, typ=True):
    """refs: {Nr.: Lemma}; mit typ=True haben diese Woerter auch einen Variantentyp, wie im Korpus."""
    refs = refs or {}
    ws = "".join(f'<w xml:id="x_{i}"' + (f' lemmaRef="lexicon.xml#{refs[i]}"' if i in refs else "")
                 + (f' corresp="variants.xml#type_{i}"' if i in refs and typ else "") + f">{w}</w>"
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
        for sigle in lem.PILOT:
            (d / "tei" / f"{sigle}.tei.xml").write_text(text(worte), encoding="utf-8")
        lem.REPO, lem.INGEST, lem.PHASE1 = d, d / "cor", d / "cor" / "phase1"
        lem.BATCHES, lem.ANTWORTEN = d / "batches", d / "antworten"
        lem.AUSSCHLUSS["m11"] = ("GSP", "DES2") + lem.PILOT  # hier steht GSP fuer einen Korpustext
        lem.ZUSATZ = {}
        lem.ANTWORTEN.mkdir()
        ba.lade_varianten = lambda: ({n: dict(c) for n, c in VARIANTEN.items()}, {})
        ba.lade_lexikon = lambda: {f"lemma_{i}": {"orth": f"l{i}", "pos": ["NOM"], "senses": []}
                                   for i in list(range(1, 10)) + [13826]}
        ba.lade_konzepte = dict
        yield d


def alle_passen(sigle, buch="m11"):
    """lemma-auto.tsv, die jeden Auto-Treffer gelten laesst: fuer Tests, in denen es nicht um ihn geht."""
    ba.schreibe_tsv(lem.tsv(sigle, "auto"), lem.AUTO, [
        {**dict.fromkeys(lem.AUTO, ""), "schluessel": n, "urteil": "passt"}
        for n in lem.auto_gruppen(sigle, lem.nachschlagewerk(lem.AUSSCHLUSS[buch])[0])])


def schritt(name, buch="m11", **kw):
    if (name, buch) == ("assign", "m11") and not lem.tsv("COR_M11", "auto").is_file():
        alle_passen("COR_M11")
    a = argparse.Namespace(**{"trocken": False, "stufe": "bulk", "reviewer": "llm:test", **kw})
    aus = io.StringIO()
    with contextlib.redirect_stdout(aus):
        lem.SCHRITTE[name](buch, lem.BUECHER[buch], a)
    return aus.getvalue()


def fehler(name, buch="m11", **kw):
    try:
        schritt(name, buch, **kw)
    except lem.HarterFehler as e:
        return str(e)
    raise AssertionError(f"{name}: harter Fehler erwartet")


def refs(d, sigle="COR_M11"):
    return {w.get(ba.XML_ID): w.get("lemmaRef", "").split("#")[-1]
            for w in ba.lies(d / "tei" / f"{sigle}.tei.xml").getroot().iter(ba.T + "w")}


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


def test_zusatz_rechnet_belege_dazu():
    """GSP zaehlt nicht mehr zum Korpus, seine Belege gehoeren aber zur Grundlage der Entscheidungen: auch die
    ohne Variantentyp, und auch fuer Formen und Lemmata, die variants.xml nicht mehr kennt."""
    with umgebung("nim", gsp="nim neu nim", gsp_refs={1: "lemma_3", 2: "lemma_9", 3: "lemma_8"}) as d:
        pfad = d / "tei" / "GSP.tei.xml"
        pfad.write_text(pfad.read_text(encoding="utf-8").replace(' corresp="variants.xml#type_2"', ""), encoding="utf-8")
        lex = lem.nachschlagewerk(lem.PILOT, ("GSP",))[0]
        assert lex["nim"] == {"lemma_3": 10, "lemma_8": 1} and lex["neu"] == {"lemma_9": 1}, lex
        assert "neu" not in lem.nachschlagewerk(lem.PILOT)[0]


def test_die_vier_buecher_bestaetigen_sich_nicht():
    """Nach dem Umzug stehen die eigenen Belege in variants.xml: sie duerfen nichts aendern."""
    eigen = {1: "lemma_3", 2: "lemma_4"}
    with umgebung("nim hecht muos") as d:
        for buch, sigle in lem.BUECHER.items():
            vorher = lem.nachschlagewerk(lem.AUSSCHLUSS[buch])[0]
            for fremd in lem.PILOT:
                (d / "tei" / f"{fremd}.tei.xml").write_text(text("nim hecht muos", eigen), encoding="utf-8")
            ba.lade_varianten = lambda: ({n: {lid: k + (4 if (n, lid) in (("nim", "lemma_3"), ("hecht", "lemma_4")) else 0)
                                              for lid, k in c.items()} for n, c in VARIANTEN.items()}, {})
            assert lem.nachschlagewerk(lem.AUSSCHLUSS[buch])[0] == vorher, sigle
            for fremd in lem.PILOT:
                (d / "tei" / f"{fremd}.tei.xml").write_text(text("nim hecht muos"), encoding="utf-8")
            ba.lade_varianten = lambda: ({n: dict(c) for n, c in VARIANTEN.items()}, {})


def test_ausschluss_zaehlt_nur_mit_typ():
    """variants.xml zaehlt ein Wort ohne @corresp nicht, also darf es auch nicht abgezogen werden."""
    with umgebung("hecht") as d:
        (d / "tei" / "COR_W1.tei.xml").write_text(text("hecht hecht", {1: "lemma_4", 2: "lemma_4"}, typ=False), encoding="utf-8")
        assert lem.nachschlagewerk(lem.AUSSCHLUSS["w1"])[0]["hecht"] == {"lemma_4": 1}


def test_neues_lemma_nimmt_den_typ_mit():
    with umgebung("nim peter") as d:
        (d / "tei" / "COR_W1.tei.xml").write_text(text("nim peter", {1: "lemma_3", 2: "lemma_9"}), encoding="utf-8")
        antwort(d, "COR_W1-auto-01.tsv", K_AUTO, ("nim", "falsch", "x VRB y", "", "a"))
        ba.lade_varianten = lambda: ({"nim": {"lemma_3": 10}, "peter": {"lemma_9": 22}}, {})
        schritt("autopruefung", "w1")
        korrektur(("nim", "lemma_5"))
        pfad = d / "tei" / "COR_W1.tei.xml"
        baum = ba.lies(pfad)
        for w, sense in zip(baum.getroot().iter(ba.T + "w"), ("lemma_3_sense_1", "lemma_9_sense_1")):
            w.set("ana", f"lexicon.xml#{sense}")
        ba.schreibe(baum, pfad)
        schritt("assign", "w1")
        ws = list(ba.lies(pfad).getroot().iter(ba.T + "w"))
        assert [(w.get("lemmaRef"), w.get("corresp"), w.get("ana")) for w in ws] == [
            ("lexicon.xml#lemma_5", None, None),
            ("lexicon.xml#lemma_9", "variants.xml#type_2", "lexicon.xml#lemma_9_sense_1")]


def test_bedeutungen():
    lexikon = {f"lemma_{i}": {"senses": [{"id": f"lemma_{i}_sense_{k}"} for k in range(n)]}
               for i, n in ((1, 1), (2, 2), (3, 0))}

    def baum(ana=None, refs_=None):
        b = ba.etree.ElementTree(ba.etree.fromstring(text("a b c d e", refs_ or {1: "lemma_1", 2: "lemma_2", 3: "lemma_3", 5: "lemma_2"})))
        for i, v in (ana or {}).items():
            list(b.getroot().iter(ba.T + "w"))[i - 1].set("ana", v)
        return b
    b = baum({5: "lexicon.xml#lemma_2_sense_1"})
    z = sen.setze_bedeutungen(b, lexikon)
    assert [w.get("ana") for w in b.getroot().iter(ba.T + "w")] == [
        "lexicon.xml#lemma_1_sense_0", None, None, None, "lexicon.xml#lemma_2_sense_1"]
    assert (z["eine"], z["mehrere"], z["keine"], z["neu"], z["ana"]) == (1, 2, 1, 1, 2), z
    assert sen.setze_bedeutungen(b, lexikon)["neu"] == 0, "zweiter Lauf aendert nichts"
    for falsch, meldung in ((baum({4: "lexicon.xml#lemma_1_sense_0"}), "ohne @lemmaRef"),
                            (baum({2: "lexicon.xml#lemma_1_sense_0"}), "gehoert nicht zu"),
                            (baum(refs_={1: "lemma_99"}), "fehlt in lexicon.xml")):
        try:
            sen.setze_bedeutungen(falsch, lexikon)
        except lem.HarterFehler as e:
            assert meldung in str(e), e
        else:
            raise AssertionError(f"{meldung}: harter Fehler erwartet")


def test_corresp():
    ba.lade_varianten = lambda: ({}, {"nim": [("type_1", "lemma_3", "nim"), ("type_2", "lemma_3", "nîm")],
                                      "in": [("type_3", "lemma_5", "in"), ("type_4", "lemma_5", "In"), ("type_5", "lemma_6", "in")],
                                      "muos": [("type_6", "lemma_1", "muos")]})
    typen = cor.lade_typen()
    refs_ = {1: "lemma_3", 2: "lemma_5", 3: "lemma_6", 4: "lemma_2", 6: "lemma_1"}
    baum = ba.etree.ElementTree(ba.etree.fromstring(text("Nim in in muos nim Muos", refs_, typ=False)))
    ws = list(baum.getroot().iter(ba.T + "w"))
    ws[3].set("corresp", "variants.xml#type_6")  # vom alten Lemma stehengeblieben
    ws[5].set("corresp", "variants.xml#type_1")
    z = cor.setze_typen(baum, typen)
    assert [(w.get("corresp") or "").split("#")[-1] for w in ws] == ["type_1", "", "type_5", "", "", "type_6"], z
    assert (z["gesetzt"], z["mehrere Typen"], z["kein Typ"], z["geaendert"]) == (3, 1, 1, 4), z
    assert cor.setze_typen(baum, typen)["geaendert"] == 0, "zweiter Lauf aendert nichts"


def test_disambig_satz_uebersteht_lxml():
    """12-sense.py schreibt den Header zurueck, den update-disambig-status-493.py gesetzt hat: das darf ihn
    nicht aendern, und eine Hochstufung muss als Vorher den Altbestand nennen, nicht die eigene Ausgabe."""
    kopf = ('<teiHeader><encodingDesc><editorialDecl><p>x</p></editorialDecl></encodingDesc><revisionDesc>\n'
            '  <change when="2026-01-01">a</change>\n</revisionDesc></teiHeader>')
    echt, argv = (sta.REPO, sta.TEI_DIR, sta.PLAN), sys.argv
    for alt in (False, True):  # alt: die Schreibweise der Zeilen bis 2026-12-21
        with tempfile.TemporaryDirectory() as d:
            sta.REPO, sta.TEI_DIR, sta.PLAN = Path(d), Path(d), Path(d) / "liste.csv"
            pfad = Path(d) / "X.tei.xml"
            baum = ba.etree.ElementTree(ba.etree.fromstring(
                text("a b", {1: "lemma_1", 2: "lemma_2"}).replace("<text>", kopf + "<text>")))
            ws = list(baum.getroot().iter(ba.T + "w"))
            ws[0].set("ana", "lexicon.xml#s")
            ba.schreibe(baum, pfad)

            def lauf():
                sys.argv = ["x", "--sigle", "X", "--apply"]
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        assert sta.main() == 0
                finally:
                    sys.argv = argv
            lauf()
            roh = pfad.read_bytes()
            if alt:
                assert roh.count(b'Vorher: ""') == 1
                pfad.write_bytes(roh.replace(b'Vorher: ""', b"Vorher: &#34;&#34;"))
            else:
                ba.schreibe(ba.lies(pfad), pfad)
                assert pfad.read_bytes() == roh, "Zurueckschreiben mit lxml aendert den Header"
            pfad.write_bytes(pfad.read_bytes().replace(b'<w xml:id="x_2"', b'<w ana="lexicon.xml#s" xml:id="x_2"'))
            lauf()
            t = pfad.read_text(encoding="utf-8")
            assert "<p>Semantisch disambiguiert.</p>" in t and t.count("#493") == 1 and 'Vorher: ""</change>' in t, t
            assert "X,,Semantisch disambiguiert.,2,2,100.0" in sta.PLAN.read_text(encoding="utf-8")
    sta.REPO, sta.TEI_DIR, sta.PLAN = echt


def test_neue_typen():
    ba.lade_varianten = lambda: ({}, {"nim": [("type_7", "lemma_3", "nim")]})
    typen = cor.lade_typen()
    refs_ = {1: "lemma_3", 2: "lemma_5", 3: "lemma_5", 4: "lemma_20", 5: "lemma_4", 6: "lemma_4", 7: "lemma_8", 8: "lemma_8"}
    baum = ba.etree.ElementTree(ba.etree.fromstring(text("nim er wallen czuker Muosz muosz da da snit", refs_, typ=False)))
    z, hoechste = cor.neue_typen([baum], typen, {("da", "lemma_8")})
    assert hoechste == 7 and (z["neu"], z["neu Belege"], z["unsicher"], z["Wortteil"]) == (2, 3, 1, 2), z
    cor.setze_typen(baum, typen)
    assert [(w.get("corresp") or "").split("#")[-1] for w in baum.getroot().iter(ba.T + "w")] == [
        "type_7", "", "", "type_9", "type_8", "type_8", "", "", ""]
    assert cor.neue_typen([baum], typen, {("da", "lemma_8")})[0]["neu"] == 0, "zweiter Lauf legt nichts an"


def test_neue_typen_bricht_ab():
    """Ein unsicheres Lemma ohne Zeile im Pruefpaket gilt neue_typen() als sicher: Abbruch, bevor etwas geschrieben
    ist. Faelle sind foo (low), qux (Korrektur, medium), gar und hat (dasselbe je xml_id). Keine sind bar (medium), nim
    (hat einen Typ), eck (high korrigiert), baz (steht im Paket) und alt (traegt ein anderes Lemma)."""
    refs_ = {1: "lemma_1", 2: "lemma_2", 3: "lemma_3", 4: "lemma_4", 5: "lemma_5", 6: "lemma_6", 7: "lemma_7", 8: "lemma_8",
             9: "lemma_2"}
    with umgebung("nim") as d:
        ba.lade_varianten = lambda: ({}, {"nim": [("type_7", "lemma_3", "nim")]})
        pfad = d / "tei" / "COR_W1.tei.xml"
        kopf = "<teiHeader><revisionDesc>\n  <change>a</change>\n</revisionDesc></teiHeader>"
        for sigle in lem.BUECHER.values():
            t = text("foo bar nim baz qux eck gar hat alt", refs_, typ=False) if sigle == "COR_W1" else text("nim")
            (d / "tei" / f"{sigle}.tei.xml").write_text(t.replace("<text>", kopf + "<text>"), encoding="utf-8")
            ba.schreibe_tsv(lem.tsv(sigle, "pruefpaket"), lem.PAKET, [])

        def zeile(n, lid, conf):
            return {**dict.fromkeys(lem.BULK, "1"), "schluessel": n, "resolved": lid, "decision_type": "bulk-llm",
                    "confidence": conf, "reviewer": "llm:test"}

        def paket(*paare):
            ba.schreibe_tsv(lem.tsv("COR_W1", "pruefpaket"), lem.PAKET, [
                {**dict.fromkeys(lem.PAKET, ""), "form": n, "lemma": f"{lid} x"} for n, lid in paare])

        def lauf():
            argv, sys.argv = sys.argv, ["x", "--buch", "alle", "--neue-typen"]
            try:
                with contextlib.redirect_stdout(io.StringIO()) as aus:
                    cor.main()
                return aus.getvalue()
            except lem.HarterFehler as e:
                return str(e)
            finally:
                sys.argv = argv
        ba.schreibe_tsv(lem.tsv("COR_W1", "ohne"), lem.BULK, [
            zeile("foo", "lemma_1", "low"), zeile("bar", "lemma_2", "medium"), zeile("nim", "lemma_3", "low"),
            zeile("baz", "lemma_4", "low"), zeile("eck", "lemma_6", "low"), zeile("x_7", "lemma_7", "low"),
            zeile("alt", "lemma_9", "low")])
        ba.schreibe_tsv(lem.tsv("COR_W1", "korrektur"), lem.KORREKTUR, [
            {k: z[k] for k in lem.KORREKTUR} for z in (
                zeile("qux", "lemma_5", "medium"), zeile("eck", "lemma_6", "high"), zeile("x_8", "lemma_8", "medium"))])
        paket(("baz", "lemma_4"))
        vorher, aus = pfad.read_bytes(), lauf()
        assert aus.startswith("4 Woerter mit unsicherem Lemma") and aus.endswith(
            ": x_1 foo (lemma_1), x_5 qux (lemma_5), x_7 gar (lemma_7), x_8 hat (lemma_8)"), aus
        assert pfad.read_bytes() == vorher, "Abbruch nach dem Schreiben"
        paket(("baz", "lemma_4"), ("foo", "lemma_1"), ("qux", "lemma_5"), ("gar", "lemma_7"), ("hat", "lemma_8"))
        aus = lauf()
        assert "neue Typen 3 ab type_8" in aus and pfad.read_bytes() != vorher, aus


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


K_AUTO = ("schluessel", "urteil", "vorschlag", "ausnahmen", "begruendung")


def korrektur(*zeilen, sigle="COR_W1"):
    ba.schreibe_tsv(lem.tsv(sigle, "korrektur"), lem.KORREKTUR, [
        dict(zip(lem.KORREKTUR, (k, r, "instance-llm" if r else "abstain", "high" if r else "", "llm:test", "a")))
        for k, r in zeilen])


def test_auto_gruppen():
    VARIANTEN["oft"] = {"lemma_9": lem.AUTO_MAX + 1}
    VARIANTEN["rand"] = {"lemma_9": lem.AUTO_MAX}
    try:
        with umgebung("nim nim hecht IX in oft rand zzz") as d:
            g = lem.auto_gruppen("COR_W1", lem.nachschlagewerk(())[0])
            assert {n: (lid, b, len(ts)) for n, (lid, b, ts) in g.items()} == {
                "nim": ("lemma_3", 9, 2), "hecht": ("lemma_4", 1, 1), "rand": ("lemma_9", lem.AUTO_MAX, 1)}, g
            schritt("batches", "w1", stufe="auto")
            b = ba.lies_tsv(d / "batches" / "COR_W1-auto-01.tsv", ["schluessel", "anzahl", "lemma", "belege"])
            assert [(r["schluessel"], r["anzahl"]) for r in b] == [("nim", "2"), ("hecht", "1"), ("rand", "1")], b
            assert "x_1: " in b[0]["belege"] and "x_2: " in b[0]["belege"] and b[0]["lemma"].endswith("n=9"), b[0]
    finally:
        del VARIANTEN["oft"], VARIANTEN["rand"]


def test_autopruefung_bis_ins_tei():
    with umgebung("nim nim hecht IX") as d:
        assert "lemma-auto.tsv fehlt" in fehler("assign", "w1")
        antwort(d, "COR_W1-auto-01.tsv", K_AUTO, ("nim", "gemischt", "x NOM y", "x_2", "a"))
        assert "1 von 2 Formen ohne Urteil" in fehler("autopruefung", "w1")
        antwort(d, "COR_W1-auto-02.tsv", K_AUTO, ("hecht", "falsch", "z VRB y", "", "b"))
        schritt("autopruefung", "w1")
        assert "'nim' ist gemischt, aber ohne Korrektur" in fehler("assign", "w1")
        korrektur(("x_2", "lemma_5"))
        assert "'hecht' ist falsch, aber ohne Korrektur" in fehler("assign", "w1")
        korrektur(("x_2", "lemma_5"), ("hecht", ""))
        aus = schritt("assign", "w1")
        soll = {"x_1": "lemma_3", "x_2": "lemma_5", "x_3": "", "x_4": "lemma_13826"}
        assert refs(d, "COR_W1") == soll, refs(d, "COR_W1")
        assert "am Auto-Treffer korrigiert: 2 Woerter, davon 1 ohne Lemma" in aus, aus
        schritt("assign", "w1")
        assert refs(d, "COR_W1") == soll, "zweiter Lauf aendert nichts"
        korrektur(("x_2", "lemma_5"), sigle="COR_M11")
        schritt("assign")
        assert refs(d)["x_2"] == "lemma_5", "auch M11 nimmt Korrekturen"
        antwort(d, "COR_M11-auto-01.tsv", K_AUTO, ("nim", "falsch", "z VRB y", "", "b"))
        schritt("autopruefung")
        assert "'nim' ist falsch, aber ohne Korrektur" in fehler("assign"), "auch in M11 ist Beanstandetes zu klaeren"


def test_korrektur_vorrang_und_ueber_der_schwelle():
    with umgebung("nim nim peter peter") as d:
        antwort(d, "COR_W1-auto-01.tsv", K_AUTO, ("nim", "passt"))
        schritt("autopruefung", "w1")
        korrektur(("nim", "lemma_6"), ("x_2", "lemma_5"), ("x_3", ""))
        schritt("assign", "w1")
        assert refs(d, "COR_W1") == {"x_1": "lemma_6", "x_2": "lemma_5", "x_3": "", "x_4": "lemma_9"}


def test_korrektur_am_mehrdeutigen_wort():
    with umgebung("in in in in muos snit") as d:
        korrektur(("in", "lemma_9"), ("x_2", "lemma_5"), ("x_3", ""), ("snit", "lemma_1"))
        schritt("assign", "w1")
        antwort(d, "COR_W1-bulk-01.tsv", K_BULK, ("in", "lemma_6", "high", "x_4=lemma_5", "a"))
        schritt("uebernehmen", "w1")
        aus = schritt("apply", "w1")
        soll = {"x_1": "lemma_9", "x_2": "lemma_5", "x_3": "", "x_4": "lemma_9", "x_5": "", "x_6": "lemma_1"}
        assert refs(d, "COR_W1") == soll, refs(d, "COR_W1")
        assert "davon korrigiert 5" in aus and "hapax offen 1" in aus, aus


def test_korrektur_nach_dem_setzen():
    with umgebung("in in in muos peter peter") as d:
        def lauf():
            schritt("assign", "w1")
            schritt("uebernehmen", "w1")
            aus = schritt("apply", "w1")
            schritt("pruefpaket", "w1")
            return aus
        antwort(d, "COR_W1-bulk-01.tsv", K_BULK, ("in", "lemma_6", "high", "", "a"))
        assert "3 von 4 mehrdeutigen" in lauf()
        assert refs(d, "COR_W1") == {"x_1": "lemma_6", "x_2": "lemma_6", "x_3": "lemma_6", "x_4": "",
                                     "x_5": "lemma_9", "x_6": "lemma_9"}
        korrektur(("x_1", "lemma_5"), ("x_2", ""), ("x_5", "lemma_5"), ("x_6", ""))
        assert "2 von 4 mehrdeutigen" in lauf()
        soll = {"x_1": "lemma_5", "x_2": "", "x_3": "lemma_6", "x_4": "", "x_5": "lemma_5", "x_6": ""}
        assert refs(d, "COR_W1") == soll, refs(d, "COR_W1")
        assert "am Auto-Treffer korrigiert: 2 Woerter" in schritt("assign", "w1", trocken=True)
        assert refs(d, "COR_W1") == soll, "trocken schreibt nichts"
        korrektur(("x_2", ""), ("x_6", ""))
        assert "x_5: @lemmaRef" in fehler("assign", "w1"), "zurueckgenommene Korrektur am Auto-Treffer"
        korrektur(("x_2", ""), ("x_5", "lemma_5"), ("x_6", ""))
        schritt("assign", "w1")
        assert "x_1: @lemmaRef" in fehler("apply", "w1"), "zurueckgenommene Korrektur am mehrdeutigen Wort"
        korrektur(("x_1", "lemma_5"), ("x_2", ""), ("x_4", "lemma_1"), ("x_5", "lemma_5"), ("x_6", ""))
        lauf()
        assert refs(d, "COR_W1")["x_4"] == "lemma_1", "Hapax nur ueber die Korrektur"
        korrektur(("x_1", "lemma_5"), ("x_2", ""), ("x_5", "lemma_5"), ("x_6", ""))
        schritt("assign", "w1")
        assert "x_4: @lemmaRef" in fehler("apply", "w1"), "zurueckgenommene Korrektur am Hapax"


def test_autopruefung_kurze_zeile():
    with umgebung("nim nim") as d:
        antwort(d, "COR_W1-auto-01.tsv", K_AUTO, ("nim", "passt"))
        schritt("autopruefung", "w1")
        schritt("assign", "w1")
        assert refs(d, "COR_W1") == {"x_1": "lemma_3", "x_2": "lemma_3"}


def test_korrektur_schlecht():
    for zeilen, erwartet in [((("nim", "lemma_99"),), "Korrektur: lemma_99 fehlt"),
                             ((("nim", "lemma_5"), ("nim", "lemma_6")), "doppelt"),
                             ((("nim", "lemma_5"), ("x_9", "lemma_5")), "ohne passendes Wort"),
                             ((('x', 'lemma_5'),), "ohne passendes Wort")]:
        with umgebung("nim nim") as d:
            antwort(d, "COR_W1-auto-01.tsv", K_AUTO, ("nim", "unklar", "", "", "a"))
            schritt("autopruefung", "w1")
            korrektur(*zeilen)
            assert erwartet in fehler("assign", "w1"), erwartet
    for res, typ in (("lemma_5", "abstain"), ("", "instance-llm")):
        with umgebung("nim nim") as d:
            antwort(d, "COR_W1-auto-01.tsv", K_AUTO, ("nim", "passt"))
            schritt("autopruefung", "w1")
            ba.schreibe_tsv(lem.tsv("COR_W1", "korrektur"), lem.KORREKTUR, [
                dict(zip(lem.KORREKTUR, ("nim", res, typ, "high", "llm:test", "a")))])
            assert "resolved und decision_type passen nicht" in fehler("assign", "w1")
    for zeile, erwartet in [(("nim", "richtig", "", "", ""), "urteil 'richtig'"), (("in", "passt", "", "", ""), "keine Auto-Gruppe"),
                            (("nim", "gemischt", "x", "", ""), "ausnahmen"), (("nim", "gemischt", "x", "x_7", ""), "ausnahmen"),
                            (("nim", "passt", "", "x_1", ""), "ausnahmen"), (("nim", "falsch"), "zu wenige Spalten")]:
        with umgebung("nim nim in") as d:
            antwort(d, "COR_W1-auto-01.tsv", K_AUTO, zeile)
            assert erwartet in fehler("autopruefung", "w1"), erwartet


def test_pruefpaket():
    with umgebung("in in in muos peter peter snit") as d:
        ba.schreibe_tsv(lem.tsv("COR_W1", "korrektur"), lem.KORREKTUR, [
            dict(zip(lem.KORREKTUR, z)) for z in (
                ("x_5", "lemma_5", "instance-llm", "medium", "llm:test", "m"), ("x_6", "", "abstain", "", "llm:test", "o"),
                ("x_1", "lemma_9", "instance-llm", "high", "llm:test", "h"))])
        schritt("assign", "w1")
        antwort(d, "COR_W1-bulk-01.tsv", K_BULK, ("in", "lemma_6", "low", "", "b"))
        schritt("uebernehmen", "w1")
        assert "erst assign und apply" in fehler("pruefpaket", "w1")
        schritt("apply", "w1")
        schritt("pruefpaket", "w1")
        p = [(r["form"], r["anzahl"], r["lemma"].split(" ")[0], r["confidence"], r["belege"].split(":")[0])
             for r in ba.lies_tsv(lem.tsv("COR_W1", "pruefpaket"), lem.PAKET)]
        assert p == [("peter", "1", "", "", "x_6"), ("in", "2", "lemma_6", "low", "x_2"),
                     ("peter", "1", "lemma_5", "medium", "x_5")], p


def annotationen(d, *zeilen, sigle="COR_W1"):
    ba.schreibe_tsv(d / "cor" / f"{sigle}.annotationen.tsv", lem.ANNOTATION, [
        dict(zip(lem.ANNOTATION, ("-", art, f"x_{i}", f"x_{j}", str(j - i + 1), attr, ""))) for art, i, j, attr in zeilen])


def test_quellabgleich():
    with umgebung("nim nim hecht snit in peter nim nim nim") as d:
        (d / "tei" / "COR_W1.tei.xml").write_text(
            text("nim nim hecht snit in peter nim nim nim", {1: "lemma_3", 2: "lemma_3", 3: "lemma_4", 5: "lemma_5", 6: "lemma_9"}),
            encoding="utf-8")
        q = "commodity=Q1 | en=fish"
        zeilen = [("ingredient", 1, 1, q), ("dish", 2, 2, q), ("tool", 3, 3, q), ("ingredient", 4, 4, q),
                  ("instruction", 6, 6, q), ("ingredient", 6, 6, "en=ohne Q-ID"), ("ingredient", 4, 5, "commodity=Q2 | en=x"),
                  ("ingredient", 3, 6, "commodity=Q3 | en=y"), ("ingredient", 1, 5, "commodity=Q4 | en=z")]
        annotationen(d, *zeilen)
        vorher = {p: p.read_bytes() for p in d.rglob("*") if p.is_file()}
        aus = schritt("quellabgleich", "w1")
        assert "4 Auszeichnungen aus einem Wort, 3 davon mit Lemma, 1 Q-IDs; 2 aus 2 bis 4 Woertern, 1 laengere" in aus, aus
        kopf, belege = [x for x in aus.splitlines() if "lemma_4" in x and not x.startswith("lemma_4")]
        assert kopf.startswith("fish (Q1): lemma_3 l3 [NOM] 2, lemma_4 l4 [NOM] 1"), kopf
        assert belege.startswith("    lemma_4 l4 [NOM] x_3: ") and "[hecht]" in belege, belege
        assert "lemma_3 l3 [NOM] x_" not in aus, "das haeufigste Lemma steht ohne Belege"
        assert "lemma_5 l5 [NOM]: hecht snit [in] peter <y> x_5 / snit [in] <x> x_5" in aus, aus
        assert "<z>" not in aus
        assert vorher == {p: p.read_bytes() for p in d.rglob("*") if p.is_file()}, "schreibt nichts"
        annotationen(d, ("ingredient", 99, 99, q))
        assert "x_99 bis x_99 nicht im TEI" in fehler("quellabgleich", "w1")


def test_grob():
    for a, b in (("habem", "haben"), ("keas", "kæs"), ("stoesz", "stôz"), ("czuker", "zucker"), ("praun", "brûn"),
                 ("gwurcz", "gwurz"), ("chernn", "kern"), ("schussl", "schüssl")):
        assert lem.grob(a) == lem.grob(b), (a, lem.grob(a), b, lem.grob(b))
    assert lem.grob("salz") != lem.grob("smalz")


def test_ohne_batches():
    with umgebung("nim muoz muoz hechd XL zzz in") as d:
        schritt("batches", "w1", stufe="ohne")
        b = {r["schluessel"]: r for r in ba.lies_tsv(d / "batches" / "COR_W1-ohne-01.tsv",
                                                     ["schluessel", "anzahl", "vorschlaege", "belege"])}
        assert list(b) == ["muoz", "hechd", "zzz"], list(b)
        assert b["muoz"]["anzahl"] == "2" and "x_2: " in b["muoz"]["belege"] and "x_3: " in b["muoz"]["belege"]
        assert [x.split(" ")[0] for x in b["muoz"]["vorschlaege"].split(" | ")] == ["lemma_1", "lemma_2"], b["muoz"]
        assert b["hechd"]["vorschlaege"].startswith("lemma_4 ") and b["zzz"]["vorschlaege"] == ""
        assert len(ba.lies_tsv(d / "batches" / "lexikon.tsv", ["lemma", "grob"])) == 10
        schritt("batches", "m11", stufe="ohne")
        b = ba.lies_tsv(d / "batches" / "COR_M11-ohne-01.tsv", ["schluessel", "anzahl", "vorschlaege", "belege"])
        assert {r["schluessel"] for r in b} == {"muoz", "hechd", "zzz"}, "auch M11 kennt die Stufe ohne"


def test_ohne_bis_ins_tei():
    with umgebung("nim foo foo foo bar baz peter") as d:
        antwort(d, "COR_W1-auto-01.tsv", K_AUTO, ("nim", "passt"))
        schritt("autopruefung", "w1")
        antwort(d, "COR_W1-ohne-01.tsv", K_BULK, ("foo", "lemma_1", "high", "x_3=lemma_2; x_4=abstain", "a"),
                ("bar", "abstain", "", "", "fehlt"))
        assert "1 von 3 Formen ohne Entscheidung" in fehler("uebernehmen", "w1", stufe="ohne")
        antwort(d, "COR_W1-ohne-02.tsv", K_BULK, ("baz", "lemma_7", "low", "", "unsicher"))
        aus = schritt("uebernehmen", "w1", stufe="ohne")
        assert "3 Formen ohne Treffer entschieden, davon abstain 1; 2 Woerter einzeln" in aus, aus
        aus = schritt("assign", "w1")
        soll = {"x_1": "lemma_3", "x_2": "lemma_1", "x_3": "lemma_2", "x_4": "", "x_5": "", "x_6": "lemma_7", "x_7": "lemma_9"}
        assert refs(d, "COR_W1") == soll, refs(d, "COR_W1")
        assert "5/7" in aus and "nachgetragen 3, entschieden ohne Lemma 2, offen 0" in aus, aus
        schritt("assign", "w1")
        assert refs(d, "COR_W1") == soll, "zweiter Lauf aendert nichts"
        antwort(d, "COR_W1-bulk-01.tsv", K_BULK)
        schritt("uebernehmen", "w1")
        schritt("pruefpaket", "w1")
        p = [(r["form"], r["anzahl"], r["lemma"].split(" ")[0], r["confidence"])
             for r in ba.lies_tsv(lem.tsv("COR_W1", "pruefpaket"), lem.PAKET)]
        assert p == [("bar", "1", "", ""), ("foo", "1", "", ""), ("baz", "1", "lemma_7", "low")], p
        korrektur(("foo", "lemma_5"), ("x_4", "lemma_6"), ("x_6", ""))
        assert "erst assign und apply" in fehler("pruefpaket", "w1")
        schritt("assign", "w1")
        assert refs(d, "COR_W1") == {**soll, "x_2": "lemma_5", "x_3": "lemma_5", "x_4": "lemma_6", "x_6": ""}, \
            "die Korrektur geht vor, auch vor einer Ausnahme"
        schritt("pruefpaket", "w1")
        lem.tsv("COR_W1", "korrektur").unlink()
        lem.tsv("COR_W1", "ohne").unlink()
        assert "x_2: @lemmaRef" in fehler("assign", "w1"), "zurueckgenommene Entscheidung"


def test_pruefpaket_meldet_uebergangene():
    """Nennt variants.xml zu einer nachgetragenen Form ein Lemma, fehlt die Zeile im Paket: Warnung. Die roemische
    Zahl C hat ihr Lemma nicht von dort und ist auch neben einem nachgetragenen c kein Fall."""
    with umgebung("foo foo bar baz qux c C") as d:
        antwort(d, "COR_W1-ohne-01.tsv", K_BULK, ("foo", "lemma_1", "high", "x_2=abstain", "a"),
                ("bar", "abstain", "", "", "b"), ("baz", "lemma_7", "low", "", "c"), ("qux", "abstain", "", "", "d"),
                ("c", "abstain", "", "", "e"))
        schritt("uebernehmen", "w1", stufe="ohne")
        schritt("assign", "w1")

        def paket():
            aus = schritt("pruefpaket", "w1")
            return aus, [r["form"] for r in ba.lies_tsv(lem.tsv("COR_W1", "pruefpaket"), lem.PAKET)]
        aus, formen = paket()
        assert "WARNUNG" not in aus and formen == ["bar", "c", "foo", "qux", "baz"], (aus, formen)
        neu = {"foo": {"lemma_8": 1}, "bar": {"lemma_8": 1}, "baz": {"lemma_8": 1, "lemma_9": 1}, "qux": {"lemma_8": 1}}
        VARIANTEN.update(neu)
        try:
            korrektur(("qux", ""))
            aus, formen = paket()
        finally:
            for n in neu:
                del VARIANTEN[n]
        assert formen == ["c", "qux"], formen
        assert "WARNUNG: 3 Woerter" in aus and aus.rstrip().endswith(": x_2 foo, x_3 bar, x_4 baz"), aus


def test_ohne_schlecht():
    for zeilen, erwartet in [((("nim", "lemma_1", "high", "", "a"),), "keine Form ohne Treffer"),
                             ((("foo", "lemma_1", "high", "", "a"),) * 2, "doppelt"),
                             ((("foo", "lemma_99", "high", "", "a"),), "lexicon.xml"),
                             ((("foo", "lemma_1", "sicher", "", "a"),), "confidence"),
                             ((("foo", "lemma_1", "high", "x_1=lemma_2", "a"),), "Ausnahme 'x_1'"),
                             ((("foo", "SPLIT", "high", "", "a"),), "lexicon.xml"),
                             ((("foo", "lemma_1", "high"),), "zu wenige Spalten")]:
        with umgebung("nim foo foo") as d:
            antwort(d, "COR_W1-ohne-01.tsv", K_BULK, *zeilen)
            assert erwartet in fehler("uebernehmen", "w1", stufe="ohne"), erwartet
    with umgebung("nim foo") as d:
        antwort(d, "COR_W1-auto-01.tsv", K_AUTO, ("nim", "passt"))
        schritt("autopruefung", "w1")
        ba.schreibe_tsv(lem.tsv("COR_W1", "ohne"), lem.BULK, [
            dict(zip(lem.BULK, ("nim", "1", "lemma_1", "bulk-llm", "high", "llm:test", "a")))])
        assert "kein Wort ohne Treffer zu ['nim']" in fehler("assign", "w1")


def test_messen():
    with umgebung("nim nim hecht in", gsp="nim nim hecht in",
                  gsp_refs={1: "lemma_3", 2: "lemma_9", 3: "lemma_4"}) as d:
        schritt("assign")
        aus = schritt("messen")
        assert "3 Woerter formgleich und dort lemmatisiert" in aus, aus
        assert "gleich 1/2 (50.0 %) der lemmatisierten, anders 1, ohne Lemma 1" in aus, aus
        abw = ba.lies_tsv(d / "cor" / "phase1" / "COR_M11.lemma-abweichungen-GSP.tsv")
        assert [(r["form"], r["art"], r["beispiel_xml_id"]) for r in abw] == [("nim", "auto", "x_2")]
        abw = lem.tsv("COR_M11", "abweichungen-GSP").read_bytes()
        for was in ("korrektur", "ohne"):
            ba.schreibe_tsv(lem.tsv("COR_M11", was), lem.KORREKTUR if was == "korrektur" else lem.BULK, [])
            assert "schon korrigiert" in fehler("messen"), was
            lem.tsv("COR_M11", was).unlink()
        assert lem.tsv("COR_M11", "abweichungen-GSP").read_bytes() == abw


def test_mehrere_schritte_in_einem_aufruf():
    """main() mit mehreren Schritten und --buch alle: gleiche Dateien wie einzeln, Authority-Dateien einmal geladen."""
    def lauf(*argumente):
        alt, sys.argv = sys.argv, ["x", *argumente]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                assert lem.main() == 0
        finally:
            sys.argv = alt

    def ergebnis(einzeln):
        with umgebung("nim muos muos muos in in snit neu") as d:
            for buch, sigle in lem.BUECHER.items():
                alle_passen(sigle, buch)
                ba.schreibe_tsv(lem.tsv(sigle, "bulk"), lem.BULK, [
                    {"schluessel": "muos", "anzahl": 3, "resolved": "lemma_1", "decision_type": "bulk-llm",
                     "confidence": "high", "reviewer": "llm:test", "begruendung": "a"}])
                ba.schreibe_tsv(lem.tsv(sigle, "patch"), lem.PATCH, [
                    {"xml_id": x, "form": "in", "resolved": "lemma_5", "decision_type": "instance-llm",
                     "confidence": "high", "reviewer": "llm:test", "begruendung": "a", "quelle": "instance"}
                    for x in ("x_5", "x_6")])
            zahl, varianten = [], ba.lade_varianten

            def gezaehlt():
                zahl.append(1)
                return varianten()
            ba.lade_varianten = gezaehlt
            if einzeln:
                for buch in lem.BUECHER:
                    for s in ("assign", "apply", "pruefpaket"):
                        schritt(s, buch)
            else:
                lauf("assign", "apply", "pruefpaket", "--buch", "alle")
            assert refs(d, "COR_W1")["x_2"] == "lemma_1"
            dateien = {p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob("*") if p.is_file()}
            return dateien, len(zahl)
    (soll, n_einzeln), (ist, n_zusammen) = ergebnis(True), ergebnis(False)
    assert ist == soll, [k for k in soll if ist.get(k) != soll[k]]
    assert (n_einzeln, n_zusammen) == (8, 1), (n_einzeln, n_zusammen)
    with umgebung("nim"):
        alle_passen("COR_BS1")
        try:
            lauf("assign", "--buch", "alle")
        except lem.HarterFehler as e:
            assert str(e).startswith("COR_GR1 assign: "), e
        else:
            raise AssertionError("GR1 ohne lemma-auto.tsv: harter Fehler erwartet")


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
