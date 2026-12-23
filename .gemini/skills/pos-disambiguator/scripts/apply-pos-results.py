#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Wendet validierte PoS-Entscheidungen chirurgisch auf die Ausgangs-TEI an.

Kernprinzipien:
  - Default ist Trockenlauf (--apply fuer tatsaechliches Schreiben).
  - Bricht hart ab, wenn validate-pos-results.py nicht CLEAN ist oder sich der
    SHA-256 der Ausgangs-TEI seit extract-pos-tasks.py geaendert hat.
  - Textuelle Ersetzung nur an geaenderten <w>-Starttags im <body> und beim
    <change>-Eintrag vor </revisionDesc>: XML-Formatierung, Kommentare,
    Zeilenenden (CRLF/LF) und unberuehrte Tokens bleiben byte-identisch.
  - Nachpruefung im Speicher mit lxml vor dem Schreiben (Wohlgeformtheit,
    identische <w>-Folge, Text, @lemmaRef, @ana, @corresp und <l>-Anzahl).
  - Kein *.disamb.tei.xml mehr; Provenance-Log + Entscheidungs-TSV optional
    nach --provenance-dir (z. B. ingest/pos-disambig/<batch>/).

Usage:
    python .gemini/skills/pos-disambiguator/scripts/apply-pos-results.py temp/disambiguation/AGS
    python .gemini/skills/pos-disambiguator/scripts/apply-pos-results.py temp/disambiguation/AGS --include-auto --model "Gemini 4 Neon" --provenance-dir ingest/pos-disambig/ags-pilot --apply
