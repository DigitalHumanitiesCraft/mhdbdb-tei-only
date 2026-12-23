#!/usr/bin/env python3
"""10-lemma.py: Phase 1 (Lemma) fuer den CoReMA-Pilot, buchweise (#139).

Vorbild sind scripts/ingest/bre/10 bis 13; Normalisierung, Lexikon und TSV-Helfer kommen von dort
(bre_annot.py). Schritte, je Buch:

  assign       Auto-Match gegen variants.xml: genau ein Lemma -> @lemmaRef, mehrere ->
               <SIGLE>.lemma-pending.tsv, keines -> <SIGLE>.lemma-unmatched.tsv. Stufen nach der
               Haeufigkeit der normalisierten Form im Buch: >= 3 bulk, 2 instance, 1 hapax.
               Korrekturen aus <SIGLE>.lemma-korrektur.tsv gehen vor.
  batches      Arbeitsdateien fuer die LLM-Entscheidungen nach temp/cor-batches/ (gitignoriert)
  uebernehmen  Antworten aus temp/cor-entscheidungen/ pruefen -> <SIGLE>.lemma-bulk.tsv (je Form)
               und <SIGLE>.lemma-patch.tsv (je xml_id, geht vor)
  autopruefung Urteile ueber die Auto-Treffer mit hoechstens AUTO_MAX Korpusbelegen aus
               temp/cor-entscheidungen/ pruefen -> <SIGLE>.lemma-auto.tsv
  batches --stufe ohne, uebernehmen --stufe ohne
               Formen ohne Treffer, mit Vorschlaegen aus grob angeglichener Schreibung und allen
               Belegen -> <SIGLE>.lemma-ohne.tsv (je Form, Ausnahmen je xml_id). assign setzt sie
  apply        Entscheidungen als @lemmaRef ins TEI und in die Pending-TSV, Korrekturen gehen vor
  pruefpaket   was ein Mensch ansehen soll -> <SIGLE>.lemma-pruefpaket.tsv: entschiedene Woerter ohne
               Lemma, jede Entscheidung mit low und jede Korrektur unter high, mit leerer Spalte antwort.
               Warnt, wenn eine unsichere Entscheidung aus lemma-ohne.tsv darin fehlt
  quellabgleich  Lemmata gegen die Auszeichnung von Zutat, Geraet und Speise (Q-ID) in
               <SIGLE>.annotationen.tsv halten, gibt nur aus. Ein Hinweis, kein Goldstandard
  messen       nur M11: gegen die Lemmata von GSP, derselben Handschrift nach der Ausgabe Hajek. Nur vor der
               ersten Korrektur: gemessen am Stand 04d811d94, Ergebnis im README

AUSSCHLUSS: variants.xml ist aus dem Korpus abgeleitet. Fuer M11 enthaelt es ueber GSP und DES2
(work_205) die Loesungen, an denen gemessen wird (GSP bis 21.12.2026, siehe ZUSATZ). Deren Belege
werden deshalb abgezogen, und ein
Paar Form/Lemma, das nur dort belegt ist, ist kein Kandidat. Das gilt auch fuer die
Kandidatenlisten der LLM-Entscheidungen. Seit dem Umzug der vier Buecher nach tei/ (17.12.2026)
stehen auch ihre eigenen Belege in variants.xml. Fuer diese vier werden sie alle abgezogen: sonst
bestaetigte ein Buch sich selbst, und die Entscheidungen in phase1/, die auf der Einteilung ohne sie
beruhen, passten nicht mehr. Ein Buch ausserhalb von PILOT darf sie als Belege nutzen. Abgezogen
wird wie extract-variants.py zaehlt: nur Woerter mit @lemmaRef und einem Variantentyp in @corresp.

ZUSATZ: GSP zaehlt seit dem 21.12.2026 nicht mehr zum Korpus (corpus_files.ERSETZT). Die Entscheidungen
zu BS1, GR1 und W1 beruhen aber auf einem Nachschlagewerk mit seinen Belegen, deshalb kommen sie dort
wieder dazu. Gezaehlt wird jedes lemmatisierte Wort: wo nur GSP die Schreibung unter dem Lemma
belegte, fehlt ihm seither der Variantentyp. Fuer M11 bleibt GSP draussen, wie zuvor durch AUSSCHLUSS.

Anders als bei BRE wird <w> in <head> mitlemmatisiert: die Rezepttitel gehoeren zum Text, und GSP
haelt es ebenso.

AUTO-TREFFER: Ein einziger Kandidat heisst nur, dass die Form im Korpus unter keinem anderen Lemma
steht. In M11 hatten alle an GSP erkannten falschen Auto-Treffer hoechstens 11 Belege. Deshalb wird
jede Form mit hoechstens AUTO_MAX Belegen am Kontext geprueft (batches --stufe auto, dann
autopruefung), bevor assign sie setzt. Fuer W1 reicht das nicht: weisz oder pach haben mehr Belege
und sind doch falsch. Formen ueber der Schwelle sieht die Session selbst durch (README). Eine beanstandete Form braucht eine Zeile in der Korrektur: je Form oder je
xml_id (geht vor), leeres resolved nimmt das Lemma weg. Korrigiert werden darf jeder Auto-Treffer,
auch einer mit mehr Belegen, und jedes mehrdeutige Wort: dessen richtiges Lemma kann unter den
Kandidaten fehlen (mues als Speise), dann ist die Antwort der LLM-Stufe ein abstain. Eine Korrektur
ersetzt oder entfernt auch ein schon gesetztes @lemmaRef. Jeder andere Widerspruch zum TEI ist ein
harter Fehler, auch eine zurueckgenommene Korrektur: dann das TEI aus Git zurueckholen und neu setzen.

Aufruf: python -P -E scripts/ingest/cor/10-lemma.py <schritt> [<schritt> ...] --buch m11|...|alle
Mehrere Schritte und --buch alle laufen nacheinander in einem Prozess, je Buch alle Schritte, und
laden Lexikon und variants.xml nur einmal. Der erste harte Fehler beendet den Aufruf; was davor
geschrieben wurde, bleibt.
"""
import argparse
import collections
import difflib
import functools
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
PILOT = ("COR_BS1", "COR_GR1", "COR_M11", "COR_W1")
AUSSCHLUSS = {"bs1": PILOT, "gr1": PILOT, "m11": ("DES2",) + PILOT, "w1": PILOT}
# Aus dem Korpus genommene Texte, deren Belege beim Entscheiden noch mitzaehlten (docstring)
ZUSATZ = {"bs1": ("GSP",), "gr1": ("GSP",), "w1": ("GSP",)}
GOLD = {"m11": "GSP"}

