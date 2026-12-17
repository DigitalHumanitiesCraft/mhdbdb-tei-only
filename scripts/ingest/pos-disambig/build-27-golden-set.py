#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Erzeugt das stratifizierte 200er Golden Set fuer die PoS-Qualitaetspruefung
(docs/POS-TAGSET.md §6.3, P-MUSS) und wertet Modell-Vorschlaege dagegen aus.

Modi:
  --extract : Stratifizierte, reproduzierbare Stichprobe von 200 Korpus-Tokens
              (max. 3 je Sigle) ueber K4-Compounds (120), K5-CNJ (40),
              K6-Watch-List (25) und Kontraktionen/Substantivierungen (15).
              Schreibt golden-set-200.tsv, pruefseite-golden-200.html und README.md.
  --eval    : Vergleicht eine Vorhersage-TSV (xml_id, new_pos, reason_attr, ...)
              gegen die ausgefuellte Spalte gold_pos in golden-set-200.tsv und
              prueft das >= 95 %-Gate (Exit 0 bei PASS, Exit 1 bei FAIL).

Usage:
    python scripts/ingest/pos-disambig/build-27-golden-set.py --extract
    python scripts/ingest/pos-disambig/build-27-golden-set.py --eval temp/golden-pred.tsv
"""

import argparse
import html
import io
import json
import random
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from lxml import etree

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from corpus_files import corpus_files  # noqa: E402
sys.path.insert(0, str(REPO_ROOT / "scripts" / "review"))
from review_page import e as html_e, render as render_review_page  # noqa: E402

ALL_TAGS_ORDERED = [
    "NOM", "NAM", "ADJ", "ADV", "DET", "POS", "PRO", "PRP", "NEG", "NUM",
    "CCNJ", "SCNJ", "CNJ", "IPA", "VRB", "VEX", "VEM", "INJ", "DIG",
    "VRB PRO", "VEM PRO", "VEX PRO", "PRP DET", "PRO NEG", "ADJ NOM",
]

TEI_NS = "http://www.tei-c.org/ns/1.0"
XML_NS = "http://www.w3.org/XML/1998/namespace"
NS = {"tei": TEI_NS, "xml": XML_NS}
XML_ID_ATTR = f"{{{XML_NS}}}id"

# Zielverteilung ueber exakt 200 Belege (Summe = 200)
STRATA_QUOTAS: list[tuple[str, int]] = [
    # K4 Compounds (120)
    ("K4:ADJ ADV", 18),
    ("K4:DET CNJ", 18),
    ("K4:VRB VEX", 16),
    ("K4:ADV CNJ", 12),
    ("K4:ADV PRP", 12),
    ("K4:NOM ADJ", 12),
    ("K4:VRB VEM", 10),
    ("K4:DET NUM", 8),
    ("K4:NOM VRB", 8),
    ("K4:NEG_COMP", 6),
    # K5 Plain CNJ (40)
    ("K5:CNJ_und_oder", 10),
    ("K5:CNJ_als_wie", 10),
    ("K5:CNJ_denne_doch", 10),
    ("K5:CNJ_wan_ob_rest", 10),
    # K6 Watch-List & schwere Formen (25)
    ("K6:neg_niht", 5),
    ("K6:neg_ane", 5),
    ("K6:sant", 5),
    ("K6:vuer_war", 5),
    ("K6:war_was_wie", 5),
    # Kontraktionen & Substantivierungen (15)
    ("S:contraction", 8),
    ("S:substantivierung", 7),
]
assert sum(q for _, q in STRATA_QUOTAS) == 200

GOLDEN_FIELDS = [
    "nr", "stratum", "sigle", "xml_id", "form", "old_pos",
    "lemma_id", "lemma", "lexicon_pos", "context",
    "gold_pos", "gold_reason", "gold_note",
]

_NORM_TRANS = str.maketrans({
    "â": "a", "ê": "e", "î": "i", "ô": "o", "û": "u",
    "ä": "a", "ö": "o", "ü": "u", "ú": "u", "ů": "u",
    "ʒ": "z", "ſ": "s",
})


def ensure_utf8():
    if sys.platform != "win32":
        return
    for name in ("stdout", "stderr"):
        s = getattr(sys, name, None)
        reconf = getattr(s, "reconfigure", None) if s is not None else None
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except (ValueError, OSError, io.UnsupportedOperation):
                pass


def norm(s: str) -> str:
    return s.strip().lower().translate(_NORM_TRANS)


def norm_pos(pos_str: str) -> str:
    parts = []
    for t in pos_str.strip().split():
        m = "DET" if t == "ART" else ("ADJ" if t == "GRA" else t)
        if m not in parts:
            parts.append(m)
    return " ".join(parts)


def load_lexicon(lex_path: Path) -> dict[str, tuple[str, str]]:
    tree = etree.parse(str(lex_path))
    out: dict[str, tuple[str, str]] = {}
    for entry in tree.findall(".//tei:entry", NS):
        lid = entry.get(XML_ID_ATTR, "").strip()
        if not lid:
            continue
        orth_el = entry.find("./tei:form[@type='lemma']/tei:orth", NS)
        orth = "".join(orth_el.itertext()).strip() if orth_el is not None else ""
        pos_list = []
        for p in entry.findall(".//tei:gramGrp/tei:pos", NS):
            t = "".join(p.itertext()).strip()
            m = "DET" if t == "ART" else ("ADJ" if t == "GRA" else t)
            if m and m not in pos_list:
                pos_list.append(m)
        out[lid] = (orth, " | ".join(pos_list))
    return out


def classify_stratum(form: str, pos_raw: str, prev_form: str, next_form: str, next_pos: str = "") -> str | None:
    """Ordnet ein Token einem Stratum des 200er Golden Sets zu (oder None)."""
    fn = norm(form)
    p = norm_pos(pos_raw)
    pn = norm(prev_form)

    # K6 Watch-List zuerst (seltener)
    if fn in ("sant", "sante", "sanct", "sancte", "sent", "sente") and (
        "NAM" in next_pos.split() or next_form[:1].isupper()
    ):
        return "K6:sant"
    if fn in ("war", "ware") and pn in ("vur", "fur", "ze"):
        return "K6:vuer_war"
    if fn in ("ane", "aen") and p in ("PRP", "ADV", "NEG", "PRP ADV", "ADV PRP", "NEG PRP"):
        return "K6:neg_ane"
    if fn in ("niht", "nit", "nich", "nieht", "nut") and ("PRO" in p.split() or "NEG" in p.split()):
        return "K6:neg_niht"
    if fn in ("war", "was", "waz", "wie") and ("IPA" in p.split() or p in ("ADV", "PRO", "CNJ")):
        return "K6:war_was_wie"

    # Kontraktionen / Substantivierungen
    if p in ("PRO VRB", "PRO VEM", "PRO VEX", "VRB PRO", "VEM PRO", "VEX PRO", "PRP DET", "PRO NEG"):
        return "S:contraction"
    if p == "NOM ADJ" and pn in ("der", "diu", "die", "daz", "das", "ein", "ain", "dem", "den", "des"):
        return "S:substantivierung"

    # K4 Compounds
    if p in ("ADJ ADV", "DET CNJ", "VRB VEX", "ADV CNJ", "ADV PRP", "NOM ADJ", "VRB VEM", "DET NUM", "NOM VRB"):
        return f"K4:{p}"
    if p in ("ADJ ADV NEG", "ADV NEG"):
        return "K4:NEG_COMP"

    # K5 Plain CNJ
    if p == "CNJ":
        if fn in ("und", "unde", "vnde", "oder", "ode"):
            return "K5:CNJ_und_oder"
        if fn in ("als", "alse", "also", "wie"):
            return "K5:CNJ_als_wie"
        if fn in ("denne", "danne", "doch"):
            return "K5:CNJ_denne_doch"
        return "K5:CNJ_wan_ob_rest"

    return None


def sample_golden_set(tei_paths: list[Path], lex_path: Path, seed: int, max_per_sigle: int = 3) -> list[dict]:
    """Reservoir-Sampling ueber alle Korpusdateien fuer reproduzierbare, werk-diverse 200 Belege."""
    rng = random.Random(seed)
    lex = load_lexicon(lex_path)

    # Reservoir je Stratum (Groesse = quota * 6, danach werk-divers auf quota gekuerzt)
    reservoirs: dict[str, list[dict]] = {s: [] for s, _ in STRATA_QUOTAS}
    seen_per_stratum: Counter = Counter()
    quota_map = dict(STRATA_QUOTAS)

    shuffled_paths = list(tei_paths)
    rng.shuffle(shuffled_paths)

    for path in shuffled_paths:
        sigle = path.name.replace(".tei.xml", "")
        root = etree.parse(str(path)).getroot()
        ws = root.findall(".//tei:body//tei:w", NS)
        forms = [" ".join("".join(w.itertext()).split()) for w in ws]
        pos_list = [(w.get("pos") or "").strip() for w in ws]
        per_file_stratum_hits: Counter = Counter()

        for idx, w in enumerate(ws):
            pos_raw = pos_list[idx]
            lref = (w.get("lemmaRef") or "").strip()
            if not pos_raw or not lref:
                continue
            prev_f = forms[idx - 1] if idx > 0 else ""
            next_f = forms[idx + 1] if idx + 1 < len(forms) else ""
            next_p = pos_list[idx + 1] if idx + 1 < len(ws) else ""
            stratum = classify_stratum(forms[idx], pos_raw, prev_f, next_f, next_p)
            if not stratum:
                continue
            # Pro Datei und Stratum hoechstens 2 Kandidaten ins Reservoir lassen (erhoeht Werk-Diversitaet)
            if per_file_stratum_hits[stratum] >= 2:
                continue
            per_file_stratum_hits[stratum] += 1

            seen_per_stratum[stratum] += 1
            cap = quota_map[stratum] * 6
            n_seen = seen_per_stratum[stratum]

            should_take = len(reservoirs[stratum]) < cap
            replace_idx = None
            if not should_take:
                j = rng.randint(0, n_seen - 1)
                if j < cap:
                    should_take = True
                    replace_idx = j

            if should_take:
                lid = lref.split()[0].split("#")[-1]
                orth, lex_pos = lex.get(lid, ("", ""))
                lo, hi = max(0, idx - 15), min(len(forms), idx + 16)
                ctx = " ".join(f"[{forms[i]}]" if i == idx else forms[i] for i in range(lo, hi))
                cand = {
                    "stratum": stratum,
                    "sigle": sigle,
                    "xml_id": w.get(XML_ID_ATTR, ""),
                    "form": forms[idx],
                    "old_pos": pos_raw,
                    "lemma_id": lid,
                    "lemma": orth,
                    "lexicon_pos": lex_pos,
                    "context": ctx,
                    "gold_pos": "",
                    "gold_reason": "",
                    "gold_note": "",
                }
                if replace_idx is None:
                    reservoirs[stratum].append(cand)
                else:
                    reservoirs[stratum][replace_idx] = cand

    selected: list[dict] = []
    used_ids: set[str] = set()
    sigle_used: Counter = Counter()

    for stratum, quota in STRATA_QUOTAS:
        pool = list(reservoirs[stratum])
        rng.shuffle(pool)
        picked = 0
        # Erster Pass: strenges max_per_sigle
        for cand in pool:
            if picked >= quota:
                break
            if cand["xml_id"] in used_ids or sigle_used[cand["sigle"]] >= max_per_sigle:
                continue
            selected.append(cand)
            used_ids.add(cand["xml_id"])
            sigle_used[cand["sigle"]] += 1
            picked += 1
        # Fallback ohne max_per_sigle falls ein kleines Test-Korpus genutzt wird
        if picked < quota:
            for cand in pool:
                if picked >= quota:
                    break
                if cand["xml_id"] in used_ids:
                    continue
                selected.append(cand)
                used_ids.add(cand["xml_id"])
                sigle_used[cand["sigle"]] += 1
                picked += 1

    for nr, row in enumerate(selected, 1):
        row["nr"] = str(nr)
    return selected


def _split_ctx(ctx: str, form: str) -> tuple[str, str, str]:
    m = re.search(r"\[([^\]]+)\]", ctx)
    if not m:
        return "", form, ctx
    return ctx[: m.start()].strip(), m.group(1).strip(), ctx[m.end() :].strip()


def _golden_options(row: dict) -> tuple[list[str], int]:
    primary: list[str] = []

    def add(opt: str):
        if opt and opt not in primary:
            primary.append(opt)

    for tok in norm_pos(row["old_pos"]).split():
        if tok == "CNJ":
            add("CCNJ")
            add("SCNJ")
            add("ADV")
            add("CNJ")
        else:
            add(tok)
    for tok in row["lexicon_pos"].split("|"):
        t = tok.strip()
        if t == "CNJ":
            add("CCNJ")
            add("SCNJ")
            add("CNJ")
        elif t:
            add(t)
    if row["stratum"] == "S:contraction":
        for f in ("VEM PRO", "VRB PRO", "VEX PRO", "PRP DET", "PRO NEG"):
            add(f)
    elif row["stratum"] == "S:substantivierung":
        for f in ("NOM", "ADJ", "ADJ NOM"):
            add(f)
    elif row["stratum"].startswith("K6:"):
        for f in ("NEG", "NAM", "ADV", "IPA", "PRO", "PRP"):
            add(f)

    visible = min(max(len(primary), 4), 6)
    opts = list(primary)
    for t in ALL_TAGS_ORDERED:
        if t not in opts:
            opts.append(t)
    return opts, visible


def render_golden_html(rows: list[dict], seed: int) -> str:
    """Rendert das 200er Golden Set als interaktive #443-Einzeldatei (ohne Maschinenvorschlag)."""
    sigles = sorted({r["sigle"] for r in rows})
    today = date.today().isoformat()

    group_defs = [
        ("K4", "1. K4: Ungelöste Compound-Tags", "Mehrfach-Tags aus dem Altbestand (z. B. ADJ ADV, ART/DET CNJ, VRB VEX), die im Kontext auf genau einen Tag aufzulösen sind."),
        ("K5", "2. K5: Ausdifferenzierung von CNJ", "Einfaches CNJ im Altbestand (CCNJ nebenordnend, SCNJ unterordnend, ADV Vergleichspartikel/Adverb oder CNJ als Fallback)."),
        ("K6", "3. K6: Bekannte Problemfälle (Watch-List)", "MHD-Negation (niht, âne), sant vor Namen, feste Wendungen (vür wâr / ze wâre) sowie war/was/wie."),
        ("S", "4. Sonderfälle: Kontraktionen und Substantivierungen", "Verschmelzungen (mit a+b-Notiz im Kommentar/Freitext) sowie Substantivierungen nach #387 (NOM vs. ADJ vs. unentscheidbares ADJ NOM)."),
    ]

    faelle = []
    for r in rows:
        grp = r["stratum"].split(":")[0]
        before, hit, after = _split_ctx(r["context"], r["form"])
        optionen, sichtbar = _golden_options(r)
        lemma_info = f"{r['lemma']} ({r['lexicon_pos']})" if r["lemma"] else (r["lemma_id"] or "ohne Lemma")
        faelle.append(dict(
            id=r["xml_id"],
            gruppe=grp,
            kopf=f"#{r['nr']} {r['form']} ({r['xml_id']})",
            frage=f"Welche Wortart (@pos) aus dem 19er-Tagset trägt '{r['form']}' in diesem Satz? (Blind-Annotation ohne Maschinenvorschlag)",
            merkmale=[
                ("Stratum", r["stratum"]),
                ("Alt-POS", r["old_pos"]),
                ("Lemma", lemma_info),
            ],
            belege=[dict(
                werk=r["sigle"],
                fundstelle=f"Golden Set #{r['nr']}",
                xml_id=r["xml_id"],
                wortart=f"alt: {r['old_pos']}",
                zeile_n="",
                treffer_davor=before,
                treffer=hit,
                treffer_danach=after,
            )],
            vorschlag=None,
            optionen=optionen,
            sichtbar=sichtbar,
        ))

    spec = dict(
        kennung=f"pos-golden-200-s{seed}",
        titel="MHDBDB #27: 200er PoS Golden Set (Blind-Annotation)",
        untertitel=html_e(
            "Eigenständige Einzeldatei ohne Server (lokal im Browser unter file:// zu öffnen). "
            "Grundlage für das 95-%-Qualitätsgate aus docs/POS-TAGSET.md §6.3."
        ),
        vorgang="#27",
        datenstand=[
            ("Datum", today),
            ("Seed", str(seed)),
            ("Belege", f"{len(rows)} aus {len(sigles)} verschiedenen Texten (max. 3 je Sigle)"),
            ("Modus", "Blind-Annotation (kein Maschinenvorschlag)"),
            ("Gate (POS-TAGSET.md §6.3)", ">= 95 % Agreement vor dem ersten produktiven K4-Batch"),
        ],
        anleitung=[
            "Bestimmen Sie je Beleg das zutreffende Tag aus dem 19er-Tagset (bzw. bei echten Kontraktionen/unentscheidbarem ADJ NOM das Doppeltag plus Begründung im Kommentarfeld).",
            "Ihr Arbeitsstand wird automatisch im Browser gespeichert. Wenn Sie fertig sind (oder für eine Zwischensicherung), klicken Sie oben auf <b>JSON</b> und senden Sie die exportierte JSON-Datei zurück.",
        ],
        gruppen=[dict(id=gid, titel=gt, beschreibung=gb) for gid, gt, gb in group_defs],
        faelle=faelle,
        fuss=f"Erzeugt am {today} mit scripts/ingest/pos-disambig/build-27-golden-set.py auf Basis von scripts/review/review_page.py (#443).",
    )
    return render_review_page(spec).replace("\u2014", " - ")


