#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests fuer apply-27-k1-k3.py und build-27-golden-set.py (#27)."""

import importlib.util
from pathlib import Path
from lxml import etree

SCRIPT_DIR = Path(__file__).resolve().parent


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPT_DIR / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


k13 = _load("apply_27_k1_k3", "apply-27-k1-k3.py")
golden = _load("build_27_golden_set", "build-27-golden-set.py")

LEX_XML = """<?xml version="1.0" encoding="UTF-8"?>
<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body><div type="lexicon">
  <entry xml:id="lemma_1"><form type="lemma"><orth>der</orth></form><gramGrp><pos>ART</pos></gramGrp></entry>
  <entry xml:id="lemma_2"><form type="lemma"><orth>guot</orth></form><gramGrp><pos>ADJ</pos><pos>GRA</pos></gramGrp></entry>
  <entry xml:id="lemma_3"><form type="lemma"><orth>als</orth></form><gramGrp><pos>CNJ</pos></gramGrp></entry>
</div></body></text></TEI>
"""

TEI_CRLF = (
    '<?xml version="1.0" encoding="UTF-8"?>\r\n'
    '<!-- Kommentar -->\r\n'
    '<TEI xmlns="http://www.tei-c.org/ns/1.0" xml:id="T1">\r\n'
    '  <teiHeader><fileDesc><titleStmt><title>T1</title></titleStmt><publicationStmt><p>x</p></publicationStmt>'
    '<sourceDesc><msDesc><msIdentifier corresp="works.xml#w"><idno type="sigle">T1</idno></msIdentifier></msDesc></sourceDesc></fileDesc>'
    '<revisionDesc>\r\n      <change when="2026-01-01" who="#editor">init</change>\r\n    </revisionDesc></teiHeader>\r\n'
    '  <text><body><p>\r\n'
    '    <w xml:id="T1_1" lemmaRef="lexicon.xml#lemma_1" pos="ART">der</w>\r\n'
    '    <w xml:id="T1_2" lemmaRef="lexicon.xml#lemma_1" pos="ART CNJ">daz</w>\r\n'
    '    <w xml:id="T1_3" lemmaRef="lexicon.xml#lemma_1" pos="PRP ART" reason="contraction \'an die\'">andie</w>\r\n'
    '    <w xml:id="T1_4" lemmaRef="lexicon.xml#lemma_2" pos="ADJ GRA">guoter</w>\r\n'
    '    <w xml:id="T1_5" lemmaRef="lexicon.xml#lemma_2" pos="NOM ADJ ADV GRA">minste</w>\r\n'
    '    <w xml:id="T1_6" lemmaRef="lexicon.xml#lemma_3" pos="SCJN">ob</w>\r\n'
    '    <w xml:id="T1_7" lemmaRef="lexicon.xml#lemma_3" pos="KOKOM">als</w>\r\n'
    '  </p></body></text>\r\n'
    '</TEI>\r\n'
)


def test_k1_extract_and_k2_k3_surgical_apply(tmp_path):
    tei_dir = tmp_path / "tei"
    tei_dir.mkdir()
    tei = tei_dir / "T1.tei.xml"
    tei.write_bytes(TEI_CRLF.encode("utf-8"))
    lex = tmp_path / "lexicon.xml"
    lex.write_text(LEX_XML, encoding="utf-8")

    # K1 extract findet genau SCJN und KOKOM (mit Vorschlag SCNJ fuer SCJN)
    k1_out = tmp_path / "k1"
    assert k13.main(["--class", "k1-extract", "--tei-dir", str(tei_dir), "--lexicon", str(lex), "--out-dir", str(k1_out)]) == 0
    lines = (k1_out / "belege.tsv").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3  # Header + 2 Rest-Tags
    assert "SCJN" in lines[1] and "\tSCNJ\t" in lines[1]
    assert "KOKOM" in lines[2]

    # K2 Trockenlauf aendert Datei nicht
    orig = tei.read_bytes()
    assert k13.main(["--class", "k2", "--tei-dir", str(tei_dir), "--jobs", "1"]) == 0
    assert tei.read_bytes() == orig

    # K2 --apply wandelt ART->DET (inkl. PRP ART mit Apostroph-@reason), erhaelt CRLF & Kommentar
    assert k13.main(["--class", "k2", "--tei-dir", str(tei_dir), "--jobs", "1", "--apply"]) == 0
    after_k2 = tei.read_bytes()
    assert b"\r\n" in after_k2 and b"<!-- Kommentar -->" in after_k2
    root2 = etree.fromstring(after_k2)
    by_id = {w.get(k13.XML_ID_ATTR): w for w in root2.findall(".//tei:body//tei:w", k13.NS)}
    assert by_id["T1_1"].get("pos") == "DET"
    assert by_id["T1_2"].get("pos") == "DET CNJ"
    assert by_id["T1_3"].get("pos") == "PRP DET"
    assert by_id["T1_3"].get("reason") == "contraction 'an die'"

    # K3 --apply kollabiert ADJ GRA -> ADJ und NOM ADJ ADV GRA -> NOM ADJ ADV
    assert k13.main(["--class", "k3", "--tei-dir", str(tei_dir), "--jobs", "1", "--apply"]) == 0
    root3 = etree.fromstring(tei.read_bytes())
    by_id3 = {w.get(k13.XML_ID_ATTR): w for w in root3.findall(".//tei:body//tei:w", k13.NS)}
    assert by_id3["T1_4"].get("pos") == "ADJ"
    assert by_id3["T1_5"].get("pos") == "NOM ADJ ADV"