RE_ROEMISCH = re.compile(r"^[IVXLCM]+$")
RE_LEMMA = re.compile(r"\b(lemma_\d+)\b")
RE_TYP = re.compile(r"^variants\.xml#type_\d+$")
LEMMA_ZAHL = "lemma_13826"
AUSSERHALB = "[außerhalb der Kandidaten] "
BATCH, MAX_BELEGE, SEED = 50, 12, 139
AUTO_MAX, AUTO_BELEGE = 20, 6
ABGLEICH, ABGLEICH_WOERTER = ("ingredient", "tool", "dish"), 4
ANNOTATION = ["einheit", "art", "von", "bis", "n_w", "attribute", "text"]
URTEILE = {"passt", "falsch", "gemischt", "unklar"}
MAX_VORSCHLAEGE = 8
# nur fuer die Vorschlaege der Stufe ohne: bairische Schreibungen auf eine grobe Form, Reihenfolge traegt
GROB = [("sch", "s"), ("ph", "f"), ("pf", "f"), ("cz", "z"), ("tz", "z"), ("sz", "s"), ("ch", "k"), ("th", "t"), ("dt", "t"),
        ("y", "i"), ("j", "i"), ("aw", "u"), ("ew", "u"), ("au", "u"), ("ou", "u"), ("eu", "u"), ("iu", "u"), ("uo", "u"),
        ("ue", "u"), ("oe", "o"), ("ea", "e"), ("ae", "e"), ("ai", "i"), ("ei", "i"), ("ie", "i"), ("v", "f"), ("w", "b"),
        ("p", "b"), ("d", "t"), ("g", "k"), ("c", "k"), ("q", "k"), ("z", "s")]

PENDING = ["xml_id", "form", "norm", "kontext", "anzahl", "stufe", "kandidaten", "resolved_lemma",
           "decision_type", "confidence", "reviewer", "begruendung"]
UNMATCHED = ["norm", "anzahl", "formen", "beispiel_xml_id", "beispiel_kontext"]
BULK = ["schluessel", "anzahl", "resolved", "decision_type", "confidence", "reviewer", "begruendung"]
PATCH = ["xml_id", "form", "resolved", "decision_type", "confidence", "reviewer", "begruendung", "quelle"]
AUTO = ["schluessel", "anzahl", "lemma", "korpusbelege", "urteil", "vorschlag", "ausnahmen", "reviewer",
        "begruendung"]
PAKET = ["form", "anzahl", "lemma", "confidence", "begruendung", "belege", "antwort"]
KORREKTUR = ["schluessel", "resolved", "decision_type", "confidence", "reviewer", "begruendung"]


def tsv(sigle, was):
    return PHASE1 / f"{sigle}.lemma-{was}.tsv"


def tei(sigle):
    return REPO / "tei" / f"{sigle}.tei.xml"


def stufe(n):
    return "bulk" if n >= 3 else ("instance" if n == 2 else "hapax")


