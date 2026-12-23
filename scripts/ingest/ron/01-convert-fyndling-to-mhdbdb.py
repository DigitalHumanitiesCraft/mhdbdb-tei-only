#!/usr/bin/env python3
"""01-convert-fyndling-to-mhdbdb.py: Stufe 0 fuer Rontzier, Kunstbuch von mancherley Essen (#730).

Konvertiert die Transkription aus dem Sammlungs-TEI von fyndling (neongrau/fyndling-tei,
tei/books/rontzier.xml, fester Commit) in das MHDBDB-Schema. Uebernommen wird je Rezept nur
<div type="original">. Moderner Titel, Uebersetzung, Zutatenliste und Anmerkungen sind
Zugaben von fyndling und bleiben weg (Entscheidung KZW, 25.11.2026).

Mechanisch, ohne Eingriff in Zeichen oder Wortgrenzen:
  Leerraum trennt <w>; / . , : ( ) werden <pc>, auch ohne Leerraum daneben;
  <div type="recipe" xml:id="ron-0961a"> = <div type="recipe" n="961a">;
  <pb n> = <pb n>, mitten im Wort als Kind von <w>;
  <lb> = <lb>; ein <lb break="no"> mitten im Wort steht hinter dem Wort, weil das Schema
  <lb> in <w> nicht erlaubt. Die Trennstelle steht in ingest/ron/umbrueche.tsv, der
  Bildverweis pb/@facs (im Schema kein Platz) in ingest/ron/seiten.tsv.
Ein unbekanntes Element oder Attribut in <text> ist ein harter Fehler, auch in den Teilen,
die wegbleiben, ebenso ein unbekanntes Zeichen in der Transkription. Den <teiHeader> der
Quelle liest das Skript nicht. Ob nichts verloren ging, prueft 02-pruefen.py unabhaengig von diesem Skript.

Aufruf:
  python -P -E scripts/ingest/ron/01-convert-fyndling-to-mhdbdb.py --laden
  python -P -E scripts/ingest/ron/01-convert-fyndling-to-mhdbdb.py --quelle <pfad> --datum 2026-12-23
"""
import argparse
import datetime
import hashlib
import re
import sys
import urllib.request
from pathlib import Path

from lxml import etree

TEI_NS = "http://www.tei-c.org/ns/1.0"
XML_NS = "http://www.w3.org/XML/1998/namespace"
XML_ID = f"{{{XML_NS}}}id"
REPO = Path(__file__).resolve().parents[3]
SCHEMA_RNG = REPO / "schema" / "mhdbdb.rng"

# Vorschlag, noch nicht entschieden (scripts/ingest/ron/README.md, offene Fragen). Wer sie aendert, aendert
# auch 02-pruefen.py und test_ron.py und erzeugt ingest/ron/ neu.
SIGLE = "RON"

COMMIT = "27a5b137e3c66fbf792c341fca1d27275df6aaf8"
QUELL_PFAD = "tei/books/rontzier.xml"
QUELL_URL = f"https://raw.githubusercontent.com/neongrau/fyndling-tei/{COMMIT}/{QUELL_PFAD}"
QUELL_SHA256 = "28a68047e91309debfad02365c0bef12c1674833cbceabca9c7f2af106cce369"
QUELLE_VORGABE = REPO / "temp" / "ron" / "rontzier.xml"  # temp/ ist gitignoriert

# Kinder und Attribute von div[@type='recipe']; alles andere bricht ab.
RECIPE_KINDER = {"head", "div"}
ORIGINAL_SPRACHEN = {"de-x-fnhd", "und"}  # "und" nur an ron-0627 und ron-0628
# Teile, die wegbleiben: {Element: Attribute} aller Nachfahren. So faellt bei einem neuen Stand
# der Quelle nichts still weg, was dort neu dazugekommen ist.
WEGGELASSEN = {
    "head": {},
    "translation": {"p": set()},
    "ingredients": {"list": {"type"}, "item": set(),
                    "ingredient": {"cert", "commodity", "en", "orig", "source"}},
    "back": {"div": {"type"}, "note": {"cert", "n", "resp", "subtype", "target", "type"},
             "list": {"type"}, "item": set(), "ptr": {"target", "type"}},
}
DIV_ATTRS = {
    "original": {"type", "xml:id", "xml:lang", "corresp"},
    "translation": {"type", "xml:id", "xml:lang", "corresp"},
    "ingredients": {"type"},
}
UMBRUCH_ATTRS = {"lb": {"break"}, "pb": {"n", "facs", "break"}}