"""

import argparse
import importlib.util
import re
import sys
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape
from lxml import etree

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import pos_common as pc  # noqa: E402

# Quote-bewusste Muster (sicher gegen Apostroph in "..." und literales > in Attributwerten)
W_OPEN_RE = re.compile(r'<w\b((?:[^>"\']|"[^"]*"|\'[^\']*\')*?)(\s*/?)>')
XML_ID_RE = re.compile(r'\bxml:id=(?:"([^"]*)"|\'([^\']*)\')')
POS_ATTR_RE = re.compile(r'(\s+)pos=(?:"([^"]*)"|\'([^\']*)\')')
REASON_ATTR_RE = re.compile(r'(\s+)reason=(?:"([^"]*)"|\'([^\']*)\')')
CLOSE_REV_RE = re.compile(r"([ \t]*)</revisionDesc>")
LAST_CHANGE_INDENT_RE = re.compile(r"([ \t]*)<change\b")


def _load_validator():
    spec = importlib.util.spec_from_file_location("validate_pos_results", SCRIPT_DIR / "validate-pos-results.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _xml_attr(val: str) -> str:
    return xml_escape(val, {'"': "&quot;"})


def _attr_val(m: re.Match, double_idx: int, single_idx: int) -> str:
    return m.group(double_idx) if m.group(double_idx) is not None else m.group(single_idx)


def patch_w_open_tag(attrs_str: str, new_pos: str, new_reason: str) -> tuple[str, bool]:
    """Aktualisiert @pos und @reason in einem <w ...>-Attributstring."""
    changed = False
    out = attrs_str

    pos_esc = _xml_attr(new_pos)
    m_pos = POS_ATTR_RE.search(out)
    if m_pos:
        if _attr_val(m_pos, 2, 3) != pos_esc:
            out = out[: m_pos.start()] + f'{m_pos.group(1)}pos="{pos_esc}"' + out[m_pos.end() :]
            changed = True
    else:
        out = out + f' pos="{pos_esc}"'
        changed = True

    m_reason = REASON_ATTR_RE.search(out)
    if new_reason:
        reason_esc = _xml_attr(new_reason)
        if m_reason:
            if _attr_val(m_reason, 2, 3) != reason_esc:
                out = out[: m_reason.start()] + f'{m_reason.group(1)}reason="{reason_esc}"' + out[m_reason.end() :]
                changed = True
        else:
            out = out + f' reason="{reason_esc}"'
            changed = True
    else:
        if m_reason:
            out = out[: m_reason.start()] + out[m_reason.end() :]
            changed = True

    return out, changed


def insert_revision_change(xml_text: str, change_text: str, when: str, who: str) -> str:
    """Fuegt einen <change>-Eintrag mit passender Einrueckung und Zeilenenden vor </revisionDesc> ein."""
    eol = "\r\n" if "\r\n" in xml_text else "\n"
    m_close = CLOSE_REV_RE.search(xml_text)
    if not m_close:
        raise pc.HardError("Kein </revisionDesc> in der TEI-Datei gefunden")

    rev_start = xml_text.rfind("<revisionDesc", 0, m_close.start())
    indent = m_close.group(1) + "  "
    if rev_start >= 0:
        indents = LAST_CHANGE_INDENT_RE.findall(xml_text[rev_start : m_close.start()])
        if indents:
            indent = indents[-1]

    entry = f'{indent}<change when="{_xml_attr(when)}" who="{_xml_attr(who)}">{xml_escape(change_text)}</change>{eol}'
    return xml_text[: m_close.start()] + entry + xml_text[m_close.start() :]


def patch_tei_text(
    orig_text: str,
    updates: dict[str, tuple[str, str]],
    change_text: str,
    when: str,
    who: str = "#editor",
) -> tuple[str, int, list[str]]:
    """Patcht nur <w>-Starttags innerhalb von <body> und fuegt bei Aenderungen einen <change> ein."""
    body_idx = orig_text.find("<body")
    if body_idx < 0:
        raise pc.HardError("Kein <body> in der TEI-Datei gefunden")

    header_part = orig_text[:body_idx]
    body_part = orig_text[body_idx:]

    applied_ids: list[str] = []
    seen_update_ids: set[str] = set()

    def repl(match: re.Match) -> str:
        attrs = match.group(1)
        closing = match.group(2)
        m_id = XML_ID_RE.search(attrs)
        if not m_id:
            return match.group(0)
        xid = _attr_val(m_id, 1, 2)
        if xid not in updates:
            return match.group(0)
        seen_update_ids.add(xid)
        new_pos, new_reason = updates[xid]
        new_attrs, did_change = patch_w_open_tag(attrs, new_pos, new_reason)
        if did_change:
            applied_ids.append(xid)
        return f"<w{new_attrs}{closing}>"

    patched_body = W_OPEN_RE.sub(repl, body_part)

    missing_in_tei = set(updates.keys()) - seen_update_ids
    if missing_in_tei:
        sample = sorted(missing_in_tei)[:5]
        raise pc.HardError(
            f"{len(missing_in_tei)} Ziel-ID(s) im TEI-<body> nicht gefunden (Beispiele: {sample})"
        )

    if not applied_ids:
        return orig_text, 0, []

    patched = header_part + patched_body
    patched = insert_revision_change(patched, change_text, when, who)
    return patched, len(applied_ids), applied_ids


def verify_patched_tei(orig_bytes: bytes, patched_bytes: bytes, expected_changed_ids: set[str]):
    """Verifiziert im Speicher: Wohlgeformtheit, Token-Identitaet, nur @pos/@reason geaendert."""
    orig_root = etree.fromstring(orig_bytes)
    new_root = etree.fromstring(patched_bytes)

    orig_body = orig_root.find(".//tei:body", pc.NS)
    new_body = new_root.find(".//tei:body", pc.NS)
    if orig_body is None or new_body is None:
        raise pc.HardError("Verifikation fehlgeschlagen: <body> fehlt")

    orig_ws = orig_body.findall(".//tei:w", pc.NS)
    new_ws = new_body.findall(".//tei:w", pc.NS)
    if len(orig_ws) != len(new_ws):
        raise pc.HardError(f"Verifikation fehlgeschlagen: <w>-Anzahl geaendert ({len(orig_ws)} -> {len(new_ws)})")

    orig_ls = orig_body.findall(".//tei:l", pc.NS)
    new_ls = new_body.findall(".//tei:l", pc.NS)
    if len(orig_ls) != len(new_ls):
        raise pc.HardError(f"Verifikation fehlgeschlagen: <l>-Anzahl geaendert ({len(orig_ls)} -> {len(new_ls)})")

    for ow, nw in zip(orig_ws, new_ws):
        oid = ow.get(pc.XML_ID_ATTR)
        nid = nw.get(pc.XML_ID_ATTR)
        if oid != nid:
            raise pc.HardError(f"Verifikation fehlgeschlagen: xml:id-Reihenfolge geaendert ({oid} vs {nid})")
        if "".join(ow.itertext()) != "".join(nw.itertext()):
            raise pc.HardError(f"Verifikation fehlgeschlagen: Worttext geaendert bei {oid}")
        o_other = {k: v for k, v in ow.attrib.items() if k not in ("pos", "reason")}
        n_other = {k: v for k, v in nw.attrib.items() if k not in ("pos", "reason")}
        if o_other != n_other:
            raise pc.HardError(f"Verifikation fehlgeschlagen: Fremdattribut geaendert bei {oid}")
        if oid not in expected_changed_ids:
            if ow.get("pos") != nw.get("pos") or ow.get("reason") != nw.get("reason"):
                raise pc.HardError(f"Verifikation fehlgeschlagen: unerwartete Aenderung an {oid}")
        else:
            pos_val = (nw.get("pos") or "").strip()
            if pos_val not in pc.VALID_19 and pos_val not in pc.ALLOWED_COMPOUNDS:
                raise pc.HardError(f"Verifikation fehlgeschlagen: ungueltiges @pos={pos_val!r} an {oid}")
            if pos_val in pc.ALLOWED_COMPOUNDS and not (nw.get("reason") or "").strip():
                raise pc.HardError(f"Verifikation fehlgeschlagen: Doppeltag ohne @reason an {oid}")
            if pos_val not in pc.ALLOWED_COMPOUNDS and nw.get("reason") is not None:
                raise pc.HardError(f"Verifikation fehlgeschlagen: Einzeltag traegt noch @reason an {oid}")


def write_provenance(
    prov_dir: Path,
    manifest: dict,
    report: dict,
    model_name: str,
    applied_count: int,
    llm_applied: int,
    auto_applied: int,
    abstained: int,
    new_reason_count: int,
    decisions_export: list[dict],
):
    prov_dir.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    sigle = manifest["sigle"]
    s = report["summary"]

    pc.write_tsv(
        prov_dir / f"{sigle}-decisions.tsv",
        ["xml_id", "source", "old_pos", "new_pos", "reason_attr", "confidence", "flag", "rationale"],
        decisions_export,
    )

    md = (
        f"# PoS-Provenance: {sigle}\n\n"
        f"- **Datum:** {today}\n"
        f"- **Modell:** {model_name}\n"
        f"- **TEI-Datei:** `tei/{sigle}.tei.xml`\n"
        f"- **Ausgangs-SHA-256:** `{manifest['tei_sha256']}`\n"
        f"- **Gesamtwörter (`<body>`):** {manifest['total_words']:,}\n"
        f"- **Geänderte Tokens:** {applied_count:,} (LLM: {llm_applied:,}, deterministisch: {auto_applied:,}; abstain: {abstained:,})\n"
        f"- **Tokens mit `@reason`:** {new_reason_count:,}\n"
        f"- **Sicherheit (LLM):** high={s['confidence'].get('high', 0)}, "
        f"medium={s['confidence'].get('medium', 0)}, low={s['confidence'].get('low', 0)}\n"
        f"- **Warnungen im Validator:** {s['total_warnings']}\n"
    )
    (prov_dir / f"{sigle}-provenance.md").write_text(md, encoding="utf-8")


def main(argv=None) -> int:
    pc.ensure_utf8_stdio()
    ap = argparse.ArgumentParser(description="Chirurgischer Apply validierter PoS-Entscheidungen in tei/<SIGLE>.tei.xml")
    ap.add_argument("work_dir", help="Arbeitsverzeichnis mit manifest.json")
    ap.add_argument("--include-auto", action="store_true", help="Auch auto-deterministic.tsv (K2/K3/Auto-Inherit) anwenden")
    ap.add_argument("--model", default="Gemini (AGY / Gemini CLI)", help="Modellname fuer revisionDesc und Provenance")
    ap.add_argument("--who", default="#editor", help="@who-Attribut im <change>-Eintrag (Default: #editor)")
    ap.add_argument("--provenance-dir", default=None, help="Ordner fuer Provenance-Log und decisions.tsv (z. B. ingest/pos-disambig/<batch>)")
    ap.add_argument("--allow-changed-tei", action="store_true", help="SHA-256-Pruefung gegen manifest.json ueberspringen")
    ap.add_argument("--apply", action="store_true", help="Tatsaechlich schreiben (ohne Flag: Trockenlauf)")
    args = ap.parse_args(argv)

    work_dir = Path(args.work_dir).resolve()
    val_mod = _load_validator()
    manifest = val_mod.load_manifest(work_dir)
    report, targets, decisions = val_mod.validate_work_dir(work_dir, strict_watch=False)

    if not report["is_clean"]:
        raise pc.HardError(
            f"Validierung fehlgeschlagen ({report['summary']['total_errors']} Fehler). Apply abgebrochen."
        )

    tei_path = Path(manifest["tei_path"])
    if not tei_path.exists():
        raise pc.HardError(f"TEI-Datei nicht gefunden: {tei_path}")

    current_sha = pc.sha256_file(tei_path)
    if not args.allow_changed_tei and current_sha != manifest["tei_sha256"]:
        raise pc.HardError(
            f"TEI-Datei wurde seit der Extraktion veraendert (SHA-256 stimmt nicht).\n"
            f"  Manifest: {manifest['tei_sha256']}\n"
            f"  Aktuell:  {current_sha}"
        )

    updates: dict[str, tuple[str, str]] = {}
    update_origin: dict[str, str] = {}
    decisions_export: list[dict] = []
    abstained = 0
    llm_candidates = 0
    auto_candidates = 0
    new_reason_count = 0

    if args.include_auto:
        auto_path = work_dir / "auto-deterministic.tsv"
        if auto_path.exists():
            for row in pc.read_tsv(auto_path, pc.AUTO_FIELDS):
                xid = row["xml_id"]
                if row["new_pos"] not in pc.VALID_19:
                    raise pc.HardError(f"Ungueltiges Auto-Tag {row['new_pos']!r} an {xid}")
                updates[xid] = (row["new_pos"], "")
                update_origin[xid] = "auto"
                auto_candidates += 1
                decisions_export.append({
                    "xml_id": xid,
                    "source": row["rule"],
                    "old_pos": row["old_pos"],
                    "new_pos": row["new_pos"],
                    "reason_attr": "",
                    "confidence": "high",
                    "flag": "",
                    "rationale": row["rule"],
                })

    for xid, target in targets.items():
        dec = decisions[xid]
        if dec["flag"] == "abstain":
            abstained += 1
            decisions_export.append({
                "xml_id": xid,
                "source": dec["_source_file"],
                "old_pos": target["old_pos"],
                "new_pos": "",
                "reason_attr": "",
                "confidence": dec["confidence"],
                "flag": "abstain",
                "rationale": dec["rationale"],
            })
            continue
        updates[xid] = (dec["new_pos"], dec["reason_attr"])
        update_origin[xid] = "llm"
        llm_candidates += 1
        if dec["reason_attr"]:
            new_reason_count += 1
        decisions_export.append({
            "xml_id": xid,
            "source": dec["_source_file"],
            "old_pos": target["old_pos"],
            "new_pos": dec["new_pos"],
            "reason_attr": dec["reason_attr"],
            "confidence": dec["confidence"],
            "flag": dec["flag"],
            "rationale": dec["rationale"],
        })

    orig_bytes = tei_path.read_bytes()
    orig_text = orig_bytes.decode("utf-8")
    today = date.today().isoformat()
    # Vorlauf fuer echte Aenderungszahl je Quelle (no-op-bereinigt)
    placeholder_change = "__CHANGE_TEXT__"
    patched_text, applied_n, applied_ids = patch_tei_text(
        orig_text, updates, placeholder_change, when=today, who=args.who
    )
    applied_set = set(applied_ids)
    llm_applied = sum(1 for xid in applied_ids if update_origin.get(xid) == "llm")
    auto_applied = sum(1 for xid in applied_ids if update_origin.get(xid) == "auto")
    noop_count = (llm_candidates + auto_candidates) - applied_n

    if applied_n > 0:
        change_text = (
            f"#27 PoS-Disambiguierung ({args.model}): "
            f"{applied_n} Tokens geaendert (LLM {llm_applied}"
            + (f", deterministisch {auto_applied}" if auto_applied else "")
            + (f"; {abstained} abstain" if abstained else "")
            + ")."
        )
        patched_text = patched_text.replace(xml_escape(placeholder_change), xml_escape(change_text), 1)
    patched_bytes = patched_text.encode("utf-8")

    # Immer im Speicher verifizieren (auch im Trockenlauf!)
    verify_patched_tei(orig_bytes, patched_bytes, applied_set)

    print(
        f"Apply-Pruefung {manifest['sigle']}: {applied_n}/{manifest['total_words']} Woerter geaendert "
        f"(LLM {llm_applied} + auto {auto_applied}; unveraendert {noop_count}, abstain {abstained}, @reason {new_reason_count})"
    )

    if new_reason_count > 0:
        print(
            "  HINWEIS: Neue @reason-Attribute auf <w> liegen ausserhalb von tei_all.rng (GAP 13). "
            "Pruefe validate-corpus.py --corpus-only und ggf. KNOWN_TEI_ALL_BASELINE / docs/TEI-MODEL.md §10."
        )

    if not args.apply:
        print("(Trockenlauf: TEI nicht geschrieben. Mit --apply anwenden.)")
        return 0

    if applied_n == 0:
        print("Keine effektiven Aenderungen: TEI-Datei unveraendert gelassen.")
        return 0

    tmp_path = tei_path.with_suffix(tei_path.suffix + ".tmp")
    tmp_path.write_bytes(patched_bytes)
    tmp_path.replace(tei_path)
    print(f"TEI geschrieben und verifiziert: {tei_path}")

    if args.provenance_dir:
        prov_dir = Path(args.provenance_dir).resolve()
        write_provenance(
            prov_dir,
            manifest,
            report,
            args.model,
            applied_n,
            llm_applied,
            auto_applied,
            abstained,
            new_reason_count,
            decisions_export,
        )
        print(f"Provenance geschrieben: {prov_dir}")

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except pc.HardError as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
