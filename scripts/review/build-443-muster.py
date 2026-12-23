#!/usr/bin/env python3
"""#443: die Musterseite des Pruefseiten-Formats, zum Ausprobieren und als Gegenstand der Tests.

Drei Faelle aus #359, die laengst entschieden oder erledigt sind; Antworten darauf wertet niemand aus. Die Belege
kommen aus ingest/review/359-borek/evidence.json (Stand 21.09.2026, wird nicht neu erzeugt), die Seite traegt kein
Tagesdatum: derselbe Code ergibt dieselbe Datei. Deshalb kann --pruefen sagen, ob die eingecheckte Seite noch zur
Vorlage passt.

Aufruf: python -P -E scripts/review/build-443-muster.py            schreibt examples/review-pages/443-muster.html
        python -P -E scripts/review/build-443-muster.py --pruefen  schreibt nichts, Exit 1 bei Abweichung
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_page import e, render  # noqa: E402

ZIEL = ROOT / "examples" / "review-pages" / "443-muster.html"
EVIDENZ = ROOT / "ingest" / "review" / "359-borek" / "evidence.json"


def beleg(faelle, form, xml_id):
    treffer = [b for f in faelle if f["form"] == form for b in f["belege"] if b["xml_id"] == xml_id]
    if len(treffer) != 1:
        sys.exit(f"{form}/{xml_id}: {len(treffer)} Belege statt 1 in {EVIDENZ.name}")
    b = treffer[0]
    return dict(b, werk=f"{b['autor']}: {b['titel']}", fundstelle=f"{b['sigle']}, Vers {b['zeile_n']}", wortart=b["pos"])


def spec():
    f = json.loads(EVIDENZ.read_text(encoding="utf-8"))["faelle"]
    return dict(
        kennung="mhdbdb-443-muster",
        titel="Musterseite für Prüfseiten",
        untertitel="Drei erledigte Fälle zum Ausprobieren. Was Sie hier eintragen, wird nicht ausgewertet.",
        vorgang="#443",
        anleitung=[
            "Tragen Sie oben Ihren Namen ein. Wählen Sie zu jedem Fall eine Antwort oder schreiben Sie eine eigene.",
            "Eine gewählte Antwort setzt den Fall auf <b>entschieden</b>. Wer nur Text einträgt, wählt den "
            "Bearbeitungsstand unten auf der Karte selbst.",
            "Beim Abhaken erklingt ein kurzer Ton. Der Knopf mit dem Lautsprecher schaltet ihn aus, der mit dem Mond "
            "wechselt zwischen dunkler und heller Ansicht.",
            "Zum Zurückschicken drücken Sie <b>JSON</b>. Auch der <b>Bericht</b> genügt, er enthält dieselben Daten.",
        ],
        datenstand=[("Belege", "Prüfseite zu #359, gesammelt am 21.09.2026"),
                    ("Seite erzeugt mit", "scripts/review/build-443-muster.py")],
        gruppen=[dict(id="A", titel="Mit Maschinenvorschlag", beschreibung="Der Vorschlag ist nicht vorausgewählt."),
                 dict(id="B", titel="Ohne Maschinenvorschlag", beschreibung="Hier steht nur der Beleg.")],
        faelle=[
            dict(id="jaget", gruppe="A", kopf="jaget", frage="Ist das Wort hier Verb oder Substantiv?",
                 merkmale=[("Lemma", "jagât")], belege=[beleg(f, "jaget", "AXR_752200_1")],
                 vorschlag=dict(text="Verb, also Lemma jagen",
                                begruendung=e("\"jaget ... nâch\" hat mit \"alexander\" ein Subjekt.")),
                 optionen=["Verb: jagen", "Substantiv: jagât", "Unklar"]),
            dict(id="gebeine", gruppe="A", kopf="gebeine", frage="Wessen Körper ist gemeint?",
                 merkmale=[("Lemma", "gebeine")], belege=[beleg(f, "gebeine", "AXU_23544_3")],
                 vorschlag=dict(text="Körper eines Tieres", begruendung=e("\"des orses\" ist das Pferd.")),
                 optionen=["Körper eines Tieres", "Körper eines Menschen", "Beides möglich", "Unklar",
                           "Das Lemma ist hier falsch"]),
            dict(id="oren", gruppe="B", kopf="ôren", frage="Was bezeichnet das Wort hier?",
                 merkmale=[("Lemma", "Ôren")], belege=[beleg(f, "oren", "ERB_4853_1")],
                 optionen=["Das Volk der Ôren", "Das Ohr", "Unklar"]),
        ],
        fuss="<p>Vorlage: <span class=\"mono\">scripts/review/review_page.py</span></p>",
    )


def main():
    seite = render(spec())
    if sys.argv[1:] == ["--pruefen"]:
        if ZIEL.read_text(encoding="utf-8") != seite:
            print(f"{ZIEL.name} passt nicht zur Vorlage. Neu erzeugen: python -P -E scripts/review/build-443-muster.py")
            return 1
        print(f"{ZIEL.name} passt zur Vorlage.")
        return 0
    if sys.argv[1:]:
        sys.exit(f"unbekannte Argumente: {sys.argv[1:]}")
    ZIEL.write_text(seite, encoding="utf-8")
    print(f"geschrieben: {ZIEL} ({len(seite.encode('utf-8')) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
