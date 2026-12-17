#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extrahiert Volltext-Kontext (oder grosse Sektionen) und gefilterte TSV-Zielbatches
fuer den MHDBDB PoS-Disambiguator (AGY / Gemini CLI).

Statt isolierter 500-Wort-Markdown-Chunks ueber alle Woerter:
  1. Kontext-Datei(en) mit dem gesamten Text (bei Texten > --section-size in
     Sektionen an <div>/<lg>/<p>-Grenzen mit Overlap) inkl. Werk-Metadaten.
  2. Deterministische Vorstufe (auto-deterministic.tsv): K2 (standalone ART->DET),
     K3-Kollaps (z. B. ADJ GRA->ADJ) und eindeutige Lexikon-Vererbung bei fehlendem @pos.
  3. Gefilterte TSV-Zielbatches (batch-NNN.tsv, default 200 Ziele/Batch) nur fuer
     Tokens, die wirklich Kontextanalyse brauchen (K1 Rest-Tags, K4 Compounds,
     K5 einfaches CNJ, fehlendes @pos mit mehrdeutigem Lemma; optional K6 / unlemmatisiert).
  4. manifest.json mit SHA-256 der Ausgangs-TEI und vollständiger Aufschluesselung.

Usage:
    python .gemini/skills/pos-disambiguator/scripts/extract-pos-tasks.py tei/AGS.tei.xml
    python .gemini/skills/pos-disambiguator/scripts/extract-pos-tasks.py tei/FLG.tei.xml --batch-size 200 --include-k6
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from lxml import etree

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import pos_common as pc  # noqa: E402

NO_SPACE_BEFORE = {".", ",", ";", ":", "!", "?", ")", "]", "}", "»", "“", "”"}
NO_SPACE_AFTER = {"(", "[", "{", "«", "„", "<"}


def extract_header_meta(root: etree._Element) -> dict:
    title_el = root.find(".//tei:titleStmt/tei:title", pc.NS)
    author_el = root.find(".//tei:titleStmt/tei:author", pc.NS)
    sigle_el = root.find(".//tei:msIdentifier/tei:idno[@type='sigle']", pc.NS)
    genres = [
        " ".join("".join(g.itertext()).split())
        for g in root.findall(
            ".//tei:encodingDesc/tei:classDecl/tei:taxonomy[@xml:id='genres']//tei:gloss[@xml:lang='de']",
            pc.NS,
        )
        if "".join(g.itertext()).strip()
    ]
    return {
        "sigle": ("".join(sigle_el.itertext()).strip() if sigle_el is not None else root.get(pc.XML_ID_ATTR, "")),
        "title": ("".join(title_el.itertext()).strip() if title_el is not None else ""),
        "author": ("".join(author_el.itertext()).strip() if author_el is not None else ""),
        "genres": genres,
    }