def nachschlagewerk(ausschluss, zusatz=()):
    """norm -> {lemma: Korpusbelege}, ohne die Belege der Texte in ausschluss, mit denen in zusatz."""
    voll, _ = ba.lade_varianten()
    voll = {n: dict(c) for n, c in voll.items()}
    for sigle in zusatz:
        for w in ba.lies(tei(sigle)).getroot().iter(ba.T + "w"):
            ref, form = (w.get("lemmaRef") or "").split("#")[-1], ba.wort(w)
            if ref and form:
                c = voll.setdefault(ba.norm(form), {})
                c[ref] = c.get(ref, 0) + 1
    if not ausschluss:
        return voll, 0
    ab = collections.Counter()
    for sigle in ausschluss:
        pfad = tei(sigle)
        if not pfad.is_file():
            raise HarterFehler(f"AUSSCHLUSS: {pfad} fehlt")
        for w in ba.lies(pfad).getroot().iter(ba.T + "w"):
            ref, form = (w.get("lemmaRef") or "").split("#")[-1], ba.wort(w)
            if ref and form:
                ab[(ba.norm(form), ref)] += sum(1 for c in (w.get("corresp") or "").split() if RE_TYP.match(c))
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


def setze(w, ziel):
    """@lemmaRef setzen oder (ziel leer) entfernen. Wechselt das Lemma, fallen der Variantentyp in
    @corresp und die Bedeutung in @ana mit: sie gehoeren zum alten Lemma. 11-corresp.py und 12-sense.py
    setzen die neuen."""
    if w.get("lemmaRef") == (ziel or None):
        return
    for a in ("lemmaRef", "corresp", "ana"):
        w.attrib.pop(a, None)
    if ziel:
        w.set("lemmaRef", ziel)


def kandidat(form, lex):
    """-> (eindeutiges Lemma oder None, Kandidaten {lemma: n})."""
    if RE_ROEMISCH.match(form):
        return LEMMA_ZAHL, {}
    k = lex.get(ba.norm(form), {})
    return (next(iter(k)) if len(k) == 1 else None), k


def auto_gruppen(sigle, lex):
    """norm -> (Lemma, Korpusbelege, Woerter) fuer die Auto-Treffer mit hoechstens AUTO_MAX Belegen."""
    out = {}
    for t in ba.tokens(ba.lies(tei(sigle))):
        eindeutig, kand = kandidat(t["form"], lex)
        if eindeutig and kand and kand[eindeutig] <= AUTO_MAX:
            out.setdefault(ba.norm(t["form"]), (eindeutig, kand[eindeutig], []))[2].append(t)
    return dict(sorted(out.items(), key=lambda x: (-len(x[1][2]), x[0])))


def autopruefung(buch, sigle, a):
    if not a.reviewer or not ba.RE_REVIEWER.match(a.reviewer):
        raise HarterFehler("--reviewer llm:<modell> fehlt")
    gruppen = auto_gruppen(sigle, nachschlagewerk(AUSSCHLUSS.get(buch, ()), ZUSATZ.get(buch, ()))[0])
    lexikon, zeilen = ba.lade_lexikon(), {}
    for pfad in sorted(ANTWORTEN.glob(f"{sigle}-auto-*.tsv")):
        for i, r in enumerate(ba.lies_tsv(pfad, ["schluessel", "urteil", "vorschlag", "ausnahmen",
                                                 "begruendung"]), 2):
            n, urteil = r["schluessel"], r["urteil"].strip()
            if n not in gruppen or n in zeilen:
                raise HarterFehler(f"{pfad.name}:{i}: {n!r} ist keine Auto-Gruppe oder doppelt")
            if urteil not in URTEILE:
                raise HarterFehler(f"{pfad.name}:{i}: urteil {urteil!r}")
            if None in r.values():  # bei "passt" duerfen die leeren Spalten am Ende fehlen
                if urteil != "passt":
                    raise HarterFehler(f"{pfad.name}:{i}: zu wenige Spalten bei urteil {urteil}")
                r = {k: v or "" for k, v in r.items()}
            lid, belege, ts = gruppen[n]
            fremd = set(r["ausnahmen"].split()) - {t["id"] for t in ts}
            if fremd or (urteil == "gemischt") != bool(r["ausnahmen"].split()):
                raise HarterFehler(f"{pfad.name}:{i}: ausnahmen {r['ausnahmen']!r} zu urteil {urteil}")
            zeilen[n] = {"schluessel": n, "anzahl": len(ts), "lemma": ba.lemma_label(lid, lexikon),
                         "korpusbelege": belege, "urteil": urteil, "vorschlag": r["vorschlag"].strip(),
                         "ausnahmen": r["ausnahmen"].strip(), "reviewer": a.reviewer,
                         "begruendung": r["begruendung"].strip()}
    if set(gruppen) - set(zeilen):
        fehlt = sorted(set(gruppen) - set(zeilen))
        raise HarterFehler(f"auto: {len(fehlt)} von {len(gruppen)} Formen ohne Urteil, z.B. {fehlt[:3]}")
    ba.schreibe_tsv(tsv(sigle, "auto"), AUTO, [zeilen[n] for n in gruppen])
    z = collections.Counter(r["urteil"] for r in zeilen.values())
    print(f"{sigle}: {len(zeilen)} Formen mit hoechstens {AUTO_MAX} Belegen geprueft: "
          + ", ".join(f"{k} {v}" for k, v in sorted(z.items())))


