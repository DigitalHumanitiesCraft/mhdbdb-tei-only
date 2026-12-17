#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gemeinsame Konstanten, Tagset-Pruefung, Lexikon-Loader und TSV-IO
fuer den MHDBDB PoS-Disambiguator Skill (.gemini/skills/pos-disambiguator/).

Kanonische Tagset-Referenz: docs/POS-TAGSET.md
"""

import hashlib
import io
import re
import sys
from pathlib import Path
from lxml import etree

TEI_NS = "http://www.tei-c.org/ns/1.0"
XML_NS = "http://www.w3.org/XML/1998/namespace"
NS = {"tei": TEI_NS, "xml": XML_NS}
XML_ID_ATTR = f"{{{XML_NS}}}id"

# Repo-Wurzel aus .gemini/skills/pos-disambiguator/scripts/pos_common.py
REPO_ROOT = Path(__file__).resolve().parents[4]

# Normatives 19er-Tagset (docs/POS-TAGSET.md §1)
VALID_19 = frozenset({
    "NOM", "NAM", "ADJ", "ADV", "DET", "POS", "PRO", "PRP", "NEG", "NUM",
    "CNJ", "SCNJ", "CCNJ", "IPA", "VRB", "VEX", "VEM", "INJ", "DIG",
})

# Legacy-Mapping fuer deterministische Vorstufen K2/K3 (docs/POS-TAGSET.md §3)
LEGACY_TAG_MAP = {
    "ART": "DET",
    "GRA": "ADJ",
}

# Zulaessige Doppeltags in kanonischer Reihenfolge (docs/POS-TAGSET.md §2 & §6.5)
# 1) Morphologische Verschmelzungen: @reason muss a+b-Notation enthalten.
#    Enthaelt die normativen Beispiele aus §2 sowie die im Korpus belegten
#    Kontraktionstypen (z. B. ze+dolne #631, er+ne, ze+gnaden); alle Doppeltags
#    gehen automatisch in die Eskalation und auf die Pruefseite.
FUSION_COMPOUNDS = frozenset({
    "VRB PRO",
    "VEM PRO",
    "VEX PRO",
    "PRP DET",
    "PRP VRB",
    "PRP NOM",
    "PRP PRO",
    "PRP POS",
    "PRO NEG",
    "PRO PRO",
    "SCNJ PRO",
})

# 2) Unentscheidbare Substantivierung (#387): @reason muss Prosa sein (kein a+b)
UNDECIDABLE_COMPOUNDS = frozenset({
    "ADJ NOM",
})

ALLOWED_COMPOUNDS = FUSION_COMPOUNDS | UNDECIDABLE_COMPOUNDS

# Haeufige umgekehrte Altbestand-Doppeltags (immer unzulaessig als Ergebnis)
REVERSED_COMPOUNDS = {
    "PRO VRB": "VRB PRO",
    "PRO VEM": "VEM PRO",
    "PRO VEX": "VEX PRO",
    "DET PRP": "PRP DET",
    "NOM ADJ": "ADJ NOM",
}

VALID_CONFIDENCE = frozenset({"high", "medium", "low"})
VALID_FLAGS = frozenset({"", "lemma_suspect", "foreign", "corrupt_text", "abstain"})

BATCH_FIELDS = [
    "xml_id",
    "section",
    "form",
    "old_pos",
    "lemma_id",
    "lemma",
    "lexicon_pos",
    "k_class",
    "short_context",
]

RESULT_FIELDS = [
    "xml_id",
    "new_pos",
    "reason_attr",
    "confidence",
    "flag",
    "rationale",
]

AUTO_FIELDS = [
    "xml_id",
    "form",
    "old_pos",
    "new_pos",
    "rule",
    "lemma_id",
]

# Watch-List-Formen fuer bekannte Modellfehler (SKILL.md §3 + Alan ADP/FLG Pruefung)
# Alle Eintraege in norm_word()-Form (ü/ú -> u, â -> a, etc.)
NEG_FORMS = frozenset({
    "niht", "nicht", "nit", "nich", "nieht", "niet", "niut", "nyt", "nut",
    "nihtes", "nichtes", "ne", "en",
})
ANE_FORMS = frozenset({"ane", "âne", "an", "aen"})
SANT_FORMS = frozenset({"sant", "sante", "sanct", "sancte", "sent", "sente"})
WAR_FORMS = frozenset({"war", "wâr", "ware", "wâre"})
PRE_WAR_FORMS = frozenset({"vur", "vür", "für", "fur", "fúr", "vúr", "ze"})
CCNJ_CORE_FORMS = frozenset({"aber", "noch", "und", "unde", "vnde", "oder", "ouch"})
# Intensivierer (SKILL.md §3 #10) und Gruppenbezeichnungen (#11) fuer K6-Audit
INTENSIFIER_FORMS = frozenset({"vil", "vile", "sere", "gar", "gare"})
GROUP_NOM_FORMS = frozenset({"ivdin", "iudin", "iuden", "juden", "haidin", "haiden", "heiden", "heidin"})
# Lemmata, fuer die das Alt-Lexikon oft nur CNJ fuehrt, das 19er-Tagset aber
# explizit ADV (Vergleichspartikel / Konjunktionaladverb) zulaesst
CNJ_TO_ADV_LEMMAS = frozenset({
    "als", "alse", "also", "denne", "danne", "doch", "wie", "wan", "wande", "so", "do", "nu",
})

# MHG-Grundnormalisierung fuer Watch-List-Vergleiche (ohne externe Abhaengigkeit)
_NORM_TRANS = str.maketrans({
    "â": "a", "ê": "e", "î": "i", "ô": "o", "û": "u",
    "ä": "a", "ö": "o", "ü": "u", "ú": "u", "ů": "u",
    "ʒ": "z", "ſ": "s",
})


class HardError(Exception):
    """Harter Validierungs- oder Formatfehler (kein stilles Ueberspringen)."""


def ensure_utf8_stdio():
    """Stellt UTF-8-Ausgabe unter Windows sicher, ohne pytest-Capture zu brechen."""
    if sys.platform != "win32":
        return
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream is None:
            continue
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except (ValueError, OSError, io.UnsupportedOperation):
                pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_word(s: str) -> str:
    return s.strip().lower().translate(_NORM_TRANS)


def normalize_legacy_pos(pos_str: str) -> list[str]:
    """Zerlegt @pos und bildet ART->DET, GRA->ADJ ab (dedupliziert, Reihenfolge erhalten)."""
    if not pos_str or not pos_str.strip():
        return []
    out: list[str] = []
    for tok in pos_str.strip().split():
        mapped = LEGACY_TAG_MAP.get(tok, tok)
        if mapped not in out:
            out.append(mapped)
    return out


def load_lexicon_pos(lexicon_path: Path) -> dict[str, dict]:
    """Laedt {lemma_id: {'orth': str, 'pos19': list[str]}} aus authority-files/lexicon.xml."""
    if not lexicon_path.exists():
        raise HardError(f"Lexikon nicht gefunden: {lexicon_path}")
    tree = etree.parse(str(lexicon_path))
    index: dict[str, dict] = {}
    for entry in tree.findall(".//tei:entry", NS):
        lid = entry.get(XML_ID_ATTR, "").strip()
        if not lid:
            continue
        orth_el = entry.find("./tei:form[@type='lemma']/tei:orth", NS)
        orth = "".join(orth_el.itertext()).strip() if orth_el is not None else ""
        raw_pos = [
            "".join(p.itertext()).strip()
            for p in entry.findall(".//tei:gramGrp/tei:pos", NS)
            if "".join(p.itertext()).strip()
        ]
        pos19: list[str] = []
        for t in raw_pos:
            mapped = LEGACY_TAG_MAP.get(t, t)
            if mapped in VALID_19 and mapped not in pos19:
                pos19.append(mapped)
        index[lid] = {"orth": orth, "pos19": pos19}
    return index


def write_tsv(path: Path, fieldnames: list[str], rows: list[dict]):
    """Schreibt striktes UTF-8-TSV (LF, keine Tabs/Zeilenumbrueche in Feldern)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(fieldnames) + "\n")
        for idx, row in enumerate(rows, 1):
            vals = []
            for col in fieldnames:
                v = str(row.get(col, ""))
                if "\t" in v or "\n" in v or "\r" in v:
                    raise HardError(
                        f"TSV-Schreibfehler in {path.name} Zeile {idx}, Spalte '{col}': "
                        f"Tab oder Zeilenumbruch im Feldwert"
                    )
                vals.append(v)
            f.write("\t".join(vals) + "\n")


