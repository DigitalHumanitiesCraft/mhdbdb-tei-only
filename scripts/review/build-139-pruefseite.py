#!/usr/bin/env python3
"""#139: die Pruefseite fuer eine Stichprobe der Bedeutungen (@ana), die Sprachmodelle in COR_M11 gesetzt haben.

50 zufaellig gezogene Woerter, je Lemma hoechstens zwei, damit nicht nemen, in und machen die Seite fuellen. Die Seite
sucht Fehlermuster; wegen dieser Obergrenze ist der Anteil falscher Woerter auf ihr KEINE Fehlerquote des Buchs.
Grundlage sind ingest/cor/phase3/COR_M11.sense.tsv samt sense-korrektur.tsv; gezogen wird nur, was @ana im TEI traegt,
und das TEI muss dieselbe Bedeutung haben wie die Tabelle, sonst bricht das Skript ab. Die Ziehung haengt an SAAT.

Aufruf: python -P -E scripts/review/build-139-pruefseite.py -> ingest/cor/phase3/pruefseite-139-m11.html und faelle-139-m11.csv
"""
import collections
import csv
import importlib.util
import random
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_page import e, render  # noqa: E402

spec13 = importlib.util.spec_from_file_location("kon", ROOT / "scripts" / "ingest" / "cor" / "13-sense-kontext.py")
kon = importlib.util.module_from_spec(spec13)
spec13.loader.exec_module(kon)
ba = kon.ba

SIGLE, SAAT, ANZAHL, JE_LEMMA = "COR_M11", 139, 50, 2
ZIEL = kon.PHASE3 / "pruefseite-139-m11.html"
ZIEL_CSV = kon.PHASE3 / "faelle-139-m11.csv"
SICHER = {"high": "hoch", "medium": "mittel"}


def ziehe(zeilen):
    """Zufaellige Reihenfolge, je Lemma hoechstens JE_LEMMA, bis ANZAHL erreicht ist."""
    je, probe = collections.Counter(), []
    for r in random.Random(SAAT).sample(zeilen, len(zeilen)):
        if je[r["lemma_id"]] < JE_LEMMA:
            je[r["lemma_id"]] += 1
            probe.append(r)
        if len(probe) == ANZAHL:
            return probe
    sys.exit(f"nur {len(probe)} von {ANZAHL} Faellen gefunden")