def test_golden_eval_gate_threshold(tmp_path):
    g_tsv = tmp_path / "golden-set-200.tsv"
    p_pass = tmp_path / "pred-pass.tsv"
    p_fail = tmp_path / "pred-fail.tsv"

    hdr = "\t".join(golden.GOLDEN_FIELDS)
    g_rows = [hdr]
    p_pass_rows = ["xml_id\tnew_pos"]
    p_fail_rows = ["xml_id\tnew_pos"]
    for i in range(1, 21):
        g_rows.append(f"{i}\tK4:ADJ ADV\tT1\tID_{i}\tguot\tADJ ADV\tlemma_2\tguot\tADJ\t[guot]\tADJ\t\t")
        # 19/20 = 95% -> PASS; 18/20 = 90% -> FAIL
        p_pass_rows.append(f"ID_{i}\t{'ADV' if i == 1 else 'ADJ'}")
        p_fail_rows.append(f"ID_{i}\t{'ADV' if i in (1, 2) else 'ADJ'}")

    g_tsv.write_text("\n".join(g_rows) + "\n", encoding="utf-8")
    p_pass.write_text("\n".join(p_pass_rows) + "\n", encoding="utf-8")
    p_fail.write_text("\n".join(p_fail_rows) + "\n", encoding="utf-8")

    assert golden.main(["--eval", str(p_pass), "--golden", str(g_tsv)]) == 0
    assert golden.main(["--eval", str(p_fail), "--golden", str(g_tsv)]) == 1


def test_golden_html_443_and_json_import_roundtrip(tmp_path):
    import json

    rows = [
        {
            "nr": "1", "stratum": "K4:ADJ ADV", "sigle": "T1", "xml_id": "T1_1",
            "form": "guot", "old_pos": "ADJ ADV", "lemma_id": "lemma_2",
            "lemma": "guot", "lexicon_pos": "ADJ", "context": "ein [guot] man",
            "gold_pos": "", "gold_reason": "", "gold_note": "",
        },
        {
            "nr": "2", "stratum": "S:contraction", "sigle": "T1", "xml_id": "T1_2",
            "form": "wiltu", "old_pos": "PRO VEM", "lemma_id": "lemma_1",
            "lemma": "wellen", "lexicon_pos": "VEM", "context": "[wiltu] komen",
            "gold_pos": "", "gold_reason": "", "gold_note": "",
        },
    ]
    html_str = golden.render_golden_html(rows, seed=42)
    assert "window.__PRUEFDATEN__" in html_str
    assert "Kein Maschinenvorschlag" in html_str
    assert "\u2014" not in html_str

    g_tsv = tmp_path / "golden-set-200.tsv"
    with open(g_tsv, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(golden.GOLDEN_FIELDS) + "\n")
        for r in rows:
            f.write("\t".join(r[k] for k in golden.GOLDEN_FIELDS) + "\n")

    rev_json = tmp_path / "kzw-export.json"
    rev_json.write_text(json.dumps({
        "format": "mhdbdb-pruefseite",
        "kennung": "pos-golden-200-s42",
        "antworten": [
            {"id": "T1_1", "stand": "entschieden", "antwort": "ADJ", "freieAntwort": "", "kommentar": "attributiv"},
            {"id": "T1_2", "stand": "entschieden", "antwort": "VEM PRO", "freieAntwort": "", "kommentar": "wilt+du"},
        ],
    }), encoding="utf-8")

    assert golden.main(["--import-json", str(rev_json), "--golden", str(g_tsv)]) == 0
    lines = g_tsv.read_text(encoding="utf-8").splitlines()
    assert "\tADJ\t\tattributiv" in lines[1]
    assert "\tVEM PRO\twilt+du\twilt+du" in lines[2]
