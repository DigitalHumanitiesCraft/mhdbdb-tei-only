#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit- und Integrationstests fuer .gemini/skills/pos-disambiguator/scripts/."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest
from lxml import etree

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import pos_common as pc  # noqa: E402


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPT_DIR / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


extract_mod = _load("extract_pos_tasks", "extract-pos-tasks.py")
validate_mod = _load("validate_pos_results", "validate-pos-results.py")
fix_mod = _load("prepare_fix_batch", "prepare-fix-batch.py")
review_mod = _load("build_review_page", "build-review-page.py")
apply_mod = _load("apply_pos_results", "apply-pos-results.py")


SAMPLE_LEXICON = """<?xml version="1.0" encoding="UTF-8"?>
<TEI xmlns="http://www.tei-c.org/ns/1.0">
  <text><body><div type="lexicon">
    <entry xml:id="lemma_1"><form type="lemma"><orth>der</orth></form><gramGrp><pos>ART</pos><pos>PRO</pos></gramGrp></entry>
    <entry xml:id="lemma_2"><form type="lemma"><orth>man</orth></form><gramGrp><pos>NOM</pos></gramGrp></entry>
    <entry xml:id="lemma_3"><form type="lemma"><orth>guot</orth></form><gramGrp><pos>ADJ</pos><pos>GRA</pos></gramGrp></entry>
    <entry xml:id="lemma_4"><form type="lemma"><orth>haben</orth></form><gramGrp><pos>VRB</pos><pos>VEX</pos></gramGrp></entry>
    <entry xml:id="lemma_5"><form type="lemma"><orth>aber</orth></form><gramGrp><pos>CNJ</pos></gramGrp></entry>
    <entry xml:id="lemma_6"><form type="lemma"><orth>niht</orth></form><gramGrp><pos>NEG</pos></gramGrp></entry>
    <entry xml:id="lemma_7"><form type="lemma"><orth>âne</orth></form><gramGrp><pos>NEG</pos><pos>PRP</pos></gramGrp></entry>
    <entry xml:id="lemma_8"><form type="lemma"><orth>sant</orth></form><gramGrp><pos>NAM</pos><pos>ADJ</pos></gramGrp></entry>
    <entry xml:id="lemma_9"><form type="lemma"><orth>wâr</orth></form><gramGrp><pos>ADJ</pos><pos>ADV</pos><pos>NOM</pos></gramGrp></entry>
    <entry xml:id="lemma_10"><form type="lemma"><orth>wellen</orth></form><gramGrp><pos>VEM</pos></gramGrp></entry>
  </div></body></text>
</TEI>
"""

