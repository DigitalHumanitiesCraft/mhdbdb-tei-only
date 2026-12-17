#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Erzeugt eine eigenstaendige, interaktive HTML-Pruefseite im Projektformat #443
(scripts/review/review_page.py: Einzeldatei ohne Server, lokal unter file:// oeffenbar,
mit Auswahl-Optionen, Kommentarfeld, 3 Bearbeitungsstaenden, JSON-Export und Bericht)
nach den Quality Gates aus docs/POS-TAGSET.md §6.3:
  1) Alle Entscheidungen mit confidence='low'
  2) Alle geflaggten Faelle, Warnungen und Doppeltags mit @reason
  3) Reproduzierbare Zufallsstichprobe (Default: 50) aus high/medium-Entscheidungen

Usage:
    python .gemini/skills/pos-disambiguator/scripts/build-review-page.py temp/disambiguation/AGS
    python .gemini/skills/pos-disambiguator/scripts/build-review-page.py temp/disambiguation/AGS --out ingest/pos-disambig/ags-pilot/pruefseite-AGS.html --sample 50 --seed 42
"""

import argparse
import importlib.util
import random
import re
import sys
from datetime import date
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import pos_common as pc  # noqa: E402

sys.path.insert(0, str(pc.REPO_ROOT / "scripts" / "review"))
from review_page import e as html_e, render as render_review_page  # noqa: E402

ALL_TAGS_ORDERED = [
    "NOM", "NAM", "ADJ", "ADV", "DET", "POS", "PRO", "PRP", "NEG", "NUM",
    "CCNJ", "SCNJ", "CNJ", "IPA", "VRB", "VEX", "VEM", "INJ", "DIG",
]


def _load_validator():
    spec = importlib.util.spec_from_file_location("validate_pos_results", SCRIPT_DIR / "validate-pos-results.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _safe_html(text: str) -> str:
    """HTML-escaped text without raw backticks (review_page.py backtick gate)."""
    return html_e(text).replace("`", "&#96;")


def _split_short_context(short_ctx: str, form: str) -> tuple[str, str, str]:
    m = re.search(r"\[([^\]]+)\]", short_ctx)
    if not m:
        return "", form, short_ctx
    before = short_ctx[: m.start()].strip()
    hit = m.group(1).strip()
    after = short_ctx[m.end() :].strip()
    return before, hit, after


def _build_options(target: dict, dec: dict) -> tuple[list[str], int]:
    """Stellt die passendsten Wortart-Optionen nach vorne, Rest ins Aufklappfeld."""
    primary: list[str] = []

    def add(opt: str):
        if opt and opt not in primary:
            primary.append(opt)

    if dec["new_pos"]:
        add(dec["new_pos"])
    for tok in pc.normalize_legacy_pos(target.get("old_pos", "")):
        if tok == "CNJ":
            add("CCNJ")
            add("SCNJ")
            add("ADV")
            add("CNJ")
        elif tok in pc.VALID_19:
            add(tok)
    for tok in (target.get("lexicon_pos") or "").split("|"):
        t = tok.strip()
        if t == "CNJ":
            add("CCNJ")
            add("SCNJ")
            add("CNJ")
        elif t in pc.VALID_19:
            add(t)

    visible = min(max(len(primary), 4), 6)
    all_opts = list(primary)
    for t in ALL_TAGS_ORDERED:
        if t not in all_opts:
            all_opts.append(t)
    all_opts.append("Lemma im Korpus prüfen (nicht nur PoS)")
    return all_opts, visible


def _build_case(sigle: str, titel: str, gruppe_id: str, target: dict, dec: dict) -> dict:
    before, hit, after = _split_short_context(target["short_context"], target["form"])
    old_pos = target["old_pos"] or "(leer)"
    new_pos = dec["new_pos"] or "(abstain)"
    lemma_info = target["lemma"] or target["lemma_id"] or "ohne Lemma"
    if target["lexicon_pos"]:
        lemma_info += f" ({target['lexicon_pos']})"

    merkmale = [
        ("Alt", old_pos),
        ("Lemma", lemma_info),
        ("Klasse", target["k_class"]),
        ("Sicherheit", dec["confidence"].lower()),
    ]
    if dec["flag"]:
        merkmale.append(("Flag", dec["flag"]))
    if dec["reason_attr"]:
        merkmale.append(("@reason", dec["reason_attr"]))

    vorschlag_text = (
        f"Vorschlag: <b>{_safe_html(new_pos)}</b>"
        + (f' (mit <span class="mono">@reason="{_safe_html(dec["reason_attr"])}"</span>)' if dec["reason_attr"] else "")
    )
    unsicherheit = ""
    if dec["confidence"].lower() != "high" or dec["flag"]:
        parts = [f"Confidence: {_safe_html(dec['confidence'].lower())}"]
        if dec["flag"]:
            parts.append(f"Flag: {_safe_html(dec['flag'])}")
        unsicherheit = "; ".join(parts)

    optionen, sichtbar = _build_options(target, dec)
    return dict(
        id=target["xml_id"],
        gruppe=gruppe_id,
        kopf=f"{target['form']} ({target['xml_id']})",
        frage=f"Welche Wortart (@pos) trägt '{target['form']}' in diesem Kontext (bisher: {old_pos})?",
        merkmale=merkmale,
        belege=[
            dict(
                werk=f"{sigle} ({titel})" if titel else sigle,
                fundstelle=f"Sektion {target['section']}",
                xml_id=target["xml_id"],
                wortart=f"alt: {old_pos}",
                zeile_n="",
                treffer_davor=before,
                treffer=hit,
                treffer_danach=after,
            )
        ],
        vorschlag=dict(
            text=vorschlag_text,
            begruendung=_safe_html(dec["rationale"]),
            unsicherheit=unsicherheit,
        ),
        optionen=optionen,
        sichtbar=sichtbar,
    )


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
    titel = manifest["meta"].get("title", "")
    today = date.today().isoformat()
    auto_n = manifest["counts"]["auto_total"]

    faelle = (
        [_build_case(sigle, titel, "low", t, d) for t, d in low_rows]
        + [_build_case(sigle, titel, "special", t, d) for t, d in special_rows]
        + [_build_case(sigle, titel, "sample", t, d) for t, d in sample_rows]
    )
    if not faelle:
        raise pc.HardError(f"Keine Faelle fuer die Pruefseite von {sigle} vorhanden.")

    spec = dict(
        kennung=f"pos-{sigle}-{today}-s{seed}",
        titel=f"PoS-Prüfseite: {sigle}",
        untertitel=_safe_html(
            f"{titel} | Stichproben- und Sonderfallprüfung nach docs/POS-TAGSET.md §6.3 "
            f"(Einzeldatei ohne Server, lokal im Browser zu öffnen)."
        ),
        vorgang="#27",
        datenstand=[
            ("Text / Sigle", f"{sigle} ({titel})" if titel else sigle),
            ("Datum / Modell", f"{today} / {model_name}"),
            ("Gesamtwörter (<body>)", f"{manifest['total_words']:,} (LLM-Ziele: {s['total_targets']:,}, deterministisch: {auto_n:,})"),
            ("Validierung", f"{'CLEAN' if report['is_clean'] else 'FEHLER'} ({s['total_decided']}/{s['total_targets']} entschieden, Warnungen: {s['total_warnings']})"),
            ("Sicherheit (LLM)", f"high: {s['confidence'].get('high', 0)}, medium: {s['confidence'].get('medium', 0)}, low: {s['confidence'].get('low', 0)}"),
            ("Stichproben-Gate (§6.3)", f"Alle {len(low_rows)} low-Fälle + alle {len(special_rows)} Sonderfälle + {len(sample_rows)} Zufallsfälle (Seed {seed}, Ziel: Fehlerquote <= 5 %)"),
        ],
        anleitung=[
            "Prüfen Sie den Maschinenvorschlag anhand des Kontexts und wählen Sie die passende Wortart aus dem 19er-Tagset (oder geben Sie eine eigene Antwort bzw. einen Kommentar ein).",
            "Änderungen werden automatisch lokal im Browser gespeichert. Am Ende bitte oben auf <b>JSON</b> klicken und die gespeicherte Datei zurücksenden.",
        ],
        gruppen=[
            dict(
                id="low",
                titel=f"1. Alle low-Confidence-Entscheidungen ({len(low_rows)})",
                beschreibung="Vollständige Prüfung aller Fälle, bei denen das Modell selbst geringe Sicherheit gemeldet hat.",
            ),
            dict(
                id="special",
                titel=f"2. Geflaggte Fälle, Warnungen und Doppeltags ({len(special_rows)})",
                beschreibung="Fälle mit Flag (lemma_suspect, foreign, corrupt_text, abstain), Watch-List-/Lexikon-Warnung oder Doppeltag mit @reason.",
            ),
            dict(
                id="sample",
                titel=f"3. Zufallsstichprobe aus high/medium ({len(sample_rows)} von {len(regular_rows)}, Seed {seed})",
                beschreibung="Reproduzierbare Stichprobe nach docs/POS-TAGSET.md §6.3; bei mehr als 5 % Fehlern wird der Batch verworfen.",
            ),
        ],
        faelle=faelle,
        fuss=f"Erzeugt am {today} mit build-review-page.py auf Basis von scripts/review/review_page.py (#443).",
    )

    doc = render_review_page(spec)
    if "\u2014" in doc:
        doc = doc.replace("\u2014", " - ")
    return doc


def main(argv=None) -> int:
    pc.ensure_utf8_stdio()
    ap = argparse.ArgumentParser(description="Erzeugt interaktive #443-HTML-Pruefseite nach POS-TAGSET.md §6.3")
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
    print(f"Pruefseite (#443) geschrieben: {out_path}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except pc.HardError as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