PUNKT = "/.,:()"
# Buchstaben und Zeichen, die in einem <w> vorkommen duerfen (Bestand der Quelle).
WORTZEICHEN = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
                  "\u00df\u00e3\u00f1\u00f5\u00f6\u00fc\u0169\u017f\u0303\u0364\u0366\u1ebd'\u2e17")
TOKEN = re.compile(rf"[{re.escape(PUNKT)}]|[^\s{re.escape(PUNKT)}]+")
REZEPT_ID = re.compile(r"ron-(\d{4})([a-z]?)")


class HarterFehler(Exception):
    pass


def q(tag):
    return f"{{{TEI_NS}}}{tag}"


def lokal(el):
    if not isinstance(el.tag, str):
        raise HarterFehler("Kommentar oder Verarbeitungsanweisung im Rezeptteil")
    qn = etree.QName(el)
    if qn.namespace != TEI_NS:
        raise HarterFehler(f"Element ausserhalb des TEI-Namensraums: {el.tag}")
    return qn.localname


def pruefe_attribute(el, erlaubt, wo):
    for k in el.attrib:
        qn = etree.QName(k)
        name = f"xml:{qn.localname}" if qn.namespace == XML_NS else k
        if name not in erlaubt:
            raise HarterFehler(f"{wo}: <{lokal(el)}> hat unbekanntes Attribut {name!r}")


def nur_leerraum(s, wo):
    if s and s.strip():
        raise HarterFehler(f"{wo}: Text an unerwarteter Stelle: {s.strip()[:40]!r}")


def pruefe_weggelassenes(el, teil, wo):
    for e in el.iterdescendants():
        name = lokal(e)
        if name not in WEGGELASSEN[teil]:
            raise HarterFehler(f"{wo}: unbekanntes Element <{name}> in {teil}")
        pruefe_attribute(e, WEGGELASSEN[teil][name], f"{wo}, {teil}")


# ------------------------------------------------------------------ Quelle lesen


def lies_original(div, wo):
    """<div type="original"> -> (Text, [(Offset, art, break_no, n, facs)])."""
    kinder = list(div)
    if len(kinder) != 1 or lokal(kinder[0]) != "p":
        raise HarterFehler(f"{wo}: <div type='original'> hat nicht genau ein <p>")
    p = kinder[0]
    pruefe_attribute(p, set(), wo)
    nur_leerraum(div.text, wo)
    nur_leerraum(p.tail, wo)
    text, marken = p.text or "", []
    for e in p:
        name = lokal(e)
        if name not in UMBRUCH_ATTRS:
            raise HarterFehler(f"{wo}: unbekanntes Element <{name}> in der Transkription")
        pruefe_attribute(e, UMBRUCH_ATTRS[name], wo)
        if len(e) or e.text:
            raise HarterFehler(f"{wo}: <{name}> mit Inhalt")
        if e.get("break") not in (None, "no"):
            raise HarterFehler(f"{wo}: <{name} break={e.get('break')!r}> nicht vorgesehen")
        if name == "pb" and not re.fullmatch(r"\d+", e.get("n") or ""):
            raise HarterFehler(f"{wo}: <pb> ohne Seitenzahl: {e.get('n')!r}")
        marken.append((len(text), name, e.get("break") == "no", e.get("n"), e.get("facs")))
        text += e.tail or ""
    if not text.strip():
        raise HarterFehler(f"{wo}: leere Transkription")
    return text, marken