SAMPLE_TEI_CRLF = (
    '<?xml version="1.0" encoding="UTF-8"?>\r\n'
    '<!-- Kommentar bleibt erhalten -->\r\n'
    '<TEI xmlns="http://www.tei-c.org/ns/1.0" xml:id="TST">\r\n'
    '  <teiHeader>\r\n'
    '    <fileDesc>\r\n'
    '      <titleStmt><title>Testtext</title><author>Anonym</author></titleStmt>\r\n'
    '      <publicationStmt><p>Test</p></publicationStmt>\r\n'
    '      <sourceDesc><msDesc><msIdentifier corresp="works.xml#work_1"><idno type="sigle">TST</idno></msIdentifier></msDesc></sourceDesc>\r\n'
    '    </fileDesc>\r\n'
    '    <encodingDesc><classDecl><taxonomy xml:id="genres"><category xml:id="g1"><gloss xml:lang="de">Predigt</gloss></category></taxonomy></classDecl></encodingDesc>\r\n'
    '    <revisionDesc>\r\n'
    '      <change when="2026-01-01" who="#editor">Initial</change>\r\n'
    '    </revisionDesc>\r\n'
    '  </teiHeader>\r\n'
    '  <text><body>\r\n'
    '    <div type="chapter" n="1">\r\n'
    '      <l n="1">\r\n'
    '        <w xml:id="TST_1_0" lemmaRef="lexicon.xml#lemma_1" pos="ART">der</w>\r\n'
    '        <w xml:id="TST_1_1" lemmaRef="lexicon.xml#lemma_2">man</w>\r\n'
    '        <w xml:id="TST_1_2" lemmaRef="lexicon.xml#lemma_3" pos="ADJ GRA"><hi rend="italic">guoter</hi></w>\r\n'
    '        <w xml:id="TST_1_3" lemmaRef="lexicon.xml#lemma_4" pos="VRB VEX">hat</w>\r\n'
    '        <w xml:id="TST_1_4" lemmaRef="lexicon.xml#lemma_5" pos="CNJ">aber</w>\r\n'
    '        <w xml:id="TST_1_5" lemmaRef="lexicon.xml#lemma_10" pos="PRO VEM">wiltu</w>\r\n'
    '        <w xml:id="TST_1_6" lemmaRef="lexicon.xml#lemma_3" pos="NOM ADJ">guot</w>\r\n'
    '        <w xml:id="TST_1_7" lemmaRef="lexicon.xml#lemma_9" pos="KOKOM">als</w>\r\n'
    '        <w xml:id="TST_1_8" lemmaRef="lexicon.xml#lemma_1">daz</w>\r\n'
    '        <w xml:id="TST_1_9">unlem</w>\r\n'
    '        <w xml:id="TST_1_10" lemmaRef="lexicon.xml#lemma_6" pos="PRO">niht</w>\r\n'
    '        <w xml:id="TST_1_11" lemmaRef="lexicon.xml#lemma_8" pos="ADJ">sant</w>\r\n'
    '        <w xml:id="TST_1_12" pos="NAM">Paulus</w>\r\n'
    '        <w xml:id="TST_1_13" pos="PRP">vür</w>\r\n'
    '        <w xml:id="TST_1_14" lemmaRef="lexicon.xml#lemma_9" pos="NOM">wâr</w>\r\n'
    '        <pc join="left">.</pc>\r\n'
    '      </l>\r\n'
    '    </div>\r\n'
    '  </body></text>\r\n'
    '</TEI>\r\n'
)


def _setup_fixture(tmp_path: Path):
    tei = tmp_path / "TST.tei.xml"
    lex = tmp_path / "lexicon.xml"
    out = tmp_path / "work"
    tei.write_bytes(SAMPLE_TEI_CRLF.encode("utf-8"))
    lex.write_text(SAMPLE_LEXICON, encoding="utf-8")
    return tei, lex, out


def test_extract_classifies_all_categories_and_preserves_totals(tmp_path):
    tei, lex, out = _setup_fixture(tmp_path)
    rc = extract_mod.main([str(tei), "--lexicon", str(lex), "--out-dir", str(out), "--batch-size", "10"])
    assert rc == 0

    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["total_words"] == 15
    assert manifest["counts"]["auto_total"] == 3  # TST_1_0 (ART), TST_1_1 (single lex), TST_1_2 (ADJ GRA)
    assert manifest["counts"]["llm_total"] == 6   # TST_1_3..TST_1_8
    assert manifest["counts"]["skip_total"] == 6  # TST_1_9..TST_1_14
    assert len(manifest["sections"]) == 1
    assert len(manifest["batches"]) == 1

    # Context file enthaelt Volltext inkl. nested <hi> Text, Interpunktion und Gattung aus encodingDesc
    ctx = (out / "section-001-context.txt").read_text(encoding="utf-8")
    assert "guoter" in ctx
    assert "wâr." in ctx
    assert "Gattungen: Predigt" in ctx

    # Mit --include-k6 und --include-unlemmatized kommen 4 weitere Ziele hinzu
    rc2 = extract_mod.main([
        str(tei), "--lexicon", str(lex), "--out-dir", str(out),
        "--include-k6", "--include-unlemmatized",
    ])
    assert rc2 == 0
    m2 = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m2["counts"]["llm_total"] == 10  # 6 + TST_1_9 + TST_1_10 + TST_1_11 + TST_1_14


