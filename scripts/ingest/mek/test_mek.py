#!/usr/bin/env python3
"""test_mek.py: Mini-Fixtures fuer den Konverter des Meissnischen Kuechenbuchs (#803).

Aufruf: python -P -E scripts/ingest/mek/test_mek.py
"""
import importlib.util
import sys
from pathlib import Path

from lxml import etree

HIER = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("conv", HIER / "01-convert-fyndling-to-mhdbdb.py")
conv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(conv)

NS = 'xmlns="http://www.tei-c.org/ns/1.0"'
ZUGABEN = ('<div type="translation" xml:lang="de"><p>Nicht uebernehmen</p></div>'
           '<div type="ingredients"><list><item><ingredient>Hecht</ingredient></item></list></div>')
BACK = '<back><div type="annotations"><note target="#x">Anmerkung</note></div></back>'
VORSPANN = "<head>Nachträge</head><p>In der Reihenfolge der Handschrift. Einträge mit subtype=x</p>"
UNSICHER = '<note type="transcription">Lesung unsicher</note>'


def eintrag(inhalt, rid="m4128-001", attr="", head="<head>Moderner Titel</head>", extra=ZUGABEN,
            lang='xml:lang="de-x-fnhd"'):
    return (f'<div type="recipe" xml:id="{rid}"{attr}>{head}<div type="original" xml:id="{rid}-orig" {lang}>'
            f'<p>{inhalt}</p></div>{extra}</div>')


def nachtrag(inhalt="Wan", rid="m4128-133", n="133"):
    return eintrag(inhalt, rid, f' subtype="transcription-only" n="{n}"', "", "")


def quelle(koerper, back=BACK, front="", neben="", text_attr=""):
    return etree.fromstring(f"<TEI {NS}><teiHeader/>{neben}<text{text_attr}>{front}<body>{koerper}</body>"
                            f"{back}</text></TEI>")


def lauf(inhalt, **kw):
    """-> (<div> der Ausgabe als String ohne Einrueckung und Namensraum, umbrueche, seiten)."""
    body = etree.Element(conv.q("body"), nsmap={None: conv.TEI_NS})
    umbrueche, seiten = [], []
    (nummer, _, o), = conv.lies_eintraege(quelle(eintrag(inhalt, **kw)))[0]
    conv.baue_eintrag(body, nummer, o, umbrueche, seiten)
    return etree.tostring(body[0], encoding="unicode").replace(f" {NS}", ""), umbrueche, seiten


def meldung(f, *a, **kw):
    try:
        f(*a, **kw)
    except conv.HarterFehler as e:
        return str(e)
    raise AssertionError("harter Fehler erwartet")


def fehler(inhalt, **kw):
    return meldung(lauf, inhalt, **kw)


def fehler_baum(koerper, **kw):
    return meldung(lambda: conv.lies_eintraege(quelle(koerper, **kw)))


def test_nur_transkription():
    s, _, _ = lauf("<lb/>Wann dŭ")
    assert s == ('<div type="recipe" n="1"><p><lb/><w xml:id="MEK_001_1">Wann</w>'
                 '<w xml:id="MEK_001_2">dŭ</w></p></div>'), s


def test_satzzeichen_und_brueche():
    tokens = [(art, t) for art, t, _, _ in conv.zerlege("Nim .2. ein 1/2 stanndt, 1 1/4 vnd ½ | etc.", "x")]
    assert tokens == [("w", "Nim"), ("pc", "."), ("w", "2"), ("pc", "."), ("w", "ein"), ("bruch", "1/2"),
                      ("w", "stanndt"), ("pc", ","), ("w", "1"), ("bruch", "1/4"), ("w", "vnd"), ("w", "½"),
                      ("pc", "|"), ("w", "etc"), ("pc", ".")], tokens


def test_join():
    s, _, _ = lauf("Nim .2. | etc. , ab.,")
    pcs = [(p.text, p.get("join")) for p in etree.fromstring(s).iter("pc")]
    assert pcs == [(".", "right"), (".", "left"), ("|", "left"), (".", "left"), (",", "left"),
                   (".", "left"), (",", "left")], pcs


def test_kuerzung():
    s, _, _ = lauf("od(er) d(a)z")
    assert '>od<expan>er</expan></w>' in s and '>d<expan>a</expan>z</w>' in s, s


def test_nachtrag_ueber_der_zeile_und_streichung():
    s, _, _ = lauf("<del>Wann</del> \\nach/ dem")
    assert ('<hi rend="line-through"><w xml:id="MEK_001_1">Wann</w></hi><w xml:id="MEK_001_2">'
            '<add place="above">nach</add></w>') in s, s
    s, _, _ = lauf('ein <del>mehl, thŭ</del> <del><gap reason="illegible"/></del> ab')
    assert s.count("<hi ") == 2 and '<hi rend="line-through"><gap reason="illegible"/></hi>' in s, s


