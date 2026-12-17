#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validiert PoS-Ergebnis-TSVs gegen manifest.json, das 19er-Tagset (docs/POS-TAGSET.md),
Doppeltag-Regeln, Watch-List und Lexikon.

Schreibt validation-report.json in das Arbeitsverzeichnis und gibt Exit 0 nur bei
0 harten Fehlern zurueck.

Usage:
    python .gemini/skills/pos-disambiguator/scripts/validate-pos-results.py temp/disambiguation/AGS
    python .gemini/skills/pos-disambiguator/scripts/validate-pos-results.py temp/disambiguation/AGS --strict-watch --json
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import pos_common as pc  # noqa: E402


def load_manifest(work_dir: Path) -> dict:
    mpath = work_dir / "manifest.json"
    if not mpath.exists():
        raise pc.HardError(f"manifest.json fehlt in {work_dir}")
    data = json.loads(mpath.read_text(encoding="utf-8"))
    if data.get("schema_version") != 2:
        raise pc.HardError(f"Unerwartete manifest.json schema_version: {data.get('schema_version')!r}")
    return data


def collect_result_files(work_dir: Path, manifest: dict) -> list[tuple[str, str | None, Path]]:
    """Liefert (quelle, expected_batch_file_or_none, pfad) in Last-Write-Wins-Reihenfolge:
    1) batch-NNN-result.tsv
    2) batch-NNN-result_FIX*.tsv (lexikographisch sortiert)
    3) escalation-result.tsv (optional, batchuebergreifend, ueberstimmt Basis & FIX)
    """
    ordered: list[tuple[str, str | None, Path]] = []
    for b in manifest["batches"]:
        bfile = b["file"]
        base = work_dir / b["result_file"]
        if base.exists():
            ordered.append(("base", bfile, base))
        stem = bfile.replace(".tsv", "")
        for fix_path in sorted(work_dir.glob(f"{stem}-result_FIX*.tsv")):
            ordered.append(("fix", bfile, fix_path))
    esc = work_dir / "escalation-result.tsv"
    if esc.exists():
        ordered.append(("escalation", None, esc))
    return ordered


def validate_work_dir(
    work_dir: Path, strict_watch: bool = False
) -> tuple[dict, dict[str, dict], dict[str, dict]]:
    """Validiert alle Ziel-Batches und Ergebnis-TSVs in work_dir.

    Liefert (report, targets, decisions).
    """
    manifest = load_manifest(work_dir)
    targets: dict[str, dict] = {}
    batch_of_id: dict[str, str] = {}
    ids_by_batch: dict[str, list[str]] = {}

    for b in manifest["batches"]:
        bfile = b["file"]
        rows = pc.read_tsv(work_dir / bfile, pc.BATCH_FIELDS)
        ids_by_batch[bfile] = []
        for r in rows:
            xid = r["xml_id"]
            if xid in targets:
                raise pc.HardError(f"Doppelte Ziel-ID {xid} in Eingabe-Batches")
            targets[xid] = r
            batch_of_id[xid] = bfile
            ids_by_batch[bfile].append(xid)

    result_files = collect_result_files(work_dir, manifest)

    errors: list[str] = []
    warnings: list[str] = []
    invalid_ids: set[str] = set()
    warned_ids: set[str] = set()
    escalation_warned_ids: set[str] = set()
    unresolved_dup_errors: dict[str, str] = {}
    decisions: dict[str, dict] = {}
    overrides_count = 0
    file_stats = []

    for source_kind, expected_batch, rpath in result_files:
        try:
            rows = pc.read_tsv(rpath, pc.RESULT_FIELDS)
        except pc.HardError as e:
            errors.append(str(e))
            file_stats.append({"file": rpath.name, "kind": source_kind, "rows": 0, "parse_error": str(e)})
            continue

        seen_in_file: set[str] = set()
        for r in rows:
            xid = r["xml_id"]
            if xid not in targets:
                errors.append(f"{rpath.name}: unbekannte xml_id nicht in Ziel-Batches: {xid}")
                continue

            if expected_batch is not None and batch_of_id[xid] != expected_batch:
                errors.append(
                    f"{rpath.name}: xml_id {xid} gehoert zu {batch_of_id[xid]}, nicht zu {expected_batch}"
                )
                continue

            if xid in seen_in_file:
                # Duplikat innerhalb derselben Datei: bleibt Fehler, bis eine spaetere _FIX-/Eskalationsdatei heilt
                unresolved_dup_errors[xid] = f"{rpath.name}: doppelte xml_id innerhalb derselben Datei: {xid}"
                continue
            seen_in_file.add(xid)

            # Eine eindeutige Zeile in einer spaeteren Datei heilt ein frueheres Duplikat per LWW
            if xid in unresolved_dup_errors:
                del unresolved_dup_errors[xid]

            if xid in decisions:
                overrides_count += 1
            entry = dict(r)
            entry["_source_file"] = rpath.name
            entry["_source_kind"] = source_kind
            decisions[xid] = entry

        file_stats.append({"file": rpath.name, "kind": source_kind, "rows": len(rows), "parse_error": None})

    for dup_xid, dup_msg in sorted(unresolved_dup_errors.items()):
        errors.append(dup_msg)
        invalid_ids.add(dup_xid)

    # Jede finale Entscheidung (nach Last-Write-Wins) validieren
    conf_counts = Counter()
    flag_counts = Counter()
    pos_counts = Counter()
    compound_ids: list[str] = []
    low_ids: list[str] = []
    flagged_ids: list[str] = []

    for xid, target in targets.items():
        if xid not in decisions:
            continue
        dec = decisions[xid]
        row_errs, row_warns = pc.validate_decision_row(dec, target)
        if row_errs:
            errors.extend(row_errs)
            invalid_ids.add(xid)
        if row_warns:
            warnings.extend(row_warns)
            warned_ids.add(xid)
            # Harmlose Begruendungslaengen-Hinweise triggern keine Eskalation
            substantive = [w for w in row_warns if "Begruendung sehr lang" not in w]
            if substantive:
                escalation_warned_ids.add(xid)
            if strict_watch:
                errors.extend(f"[strict-watch] {w}" for w in row_warns)
                invalid_ids.add(xid)

        conf_counts[dec["confidence"].lower()] += 1
        flag_counts[dec["flag"] or "none"] += 1
        if dec["new_pos"]:
            pos_counts[dec["new_pos"]] += 1
        if " " in dec["new_pos"]:
            compound_ids.append(xid)
        if dec["confidence"].lower() == "low":
            low_ids.append(xid)
        if dec["flag"]:
            flagged_ids.append(xid)

    # Fehlende IDs je Batch ermitteln
    missing_by_batch: dict[str, list[str]] = {}
    invalid_by_batch: dict[str, list[str]] = {}
    total_missing = 0
    for bfile, id_list in ids_by_batch.items():
        miss = [xid for xid in id_list if xid not in decisions]
        inv = [xid for xid in id_list if xid in invalid_ids]
        if miss:
            missing_by_batch[bfile] = miss
            total_missing += len(miss)
            errors.append(f"{bfile}: {len(miss)} von {len(id_list)} Ziel-IDs fehlen in Ergebnis-TSVs")
        if inv:
            invalid_by_batch[bfile] = inv

    escalation_ids = sorted(set(low_ids) | set(flagged_ids) | set(compound_ids) | escalation_warned_ids)

    report = {
        "sigle": manifest["sigle"],
        "work_dir": str(work_dir),
        "is_clean": len(errors) == 0,
        "summary": {
            "total_targets": len(targets),
            "total_decided": len(decisions),
            "total_missing": total_missing,
            "total_invalid_ids": len(invalid_ids),
            "total_errors": len(errors),
            "total_warnings": len(warnings),
            "overrides_lww": overrides_count,
            "result_files_read": len(result_files),
            "confidence": dict(sorted(conf_counts.items())),
            "flags": dict(sorted(flag_counts.items())),
            "pos_distribution": dict(pos_counts.most_common()),
            "escalation_candidates": len(escalation_ids),
        },
        "files": file_stats,
        "missing_by_batch": missing_by_batch,
        "invalid_by_batch": invalid_by_batch,
        "escalation_ids": escalation_ids,
        "errors": errors,
        "warnings": warnings,
    }
    return report, targets, decisions


