#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Erzeugt minimale Nachbesserungs-TSVs (batch-NNN-FIX-TASK.tsv) fuer fehlende oder
ungueltige Entscheidungen sowie optional eine Eskalations-TSV (escalation-task.tsv)
fuer eine frische Zweitmeinung auf low/flag/Doppeltag/Watch-List-Faellen.

Usage:
    python .gemini/skills/pos-disambiguator/scripts/prepare-fix-batch.py temp/disambiguation/AGS
    python .gemini/skills/pos-disambiguator/scripts/prepare-fix-batch.py temp/disambiguation/AGS --escalate
"""

import argparse
import importlib.util
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import pos_common as pc  # noqa: E402


def _load_validator():
    spec = importlib.util.spec_from_file_location("validate_pos_results", SCRIPT_DIR / "validate-pos-results.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ESCALATION_FIELDS = pc.BATCH_FIELDS + [
    "prev_pos",
    "prev_reason_attr",
    "prev_confidence",
    "prev_flag",
    "prev_rationale",
    "escalation_reasons",
]


def main(argv=None) -> int:
    pc.ensure_utf8_stdio()
    ap = argparse.ArgumentParser(description="Erzeugt minimale FIX- oder Eskalations-TSVs")
    ap.add_argument("work_dir", help="Arbeitsverzeichnis mit manifest.json")
    ap.add_argument(
        "--escalate",
        action="store_true",
        help="Erzeugt escalation-task.tsv fuer alle low-, flag-, Doppeltag- und Warn-Faelle",
    )
    args = ap.parse_args(argv)

    work_dir = Path(args.work_dir).resolve()
    val_mod = _load_validator()
    report, targets, decisions = val_mod.validate_work_dir(work_dir, strict_watch=False)

    # Alte FIX-TASK-Dateien aufraeumen
    for old in work_dir.glob("*-FIX-TASK.tsv"):
        old.unlink()

    if args.escalate:
        out_path = work_dir / "escalation-task.tsv"
        esc_ids = report["escalation_ids"]
        if not esc_ids:
            if out_path.exists():
                out_path.unlink()
            print(f"Keine Eskalationskandidaten fuer {report['sigle']} (0/{report['summary']['total_targets']}).")
            return 0
        # Konkrete Warnungstexte je xml_id sammeln (ohne Begruendungslaengen-Hinweis)
        warn_by_id: dict[str, list[str]] = {}
        for w in report["warnings"]:
            if "Begruendung sehr lang" in w:
                continue
            wid = w.split(":")[0].split()[0]
            msg = w.split(":", 1)[1].strip() if ":" in w else w
            warn_by_id.setdefault(wid, []).append(msg)

        esc_rows = []
        for xid in esc_ids:
            t = targets[xid]
            d = decisions.get(xid)
            if not d:
                continue
            reasons = []
            if d["confidence"].lower() == "low":
                reasons.append("low_confidence")
            if d["flag"]:
                reasons.append(f"flag:{d['flag']}")
            if " " in d["new_pos"]:
                reasons.append("compound_pos")
            if xid in warn_by_id:
                reasons.extend(warn_by_id[xid])
            row = dict(t)
            row.update({
                "prev_pos": d["new_pos"],
                "prev_reason_attr": d["reason_attr"],
                "prev_confidence": d["confidence"],
                "prev_flag": d["flag"],
                "prev_rationale": d["rationale"],
                "escalation_reasons": "; ".join(reasons),
            })
            esc_rows.append(row)

        pc.write_tsv(out_path, ESCALATION_FIELDS, esc_rows)
        print(
            f"Eskalations-Task geschrieben: {out_path.name} "
            f"({len(esc_rows)}/{report['summary']['total_targets']} Ziel-Tokens)"
        )
        return 0

    # Standardmodus: FIX-Tasks fuer fehlende + fehlerhafte IDs je Batch
    batches_with_issues = sorted(
        set(report["missing_by_batch"].keys()) | set(report["invalid_by_batch"].keys())
    )
    if not batches_with_issues:
        print(f"Keine fehlenden oder ungueltigen IDs fuer {report['sigle']} (0/{report['summary']['total_targets']}).")
        return 0

    total_fix_rows = 0
    for bfile in batches_with_issues:
        miss = set(report["missing_by_batch"].get(bfile, []))
        inv = set(report["invalid_by_batch"].get(bfile, []))
        need_ids = miss | inv
        orig_rows = pc.read_tsv(work_dir / bfile, pc.BATCH_FIELDS)
        fix_rows = [r for r in orig_rows if r["xml_id"] in need_ids]
        stem = bfile.replace(".tsv", "")
        out_path = work_dir / f"{stem}-FIX-TASK.tsv"
        pc.write_tsv(out_path, pc.BATCH_FIELDS, fix_rows)
        total_fix_rows += len(fix_rows)
        print(
            f"  {out_path.name}: {len(fix_rows)}/{len(orig_rows)} Ziele "
            f"(fehlend {len(miss)} + fehlerhaft {len(inv - miss)})"
        )

    print(
        f"Gesamt: {total_fix_rows}/{report['summary']['total_targets']} Ziele in "
        f"{len(batches_with_issues)} FIX-Task-Datei(en)."
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except pc.HardError as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(2)