def test_unsichere_lesung():
    s, _, _ = lauf("Fisslein [?], <del>gief [?]</del> w[…] [?]")
    assert s.count(UNSICHER) == 3, s
    assert f'Fisslein</w>{UNSICHER}<pc' in s and f'gief</w>{UNSICHER}</hi>' in s, s
    assert f'>w[…]</w>{UNSICHER}' in s, s


def test_trennung():
    s, umbrueche, _ = lauf('Zim= <lb break="no"/>metrinden')
    assert '<w xml:id="MEK_001_1">Zimmetrinden</w><lb break="no"/>' in s, s
    assert umbrueche == [("MEK_001_1", 3, "Zim", "=", "metrinden")], umbrueche
    s, umbrueche, _ = lauf('vnver [?]=<lb break="no"/>dewete')
    assert f'>vnverdewete</w><lb break="no"/>{UNSICHER}' in s, s
    assert umbrueche == [("MEK_001_1", 5, "vnver", " [?]=", "dewete")], umbrueche


def test_trennung_ueber_kuerzung_und_blatt():
    s, umbrueche, seiten = lauf('d(er)ge=<pb n="55r" break="no" facs="u"/><lb break="no"/>stalt')
    assert '>d<expan>er</expan>ge<pb n="55r"/>stalt</w><lb break="no"/>' in s, s
    assert umbrueche == [("MEK_001_1", 5, "derge", "=", "stalt")], umbrueche
    assert seiten == [("55r", "m4128-001", "MEK_001_1", 5, "u")], seiten


def test_trennung_ohne_break_nur_in_143():
    text = "hiefft= [?]\n<lb/>en"
    s, umbrueche, _ = lauf(text, rid="m4128-143")
    assert f'>hiefft=</w>{UNSICHER}<lb/><w' in s and umbrueche == [], s
    assert "ohne break='no'" in fehler(text, rid="m4128-142")
    assert "ohne break='no'" in fehler("Zim= [?]\n<lb/>met", rid="m4128-143")


def test_zwischenueberschrift():
    s, _, _ = lauf('Vor <pb n="54v" facs="u"/><lb/>## Zeichenn ob\n<lb/>Nim')
    assert ('</p><div type="section"><head><pb n="54v"/><lb/><w xml:id="MEK_001_2">Zeichenn</w>'
            '<w xml:id="MEK_001_3">ob</w></head><p><lb/><w xml:id="MEK_001_4">Nim</w></p></div>') in s, s


def test_ganzes_buch():
    """Hauptkochbuch und Nachtraege, Blatt und Stand der Pruefung je Eintrag."""
    haupt, nachtraege = conv.lies_eintraege(quelle(
        eintrag('<pb n="2r" facs="u"/><lb/>Ein <pb n="2v"/>Biber') + eintrag("Stör", "m4128-004")
        + f'<div type="appendix">{VORSPANN}{nachtrag()}</div>'))
    tei, _, _, uebersicht = conv.baue_tei(haupt, nachtraege, "0" * 64, "2026-12-23")
    assert uebersicht == [(1, "m4128-001", "Hauptkochbuch", "2r", "ja", "Kochrezept"),
                          (4, "m4128-004", "Hauptkochbuch", "2v", "ja", "Kochrezept"),
                          (133, "m4128-133", "Nachtrag", "2v", "nein", "Tierarznei")], uebersicht
    body = tei.find(f".//{conv.q('body')}")
    assert [(d.get("type"), len(d)) for d in body] == [("recipe", 1), ("recipe", 1), ("section", 1)]


def test_wort_ohne_leerraum():
    """Die Einrueckung der Ausgabe darf keinen Leerraum in ein Wort bringen."""
    haupt, _ = conv.lies_eintraege(quelle(eintrag('<pb n="2r"/>od(er) \\vnnd/ d(a)z')))
    tei, *_ = conv.baue_tei(haupt, [], "0" * 64, "2026-12-23")
    woerter = ["".join(w.itertext()) for w in tei.iter(conv.q("w"))]
    assert woerter == ["oder", "vnnd", "daz"], woerter


