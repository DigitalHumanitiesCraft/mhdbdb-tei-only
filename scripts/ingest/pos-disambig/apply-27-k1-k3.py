#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministische PoS-Migration K1 bis K3 nach docs/POS-TAGSET.md §6.2 (#27).

Klassen (jede Klasse laeuft als eigener, unabhaengig pruefbarer Batch):
  - k1-extract : Extrahiert alle nicht-kanonischen Rest-Tags (-, KOKOM, FM, PTK,
                 SCJN, X) mit +-8 Woertern Kontext nach ingest/pos-disambig/27-k1-rest/
                 (SCJN -> SCNJ eindeutig, Rest als Einzelfall-Pruefliste).
  - k2         : ART -> DET auf allen <w> im <body> (standalone und in Compounds;
                 dedupliziert, Reihenfolge bleibt erhalten, @reason unberuehrt).
  - k3         : GRA -> ADJ auf allen <w> im <body> (kollabiert z. B. ADJ GRA -> ADJ;
                 dedupliziert, Reihenfolge bleibt erhalten, @reason unberuehrt).

Standard ist Trockenlauf (schreibt keine TEI-Dateien ohne --apply).
Textuelle Ersetzung mit quote-bewussten Mustern (erhaelt CRLF/LF, Kommentare,
Einrueckung) plus lxml-Integritaetspruefung im Speicher vor dem Schreiben.

Usage:
    python scripts/ingest/pos-disambig/apply-27-k1-k3.py --class k1-extract
    python scripts/ingest/pos-disambig/apply-27-k1-k3.py --class k2
    python scripts/ingest/pos-disambig/apply-27-k1-k3.py --class k3
    python scripts/ingest/pos-disambig/apply-27-k1-k3.py --class k2 --apply