def lies_rezepte(wurzel):
    """-> Liste (n, Quell-ID, Text, Marken) in Quellfolge."""
    if [lokal(k) for k in wurzel] != ["teiHeader", "text"]:
        raise HarterFehler(f"Kinder von <TEI>: {[lokal(k) for k in wurzel]}, erwartet teiHeader, text")
    text = wurzel[1]
    if [lokal(k) for k in text] not in (["body"], ["body", "back"]):
        raise HarterFehler(f"Kinder von <text>: {[lokal(k) for k in text]}, erwartet body, back")
    for el in (wurzel, text, *text):
        pruefe_attribute(el, set(), lokal(el))
        nur_leerraum(el.text, lokal(el))
        for kind in el:
            nur_leerraum(kind.tail, lokal(el))
    body = text[0]
    for back in text[1:]:
        if [k.get("type") for k in back] != ["annotations"]:
            raise HarterFehler(f"Kinder von <back>: {[k.get('type') for k in back]}, erwartet annotations")
        pruefe_weggelassenes(back, "back", "back")
    rezepte, gesehen = [], set()
    for div in body:
        if lokal(div) != "div" or div.get("type") != "recipe":
            raise HarterFehler(f"unerwartetes <{lokal(div)} type={div.get('type')!r}> im <body>")
        pruefe_attribute(div, {"type", "xml:id"}, "body")
        quell_id = div.get(XML_ID) or ""
        m = REZEPT_ID.fullmatch(quell_id)
        if not m:
            raise HarterFehler(f"Rezept-ID {quell_id!r} passt nicht zu ron-NNNN[a]")
        if quell_id in gesehen:
            raise HarterFehler(f"doppelte Rezept-ID {quell_id}")
        gesehen.add(quell_id)
        nur_leerraum(div.text, quell_id)
        koepfe, originale = 0, []
        for kind in div:
            name = lokal(kind)
            if name not in RECIPE_KINDER:
                raise HarterFehler(f"{quell_id}: unbekanntes Element <{name}>")
            nur_leerraum(kind.tail, quell_id)
            if name == "head":
                pruefe_attribute(kind, set(), quell_id)
                pruefe_weggelassenes(kind, "head", quell_id)
                koepfe += 1
                continue
            typ = kind.get("type")
            if typ not in DIV_ATTRS:
                raise HarterFehler(f"{quell_id}: unbekannter Typ <div type={typ!r}>")
            pruefe_attribute(kind, DIV_ATTRS[typ], quell_id)
            if typ == "original":
                if kind.get(f"{{{XML_NS}}}lang") not in ORIGINAL_SPRACHEN:
                    raise HarterFehler(f"{quell_id}: Transkription mit unbekanntem oder ohne xml:lang")
                originale.append(kind)
            else:
                pruefe_weggelassenes(kind, typ, quell_id)
        if koepfe != 1:
            raise HarterFehler(f"{quell_id}: {koepfe} <head> statt 1 (dem modernen Titel)")
        if len(originale) != 1:
            raise HarterFehler(f"{quell_id}: {len(originale)} <div type='original'> statt 1")
        rezepte.append((f"{int(m[1])}{m[2]}", quell_id, *lies_original(originale[0], quell_id)))
    return rezepte


# ------------------------------------------------------------------ Tokens und TEI


def zerlege(text, wo):
    """Text -> [(art, zeichen, start, ende)], art in {"w", "pc"}."""
    tokens = []
    for m in TOKEN.finditer(text):
        t = m.group()
        if t in PUNKT:
            # Virgel und Klammern duerfen am Folgewort kleben, . , : nicht (sonst "1.5" u. ae.)
            folgt = text[m.end():m.end() + 1]
            if t in ".,:" and folgt and not folgt.isspace() and folgt not in PUNKT:
                raise HarterFehler(f"{wo}: {t!r} mitten in einer Zeichenfolge")
            tokens.append(("pc", t, m.start(), m.end()))
            continue
        fremd = set(t) - WORTZEICHEN
        if fremd:
            raise HarterFehler(f"{wo}: unbekanntes Zeichen {sorted(fremd)!r} in {t!r}")
        tokens.append(("w", t, m.start(), m.end()))
    return tokens


def E(eltern, tag, **attrs):
    el = etree.SubElement(eltern, q(tag))
    for k, v in attrs.items():
        el.set(k, v)
    return el


