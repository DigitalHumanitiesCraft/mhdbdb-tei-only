#!/usr/bin/env python3
"""test_ron.py: Mini-Fixtures fuer den Rontzier-Konverter (#730).

Aufruf: python -P -E scripts/ingest/ron/test_ron.py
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
           '<div type="ingredients"><list><item><ingredient>Kapaun</ingredient></item></list></div>')


BACK = '<back><div type="annotations"><note target="#x">Anmerkung</note></div></back>'


def quelle(inhalt, rid="ron-0001", extra=ZUGABEN, head="<head>Moderner Titel</head>", front="", back=BACK,
           text_attr="", neben="", lang='xml:lang="de-x-fnhd"'):
    return etree.fromstring(
        f'<TEI {NS}><teiHeader/>{neben}<text{text_attr}>{front}<body><div type="recipe" xml:id="{rid}">{head}'
        f'<div type="original" xml:id="{rid}-orig" {lang}><p>{inhalt}</p></div>{extra}</div></body>{back}</text></TEI>')


def lauf(inhalt, **kw):
    """-> (<p> der Ausgabe als String ohne Einrueckung und Namensraum, umbrueche, seiten)."""
    body = etree.Element(conv.q("body"), nsmap={None: conv.TEI_NS})
    umbrueche, seiten = [], []
    for rezept in conv.lies_rezepte(quelle(inhalt, **kw)):
        conv.baue_rezept(body, *rezept, umbrueche, seiten)
    s = etree.tostring(body[0], encoding="unicode").replace(f" {NS}", "")
    return s, umbrueche, seiten


def fehler(*a, **kw):
    try:
        lauf(*a, **kw)
    except conv.HarterFehler as e:
        return str(e)
    raise AssertionError("harter Fehler erwartet")


def test_nur_transkription():
    s, _, _ = lauf("<lb/>Man nimpt")
    assert s == ('<div type="recipe" n="1"><p><lb/><w xml:id="RON_0001_1">Man</w>'
                 '<w xml:id="RON_0001_2">nimpt</w></p></div>'), s


def test_unternummer():
    s, _, _ = lauf("Man", rid="ron-0961a")
    assert 'n="961a"' in s and 'xml:id="RON_0961a_1"' in s, s


def test_satzzeichen():
    tokens = [(art, t) for art, t, _, _ in conv.zerlege("(die Saltz/Muſcaten /etc. wil.) 1. a..", "x")]
    assert tokens == [("pc", "("), ("w", "die"), ("w", "Saltz"), ("pc", "/"), ("w", "Muſcaten"), ("pc", "/"),
                      ("w", "etc"), ("pc", "."), ("w", "wil"), ("pc", "."), ("pc", ")"), ("w", "1"), ("pc", "."),
                      ("w", "a"), ("pc", "."), ("pc", ".")], tokens


def test_klammer_auf_join_right():
    s, _, _ = lauf("(die)")
    assert 'join="right">(<' in s and 'join="left">)<' in s, s


def test_trennung_im_wort():
    s, umbrueche, _ = lauf('Kappau<lb break="no"/>nen / ab')
    assert '<w xml:id="RON_0001_1">Kappaunen</w><lb break="no"/><pc' in s, s
    assert umbrueche == [("RON_0001_1", 6, "Kappau", "nen")], umbrueche


def test_seitenwechsel_im_wort():
    s, umbrueche, seiten = lauf('ge<pb n="2" break="no" facs="u2"/><lb break="no"/>ſchnitten')
    assert '<w xml:id="RON_0001_1">ge<pb n="2"/>ſchnitten</w><lb break="no"/>' in s, s
    assert umbrueche == [("RON_0001_1", 2, "ge", "ſchnitten")], umbrueche
    assert seiten == [("2", "ron-0001", "RON_0001_1", 2, "u2")], seiten


def test_trennung_vor_satzzeichen():
    s, umbrueche, _ = lauf('Fiſch<lb break="no"/>/ alß')
    assert '>Fiſch</w><lb break="no"/><pc' in s and umbrueche == [], (s, umbrueche)


def test_harte_fehler():
    assert "unbekanntes Element <hi>" in fehler("Man <hi>nimpt</hi>")
    assert "unbekanntes Attribut 'rend'" in fehler('Man <lb rend="x"/>nimpt')
    assert "unbekanntes Attribut 'type'" in fehler('<pb n="1" type="x"/>Man')
    assert "ohne Seitenzahl" in fehler("<pb/>Man")
    assert "unbekanntes Zeichen" in fehler("Man n\u00e6m")
    assert "mitten in einer Zeichenfolge" in fehler("1.5 Pfund")
    assert "ohne break='no' im Wort" in fehler("Kap<lb/>paun")
    assert "hinter dem letzten Wort" in fehler("Man <lb/>")
    assert "passt nicht" in fehler("Man", rid="rum-0001")
    assert "0 <div type='original'>" in fehler_ohne_original()
    assert "unbekannter Typ" in fehler("Man", extra='<div type="commentary"/>')
    assert "unerwarteter Stelle" in fehler("Man", extra="loser Text")


def test_nichts_faellt_still_weg():
    """Neues neben der Transkription bricht ab, auch in Teilen, die wegbleiben."""
    assert "Kinder von <TEI>" in fehler("Man", neben="<standOff/>")
    assert "Kinder von <text>" in fehler("Man", front="<front><p>Vorrede</p></front>")
    assert "Kinder von <back>" in fehler("Man", back='<back><div type="colophon"><p>x</p></div></back>')
    assert "<p> in back" in fehler("Man", back='<back><div type="annotations"><p>x</p></div></back>')
    assert "unbekanntes Attribut 'n'" in fehler("Man", text_attr=' n="1"')
    assert "2 <head> statt 1" in fehler("Man", head="<head>Titel</head><head>Von Ochſenzungen</head>")
    assert "0 <head> statt 1" in fehler("Man", head="")
    assert "<hi> in head" in fehler("Man", head="<head><hi>Titel</hi></head>")
    assert "<foo> in translation" in fehler("Man", extra='<div type="translation"><foo/></div>')
    assert "unbekanntes Attribut 'bar'" in fehler("Man", extra='<div type="translation"><p bar="1"/></div>')
    assert "xml:lang" in fehler("Man", lang='xml:lang="la"')
    lauf("Man", lang='xml:lang="und"', back="")


def fehler_ohne_original():
    q = quelle("Man")
    rezept = q[1][0][0]
    rezept.remove(rezept[1])
    try:
        conv.lies_rezepte(q)
    except conv.HarterFehler as e:
        return str(e)
    raise AssertionError("harter Fehler erwartet")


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