def import_review_json(golden_tsv: Path, review_json: Path) -> tuple[int, int]:
    """Importiert eine exportierte #443-JSON-Datei in die Spalten gold_pos/gold_note von golden-set-200.tsv."""
    data = json.loads(review_json.read_text(encoding="utf-8"))
    if data.get("format") != "mhdbdb-pruefseite" or not isinstance(data.get("antworten"), list):
        raise ValueError(f"{review_json}: unerwartetes JSON-Format (erwartet format='mhdbdb-pruefseite')")

    ans_map: dict[str, dict] = {}
    for item in data["antworten"]:
        xid = str(item.get("id", "")).strip()
        if xid:
            ans_map[xid] = item

    lines = golden_tsv.read_text(encoding="utf-8").splitlines()
    hdr = lines[0].lstrip("\ufeff").split("\t")
    rows = [dict(zip(hdr, l.split("\t"))) for l in lines[1:] if l.strip()]
    known_ids = {r["xml_id"] for r in rows}
    unknown = sorted(set(ans_map.keys()) - known_ids)
    if unknown:
        raise ValueError(f"Unbekannte IDs in {review_json.name}: {unknown[:5]}")

    updated = 0
    open_cnt = 0
    for r in rows:
        item = ans_map.get(r["xml_id"])
        if not item:
            continue
        stand = str(item.get("stand", "")).strip()
        if stand == "offen":
            open_cnt += 1
        frei = str(item.get("freieAntwort", "")).strip()
        ant = str(item.get("antwort") or "").strip()
        kom = str(item.get("kommentar", "")).strip()
        chosen = frei if frei else ant
        if stand == "entschieden" and chosen:
            r["gold_pos"] = chosen
            if " " in chosen and kom:
                r["gold_reason"] = kom
            updated += 1
        if kom:
            r["gold_note"] = kom

    with open(golden_tsv, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(GOLDEN_FIELDS) + "\n")
        for r in rows:
            f.write("\t".join(str(r.get(k, "")).replace("\t", " ").replace("\n", " ") for k in GOLDEN_FIELDS) + "\n")
    return updated, open_cnt