def extract_body_stream(root: etree._Element) -> tuple[list[dict], list[dict]]:
    """Extrahiert alle <w> in <body> sowie den vollstaendigen Textfluss (inkl. <pc>, <l>, <lb>, <div>)."""
    body = root.find(".//tei:body", pc.NS)
    if body is None:
        raise pc.HardError("Kein <body>-Element in der TEI-Datei gefunden")

    words: list[dict] = []
    stream: list[dict] = []
    block_tags = {
        f"{{{pc.TEI_NS}}}div",
        f"{{{pc.TEI_NS}}}lg",
        f"{{{pc.TEI_NS}}}l",
        f"{{{pc.TEI_NS}}}p",
        f"{{{pc.TEI_NS}}}ab",
        f"{{{pc.TEI_NS}}}head",
        f"{{{pc.TEI_NS}}}lb",
    }
    section_break_tags = {
        f"{{{pc.TEI_NS}}}div",
        f"{{{pc.TEI_NS}}}lg",
        f"{{{pc.TEI_NS}}}p",
    }

    w_tag = f"{{{pc.TEI_NS}}}w"
    pc_tag = f"{{{pc.TEI_NS}}}pc"
    seen_xml_ids: set[str] = set()

    for elem in body.iter():
        if not isinstance(elem.tag, str):
            continue
        if elem.tag in block_tags:
            local = elem.tag.split("}")[-1]
            n_attr = elem.get("n", "")
            t_attr = elem.get("type", "")
            stream.append({
                "kind": "marker",
                "tag": local,
                "n": n_attr,
                "type": t_attr,
                "is_section_break": elem.tag in section_break_tags,
                "word_index": len(words),
            })
        elif elem.tag == w_tag:
            xml_id = elem.get(pc.XML_ID_ATTR, "").strip()
            if not xml_id:
                raise pc.HardError(f"<w> ohne xml:id in Zeile {elem.sourceline}")
            if xml_id in seen_xml_ids:
                raise pc.HardError(f"Doppelte xml:id im <body>: {xml_id} (Zeile {elem.sourceline})")
            seen_xml_ids.add(xml_id)
            form = " ".join("".join(elem.itertext()).split())
            pos_raw = elem.get("pos")
            pos_str = pos_raw.strip() if pos_raw is not None else ""
            lemma_ref = (elem.get("lemmaRef") or "").strip()
            lemma_ids = [tok.split("#")[-1] for tok in lemma_ref.split() if tok.strip()]
            lemma_id = lemma_ids[0] if lemma_ids else ""
            reason_attr = (elem.get("reason") or "").strip()
            w_idx = len(words)
            words.append({
                "idx": w_idx,
                "xml_id": xml_id,
                "form": form,
                "pos": pos_str,
                "lemma_ref": lemma_ref,
                "lemma_id": lemma_id,
                "lemma_ids": lemma_ids,
                "reason": reason_attr,
            })
            stream.append({"kind": "w", "text": form, "word_index": w_idx, "xml_id": xml_id})
        elif elem.tag == pc_tag:
            p_text = "".join(elem.itertext()).strip()
            if p_text:
                join_attr = (elem.get("join") or "").strip()
                # Oeffnende Zeichen (join=right) gehoeren zum folgenden Wort, sonst zum vorigen
                pc_idx = len(words) if join_attr == "right" else max(0, len(words) - 1)
                stream.append({"kind": "pc", "text": p_text, "word_index": pc_idx})

    return words, stream


def compute_sections(total_words: int, stream: list[dict], section_size: int) -> list[tuple[int, int]]:
    """Berechnet (start_word_idx, end_word_idx_excl) fuer Kontext-Sektionen an Strukturgrenzen."""
    if total_words == 0:
        return []
    if total_words <= section_size:
        return [(0, total_words)]

    break_positions = sorted({
        item["word_index"]
        for item in stream
        if item["kind"] == "marker" and item["is_section_break"] and 0 < item["word_index"] < total_words
    })

    sections: list[tuple[int, int]] = []
    start = 0
    while start < total_words:
        # Kleinen Rest (<= 1.15 * section_size) direkt in die letzte Sektion aufnehmen
        if total_words - start <= int(section_size * 1.15):
            sections.append((start, total_words))
            break
        target_end = min(start + section_size, total_words)
        # Naechste Strukturgrenze im Fenster [0.75 * section_size, 1.15 * section_size] suchen
        lo = start + int(section_size * 0.75)
        hi = min(start + int(section_size * 1.15), total_words)
        candidates = [b for b in break_positions if lo <= b <= hi]
        if candidates:
            end = min(candidates, key=lambda b: abs(b - target_end))
        else:
            end = target_end
        sections.append((start, end))
        start = end
    return sections


