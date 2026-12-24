#!/usr/bin/env python3
"""02-pruefen.py: prueft Stufe 0 des Meissnischen Kuechenbuchs gegen die Quelle (#803).

Liest Quelle, ingest/mek/MEK.tei.xml und die drei Tabellen selbst ein und importiert nichts
aus 01-convert-fyndling-to-mhdbdb.py. Aus der Ausgabe wird die Zeichenfolge der Quelle samt
Umbruechen, Klammern, [?], \\…/, ## und Streichungen wiederhergestellt und Eintrag fuer
Eintrag verglichen. Exit 1, sobald eine Pruefung fehlschlaegt.

Aufruf: python -P -E scripts/ingest/mek/02-pruefen.py [--quelle <pfad>] [--ausgabe-dir <pfad>]
"""
import argparse
import concurrent.futures
import csv
import hashlib
import re
import sys
from pathlib import Path

from lxml import etree

REPO = Path(__file__).resolve().parents[3]
T = "{http://www.tei-c.org/ns/1.0}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
SHA256 = "cca6fc430af19f5ad5bb8b4676a9ddd4a3b8b8e39ace3e5dc938fc2c6d9212ad"
SIGLE = "MEK"  # wie in 01-convert-fyndling-to-mhdbdb.py

# Gemessen an der Quelle am 23.12.2026. Aus der Lieferung (#803) stammen 171, 132, 39 und 37.
SOLL = {"Eintraege": 171, "Hauptkochbuch": 132, "Nachtraege": 39, "nicht einzeln geprueft": 37,
        "Zeilenumbrueche": 1924, "davon mit Worttrennung": 99, "Blattumbrueche": 115,
        "Vermerke [?]": 83, "Kuerzungen in runden Klammern": 132, "Nachtraege ueber der Zeile": 2,
        "Streichungen": 20, "unlesbare Streichungen": 4, "Zeilen mit ##": 4, "Stellen mit […]": 11}


def name(el):
    return etree.QName(el).localname


def strom_quelle(p):
    """<p> der Quelle -> Liste aus Zeichen (ohne Leerraum) und Tupeln fuer das Markup."""
    out = []

    def text(s):
        out.extend(c for c in s or "" if not c.isspace())

    def kind(e):
        if name(e) == "del":
            out.append(("del",))
            text(e.text)
            for g in e:
                kind(g)
            out.append(("/del",))
        else:
            out.append((name(e), e.get("break") == "no", e.get("n"), e.get("facs")))
        text(e.tail)
    text(p.text)
    for e in p:
        kind(e)
    return out


