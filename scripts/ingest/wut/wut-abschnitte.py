"""#358 WUT: Abschnittsnummern als @n an die <lg type="stanza"> setzen.

Abschnitt = Wort-ID-Kern ohne die letzten zwei Stellen (WUT_34513_0 -> 345, Vers 13).
Die beiden letzten lg gehoeren beide zu Abschnitt 345 (Verse 5-8, dann 13-30, dazwischen
eine Lueckennotiz) und werden zu EINEM lg zusammengefuehrt: es darf kein Abschnitt 346
entstehen (KZW, #358). Ergebnis: 345 lg mit 345 verschiedenen @n.

Haltepunkte (harter Abbruch, nichts geschrieben): ein lg ohne Wort-ID, ein lg mit
Woertern aus mehr als einem Abschnitt, ein Abschnitt in zwei lg, die nicht unmittelbar
aufeinander folgen, @n schon vorhanden, Abschnittsfolge nicht lueckenlos 1..N, Datei mit CR.
Vorher/nachher gleich: <w>/<pc>-Folge mit ID und Text, Anzahl <l>, <note>, <gap>.

SCHREIBWEISE: Text-Patch auf dem gelesenen Text (kein lxml-Schreiben), lxml prueft nur.

Aufruf:
    python scripts/ingest/wut/wut-abschnitte.py                 # Trockenlauf
    python scripts/ingest/wut/wut-abschnitte.py --apply         # schreibt
    python scripts/ingest/wut/wut-abschnitte.py --linecode <txtLc/WUT.txt>   # Gegenprobe
"""
import re
import sys
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[3]
PFAD = ROOT / "tei" / "WUT.tei.xml"
NS = "{http://www.tei-c.org/ns/1.0}"
XMLID = "{http://www.w3.org/XML/1998/namespace}id"
APPLY = "--apply" in sys.argv
sys.stdout.reconfigure(encoding="utf-8")


def abbruch(msg):
    sys.exit(f"ABBRUCH: {msg}")


ID_RE = re.compile(r"^WUT_(\d+)_\d+$")


def abschnitt_von(wid):
    m = ID_RE.match(wid)
    if not m or len(m.group(1)) < 3:
        abbruch(f"unerwartete Wort-ID {wid!r}")
    return int(m.group(1)[:-2])


def inventar(wurzel):
    toks = [(e.get(XMLID), e.tag, "".join(e.itertext())) for e in wurzel.iter(NS + "w", NS + "pc")]
    zaehl = {t: len(list(wurzel.iter(NS + t))) for t in ("l", "note", "gap", "lg")}
    return toks, zaehl


roh = PFAD.read_bytes()
if b"\r" in roh:
    abbruch("WUT.tei.xml enthaelt CR, erwartet reine LF-Datei")
text = roh.decode("utf-8")
wurzel = etree.fromstring(roh)
vorher_toks, vorher_zaehl = inventar(wurzel)

lgs = list(wurzel.iter(NS + "lg"))
abschn = []
for i, lg in enumerate(lgs):
    if lg.get("n") is not None or lg.get("type") != "stanza":
        abbruch(f"lg {i} hat unerwartet @n oder @type != stanza")
    ids = {abschnitt_von(w.get(XMLID)) for w in lg.iter(NS + "w", NS + "pc") if w.get(XMLID)}
    if len(ids) != 1:
        abbruch(f"lg {i}: Abschnitte {sorted(ids)} (genau einer erwartet)")
    abschn.append(ids.pop())

# aufeinanderfolgende lg desselben Abschnitts: nur das letzte Paar erlaubt
paare = [i for i in range(1, len(abschn)) if abschn[i] == abschn[i - 1]]
if paare != [len(abschn) - 1]:
    abbruch(f"Abschnitt in zwei lg an Positionen {paare}, erwartet nur das letzte Paar")
if any(abschn[i] > abschn[i + 1] for i in range(len(abschn) - 1)):
    abbruch("Abschnittsfolge nicht monoton")
distinct = sorted(set(abschn))
if distinct != list(range(1, len(distinct) + 1)):
    abbruch("Abschnitte nicht lueckenlos ab 1")

# Text-Patch: lg-Zeilen der Reihe nach, letzte Grenze aufloesen
OEFFNER = '      <lg type="stanza">\n'
GRENZE = "        </lg>\n" + OEFFNER
if text.count(OEFFNER) != len(lgs):
    abbruch(f"{text.count(OEFFNER)} Oeffner-Zeilen im Text, {len(lgs)} lg im Baum")
letzte = text.rindex(GRENZE)
if text.count("<lg") != len(lgs) or text[letzte + len(GRENZE):].count(OEFFNER) != 0:
    abbruch("letzte lg-Grenze nicht eindeutig")
text = text[:letzte] + text[letzte + len(GRENZE):]
teile = text.split(OEFFNER)
if len(teile) != len(lgs):  # len(lgs) Oeffner, einer weniger durch die Zusammenfuehrung
    abbruch("Teilung ergibt unerwartete Anzahl")
neu = teile[0]
for k, teil in enumerate(teile[1:]):
    neu += f'      <lg type="stanza" n="{distinct[k]}">\n' + teil
text = neu

ergebnis = text.encode("utf-8")
w2 = etree.fromstring(ergebnis)
nachher_toks, nachher_zaehl = inventar(w2)
if nachher_toks != vorher_toks:
    abbruch("<w>/<pc>-Folge hat sich geaendert")
for t in ("l", "note", "gap"):
    if nachher_zaehl[t] != vorher_zaehl[t]:
        abbruch(f"Anzahl {t} geaendert")
lg2 = list(w2.iter(NS + "lg"))
ns = [lg.get("n") for lg in lg2]
if len(lg2) != 345 or len(set(ns)) != 345 or ns != [str(i) for i in range(1, 346)]:
    abbruch("Ergebnis nicht 345 lg mit n=1..345")
if b"\r" in ergebnis:
    abbruch("CR im Ergebnis")

print(f"lg vorher {len(lgs)}, nachher {len(lg2)}; verschiedene @n {len(set(ns))}")
print(f"<w>/<pc> identisch: {len(vorher_toks)} (ID, Tag, Text)")
print(f"<l> {nachher_zaehl['l']}, <note> {nachher_zaehl['note']}, <gap> {nachher_zaehl['gap']} (unveraendert)")

if "--linecode" in sys.argv:
    lc = Path(sys.argv[sys.argv.index("--linecode") + 1])
    if not lc.is_file():
        abbruch(f"Linecode-Datei fehlt: {lc}")
    zeilen = lc.read_text(encoding="utf-8", errors="strict").splitlines()
    nums = set()
    for z in zeilen:
        m = re.match(r"^\s*(\d{3,})\b", z)
        if m:
            nums.add(int(m.group(1)[:-2]))
    print(f"Linecode: {len(zeilen)} Zeilen, {len(nums)} Abschnitte, Menge gleich TEI: {nums == set(distinct)}")

if APPLY:
    PFAD.write_bytes(ergebnis)
    print("geschrieben")
else:
    print("Trockenlauf, nichts geschrieben")