def render_section_context(
    meta: dict,
    sec_num: int,
    total_sections: int,
    start_idx: int,
    end_idx: int,
    overlap: int,
    total_words: int,
    stream: list[dict],
) -> str:
    ctx_start = max(0, start_idx - overlap)
    ctx_end = min(total_words, end_idx + overlap)

    lines = [
        f"# Kontext-Sektion {sec_num}/{total_sections}: {meta['sigle']} ({meta['title']})",
        f"Autor: {meta['author'] or 'unbekannt'} | Gattungen: {', '.join(meta['genres']) or 'k.A.'}",
        f"Wortbereich (Kern): {start_idx + 1}..{end_idx} von {total_words} "
        f"(mit Overlap: {ctx_start + 1}..{ctx_end})",
        "",
    ]

    buf: list[str] = []

    def flush():
        if buf:
            lines.append("".join(buf).strip())
            buf.clear()

    prev_no_space_after = True
    for item in stream:
        w_idx = item["word_index"]
        if w_idx < ctx_start or w_idx >= ctx_end:
            continue
        if item["kind"] == "marker":
            tag = item["tag"]
            n_val = item["n"]
            t_val = item["type"]
            if tag == "div":
                flush()
                label = f"[div {t_val} {n_val}]".strip()
                lines.append(f"\n{label}")
                prev_no_space_after = True
            elif tag in ("lg", "p", "ab", "head"):
                flush()
                if n_val:
                    lines.append(f"[{tag} {n_val}]")
                prev_no_space_after = True
            elif tag in ("l", "lb"):
                flush()
                if n_val:
                    buf.append(f"[{n_val}] ")
                prev_no_space_after = True
        elif item["kind"] == "w":
            tok = item["text"]
            if not prev_no_space_after:
                buf.append(" ")
            buf.append(tok)
            prev_no_space_after = False
        elif item["kind"] == "pc":
            tok = item["text"]
            if tok in NO_SPACE_BEFORE:
                buf.append(tok)
                prev_no_space_after = False
            elif tok in NO_SPACE_AFTER:
                if not prev_no_space_after:
                    buf.append(" ")
                buf.append(tok)
                prev_no_space_after = True
            else:
                if not prev_no_space_after:
                    buf.append(" ")
                buf.append(tok)
                prev_no_space_after = False

    flush()
    return "\n".join(lines) + "\n"


def short_context(words: list[dict], idx: int, window: int = 8) -> str:
    lo = max(0, idx - window)
    hi = min(len(words), idx + window + 1)
    parts = []
    for i in range(lo, hi):
        t = words[i]["form"]
        if i == idx:
            parts.append(f"[{t}]")
        else:
            parts.append(t)
    return " ".join(parts)


def is_k6_suspect(words: list[dict], idx: int, lex_entry: dict | None) -> bool:
    """Prueft eindeutige Verdachtsmuster auf bestehenden Einzel-Tags (K6)."""
    w = words[idx]
    pos = w["pos"]
    form_n = pc.norm_word(w["form"])
    lemma_n = pc.norm_word(lex_entry["orth"]) if lex_entry else ""

    if form_n in pc.NEG_FORMS and pos == "PRO":
        return True
    # ane/âne als PRP/ADV: bei Lemma 'ane' oder fehlendem Lemma (Alans ADP/FLG-Befund)
    if form_n in ("ane", "aen") and (lemma_n in ("ane", "")) and pos in ("PRP", "ADV"):
        return True
    if form_n in pc.SANT_FORMS and pos == "ADJ":
        if idx + 1 < len(words) and (
            words[idx + 1]["pos"] == "NAM" or (words[idx + 1]["form"][:1].isupper())
        ):
            return True
    if form_n in pc.WAR_FORMS and pos == "NOM":
        if idx > 0 and pc.norm_word(words[idx - 1]["form"]) in pc.PRE_WAR_FORMS:
            return True
    # Intensivierer vil/sere/gar als ADJ (SKILL.md §3 #10, Alans FLG-Befund)
    if form_n in pc.INTENSIFIER_FORMS and pos == "ADJ":
        return True
    # Gruppenbezeichnungen ivdin/haidin als NAM (SKILL.md §3 #11, Alans ADP-Befund)
    if form_n in pc.GROUP_NOM_FORMS and pos == "NAM":
        return True
    return False