def test_validate_catches_all_hard_errors_and_fix_loop_recovers(tmp_path):
    tei, lex, out = _setup_fixture(tmp_path)
    extract_mod.main([str(tei), "--lexicon", str(lex), "--out-dir", str(out)])

    # Fehlerhafte Ergebnisdatei mit allen typischen Defekten + 1 fehlende ID (TST_1_8)
    bad_rows = [
        {"xml_id": "TST_1_3", "new_pos": "ART", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "falsch ART"},
        {"xml_id": "TST_1_4", "new_pos": "KOKOM", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "erfunden"},
        {"xml_id": "TST_1_5", "new_pos": "PRO VEM", "reason_attr": "wilt+du", "confidence": "high", "flag": "", "rationale": "umgekehrt"},
        {"xml_id": "TST_1_6", "new_pos": "ADJ NOM", "reason_attr": "guot+x", "confidence": "low", "flag": "", "rationale": "a+b verboten bei ADJ NOM"},
        {"xml_id": "TST_1_7", "new_pos": "ADV", "reason_attr": "stray", "confidence": "high", "flag": "", "rationale": "reason auf Einzeltag"},
    ]
    pc.write_tsv(out / "batch-001-result.tsv", pc.RESULT_FIELDS, bad_rows)

    assert validate_mod.main([str(out)]) == 1
    rep = json.loads((out / "validation-report.json").read_text(encoding="utf-8"))
    assert not rep["is_clean"]
    assert rep["summary"]["total_missing"] == 1
    assert rep["summary"]["total_invalid_ids"] == 5
    assert rep["missing_by_batch"]["batch-001.tsv"] == ["TST_1_8"]

    # prepare-fix-batch erzeugt genau alle 6 offenen/fehlerhaften IDs
    assert fix_mod.main([str(out)]) == 0
    fix_task = pc.read_tsv(out / "batch-001-FIX-TASK.tsv", pc.BATCH_FIELDS)
    assert [r["xml_id"] for r in fix_task] == [f"TST_1_{i}" for i in range(3, 9)]

    # Saubere FIX-Datei ueberschreibt via Last-Write-Wins
    good_fix = [
        {"xml_id": "TST_1_3", "new_pos": "VRB", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "Vollverb Besitz"},
        {"xml_id": "TST_1_4", "new_pos": "CCNJ", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "koordinierend"},
        {"xml_id": "TST_1_5", "new_pos": "VEM PRO", "reason_attr": "wilt+du", "confidence": "high", "flag": "", "rationale": "Enklise Modalverb+Pronomen"},
        {"xml_id": "TST_1_6", "new_pos": "ADJ NOM", "reason_attr": "Kontext laesst Adjektiv und Substantivierung offen", "confidence": "low", "flag": "", "rationale": "unentscheidbar nach #387"},
        {"xml_id": "TST_1_7", "new_pos": "ADV", "reason_attr": "", "confidence": "medium", "flag": "lemma_suspect", "rationale": "Vergleichspartikel als"},
        {"xml_id": "TST_1_8", "new_pos": "", "reason_attr": "", "confidence": "low", "flag": "abstain", "rationale": "Kontext unvollstaendig"},
    ]
    pc.write_tsv(out / "batch-001-result_FIX-01.tsv", pc.RESULT_FIELDS, good_fix)

    assert validate_mod.main([str(out)]) == 0
    rep2 = json.loads((out / "validation-report.json").read_text(encoding="utf-8"))
    assert rep2["is_clean"]
    assert rep2["summary"]["overrides_lww"] == 5

    # Eskalations-Task enthaelt low/flag/Doppeltag-Faelle
    assert fix_mod.main([str(out), "--escalate"]) == 0
    esc = pc.read_tsv(out / "escalation-task.tsv", fix_mod.ESCALATION_FIELDS)
    assert set(r["xml_id"] for r in esc) == {"TST_1_5", "TST_1_6", "TST_1_7", "TST_1_8"}