def korrekturen(sigle, lexikon, was="korrektur"):
    """<SIGLE>.lemma-korrektur.tsv oder -ohne.tsv -> {norm oder xml_id: Zeile}."""
    korr, name = {}, "Korrektur" if was == "korrektur" else f"lemma-{was}.tsv"
    if not tsv(sigle, was).is_file():
        return korr
    for r in ba.lies_tsv(tsv(sigle, was), KORREKTUR if was == "korrektur" else BULK):
        if r["schluessel"] in korr:
            raise HarterFehler(f"{name}: {r['schluessel']!r} doppelt")
        if r["resolved"] and r["resolved"] not in lexikon:
            raise HarterFehler(f"{name}: {r['resolved']} fehlt in lexicon.xml")
        if bool(r["resolved"]) == (r["decision_type"] == "abstain"):
            raise HarterFehler(f"{name} {r['schluessel']}: resolved und decision_type passen nicht")
        ba.pruefe_entscheidung(r, f"{name} {r['schluessel']}")
        korr[r["schluessel"]] = r
    return korr


def ohne_gruppen(sigle, lex):
    """norm -> Woerter, fuer die das Nachschlagewerk keinen Kandidaten hat (ohne roemische Zahlen)."""
    out = collections.defaultdict(list)
    for t in ba.tokens(ba.lies(tei(sigle))):
        if kandidat(t["form"], lex) == (None, {}):
            out[ba.norm(t["form"])].append(t)
    return dict(sorted(out.items(), key=lambda x: (-len(x[1]), x[0])))


def pruefe_korrekturen(sigle, lex, korr, nachtrag):
    """Hart, wenn die Pruefung der Auto-Treffer fehlt, Beanstandetes offen ist oder eine Korrektur ins
    Leere geht."""
    bekannt = set()
    for t in ba.tokens(ba.lies(tei(sigle))):
        eindeutig, kand = kandidat(t["form"], lex)
        if kand or not eindeutig:
            bekannt |= {ba.norm(t["form"]), t["id"]}
    if set(korr) - bekannt:
        raise HarterFehler(f"Korrektur ohne passendes Wort: {sorted(set(korr) - bekannt)[:3]}")
    ohne = ohne_gruppen(sigle, lex)
    fremd = set(nachtrag) - set(ohne) - {t["id"] for ts in ohne.values() for t in ts}
    if fremd:
        raise HarterFehler(f"lemma-ohne.tsv: kein Wort ohne Treffer zu {sorted(fremd)[:3]}")
    gruppen = auto_gruppen(sigle, lex)
    if not gruppen:
        return
    if not tsv(sigle, "auto").is_file():
        raise HarterFehler(f"{tsv(sigle, 'auto').name} fehlt: erst batches --stufe auto und autopruefung")
    urteile = {r["schluessel"]: r for r in ba.lies_tsv(tsv(sigle, "auto"), AUTO)}
    if set(urteile) != set(gruppen):
        raise HarterFehler("lemma-auto.tsv passt nicht zu Text und Nachschlagewerk: "
                           f"{sorted(set(urteile) ^ set(gruppen))[:3]}")
    for n, r in urteile.items():
        noetig = r["ausnahmen"].split() if r["urteil"] == "gemischt" else [t["id"] for t in gruppen[n][2]]
        if r["urteil"] != "passt" and n not in korr and set(noetig) - set(korr):
            raise HarterFehler(f"{n!r} ist {r['urteil']}, aber ohne Korrektur")