def test_harte_fehler():
    assert "unbekanntes Element <hi>" in fehler("Man <hi>nimpt</hi>")
    assert "unbekanntes Element <hi> in <del>" in fehler("<del><hi>x</hi></del>")
    assert "unbekanntes Attribut 'rend'" in fehler('Man <lb rend="x"/>nimpt')
    assert "unbekanntes Attribut 'type'" in fehler('<pb n="2r" type="x"/>Man')
    assert "unbekanntes Attribut 'rend'" in fehler('<del rend="x">Man</del>')
    assert "nicht vorgesehen" in fehler('<del><gap reason="lost"/></del> ab')
    assert "ohne Blattangabe" in fehler('<pb n="7"/>Man')
    assert "unbekanntes Zeichen" in fehler("Man nüm")
    assert "unbekanntes Zeichen" in fehler("Man od(er")
    assert "Klammer am Wortanfang" in fehler("(oder)")
    assert "mitten in einer Zeichenfolge" in fehler("Hecht,Aal")
    assert "[?] steht nicht" in fehler("[?] Man")
    assert "[?] steht nicht" in fehler("Man[?]")
    assert "ohne = davor" in fehler('Zim<lb break="no"/>met')
    assert "aber <lb> ohne break='no'" in fehler("Zim=<lb/>met")
    assert "aber <lb> ohne break='no'" in fehler("Zim= [?]\n<lb/>met")
    assert "Leerraum nach getrenntem" in fehler('Zim=<lb break="no"/> met')
    assert "Trennung am Ende" in fehler('Zim=<lb break="no"/>')
    assert "nicht am Zeilenanfang" in fehler("Man ## Titel")
    assert "Ueberschrift ohne Text" in fehler("<lb/>## Titel")
    assert "endet mitten in" in fehler("Kal<del>bes</del>")
    assert "hinter dem letzten Wort" in fehler("Man <lb/>")
    assert "ohne break='no' im Wort" in fehler("Kal<lb/>bes")
    assert "leere Transkription" in fehler("<lb/>")
    assert "passt nicht" in fehler("Man", rid="ron-0001")
    assert "xml:lang" in fehler("Man", lang='xml:lang="la"')


def test_nichts_faellt_still_weg():
    """Neues neben der Transkription bricht ab, auch in Teilen, die wegbleiben."""
    gut = eintrag("Man")
    assert "Kinder von <TEI>" in fehler_baum(gut, neben="<standOff/>")
    assert "Kinder von <text>" in fehler_baum(gut, front="<front><p>Titelblatt</p></front>")
    assert "Kinder von <back>" in fehler_baum(gut, back='<back><div type="colophon"><p>x</p></div></back>')
    assert "<p> in back" in fehler_baum(gut, back='<back><div type="annotations"><p>x</p></div></back>')
    assert "unbekanntes Attribut 'n'" in fehler_baum(gut, text_attr=' n="1"')
    assert "neben den Eintraegen" in fehler_baum("<head>Das erste Capittel</head>" + gut)
    assert "neben den Eintraegen" in fehler_baum(gut + '<div type="chapter"/>')
    assert "2 <head>" in fehler("Man", head="<head>Titel</head><head>Von Fischen</head>")
    assert "0 <head>" in fehler("Man", head="")
    assert "<hi> in head" in fehler("Man", head="<head><hi>Titel</hi></head>")
    assert "<foo> in translation" in fehler("Man", extra='<div type="translation"><foo/></div>')
    assert "unbekanntes Attribut 'bar'" in fehler("Man", extra='<div type="ingredients"><list bar="1"/></div>')
    assert "unbekannter Typ" in fehler("Man", extra='<div type="commentary"/>')
    assert "unbekanntes Element <note>" in fehler("Man", extra="<note>Hand B</note>")
    assert "unerwarteter Stelle" in fehler("Man", extra="loser Text")
    assert "2 <div type='original'>" in fehler(
        "Man", extra='<div type="original" xml:lang="de-x-fnhd"><p>x</p></div>')
    assert "Kommentar" in fehler("Man", extra="<!-- Hand B -->")
    conv.lies_eintraege(quelle(gut, back=""))


def test_anhang():
    def anhang(inhalt):
        return eintrag("Man") + f'<div type="appendix">{inhalt}</div>'
    assert len(conv.lies_eintraege(quelle(anhang(VORSPANN + nachtrag())))[1]) == 1
    assert "Vorspann" in fehler_baum(anhang(nachtrag()))
    assert "Vorspann" in fehler_baum(anhang(VORSPANN.replace("Handschrift", "Hand B") + nachtrag()))
    assert "neben den Eintraegen" in fehler_baum(anhang(VORSPANN + "<p>Hand C</p>" + nachtrag()))
    assert "passt nicht zur ID" in fehler_baum(anhang(VORSPANN + nachtrag(n="134")))
    assert "hinter dem Anhang" in fehler_baum(anhang(VORSPANN + nachtrag()) + eintrag("x", "m4128-140"))
    assert "nicht in der Reihenfolge" in fehler_baum(
        anhang(VORSPANN + nachtrag(rid="m4128-134", n="134") + nachtrag()))


def test_art_der_nachtraege():
    """Jeder Nachtrag 133 bis 171 hat genau einen Vorschlag, art_des_nachtrags bricht sonst ab."""
    assert len([conv.art_des_nachtrags(n) for n in range(133, 172)]) == 39
    assert "0 Arten" in meldung(conv.art_des_nachtrags, 172)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    n = 0
    for name, f in sorted(globals().items()):
        if name.startswith("test_") and callable(f):
            f()
            n += 1
            print(f"ok {name}")
    print(f"VERDICT: {n} Tests gruen")


if __name__ == "__main__":
    main()