def strom_ausgabe(div, stellen, facs):
    """<div type="recipe"> der Ausgabe -> dieselbe Folge wie strom_quelle."""
    out = []

    def wort(e):
        """<w> -> Zeichen und Umbrueche; Klammern und \\…/ kommen aus dem Markup zurueck."""
        w = []

        def lauf(el):
            w.extend(el.text or "")
            for k in el:
                if name(k) == "pb":
                    w.append(("pb", True, k.get("n"), facs.get(k.get("n"))))
                elif name(k) == "expan":
                    w.append("(")
                    lauf(k)
                    w.append(")")
                elif name(k) == "add" and dict(k.attrib) == {"place": "above"}:
                    w.append("\\")
                    lauf(k)
                    w.append("/")
                else:
                    w.append((f"unerwartet:{name(k)}",))
                w.extend(k.tail or "")
        lauf(e)
        return w

    def folge(eltern):
        kinder = list(eltern)
        i = 0
        while i < len(kinder):
            e = kinder[i]
            i += 1
            art = name(e)
            if art == "w":
                w = wort(e)
                for stelle, zeichen in stellen.pop(e.get(XML_ID), []):
                    # Das <lb break="no"/> steht hinter dem Wort: zurueck an die Trennstelle
                    if i >= len(kinder) or name(kinder[i]) != "lb" or kinder[i].get("break") != "no":
                        raise SystemExit(f"FEHLER: {e.get(XML_ID)}: Trennstelle ohne <lb break='no'/> dahinter")
                    i += 1
                    if "[?]" in zeichen:
                        if i >= len(kinder) or name(kinder[i]) != "note":
                            raise SystemExit(f"FEHLER: {e.get(XML_ID)}: [?] an der Trennstelle ohne <note>")
                        i += 1
                    n = pos = 0
                    while n < stelle:
                        n += isinstance(w[pos], str) and w[pos] not in "()"
                        pos += 1
                    while pos < len(w) and w[pos] == ")":
                        pos += 1
                    neu = [c for c in zeichen if c != " "]
                    if pos < len(w) and isinstance(w[pos], tuple):
                        neu.append(w.pop(pos))
                    w[pos:pos] = neu + [("lb", True, None, None)]
                out.extend(w)
            elif art == "pc":
                out.extend(e.text)
            elif art == "lb":
                out.append(("lb", e.get("break") == "no", None, None))
            elif art == "pb":
                out.append(("pb", False, e.get("n"), facs.get(e.get("n"))))
            elif art == "gap":
                out.append(("gap", False, None, None))
            elif art == "note" and e.get("type") == "transcription" and e.text == "Lesung unsicher":
                out.extend("[?]")
            elif art == "hi" and e.get("rend") == "line-through":
                out.append(("del",))
                folge(e)
                out.append(("/del",))
            elif art == "head":
                # In der Quelle steht ## hinter dem Umbruch der Zeile
                vor = len(out)
                folge(e)
                while vor < len(out) and isinstance(out[vor], tuple) and out[vor][0] in ("pb", "lb"):
                    vor += 1
                out[vor:vor] = ["#", "#"]
            elif art == "p" or art == "div" and e.get("type") == "section":
                folge(e)
            else:
                out.append((f"unerwartet:{art}",))
    folge(div)
    return out


def tokens_quelle(p):
    """Wortgrenzen der Quelle, eigener Weg: Umbrueche mit break='no' verbinden, sonst trennt Leerraum."""
    s = p.text or ""
    for e in p:
        if name(e) == "del":
            s += "".join(e.itertext())
        elif e.get("break") == "no":
            s = re.sub(r"( \[\?\])?=?\s*$", "", s)
        s += e.tail or ""
    s = s.replace("[?]", " ").replace("##", " ").replace("\\", " ").replace("(", "").replace(")", "")
    s = re.sub(r"(?<!\d)/", " ", s)
    # Ein Satzzeichen mit Leerraum nur davor gehoert zum Wort danach: \1 merkt es als join="right"
    s = re.sub(r"(^|\s)([.,|])(?=\S)", "\\1\x01\\2 ", s)
    s = re.sub(r"(?<!\x01)([.,|])", r" \1 ", s)
    return [(t.strip("\x01"), ("right" if "\x01" in t else "left") if t.strip("\x01") in ".,|" else None)
            for t in s.split()]


def validiere(pfad, schema):
    """-> (valide, erste Meldungen); laeuft in einem eigenen Prozess, das Laden von tei_all.rng dauert."""
    rng = etree.RelaxNG(etree.parse(str(REPO / "schema" / schema)))
    ok = rng.validate(etree.parse(str(pfad)))
    return ok, [f"Zeile {e.line}: {e.message}" for e in list(rng.error_log)[:3]]


