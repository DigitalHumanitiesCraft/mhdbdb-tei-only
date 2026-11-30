#!/usr/bin/env python3
"""25-silvan-blatt.py: Fragenbogen fuer Silvan Wagner zu den Wortzuordnungen, die die Session nicht sicher
benennen kann (BRE, #147).

Der Bogen ist eine einzelne HTML-Datei (silvan-template.html) mit den Karten aus FAELLE: zuerst die
Fragen, bei denen die Session keine sichere Lesart hat, dann Bestaetigungsfragen zu ihren Lesarten und zu
uneinheitlich annotierten Parallelstellen (KZW 27.11.2026: der Bogen soll ein Mehrfaches umfassen). Jede Karte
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
    # Ab hier Bestaetigungsfragen (KZW 27.11.2026: Silvan soll ein Mehrfaches pruefen): die Session hat
    # eine Lesart, ist aber auf das Urteil des Editors angewiesen, oder die Zeugen sind uneinheitlich
    # annotiert. Aktuelles Lemma None: es wird aus den Tokens abgeleitet und darf uneinheitlich sein.
    ("mannes", "mannes",
     "Ist „mannes schein“ (in „und heimhin get bei mannes schein“) der Mondschein oder der Schein eines Mannes?",
     "Die Zeugen sind uneinheitlich annotiert (teils man, teils mâne). Die Session hält den Mondschein für wahrscheinlich.",
     ["BRE_GEORG1508_150v_16_5", "BRE_GUELF296_13r_19_4", "BRE_MGQ2370_30r_24_4", "BRE_MS1590_121v_16_4",
      "BRE_MSCRM50_144r_16_4", "BRE_QUART564_137v_16_4"], None, ["lemma_3909", "lemma_3957"]),
    ("narn", "narn",
     "Gehört „narn“ (in „für ein narn“, „auf der narn pan“, „zu narn“, „am narn seil“) zu Narr?",
     "Aktuell steht es unter narwe (Narbe). Die Session liest überall Narr.",
     ["BRE_D1_6r_17_6", "BRE_D1_6r_21_5", "BRE_D3_6_20_5", "BRE_HS5339A_107r_6_4", "BRE_HS5339A_108v_11_5"],
     None, ["lemma_12120", "lemma_32220"]),
    ("kummen", "kummen",
     "Ist „kummen“ (in „zu mir kummen“, „wil kummen“, „zesamen kummen“) das Verb kommen?",
     "Aktuell steht es unter dem Substantiv kumme. Die Session liest überall den Infinitiv von komen.",
     ["BRE_COD13711_24r_9_7", "BRE_COD13711_24v_3_8", "BRE_D3_6_11_7", "BRE_D3_12_10_5", "BRE_D3_12_30_5",
      "BRE_D3_13_9_8", "BRE_D5_6_1_7", "BRE_D5_12_8_5", "BRE_D5_12_28_5", "BRE_D5_13_8_8", "BRE_MGQ495_10v_8_7",
      "BRE_QUART564_137v_3_7"], None, ["lemma_3400", "lemma_26936"]),
    ("harr", "harr",
     "Ist „harr“ (in „wöllen im das harr im ars“ und „ir harr mit pencken“) das Haar?",
     "Diese Belege stehen unter harren (warten). Andere Zeugen haben an denselben Stellen „har“ unter hâr (Haar).",
     ["BRE_CGM713_192r_7_4", "BRE_CGM713_195r_4_4", "BRE_GEORG1508_153r_14_3", "BRE_MGQ2370_27v_23_4",
      "BRE_MGQ2370_29r_18_3"], None, ["lemma_2590", "lemma_2665"]),
    ("ganncz", "ganncz",
     "Ist „ganncz“ (in „ungelt ganncz versalczen“, „du pist ganncz nach deiner art“, „freudt feldt ganncz“, „sey ganncz vernicht“) das Wort ganz?",
     "Aktuell steht es unter gans (Gans). Die Session liest ganz.",
     ["BRE_HS5339A_108r_19_4", "BRE_HS5339A_113r_4_3", "BRE_MGQ2370_26v_17_3", "BRE_MGQ2370_29r_15_1"],
     None, ["lemma_1912", "lemma_1910"]),
    ("karten", "karten",
     "Sind „karten“ (in „der würffel die karten und das spilbret“) die Spielkarten?",
     "Aktuell steht es unter kêren (kehren). Die Session liest das Kartenspiel.",
     ["BRE_COD13711_24v_7_3", "BRE_D3_13_13_2", "BRE_D5_13_12_2", "BRE_GUELF296_13r_22_3", "BRE_HS5339A_107v_15_3",
      "BRE_MGQ2370_30r_27_2", "BRE_MS1590_122r_3_3", "BRE_QUART564_137v_19_3"], None, ["lemma_47950", "lemma_3266"]),
    ("seid", "seit",
     "Ist „seit“ in „wann ir drei beieinander seit“ das Verb sein (ihr seid)?",
     "Aktuell steht es unter sagen. Die Session liest „ihr seid“.",
     ["BRE_D1_4r_23_6", "BRE_D3_12_1_5", "BRE_HS5339A_104v_15_4", "BRE_OCT145_199v_16_7"], None,
     ["lemma_5432", "lemma_5061"]),
    ("seit-da", "Seit",
     "Ist „Seit“ in „Seit du hast“ die Konjunktion seit (da, weil)?",
     "Aktuell steht es unter sagen. Die Session liest die Konjunktion.",
     ["BRE_D3_4_11_0"], None, ["lemma_5434", "lemma_5061"]),
    ("hellt", "hellt",
     "Welches Wort ist „hellt“ in „sein lieb hellt er“?",
     "Aktuell steht es unter helt (Held). Die Session vermutet das Verb halten („hält er“), ist aber nicht sicher.",
     ["BRE_COD13711_23r_14_2", "BRE_HS5339A_105v_10_2"], None, ["lemma_2629", "lemma_2755"]),
    ("blynden", "blynden",
     "Sind „blynden“ in „die lamen und die blynden“ die Blinden?",
     "Aktuell steht es unter dem Verb blenden. Die Session liest das substantivierte Adjektiv blind.",
     ["BRE_GEORG1508_154v_16_6"], None, ["lemma_758", "lemma_10118"]),
    ("untter", "untter",
     "Ist „untter“ (in „untter der gürtel“, „das untter loch“) das Wort unter?",
     "Aktuell steht es unter einem eigenen Eintrag „untter“ (Artikel/Konjunktion). Die Session liest unter.",
     ["BRE_D1_3r_3_3", "BRE_D1_6v_16_3"], None, ["lemma_6471", "lemma_9875"]),
    ("ess", "ess",
     "Ist „ess“ in „das ess nit pracl…“ das Pronomen es?",
     "Aktuell steht es unter essen. Die Session liest das Pronomen.",
     ["BRE_MGQ2370_33r_5_1"], None, ["lemma_1762", "lemma_1764"]),
    ("wass", "wass",
     "Ist „wass“ in „da ich junck wass“ die Verbform war (sein)?",
     "Aktuell steht es unter einem eigenen Eintrag „wass“. Die Session liest „war“.",
     ["BRE_MGQ2370_31v_22_6"], None, ["lemma_7505", "lemma_9031"]),
    ("gerenn", "gerenn",
     "Ist „gerenn“ (in „die da gerenn trinken wein“, „wer gerenn trünck“) das Adverb gern?",
     "Aktuell steht es unter gerennen. Die Session liest gern; im Lexikon gibt es gerne und gern.",
     ["BRE_MGQ495_5v_20_3", "BRE_MGQ495_9r_18_3", "BRE_MGQ495_9r_20_1", "BRE_MGQ495_11v_15_4", "BRE_MGQ495_12v_9_6"],
     None, ["lemma_2175", "lemma_2174", "lemma_2161"]),
    ("armenn", "armenn",
     "Sind „armenn“ (in „das enpfinden die armenn in taschen“, „du trost die armenn“) die Armen (arme Leute)?",
     "Aktuell steht es unter arm (Körperteil). Die Session liest das Adjektiv arm im Sinn von bedürftig.",
     ["BRE_MGQ495_11r_18_3", "BRE_MGQ495_11v_7_3"], None, ["lemma_285", "lemma_286"]),
    ("pcursor", "her",
     "Welches Wort ist „her“ in „Pcursor her wirt ir sult“?",
     "Aktuell steht es als Adverb her (hierher). Vor „wirt“ könnte es auch „Herr“ sein; die Session ist unsicher.",
     ["BRE_QUART564_139r_2_0"], None, ["lemma_2684", "lemma_2762"]),
    ("leuttenn-hang", "leuttenn",
     "Ist „leuttenn“ in „pit an perg unnd an leuttenn“ dasselbe Wort wie „leiten“ (Abhang) in den anderen Zeugen?",
     "Das Wort hat im Datensatz kein Lemma. Alle anderen Belege dieser Verbindung stehen unter lîte.",
     ["BRE_MGQ495_9r_15_8"], None, ["lemma_3746"]),
    ("leuttenn-leute", "leuttenn",
     "Ist „leuttenn“ in „mach mich nit zu sanden vornn leuttenn“ das Wort Leute?",
     "Das Wort hat im Datensatz kein Lemma. Die Session liest „vor den Leuten“.",
     ["BRE_MGQ495_13v_15_7"], None, ["lemma_3806"]),
    ("schwainen", "schwainen",
     "Sind „schwainen“ in „legst du zu denn schwainen ins kat“ die Schweine?",
     "Aktuell steht es unter einem Verb sweinen. Die Session liest das Substantiv swîn.",
     ["BRE_MGQ495_10r_8_5"], None, ["lemma_5975", "lemma_12210"]),
    ("machstu", "machstu",
     "Ist „machstu“ in „so machstu manchen so verheyt“ die Verbform machst du?",
     "Aktuell steht es unter magstu (magst du). Die Session liest machen.",
     ["BRE_MGQ495_10r_9_1"], None, ["lemma_3917", "lemma_8550"]),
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
        ist_alle = []
        for x in xids:
            w, _ = woerter.get(x, (None, None))
            if w is None:
                fehler(f"{fid}: {x} steht nicht in tei/")
            ist = (w.get("lemmaRef") or "").split("#")[-1]
            if aktuell is not None and ist != aktuell:
                fehler(f"{fid}: {x} traegt {ist}, erwartet {aktuell}")
            if ist and ist not in optionen:
                fehler(f"{fid}: {x} traegt {ist}, das nicht unter den Moeglichkeiten steht")
            ist_alle.append(ist)
        zaehl = {}
        for i in ist_alle:
            zaehl[i] = zaehl.get(i, 0) + 1
        if len(zaehl) == 1:
            (einzig,) = zaehl
            akt = {"id": einzig, "label": label(lex, einzig) if einzig else "kein Lemma"}
        else:
            akt = {"id": "", "label": "uneinheitlich: " + ", ".join(
                f"{label(lex, i) if i else 'kein Lemma'} ({n} Stellen)" for i, n in sorted(zaehl.items()))}
        faelle.append({"id": fid, "wort": wort, "frage": frage, "hinweis": hinweis, "xmlIds": xids,
                       "aktuell": akt,
                       "optionen": [{"id": o, "label": label(lex, o) + (" (aktuell)" if o in zaehl and len(zaehl) == 1 else "")}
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