def baue_rezept(body, n, quell_id, text, marken, umbrueche, seiten):
    """Haengt ein <div type="recipe"> an und fuellt die Zeilen der beiden Tabellen."""
    div = E(body, "div", type="recipe", n=n)
    p = E(div, "p")
    basis = f"{SIGLE}_{quell_id.removeprefix('ron-')}"
    offen = list(marken)

    def setze_umbruch(art, nein, seite):
        el = E(p, art)
        if art == "pb":
            el.set("n", seite)
        elif nein:
            el.set("break", "no")

    for i, (art, zeichen, start, ende) in enumerate(zerlege(text, quell_id), 1):
        xid = f"{basis}_{i}"
        while offen and offen[0][0] <= start:
            _, name, nein, seite, facs = offen.pop(0)
            setze_umbruch(name, nein, seite)
            if name == "pb":
                seiten.append((seite, quell_id, xid, 0, facs or ""))
        el = E(p, art)
        el.set(XML_ID, xid)
        if art == "pc":
            el.set("join", "right" if zeichen == "(" else "left")
            el.text = zeichen
            continue
        # Marken im Wort: pb bleibt an seiner Stelle, lb kommt hinter das Wort
        dahinter, pos, letztes = [], start, None
        while offen and offen[0][0] < ende:
            off, name, nein, seite, facs = offen.pop(0)
            if not nein:
                raise HarterFehler(f"{quell_id}: Umbruch ohne break='no' im Wort {zeichen!r}")
            if name == "pb":
                stueck = text[pos:off]
                if letztes is None:
                    el.text = stueck
                else:
                    letztes.tail = stueck
                letztes, pos = E(el, "pb", n=seite), off
                seiten.append((seite, quell_id, xid, off - start, facs or ""))
            else:
                dahinter.append(name)
                umbrueche.append((xid, off - start, zeichen[:off - start], zeichen[off - start:]))
        rest = text[pos:ende]
        if letztes is None:
            el.text = rest
        else:
            letztes.tail = rest
        for name in dahinter:
            setze_umbruch(name, True, None)
    if offen:
        raise HarterFehler(f"{quell_id}: {len(offen)} Umbrueche hinter dem letzten Wort")


# ------------------------------------------------------------------ Kopf