def test_watchlist_and_lexicon_checks():
    # niht -> PRO triggert Watch-List #1
    errs, warns = pc.validate_decision_row(
        {"xml_id": "X_1", "new_pos": "PRO", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "test"},
        {"form": "niht", "lemma": "niht", "lemma_id": "lemma_6", "lexicon_pos": "NEG", "short_context": "er [niht] kam"},
    )
    assert not errs
    assert any("Watch-List #1" in w for w in warns)

    # Substantiviertes ADJ -> NOM unter ADJ-Lemma gibt KEINE Lexikon-Warnung
    errs2, warns2 = pc.validate_decision_row(
        {"xml_id": "X_2", "new_pos": "NOM", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "substantiviert"},
        {"form": "guote", "lemma": "guot", "lemma_id": "lemma_3", "lexicon_pos": "ADJ", "short_context": "der [guote] sprach"},
    )
    assert not errs2 and not warns2

    # CNJ -> CCNJ unter CNJ-Lemma gibt KEINE Lexikon-Warnung
    errs3, warns3 = pc.validate_decision_row(
        {"xml_id": "X_3", "new_pos": "CCNJ", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "nebenordnend"},
        {"form": "aber", "lemma": "aber", "lemma_id": "lemma_5", "lexicon_pos": "CNJ", "short_context": "er [aber] gie"},
    )
    assert not errs3 and not warns3

    # vuer war -> NOM triggert Watch-List #6 (SKILL.md §3 #6)
    errs4, warns4 = pc.validate_decision_row(
        {"xml_id": "X_4", "new_pos": "NOM", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "test"},
        {"form": "wâr", "lemma": "wâr", "lemma_id": "lemma_9", "lexicon_pos": "ADJ | ADV | NOM", "short_context": "ich sage vür [wâr] daz"},
    )
    assert not errs4
    assert any("Watch-List #6" in w for w in warns4)

    # nüt -> PRO triggert Watch-List #1 nach norm_word (ü -> u -> "nut")
    errs_nut, warns_nut = pc.validate_decision_row(
        {"xml_id": "X_NUT", "new_pos": "PRO", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "test"},
        {"form": "nüt", "lemma": "niht", "lemma_id": "lemma_6", "lexicon_pos": "NEG", "short_context": "er [nüt] sach"},
    )
    assert not errs_nut
    assert any("Watch-List #1" in w for w in warns_nut)

    # abstain mit non-empty new_pos ist harter Fehler
    errs5, _ = pc.validate_decision_row(
        {"xml_id": "X_5", "new_pos": "NOM", "reason_attr": "", "confidence": "low", "flag": "abstain", "rationale": "unklar"},
        {"form": "x", "lemma": "", "lemma_id": "", "lexicon_pos": "", "short_context": "[x]"},
    )
    assert errs5

    # Korpusbelegte Kontraktionen PRO NEG (er+ne) und PRP VRB (ze+dolne) sind gueltig
    errs6, warns6 = pc.validate_decision_row(
        {"xml_id": "X_6", "new_pos": "PRO NEG", "reason_attr": "er+ne", "confidence": "high", "flag": "", "rationale": "Kontraktion er+ne"},
        {"form": "ern", "lemma": "erne", "lemma_id": "lemma_8335", "lexicon_pos": "NEG | PRO", "short_context": "wol [ern] gaebe"},
    )
    assert not errs6 and not warns6
    errs7, warns7 = pc.validate_decision_row(
        {"xml_id": "X_7", "new_pos": "PRP VRB", "reason_attr": "ze+dolne", "confidence": "high", "flag": "", "rationale": "Kontraktion ze+dolne"},
        {"form": "zedolne", "lemma": "doln", "lemma_id": "lemma_1151", "lexicon_pos": "VRB", "short_context": "im [zedolne] was"},
    )
    assert not errs7 and not warns7