def classify_word(
    words: list[dict],
    idx: int,
    lexicon: dict[str, dict],
    include_unlemmatized: bool,
    include_k6: bool,
) -> tuple[str, dict | None]:
    """Klassifiziert ein <w> in genau eine Kategorie.

    Returns (category, optional_auto_row_or_none).
    """
    w = words[idx]
    pos = w["pos"]
    lemma_ids = w.get("lemma_ids") or ([w["lemma_id"]] if w["lemma_id"] else [])
    lid = lemma_ids[0] if lemma_ids else ""
    lex_entry = lexicon.get(lid) if lid else None
    # Bei Mehrfach-@lemmaRef alle beteiligten Lemmata vereinigen (kein Auto-Inherit nur vom ersten)
    lex_pos: list[str] = []
    for one_lid in lemma_ids:
        entry = lexicon.get(one_lid)
        if entry:
            for t in entry["pos19"]:
                if t not in lex_pos:
                    lex_pos.append(t)

    # 0) Bereits mit @reason versehene Doppeltags niemals still in K4/Auto ueberschreiben
    if w["reason"] and " " in pos:
        if pos in pc.ALLOWED_COMPOUNDS:
            return "skip_reason_compound", None
        return "skip_reason_nonstandard", None

    # 1) Fehlendes @pos
    if not pos:
        if not lemma_ids:
            if include_unlemmatized:
                return "missing_unlemmatized", None
            return "skip_unlemmatized_missing", None
        # Mehrwort-Lemmaeinheit (aufeinanderfolgende <w> mit gleichem @lemmaRef,
        # docs/POS-TAGSET.md §7): @pos richtet sich nach der Wortart des Einzel-Tokens,
        # niemals mechanisch nach der Einheit -> kein auto_inherit!
        ref_curr = w.get("lemma_ref", "")
        is_multiword_unit = bool(ref_curr) and (
            (idx > 0 and words[idx - 1].get("lemma_ref", "") == ref_curr)
            or (idx + 1 < len(words) and words[idx + 1].get("lemma_ref", "") == ref_curr)
        )
        if not is_multiword_unit and len(lemma_ids) == 1 and len(lex_pos) == 1:
            return "auto_inherit", {
                "xml_id": w["xml_id"],
                "form": w["form"],
                "old_pos": "",
                "new_pos": lex_pos[0],
                "rule": "auto_inherit_single_lex_pos",
                "lemma_id": lid,
            }
        return "missing_multi_lex", None

    parts = pos.split()

    # 2) Nicht-kanonische Rest-Tags (K1)
    leftovers = [t for t in parts if t not in pc.VALID_19 and t not in pc.LEGACY_TAG_MAP]
    if leftovers:
        return "K1_leftover", None

    # 3) Einzel-Tag
    if len(parts) == 1:
        tag = parts[0]
        if tag == "ART":
            return "auto_k2", {
                "xml_id": w["xml_id"],
                "form": w["form"],
                "old_pos": pos,
                "new_pos": "DET",
                "rule": "K2_ART_to_DET",
                "lemma_id": lid,
            }
        if tag == "GRA":
            return "auto_k3_collapse", {
                "xml_id": w["xml_id"],
                "form": w["form"],
                "old_pos": pos,
                "new_pos": "ADJ",
                "rule": "K3_GRA_to_ADJ",
                "lemma_id": lid,
            }
        if tag == "CNJ":
            return "K5_cnj", None
        if include_k6 and is_k6_suspect(words, idx, lex_entry):
            return "K6_suspect", None
        return "skip_single", None

    # 4) Ungeloestes Compound: pruefen ob K2/K3 es auf 1 Tag reduziert
    norm_parts = pc.normalize_legacy_pos(pos)
    if len(norm_parts) == 1:
        return "auto_k3_collapse", {
            "xml_id": w["xml_id"],
            "form": w["form"],
            "old_pos": pos,
            "new_pos": norm_parts[0],
            "rule": "K2_K3_compound_collapse",
            "lemma_id": lid,
        }

    return "K4_compound", None