def main(argv=None) -> int:
    pc.ensure_utf8_stdio()
    ap = argparse.ArgumentParser(description="Validiert PoS-Ergebnis-TSVs gegen Tagset und Manifest")
    ap.add_argument("work_dir", help="Arbeitsverzeichnis mit manifest.json (z. B. temp/disambiguation/AGS)")
    ap.add_argument("--strict-watch", action="store_true", help="Watch-List- und Lexikon-Warnungen als Fehler werten")
    ap.add_argument("--json", action="store_true", help="Nur JSON-Report auf stdout ausgeben")
    args = ap.parse_args(argv)

    work_dir = Path(args.work_dir).resolve()
    report, _, _ = validate_work_dir(work_dir, strict_watch=args.strict_watch)

    (work_dir / "validation-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        s = report["summary"]
        status = "CLEAN" if report["is_clean"] else "FEHLER"
        print(f"Validierung {report['sigle']}: {status}")
        print(
            f"  Abdeckung: {s['total_decided']}/{s['total_targets']} entschieden "
            f"(fehlend: {s['total_missing']}, fehlerhafte IDs: {s['total_invalid_ids']}, "
            f"LWW-Ueberschreibungen: {s['overrides_lww']})"
        )
        print(f"  Fehler: {s['total_errors']} | Warnungen: {s['total_warnings']} | Eskalationskandidaten: {s['escalation_candidates']}")
        if s["confidence"]:
            conf_str = ", ".join(f"{k}={v}" for k, v in s["confidence"].items())
            print(f"  Confidence: {conf_str}")
        if report["errors"]:
            print("\nFehler (erste 30):")
            for err in report["errors"][:30]:
                print(f"  - {err}")
            if len(report["errors"]) > 30:
                print(f"  ... und {len(report['errors']) - 30} weitere (siehe validation-report.json)")
        if report["warnings"]:
            print("\nWarnungen (erste 20):")
            for w in report["warnings"][:20]:
                print(f"  - {w}")
            if len(report["warnings"]) > 20:
                print(f"  ... und {len(report['warnings']) - 20} weitere (siehe validation-report.json)")

    return 0 if report["is_clean"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except pc.HardError as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(2)