def test_review_page_and_surgical_apply_preserve_crlf_and_comments(tmp_path):
    tei, lex, out = _setup_fixture(tmp_path)
    orig_bytes = tei.read_bytes()
    extract_mod.main([str(tei), "--lexicon", str(lex), "--out-dir", str(out)])

    good = [
        {"xml_id": "TST_1_3", "new_pos": "VRB", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "Vollverb"},
        {"xml_id": "TST_1_4", "new_pos": "CCNJ", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "koordinierend"},
        {"xml_id": "TST_1_5", "new_pos": "VEM PRO", "reason_attr": "wilt+du", "confidence": "high", "flag": "", "rationale": "Enklise"},
        {"xml_id": "TST_1_6", "new_pos": "NOM", "reason_attr": "", "confidence": "medium", "flag": "", "rationale": "Substantiv"},
        {"xml_id": "TST_1_7", "new_pos": "ADV", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "Vergleich"},
        {"xml_id": "TST_1_8", "new_pos": "", "reason_attr": "", "confidence": "low", "flag": "abstain", "rationale": "offen"},
    ]
    pc.write_tsv(out / "batch-001-result.tsv", pc.RESULT_FIELDS, good)

    # Pruefseite (#443) bauen und pruefen (kein Em-Dash, noindex, JSON-Export-Format)
    html_out = out / "pruefseite-TST.html"
    assert review_mod.main([str(out), "--out", str(html_out), "--sample", "50", "--seed", "7"]) == 0
    html_text = html_out.read_text(encoding="utf-8")
    assert "\u2014" not in html_text
    assert 'content="noindex"' in html_text
    assert "window.__PRUEFDATEN__" in html_text
    assert "TST_1_8" in html_text
    assert "wilt+du" in html_text

    # Trockenlauf aendert TEI nicht
    assert apply_mod.main([str(out), "--include-auto"]) == 0
    assert tei.read_bytes() == orig_bytes

    # Echter Apply mit Provenance
    prov_dir = tmp_path / "prov"
    assert apply_mod.main([
        str(out), "--include-auto", "--model", "Gemini Test",
        "--provenance-dir", str(prov_dir), "--apply",
    ]) == 0

    new_bytes = tei.read_bytes()
    assert b"\r\n" in new_bytes
    assert b"<!-- Kommentar bleibt erhalten -->" in new_bytes
    root = etree.fromstring(new_bytes)
    by_id = {w.get(pc.XML_ID_ATTR): w for w in root.findall(".//tei:body//tei:w", pc.NS)}
    assert by_id["TST_1_0"].get("pos") == "DET"
    assert by_id["TST_1_1"].get("pos") == "NOM"
    assert by_id["TST_1_2"].get("pos") == "ADJ"
    assert "".join(by_id["TST_1_2"].itertext()) == "guoter"
    assert by_id["TST_1_3"].get("pos") == "VRB"
    assert by_id["TST_1_4"].get("pos") == "CCNJ"
    assert by_id["TST_1_5"].get("pos") == "VEM PRO"
    assert by_id["TST_1_5"].get("reason") == "wilt+du"
    assert by_id["TST_1_6"].get("pos") == "NOM"
    assert by_id["TST_1_6"].get("reason") is None
    assert by_id["TST_1_7"].get("pos") == "ADV"
    assert by_id["TST_1_8"].get("pos") is None  # abstain wurde nicht geschrieben
    assert (prov_dir / "TST-provenance.md").exists()
    assert (prov_dir / "TST-decisions.tsv").exists()

    # Zweiter Apply-Versuch auf geaenderte TEI bricht am SHA-256-Guard ab
    with pytest.raises(pc.HardError, match="SHA-256"):
        apply_mod.main([str(out), "--include-auto"])


def test_verify_patched_tei_rejects_text_mutation(tmp_path):
    orig = SAMPLE_TEI_CRLF.encode("utf-8")
    tampered = SAMPLE_TEI_CRLF.replace(">man<", ">mann<").encode("utf-8")
    with pytest.raises(pc.HardError, match="Worttext geaendert"):
        apply_mod.verify_patched_tei(orig, tampered, set())


def test_extract_multisection_splits_cleanly_at_div_boundaries(tmp_path):
    # 240 Woerter in 4 divs à 60 Woerter, section-size=110 -> mindestens 2 Sektionen mit Overlap
    divs = []
    wid = 0
    for d in range(1, 5):
        ws = []
        for _ in range(60):
            wid += 1
            pos = "ADJ ADV" if wid % 5 == 0 else "NOM"
            ws.append(f'<w xml:id="BIG_{wid}" lemmaRef="lexicon.xml#lemma_3" pos="{pos}">guot</w>')
        divs.append(f'<div type="chapter" n="{d}"><p>{" ".join(ws)}</p></div>')
    xml_str = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<TEI xmlns="http://www.tei-c.org/ns/1.0" xml:id="BIG">\n'
        '<teiHeader><fileDesc><titleStmt><title>Big</title></titleStmt>'
        '<publicationStmt><p>x</p></publicationStmt>'
        '<sourceDesc><msDesc><msIdentifier corresp="works.xml#w"><idno type="sigle">BIG</idno></msIdentifier></msDesc></sourceDesc>'
        '</fileDesc><revisionDesc><change when="2026-01-01" who="#editor">init</change></revisionDesc></teiHeader>\n'
        f'<text><body>{"".join(divs)}</body></text></TEI>\n'
    )
    tei = tmp_path / "BIG.tei.xml"
    lex = tmp_path / "lex.xml"
    out = tmp_path / "out"
    tei.write_text(xml_str, encoding="utf-8")
    lex.write_text(SAMPLE_LEXICON, encoding="utf-8")

    rc = extract_mod.main([
        str(tei), "--lexicon", str(lex), "--out-dir", str(out),
        "--section-size", "110", "--overlap", "10", "--batch-size", "15",
    ])
    assert rc == 0
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m["total_words"] == 240
    assert len(m["sections"]) == 2
    assert m["sections"][0]["word_count"] == 120  # exakt an div-Grenze nach 2x60 geschnitten
    assert m["sections"][1]["word_count"] == 120
    assert m["counts"]["llm_total"] == 48
    assert sum(b["row_count"] for b in m["batches"]) == 48
    assert all((out / b["section_file"]).exists() for b in m["batches"])


