#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Abschnittsgliederung von fuenf Texten ins Markup ziehen (WRB, MR1, MR2, NAR, SUB).

Issue: #358 (Entscheidung des Projektinhabers am 2026-12-12: "Umsetzen")

## Der Befund

Fuenf Texte tragen eine Verszaehlung (<l n>), die je Abschnitt neu bei 1
beginnt. Der Abschnitt steht aber nur in den Wort-IDs (Linecode-Felder, Felder
je Werk in docs/data/linecode-templates.csv), nicht im Markup. Wie beim
Willehalm (insert-div-chapters-358.py) wird das mechanisch nachgezogen. Die
Quelle der Nummer ist immer eine zweite, unabhaengige Angabe, gegen die
gemessen wird.

  WRB  Template ppa--hii   Blatt (pp), Spalte (a, 1-4), Zeile. 57 <pb> stehen,
       die Spalte fehlte. Eingefuegt wird <cb n type="manuscript"/> an jedem
       Spaltenwechsel, nach dem <pb>, vor dem <l> (Konvention von GWTK, EHB,
       CLV). Der Header sagt: "Die Nummerierung erfolgt nach Blatt und Spalte".
  MR1  Template zzpppv----hk   zz = Nummer der Minnerede. 15 Nummern, 7 <div>
       standen. Jede Nummer bekommt ihr eigenes <div type="number" n>; das
       umschliessende <p> wird an den Grenzen geteilt. Die Nummernzeile ("2 .
       minne und pfennig", als <supplied>-Tokens ohne <head>) und ein davor
       stehendes <pb> gehen mit der Nummer ins neue <div>.
  MR2  Template zzpppvl----ukh  zz = Nummer, 33 Nummern (die letzte ist der
       Anhang). Das <p> im body wird durch 32 <div type="number" n> mit je einem <p>
       ersetzt (Kinder behalten ihre Einrueckung; ohne <p> faellt die Nummernzeile
       aus <hi>/<supplied>/<pc> durch TEI-all); das 33. ist das bestehende <div>.
  NAR  Template aaa---hk   118 <div> mit <head> standen. Nur @n am <div>, aus
       der roemischen Zahl im <head> (nicht aus dem Feld aaa: 110a = Feld 111,
       110b = Feld 112, ab 111 laeuft es um 2 voraus). <div> ohne Zahl im
       <head> bekommen KEIN @n.
  SUB  Template uddss--h   7 Lieder, 21 Strophen. @n an den 21 <lg> (Strophe
       im Lied) und an den <div type="song"> (Lied). Lied 3 hing im <div> von
       Lied 2 und bekommt ein eigenes <div type="song" n="3">.

## Was nicht angefasst wird

Kein <w>, <pc>, <l>, <head>-Inhalt, keine xml:id, kein Lemma, nichts wird
verschoben. Gemeldet, nicht geloest (eigene Fragen, siehe Ausgabe):
  - MR1 Nr. 1: das <p> mit der Nummernzeile "1 . der minne gericht" steht vor
    dem <div> und bleibt dort
  - MR1 Nr. 7 und MR2 Nr. 33: die Ueberschrift im <head> traegt die Wort-IDs
    der vorigen Nummer
  - NAR: <div> ohne Zahl im <head>

## Invarianten (Abbruch bei Verletzung, es wird nichts geschrieben)

  - Die Folge aller Elemente ausser <div>, <p>, <cb> (Name, Attribute, Text,
    Tail; bei <lg> ohne @n) ist vor und nach dem Umbau identisch. Das deckt
    die <w>/<pc>-Folge (Positionszaehlung, CONTRACTS Paragraph B) und alle
    <l n> ab. Dazu der gesamte Text ohne Leerraum
  - Zahl der <div>, <p>, <cb>, <lg> nach dem Umbau = vorher + die Einfuegungen
  - Header und Serialisierung des Textteils sind byteidentisch, ausser den
    eingefuegten Zeilen (Probe vor dem Umbau, ein <change> im Header)
  - Jede Abweichung vom gemessenen Befund (Zahl der Anfaenge, fremdes Element
    an einer Grenze, Nummer springt) bricht ab

Usage:
  python scripts/insert-sections-358.py [--sigles WRB,MR1,MR2,NAR,SUB] [--dry-run]
"""

import argparse
from xml.sax.saxutils import escape
import csv
import re
import sys
from pathlib import Path

from lxml import etree

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

NS_TEI = "http://www.tei-c.org/ns/1.0"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
T = "{%s}" % NS_TEI
TOKENS = (T + "w", T + "pc")
CHANGE_DATUM = "2026-12-12"

# Templates, wie sie in docs/data/linecode-templates.csv stehen (Abgleich beim
# Start) und die Felder, die gebraucht werden.
TEMPLATES = {
    "WRB": ("00000000000ppa--hii", {"p": (11, 13), "a": (13, 14)}),
    "MR1": ("0000000zzpppv----hk", {"z": (7, 9)}),
    "MR2": ("00000zzpppvl----ukh", {"z": (5, 7)}),
    "NAR": ("00000000000aaa---hk", {"a": (11, 14)}),
    "SUB": ("00000000000uddss--h", {"d": (12, 14), "s": (14, 16)}),
}

BODY_MARK = b"\n  <text>"


def fail(sigle, msg):
    raise SystemExit("%s: %s Abbruch, nichts geschrieben." % (sigle, msg))


def ln(el):
    return etree.QName(el).localname if isinstance(el.tag, str) else None


def elems(parent):
    """Kindelemente; Kommentare und PIs kommen in diesen Texten nicht vor."""
    return [k for k in parent if isinstance(k.tag, str)]


def check_templates(csv_path):
    rows = list(csv.reader(open(csv_path, encoding="utf-8-sig"), delimiter=";"))
    hdr = rows[0]
    i_id, i_lc = hdr.index("ID"), hdr.index("LINECODE")
    for sigle, (tmpl, felder) in TEMPLATES.items():
        gef = [r[i_lc] for r in rows[1:] if len(r) > i_lc and r[i_id] == sigle]
        if gef != [tmpl]:
            raise SystemExit("%s: Template in %s ist %s, erwartet [%r]"
                             % (sigle, csv_path, gef, tmpl))
        for name, (a, b) in felder.items():
            if set(tmpl[a:b]) != {tmpl[a]} or tmpl[a] == "0":
                raise SystemExit("%s: Feld %s liegt nicht auf %s" % (sigle, name, (a, b)))


def feld(el, sigle, name):
    """Wert eines Linecode-Felds aus den Wort-IDs von el (None ohne Token).
    Alle Tokens muessen denselben Wert tragen."""
    tmpl, felder = TEMPLATES[sigle]
    a, b = felder[name]
    werte = set()
    for tok in el.iter(*TOKENS):
        tid = tok.get(XML_ID)
        if not tid:
            continue
        m = re.match(r"^%s_(\d+)_\d+$" % sigle, tid)
        if not m or len(m.group(1)) > len(tmpl):
            fail(sigle, "Wort-ID %r passt nicht zum Template." % tid)
        werte.add(m.group(1).zfill(len(tmpl))[a:b])
    if len(werte) > 1:
        fail(sigle, "<%s> (Zeile %s) traegt Tokens mit verschiedenem Feld %s: %s"
             % (ln(el), el.sourceline, name, sorted(werte)))
    return next(iter(werte)) if werte else None


def signatur(root):
    """Folge aller Elemente ausser <div>, <p>, <cb>; <lg> ohne @n."""
    out = []
    for e in root.iter():
        if not isinstance(e.tag, str):
            continue
        name = ln(e)
        if name in ("div", "p", "cb"):
            continue
        attr = dict(e.attrib)
        if name == "lg":
            attr.pop("n", None)
        out.append((name, tuple(sorted(attr.items())),
                    (e.text or "").strip(), (e.tail or "").strip()))
    return out


def gesamttext(root):
    return re.sub(r"\s+", "", "".join(root.itertext()))


def zaehlen(root):
    return {n: len(root.findall(".//tei:" + n, {"tei": NS_TEI}))
            for n in ("div", "p", "cb", "lg", "l", "w", "pc", "pb", "head")}


def serialize(tree, ende):
    """ende: der Zeilenschluss der Datei (b"\\n" oder b""); die Dateien des
    Korpus sind darin uneinheitlich, er bleibt wie er ist."""
    data = etree.tostring(tree, encoding="UTF-8", xml_declaration=True)
    return data.replace(b"?><TEI ", b"?>\n<TEI ") + ende


def nur_leerraum(sigle, root):
    """Strukturcontainer duerfen keinen eigenen Text tragen, sonst koennte ein
    Umbau Text verschieben."""
    body = root.find(".//tei:body", {"tei": NS_TEI})
    for e in body.iter(T + "div", T + "p", T + "body"):
        if (e.text or "").strip() or (e.tail or "").strip():
            fail(sigle, "<%s> Zeile %s traegt eigenen Text." % (ln(e), e.sourceline))


def neues_element(name, **attr):
    return etree.Element(T + name, attrib=attr)


# ---------------------------------------------------------------------------
# WRB: <cb> an jedem Spaltenwechsel
# ---------------------------------------------------------------------------

WRB_ERWARTET = {"spalten": 226, "seiten": 57, "pb_im_p": 56, "ohne_eins": [("24", "2", "12"), ("26", "1", "8")]}


def umbau_wrb(root):
    s = "WRB"
    body = root.find(".//tei:body", {"tei": NS_TEI})
    if root.find(".//tei:cb", {"tei": NS_TEI}) is not None:
        return {"uebersprungen": "hat bereits <cb>"}, {}
    kinder = elems(body)
    if [ln(k) for k in kinder] != ["div"] or [ln(k) for k in elems(kinder[0])] != ["head", "p"]:
        fail(s, "body hat nicht die erwartete Form div[head, p].")
    p = elems(kinder[0])[1]
    inhalt = elems(p)
    fremd = {ln(k) for k in inhalt} - {"pb", "l"}
    if fremd:
        fail(s, "<p> enthaelt ausser pb/l auch %s." % sorted(fremd))

    gruppen = []          # (l-Element, Blatt, Spalte, direkt davor <pb>?)
    letzt = None
    ohne_eins = []
    for i, k in enumerate(inhalt):
        if ln(k) != "l":
            continue
        pg, sp = feld(k, s, "p"), feld(k, s, "a")
        if pg is None:
            fail(s, "<l> Zeile %s ohne Token." % k.sourceline)
        if (pg, sp) == letzt:
            continue
        vor = inhalt[i - 1] if i else None
        pb_davor = vor is not None and ln(vor) == "pb"
        # Reihenfolge der Spalten
        if letzt is None:
            if (pg, sp) != ("01", "3"):
                fail(s, "Text beginnt auf Blatt/Spalte %s/%s, erwartet 01/3 (Header: 'Der Text beginnt auf 1/3')." % (pg, sp))
        else:
            if sp not in "1234":
                fail(s, "Spalte %s ausserhalb 1-4." % sp)
            if pg == letzt[0]:
                if int(sp) != int(letzt[1]) + 1:
                    fail(s, "Spaltenfolge %s -> %s auf Blatt %s." % (letzt[1], sp, pg))
                if pb_davor:
                    fail(s, "<pb> mitten im Blatt %s." % pg)
            else:
                if int(pg) != int(letzt[0]) + 1 or sp != "1" or letzt[1] != "4":
                    fail(s, "Blattwechsel %s/%s -> %s/%s." % (letzt[0], letzt[1], pg, sp))
                if not pb_davor:
                    fail(s, "Blattwechsel zu %s ohne <pb> davor." % pg)
        if pb_davor:
            if vor.get("n") != str(int(pg)):
                fail(s, "<pb n=%s> vor Blatt %s." % (vor.get("n"), pg))
        if k.get("n") != "1":
            ohne_eins.append((pg.lstrip("0"), sp, k.get("n")))
        gruppen.append((k, pg, sp))
        letzt = (pg, sp)

    seiten = {g[1] for g in gruppen}
    if (len(gruppen) != WRB_ERWARTET["spalten"] or len(seiten) != WRB_ERWARTET["seiten"]
            or len([k for k in inhalt if ln(k) == "pb"]) != WRB_ERWARTET["pb_im_p"]
            or ohne_eins != WRB_ERWARTET["ohne_eins"]):
        fail(s, "Befund weicht ab: %d Spalten (erwartet %d), %d Blaetter, ohne l@n=1: %s."
             % (len(gruppen), WRB_ERWARTET["spalten"], len(seiten), ohne_eins))

    for k, pg, sp in gruppen:
        vor = k.getprevious()
        einzug = vor.tail if vor is not None else p.text
        cb = neues_element("cb", n=sp, type="manuscript")
        cb.tail = einzug
        k.addprevious(cb)
    meldung = ["Spalten ohne l@n=1 (nach Prosaeinschub, Spaltenwechsel nach den Wort-IDs und dem pb): %s"
               % ", ".join("Blatt %s Spalte %s (l n=%s)" % x for x in ohne_eins),
               "Blatt 1: <cb n=\"3\"/> vor dem ersten Vers (Header: Text beginnt auf 1/3), "
               "das <pb n=\"1\"/> steht im <head>"]
    return {"cb": len(gruppen), "blaetter": len(seiten), "meldungen": meldung}, {"cb": len(gruppen)}


# ---------------------------------------------------------------------------
# MR1 und MR2: <div type="number" n>
# ---------------------------------------------------------------------------

def segmentiere(sigle, p):
    """Teilt die Kinder von p an jedem Wechsel des Feldes z in Nummern.
    Liefert [(z, [Elemente])]. Ein <pb> unmittelbar vor der Nummernzeile
    gehoert zur neuen Nummer. Gebrochene Grenzen brechen ab."""
    kinder = elems(p)
    if len(kinder) != len(list(p)):
        fail(sigle, "Kommentar oder PI im <p> Zeile %s." % p.sourceline)
    fremd = {ln(k) for k in kinder} - {"pb", "l", "supplied", "pc", "hi", "w"}
    if fremd:
        fail(sigle, "<p> Zeile %s enthaelt %s." % (p.sourceline, sorted(fremd)))
    zs = [feld(k, sigle, "z") for k in kinder]
    starts = []                       # Indizes der Grenzen
    cur = None
    for i, z in enumerate(zs):
        if z is None or z == cur:
            continue
        b = i
        while b > 0 and ln(kinder[b - 1]) == "pb" and (not starts or b - 1 > starts[-1]):
            b -= 1
        if cur is not None:
            if int(z) != int(cur) + 1:
                fail(sigle, "Nummer springt von %s auf %s (Zeile %s)." % (cur, z, kinder[i].sourceline))
            if b == 0 or ln(kinder[b - 1]) != "l":
                fail(sigle, "Vor Nummer %s steht kein <l> (Zeile %s)." % (z, kinder[i].sourceline))
        else:
            b = 0
            if any(ln(k) != "pb" for k in kinder[:i]):
                fail(sigle, "Vor der ersten Nummer steht Fremdes im <p>.")
        starts.append(b)
        cur = z
    segs = []
    for j, b in enumerate(starts):
        e = starts[j + 1] if j + 1 < len(starts) else len(kinder)
        z = zs[next(i for i in range(b, e) if zs[i] is not None)]
        teil = kinder[b:e]
        erstes_l = next((k for k in teil if ln(k) == "l"), None)
        if erstes_l is None or erstes_l.get("n") != "1":
            fail(sigle, "Nummer %s beginnt nicht mit <l n=\"1\"> (Zeile %s)." % (z, teil[0].sourceline))
        segs.append((z, teil))
    return segs


def teile_p(p, abschnitte):
    """Schneidet aus p die Abschnitte 1.. ab (je als neues <p> mit gleichen
    Attributen); der erste bleibt in p. Gibt die neuen <p> in Dokumentreihenfolge
    zurueck. Einrueckung: das neue <p> uebernimmt den Leerraum vor seinem ersten
    Kind, das letzte alte Kind den vor </p>."""
    neue = []
    schluss = elems(p)[-1].tail
    for teil in reversed(abschnitte[1:]):
        erstes = teil[0]
        vor = erstes.getprevious()
        np_ = etree.Element(p.tag, attrib=dict(p.attrib))
        np_.text = vor.tail
        for m in [erstes] + list(erstes.itersiblings()):
            np_.append(m)
        vor.tail = schluss
        neue.insert(0, np_)
    return neue


def umbau_mr(sigle, expected_n, body_p_aufteilen):
    def lauf(root):
        body = root.find(".//tei:body", {"tei": NS_TEI})
        vorhandene = [d for d in body.iter(T + "div") if d.get("type") == "number"]
        if vorhandene:
            return {"uebersprungen": "hat bereits <div type=number>"}, {}
        kinder = elems(body)
        if len(kinder) != len(list(body)):
            fail(sigle, "Kommentar oder PI im body.")
        einzug_kind = body.text
        meldungen = []
        divs_neu = 0
        p_neu = 0
        nummern = []
        ersetzt = 0

        for c in kinder:
            if ln(c) == "p":
                if not body_p_aufteilen:
                    # MR1: Nummernzeile vor dem ersten <div>, kein <l> darin
                    z = feld(c, sigle, "z")
                    if z is None or c.find(".//tei:l", {"tei": NS_TEI}) is not None:
                        fail(sigle, "body-<p> Zeile %s ist nicht die reine Nummernzeile." % c.sourceline)
                    meldungen.append(
                        "Nr. %d: das <p> mit der Nummernzeile (Zeile %d, 'supplied'-Tokens ohne <head>) "
                        "steht vor dem <div> und bleibt dort, ausserhalb jedes <div>"
                        % (int(z), c.sourceline))
                    continue
                segs = segmentiere(sigle, c)
                # MR2: das <p> im body durch eine <div>-Folge ersetzen. Die Kinder
                # (<hi>, <supplied>, <pc> der Nummernzeile) brauchen ein <p> als
                # Elternelement, sonst faellt TEI-all (Stage 1 von validate-corpus.py)
                # durch: also <div><p>...</p></div>. Die Kinder behalten ihre
                # Einrueckung (kein Diff ueber 9000 Zeilen), das neue <p> steht auf
                # der Ebene seiner Kinder.
                orig_tail = c.tail
                einzug_p = c.text
                lead = []
                for z, teil in segs:
                    lead.append(teil[0].getprevious().tail if teil[0].getprevious() is not None else c.text)
                divs = []
                for j, (z, teil) in enumerate(segs):
                    d = neues_element("div", type="number", n=str(int(z)))
                    d.text = einzug_p
                    np_ = etree.Element(c.tag, attrib=dict(c.attrib))
                    np_.text = lead[j]
                    for m in teil:
                        np_.append(m)
                    teil[-1].tail = einzug_p
                    np_.tail = einzug_kind
                    d.append(np_)
                    d.tail = einzug_kind
                    divs.append(d)
                    nummern.append(int(z))
                    p_neu += 1
                divs[-1].tail = orig_tail
                pos = list(body).index(c)
                body.remove(c)
                for off, d in enumerate(divs):
                    body.insert(pos + off, d)
                ersetzt += 1
                divs_neu += len(divs)
                continue

            if ln(c) != "div":
                fail(sigle, "body enthaelt <%s>." % ln(c))
            inh = elems(c)
            namen = [ln(k) for k in inh]
            if namen not in (["head", "p"], ["p"]):
                fail(sigle, "<div> Zeile %s hat Kinder %s." % (c.sourceline, namen))
            p = inh[-1]
            segs = segmentiere(sigle, p)
            z0 = int(segs[0][0])
            if c.get("type") or c.get("n"):
                fail(sigle, "<div> Zeile %s traegt schon @type/@n." % c.sourceline)
            if len(namen) == 2:
                kopf = " ".join("".join(inh[0].itertext()).split())
                m = re.match(r"^(\d+) \.", kopf)
                if m and int(m.group(1)) != z0:
                    fail(sigle, "<div> Zeile %s: Zahl im <head> %s, Feld z %d." % (c.sourceline, m.group(1), z0))
                kz = feld(inh[0], sigle, "z")
                if kz is not None and int(kz) != z0:
                    meldungen.append(
                        "Nr. %d (<div> Zeile %d): die Ueberschrift %r traegt die Wort-IDs von Nr. %d "
                        "(Feld z), steht aber vor dem Text von Nr. %d. Nicht verschoben."
                        % (z0, c.sourceline, kopf[:45], int(kz), z0))
            c.set("type", "number")
            c.set("n", str(z0))
            nummern.append(z0)
            if len(segs) > 1:
                neue_p = teile_p(p, [t for _, t in segs])
                orig_tail = c.tail
                einzug_p = c.text if namen == ["p"] else inh[0].tail
                schluss_div = p.tail
                c.tail = einzug_kind
                prev = c
                for j, np_ in enumerate(neue_p):
                    z = int(segs[j + 1][0])
                    d = neues_element("div", type="number", n=str(z))
                    d.text = einzug_p
                    d.append(np_)
                    np_.tail = schluss_div
                    d.tail = einzug_kind
                    prev.addnext(d)
                    prev = d
                    nummern.append(z)
                    divs_neu += 1
                    p_neu += 1
                prev.tail = orig_tail
        if sorted(nummern) != list(range(1, expected_n + 1)):
            fail(sigle, "Nummern %s, erwartet 1..%d." % (sorted(nummern)[:40], expected_n))
        return ({"div_type_number": len(nummern), "davon_neu": divs_neu, "p_neu": p_neu,
                 "body_p_ersetzt": ersetzt, "meldungen": meldungen},
                {"div": divs_neu, "p": p_neu - ersetzt})
    return lauf


# ---------------------------------------------------------------------------
# NAR: @n am Kapitel-div aus der roemischen Zahl im <head>
# ---------------------------------------------------------------------------

ROEM = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}


def roem_zahl(s):
    t = 0
    for i, ch in enumerate(s):
        v = ROEM[ch]
        t += -v if i + 1 < len(s) and ROEM[s[i + 1]] > v else v
    return t


def roem_kanonisch(n):
    out = ""
    for v, s in [(100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"),
                 (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]:
        while n >= v:
            out += s
            n -= v
    return out


NAR_ERWARTET = {"divs": 118, "mit_zahl": 113, "ohne_zahl": [1, 2, 3, 7, 118], "luecke": {4}, "suffix": {"110a", "110b"}}


def umbau_nar(root):
    s = "NAR"
    body = root.find(".//tei:body", {"tei": NS_TEI})
    divs = [k for k in elems(body)]
    if any(ln(d) != "div" for d in divs):
        fail(s, "body enthaelt Fremdes.")
    if any(d.get("n") for d in body.iter(T + "div")):
        return {"uebersprungen": "hat bereits div/@n"}, {}
    if len(divs) != NAR_ERWARTET["divs"]:
        fail(s, "%d <div> im body, erwartet %d." % (len(divs), NAR_ERWARTET["divs"]))
    werte = []
    ohne = []
    abweichend = []
    for i, d in enumerate(divs, 1):
        kopf = d.find("tei:head", {"tei": NS_TEI})
        text = " ".join("".join(kopf.itertext()).split()) if kopf is not None else ""
        m = re.match(r"^([ivxlc]+)([ab])? \.", text)
        if not m:
            ohne.append((i, d.sourceline, text[:50]))
            continue
        v = roem_zahl(m.group(1))
        if roem_kanonisch(v) != m.group(1):
            fail(s, "Roemische Zahl %r (Zeile %d) nicht kanonisch." % (m.group(1), d.sourceline))
        n = str(v) + (m.group(2) or "")
        werte.append((d, n, v))
        p = d.find("tei:p", {"tei": NS_TEI})
        a = feld(p, s, "a") if p is not None else None
        if a is None or int(a) != v:
            abweichend.append((n, a))
    if len(werte) != NAR_ERWARTET["mit_zahl"] or [o[0] for o in ohne] != NAR_ERWARTET["ohne_zahl"]:
        fail(s, "%d <div> mit Zahl, ohne Zahl an %s; erwartet %d und %s."
             % (len(werte), [o[0] for o in ohne], NAR_ERWARTET["mit_zahl"], NAR_ERWARTET["ohne_zahl"]))
    ns = [n for _, n, _ in werte]
    if len(set(ns)) != len(ns):
        fail(s, "Doppelte Nummer %s." % sorted(n for n in set(ns) if ns.count(n) > 1))
    grund = sorted({v for _, _, v in werte})
    fehlt = set(range(1, max(grund) + 1)) - set(grund)
    if fehlt != NAR_ERWARTET["luecke"] or {n for n in ns if not n.isdigit()} != NAR_ERWARTET["suffix"]:
        fail(s, "Folge der Zahlen: Luecken %s, Suffixe %s." % (sorted(fehlt), sorted(n for n in ns if not n.isdigit())))
    # Reihenfolge im Dokument aufsteigend (110, 110a, 110b, 111 ...)
    schluessel = [(v, n[len(str(v)):]) for _, n, v in werte]
    if schluessel != sorted(schluessel):
        fail(s, "Zahlen stehen nicht aufsteigend im Dokument.")
    if [(n, int(a)) for n, a in abweichend] != [("110a", 111), ("110b", 112), ("111", 113), ("112", 114)]:
        fail(s, "Abweichung zwischen Zahl im <head> und Feld aaa ist nicht die gemessene (110a=111, 110b=112, dann +2): %s." % abweichend)
    for d, n, _ in werte:
        d.set("n", n)
    meldungen = [
        "<div> ohne Zahl im <head>, kein @n gesetzt: " + "; ".join(
            "Nr. %d im body (Zeile %d, %r)" % o for o in ohne),
        "Zahl im <head> weicht vom Feld aaa der Wort-IDs ab bei %d von %d <div>: %s"
        % (len(abweichend), len(werte), ", ".join("%s (Feld %s)" % x for x in abweichend)),
        "Zahl 4 fehlt in der Folge 1-112: das <div> 'von nuwen funden' (Nr. 7 im body, Feld aaa = 004) "
        "traegt keine Zahl im <head>",
    ]
    return {"n_gesetzt": len(werte), "meldungen": meldungen}, {}


# ---------------------------------------------------------------------------
# SUB: @n an <lg> und <div type="song">, Lied 3 als eigenes <div>
# ---------------------------------------------------------------------------

def umbau_sub(root):
    s = "SUB"
    body = root.find(".//tei:body", {"tei": NS_TEI})
    if any(lg.get("n") for lg in body.iter(T + "lg")):
        return {"uebersprungen": "hat bereits lg/@n"}, {}
    divs = [k for k in elems(body) if ln(k) == "div"]
    if len(divs) != 6 or any(d.get("type") != "song" or d.get("n") for d in divs):
        fail(s, "%d <div>, erwartet 6 ohne @n mit type=song." % len(divs))
    einzug_kind = body.text
    lieder = []
    for d in divs:
        if [ln(k) for k in elems(d)] != ["lg"] * len(elems(d)) or len(list(d)) != len(elems(d)):
            fail(s, "<div> Zeile %d enthaelt ausser <lg> noch anderes." % d.sourceline)
        lieder.append(d)
    gesehen = []
    for d in lieder:
        lgs = elems(d)
        vorher = None
        for lg in lgs:
            if lg.get("type") != "stanza":
                fail(s, "<lg> Zeile %d ohne type=stanza." % lg.sourceline)
            dd, ss = feld(lg, s, "d"), feld(lg, s, "s")
            if dd is None or ss is None:
                fail(s, "<lg> Zeile %d ohne Token." % lg.sourceline)
            ls = elems(lg)
            for l in ls:
                if ln(l) == "l" and (feld(l, s, "d"), feld(l, s, "s")) not in {(dd, ss), (None, None)}:
                    fail(s, "<l> Zeile %d weicht von seinem <lg> ab." % l.sourceline)
            if ls[0].get("n") != "1":
                fail(s, "<lg> Zeile %d beginnt nicht mit l@n=1." % lg.sourceline)
            gesehen.append((int(dd), int(ss), lg))
    # Strophen je Lied 1..k lueckenlos, Lieder 1..7 aufsteigend
    lieder_nr = sorted({g[0] for g in gesehen})
    if lieder_nr != list(range(1, 8)) or len(gesehen) != 21:
        fail(s, "Lieder %s, %d Strophen, erwartet 1..7 und 21." % (lieder_nr, len(gesehen)))
    for nr in lieder_nr:
        stro = [g[1] for g in gesehen if g[0] == nr]
        if stro != list(range(1, len(stro) + 1)):
            fail(s, "Strophen in Lied %d: %s." % (nr, stro))
    if [g[:2] for g in gesehen] != sorted(g[:2] for g in gesehen):
        fail(s, "Strophen stehen nicht aufsteigend im Dokument.")
    # Lied 3 aus dem <div> von Lied 2 herausloesen
    lied2 = next(d for d in divs if {int(feld(lg, s, "d")) for lg in elems(d)} == {2, 3})
    teil3 = [lg for lg in elems(lied2) if int(feld(lg, s, "d")) == 3]
    teil2 = [lg for lg in elems(lied2) if int(feld(lg, s, "d")) == 2]
    if elems(lied2) != teil2 + teil3 or len(teil3) != 3 or len(teil2) != 3:
        fail(s, "Lied 2 und 3 liegen nicht als 3+3 Strophen hintereinander.")
    for d in divs:
        if d is not lied2:
            nrs = {int(feld(lg, s, "d")) for lg in elems(d)}
            if len(nrs) != 1:
                fail(s, "<div> Zeile %d enthaelt mehrere Lieder %s." % (d.sourceline, nrs))
    # neues <div>
    schluss = teil3[-1].tail
    vor = teil3[0].getprevious()
    neu = neues_element("div", type="song", n="3")
    neu.text = vor.tail
    for lg in teil3:
        neu.append(lg)
    teil2[-1].tail = schluss
    neu.tail = lied2.tail
    lied2.tail = einzug_kind
    lied2.addnext(neu)
    alle = [(d, {int(feld(lg, s, "d")) for lg in elems(d)}.pop()) for d in elems(body) if ln(d) == "div"]
    for d, nr in alle:
        d.set("n", str(nr))
    for dd, ss, lg in gesehen:
        lg.set("n", str(ss))
    if [d.get("n") for d, _ in alle] != [str(i) for i in range(1, 8)]:
        fail(s, "<div>-Nummern %s." % [d.get("n") for d, _ in alle])
    # Gegenprobe am Ergebnis, nicht an den Werten, aus denen es gesetzt wurde:
    # jede Strophe zaehlt 1..k im eigenen Lied, und Lied und Strophe stimmen
    # mit den Wort-IDs ihrer Verse ueberein
    for d, nr in alle:
        lgs = elems(d)
        if [g.get("n") for g in lgs] != [str(i) for i in range(1, len(lgs) + 1)]:
            fail(s, "Strophenzaehlung in Lied %d: %s." % (nr, [g.get("n") for g in lgs]))
        for g in lgs:
            for l in g.iter(T + "l"):
                ids = feld(l, s, "d"), feld(l, s, "s")
                if ids != (None, None) and (int(ids[0]), int(ids[1])) != (int(d.get("n")), int(g.get("n"))):
                    fail(s, "<l> Zeile %d: Wort-ID Lied/Strophe %s, Markup %s/%s." % (l.sourceline, ids, d.get("n"), g.get("n")))
    meldungen = ["Das <p> mit dem Titel 'ulrich von baumburg' steht vor dem ersten <div> und bleibt dort"]
    return {"lg_n": len(gesehen), "div_n": len(alle), "div_neu": 1, "meldungen": meldungen}, {"div": 1}


# ---------------------------------------------------------------------------

WERKE = {
    "WRB": (umbau_wrb, "#358: 226 Spaltenwechsel als cb ins Markup gezogen (Blatt 1 Spalte 3 bis Blatt 57 Spalte 4), aus Blatt und Spalte der Wort-IDs"),
    "MR1": (umbau_mr("MR1", 15, False), "#358: die 15 Nummern der Minnereden als div mit type number und n gegliedert (8 neue div, die p an den Grenzen geteilt)"),
    "MR2": (umbau_mr("MR2", 33, True), "#358: die 33 Nummern der Minnereden als div mit type number und n gegliedert (das p im body durch 32 div mit je einem p ersetzt)"),
    "NAR": (umbau_nar, "#358: n an den 113 Kapitel-div aus der römischen Zahl im head (1 bis 112 ohne 4, dazu 110a und 110b)"),
    "SUB": (umbau_sub, "#358: n an den 21 lg (Strophe im Lied) und den 7 div type song (Lied), Lied 3 als eigenes div"),
}


def bearbeite(pfad, sigle, dry_run):
    orig = pfad.read_bytes()
    if b"\r" in orig:
        fail(sigle, "Datei enthaelt CR.")
    tree = etree.parse(str(pfad), etree.XMLParser(remove_blank_text=False))
    root = tree.getroot()
    ende = b"\n" if orig.endswith(b"\n") else b""
    ser0 = serialize(tree, ende)
    if ser0[ser0.index(BODY_MARK):] != orig[orig.index(BODY_MARK):]:
        fail(sigle, "Serialisierung des Textteils ist nicht byteidentisch zum Original.")
    nur_leerraum(sigle, root)
    sig0, text0, z0 = signatur(root), gesamttext(root), zaehlen(root)

    funktion, change = WERKE[sigle]
    info, delta = funktion(root)
    if "uebersprungen" in info:
        return info

    sig1, text1, z1 = signatur(root), gesamttext(root), zaehlen(root)
    if sig0 != sig1:
        i = next((i for i, (a, b) in enumerate(zip(sig0, sig1)) if a != b), min(len(sig0), len(sig1)))
        fail(sigle, "Elementfolge veraendert (%d vs %d Elemente, erste Abweichung bei %d)." % (len(sig0), len(sig1), i))
    if text0 != text1:
        fail(sigle, "Gesamttext veraendert.")
    for name in ("l", "w", "pc", "pb", "head", "lg"):
        if z0[name] != z1[name]:
            fail(sigle, "Zahl der <%s> veraendert: %d -> %d." % (name, z0[name], z1[name]))
    for name in ("div", "p", "cb"):
        if z1[name] != z0[name] + delta.get(name, 0):
            fail(sigle, "Zahl der <%s>: %d -> %d, erwartet %+d." % (name, z0[name], z1[name], delta.get(name, 0)))
    info["zaehlung"] = {k: (z0[k], z1[k]) for k in ("div", "p", "cb", "lg", "l", "w", "pc", "pb") if z0[k] != z1[k] or k in ("l", "w", "pc")}

    ser1 = serialize(tree, ende)
    kopf = orig[:orig.index(BODY_MARK)]
    marke = b"\n    </revisionDesc>"
    if kopf.count(marke) != 1:
        fail(sigle, "revisionDesc nicht eindeutig.")
    eintrag = ('\n      <change when="%s" who="#editor">%s</change>' % (CHANGE_DATUM, escape(change))).encode("utf-8")
    neu = kopf.replace(marke, eintrag + marke) + ser1[ser1.index(BODY_MARK):]
    etree.fromstring(neu)    # wohlgeformt
    if not dry_run:
        pfad.write_bytes(neu)
    return info


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tei-dir", default="tei")
    ap.add_argument("--templates", default="docs/data/linecode-templates.csv")
    ap.add_argument("--sigles", default=",".join(WERKE))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    check_templates(args.templates)
    print("Modus: %s" % ("DRY-RUN" if args.dry_run else "SCHREIBEN"))
    for sigle in [s.strip() for s in args.sigles.split(",") if s.strip()]:
        if sigle not in WERKE:
            raise SystemExit("%s: unbekannte Sigle." % sigle)
        pfad = Path(args.tei_dir) / ("%s.tei.xml" % sigle)
        if not pfad.is_file():
            raise SystemExit("%s: %s fehlt" % (sigle, pfad))
        info = bearbeite(pfad, sigle, args.dry_run)
        meldungen = info.pop("meldungen", [])
        print("%-4s %s" % (sigle, info))
        for m in meldungen:
            print("     Meldung: %s" % m)


if __name__ == "__main__":
    main()