def assign(buch, sigle, a):
    lex, weg = nachschlagewerk(AUSSCHLUSS.get(buch, ()), ZUSATZ.get(buch, ()))
    lexikon, konzepte = ba.lade_lexikon(), ba.lade_konzepte()
    korr, nachtrag = korrekturen(sigle, lexikon), korrekturen(sigle, lexikon, "ohne")
    if not a.trocken:
        pruefe_korrekturen(sigle, lex, korr, nachtrag)
    baum = ba.lies(tei(sigle))
    pending, ohne, z = [], collections.defaultdict(list), collections.Counter()
    for t in ba.tokens(baum):
        z["w"] += 1
        eindeutig, kand = kandidat(t["form"], lex)
        ist, e = t["w"].get("lemmaRef"), None
        if eindeutig and kand:
            e = korr.get(t["id"]) or korr.get(ba.norm(t["form"]))
            neu = e["resolved"] if e else eindeutig
            z["korrigiert"] += neu != eindeutig
            if not neu:
                setze(t["w"], None)
                z["verworfen"] += 1
                continue
            eindeutig = neu
        if eindeutig:
            if eindeutig not in lexikon:
                raise HarterFehler(f"{t['id']}: {eindeutig} fehlt in lexicon.xml")
            ziel = f"lexicon.xml#{eindeutig}"
            if ist and ist != ziel and not e:
                raise HarterFehler(f"{t['id']}: @lemmaRef {ist} != {ziel}")
            setze(t["w"], ziel)
            z["eindeutig"] += 1
        elif kand:
            z["mehrdeutig"] += 1
            pending.append({"xml_id": t["id"], "form": t["form"], "norm": ba.norm(t["form"]),
                            "kontext": t["kontext"], "kandidaten": " | ".join(
                                f"{ba.lemma_label(lid, lexikon, konzepte)} n={n}"
                                for lid, n in sorted(kand.items(), key=lambda x: (-x[1], x[0])))})
        else:
            n = ba.norm(t["form"])
            e = korr.get(t["id"]) or korr.get(n) or nachtrag.get(t["id"]) or nachtrag.get(n)
            if ist and not e:
                raise HarterFehler(f"{t['id']}: @lemmaRef {ist} ohne Kandidat")
            setze(t["w"], f"lexicon.xml#{e['resolved']}" if e and e["resolved"] else None)
            z["ohne"] += 1
            z["nachgetragen" if e and e["resolved"] else "kein Lemma" if e else "offen"] += 1
            ohne[n].append(t)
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
    if korr:
        print(f"  am Auto-Treffer korrigiert: {z['korrigiert']} Woerter, davon {z['verworfen']} ohne Lemma (nicht in eindeutig)")
    print(f"  mehrdeutig {ba.prozent(z['mehrdeutig'], z['w'])} in {len(je_form)} Formen: " + ", ".join(
        f"{s} {sum(c for c in je_form.values() if stufe(c) == s)} Woerter/"
        f"{sum(1 for c in je_form.values() if stufe(c) == s)} Formen" for s in ("bulk", "instance", "hapax")))
    print(f"  ohne Treffer {ba.prozent(z['ohne'], z['w'])} in {len(ohne)} Formen: nachgetragen {z['nachgetragen']}, "
          f"entschieden ohne Lemma {z['kein Lemma']}, offen {z['offen']} Woerter")


def beleg(p):
    return f"{p['xml_id']}: {p['kontext']}"


def grob(s):
    s = ba.norm(s)
    for alt, neu in GROB:
        s = s.replace(alt, neu)
    s = re.sub(r"(.)\1+", r"\1", s)
    return s[:-1] + "n" if s.endswith("m") else s  # W1 schreibt habem, suppem


def vorschlaege(lex, lexikon):
    """grobe Form -> Lemmata nach Rang: erst die der Kochbuecher, dann die des Korpus, dann Stichwoerter."""
    zahl = collections.defaultdict(collections.Counter)
    for sigle in BUECHER.values():
        if tei(sigle).is_file():
            for t in ba.tokens(ba.lies(tei(sigle))):
                for ref in (t["w"].get("lemmaRef") or "").split():
                    zahl[grob(t["form"])][ref.split("#")[-1]] += 10 ** 6
    for n, k in lex.items():
        for lid, anzahl in k.items():
            zahl[grob(n)][lid] += anzahl
    for lid, e in lexikon.items():
        zahl[grob(e["orth"])][lid] += 0
    return {n: [lid for lid, _ in sorted(c.items(), key=lambda x: (-x[1], x[0]))][:MAX_VORSCHLAEGE] for n, c in zahl.items()}


def batches_ohne(buch, sigle, a):
    lexikon, konzepte = ba.lade_lexikon(), ba.lade_konzepte()
    lex = nachschlagewerk(AUSSCHLUSS.get(buch, ()), ZUSATZ.get(buch, ()))[0]
    nach_grob = vorschlaege(lex, lexikon)
    schreibe_batches(sigle, a.stufe, ["schluessel", "anzahl", "vorschlaege", "belege"], [
        {"schluessel": n, "anzahl": len(ts),
         "vorschlaege": " | ".join(ba.lemma_label(lid, lexikon, konzepte) for lid in nach_grob.get(grob(n), [])),
         "belege": " ¶ ".join(f"{t['id']}: {t['kontext']}" for t in ts)} for n, ts in ohne_gruppen(sigle, lex).items()])
    ba.schreibe_tsv(BATCHES / "lexikon.tsv", ["lemma", "grob"], [
        {"lemma": ba.lemma_label(lid, lexikon, konzepte), "grob": grob(e["orth"])} for lid, e in lexikon.items()])