def eval_predictions(golden_tsv: Path, pred_tsv: Path, threshold: float = 0.95) -> tuple[bool, dict]:
    """Bewertet Vorhersagen (TSV mit xml_id, new_pos) gegen ausgefuelltes golden-set-200.tsv."""
    g_lines = golden_tsv.read_text(encoding="utf-8").splitlines()
    g_hdr = g_lines[0].lstrip("\ufeff").split("\t")
    gold_rows = [dict(zip(g_hdr, l.split("\t"))) for l in g_lines[1:] if l.strip()]

    p_lines = pred_tsv.read_text(encoding="utf-8").splitlines()
    p_hdr = p_lines[0].lstrip("\ufeff").split("\t")
    preds = {}
    for l in p_lines[1:]:
        if not l.strip():
            continue
        r = dict(zip(p_hdr, l.split("\t")))
        preds[r["xml_id"].strip()] = r.get("new_pos", "").strip()

    annotated = [r for r in gold_rows if r.get("gold_pos", "").strip()]
    if not annotated:
        raise ValueError(f"Keine ausgefuellten gold_pos-Werte in {golden_tsv}")

    hits = 0
    missing = 0
    by_stratum = defaultdict(lambda: [0, 0])
    confusions: Counter = Counter()

    for r in annotated:
        xid = r["xml_id"].strip()
        gold = r["gold_pos"].strip()
        st = r["stratum"].strip()
        by_stratum[st][1] += 1
        pred = preds.get(xid)
        if pred is None:
            missing += 1
            confusions[(gold, "<MISSING>")] += 1
            continue
        if pred == gold:
            hits += 1
            by_stratum[st][0] += 1
        else:
            confusions[(gold, pred)] += 1

    total = len(annotated)
    acc = hits / total
    passed = (acc >= threshold) and (missing == 0)
    return passed, {
        "hits": hits,
        "total": total,
        "missing": missing,
        "accuracy": acc,
        "threshold": threshold,
        "passed": passed,
        "by_stratum": dict(by_stratum),
        "confusions": confusions.most_common(15),
    }


