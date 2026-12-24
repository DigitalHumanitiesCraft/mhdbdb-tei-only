#!/usr/bin/env python3
"""01-convert-fyndling-to-mhdbdb.py: Stufe 0 fuer das Meissnische Kuechenbuch, Cgm 4128 (#803).

Konvertiert die Transkription aus dem Buch-TEI von fyndling (neongrau/fyndling-tei,
tei/books/muenchner_cgm4128.xml, fester Commit) in das MHDBDB-Schema. Uebernommen wird je
Eintrag nur <div type="original">. Moderner Titel, Uebersetzung, Zutatenliste und Anmerkungen
sind Zugaben von fyndling und bleiben weg. Vorbild ist scripts/ingest/ron/ (#730, PR #865).

Mechanisch, ohne Eingriff in Buchstaben oder Wortgrenzen (Tabelle in README.md daneben):
  Leerraum trennt <w>; . , | werden <pc>; ein Bruch wie 1/2 ist ein <w>;
  od(er) = <w>od<expan>er</expan></w>; \\nach/ = <w><add place="above">nach</add></w>;
  [?] = <note type="transcription">Lesung unsicher</note> hinter dem Wort;
  <del> = <hi rend="line-through">; Zeile mit ## = <head> eines <div type="section">;
  = am Zeilenende vor <lb break="no"/>: ein Wort, Trennstelle samt Zeichen in umbrueche.tsv;
  […] im Wort und = in der Zeile bleiben als Zeichen stehen.
Ein unbekanntes Element oder Attribut in <text> ist ein harter Fehler, auch in den Teilen,
die wegbleiben, ebenso ein unbekanntes Zeichen in der Transkription. Den <teiHeader> der
Quelle liest das Skript nicht. Ob nichts verloren ging, prueft 02-pruefen.py unabhaengig davon.

Aufruf:
  python -P -E scripts/ingest/mek/01-convert-fyndling-to-mhdbdb.py --laden --datum 2026-12-23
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

# Vorschlag, noch nicht entschieden (README.md, offene Fragen). Wer sie aendert, aendert
# auch 02-pruefen.py und test_mek.py und erzeugt ingest/mek/ neu.
SIGLE = "MEK"

COMMIT = "b9098baa0bb5af087040905eaafb5884a623a6c2"
QUELL_PFAD = "tei/books/muenchner_cgm4128.xml"
QUELL_URL = f"https://raw.githubusercontent.com/neongrau/fyndling-tei/{COMMIT}/{QUELL_PFAD}"
QUELL_SHA256 = "cca6fc430af19f5ad5bb8b4676a9ddd4a3b8b8e39ace3e5dc938fc2c6d9212ad"
QUELLE_VORGABE = REPO / "temp" / "mek" / "muenchner_cgm4128.xml"  # temp/ ist gitignoriert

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
# Der Vorspann des Anhangs ist Text von fyndling, nicht der Handschrift. Er bleibt weg, muss aber
# genau so dastehen: Steht dort einmal etwas anderes, ist es zu lesen.
ANHANG_VORSPANN = ("Nachträge", "In der Reihenfolge der Handschrift. Einträge mit subtype=")

# Vorschlag zur Art der Nachtraege, am Text bestimmt (Claude Opus 5.6, 23.12.2026), nicht von
# Menschen geprueft. Er steht nur in eintraege.tsv, nicht im TEI.
NACHTRAG_ART = {
    "Heilmittel": {135, *range(137, 147), 148, 149, 151, 152, 154, *range(156, 165), 167, 168, 169},
    "Tierarznei": {133, 147, 165, 166, 170, 171},
    "Getränk": {150, 153},
    "Hausrezept (Farbe oder Metall)": {155},
    "unklar": {134, 136},
}

# Ein = am Zeilenende verlangt <lb break="no"/>. An dieser einen Stelle fehlt es in der Quelle
# ("hiefft= [?]" / "en"). Sie bleibt, wie sie dasteht: zwei Woerter, = im ersten (README.md).
TRENNUNG_OHNE_BREAK = {"m4128-143": "hiefft= [?]"}

PUNKT = ".,|"
# Zeichen, die in einem <w> vorkommen duerfen (Bestand der Quelle).
WORTZEICHEN = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
                  "\u00c4\u00d6\u00df\u00e4\u00f6\u00ff\u016d\u00bc\u00bd\u20b0\u2114+=")
TOKEN = re.compile(r"\[\?\]|\\(?P<add>[^\s\\/]+)/|\d+/\d+(?![\w/])|##|[" + re.escape(PUNKT)
                   + r"]|(?:\[\u2026\]|\([^\s()]*\)|[^\s\[" + re.escape(PUNKT) + r"])+")
UNSICHER = " [?]"
EINTRAG_ID = re.compile(r"m4128-(\d{3})")
SEITE = re.compile(r"\d+[rv]")


class HarterFehler(Exception):
    pass


def q(tag):
    return f"{{{TEI_NS}}}{tag}"


def lokal(el):
    if not isinstance(el.tag, str):
        raise HarterFehler("Kommentar oder Verarbeitungsanweisung im Text")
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


class Original:
    """Die Transkription eines Eintrags: ein String und, nach Offset, was darin markiert ist."""

    def __init__(self):
        self.text = ""
        self.marken = []      # (Offset, "lb"|"pb"|"gap", im_wort, Seite, facs)
        self.trennungen = []  # (Offset, Zeichen der Quelle am Zeilenende: "=" oder " [?]=")
        self.streichungen = []  # (Start, Ende)


def lies_original(div, wo):
    kinder = list(div)
    if len(kinder) != 1 or lokal(kinder[0]) != "p":
        raise HarterFehler(f"{wo}: <div type='original'> hat nicht genau ein <p>")
    p = kinder[0]
    pruefe_attribute(p, set(), wo)
    nur_leerraum(div.text, wo)
    nur_leerraum(p.tail, wo)
    o = Original()
    o.text = p.text or ""
    getrennt = False  # steht seit der letzten Trennung noch kein Buchstabe da?
    for e in p:
        name = lokal(e)
        if name in UMBRUCH_ATTRS:
            pruefe_attribute(e, UMBRUCH_ATTRS[name], wo)
            if len(e) or e.text:
                raise HarterFehler(f"{wo}: <{name}> mit Inhalt")
            if e.get("break") not in (None, "no"):
                raise HarterFehler(f"{wo}: <{name} break={e.get('break')!r}> nicht vorgesehen")
            if name == "pb" and not SEITE.fullmatch(e.get("n") or ""):
                raise HarterFehler(f"{wo}: <pb> ohne Blattangabe: {e.get('n')!r}")
            nein = e.get("break") == "no"
            if nein and not getrennt:
                o.text = o.text.rstrip()
                if not o.text.endswith("="):
                    raise HarterFehler(f"{wo}: <{name} break='no'> ohne = davor: {o.text[-20:]!r}")
                zeichen = UNSICHER + "=" if o.text.endswith(UNSICHER + "=") else "="
                o.text = o.text[:-len(zeichen)]
                o.trennungen.append((len(o.text), zeichen))
                getrennt = True
            elif not nein and (getrennt or re.search(r"=( \[\?\])?$", o.text.rstrip())) and not (
                    wo in TRENNUNG_OHNE_BREAK and o.text.rstrip().endswith(TRENNUNG_OHNE_BREAK[wo])):
                raise HarterFehler(f"{wo}: = am Zeilenende, aber <{name}> ohne break='no'")
            o.marken.append((len(o.text), name, nein, e.get("n"), e.get("facs")))
        elif name == "del":
            pruefe_attribute(e, set(), wo)
            start = len(o.text)
            o.text += e.text or ""
            for g in e:
                if lokal(g) != "gap":
                    raise HarterFehler(f"{wo}: unbekanntes Element <{lokal(g)}> in <del>")
                pruefe_attribute(g, {"reason"}, wo)
                if g.get("reason") != "illegible" or len(g) or g.text:
                    raise HarterFehler(f"{wo}: <gap reason={g.get('reason')!r}> nicht vorgesehen")
                o.marken.append((len(o.text), "gap", False, None, None))
                o.text += g.tail or ""
            o.streichungen.append((start, len(o.text)))
            getrennt = False
        else:
            raise HarterFehler(f"{wo}: unbekanntes Element <{name}> in der Transkription")
        tail = e.tail or ""
        if getrennt and tail.strip():
            if tail[0].isspace():
                raise HarterFehler(f"{wo}: Leerraum nach getrenntem Zeilenende")
            getrennt = False
        elif getrennt:
            tail = ""
        o.text += tail
    if getrennt:
        raise HarterFehler(f"{wo}: Trennung am Ende des Eintrags")
    if not o.text.strip():
        raise HarterFehler(f"{wo}: leere Transkription")
    return o


def lies_eintrag(div, im_anhang):
    """-> (Nummer, einzeln_geprueft, Original)."""
    if lokal(div) != "div" or div.get("type") != "recipe":
        raise HarterFehler(f"unerwartetes <{lokal(div)} type={div.get('type')!r}> neben den Eintraegen")
    quell_id = div.get(XML_ID) or ""
    m = EINTRAG_ID.fullmatch(quell_id)
    if not m:
        raise HarterFehler(f"ID {quell_id!r} passt nicht zu m4128-NNN")
    pruefe_attribute(div, {"type", "xml:id", "subtype", "n"} if im_anhang else {"type", "xml:id"}, quell_id)
    if div.get("subtype") not in (None, "transcription-only"):
        raise HarterFehler(f"{quell_id}: unbekannter subtype {div.get('subtype')!r}")
    if div.get("n") not in (None, str(int(m[1]))):
        raise HarterFehler(f"{quell_id}: @n={div.get('n')!r} passt nicht zur ID")
    nur_text = div.get("subtype") == "transcription-only"
    nur_leerraum(div.text, quell_id)
    koepfe, originale = 0, []
    for kind in div:
        name = lokal(kind)
        nur_leerraum(kind.tail, quell_id)
        if name == "head":
            pruefe_attribute(kind, set(), quell_id)
            pruefe_weggelassenes(kind, "head", quell_id)
            koepfe += 1
            continue
        if name != "div":
            raise HarterFehler(f"{quell_id}: unbekanntes Element <{name}>")
        typ = kind.get("type")
        if typ not in DIV_ATTRS:
            raise HarterFehler(f"{quell_id}: unbekannter Typ <div type={typ!r}>")
        pruefe_attribute(kind, DIV_ATTRS[typ], quell_id)
        if typ == "original":
            if kind.get(f"{{{XML_NS}}}lang") != "de-x-fnhd":
                raise HarterFehler(f"{quell_id}: Transkription mit unbekanntem oder ohne xml:lang")
            originale.append(kind)
        else:
            pruefe_weggelassenes(kind, typ, quell_id)
    if koepfe != (0 if nur_text else 1):
        raise HarterFehler(f"{quell_id}: {koepfe} <head> (erwartet: der moderne Titel, "
                           "bei transcription-only keiner)")
    if len(originale) != 1:
        raise HarterFehler(f"{quell_id}: {len(originale)} <div type='original'> statt 1")
    return int(m[1]), not nur_text, lies_original(originale[0], quell_id)


def lies_eintraege(wurzel):
    """-> (Eintraege des Hauptkochbuchs, Nachtraege), je Liste aus lies_eintrag."""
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
    for back in text[1:]:
        if [k.get("type") for k in back] != ["annotations"]:
            raise HarterFehler(f"Kinder von <back>: {[k.get('type') for k in back]}, erwartet annotations")
        pruefe_weggelassenes(back, "back", "back")
    haupt, nachtraege = [], []
    for div in text[0]:
        if nachtraege:
            raise HarterFehler("<body>: Eintrag hinter dem Anhang")
        if lokal(div) != "div" or div.get("type") != "appendix":
            haupt.append(lies_eintrag(div, False))
            continue
        pruefe_attribute(div, {"type"}, "appendix")
        nur_leerraum(div.text, "appendix")
        if [lokal(k) for k in div[:2]] != ["head", "p"] or any(len(k) or k.attrib for k in div[:2]) or \
                div[0].text != ANHANG_VORSPANN[0] or not (div[1].text or "").startswith(ANHANG_VORSPANN[1]):
            raise HarterFehler("appendix: Vorspann ist nicht der bekannte Text von fyndling")
        for kind in div:
            nur_leerraum(kind.tail, "appendix")
        nachtraege = [lies_eintrag(k, True) for k in div[2:]]
    nummern = [e[0] for e in haupt + nachtraege]
    if nummern != sorted(set(nummern)):
        raise HarterFehler("Eintraege doppelt oder nicht in der Reihenfolge ihrer Nummern")
    return haupt, nachtraege


# ------------------------------------------------------------------ Tokens und TEI


def pruefe_wort(t, wo):
    """Klammern muessen Aufloesungen im Wort sein, […] ein Verlust; der Rest ist WORTZEICHEN."""
    rest = re.sub(r"\(([^()]+)\)", r"\1", t.replace("[\u2026]", ""))
    fremd = set(rest) - WORTZEICHEN
    if fremd:
        raise HarterFehler(f"{wo}: unbekanntes Zeichen {sorted(fremd)!r} in {t!r}")
    if t.startswith("("):
        raise HarterFehler(f"{wo}: Klammer am Wortanfang, vielleicht keine Kuerzung: {t!r}")


def zerlege(text, wo):
    """Text -> [(art, zeichen, start, ende)], art in {"w", "bruch", "add", "pc", "unsicher", "titel"}."""
    tokens, pos = [], 0
    for m in TOKEN.finditer(text):
        nur_leerraum(text[pos:m.start()], wo)
        t, davor, folgt = m.group(), text[m.start() - 1:m.start()], text[m.end():m.end() + 1]
        pos = m.end()
        if t in PUNKT:
            if t != "." and folgt and not folgt.isspace() or t == "." and folgt.isalpha():
                raise HarterFehler(f"{wo}: {t!r} mitten in einer Zeichenfolge")
            art = "pc"
        elif t == "[?]":
            if davor != " " or not tokens or tokens[-1][0] not in ("w", "bruch", "add"):
                raise HarterFehler(f"{wo}: [?] steht nicht mit Leerzeichen hinter einem Wort")
            art = "unsicher"
        elif t == "##":
            art = "titel"
        else:
            if davor and not davor.isspace() and davor not in PUNKT:
                raise HarterFehler(f"{wo}: Zeichenfolge ohne Leerraum davor: {davor + t!r}")
            art = "add" if m["add"] else "bruch" if "/" in t else "w"
            if art != "bruch":
                pruefe_wort(m["add"] or t, wo)
        tokens.append((art, t, m.start(), m.end()))
    nur_leerraum(text[pos:], wo)
    return tokens


def E(eltern, tag, **attrs):
    el = etree.SubElement(eltern, q(tag))
    for k, v in attrs.items():
        el.set(k, v)
    return el


def haenge_text(el, s):
    if not s:
        return
    if len(el):
        el[-1].tail = (el[-1].tail or "") + s
    else:
        el.text = (el.text or "") + s


def fuelle_wort(el, zeichen, seiten_im_wort):
    """Schreibt das Wort in <w>: (er) wird <expan>, ein Blattwechsel <pb/> an seiner Stelle."""
    stellen = dict(seiten_im_wort)
    ziel = el
    for i, c in enumerate(zeichen):
        if i in stellen:
            if ziel is not el:
                raise HarterFehler("Blattwechsel in einer Kuerzungsaufloesung")
            E(el, "pb", n=stellen[i])
        if c == "(":
            ziel = E(el, "expan")
        elif c == ")":
            ziel = el
        else:
            haenge_text(ziel, c)


def baue_eintrag(eltern, nummer, o, umbrueche, seiten):
    """Haengt ein <div type="recipe"> an und fuellt die Zeilen der beiden Tabellen."""
    wo = f"m4128-{nummer:03d}"
    div = E(eltern, "div", type="recipe", n=str(nummer))
    stelle = {"block": E(div, "p"), "hi": None, "hi_ende": -1}
    trennungen = dict(o.trennungen)
    # Marken und Tokens in einer Folge; bei gleichem Offset die Marke zuerst
    tokens = zerlege(o.text, wo)
    offen = list(o.marken)
    n_token, wartende_seiten = 0, []

    def streichung(start, ende):
        """-> <hi> der Streichung, in der [start, ende) liegt, sonst None."""
        for a, b in o.streichungen:
            if a <= start and ende <= b:
                if stelle["hi_ende"] != b:
                    stelle["hi"], stelle["hi_ende"] = E(stelle["block"], "hi", rend="line-through"), b
                return stelle["hi"]
            if start < b and a < ende:
                raise HarterFehler(f"{wo}: Streichung endet mitten in {o.text[start:ende]!r}")
        return None

    def setze_marke(marke):
        off, name, _, seite, facs = marke
        if name == "gap":
            hi = streichung(off, off)
            if hi is None:
                raise HarterFehler(f"{wo}: <gap> ausserhalb einer Streichung")
            E(hi, "gap", reason="illegible")
            return
        if name == "lb" and lokal(stelle["block"]) == "head":
            stelle["block"] = E(stelle["block"].getparent(), "p")
        el = E(stelle["block"], name)
        if name == "pb":
            el.set("n", seite)
            wartende_seiten.append((seite, facs or ""))

    for art, zeichen, start, ende in tokens:
        if art == "titel":
            # Umbrueche unmittelbar vor ## gehoeren schon zur Ueberschrift
            davor = []
            while offen and offen[0][0] <= start:
                davor.append(offen.pop(0))
            if not davor or davor[-1][1] != "lb":
                raise HarterFehler(f"{wo}: ## steht nicht am Zeilenanfang")
            if lokal(stelle["block"]) == "head":
                raise HarterFehler(f"{wo}: ## unmittelbar nach einer Ueberschrift")
            kopf = E(E(div, "div", type="section"), "head")
            stelle["block"] = kopf
            for _, name, _, seite, facs in davor:
                el = E(kopf, name)
                if name == "pb":
                    el.set("n", seite)
                    wartende_seiten.append((seite, facs or ""))
            continue
        while offen and offen[0][0] <= start:
            if offen[0][2]:
                raise HarterFehler(f"{wo}: Trennung vor {zeichen!r} trennt kein Wort")
            setze_marke(offen.pop(0))
        ziel = streichung(start, ende)
        if ziel is None:
            ziel = stelle["block"]
        if art == "unsicher":
            E(ziel, "note", type="transcription").text = "Lesung unsicher"
            continue
        n_token += 1
        xid = f"{SIGLE}_{nummer:03d}_{n_token}"
        for seite, facs in wartende_seiten:
            seiten.append((seite, wo, xid, 0, facs))
        wartende_seiten.clear()
        el = E(ziel, "pc" if art == "pc" else "w")
        el.set(XML_ID, xid)
        if art == "pc":
            # ".2.": der erste Punkt gehoert zum Wort danach. Mehr als left und right kennt das Schema nicht
            frei_davor = o.text[:start][-1:].isspace()
            el.set("join", "right" if frei_davor and o.text[ende:ende + 1].strip() else "left")
            el.text = zeichen
            continue
        im_wort = []
        while offen and offen[0][0] < ende:
            im_wort.append(offen.pop(0))
        if art == "add":
            if im_wort:
                raise HarterFehler(f"{wo}: Umbruch in einem Nachtrag ueber der Zeile")
            fuelle_wort(E(el, "add", place="above"), zeichen[1:-1], [])
            continue
        # Offsets im Wort zaehlen die Klammern der Quelle nicht mit, denn die stehen nicht im TEI
        seiten_im_wort, lbs, vermerk = [], 0, False
        for off, name, nein, seite, facs in im_wort:
            if not nein:
                raise HarterFehler(f"{wo}: Umbruch ohne break='no' im Wort {zeichen!r}")
            i = off - start
            vor = re.sub(r"[()]", "", zeichen[:i])
            if name == "pb":
                seiten_im_wort.append((i, seite))
                seiten.append((seite, wo, xid, len(vor), facs or ""))
            else:
                umbrueche.append((xid, len(vor), vor, trennungen[off], re.sub(r"[()]", "", zeichen[i:])))
                vermerk = vermerk or trennungen[off] != "="
                lbs += 1
        fuelle_wort(el, zeichen, seiten_im_wort)
        for _ in range(lbs):
            E(ziel, "lb").set("break", "no")
        if vermerk:
            E(ziel, "note", type="transcription").text = "Lesung unsicher"
    if offen or wartende_seiten:
        raise HarterFehler(f"{wo}: Umbruch oder Luecke hinter dem letzten Wort")
    if lokal(stelle["block"]) == "head":
        raise HarterFehler(f"{wo}: Ueberschrift ohne Text danach")


# ------------------------------------------------------------------ Kopf

HEADER = """<teiHeader xmlns="http://www.tei-c.org/ns/1.0">
    <fileDesc>
      <titleStmt>
        <title xml:lang="de">Meißnisches Küchenbuch</title>
        <author ref="#person_TBD">Anonym</author>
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
          <p>Transkription von Ralf René Vitasek, freigegeben unter CC BY 4.0 (Lieferung vom 14.12.2026, #803). Der Lizenzvermerk CC BY-SA 4.0 der Quelldatei nennt Übersetzung, Anmerkungen und Zutatenerschließung, die hier nicht übernommen sind. Die Handschrift ist gemeinfrei, das Digitalisat der Bayerischen Staatsbibliothek trägt die Public Domain Mark 1.0. Bilder sind nicht übernommen.</p>
        </availability>
        <date when="2026">2026</date>
      </publicationStmt>
      <sourceDesc>
        <msDesc>
          <msIdentifier corresp="works.xml#work_TBD">
            <idno type="sigle">{sigle}</idno>
            <msName xml:lang="de">München, Bayerische Staatsbibliothek, Cgm 4128</msName>
          </msIdentifier>
          <additional>
            <listBibl>
              <bibl type="manuscript" xml:id="{sigle}_handschrift">
                <title>Ein sehr kostlich Küchenbuch (Meißnisches Küchenbuch)</title>
                <date when="1571">1571</date>
                <idno type="callNumber">München, Bayerische Staatsbibliothek, Cgm 4128</idno>
                <ref type="digitalFacsimile" target="https://api.digitale-sammlungen.de/iiif/presentation/v2/bsb00050561/manifest">Digitalisat der Bayerischen Staatsbibliothek, bsb00050561 (IIIF-Manifest)</ref>
                <note type="dating">1571 nach der Adressnotiz auf Bl. 65v und nach den Katalogen (BSB, Schmeller/Halm). Für das Hauptkochbuch selbst ist das Jahr nicht belegt.</note>
                <note type="hands">Hauptkochbuch Bl. 2r-42r von Hand A, Nachträge Bl. 42v-59v von mindestens vier weiteren Händen (B-E). Die Handwechsel innerhalb der Nachträge sind in der Quelle nicht ausgezeichnet. Papier, Quart, Kurrent. Angaben zur Handschrift nach der Lieferung von Ralf René Vitasek (14.12.2026, #803).</note>
              </bibl>
              <bibl type="digitalIntermediary" xml:id="{sigle}_fyndling" corresp="#{sigle}_handschrift">
                <title>Fyndling TEI, Meißnisches Küchenbuch (Fyndling.de)</title>
                <respStmt>
                  <resp>Transkription</resp>
                  <name>Ralf René Vitasek</name>
                </respStmt>
                <idno type="ORCID">0009-0007-4677-5679</idno>
                <ref target="https://github.com/neongrau/fyndling-tei/blob/{commit}/{pfad}"/>
                <note type="provenance">Repository neongrau/fyndling-tei, Commit {commit}, Datei {pfad}, sha256 {sha}. Konvertiert in das MHDBDB-Schema durch automatische Transformation (scripts/ingest/mek/01-convert-fyndling-to-mhdbdb.py, {datum}).</note>
                <note type="transcription">Am Bild gelesen, Bild 6 bis 26 auf Grundlage einer korrigierten Texterkennung mit Kraken. Danach Zeile für Zeile mit Kraken und einer zweiten Lesung (ChatGPT) verglichen.</note>
                <note type="review">Stand der Prüfung laut Bearbeiter (14.12.2026): Die 132 Einträge des Hauptkochbuchs und die Nachträge 150 und 153 sind einzeln geprüft. Die übrigen 37 Nachträge sind gelesen und gegengelesen, aber nicht einzeln geprüft. Eine Restfehlerquote ist nicht gemessen. Der Stand je Eintrag steht in ingest/mek/eintraege.tsv.</note>
                <note type="fidelity">Mechanische Konversion ohne Eingriff in Buchstaben und Wortgrenzen. Übernommen ist nur die Transkription, nicht der moderne Titel, die Übersetzung, die Zutatenliste und die Anmerkungen der Quelle. Trennstellen am Zeilenende stehen in ingest/mek/umbrueche.tsv, Verweise auf Seitenbilder in ingest/mek/seiten.tsv. In der Quelle fehlen Titelblatt, Kapitelüberschriften, Handwechsel, Randnotizen, der Vermerk von 1771 und die Adressnotiz von 1571 (Bl. 65v), sie stehen in einem Rohtext des Bearbeiters, der nicht vorliegt (scripts/ingest/mek/README.md).</note>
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
          <p xml:lang="de">Zeichen wie in der Transkription des Bearbeiters: u/v, i/j, ÿ, Groß- und Kleinschreibung und Interpunktion wie geschrieben, langes s als s. Das Zeichen ŭ ist kein Umlaut, sondern u mit dem Bogen, der u von n unterscheidet. Bei Hand A steht es einheitlich, auch bei den wenigen u ohne Bogen, in den Nachträgen dort, wo ein Bogen zu sehen ist. ö und ä stehen für ein eigenes Umlautzeichen. Hand A schreibt es nach Angabe der Quelle nicht überall, wo die Transkription ö hat.</p>
          <p xml:lang="de">expan: vom Bearbeiter aufgelöste Kürzung (in der Quelle runde Klammern). add mit place="above": Nachtrag über der Zeile. hi mit rend="line-through": Streichung in der Handschrift. note mit type="transcription" und dem Text „Lesung unsicher“: An dieser Stelle steht in der Quelle [?] für eine unsichere Lesung. Wie weit sie zurückreicht, sagt die Quelle nicht. Weitere Vorbehalte zur Lesung stehen in den Anmerkungen der Quelle, die nicht übernommen sind (scripts/ingest/mek/README.md). Die Zeichenfolge […] im Wort: unlesbare oder im Bund verlorene Stelle. gap: unlesbare Streichung. Das Trennzeichen = am Zeilenende steht nicht im Wort, sondern in ingest/mek/umbrueche.tsv. Eine Ausnahme ist hiefft= in Eintrag 143: Dort fehlt der Quelle die Auszeichnung der Trennung, das Wort ist deshalb nicht mit der nächsten Zeile verbunden.</p>
          <p xml:lang="de">Zählung: div/@n ist die Zählung des Bearbeiters, 1 bis 132 Hauptkochbuch, 133 bis 171 Nachträge. head in den Einträgen 155 und 164: Zeilen, die in der Quelle mit ## beginnen, hier als Zwischenüberschrift gedeutet. Der senkrechte Strich steht wie in der Quelle, wohl für Spalten oder Klammern der Handschrift.</p>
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
        <language ident="gmh">Mittelhochdeutsch (pauschale Angabe des Korpus; die Handschrift ist frühneuhochdeutsch. Die Quelle nennt sie nach dem Titelblatt ostmitteldeutsch, die Schreibsprache ist nach ihrer Angabe am Text noch nicht bestimmt. Sprachstufe offen, #118)</language>
      </langUsage>
      <particDesc>
        <listPerson>
          <person xml:id="person_TBD" corresp="persons.xml#person_TBD">
            <persName type="preferred">Anonym</persName>
          </person>
        </listPerson>
      </particDesc>
    </profileDesc>
    <revisionDesc>
      <change when="{datum}" who="#mhdbdb-team">Stufe 0 (#803): Initiale Konversion aus neongrau/fyndling-tei, Commit {commit_kurz}, via scripts/ingest/mek/01-convert-fyndling-to-mhdbdb.py. Werk, Person und Gattung sind Platzhalter (TBD).</change>
    </revisionDesc>
  </teiHeader>"""


def art_des_nachtrags(nummer):
    arten = [art for art, nummern in NACHTRAG_ART.items() if nummer in nummern]
    if len(arten) != 1:
        raise HarterFehler(f"Nachtrag {nummer}: {len(arten)} Arten in NACHTRAG_ART statt 1")
    return arten[0]


def baue_tei(haupt, nachtraege, sha, datum):
    tei = etree.Element(q("TEI"), nsmap={None: TEI_NS})
    tei.set(XML_ID, SIGLE)
    tei.append(etree.fromstring(HEADER.format(
        sigle=SIGLE, commit=COMMIT, commit_kurz=COMMIT[:8], pfad=QUELL_PFAD, sha=sha, datum=datum)))
    body = E(E(tei, "text"), "body")
    umbrueche, seiten, uebersicht, blatt = [], [], [], ""
    for teil, eintraege in (("Hauptkochbuch", haupt), ("Nachtrag", nachtraege)):
        if not eintraege:
            continue
        eltern = body if teil == "Hauptkochbuch" else E(body, "div", type="section")
        for nummer, einzeln, o in eintraege:
            baue_eintrag(eltern, nummer, o, umbrueche, seiten)
            blaetter = [m for m in o.marken if m[1] == "pb"]
            # Beginnt der Eintrag nicht mit einem Blattwechsel, steht er noch auf dem letzten Blatt
            beginn = blaetter[0][3] if blaetter and not o.text[:blaetter[0][0]].strip() else blatt
            if not beginn:
                raise HarterFehler(f"m4128-{nummer:03d}: kein Blatt bekannt")
            blatt = blaetter[-1][3] if blaetter else blatt
            uebersicht.append((nummer, f"m4128-{nummer:03d}", teil, beginn, "ja" if einzeln else "nein",
                               "Kochrezept" if teil == "Hauptkochbuch" else art_des_nachtrags(nummer)))
    etree.indent(tei, space="  ")
    for w in tei.iter(q("w")):  # die Einrueckung darf keinen Leerraum in Woerter bringen
        for e in w.iter():
            e.text = (e.text or "").strip() or None
            if e is not w:
                e.tail = (e.tail or "").strip() or None
    return tei, umbrueche, seiten, uebersicht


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
    ap.add_argument("--quelle", type=Path, default=QUELLE_VORGABE, help="Vorgabe: temp/mek/muenchner_cgm4128.xml")
    ap.add_argument("--laden", action="store_true", help="fehlende Quelle vom gepinnten Commit holen")
    ap.add_argument("--ausgabe-dir", type=Path, default=REPO / "ingest" / "mek")
    ap.add_argument("--trocken", action="store_true", help="nichts schreiben")
    ap.add_argument("--datum", type=lambda s: datetime.date.fromisoformat(s).isoformat(),
                    default=datetime.date.today().isoformat(), help="JJJJ-MM-TT (Vorgabe: heute)")
    a = ap.parse_args()
    try:
        roh, sha = hole_quelle(a.quelle, a.laden)
        haupt, nachtraege = lies_eintraege(etree.fromstring(roh, etree.XMLParser(resolve_entities=False)))
        tei, umbrueche, seiten, uebersicht = baue_tei(haupt, nachtraege, sha, a.datum)
        rng = etree.RelaxNG(etree.parse(str(SCHEMA_RNG)))
        if not rng.validate(etree.ElementTree(tei)):
            raise HarterFehler("nicht schemavalide: " + "; ".join(
                f"{e.message}" for e in list(rng.error_log)[:5]))
        text = tei.find(q("text"))
        zahl = {t: sum(1 for _ in text.iter(q(t))) for t in ("w", "pc", "lb", "pb")}
        print(f"{len(uebersicht)} Eintraege ({len(haupt)}+{len(nachtraege)}), {zahl['w']} <w>, {zahl['pc']} <pc>, "
              f"{zahl['lb']} <lb>, {zahl['pb']} <pb>; {len(umbrueche)} Zeilen umbrueche.tsv, "
              f"{len(seiten)} Zeilen seiten.tsv; valide gegen mhdbdb.rng")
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
        schreibe_tsv(a.ausgabe_dir / "umbrueche.tsv", ["wort", "stelle", "vor", "zeichen", "nach"], umbrueche)
        schreibe_tsv(a.ausgabe_dir / "seiten.tsv", ["seite", "eintrag", "token", "stelle", "facs"], seiten)
        schreibe_tsv(a.ausgabe_dir / "eintraege.tsv",
                     ["n", "quelle", "teil", "blatt", "einzeln_geprueft", "art_vorschlag"], uebersicht)
        print(f"Geschrieben: {pfad} und drei Tabellen. Weiter mit 02-pruefen.py")
    except HarterFehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