def uebernehmen_ohne(buch, sigle, a):
    lexikon = set(ba.lade_lexikon())
    gruppen = ohne_gruppen(sigle, nachschlagewerk(AUSSCHLUSS.get(buch, ()), ZUSATZ.get(buch, ()))[0])
    zeilen, einzeln = {}, {}
    for pfad in sorted(ANTWORTEN.glob(f"{sigle}-ohne-*.tsv")):
        for i, r in enumerate(ba.lies_tsv(pfad, ["schluessel", "resolved_lemma", "confidence", "ausnahmen", "begruendung"]), 2):
            ort, n = f"{pfad.name}:{i}", r["schluessel"]
            if None in r.values():
                raise HarterFehler(f"{ort}: zu wenige Spalten")
            if n not in gruppen or n in zeilen:
                raise HarterFehler(f"{ort}: {n!r} ist keine Form ohne Treffer oder doppelt entschieden")
            def e(res, typ, begr):
                return entscheidung(res, lexikon, r["confidence"], begr, a.reviewer, lexikon, ort, typ)
            begr = r["begruendung"].strip()
            zeilen[n] = {"schluessel": n, "anzahl": len(gruppen[n]), **e(r["resolved_lemma"].strip(), "bulk-llm", begr)}
            ids = {t["id"] for t in gruppen[n]}
            for aus in filter(None, (x.strip() for x in r["ausnahmen"].split(";"))):
                xid, _, lid = (x.strip() for x in aus.partition("="))
                if xid not in ids or xid in einzeln:
                    raise HarterFehler(f"{ort}: Ausnahme {xid!r} gehoert nicht zu {n!r} oder ist doppelt")
                einzeln[xid] = {"schluessel": xid, "anzahl": 1, **e(lid, "instance-llm", f"Ausnahme zu {n}: {begr}")}
    if set(gruppen) - set(zeilen):
        fehlt = sorted(set(gruppen) - set(zeilen))
        raise HarterFehler(f"ohne: {len(fehlt)} von {len(gruppen)} Formen ohne Entscheidung, z.B. {fehlt[:3]}")
    ba.schreibe_tsv(tsv(sigle, "ohne"), BULK, [zeilen[n] for n in gruppen] + [einzeln[x] for x in sorted(einzeln)])
    print(f"{sigle}: {len(zeilen)} Formen ohne Treffer entschieden, davon abstain "
          f"{sum(1 for z in zeilen.values() if not z['resolved'])}; {len(einzeln)} Woerter einzeln")


def batches(buch, sigle, a):
    if a.stufe == "ohne":
        return batches_ohne(buch, sigle, a)
    if a.stufe == "auto":
        lexikon, konzepte = ba.lade_lexikon(), ba.lade_konzepte()
        rng, out = random.Random(SEED), []
        for n, (lid, belege, ts) in auto_gruppen(sigle, nachschlagewerk(AUSSCHLUSS.get(buch, ()), ZUSATZ.get(buch, ()))[0]).items():
            probe = ts if len(ts) <= AUTO_BELEGE else sorted(rng.sample(ts, AUTO_BELEGE), key=lambda t: t["id"])
            out.append({"schluessel": n, "anzahl": len(ts), "lemma": f"{ba.lemma_label(lid, lexikon, konzepte)} n={belege}",
                        "belege": " ¶ ".join(f"{t['id']}: {t['kontext']}" for t in probe)})
        return schreibe_batches(sigle, a.stufe, ["schluessel", "anzahl", "lemma", "belege"], out)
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
    schreibe_batches(sigle, a.stufe, felder, out)