def test_review_regressions_a1_a3_a4_a5_a6_b2(tmp_path):
    # A1: Apostroph in doppelten Anfuehrungszeichen in @reason (wie ADP_100500_1) + > im Attribut
    # A3: Internes \n und \t in <w>-Text (wie WZB_34ra_11_0)
    # A6: Bestehendes <w @reason> mit nicht-kanonischem Doppeltag wird geschuetzt (skip_reason_nonstandard)
    tei_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<TEI xmlns="http://www.tei-c.org/ns/1.0" xml:id="REG">\n'
        '<teiHeader><fileDesc><titleStmt><title>Reg</title></titleStmt>'
        '<publicationStmt><p>x</p></publicationStmt>'
        '<sourceDesc><msDesc><msIdentifier corresp="works.xml#w"><idno type="sigle">REG</idno></msIdentifier></msDesc></sourceDesc>'
        '</fileDesc><revisionDesc><change when="2026-01-01" who="#editor">init</change></revisionDesc></teiHeader>\n'
        '<text><body><p>\n'
        '  <w xml:id="R_1" lemmaRef="lexicon.xml#lemma_4" pos="VRB VEX" reason="contraction \'geschuoph er\' | x>y">hat</w>\n'
        '  <w xml:id="R_2" lemmaRef="lexicon.xml#lemma_5" pos="CNJ">aber\n\t   hier</w>\n'
        '  <w xml:id="R_3" lemmaRef="lexicon.xml#lemma_1" pos="PRP ART" reason="an+die">andie</w>\n'
        '</p></body></text></TEI>\n'
    )
    tei = tmp_path / "REG.tei.xml"
    lex = tmp_path / "lex.xml"
    out = tmp_path / "out"
    tei.write_text(tei_xml, encoding="utf-8")
    lex.write_text(SAMPLE_LEXICON, encoding="utf-8")

    # A4: Alte escalation-result.tsv vor Re-Extraktion anlegen -> muss weggeraeumt werden
    out.mkdir(parents=True, exist_ok=True)
    stale_esc = out / "escalation-result.tsv"
    stale_esc.write_text("stale", encoding="utf-8")

    assert extract_mod.main([str(tei), "--lexicon", str(lex), "--out-dir", str(out), "--batch-size", "1"]) == 0
    assert not stale_esc.exists()

    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    # R_1 und R_3 haben @reason + Leerzeichen -> beide geschuetzt! Nur R_2 (mit \n\t) ist LLM-Ziel
    assert m["counts"]["by_category"].get("skip_reason_nonstandard") == 2
    assert m["counts"]["llm_total"] == 1
    b1 = pc.read_tsv(out / "batch-001.tsv", pc.BATCH_FIELDS)
    assert b1[0]["xml_id"] == "R_2"
    assert b1[0]["form"] == "aber hier"

    # A1 direkt an patch_w_open_tag & patch_tei_text: Apostroph & > in @reason sauber ersetzt bzw. entfernt
    patched_single, n1, ids1 = apply_mod.patch_tei_text(
        tei_xml, {"R_1": ("VRB", "")}, "test single", when="2026-12-17"
    )
    assert n1 == 1 and ids1 == ["R_1"]
    apply_mod.verify_patched_tei(tei_xml.encode("utf-8"), patched_single.encode("utf-8"), {"R_1"})
    r1_el = etree.fromstring(patched_single.encode("utf-8")).find(".//tei:w[@xml:id='R_1']", pc.NS)
    assert r1_el.get("pos") == "VRB"
    assert r1_el.get("reason") is None

    patched_fusion, n2, ids2 = apply_mod.patch_tei_text(
        tei_xml, {"R_1": ("VRB PRO", "geschuoph+er")}, "test fusion", when="2026-12-17"
    )
    assert n2 == 1 and ids2 == ["R_1"]
    apply_mod.verify_patched_tei(tei_xml.encode("utf-8"), patched_fusion.encode("utf-8"), {"R_1"})
    r1_f = etree.fromstring(patched_fusion.encode("utf-8")).find(".//tei:w[@xml:id='R_1']", pc.NS)
    assert r1_f.get("pos") == "VRB PRO"
    assert r1_f.get("reason") == "geschuoph+er"

    # A5: Doppelte xml_id in Basis-Result ist Fehler, wird aber durch _FIX-01.tsv per LWW geheilt
    dup_base = [
        {"xml_id": "R_2", "new_pos": "CCNJ", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "a"},
        {"xml_id": "R_2", "new_pos": "CCNJ", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "b"},
    ]
    pc.write_tsv(out / "batch-001-result.tsv", pc.RESULT_FIELDS, dup_base)
    assert validate_mod.main([str(out)]) == 1
    pc.write_tsv(out / "batch-001-result_FIX-01.tsv", pc.RESULT_FIELDS, [dup_base[0]])
    assert validate_mod.main([str(out)]) == 0