def main(argv=None) -> int:
    pc.ensure_utf8_stdio()
    ap = argparse.ArgumentParser(
        description="Extrahiert Volltext-Kontext und TSV-Zielbatches fuer PoS-Disambiguierung"
    )
    ap.add_argument("tei_file", help="Pfad zur TEI-Datei (z. B. tei/AGS.tei.xml)")
    ap.add_argument("--lexicon", default=None, help="Pfad zu lexicon.xml (Default: authority-files/lexicon.xml)")
    ap.add_argument("--out-dir", default=None, help="Ausgabeordner (Default: temp/disambiguation/<SIGLE>)")
    ap.add_argument("--batch-size", type=int, default=200, help="Ziel-Tokens pro TSV-Batch (Default: 200)")
    ap.add_argument("--section-size", type=int, default=50000, help="Woerter pro Kontext-Sektion (Default: 50000)")
    ap.add_argument("--overlap", type=int, default=200, help="Overlap-Woerter an Sektionsgrenzen (Default: 200)")
    ap.add_argument("--include-unlemmatized", action="store_true", help="Auch <w> ohne @lemmaRef und ohne @pos aufnehmen")
    ap.add_argument("--include-k6", action="store_true", help="Auch K6-Verdachtsfaelle auf Einzel-Tags aufnehmen")
    args = ap.parse_args(argv)

    if args.batch_size < 1 or args.section_size < 100 or args.overlap < 0:
        raise pc.HardError("Ungueltige Groessenparameter (--batch-size >= 1, --section-size >= 100, --overlap >= 0)")

    tei_path = Path(args.tei_file).resolve()
    if not tei_path.exists():
        raise pc.HardError(f"TEI-Datei nicht gefunden: {tei_path}")

    lex_path = Path(args.lexicon).resolve() if args.lexicon else (pc.REPO_ROOT / "authority-files" / "lexicon.xml")
    lexicon = pc.load_lexicon_pos(lex_path)

    tree = etree.parse(str(tei_path))
    root = tree.getroot()
    meta = extract_header_meta(root)
    sigle = meta["sigle"] or tei_path.name.replace(".tei.xml", "").replace(".xml", "")
    meta["sigle"] = sigle

    out_dir = Path(args.out_dir).resolve() if args.out_dir else (pc.REPO_ROOT / "temp" / "disambiguation" / sigle)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Alte Batch-, Sektions-, Eskalations- und Reportdateien entfernen, damit keine Altlasten mischen
    for old_pattern in (
        "section-*-context.txt",
        "batch-*.tsv",
        "auto-deterministic.tsv",
        "escalation-task.tsv",
        "escalation-result.tsv",
        "validation-report.json",
        "pruefseite-*.html",
        "FAILURE-REPORT.md",
    ):
        for p in out_dir.glob(old_pattern):
            p.unlink()

    words, stream = extract_body_stream(root)
    total_words = len(words)
    sections = compute_sections(total_words, stream, args.section_size)

    # Wortindex -> Sektionsnummer (1-basiert)
    word_to_section: dict[int, int] = {}
    section_entries = []
    for sec_num, (s_start, s_end) in enumerate(sections, 1):
        sec_file = f"section-{sec_num:03d}-context.txt"
        ctx_text = render_section_context(
            meta, sec_num, len(sections), s_start, s_end, args.overlap, total_words, stream
        )
        (out_dir / sec_file).write_text(ctx_text, encoding="utf-8")
        section_entries.append({
            "section": sec_num,
            "file": sec_file,
            "start_word": s_start + 1,
            "end_word": s_end,
            "word_count": s_end - s_start,
        })
        for idx in range(s_start, s_end):
            word_to_section[idx] = sec_num

    counts = Counter()
    auto_rows: list[dict] = []
    targets_by_section: dict[int, list[dict]] = {i: [] for i in range(1, len(sections) + 1)}

    for idx, w in enumerate(words):
        cat, auto_row = classify_word(words, idx, lexicon, args.include_unlemmatized, args.include_k6)
        counts[cat] += 1
        if auto_row is not None:
            auto_rows.append(auto_row)
        elif not cat.startswith("skip_"):
            sec_num = word_to_section[idx]
            lemma_ids = w["lemma_ids"]
            orths = [lexicon[l]["orth"] for l in lemma_ids if l in lexicon and lexicon[l]["orth"]]
            lex_union: list[str] = []
            for l in lemma_ids:
                if l in lexicon:
                    for t in lexicon[l]["pos19"]:
                        if t not in lex_union:
                            lex_union.append(t)
            targets_by_section[sec_num].append({
                "xml_id": w["xml_id"],
                "section": f"{sec_num:03d}",
                "form": w["form"],
                "old_pos": w["pos"],
                "lemma_id": " ".join(lemma_ids),
                "lemma": " | ".join(orths),
                "lexicon_pos": " | ".join(lex_union),
                "k_class": cat,
                "short_context": short_context(words, idx),
            })

    # Deterministische Vorstufe schreiben
    pc.write_tsv(out_dir / "auto-deterministic.tsv", pc.AUTO_FIELDS, auto_rows)

    # Batches je Sektion erzeugen (jeder Batch gehoert zu genau einer Kontext-Sektion)
    batches_meta = []
    batch_num = 0
    for sec_num in sorted(targets_by_section):
        sec_targets = targets_by_section[sec_num]
        sec_file = f"section-{sec_num:03d}-context.txt"
        for i in range(0, len(sec_targets), args.batch_size):
            batch_num += 1
            chunk = sec_targets[i : i + args.batch_size]
            batch_file = f"batch-{batch_num:03d}.tsv"
            pc.write_tsv(out_dir / batch_file, pc.BATCH_FIELDS, chunk)
            batches_meta.append({
                "batch": batch_num,
                "file": batch_file,
                "result_file": f"batch-{batch_num:03d}-result.tsv",
                "section": sec_num,
                "section_file": sec_file,
                "row_count": len(chunk),
            })

    total_llm = sum(b["row_count"] for b in batches_meta)
    total_auto = len(auto_rows)
    total_skip = sum(v for k, v in counts.items() if k.startswith("skip_"))
    if total_llm + total_auto + total_skip != total_words:
        raise pc.HardError(
            f"Summenpruefung fehlgeschlagen: {total_llm} + {total_auto} + {total_skip} != {total_words}"
        )

    manifest = {
        "schema_version": 2,
        "sigle": sigle,
        "meta": meta,
        "tei_path": str(tei_path),
        "tei_sha256": pc.sha256_file(tei_path),
        "total_words": total_words,
        "batch_size": args.batch_size,
        "section_size": args.section_size,
        "overlap": args.overlap,
        "include_unlemmatized": args.include_unlemmatized,
        "include_k6": args.include_k6,
        "counts": {
            "llm_total": total_llm,
            "auto_total": total_auto,
            "skip_total": total_skip,
            "by_category": dict(sorted(counts.items())),
        },
        "sections": section_entries,
        "batches": batches_meta,
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    llm_detail = "+".join(
        f"{k}:{v}" for k, v in sorted(counts.items()) if not k.startswith("skip_") and not k.startswith("auto_")
    ) or "0"
    auto_detail = "+".join(
        f"{k}:{v}" for k, v in sorted(counts.items()) if k.startswith("auto_")
    ) or "0"

    print(f"Extraktion abgeschlossen: {sigle} ({tei_path.name})")
    print(f"  Woerter im <body>: {total_words} (skip {total_skip} + auto {total_auto} + llm {total_llm})")
    print(f"  Deterministisch (auto-deterministic.tsv): {total_auto}/{total_words} ({auto_detail})")
    print(f"  LLM-Ziele: {total_llm}/{total_words} ({llm_detail})")
    print(f"  Kontext-Sektionen: {len(section_entries)} | Ziel-Batches: {len(batches_meta)}")
    if counts["skip_reason_nonstandard"]:
        print(
            f"  HINWEIS: {counts['skip_reason_nonstandard']} bestehende <w @reason> mit nicht-kanonischem Doppeltag "
            f"wurden geschuetzt (skip_reason_nonstandard) und nicht automatisch ueberschrieben."
        )
    print(f"  Ausgabeordner: {out_dir}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except pc.HardError as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