def schreibe_batches(sigle, stufe_, felder, out):
    n = 0
    for n, i in enumerate(range(0, len(out), BATCH), 1):
        ba.schreibe_tsv(BATCHES / f"{sigle}-{stufe_}-{n:02d}.tsv", felder, out[i:i + BATCH])
    print(f"{sigle} {stufe_}: {len(out)} Zeilen in {n} Batches nach {BATCHES}")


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
    if a.stufe == "ohne":
        return uebernehmen_ohne(buch, sigle, a)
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
    korr = korrekturen(sigle, ba.lade_lexikon())
    ziel, z, frei = {}, collections.Counter(), set()
    for p in pending:
        e = korr.get(p["xml_id"]) or korr.get(p["norm"])
        z["davon korrigiert"] += e is not None
        frei |= {p["xml_id"]} if e else set()
        e = e or patch.get(p["xml_id"]) or (bulk.get(p["norm"]) if p["stufe"] == "bulk" else None)
        if e is None:
            if p["stufe"] != "hapax":
                raise HarterFehler(f"{p['xml_id']}: Stufe {p['stufe']} ohne Entscheidung")
            z["hapax offen"] += 1
            ziel[p["xml_id"]] = None
            continue
        if e["begruendung"].startswith("SPLIT"):
            raise HarterFehler(f"{p['xml_id']}: SPLIT-Gruppe {p['norm']!r} ohne Entscheidung am Wort")
        ba.pruefe_entscheidung(e, p["xml_id"])
        p.update(resolved_lemma=e["resolved"], **{k: e[k] for k in PENDING[8:]})
        z[e["decision_type"]] += 1
        ziel[p["xml_id"]] = f"lexicon.xml#{e['resolved']}" if e["resolved"] else None
    baum = ba.lies(tei(sigle))
    je_id = {w.get(ba.XML_ID): w for w in baum.getroot().iter(ba.T + "w")}
    for xid, ref in ziel.items():
        w = je_id[xid]
        if w.get("lemmaRef") not in (None, ref) and xid not in frei:
            raise HarterFehler(f"{xid}: @lemmaRef {w.get('lemmaRef')} != {ref or 'keine Entscheidung'}")
        setze(w, ref)
    if not a.trocken:
        ba.schreibe(baum, tei(sigle))
        ba.schreibe_tsv(tsv(sigle, "pending"), PENDING, pending)
    gesamt = sum(1 for w in je_id.values() if w.get("lemmaRef"))
    print(f"{sigle}: {sum(map(bool, ziel.values()))} von {len(pending)} mehrdeutigen Woertern gesetzt ("
          + ", ".join(f"{k} {v}" for k, v in sorted(z.items())) + ")")
    print(f"  @lemmaRef gesamt: {ba.prozent(gesamt, len(je_id))}")


def pruefpaket(buch, sigle, a):
    lexikon = ba.lade_lexikon()
    korr, nachtrag = korrekturen(sigle, lexikon), korrekturen(sigle, lexikon, "ohne")
    pending = {p["xml_id"]: p for p in ba.lies_tsv(tsv(sigle, "pending"), PENDING)}
    lex, gruppen = nachschlagewerk(AUSSCHLUSS.get(buch, ()), ZUSATZ.get(buch, ()))[0], collections.defaultdict(list)
    uebergangen = []
    for t in ba.tokens(ba.lies(tei(sigle))):
        n, p = ba.norm(t["form"]), pending.get(t["id"])
        eindeutig, kand = kandidat(t["form"], lex)
        e = (korr.get(t["id"]) or korr.get(n)) if kand or not eindeutig else None
        ne = nachtrag.get(t["id"]) or nachtrag.get(n)
        if ne and (kand or eindeutig):
            if kand and not e and (not ne["resolved"] or ne["confidence"] == "low"):
                uebergangen.append(f"{t['id']} {t['form']}")
            ne = None
        if e:
            lid, conf, begr, zeigen = e["resolved"], e["confidence"], e["begruendung"], e["confidence"] != "high"
        elif ne:
            lid, conf, begr = ne["resolved"], ne["confidence"], ne["begruendung"]
            zeigen = not lid or conf == "low"
        elif p and p["decision_type"]:
            lid, conf, begr = p["resolved_lemma"], p["confidence"], p["begruendung"]
            zeigen = not lid or conf == "low"
        else:
            continue
        ist = (t["w"].get("lemmaRef") or "").split("#")[-1]
        if ist != lid:
            raise HarterFehler(f"{t['id']}: im TEI {ist or 'kein Lemma'}, entschieden {lid or 'keines'}: erst assign und apply")
        if zeigen:
            gruppen[(bool(lid), n, lid, conf, begr)].append(t)
    ba.schreibe_tsv(tsv(sigle, "pruefpaket"), PAKET, [
        {"form": n, "anzahl": len(ts), "lemma": ba.lemma_label(lid, lexikon) if lid else "", "confidence": conf,
         "begruendung": begr, "belege": " ¶ ".join(f"{t['id']}: {t['kontext']}" for t in ts[:3]), "antwort": ""}
        for (_, n, lid, conf, begr), ts in sorted(gruppen.items(), key=lambda x: (x[0][0], -len(x[1]), x[0]))])
    ohne = [ts for k, ts in gruppen.items() if not k[0]]
    print(f"{sigle}: Pruefpaket mit {len(gruppen)} Zeilen, {sum(map(len, gruppen.values()))} Woerter, davon ohne "
          f"Lemma {len(ohne)} Zeilen, {sum(map(len, ohne))} Woerter")
    if uebergangen:
        print(f"  WARNUNG: {len(uebergangen)} Woerter mit unsicherer Entscheidung in lemma-ohne.tsv fehlen im Pruefpaket, "
              f"weil variants.xml (noch) ein Lemma zur Form nennt: {', '.join(uebergangen)}")


