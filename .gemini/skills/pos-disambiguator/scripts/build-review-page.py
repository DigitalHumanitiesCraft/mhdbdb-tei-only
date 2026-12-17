#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Erzeugt eine eigenstaendige HTML-Pruefseite (ohne CDN, noindex, ohne Em-Dashes)
nach den Quality Gates aus docs/POS-TAGSET.md §6.3:
  1) Alle Entscheidungen mit confidence='low'
  2) Alle geflaggten Faelle (lemma_suspect, foreign, corrupt_text, abstain) + Doppeltags
  3) Reproduzierbare Zufallsstichprobe (Default: 50) aus high/medium-Entscheidungen

Usage:
    python .gemini/skills/pos-disambiguator/scripts/build-review-page.py temp/disambiguation/AGS
    python .gemini/skills/pos-disambiguator/scripts/build-review-page.py temp/disambiguation/AGS --out ingest/pos-disambig/ags-pilot/pruefseite-AGS.html --sample 50 --seed 42
"""

import argparse
import html
import importlib.util
import random
import re
import sys
from datetime import date
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import pos_common as pc  # noqa: E402


def _load_validator():
    spec = importlib.util.spec_from_file_location("validate_pos_results", SCRIPT_DIR / "validate-pos-results.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def highlight_context(short_ctx: str) -> str:
    escaped = html.escape(short_ctx)
    return re.sub(r"\[([^\]]+)\]", r"<mark>\1</mark>", escaped)


def render_table(rows: list[tuple[dict, dict]], empty_msg: str) -> str:
    if not rows:
        return f"<p class=\"empty\">{html.escape(empty_msg)}</p>"
    parts = [
        "<table>",
        "<thead><tr>"
        "<th>xml:id</th><th>Form</th><th>Alt -> Neu</th><th>Lemma (Lexikon-POS)</th>"
        "<th>Sicherheit / Flag</th><th>Kontext</th><th>Begründung</th>"
        "</tr></thead>",
        "<tbody>",
    ]
    for target, dec in rows:
        old_p = html.escape(target["old_pos"] or "(leer)")
        new_p = html.escape(dec["new_pos"] or "(abstain)")
        reason_badge = (
            f"<div class=\"reason\">@reason=\"{html.escape(dec['reason_attr'])}\"</div>"
            if dec["reason_attr"]
            else ""
        )
        lemma_cell = html.escape(target["lemma"] or target["lemma_id"] or "-")
        if target["lexicon_pos"]:
            lemma_cell += f" <span class=\"lex\">({html.escape(target['lexicon_pos'])})</span>"
        conf = html.escape(dec["confidence"].lower())
        flag_html = f" <span class=\"flag\">{html.escape(dec['flag'])}</span>" if dec["flag"] else ""
        parts.append(
            "<tr>"
            f"<td class=\"mono\">{html.escape(target['xml_id'])}</td>"
            f"<td><strong>{html.escape(target['form'])}</strong></td>"
            f"<td class=\"mono\">{old_p} &rarr; <strong>{new_p}</strong>{reason_badge}</td>"
            f"<td>{lemma_cell}</td>"
            f"<td><span class=\"conf conf-{conf}\">{conf}</span>{flag_html}</td>"
            f"<td class=\"ctx\">{highlight_context(target['short_context'])}</td>"
            f"<td>{html.escape(dec['rationale'])}</td>"
            "</tr>"
        )
    parts.append("</tbody></table>")
    return "\n".join(parts)


def build_html(
    manifest: dict,
    report: dict,
    targets: dict[str, dict],
    decisions: dict[str, dict],
    sample_size: int,
    seed: int,
    model_name: str,
) -> str:
    low_rows = []
    special_rows = []
    regular_rows = []
    esc_set = set(report.get("escalation_ids", []))

    for xid, target in targets.items():
        dec = decisions.get(xid)
        if not dec:
            continue
        is_low = dec["confidence"].lower() == "low"
        is_special = bool(dec["flag"]) or (" " in dec["new_pos"]) or (xid in esc_set)
        if is_low:
            low_rows.append((target, dec))
        elif is_special:
            special_rows.append((target, dec))
        else:
            regular_rows.append((target, dec))

    rng = random.Random(seed)
    k = min(sample_size, len(regular_rows))
    sample_rows = rng.sample(regular_rows, k) if k > 0 else []

    s = report["summary"]
    sigle = manifest["sigle"]
    title = manifest["meta"].get("title", "")
    today = date.today().isoformat()
    auto_n = manifest["counts"]["auto_total"]

    doc = f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<title>PoS-Prüfseite: {html.escape(sigle)}</title>
<style>
  body {{ font-family: system-ui, -apple-system, Segoe UI, sans-serif; margin: 24px; color: #1c1917; background: #fafaf9; line-height: 1.45; }}
  h1, h2 {{ margin-top: 1.4em; }}
  .meta {{ background: #fff; border: 1px solid #d6d3d1; padding: 14px 18px; border-radius: 6px; margin-bottom: 20px; }}
  .meta dt {{ font-weight: 600; float: left; width: 190px; clear: left; }}
  .meta dd {{ margin: 0 0 6px 200px; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; font-size: 0.9rem; margin-bottom: 24px; }}
  th, td {{ border: 1px solid #e7e5e4; padding: 6px 8px; text-align: left; vertical-align: top; }}
  th {{ background: #f5f5f4; position: sticky; top: 0; }}
  .mono {{ font-family: ui-monospace, Consolas, monospace; font-size: 0.85rem; white-space: nowrap; }}
  .ctx {{ max-width: 360px; }}
  mark {{ background: #fde68a; padding: 1px 3px; border-radius: 2px; font-weight: 600; }}
  .lex {{ color: #57534e; font-size: 0.82rem; }}
  .reason {{ font-size: 0.78rem; color: #0f766e; margin-top: 2px; }}
  .conf {{ display: inline-block; padding: 1px 6px; border-radius: 10px; font-size: 0.78rem; font-weight: 600; }}
  .conf-high {{ background: #dcfce7; color: #166534; }}
  .conf-medium {{ background: #fef9c3; color: #854d0e; }}
  .conf-low {{ background: #fee2e2; color: #991b1b; }}
  .flag {{ display: inline-block; padding: 1px 6px; border-radius: 10px; font-size: 0.78rem; background: #e0e7ff; color: #3730a3; }}
  .empty {{ color: #57534e; font-style: italic; }}
</style>
</head>
<body>
<h1>PoS-Prüfseite: {html.escape(sigle)} ({html.escape(title)})</h1>
<dl class="meta">
  <dt>Datum / Modell</dt><dd>{html.escape(today)} / {html.escape(model_name)}</dd>
  <dt>Gesamtwörter (&lt;body&gt;)</dt><dd>{manifest['total_words']:,} (LLM-Ziele: {s['total_targets']:,}, deterministisch: {auto_n:,})</dd>
  <dt>Validierungsstatus</dt><dd>{'CLEAN' if report['is_clean'] else 'FEHLER'} (Entschieden: {s['total_decided']}/{s['total_targets']}, Warnungen: {s['total_warnings']})</dd>
  <dt>Sicherheit (LLM)</dt><dd>high: {s['confidence'].get('high', 0)}, medium: {s['confidence'].get('medium', 0)}, low: {s['confidence'].get('low', 0)}</dd>
  <dt>Stichproben-Gate (§6.3)</dt><dd>Alle {len(low_rows)} low-Fälle + alle {len(special_rows)} Sonderfälle + {len(sample_rows)} Zufallsfälle (Seed {seed}, Ziel: Fehlerquote &le; 5 %)</dd>
</dl>

<h2>1. Alle low-Confidence-Entscheidungen ({len(low_rows)})</h2>
{render_table(low_rows, "Keine Entscheidungen mit confidence='low'.")}

<h2>2. Geflaggte Fälle, Warnungen und Doppeltags mit @reason ({len(special_rows)})</h2>
{render_table(special_rows, "Keine geflaggten Fälle, Warnungen oder Doppeltags.")}

<h2>3. Zufallsstichprobe aus high/medium ({len(sample_rows)} von {len(regular_rows)}, Seed {seed})</h2>
{render_table(sample_rows, "Keine regulären Entscheidungen für eine Stichprobe.")}
</body>
</html>
"""
    # Mechanische Hausregel: kein Em-Dash (U+2014) in HTML
    if "\u2014" in doc:
        doc = doc.replace("\u2014", " - ")
    return doc