"""

import argparse
import concurrent.futures
import io
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape
from lxml import etree

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from corpus_files import corpus_files, default_jobs  # noqa: E402

TEI_NS = "http://www.tei-c.org/ns/1.0"
XML_NS = "http://www.w3.org/XML/1998/namespace"
NS = {"tei": TEI_NS, "xml": XML_NS}
XML_ID_ATTR = f"{{{XML_NS}}}id"

VALID_19 = frozenset({
    "NOM", "NAM", "ADJ", "ADV", "DET", "POS", "PRO", "PRP", "NEG", "NUM",
    "CNJ", "SCNJ", "CCNJ", "IPA", "VRB", "VEX", "VEM", "INJ", "DIG",
})
LEGACY_SET = frozenset({"ART", "GRA"})

W_OPEN_RE = re.compile(r'<w\b((?:[^>"\']|"[^"]*"|\'[^\']*\')*?)(\s*/?)>')
XML_ID_RE = re.compile(r'\bxml:id=(?:"([^"]*)"|\'([^\']*)\')')
POS_ATTR_RE = re.compile(r'(\s+)pos=(?:"([^"]*)"|\'([^\']*)\')')
CLOSE_REV_RE = re.compile(r"([ \t]*)</revisionDesc>")
LAST_CHANGE_INDENT_RE = re.compile(r"([ \t]*)<change\b")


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


def _attr_val(m: re.Match, d_idx: int, s_idx: int) -> str:
    return m.group(d_idx) if m.group(d_idx) is not None else m.group(s_idx)


def transform_pos_value(old_pos: str, target_class: str) -> str:
    """Bildet old_pos deterministisch fuer k2 (ART->DET) oder k3 (GRA->ADJ) ab."""
    parts = old_pos.strip().split()
    if not parts:
        return old_pos
    src, dst = ("ART", "DET") if target_class == "k2" else ("GRA", "ADJ")
    if src not in parts:
        return old_pos
    out: list[str] = []
    for p in parts:
        mapped = dst if p == src else p
        if mapped not in out:
            out.append(mapped)
    return " ".join(out)


def insert_revision_change(xml_text: str, change_text: str, when: str, who: str = "#editor") -> str:
    eol = "\r\n" if "\r\n" in xml_text else "\n"
    m_close = CLOSE_REV_RE.search(xml_text)
    if not m_close:
        raise ValueError("Kein </revisionDesc> in der TEI-Datei gefunden")
    rev_start = xml_text.rfind("<revisionDesc", 0, m_close.start())
    indent = m_close.group(1) + "  "
    if rev_start >= 0:
        indents = LAST_CHANGE_INDENT_RE.findall(xml_text[rev_start : m_close.start()])
        if indents:
            indent = indents[-1]
    entry = f'{indent}<change when="{when}" who="{who}">{xml_escape(change_text)}</change>{eol}'
    return xml_text[: m_close.start()] + entry + xml_text[m_close.start() :]


def patch_file_k2_k3(tei_path: Path, target_class: str, apply: bool, datum: str) -> dict:
    """Patcht eine TEI-Datei fuer K2 oder K3 (nur im Speicher bei apply=False)."""
    sigle = tei_path.name.replace(".tei.xml", "")
    orig_bytes = tei_path.read_bytes()
    orig_text = orig_bytes.decode("utf-8")
    body_idx = orig_text.find("<body")
    if body_idx < 0:
        raise ValueError(f"{tei_path}: kein <body> gefunden")

    src_tag = "ART" if target_class == "k2" else "GRA"
    if src_tag not in orig_text[body_idx:]:
        return {"sigle": sigle, "changed": 0, "standalone": 0, "compound": 0, "collapsed": 0}

    header_part = orig_text[:body_idx]
    body_part = orig_text[body_idx:]

    changed = 0
    standalone = 0
    compound = 0
    collapsed = 0
    changed_ids: set[str] = set()

    def repl(m: re.Match) -> str:
        nonlocal changed, standalone, compound, collapsed
        attrs = m.group(1)
        closing = m.group(2)
        mp = POS_ATTR_RE.search(attrs)
        if not mp:
            return m.group(0)
        old_pos = _attr_val(mp, 2, 3)
        new_pos = transform_pos_value(old_pos, target_class)
        if new_pos == old_pos:
            return m.group(0)
        changed += 1
        old_parts = old_pos.strip().split()
        new_parts = new_pos.strip().split()
        if len(old_parts) == 1:
            standalone += 1
        else:
            compound += 1
            if len(new_parts) == 1:
                collapsed += 1
        mid = XML_ID_RE.search(attrs)
        if mid:
            changed_ids.add(_attr_val(mid, 1, 2))
        new_attrs = attrs[: mp.start()] + f'{mp.group(1)}pos="{new_pos}"' + attrs[mp.end() :]
        return f"<w{new_attrs}{closing}>"

    patched_body = W_OPEN_RE.sub(repl, body_part)
    if changed == 0:
        return {"sigle": sigle, "changed": 0, "standalone": 0, "compound": 0, "collapsed": 0}

    label = "K2 (ART -> DET)" if target_class == "k2" else "K3 (GRA -> ADJ)"
    change_msg = (
        f"#27 {label}: {changed} @pos-Werte normalisiert "
        f"(Einzeltags {standalone}, Compounds {compound}, davon auf Einzeltag kollabiert {collapsed})."
    )
    patched_text = insert_revision_change(header_part + patched_body, change_msg, datum)
    patched_bytes = patched_text.encode("utf-8")

    # Integritaetspruefung mit lxml im Speicher (immer bei --apply)
    if apply:
        orig_root = etree.fromstring(orig_bytes)
        new_root = etree.fromstring(patched_bytes)
        o_ws = orig_root.findall(".//tei:body//tei:w", NS)
        n_ws = new_root.findall(".//tei:body//tei:w", NS)
        if len(o_ws) != len(n_ws):
            raise ValueError(f"{sigle}: <w>-Anzahl geaendert ({len(o_ws)} -> {len(n_ws)})")
        for ow, nw in zip(o_ws, n_ws):
            oid = ow.get(XML_ID_ATTR)
            if oid != nw.get(XML_ID_ATTR):
                raise ValueError(f"{sigle}: xml:id-Reihenfolge geaendert bei {oid}")
            if "".join(ow.itertext()) != "".join(nw.itertext()):
                raise ValueError(f"{sigle}: Text geaendert bei {oid}")
            o_other = {k: v for k, v in ow.attrib.items() if k != "pos"}
            n_other = {k: v for k, v in nw.attrib.items() if k != "pos"}
            if o_other != n_other:
                raise ValueError(f"{sigle}: Fremdattribut geaendert bei {oid}")
            if oid in changed_ids and src_tag in (nw.get("pos") or "").split():
                raise ValueError(f"{sigle}: {src_tag} noch vorhanden an {oid}")

        tmp = tei_path.with_suffix(tei_path.suffix + ".tmp")
        tmp.write_bytes(patched_bytes)
        tmp.replace(tei_path)

    return {
        "sigle": sigle,
        "changed": changed,
        "standalone": standalone,
        "compound": compound,
        "collapsed": collapsed,
    }


def load_lexicon_lookup(lex_path: Path) -> dict[str, tuple[str, str]]:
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
            if t and t not in pos_list:
                pos_list.append(t)
        out[lid] = (orth, " | ".join(pos_list))
    return out


def extract_k1_leftovers(tei_paths: list[Path], lex_path: Path, out_dir: Path) -> list[dict]:
    lex = load_lexicon_lookup(lex_path)
    rows: list[dict] = []
    for path in tei_paths:
        raw = path.read_text(encoding="utf-8")
        body_idx = raw.find("<body")
        if body_idx < 0:
            continue
        # Schneller Vorfilter: nur Dateien mit potenziellen Rest-Tags parsen
        found_leftover = False
        for m in W_OPEN_RE.finditer(raw, body_idx):
            mp = POS_ATTR_RE.search(m.group(1))
            if not mp:
                continue
            for tok in _attr_val(mp, 2, 3).split():
                if tok not in VALID_19 and tok not in LEGACY_SET:
                    found_leftover = True
                    break
            if found_leftover:
                break
        if not found_leftover:
            continue

        sigle = path.name.replace(".tei.xml", "")
        root = etree.parse(str(path)).getroot()
        ws = root.findall(".//tei:body//tei:w", NS)
        forms = [" ".join("".join(w.itertext()).split()) for w in ws]
        for idx, w in enumerate(ws):
            pos_str = (w.get("pos") or "").strip()
            if not pos_str:
                continue
            bad = [t for t in pos_str.split() if t not in VALID_19 and t not in LEGACY_SET]
            if not bad:
                continue
            xid = w.get(XML_ID_ATTR, "")
            lref = (w.get("lemmaRef") or "").strip()
            lid = lref.split()[0].split("#")[-1] if lref else ""
            orth, lex_pos = lex.get(lid, ("", ""))
            lo, hi = max(0, idx - 8), min(len(forms), idx + 9)
            ctx = " ".join(f"[{forms[i]}]" if i == idx else forms[i] for i in range(lo, hi))
            proposal = "SCNJ" if pos_str == "SCJN" else ""
            note = "eindeutiger Tippfehler SCJN -> SCNJ (POS-TAGSET.md §6.2)" if pos_str == "SCJN" else ""
            rows.append({
                "sigle": sigle,
                "xml_id": xid,
                "form": forms[idx],
                "old_pos": pos_str,
                "bad_tags": " ".join(bad),
                "lemma_id": lid,
                "lemma": orth,
                "lexicon_pos": lex_pos,
                "context": ctx,
                "vorschlag": proposal,
                "anmerkung": note,
            })

    out_dir.mkdir(parents=True, exist_ok=True)
    fields = [
        "sigle", "xml_id", "form", "old_pos", "bad_tags",
        "lemma_id", "lemma", "lexicon_pos", "context", "vorschlag", "anmerkung",
    ]
    tsv_path = out_dir / "belege.tsv"
    with open(tsv_path, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(fields) + "\n")
        for r in rows:
            f.write("\t".join(str(r[k]).replace("\t", " ").replace("\n", " ") for k in fields) + "\n")

    tag_counts = Counter(r["bad_tags"] for r in rows)
    sigle_counts = Counter(r["sigle"] for r in rows)
    readme = (
        f"# #27 K1: Nicht-kanonische Rest-Tags (Einzelfallliste)\n\n"
        f"Extrahiert am {date.today().isoformat()} mit `scripts/ingest/pos-disambig/apply-27-k1-k3.py --class k1-extract`. "
        f"Am Korpus ist nichts geändert.\n\n"
        f"- **Gesamt:** {len(rows)} Tokens in {len(sigle_counts)} Dateien "
        f"({', '.join(f'{k}: {v}' for k, v in sorted(sigle_counts.items()))})\n"
        f"- **Nach Tag:** {', '.join(f'`{k}`: {v}' for k, v in tag_counts.most_common())}\n"
        f"- **Regel (`docs/POS-TAGSET.md §6.2`):** `SCJN` -> `SCNJ` deterministisch; "
        f"alle übrigen 95 Belege als Einzelfall-Prüfliste (`belege.tsv`).\n"
    )
    (out_dir / "README.md").write_text(readme, encoding="utf-8")
    return rows


def _worker_k2_k3(args_tuple):
    path, target_class, apply, datum = args_tuple
    return patch_file_k2_k3(path, target_class, apply, datum)


def main(argv=None) -> int:
    ensure_utf8()
    ap = argparse.ArgumentParser(description="Deterministische PoS-Migration K1-K3 (#27)")
    ap.add_argument("--class", dest="target_class", required=True, choices=["k1-extract", "k2", "k3"])
    ap.add_argument("--tei-dir", default=None, help="Optionales TEI-Verzeichnis (Default: tei/ via corpus_files)")
    ap.add_argument("--lexicon", default=None, help="Pfad zu lexicon.xml (fuer k1-extract)")
    ap.add_argument("--out-dir", default=None, help="Ausgabeordner fuer k1-extract oder Provenance")
    ap.add_argument("--jobs", type=int, default=default_jobs(), help="Parallele Prozesse (Default: corpus_files.default_jobs)")
    ap.add_argument("--apply", action="store_true", help="Aenderungen fuer k2/k3 wirklich in tei/ schreiben")
    args = ap.parse_args(argv)

    tei_paths = (
        sorted(Path(args.tei_dir).glob("*.tei.xml"))
        if args.tei_dir
        else [Path(p) for p in corpus_files()]
    )

    if args.target_class == "k1-extract":
        lex_path = Path(args.lexicon) if args.lexicon else (REPO_ROOT / "authority-files" / "lexicon.xml")
        out_dir = Path(args.out_dir) if args.out_dir else (REPO_ROOT / "ingest" / "pos-disambig" / "27-k1-rest")
        rows = extract_k1_leftovers(tei_paths, lex_path, out_dir)
        by_tag = Counter(r["bad_tags"] for r in rows)
        print(f"K1-Extraktion abgeschlossen: {len(rows)} Rest-Tags in {len(tei_paths)} geprueften Dateien")
        print("  Verteilung: " + ", ".join(f"{k}={v}" for k, v in by_tag.most_common()))
        print(f"  Ausgabe: {out_dir}")
        return 0

    datum = date.today().isoformat()
    tasks = [(p, args.target_class, args.apply, datum) for p in tei_paths]
    if args.jobs <= 1 or len(tasks) <= 4:
        results = [_worker_k2_k3(t) for t in tasks]
    else:
        with concurrent.futures.ProcessPoolExecutor(max_workers=args.jobs) as pool:
            results = list(pool.map(_worker_k2_k3, tasks, chunksize=8))

    touched = [r for r in results if r["changed"] > 0]
    tot_changed = sum(r["changed"] for r in touched)
    tot_single = sum(r["standalone"] for r in touched)
    tot_comp = sum(r["compound"] for r in touched)
    tot_coll = sum(r["collapsed"] for r in touched)

    label = "K2 (ART -> DET)" if args.target_class == "k2" else "K3 (GRA -> ADJ)"
    mode = "ANGEWENDET" if args.apply else "TROCKENLAUF"
    print(f"{label} [{mode}]: {tot_changed:,} Tokens in {len(touched)}/{len(tei_paths)} Dateien")
    print(f"  Aufschluesselung: Einzeltags {tot_single:,} + Compounds {tot_comp:,} (davon auf Einzeltag kollabiert: {tot_coll:,})")

    if args.apply and args.out_dir:
        prov_dir = Path(args.out_dir)
        prov_dir.mkdir(parents=True, exist_ok=True)
        prov = (
            f"# #27 {label} Provenance\n\n"
            f"- **Datum:** {datum}\n"
            f"- **Skript:** `scripts/ingest/pos-disambig/apply-27-k1-k3.py --class {args.target_class} --apply`\n"
            f"- **Dateien geändert:** {len(touched)} von {len(tei_paths)}\n"
            f"- **Tokens geändert:** {tot_changed:,} (Einzeltags {tot_single:,} + Compounds {tot_comp:,}, "
            f"davon auf Einzeltag kollabiert {tot_coll:,})\n"
        )
        (prov_dir / "provenance.md").write_text(prov, encoding="utf-8")
        print(f"  Provenance: {prov_dir / 'provenance.md'}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