HEADER = """<teiHeader xmlns="http://www.tei-c.org/ns/1.0">
    <fileDesc>
      <titleStmt>
        <title xml:lang="de">Kunstbuch von mancherley Essen</title>
        <author ref="#person_TBD">Frantz de Rontzier</author>
        <respStmt>
          <resp>digitale Zusammenführung, Annotation und semantische Klassifikation</resp>
          <orgName ref="contributors.xml#mhdbdb-team">MHDBDB-Team (vollständige Liste in contributors.xml)</orgName>
        </respStmt>
        <respStmt>
          <resp>Bearbeitung der Transkription</resp>
          <name ref="contributors.xml#contrib_053">Ralf René Vitasek</name>
        </respStmt>
      </titleStmt>
      <publicationStmt>
        <publisher>
          <orgName>Mittelhochdeutsche Begriffsdatenbank (MHDBDB)</orgName>
          <orgName>Paris Lodron Universität Salzburg</orgName>
          <address>
            <street>Erzabt-Klotz-Straße 1</street>
            <postCode>5020</postCode>
            <settlement>Salzburg</settlement>
            <country>Österreich</country>
          </address>
          <email>mhdbdb@plus.ac.at</email>
          <ptr target="https://mhdbdb.plus.ac.at"/>
        </publisher>
        <authority>
          <persName role="coordinator" ref="contributors.xml#contrib_003">
            <forename>Katharina</forename>
            <surname>Zeppezauer-Wachauer</surname>
          </persName>
          <persName role="founder" ref="contributors.xml#contrib_001">
            <forename>Klaus M.</forename>
            <surname>Schmidt</surname>
          </persName>
          <persName role="founder" ref="contributors.xml#contrib_002">
            <forename>Horst</forename>
            <surname>Pütz</surname>
          </persName>
        </authority>
        <availability>
          <licence target="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</licence>
          <p>Transkription (Rezepttext, Zeilen- und Seitenumbrüche) von Ralf René Vitasek, freigegeben unter CC BY 4.0 per Mail an Christian Steiner vom 07.12.2026, zuvor am 23.11.2026 unter jeder Lizenz, die das Projekt braucht (#730). Der Lizenzvermerk CC BY-SA 4.0 der Quelldatei nennt Übersetzung, Anmerkungen und Zutatenerschließung, die hier nicht übernommen sind. Der Druck von 1598 ist gemeinfrei, Seitenbilder sind nicht übernommen.</p>
        </availability>
        <date when="2026">2026</date>
      </publicationStmt>
      <sourceDesc>
        <msDesc>
          <msIdentifier corresp="works.xml#work_TBD">
            <idno type="sigle">{sigle}</idno>
            <msName xml:lang="de">Kunstbuch von mancherley Essen (Druck, Wolfenbüttel 1598, VD16 R 3016)</msName>
          </msIdentifier>
          <additional>
            <listBibl>
              <bibl type="print" xml:id="{sigle}_druck">
                <title>Kunſtbuch Von mancherley Eſſen/ Geſotten/ Gebraten/ Poſteten/ von Hirſchen/ Vogelen/ Wildtprat/ vnd andern Schaweſſen/ ſo auff Fuͤrſtlichen/ vnd andern Pancketen zuzurichten gehoͤrich: Geſtelt. durch Den Erbarn vnd Wolerfahren Meiſter Frantz de Rontzier/ Fuͤrſtlichen Braunſchweigiſchen beſtalten Mundtkoch. Dergleichen bißhero in druck nicht geſehen.</title>
                <date when="1598">1598</date>
                <idno type="VD16">R 3016</idno>
                <idno type="callNumber">Österreichische Nationalbibliothek Wien, Alt Prunk *44.S.114</idno>
                <idno type="catalogue">AC10258032</idno>
                <ref type="digitalFacsimile" target="https://iiif.onb.ac.at/presentation/ABO/Z180803003/manifest">Digitalisat der Österreichischen Nationalbibliothek (Austrian Books Online, IIIF-Manifest)</ref>
                <note type="imprint">Wolfenbüttel: Fürstliche Druckerei. Ein Druckername steht im Druck nicht. Bibliographische Angaben nach der Lieferung von Ralf René Vitasek (07.12.2026).</note>
                <note type="pagination">Der Druck zählt Seiten. Die Zählung springt von 504 auf 506, laut Bearbeiter ein Zählfehler des Drucks ohne Textverlust.</note>
              </bibl>
              <bibl type="facsimile" xml:id="{sigle}_faksimile" corresp="#{sigle}_druck">
                <title>Frantz de Rontzier: Kunstbuch von mancherley Essen. Faksimile der Ausgabe Wolfenbüttel 1598 nach dem Exemplar der Herzog August Bibliothek, Oe 540</title>
                <date when="1979">1979</date>
                <note type="provenance">Leipzig: Edition Leipzig 1979 (Bibliothek alter kulinarischer Werke), mit Beiheft von Manfred Lemmer. Vorlage der Seiten 531, 532, 535 und 536, die im Digitalisat der Österreichischen Nationalbibliothek fehlen.</note>
              </bibl>
              <bibl type="digitalIntermediary" xml:id="{sigle}_fyndling" corresp="#{sigle}_druck">
                <title>Fyndling TEI, Sammlung Kunstbuch von mancherley Essen (Fyndling.de)</title>
                <respStmt>
                  <resp>Transkription</resp>
                  <name>Ralf René Vitasek</name>
                </respStmt>
                <idno type="ORCID">0009-0007-4677-5679</idno>
                <ref target="https://github.com/neongrau/fyndling-tei/blob/{commit}/{pfad}"/>
                <note type="provenance">Repository neongrau/fyndling-tei, Commit {commit}, Datei {pfad}, sha256 {sha}. Konvertiert in das MHDBDB-Schema durch automatische Transformation (scripts/ingest/ron/01-convert-fyndling-to-mhdbdb.py, {datum}).</note>
                <note type="transcription">Texterkennung mit Kraken, Gegenlesung mit der Texterkennung der Österreichischen Nationalbibliothek, danach laut Bearbeiter alle 2.636 Rezepte am Seitenbild geprüft (Oktober bis Dezember 2026).</note>
                <note type="fidelity">Mechanische Konversion ohne Eingriff in Zeichen und Wortgrenzen. Übernommen ist nur die Transkription, nicht der moderne Titel, die Übersetzung, die Zutatenliste und die Anmerkungen der Quelle. Trennstellen im Wort stehen in ingest/ron/umbrueche.tsv, Verweise auf Seitenbilder in ingest/ron/seiten.tsv. In der Quelle fehlen die gedruckten Rezeptnummern sowie, soweit geprüft, Abschnittsüberschriften und Vorbemerkungen zu Rezeptgruppen, mindestens zwei Überschriften stehen im Rezepttext (scripts/ingest/ron/README.md, offene Frage 1). Titelblatt, Vorrede, Register und Kolophon liegen getrennt in sources/rontzier/.</note>
              </bibl>
            </listBibl>
          </additional>
        </msDesc>
      </sourceDesc>
    </fileDesc>
    <encodingDesc>
      <projectDesc>
        <p xml:lang="de">Die Annotationen der MHDBDB basieren auf kontrollierten Vokabularen und domänenspezifischen Ontologien.</p>
        <p xml:lang="en">The annotations of the MHDBDB are based on controlled vocabularies and domain-specific ontologies.</p>
      </projectDesc>
      <editorialDecl>
        <p xml:lang="de">Lokale Dateireferenzen (z.B. persons.xml#person_anonym, lexicon.xml#lemma_879) verweisen auf kontrollierte Vokabulare im authority-files Verzeichnis dieses Repositorys.</p>
        <normalization>
          <p xml:lang="de">Zeichen wie in der Transkription des Bearbeiters: langes s, überschriebene Buchstaben, u/v, i/j sowie Groß- und Kleinschreibung sind beibehalten, Abkürzungen und Nasalstriche nicht aufgelöst. Die Virgel ist beibehalten, der Leerraum um sie nicht diplomatisch erfasst. Zierinitialen stehen als gewöhnliche Buchstaben. Kolumnentitel, Kustoden, Bogensignaturen, Seitenzahlen und die gedruckten Rezeptnummern hat der Bearbeiter nach eigener Angabe nicht in den Text aufgenommen.</p>
          <p xml:lang="de">Zählung: div/@n ist die Position des Rezepts im gedruckten Gesamtregister nach der Zählung des Bearbeiters (1 bis 2678). 49 Nummern sind unbelegt, sieben Rezepte tragen eine Unternummer mit a.</p>
        </normalization>
      </editorialDecl>
      <classDecl>
        <taxonomy xml:id="genres">
          <bibl>Genreklassifikation gemäß der Textreihentypologie <ptr target="https://www.mhdbdb.sbg.ac.at/textreihen"/></bibl>
          <category xml:id="genre_TBD" corresp="genres.xml#genre_TBD">
            <gloss xml:lang="de">TBD (Vorschlag: Kochbuch, genre_dd3d7dd7)</gloss>
          </category>
        </taxonomy>
      </classDecl>
    </encodingDesc>
    <profileDesc>
      <langUsage>
        <language ident="gmh">Mittelhochdeutsch (pauschale Angabe des Korpus; der Druck von 1598 ist frühneuhochdeutsch, Sprachstufe offen, #118)</language>
      </langUsage>
      <particDesc>
        <listPerson>
          <person xml:id="person_TBD" corresp="persons.xml#person_TBD">
            <persName type="preferred">Frantz de Rontzier</persName>
            <idno type="GND">11980851X</idno>
            <idno type="wikidata">Q110432034</idno>
          </person>
        </listPerson>
      </particDesc>
    </profileDesc>
    <revisionDesc>
      <change when="{datum}" who="#mhdbdb-team">Stufe 0 (#730): Initiale Konversion aus neongrau/fyndling-tei, Commit {commit_kurz}, via scripts/ingest/ron/01-convert-fyndling-to-mhdbdb.py. Werk, Person und Gattung sind Platzhalter (TBD).</change>
    </revisionDesc>
  </teiHeader>"""