def main(argv=None) -> int:
    pc.ensure_utf8_stdio()
    ap = argparse.ArgumentParser(description="Erzeugt HTML-Pruefseite nach POS-TAGSET.md §6.3")
    ap.add_argument("work_dir", help="Arbeitsverzeichnis mit manifest.json")
    ap.add_argument("--out", default=None, help="Ausgabepfad der HTML-Pruefseite (Default: <work_dir>/pruefseite-<SIGLE>.html)")
    ap.add_argument("--sample", type=int, default=50, help="Anzahl Zufallsfaelle (Default: 50)")
    ap.add_argument("--seed", type=int, default=42, help="Seed fuer reproduzierbare Stichprobe (Default: 42)")
    ap.add_argument("--model", default="Gemini (AGY / Gemini CLI)", help="Modellbezeichnung fuer den Kopf")
    args = ap.parse_args(argv)

    work_dir = Path(args.work_dir).resolve()
    val_mod = _load_validator()
    manifest = val_mod.load_manifest(work_dir)
    report, targets, decisions = val_mod.validate_work_dir(work_dir, strict_watch=False)

    if not report["is_clean"]:
        raise pc.HardError(
            f"Validierung nicht CLEAN ({report['summary']['total_errors']} Fehler). "
            f"Bitte zuerst validate-pos-results.py pruefen und Luecken schliessen."
        )

    out_path = Path(args.out).resolve() if args.out else (work_dir / f"pruefseite-{manifest['sigle']}.html")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html_str = build_html(manifest, report, targets, decisions, args.sample, args.seed, args.model)
    out_path.write_text(html_str, encoding="utf-8")
    print(f"Pruefseite geschrieben: {out_path}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except pc.HardError as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