def lies_tsv(pfad):
    with open(pfad, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quelle", type=Path, default=REPO / "temp" / "mek" / "muenchner_cgm4128.xml")
    ap.add_argument("--ausgabe-dir", type=Path, default=REPO / "ingest" / "mek")
    a = ap.parse_args()
    pfad = a.ausgabe_dir / f"{SIGLE}.tei.xml"
    with concurrent.futures.ProcessPoolExecutor(max_workers=2) as pool:
        schemata = {s: pool.submit(validiere, pfad, s) for s in ("mhdbdb.rng", "tei_all.rng")}
        return pruefe_alles(a, pfad, schemata)


def pruefe_alles(a, pfad, schemata):
    fehler = []

    def pruefe(was, ist, soll):
        print(f"{'ok  ' if ist == soll else 'ROT '} {was}: {ist}" + ("" if ist == soll else f", erwartet {soll}"))
        if ist != soll:
            fehler.append(was)

    pruefe("sha256 der Quelle", hashlib.sha256(a.quelle.read_bytes()).hexdigest(), SHA256)
    quelle = etree.parse(str(a.quelle)).getroot()
    aus = etree.parse(str(pfad)).getroot()
    q_div = [d for d in quelle.iter(T + "div") if d.get("type") == "recipe"]
    q_p = [next(k for k in d if k.get("type") == "original").find(T + "p") for d in q_div]
    q_nummern = [int(d.get(XML_ID)[-3:]) for d in q_div]
    a_text = aus.find(T + "text")
    a_div = [d for d in a_text.iter(T + "div") if d.get("type") == "recipe"]
    a_nummern = [int(d.get("n")) for d in a_div]
    koerper = a_text.find(T + "body")

    # Zahlen: jede einmal an der Quelle, einmal an der Ausgabe
    pruefe("Quelle: Nummern sind 1 bis 171 in Folge", q_nummern == list(range(1, SOLL["Eintraege"] + 1)), True)
    pruefe("Ausgabe: Eintraege in derselben Reihenfolge", a_nummern == q_nummern, True)
    im_anhang = [d.getparent().get("type") == "appendix" for d in q_div]
    pruefe("Quelle: Hauptkochbuch", im_anhang.count(False), SOLL["Hauptkochbuch"])
    pruefe("Quelle: Nachtraege", im_anhang.count(True), SOLL["Nachtraege"])
    pruefe("Ausgabe: Hauptkochbuch (div direkt im body)",
           sum(d.get("type") == "recipe" for d in koerper), SOLL["Hauptkochbuch"])
    abschnitt = [d for d in koerper if d.get("type") == "section"]
    pruefe("Ausgabe: Nachtraege (div in einem div type=section am Ende)",
           [len(d) for d in abschnitt] if len(koerper) and koerper[-1] in abschnitt else None, [SOLL["Nachtraege"]])

    def q_zahl(tag, **attrs):
        return sum(all(e.get(k) == v for k, v in attrs.items()) for p in q_p for e in p.iter(T + tag))

    def a_zahl(tag, **attrs):
        return sum(all(e.get(k) == v for k, v in attrs.items()) for e in a_text.iter(T + tag))
    q_text = "".join("".join(p.itertext()) for p in q_p)
    w_alle = list(a_text.iter(T + "w"))
    w_text = {w.get(XML_ID): "".join(w.itertext()) for w in w_alle}
    vermerke = [e for e in a_text.iter(T + "note")]
    for was, q_ist, a_ist in (
            ("Zeilenumbrueche", q_zahl("lb"), a_zahl("lb")),
            ("davon mit Worttrennung", q_zahl("lb", **{"break": "no"}), a_zahl("lb", **{"break": "no"})),
            ("Blattumbrueche", q_zahl("pb"), a_zahl("pb")),
            ("Vermerke [?]", q_text.count("[?]"), len(vermerke)),
            ("Kuerzungen in runden Klammern", q_text.count("("), a_zahl("expan")),
            ("Nachtraege ueber der Zeile", q_text.count("\\"), a_zahl("add", place="above")),
            ("Streichungen", q_zahl("del"), a_zahl("hi", rend="line-through")),
            ("unlesbare Streichungen", q_zahl("gap"), a_zahl("gap")),
            ("Zeilen mit ##", q_text.count("##"), a_zahl("head")),
            ("Stellen mit […]", q_text.count("[…]"), sum(t.count("[…]") for t in w_text.values()))):
        pruefe(f"Quelle: {was}", q_ist, SOLL[was])
        pruefe(f"Ausgabe: {was}", a_ist, SOLL[was])
    pruefe("Vermerke mit anderem Wortlaut oder Typ",
           sum(e.text != "Lesung unsicher" or e.get("type") != "transcription" or len(e) > 0 for e in vermerke), 0)

    # Kennungen und Tabellen
    ids = [e.get(XML_ID) for e in a_text.iter() if e.get(XML_ID)]
    soll_ids = [f"{SIGLE}_{int(d.get('n')):03d}_{i}" for d in a_div
                for i, _ in enumerate(d.iter(T + "w", T + "pc"), 1)]
    pruefe(f"xml:id lueckenlos je Eintrag gezaehlt ({len(ids)} Tokens)", ids == soll_ids, True)
    pruefe("Woerter mit Leerraum oder ohne Text", sum(not t or bool(re.search(r"\s", t)) for t in w_text.values()), 0)
    t_umbruch = lies_tsv(a.ausgabe_dir / "umbrueche.tsv")
    t_seiten = lies_tsv(a.ausgabe_dir / "seiten.tsv")
    t_eintrag = lies_tsv(a.ausgabe_dir / "eintraege.tsv")
    pruefe("umbrueche.tsv: Zeilen", len(t_umbruch), SOLL["davon mit Worttrennung"])
    pruefe("umbrueche.tsv: Zeilen, deren vor + nach nicht das Wort ergibt", sum(
        w_text.get(z["wort"]) != z["vor"] + z["nach"] or len(z["vor"]) != int(z["stelle"])
        or z["zeichen"] not in ("=", " [?]=") for z in t_umbruch), 0)
    lage, wartend = [], []
    for d in a_div:
        for e in d.iter():
            if name(e) == "pb" and name(e.getparent()) != "w":
                wartend.append(e.get("n"))
            elif name(e) in ("w", "pc"):
                wo = (f"m4128-{int(d.get('n')):03d}", e.get(XML_ID))
                lage += [(s, *wo, "0") for s in wartend]
                wartend, davor = [], len(e.text or "")
                for k in e:
                    if name(k) == "pb":
                        lage.append((k.get("n"), *wo, str(davor)))
                    davor += len("".join(k.itertext())) + len(k.tail or "")
    pruefe(f"seiten.tsv: passt zu den {len(lage)} <pb>",
           [(z["seite"], z["eintrag"], z["token"], z["stelle"]) for z in t_seiten] == lage, True)
    blaetter = [z["seite"] for z in t_seiten]
    alle = [f"{n}{s}" for n in range(2, 60) for s in "rv"]
    pruefe("Blattseiten in Folge", blaetter == [s for s in alle if s in blaetter], True)
    pruefe("Blattseiten von 2r bis 59v ohne <pb> in der Quelle", [s for s in alle if s not in blaetter], ["59r"])
    facs = {z["seite"]: z["facs"] for z in t_seiten}

    soll_eintrag, blatt = [], None
    for n, d, p, anhang in zip(q_nummern, q_div, q_p, im_anhang):
        seiten = [e.get("n") for e in p.iter(T + "pb")]
        erste = p[0] if len(p) and not (p.text or "").strip() else None
        beginn = erste.get("n") if erste is not None and name(erste) == "pb" else blatt
        blatt = seiten[-1] if seiten else blatt
        soll_eintrag.append((str(n), d.get(XML_ID), "Nachtrag" if anhang else "Hauptkochbuch", beginn,
                             "nein" if d.get("subtype") == "transcription-only" else "ja"))
    pruefe("eintraege.tsv: passt zur Quelle (ohne art_vorschlag)",
           [(z["n"], z["quelle"], z["teil"], z["blatt"], z["einzeln_geprueft"]) for z in t_eintrag] == soll_eintrag, True)
    pruefe("eintraege.tsv: nicht einzeln geprueft", sum(z["einzeln_geprueft"] == "nein" for z in t_eintrag),
           SOLL["nicht einzeln geprueft"])

    # Zeichenrundlauf samt Markup, Eintrag fuer Eintrag
    stellen = {}
    for z in t_umbruch:
        stellen.setdefault(z["wort"], []).append((int(z["stelle"]), z["zeichen"]))
    ab_strom, ab_wort, n_zeichen, n_tokens = [], [], 0, 0
    for p, d, n in zip(q_p, a_div, q_nummern):
        soll, ist = strom_quelle(p), strom_ausgabe(d, stellen, facs)
        n_zeichen += sum(isinstance(x, str) for x in soll)
        if soll != ist:
            i = next((i for i, (x, y) in enumerate(zip(soll, ist)) if x != y), min(len(soll), len(ist)))
            ab_strom.append((n, soll[i:i + 3], ist[i:i + 3]))
        toks = [("".join(e.itertext()), e.get("join")) for e in d.iter(T + "w", T + "pc")]
        n_tokens += len(toks)
        if toks != tokens_quelle(p):
            ab_wort.append(n)
    pruefe(f"Eintraege mit abweichenden Zeichen oder Umbruechen ({n_zeichen} Zeichen ohne Leerraum)", ab_strom[:3], [])
    pruefe(f"Eintraege mit abweichenden Wortgrenzen oder join ({n_tokens} Tokens)", ab_wort[:5], [])
    pruefe("Trennstellen ohne Wort in der Ausgabe", len(stellen), 0)
    pruefe("Text ausserhalb von w, pc und note", sum(
        bool((e.tail or "").strip()) for e in a_text.iter() if not any(name(x) == "w" for x in e.iterancestors()))
        + sum(bool((e.text or "").strip()) for e in a_text.iter()
              if name(e) not in ("w", "pc", "note") and not any(name(x) == "w" for x in e.iterancestors())), 0)

    for schema, lauf in schemata.items():
        ok, meldungen = lauf.result()
        pruefe(f"valide gegen {schema}", ok, True)
        for m in meldungen:
            print(f"     {m}")

    # Auffaelligkeiten der Quelle: nichts geaendert, nur gemeldet (README.md daneben)
    for was, muster in (("= im Wort", "="), ("[…] im Wort", re.escape("[…]")),
                        ("Zeichen fuer Mass oder Muenze, + eingeschlossen", "[\u20b0\u2114+]")):
        treffer = [f"{i} {t}" for i, t in w_text.items() if re.search(muster, t)]
        print(f"info {was}: {len(treffer)}: " + ", ".join(treffer))
    print(f"info {sum(len(''.join(p.itertext()).split()) for p in q_p)} durch Leerraum getrennte Zeichenfolgen in der Transkription der Quelle, "
          f"{len(w_text)} <w> und {n_tokens - len(w_text)} <pc> in der Ausgabe")
    for was, ort in (("Hauptkochbuch", False), ("Nachtraege", True)):
        teil = [d for d, anhang in zip(a_div, im_anhang) if anhang == ort]
        print(f"info {was}: {sum(1 for d in teil for _ in d.iter(T + 'w'))} <w>, "
              f"{sum(1 for d in teil for _ in d.iter(T + 'note'))} [?]")
    offen = {z["n"] for z in t_eintrag if z["einzeln_geprueft"] == "nein"}
    print(f"info davon in den {len(offen)} nicht einzeln geprueften Nachtraegen: "
          f"{sum(1 for d in a_div if d.get('n') in offen for _ in d.iter(T + 'note'))} [?]")
    frei = [m for p in q_p for m in re.findall(r"(?<=\s)[.,|](?=\s|$)", "".join(p.itertext()))]
    print(f"info Satzzeichen mit Leerraum auf beiden Seiten: {len(frei)} ({frei.count('|')} |, {frei.count('.')} .); join=right: {a_zahl('pc', join='right')}")
    print(f"info [?] in der ganzen Quelldatei samt Anmerkungen: {a.quelle.read_text(encoding='utf-8').count('[?]')}")
    print(f"info {sum(chr(0x16d) in t for t in w_text.values())} von {len(w_text)} <w> enthalten \u016d, "
          f"{sum(chr(0xff) in t for t in w_text.values())} enthalten \u00ff")
    print(f"VERDICT: {'ROT: ' + '; '.join(fehler) if fehler else 'gruen'}")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