def baue_tei(rezepte, sha, datum):
    tei = etree.Element(q("TEI"), nsmap={None: TEI_NS})
    tei.set(XML_ID, SIGLE)
    tei.append(etree.fromstring(HEADER.format(
        sigle=SIGLE, commit=COMMIT, commit_kurz=COMMIT[:8], pfad=QUELL_PFAD, sha=sha, datum=datum)))
    body = E(E(tei, "text"), "body")
    umbrueche, seiten = [], []
    for rezept in rezepte:
        baue_rezept(body, *rezept, umbrueche, seiten)
    etree.indent(tei, space="  ")
    return tei, umbrueche, seiten


def schreibe_tsv(pfad, spalten, zeilen):
    felder = [[str(f) for f in z] for z in [spalten, *zeilen]]
    if any(c in f for z in felder for f in z for c in "\t\r\n"):
        raise HarterFehler(f"Tab oder Zeilenumbruch in einem Feld von {pfad.name}")
    pfad.write_text("".join("\t".join(z) + "\n" for z in felder), encoding="utf-8", newline="\n")


def hole_quelle(pfad, laden):
    if laden and not pfad.is_file():
        pfad.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(QUELL_URL, timeout=120) as antwort:
            pfad.write_bytes(antwort.read())
    if not pfad.is_file():
        raise HarterFehler(f"Quelle fehlt: {pfad} (mit --laden vom gepinnten Commit holen)")
    roh = pfad.read_bytes()
    sha = hashlib.sha256(roh).hexdigest()
    if sha != QUELL_SHA256:
        raise HarterFehler(f"sha256 der Quelle ist {sha}, gepinnt ist {QUELL_SHA256}")
    return roh, sha


