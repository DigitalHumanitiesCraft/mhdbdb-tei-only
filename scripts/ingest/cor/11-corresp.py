#!/usr/bin/env python3
"""11-corresp.py: @corresp (Variantentyp) an die lemmatisierten Woerter der CoReMA-Buecher, #139.

Mechanisch, ohne Sprachmodell, nach dem Muster von scripts/ingest/wzb/wzb-corresp-apply.py (#370
Punkt 1): fuehrt variants.xml fuer (Schreibung, Lemma) genau einen Typ, bekommt das Wort ihn. Die
Schreibung wird NFC und klein verglichen, sonst genau, ohne die Normalisierung der Lemmatisierung.
Ohne Typ oder mit mehreren Typen bleibt das Wort ohne @corresp.

Mit --neue-typen (chsteiner, 17.12.2026) bekommt vorher jedes Paar (Schreibung, Lemma) ohne Typ eine neue
Nummer, ausser:
- das Paar steht mit diesem Lemma in einem der vier Pruefpakete (unsicher), gleich an welcher Stelle,
- alle seine Belege sind Teil eines getrennt geschriebenen Worts (`er wallen`, beide Teile tragen dasselbe
  Lemma): `er` ist keine Schreibung von erwallen.
Fehlt in den Pruefpaketen ein Wort, dessen Entscheidung in lemma-korrektur.tsv oder lemma-ohne.tsv unsicher ist und
das noch keinen Typ hat, bricht es ab und schreibt nichts (chsteiner, 23.12.2026).
Danach muessen scripts/sync/extract-variants.py --apply und der Rest des Data-Change-Lifecycle laufen.

Es rechnet jedes Wort neu: ein @corresp, das nicht mehr zum Lemma passt, wird ersetzt oder entfernt.
Nach jedem assign und apply von 10-lemma.py ist es deshalb noch einmal zu fahren. Ein zweiter Lauf
aendert nichts. Dazu traegt es die Zeilen AENDERUNGEN in die revisionDesc ein, wenn sie fehlen.

Aufruf: python -P -E scripts/ingest/cor/11-corresp.py --buch m11|alle [--neue-typen] [--trocken]
"""
import argparse
import collections
import importlib.util
import sys
import unicodedata
from pathlib import Path

from lxml import etree

spec = importlib.util.spec_from_file_location("lem", Path(__file__).resolve().parent / "10-lemma.py")
lem = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lem)
ba = lem.ba

AENDERUNGEN = [
    ("2026-12-16", "Lemmatisierung (lemmaRef) mit Sprachmodellen (Claude Sonnet 5.5, Claude Fable 5.2), noch nicht "
                   "von Menschen geprüft. Unsichere Stellen: ingest/cor/phase1/."),
    ("2026-12-17", "Aufnahme in das Korpus (#139). Variantentypen (corresp) mechanisch gesetzt, wo variants.xml zu "
                   "Schreibung und Lemma genau einen Typ führt (scripts/ingest/cor/11-corresp.py)."),
    ("2026-12-17", "Neue Variantentypen für Schreibungen, die es zu ihrem Lemma noch nicht gab, außer bei unsicherem Lemma "
                   "und bei Teilen getrennt geschriebener Wörter (#139, 11-corresp.py --neue-typen).")]


def schluessel(form):
    return unicodedata.normalize("NFC", form.strip()).lower()


def lade_typen():
    """(Schreibung, Lemma) -> Menge der Typen in variants.xml."""
    typen = collections.defaultdict(set)
    for liste in ba.lade_varianten()[1].values():
        for tid, lid, form in liste:
            typen[(schluessel(form), lid)].add(tid)
    return typen


def lade_unsichere():
    """(normalisierte Schreibung, Lemma) aus den Pruefpaketen aller vier Buecher."""
    return {(r["form"], r["lemma"].split()[0]) for sigle in lem.BUECHER.values()
            for r in ba.lies_tsv(lem.tsv(sigle, "pruefpaket"), lem.PAKET) if r["lemma"]}


def fehlende_unsichere(sigle, baum, typen, unsicher):
    """Woerter, die ihr Lemma aus einer unsicheren Entscheidung haben, ohne dass ein Pruefpaket das Paar nennt, und
    die noch keinen Typ haben (auch Wortteile): neue_typen() hielte sie fuer sicher. Unsicher heisst wie in pruefpaket() low, bei einer
    Korrektur alles ausser high."""
    lexikon, aus = ba.lade_lexikon(), []
    korr, nachtrag = lem.korrekturen(sigle, lexikon), lem.korrekturen(sigle, lexikon, "ohne")
    for t in ba.tokens(baum):
        n, lid = ba.norm(t["form"]), (t["w"].get("lemmaRef") or "").split("#")[-1]
        k = korr.get(t["id"]) or korr.get(n)
        e = k or nachtrag.get(t["id"]) or nachtrag.get(n)
        if not e or not lid or e["resolved"] != lid or (n, lid) in unsicher or typen.get((schluessel(t["form"]), lid)):
            continue
        if e["confidence"] != "high" if k else e["confidence"] == "low":
            aus.append(f"{t['id']} {t['form']} ({lid})")
    return aus