def test_pilot_refinements_cnj_adv_and_extended_k6(tmp_path):
    # Pilot-Feinschliff 1: als/denne/doch -> ADV unter CNJ-Lexikon erzeugt KEINE Lexikon-Warnung,
    # waehrend echte Abweichung (wande -> VRB) weiterhin warnt
    e1, w1 = pc.validate_decision_row(
        {"xml_id": "P_1", "new_pos": "ADV", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "Vergleichspartikel"},
        {"form": "als", "lemma": "als", "lemma_id": "lemma_148", "lexicon_pos": "CNJ", "short_context": "groezer [als] er"},
    )
    assert not e1 and not w1

    e2, w2 = pc.validate_decision_row(
        {"xml_id": "P_2", "new_pos": "VRB", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "1. Sg. Praet. waenen"},
        {"form": "wande", "lemma": "wande", "lemma_id": "lemma_7387", "lexicon_pos": "CNJ", "short_context": "ich [wande] daz"},
    )
    assert not e2 and any("nicht in Lexikon-POS" in w for w in w2)

    # Pilot-Feinschliff 2: K6 erfasst vil->ADJ, ane->PRP ohne Lemma und ivdin->NAM
    tei_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<TEI xmlns="http://www.tei-c.org/ns/1.0" xml:id="K6T">\n'
        '<teiHeader><fileDesc><titleStmt><title>K6</title></titleStmt>'
        '<publicationStmt><p>x</p></publicationStmt>'
        '<sourceDesc><msDesc><msIdentifier corresp="works.xml#w"><idno type="sigle">K6T</idno></msIdentifier></msDesc></sourceDesc>'
        '</fileDesc><revisionDesc><change when="2026-01-01" who="#editor">init</change></revisionDesc></teiHeader>\n'
        '<text><body><p>\n'
        '  <w xml:id="K6_1" pos="ADJ">vil</w>\n'
        '  <w xml:id="K6_2" pos="PRP">ane</w>\n'
        '  <w xml:id="K6_3" pos="NAM">ivdin</w>\n'
        '  <w xml:id="K6_4" pos="NOM">man</w>\n'
        '</p></body></text></TEI>\n'
    )
    tei = tmp_path / "K6T.tei.xml"
    lex = tmp_path / "lex.xml"
    out = tmp_path / "out"
    tei.write_text(tei_xml, encoding="utf-8")
    lex.write_text(SAMPLE_LEXICON, encoding="utf-8")

    assert extract_mod.main([str(tei), "--lexicon", str(lex), "--out-dir", str(out), "--include-k6"]) == 0
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m["counts"]["by_category"].get("K6_suspect") == 3
    b1 = pc.read_tsv(out / "batch-001.tsv", pc.BATCH_FIELDS)
    assert [r["xml_id"] for r in b1] == ["K6_1", "K6_2", "K6_3"]