def main():
    for strom in (sys.stdout, sys.stderr):
        strom.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quelle", type=Path, default=QUELLE_VORGABE, help="Vorgabe: temp/ron/rontzier.xml")
    ap.add_argument("--laden", action="store_true", help="fehlende Quelle vom gepinnten Commit holen")
    ap.add_argument("--ausgabe-dir", type=Path, default=REPO / "ingest" / "ron")
    ap.add_argument("--trocken", action="store_true", help="nichts schreiben")
    ap.add_argument("--datum", type=lambda s: datetime.date.fromisoformat(s).isoformat(),
                    default=datetime.date.today().isoformat(), help="JJJJ-MM-TT (Vorgabe: heute)")
    a = ap.parse_args()
    try:
        roh, sha = hole_quelle(a.quelle, a.laden)
        rezepte = lies_rezepte(etree.fromstring(roh, etree.XMLParser(resolve_entities=False)))
        tei, umbrueche, seiten = baue_tei(rezepte, sha, a.datum)
        rng = etree.RelaxNG(etree.parse(str(SCHEMA_RNG)))
        if not rng.validate(etree.ElementTree(tei)):
            raise HarterFehler("nicht schemavalide: " + "; ".join(
                f"{e.message}" for e in list(rng.error_log)[:5]))
        zahl = {t: sum(1 for _ in tei.iter(q(t))) for t in ("w", "pc", "lb", "pb")}
        print(f"{len(rezepte)} Rezepte, {zahl['w']} <w>, {zahl['pc']} <pc>, {zahl['lb']} <lb>, "
              f"{zahl['pb']} <pb>; {len(umbrueche)} Zeilen umbrueche.tsv, {len(seiten)} Zeilen seiten.tsv; "
              "valide gegen mhdbdb.rng")
        if a.trocken:
            print("(trocken: nichts geschrieben)")
            return 0
        tei.addprevious(etree.ProcessingInstruction(
            "xml-model", 'href="../../schema/mhdbdb.rng" type="application/xml" '
                         'schematypens="http://relaxng.org/ns/structure/1.0"'))
        tei.addprevious(etree.ProcessingInstruction(
            "xml-model", 'href="https://tei-c.org/release/xml/tei/custom/schema/relaxng/tei_all.rng"'))
        a.ausgabe_dir.mkdir(parents=True, exist_ok=True)
        pfad = a.ausgabe_dir / f"{SIGLE}.tei.xml"
        etree.ElementTree(tei).write(str(pfad), encoding="UTF-8", xml_declaration=True)
        schreibe_tsv(a.ausgabe_dir / "umbrueche.tsv", ["wort", "stelle", "vor", "nach"], umbrueche)
        schreibe_tsv(a.ausgabe_dir / "seiten.tsv", ["seite", "rezept", "token", "stelle", "facs"], seiten)
        print(f"Geschrieben: {pfad}, umbrueche.tsv, seiten.tsv. Weiter mit 02-pruefen.py")
    except HarterFehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