def main(argv=None) -> int:
    ensure_utf8()
    ap = argparse.ArgumentParser(description="200er PoS Golden Set: Extraktion und Evaluation (#27, POS-TAGSET.md §6.3)")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--extract", action="store_true", help="200er Golden Set stratifiziert aus tei/ extrahieren")
    mode.add_argument("--import-json", metavar="REVIEW_JSON", help="Exportierte #443-JSON in golden-set-200.tsv importieren")
    mode.add_argument("--eval", metavar="PRED_TSV", help="Vorhersage-TSV gegen golden-set-200.tsv bewerten")
    ap.add_argument("--tei-dir", default=None, help="Optionales TEI-Verzeichnis")
    ap.add_argument("--lexicon", default=None, help="Pfad zu lexicon.xml")
    ap.add_argument("--out-dir", default=None, help="Ausgabeordner (Default: ingest/pos-disambig/27-golden-set)")
    ap.add_argument("--golden", default=None, help="Pfad zu golden-set-200.tsv (fuer --eval)")
    ap.add_argument("--seed", type=int, default=20261217, help="Seed (Default: 20261217)")
    ap.add_argument("--threshold", type=float, default=0.95, help="Mindest-Agreement (Default: 0.95)")
    args = ap.parse_args(argv)

    out_dir = Path(args.out_dir) if args.out_dir else (REPO_ROOT / "ingest" / "pos-disambig" / "27-golden-set")

    if args.extract:
        tei_paths = (
            sorted(Path(args.tei_dir).glob("*.tei.xml"))
            if args.tei_dir
            else [Path(p) for p in corpus_files()]
        )
        lex_path = Path(args.lexicon) if args.lexicon else (REPO_ROOT / "authority-files" / "lexicon.xml")
        rows = sample_golden_set(tei_paths, lex_path, seed=args.seed)
        out_dir.mkdir(parents=True, exist_ok=True)
        tsv_path = out_dir / "golden-set-200.tsv"
        with open(tsv_path, "w", encoding="utf-8", newline="") as f:
            f.write("\t".join(GOLDEN_FIELDS) + "\n")
            for r in rows:
                f.write("\t".join(str(r[k]).replace("\t", " ").replace("\n", " ") for k in GOLDEN_FIELDS) + "\n")
        html_path = out_dir / "pruefseite-golden-200.html"
        html_path.write_text(render_golden_html(rows, args.seed), encoding="utf-8")

        sigles = sorted({r["sigle"] for r in rows})
        st_counts = Counter(r["stratum"] for r in rows)
        readme = (
            f"# #27: 200er PoS Golden Set (Blind-Annotation für KZW/Team)\n\n"
            f"Erzeugt am {date.today().isoformat()} mit `scripts/ingest/pos-disambig/build-27-golden-set.py --extract --seed {args.seed}`. "
            f"Am Korpus ist nichts geändert.\n\n"
            f"- **Belege:** {len(rows)} aus {len(sigles)} verschiedenen Texten (max. 3 je Sigle)\n"
            f"- **Gate (`docs/POS-TAGSET.md §6.3`):** Jedes Modell und jeder Prompt muss vor dem ersten produktiven K4-Batch "
            f"mindestens **95 % Agreement** auf diesem Golden Set erreichen.\n"
            f"- **Auswertung nach Ausfüllen von `gold_pos`:** "
            f"`python scripts/ingest/pos-disambig/build-27-golden-set.py --eval <ergebnis.tsv>`\n\n"
            f"## Verteilung nach Stratum\n\n"
            + "\n".join(f"- `{s}`: {st_counts[s]} (Soll: {q})" for s, q in STRATA_QUOTAS)
            + "\n"
        )
        (out_dir / "README.md").write_text(readme, encoding="utf-8")
        print(f"Golden Set extrahiert: {len(rows)} Belege aus {len(sigles)} Texten -> {out_dir}")
        return 0

    if args.import_json:
        golden_tsv = Path(args.golden) if args.golden else (out_dir / "golden-set-200.tsv")
        upd, open_cnt = import_review_json(golden_tsv, Path(args.import_json))
        print(f"JSON-Import abgeschlossen: {upd} entschieden uebernommen, {open_cnt} offen markiert -> {golden_tsv}")
        return 0

    golden_tsv = Path(args.golden) if args.golden else (out_dir / "golden-set-200.tsv")
    passed, stats = eval_predictions(golden_tsv, Path(args.eval), threshold=args.threshold)
    verdict = "PASS" if passed else "FAIL"
    print(
        f"Golden-Set-Evaluation [{verdict}]: {stats['hits']}/{stats['total']} "
        f"({stats['accuracy'] * 100:.2f} %, Ziel >= {stats['threshold'] * 100:.1f} %, fehlend: {stats['missing']})"
    )
    if stats["confusions"]:
        print("  Haeufigste Abweichungen (gold -> pred):")
        for (g, p), cnt in stats["confusions"][:10]:
            print(f"    {g} -> {p}: {cnt}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