def quellabgleich(buch, sigle, a):
    """Nur lesen: unsere Lemmata gegen die Auszeichnung von Zutat, Geraet und Speise in der Quelle."""
    lexikon, tok = ba.lade_lexikon(), ba.tokens(ba.lies(tei(sigle)))
    ix = {t["id"]: i for i, t in enumerate(tok)}
    name, einzeln, mehr = {}, collections.defaultdict(lambda: collections.defaultdict(list)), {}
    z = collections.Counter()
    for r in ba.lies_tsv(INGEST / f"{sigle}.annotationen.tsv", ANNOTATION):
        attr = dict(x.split("=", 1) for x in r["attribute"].split(" | ") if "=" in x)
        if r["art"] not in ABGLEICH or "commodity" not in attr:
            continue
        if r["von"] not in ix or r["bis"] not in ix:
            raise HarterFehler(f"{sigle}.annotationen.tsv: {r['von']} bis {r['bis']} nicht im TEI")
        q, i, j = attr["commodity"], ix[r["von"]], ix[r["bis"]]
        name[q] = attr.get("en", "")
        art = "eins" if i == j else "mehr" if j - i < ABGLEICH_WOERTER else "lang"
        z[art] += 1
        for t in tok[i:j + 1] if art != "lang" else []:
            lid = (t["w"].get("lemmaRef") or "").split("#")[-1]
            if art == "eins":
                z["ohne"] += not lid
                if lid:
                    einzeln[q][lid].append(t)
            elif lid:
                spanne = " ".join(f"[{x['form']}]" if x is t else x["form"] for x in tok[i:j + 1])
                mehr.setdefault(lid, {}).setdefault(f"{spanne} <{name[q]}>", t["id"])
    print(f"{sigle}: {z['eins']} Auszeichnungen aus einem Wort, {z['eins'] - z['ohne']} davon mit Lemma, {len(einzeln)} "
          f"Q-IDs; {z['mehr']} aus 2 bis {ABGLEICH_WOERTER} Woertern, {z['lang']} laengere nicht gezeigt")
    print("\n== Ein Wort: Lemmata je Q-ID, ab dem zweiten mit allen Belegen")
    for q in sorted(einzeln, key=lambda q: (name[q], q)):
        gruppen = sorted(einzeln[q].items(), key=lambda x: (-len(x[1]), x[0]))
        print(f"{name[q]} ({q}): " + ", ".join(f"{ba.lemma_label(lid, lexikon)} {len(ts)}" for lid, ts in gruppen))
        for lid, ts in gruppen[1:]:
            for t in ts:
                print(f"    {ba.lemma_label(lid, lexikon)} {t['id']}: {t['kontext']}")
    print("\n== Mehrere Woerter: Spannen je Lemma")
    for lid in sorted(mehr, key=lambda x: (ba.lemma_label(x, lexikon).split(" ", 1)[-1], x)):
        print(f"{ba.lemma_label(lid, lexikon)}: " + " / ".join(f"{s} {i}" for s, i in sorted(mehr[lid].items())))


def messen(buch, sigle, a):
    """Vergleich mit den Lemmata der Parallele an allen formgleich ausgerichteten Woertern."""
    if buch not in GOLD:
        raise HarterFehler(f"messen: keine lemmatisierte Parallele fuer {buch}")
    if any(tsv(sigle, was).is_file() for was in ("korrektur", "ohne")):
        raise HarterFehler(f"messen: {sigle} ist schon korrigiert, auch nach {GOLD[buch]}: am Stand vor der Korrektur messen")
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


SCHRITTE = {"assign": assign, "batches": batches, "autopruefung": autopruefung, "uebernehmen": uebernehmen,
            "apply": apply, "pruefpaket": pruefpaket, "quellabgleich": quellabgleich,
            "messen": messen}


def main():
    ausgabe_utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("schritt", nargs="+", choices=list(SCHRITTE))
    ap.add_argument("--buch", choices=[*BUECHER, "alle"], required=True)
    ap.add_argument("--stufe", choices=["auto", "bulk", "instance", "split", "ohne"], default="bulk",
                    help="batches, bei uebernehmen nur ohne")
    ap.add_argument("--reviewer", help="nur autopruefung, uebernehmen: llm:<modell>")
    ap.add_argument("--trocken", action="store_true", help="assign, apply: nichts schreiben (assign dann auch ohne die Pruefung auf offene Urteile)")
    a = ap.parse_args()
    # Kein Schritt schreibt eine Authority-Datei oder aendert die geladenen Objekte. Die TEI-Dateien
    # schreiben assign und apply, die liest deshalb jeder Schritt neu.
    for name in ("lade_varianten", "lade_lexikon", "lade_konzepte"):
        setattr(ba, name, functools.lru_cache(maxsize=None)(getattr(ba, name)))
    for buch in BUECHER if a.buch == "alle" else [a.buch]:
        for schritt in a.schritt:
            try:
                SCHRITTE[schritt](buch, BUECHER[buch], a)
            except HarterFehler as e:
                raise HarterFehler(f"{BUECHER[buch]} {schritt}: {e}") from e
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except HarterFehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