def test_multiword_lemma_unit_never_auto_inherits(tmp_path):
    # POS-TAGSET.md §7 (PR #826 Review-Befund): aufeinanderfolgende <w> mit gleichem @lemmaRef
    # duerfen NICHT per auto_inherit die Wortart der Einheit erhalten (z. B. zer+tayl -> VRB+VRB).
    tei_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<TEI xmlns="http://www.tei-c.org/ns/1.0" xml:id="MWU">\n'
        '<teiHeader><fileDesc><titleStmt><title>MWU</title></titleStmt>'
        '<publicationStmt><p>x</p></publicationStmt>'
        '<sourceDesc><msDesc><msIdentifier corresp="works.xml#w"><idno type="sigle">MWU</idno></msIdentifier></msDesc></sourceDesc>'
        '</fileDesc><revisionDesc><change when="2026-01-01" who="#editor">init</change></revisionDesc></teiHeader>\n'
        '<text><body><p>\n'
        '  <w xml:id="MW_1" lemmaRef="lexicon.xml#lemma_2">man</w>\n'
        '  <w xml:id="MW_2" lemmaRef="lexicon.xml#lemma_10">zer</w>\n'
        '  <w xml:id="MW_3" lemmaRef="lexicon.xml#lemma_10">tayl</w>\n'
        '</p></body></text></TEI>\n'
    )
    tei = tmp_path / "MWU.tei.xml"
    lex = tmp_path / "lex.xml"
    out = tmp_path / "out"
    tei.write_text(tei_xml, encoding="utf-8")
    lex.write_text(SAMPLE_LEXICON, encoding="utf-8")

    assert extract_mod.main([str(tei), "--lexicon", str(lex), "--out-dir", str(out)]) == 0
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    # MW_1 ist Einzel-Token mit 1-POS-Lemma -> auto_inherit; MW_2 & MW_3 sind Mehrwort-Einheit -> LLM!
    assert m["counts"]["auto_total"] == 1
    assert m["counts"]["llm_total"] == 2
    auto = pc.read_tsv(out / "auto-deterministic.tsv", pc.AUTO_FIELDS)
    assert [r["xml_id"] for r in auto] == ["MW_1"]
    b1 = pc.read_tsv(out / "batch-001.tsv", pc.BATCH_FIELDS)
    assert [r["xml_id"] for r in b1] == ["MW_2", "MW_3"]


def test_review_page_escapes_backticks_in_llm_fields(tmp_path):
    # PR #826 Review Runde 2: Backticks in LLM-rationale / @reason duerfen review_page.render() nicht crashen.
    tei, lex, out = _setup_fixture(tmp_path)
    extract_mod.main([str(tei), "--lexicon", str(lex), "--out-dir", str(out)])
    good = [
        {"xml_id": "TST_1_3", "new_pos": "VRB", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "Vollverb `hat` mit Objekt"},
        {"xml_id": "TST_1_4", "new_pos": "CCNJ", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "`aber` koordinierend"},
        {"xml_id": "TST_1_5", "new_pos": "VEM PRO", "reason_attr": "wilt+du", "confidence": "high", "flag": "", "rationale": "Enklise `wilt+du`"},
        {"xml_id": "TST_1_6", "new_pos": "ADJ NOM", "reason_attr": "Beleg `guot` bleibt offen", "confidence": "low", "flag": "", "rationale": "offen nach `#387`"},
        {"xml_id": "TST_1_7", "new_pos": "ADV", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "Vergleich `als`"},
        {"xml_id": "TST_1_8", "new_pos": "DET", "reason_attr": "", "confidence": "high", "flag": "", "rationale": "Artikel `daz`"},
    ]
    pc.write_tsv(out / "batch-001-result.tsv", pc.RESULT_FIELDS, good)
    html_out = out / "pruefseite-backtick.html"
    assert review_mod.main([str(out), "--out", str(html_out), "--sample", "50", "--seed", "7"]) == 0
    html_text = html_out.read_text(encoding="utf-8")
    assert "&#96;hat&#96;" in html_text
    assert "&#96;guot&#96;" in html_text
    assert "&#96;#387&#96;" in html_text