def read_tsv(path: Path, expected_fields: list[str]) -> list[dict]:
    """Liest striktes UTF-8-TSV; bricht hart bei Spalten- oder Zeilendrift ab."""
    if not path.exists():
        raise HardError(f"TSV-Datei nicht gefunden: {path}")
    raw_lines = path.read_text(encoding="utf-8").splitlines()
    if not raw_lines:
        raise HardError(f"{path.name}: Datei ist leer (Kopfzeile fehlt)")
    header = raw_lines[0].lstrip("\ufeff").split("\t")
    if header != expected_fields:
        raise HardError(
            f"{path.name}: Kopfzeile stimmt nicht.\n"
            f"  Erwartet: {expected_fields}\n"
            f"  Gefunden: {header}"
        )
    rows: list[dict] = []
    for line_no, line in enumerate(raw_lines[1:], 2):
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) != len(expected_fields):
            raise HardError(
                f"{path.name} Zeile {line_no}: {len(parts)} Spalten statt {len(expected_fields)} "
                f"(Inhalt: {line[:120]!r})"
            )
        rows.append(dict(zip(expected_fields, [p.strip() for p in parts])))
    return rows


def validate_decision_row(row: dict, target: dict) -> tuple[list[str], list[str]]:
    """Prueft eine Ergebniszeile gegen Tagset, Doppeltag-Regeln, Watch-List und Lexikon.

    Returns (errors, warnings).
    """
    errors: list[str] = []
    warnings: list[str] = []

    xml_id = row["xml_id"]
    new_pos = row["new_pos"]
    reason_attr = row["reason_attr"]
    confidence = row["confidence"].lower()
    flag = row["flag"]
    rationale = row["rationale"]

    if confidence not in VALID_CONFIDENCE:
        errors.append(f"{xml_id}: ungueltige confidence {row['confidence']!r} (erlaubt: high, medium, low)")

    if flag not in VALID_FLAGS:
        errors.append(f"{xml_id}: ungueltiges flag {flag!r} (erlaubt: {sorted(VALID_FLAGS)})")

    if not rationale:
        errors.append(f"{xml_id}: leere Begruendung (rationale)")
    elif len(rationale.split()) > 25:
        warnings.append(f"{xml_id}: Begruendung sehr lang ({len(rationale.split())} Woerter, Richtwert <=15)")

    # Sonderfall abstain: new_pos muss leer sein (wird beim Apply nicht in TEI geschrieben)
    if flag == "abstain":
        if new_pos:
            errors.append(f"{xml_id}: bei flag='abstain' muss new_pos leer sein (gefunden: {new_pos!r})")
        if reason_attr:
            errors.append(f"{xml_id}: bei flag='abstain' muss reason_attr leer sein")
        return errors, warnings

    if not new_pos:
        errors.append(f"{xml_id}: leeres new_pos ohne flag='abstain'")
        return errors, warnings

    parts = new_pos.split()
    if len(parts) == 1:
        if new_pos not in VALID_19:
            errors.append(f"{xml_id}: ungueltiges Tag {new_pos!r} (nicht im 19er-Set)")
        if reason_attr:
            errors.append(f"{xml_id}: reason_attr {reason_attr!r} ist nur bei Doppeltags zulaessig")
    elif len(parts) == 2:
        if new_pos in REVERSED_COMPOUNDS:
            errors.append(
                f"{xml_id}: umgekehrtes Doppeltag {new_pos!r}, kanonisch ist {REVERSED_COMPOUNDS[new_pos]!r}"
            )
        elif new_pos not in ALLOWED_COMPOUNDS:
            errors.append(
                f"{xml_id}: unzulaessiges Doppeltag {new_pos!r} (erlaubt: {sorted(ALLOWED_COMPOUNDS)})"
            )
        else:
            if not reason_attr:
                errors.append(f"{xml_id}: Doppeltag {new_pos!r} erfordert nicht-leeres reason_attr")
            elif new_pos in FUSION_COMPOUNDS and "+" not in reason_attr:
                errors.append(
                    f"{xml_id}: Verschmelzung {new_pos!r} erfordert a+b-Notation in reason_attr "
                    f"(gefunden: {reason_attr!r})"
                )
            elif new_pos in UNDECIDABLE_COMPOUNDS and re.fullmatch(r"\S+\+\S+", reason_attr):
                errors.append(
                    f"{xml_id}: ADJ NOM (#387) ist keine Verschmelzung, reason_attr muss Prosa sein "
                    f"(gefunden: {reason_attr!r})"
                )
    else:
        errors.append(f"{xml_id}: mehr als zwei Tags in new_pos ({new_pos!r}) nicht zulaessig")

    if errors:
        return errors, warnings

    # --- Watch-List-Pruefungen (bekannte Modellfehler aus SKILL.md & Alans Pruefung) ---
    form_raw = target.get("form", "")
    form_norm = norm_word(form_raw)
    lemma_norm = norm_word(target.get("lemma", ""))
    short_ctx = target.get("short_context", "")

    # 1) niht/nit/ne/en als PRO (SKILL.md §3 #1)
    if form_norm in NEG_FORMS and new_pos == "PRO":
        warnings.append(f"{xml_id} ({form_raw}): Watch-List #1, Negationsform als PRO statt NEG")

    # 2) ane/âne bei Negationslemma als PRP/ADV (SKILL.md §3 #2)
    if (form_norm in ANE_FORMS and lemma_norm == "ane") and new_pos in ("PRP", "ADV"):
        warnings.append(f"{xml_id} ({form_raw}): Watch-List #2, 'âne' als {new_pos} statt NEG pruefen")

    # 3) sant vor Name als ADJ (SKILL.md §3 #3)
    if form_norm in SANT_FORMS and new_pos == "ADJ":
        warnings.append(f"{xml_id} ({form_raw}): Watch-List #3, 'sant' vor Eigenname als ADJ statt NAM pruefen")

    # 4) vuer war / ze ware als NOM (SKILL.md §3 #6)
    if form_norm in WAR_FORMS and new_pos == "NOM":
        m_pre = re.search(r"(\S+)\s+\[", short_ctx)
        if m_pre and norm_word(m_pre.group(1)) in PRE_WAR_FORMS:
            warnings.append(
                f"{xml_id} ({form_raw}): Watch-List #6, feste Wendung '{m_pre.group(1)} {form_raw}' als NOM statt ADV"
            )

    # 5) aber/noch als unspezifisches CNJ statt CCNJ (SKILL.md §3 #7)
    if form_norm in CCNJ_CORE_FORMS and new_pos == "CNJ":
        warnings.append(f"{xml_id} ({form_raw}): Watch-List #7, '{form_raw}' als CNJ statt CCNJ pruefen")

    # --- Lexikon-Plausibilitaet ---
    lex_pos_str = target.get("lexicon_pos", "").strip()
    if lex_pos_str and flag != "lemma_suspect" and new_pos not in FUSION_COMPOUNDS:
        lex_set = {t.strip() for t in lex_pos_str.split("|") if t.strip()}
        # CCNJ/SCNJ gelten als kompatibel mit CNJ im Lexikon; fuer bekannte
        # Vergleichspartikeln/Konjunktionaladverbien (als, denne, doch, ...) ist auch ADV regelkonform
        allowed_from_lex = set(lex_set)
        if "CNJ" in lex_set:
            allowed_from_lex.update({"CCNJ", "SCNJ"})
            if lemma_norm in CNJ_TO_ADV_LEMMAS or form_norm in CNJ_TO_ADV_LEMMAS:
                allowed_from_lex.add("ADV")
        # Substantiviertes Adjektiv (#387): NOM oder ADJ NOM unter ADJ-Lemma ist regelkonform
        if "ADJ" in lex_set:
            allowed_from_lex.update({"NOM", "ADJ NOM"})
        if new_pos not in allowed_from_lex:
            warnings.append(
                f"{xml_id} ({form_raw}): new_pos={new_pos} nicht in Lexikon-POS ({lex_pos_str}) "
                f"fuer {target.get('lemma_id', '')} ({target.get('lemma', '')})"
            )

    return errors, warnings