def neue_typen(baeume, typen, unsicher):
    """Ergaenzt typen um neue Nummern. Sortiert nach Lemma und Schreibung, damit ein Lauf vor
    extract-variants.py --apply dieselben Nummern vergibt."""
    belege = collections.defaultdict(list)
    for baum in baeume:
        ws = [(ba.wort(w), (w.get("lemmaRef") or "").split("#")[-1]) for w in baum.getroot().iter(ba.T + "w")]
        for i, (form, lid) in enumerate(ws):
            if lid and not typen.get((schluessel(form), lid)):
                teil = any(nl == lid and schluessel(nf) != schluessel(form) for nf, nl in ws[max(0, i - 1):i + 2])
                belege[(schluessel(form), lid)].append((ba.norm(form), teil))
    z, hoechste = collections.Counter(), max(int(t.split("_")[1]) for ts in typen.values() for t in ts)
    for (form, lid), bs in sorted(belege.items(), key=lambda x: (int(x[0][1].split("_")[1]), x[0][0])):
        art = "unsicher" if any((n, lid) in unsicher for n, _ in bs) else "Wortteil" if all(t for _, t in bs) else "neu"
        z[art] += 1
        z[art + " Belege"] += len(bs)
        if art == "neu":
            typen[(form, lid)] = {f"type_{hoechste + z['neu']}"}
    return z, hoechste


def setze_typen(baum, typen):
    z = collections.Counter()
    for w in baum.getroot().iter(ba.T + "w"):
        z["w"] += 1
        lid, ist = (w.get("lemmaRef") or "").split("#")[-1], w.get("corresp")
        kand = typen.get((schluessel(ba.wort(w)), lid), set()) if lid else set()
        ziel = f"variants.xml#{next(iter(kand))}" if len(kand) == 1 else None
        z["Lemma"] += bool(lid)
        if lid:
            z["gesetzt" if ziel else "mehrere Typen" if kand else "kein Typ"] += 1
        if ist == ziel:
            continue
        z["geaendert"] += 1
        w.attrib.pop("corresp", None)
        if ziel:
            w.set("corresp", ziel)
    return z


def setze_aenderungen(baum, zeilen=AENDERUNGEN):
    rev = baum.getroot().find(f".//{ba.T}revisionDesc")
    da = {c.text for c in rev}
    for wann, text in zeilen:
        if text not in da:
            rev[-1].tail = rev.text
            c = etree.SubElement(rev, ba.T + "change", when=wann, who="#mhdbdb-team")
            c.text, c.tail = text, rev.text[:-2]


def main():
    lem.ausgabe_utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--buch", choices=[*lem.BUECHER, "alle"], required=True)
    ap.add_argument("--neue-typen", action="store_true", help="fehlende Typen anlegen, nur mit --buch alle")
    ap.add_argument("--trocken", action="store_true", help="nichts schreiben")
    a = ap.parse_args()
    if a.neue_typen and a.buch != "alle":
        ap.error("--neue-typen braucht --buch alle: die Nummern gelten fuer alle vier Buecher")
    typen, summe = lade_typen(), collections.Counter()
    baeume = {lem.BUECHER[b]: ba.lies(lem.tei(lem.BUECHER[b])) for b in (lem.BUECHER if a.buch == "alle" else [a.buch])}
    if a.neue_typen:
        unsicher = lade_unsichere()
        fehlt = [x for sigle, baum in baeume.items() for x in fehlende_unsichere(sigle, baum, typen, unsicher)]
        if fehlt:
            raise lem.HarterFehler(f"{len(fehlt)} Woerter mit unsicherem Lemma fehlen in den Pruefpaketen und haben noch "
                                   f"keinen Typ, nichts geschrieben (Abhilfe: cor/README.md, Phase 1): {', '.join(fehlt)}")
        z, hoechste = neue_typen(baeume.values(), typen, unsicher)
        print(f"neue Typen {z['neu']} ab type_{hoechste + 1} fuer {z['neu Belege']} Woerter; ohne Typ bleiben unsicher "
              f"{z['unsicher']} Paare/{z['unsicher Belege']} Woerter, Wortteil {z['Wortteil']} Paare/{z['Wortteil Belege']} Woerter")
    for sigle, baum in baeume.items():
        z = setze_typen(baum, typen)
        setze_aenderungen(baum)
        if not a.trocken:
            ba.schreibe(baum, lem.tei(sigle))
        summe.update(z)
        print(zeile(sigle, z))
    if a.buch == "alle":
        print(zeile("zusammen", summe))


def zeile(name, z):
    return (f"{name}: {z['Lemma']} von {z['w']} <w> mit Lemma; @corresp {ba.prozent(z['gesetzt'], z['Lemma'])}, "
            f"kein Typ {z['kein Typ']}, mehrere Typen {z['mehrere Typen']}; geaendert {z['geaendert']}")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except lem.HarterFehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