def bau_fall(r, t, lexikon, konzepte, einzeln):
    lemma = lexikon[r["lemma_id"]]

    def name(s):
        return f"{'; '.join(konzepte.get(c, c) for c in s['konzepte']) or 'ohne Konzept'} ({s['id'].split('_')[-1]})"
    namen = {s["id"]: name(s) for s in lemma["senses"]}
    davor, _, rest = t["kontext"].partition(f"[{t['form']}]")
    blatt = re.fullmatch(SIGLE + r"_(\d+[rv][ab]?)_\d+", t["id"])
    if not blatt:
        sys.exit(f"{t['id']}: Blatt nicht lesbar")
    # Die Stellennummern der Arbeitspakete sagen auf der Seite niemandem etwas
    grund = "" if "Stelle" in r["begruendung"] else r["begruendung"]
    optionen = [namen[r["resolved"]]] + [n for i, n in namen.items() if i != r["resolved"]]
    optionen += ["Keine dieser Bedeutungen passt", "Das Lemma ist hier falsch", "Unklar"]
    return dict(
        id=t["id"], gruppe="A", kopf=f"{t['form']}, Lemma {lemma['orth']}",
        frage=f"Welche Bedeutung hat „{t['form']}“ an dieser Stelle?",
        merkmale=[("Lemma", lemma["orth"]), ("Bedeutungen im Lexikon", len(namen))],
        belege=[dict(werk="Kochbuch M11 (COR_M11)", fundstelle=f"Bl. {blatt[1]}", xml_id=t["id"],
                     treffer_davor=davor.strip(), treffer=t["form"], treffer_danach=rest.strip())],
        vorschlag=dict(text=e(f"KI-Vorschlag: {namen[r['resolved']]}"),
                       begruendung=e(f"Begründung des Modells für {'diese Stelle' if einzeln else 'das ganze Lemma'}: {grund}") if grund else "",
                       unsicherheit=e(f"Sicherheit nach Angabe des Modells: {SICHER[r['confidence']]}.")),
        optionen=optionen, sichtbar=len(optionen))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    lexikon = ba.lade_lexikon()
    konzepte = {k: re.sub(r" \([^()]*\)$", "", v) for k, v in ba.lade_konzepte().items()}
    ba.KONTEXT = 18
    tokens = {t["id"]: t for t in ba.tokens(ba.lies(kon.lem.tei(SIGLE)))}
    zeilen, _ = kon.korrigiert(SIGLE)
    gesetzt = [r for r in zeilen if r["resolved"] and r["confidence"] in SICHER]
    for r in gesetzt:
        w = tokens[r["xml_id"]]["w"]
        if w.get("ana") != f"lexicon.xml#{r['resolved']}" or w.get("lemmaRef") != f"lexicon.xml#{r['lemma_id']}":
            sys.exit(f"{r['xml_id']}: TEI und Tabelle verschieden")
    mehrere = [r for r in gesetzt if len(lexikon[r["lemma_id"]]["senses"]) > 1]
    einzeln = {r["xml_id"] for r in ba.lies_tsv(kon.tabelle(SIGLE, "sense-korrektur"), kon.KORREKTUR)}
    faelle = [bau_fall(r, tokens[r["xml_id"]], lexikon, konzepte, r["xml_id"] in einzeln) for r in ziehe(mehrere)]
    faelle.sort(key=lambda f: (f["merkmale"][0][1], f["id"]))
    stand = subprocess.run(["git", "log", "-1", "--format=%h, %ad", "--date=format:%d.%m.%Y", "--", f"tei/{SIGLE}.tei.xml"],
                           cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    seite = render(dict(
        kennung="mhdbdb-139-m11-bedeutungen", titel="Kochbuch M11: Bedeutungen prüfen",
        untertitel=f"{len(faelle)} Wörter aus dem Kochbuch M11 (CoReMA). Ein Sprachmodell hat ausgewählt, welche Bedeutung des Lemmas "
                   "an der Stelle gemeint ist. Stimmt das?",
        vorgang="#139",
        anleitung=[
            "Diese Datei ist vollständig. Sie brauchen keine Anmeldung und keine Installation.",
            "Tragen Sie oben Ihren Namen ein. Wählen Sie je Karte die Bedeutung, die an der Stelle gemeint ist, und stellen Sie den Stand "
            "auf <b>entschieden</b>. Bei Zweifeln wählen Sie <b>geprüft, bleibt offen</b>. Kommentare sind freiwillig.",
            "Eine Bedeutung ist hier eine Liste von Begriffen aus dem Begriffssystem, Definitionen gibt es nicht. Entscheidend sind die "
            "Begriffe, in denen sich die Bedeutungen eines Lemmas unterscheiden. Die Zahl in Klammern ist die Nummer der Bedeutung im Lexikon.",
            "<b>Der KI-Vorschlag steht als erste Antwort, er ist aber keine Entscheidung.</b> Treffen zwei Bedeutungen gleich gut, genügt ein "
            "kurzer Kommentar.",
            "Antworten werden im Browser gespeichert, die Anzeige oben rechts sagt, ob das gelingt. Zum Zurückschicken drücken Sie "
            "<b>JSON</b> und hängen die Datei an den Vorgang #139 an. Mit <b>Import</b> lesen Sie einen früheren Export wieder ein.",
        ],
        datenstand=[
            ("Text", f"tei/{SIGLE}.tei.xml, letzte Änderung {stand}"),
            ("Stichprobe", f"{len(faelle)} von {len(mehrere)} Wörtern mit einer am Kontext gewählten Bedeutung, zufällig gezogen, je Lemma "
                           f"höchstens {JE_LEMMA}. Daraus lässt sich keine Fehlerquote für das Buch rechnen."),
            ("Seite erzeugt mit", f"scripts/review/build-139-pruefseite.py am {date.today():%d.%m.%Y}")],
        gruppen=[dict(id="A", titel="Die Wörter", beschreibung="Nach dem Lemma geordnet.")],
        faelle=faelle))
    if "\u2014" in seite or re.search(r"https?://|<link\b|<script\s[^>]*src=", seite, re.I):
        sys.exit("Em-Dash oder externer Verweis in der Seite")
    ZIEL.write_text(seite, encoding="utf-8", newline="\n")
    with open(ZIEL_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\n")
        w.writerow(["id", "vorschlag"])
        w.writerows([f["id"], f["optionen"][0]] for f in faelle)
    print(f"{len(faelle)} Faelle aus {len(mehrere)} Woertern; {ZIEL.name} {len(seite.encode()) // 1024} KB")


if __name__ == "__main__":
    main()
