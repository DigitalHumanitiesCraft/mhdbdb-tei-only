#!/usr/bin/env python3
"""25-silvan-blatt.py: Fragenbogen fuer Silvan Wagner zu den Wortzuordnungen, die die Session nicht sicher
benennen kann (BRE, #147).

Der Bogen ist eine einzelne HTML-Datei (silvan-template.html) mit den Karten aus FAELLE. Jede Karte
zeigt die Stelle (Vers davor und danach, Link zur Transkription im Brevitas-Wiki), die Frage, die
Zuordnung im Datensatz und die Moeglichkeiten. Nichts ist vorausgewaehlt, eine Antwort zaehlt erst nach
"Antwort festhalten" oder "Offen lassen". Export und Import sind JSON, an die Kennung des Bogens
gebunden (Schema mhdbdb-bre-147-silvan-v1).

Aufnahmeregel: nur was nach den freigegebenen Entscheidungen und den Pruefungen der Session uebrig ist
UND was die Session nicht mit ziemlicher Sicherheit benennen kann. Was sich mit Lexikon, Kontext und den
Parallelstellen sicher klaeren laesst, steht nicht hier, sondern wird von der Session korrigiert.
Die Hinweise sind eigene Worte der Session, ohne Wortlaut aus Ausgaben oder Uebersetzungen.

Aufruf (aus der Repositoriumswurzel):
    python -P -E scripts/ingest/bre/25-silvan-blatt.py
Schreibt ingest/bre/pruefung/silvan-blatt.html.
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bre_common as bc  # noqa: E402

HIER = Path(__file__).resolve().parent
SCHEMA = "mhdbdb-bre-147-silvan-v1"
TEMPLATE = HIER / "silvan-template.html"
AUSGABE = bc.INGEST_DIR / "pruefung" / "silvan-blatt.html"
NS = {"t": "http://www.tei-c.org/ns/1.0"}
XID = "{http://www.w3.org/XML/1998/namespace}id"

# id, Wort, Frage, Hinweis, xml_ids, aktuelles Lemma, Moeglichkeiten (ohne "andere Angabe")
FAELLE = [
    ("denest", "denest",
     "Welches Wort ist „denest“ an diesen beiden Stellen (in „hettens vor an dreissig richt denest so wer es als für“ und „man mirs zu torhait zelt denest so mag ich es nit“)?",
     "Die Session liest es als „dennoch“ (dannoch), ist aber nicht sicher. Aktuell steht es als „Dienst“.",
     ["BRE_OCT145_103r_7_0", "BRE_OCT145_105r_8_0"], "lemma_1146", ["lemma_1077", "lemma_1146"]),
    ("reucht", "reucht",
     "Welches Wort ist „reucht“ in „Du machst das mancher gemelich reucht“?",
     "Das aktuelle Lemma riuhen passt nach Sicht der Session nicht. In den Wörterbüchern ist keine Form „reuchen“ gefunden worden. Als Kandidat kommt rîchen (reich werden, herrschen) in Frage, das ist aber unsicher.",
     ["BRE_GEORG1508_152v_11_5", "BRE_MSCRM50_147r_7_6"], "lemma_34013", ["lemma_4875", "lemma_34013"]),
    ("bespreng", "bespreng",
     "Welches Wort ist „bespreng“ in „bist mir gar ein süß bespreng“?",
     "In den anderen Zeugen steht an derselben Stelle „gespreng“ oder „gespring“. Dafür gibt es seit dem 27.11.2026 das Substantiv gesprinc (Quelle, Ursprung, Getränk). Hier steht „bespreng“, aktuell als Verb besprengen annotiert. Nach Artikel und Adjektiv wirkt es aber wie ein Substantiv.",
     ["BRE_D3_9_24_6", "BRE_D5_9_17_6"], "lemma_15034", ["lemma_79831", "lemma_15034"]),
    ("leitten", "leitten",
     "Welches Wort ist „leitten“ in „in zitzel und auch an leitten mit genaden“?",
     "In vielen Zeugen steht an dieser Stelle die Verbindung „an perg und an leiten“ (leite, Abhang, Lemma lîte). Hier steht sie vermutlich in entstellter Form. Aktuell ist das Wort als Verb leiten annotiert.",
     ["BRE_OCT145_104v_6_3"], "lemma_3692", ["lemma_3746", "lemma_3692"]),
    ("moss", "moß",
     "Ist „moß“ in „gat so er dein ein moß und ein semel“ dasselbe Wort wie „moß“ in „ein moß in zuͤtzel“ (Maß, Lemma mâze)?",
     "An den anderen Stellen steht mâze. Hier steht aktuell mâz. Gemeint ist in beiden Fällen vermutlich das Maß; offen ist, unter welchem Lemma es zu führen ist.",
     ["BRE_D1_7r_2_4"], "lemma_11184", ["lemma_11184", "lemma_3913"]),
    ("pencken", "pencken",
     "Welches Wort ist „pencken“ in „und auch ir har mit pencken strelen“?",
     "Aktuell steht es als „Bank“ (banc). Die Session kann den Sinn der Stelle (Haar mit … strählen) nicht sicher bestimmen. Dieselbe Stelle steht in neun Zeugen.",
     ["BRE_COD13711_23v_13_5", "BRE_D1_5r_9_5", "BRE_D2_0_206_5", "BRE_D3_7_15_5", "BRE_HS5339A_106r_7_5",
      "BRE_MGQ2370_29r_18_5", "BRE_MGQ495_9r_9_5", "BRE_MSCRM50_147v_5_5", "BRE_OCT145_104r_16_4"],
     "lemma_369", ["lemma_369"]),
    ("stel", "stel",
     "Welches Wort ist „stel“ in „ich noch dir stel“ („nach dir streben“)?",
     "Aktuell steht es unter steln. Es kann auch zu stellen gehören (nach jemandem stellen, ihm nachstellen).",
     ["BRE_D1_4r_30_6", "BRE_D3_12_9_6", "BRE_MGQ495_8r_11_6"], "lemma_5749", ["lemma_5749", "lemma_5748"]),
    ("frisch", "Frisch",
     "Welches Wort ist „Frisch“ in „Frisch mir mein lebern“?",
     "Aktuell steht es als Adjektiv frisch. Gemeint ist vermutlich die Aufforderung „erfrische mir meine Leber“ (Verb frischen); das ist eine Frage der Wortart und der Lemmaform.",
     ["BRE_D4_7_2_0", "BRE_D6_2_3_0"], "lemma_7241", ["lemma_7241", "lemma_65991"]),
    ("sanden", "sanden",
     "Welches Wort ist „sanden“ in „und mach mich nit zu sanden vornn leuttenn“?",
     "Aktuell steht es unter senden. Gemeint ist vermutlich „zu Schanden“; dafür gibt es das Substantiv schande.",
     ["BRE_MGQ495_13v_15_5"], "lemma_5396", ["lemma_5396", "lemma_5176"]),
]


def fehler(text):
    raise bc.HarterFehler(text)


def lade_modul(name, datei):
    spec = importlib.util.spec_from_file_location(name, HIER / datei)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def lade_lexikon():
    baum = etree.parse(str(bc.REPO / "authority-files" / "lexicon.xml"))
    out = {}
    for e in baum.iterfind(".//t:entry", NS):
        pos = [p.text for p in e.iterfind(".//t:pos", NS) if p.text]
        out[e.get(XID)] = (e.findtext("t:form/t:orth", namespaces=NS), pos)
    return out


def label(lex, lid):
    if lid not in lex:
        fehler(f"{lid} steht nicht in lexicon.xml")
    orth, pos = lex[lid]
    return f"{orth} ({'/'.join(pos)})" if pos else orth


def main():
    bc.ausgabe_utf8()
    p22 = lade_modul("pruefseite22", "22-pruefseite.py")
    woerter = p22.lade_tei()
    sigle_zu_zeuge = {sig: (zeuge, seite) for zeuge, (seite, sig) in bc.ZEUGEN.items()}
    lex = lade_lexikon()
    faelle = []
    for fid, wort, frage, hinweis, xids, aktuell, optionen in FAELLE:
        if aktuell not in optionen:
            fehler(f"{fid}: das aktuelle Lemma {aktuell} steht nicht unter den Moeglichkeiten")
        for x in xids:
            w, _ = woerter.get(x, (None, None))
            if w is None:
                fehler(f"{fid}: {x} steht nicht in tei/")
            ist = (w.get("lemmaRef") or "").split("#")[-1]
            if ist != aktuell:
                fehler(f"{fid}: {x} traegt {ist}, erwartet {aktuell}")
        faelle.append({"id": fid, "wort": wort, "frage": frage, "hinweis": hinweis, "xmlIds": xids,
                       "aktuell": {"id": aktuell, "label": label(lex, aktuell)},
                       "optionen": [{"id": o, "label": label(lex, o) + (" (aktuell)" if o == aktuell else "")}
                                    for o in optionen],
                       "stellen": [p22.stelle(x, woerter, sigle_zu_zeuge) for x in xids]})
    if len({f["id"] for f in faelle}) != len(faelle):
        fehler("Karten-IDs nicht eindeutig")
    quellen = {}
    for sig in sorted({s["sigle"] for f in faelle for s in f["stellen"]}):
        quellen[f"tei/{sig}.tei.xml"] = p22.sha256(bc.TEI_DIR / f"{sig}.tei.xml")
    fp = hashlib.sha256(json.dumps(faelle, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    commit = subprocess.run(["git", "-C", str(bc.REPO), "rev-parse", "HEAD"], capture_output=True,
                            text=True, check=True).stdout.strip()
    daten = {"schema": SCHEMA, "issue": 147, "fingerprint": fp, "date": date.today().isoformat(),
             "commit": commit, "sources": quellen, "cases": faelle}
    html = TEMPLATE.read_text(encoding="utf-8")
    if html.count("__REVIEW_DATA__") != 1:
        fehler("Platzhalter __REVIEW_DATA__ fehlt im Template oder steht mehrfach")
    nutzlast = json.dumps(daten, ensure_ascii=False).replace("</", "<\\/")
    AUSGABE.write_text(html.replace("__REVIEW_DATA__", nutzlast), encoding="utf-8", newline="\n")
    print(f"Karten: {len(faelle)}, Stellen: {sum(len(f['xmlIds']) for f in faelle)}")
    print(f"Kennung {fp}, Commit {commit[:12]}")
    print(f"geschrieben: {AUSGABE.relative_to(bc.REPO).as_posix()} ({AUSGABE.stat().st_size} Bytes)")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except bc.HarterFehler as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
