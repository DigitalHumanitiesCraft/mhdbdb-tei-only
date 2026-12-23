#!/usr/bin/env python3
"""
Authority Cross-Reference Integrity Audit (Issue #115, Phase 1)

Scans all base TEI corpus files (tei/*.tei.xml, excluding *.disamb.tei.xml) for
cross-references into the authority files and reports *unresolved* targets, i.e.
references that point at an xml:id which does not exist in the target file.

Reference attributes scanned (on any element):
  @lemmaRef  -> lexicon.xml#lemma_N
  @ana       -> lexicon.xml#lemma_N_sense_M
  @corresp   -> variants.xml#type_N   (legacy @wordRef target, migrated in #32)
  @ref       -> persons.xml#person_N, works.xml#work_N, ...
  @target    -> any authority target

Out of scope: internal refs (#fragment without a file part) and external URIs
(http...). The authority->authority direction is covered by
`audit-authority-files.py` (and was clean as of 2026-05-28), with one
exception gated here: --check fails on any #type_N in lexicon.xml sense/@ana
that variants.xml does not carry (extract-variants.py --apply prunes them).

Output:
  scripts/audit/authority-cross-refs-audit.json   (machine-readable, Phase-2 cleanup input)
  console summary

This is a read-only, idempotent diagnostic. The JSON report is a disposable
artifact and should not be committed.

Usage:
    python scripts/audit/check-authority-cross-refs.py                    # Report
    python scripts/audit/check-authority-cross-refs.py --check            # CI-Gate
    python scripts/audit/check-authority-cross-refs.py --update-baseline  # beide Ratschen
    python scripts/audit/check-authority-cross-refs.py --update-baseline=lexicon   # nur #152
    python scripts/audit/check-authority-cross-refs.py --update-baseline=corresp   # nur #370

The committed scripts/audit/lexicon-baseline.json pins the tolerated dangling
lexicon-ID set (#152 ratchet); --check fails on any id outside it.
"""

import concurrent.futures
import io
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from lxml import etree

# Gemeinsame Korpusauswahl (#287).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from corpus_files import PROJECT_ROOT, TEI_DIR, corpus_files, default_jobs  # noqa: E402

# Konvention in scripts/audit/ (#329): Windows-Konsolen laufen auf cp1252,
# und Audit-Skripte geben Korpus- und Lexikonformen aus. Die MHG-Breven ŏ
# und ŭ liegen ausserhalb von cp1252, ein Treffer wuerde das Skript also an
# seiner eigenen Ausgabe toeten. Der Wrapper steht deshalb einheitlich in
# den Skripten, die Korpus- oder Lexikonformen ausgeben, nicht in allen 22.
# Wer eines ergaenzt, das solche Formen druckt, braucht ihn ebenfalls.
# Er deckt nur stdout; wer ueber stderr meldet, braucht ihn dort ebenso.
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ('utf-8', 'utf8'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', line_buffering=True)

XML_NS = '{http://www.w3.org/XML/1998/namespace}'
TEI_NS = '{http://www.tei-c.org/ns/1.0}'

# Reference-bearing attributes to scan, in priority order.
REF_ATTRS = ('lemmaRef', 'ana', 'corresp', 'ref', 'target')

# Authority files live here; we resolve fragments against their xml:id sets.
# An der Repo-Wurzel dieses Skripts verankert wie TEI_DIR, nicht am cwd: sonst
# liest ein Aufruf aus einer anderen Kopie (Worktree) Korpus und Authority aus
# zwei verschiedenen Staenden (fehlerjournal.md 104).
AUTHORITY_DIR = PROJECT_ROOT / 'authority-files'
SCRIPT_DIR = Path(__file__).resolve().parent
JSON_OUT = SCRIPT_DIR / 'authority-cross-refs-audit.json'

NEG_TYPE_RE = re.compile(r'^type_-\d+$')
LEMMA_RE = re.compile(r'^lemma_\d+$')
SENSE_RE = re.compile(r'^lemma_\d+_sense_\d+$')

# CI-Baseline fuer dangling lexicon.xml-Refs (#152): der Bestand ist zu 100 %
# post-Migration-ingest-erzeugt (WZB u.a.), als repo-interner Backfill-Bedarf
# in #115/#44 dokumentiert und bewusst toleriert. Das Gate ist eine Ratsche
# auf der ID-MENGE (nicht auf Zaehlern — Zaehler liessen kompensierende Drift
# durch: +5 neue dangling IDs und -5 gebackfillte im selben PR blieben gruen):
# jede ID ausserhalb der committeten Baseline-Datei wird rot und muss entweder
# sofort backfillt oder bewusst und begruendet via --update-baseline in die
# Baseline aufgenommen werden (KZW-Entscheidung, reviewbarer Datei-Diff).
# Sinkt der Ist-Stand (Backfill gelandet), --update-baseline ausfuehren und
# die geschrumpfte Datei mitcommitten, damit die Ratsche nachzieht.
LEXICON_BASELINE_FILE = SCRIPT_DIR / 'lexicon-baseline.json'

# CI-Baseline fuer lemmatisierte Tokens OHNE @corresp (#370 Punkt 4).
#
# Warum das ueberhaupt ein Gate braucht: ein <w> mit @lemmaRef und ohne
# @corresp ist voellig zulaessig, es ist keine haengende Referenz, und genau
# deshalb hat das Audit oben es nie gesehen. Es prueft VORHANDENE Referenzen,
# und ein fehlendes Attribut ist keine. Die WZB ist so mit 52.163 unsichtbaren
# Tokens durch alle Gates gelaufen (#370): sie sind sauber lemmatisiert, aber
# fuer variants.xml und damit fuer Stufe 2 der Lemma-Aufloesung nicht da.
#
# Das Gate ist eine Ratsche je Sigle: steigt die Zahl irgendwo, wird es rot.
# Ein sprunghafter Anstieg ist ein Ingest-Fehler, ein Rueckgang ist Heilung.
#
# ZU SEINER GRENZE, und die ist derselbe Einwand wie oben bei den lexicon-IDs:
# das hier IST ein Zaehler-Gate und laesst deshalb kompensierende Drift
# innerhalb einer Sigle durch (+5 neue, -5 geheilte im selben PR bleiben
# gruen). Die Mengen-Variante waere hier unverhaeltnismaessig: sie muesste
# zehntausende Token-IDs committen, und anders als bei einer dangling ID ist
# die einzelne Token-ID kein Befund, sondern nur die Summe. Die Sigle ist die
# Granularitaet, auf der der Fehler real auftritt, naemlich als Ingest, der
# eine Phase auslaesst.
CORRESP_BASELINE_FILE = SCRIPT_DIR / 'corresp-coverage-baseline.json'


def count_missing_corresp(tree):
    """Indexierte <w> ohne @corresp in einem Korpusbaum.

    "Indexiert" wie in CONTRACTS §B: nicht-leeres @lemmaRef und nicht-leerer
    Textinhalt. Dieselbe Grundgesamtheit, die auch build-corpus-index.py und
    extract-variants.py lesen, damit die Zahl mit den dortigen vergleichbar
    bleibt.

    Reihenfolge der drei Bedingungen: beide Attributabfragen zuerst, der
    Textjoin zuletzt. Es ist eine Konjunktion, das Ergebnis also identisch,
    aber itertext() laeuft damit nur noch fuer die wenigen Kandidaten statt
    fuer jedes der Millionen bereits verknuepften Tokens.
    """
    n = 0
    for w in tree.iter(f'{TEI_NS}w'):
        if not w.get('lemmaRef'):
            continue
        if w.get('corresp'):
            continue
        if not ''.join(w.itertext()).strip():
            continue
        n += 1
    return n


def orphan_ana_in_lexicon(variant_ids):
    """Verwaiste #type_N in lexicon.xml sense/@ana (Richtung Authority ->
    Authority, die der Korpus-Scan oben nicht sieht, weil er nur tei/ liest).

    Die Mengenfunktion kommt aus extract-variants.py, das dieselben Tokens bei
    --apply entfernt: Bereinigung und Gate sollen dieselbe Menge meinen.
    """
    import importlib.util
    pfad = Path(__file__).resolve().parents[1] / 'sync' / 'extract-variants.py'
    spec = importlib.util.spec_from_file_location('extract_variants', pfad)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    lex = etree.parse(str(AUTHORITY_DIR / 'lexicon.xml')).getroot()
    return mod.orphan_ana_tokens(lex, variant_ids)


def load_corresp_baseline():
    """Sigle -> tolerierte Zahl lemmatisierter Tokens ohne @corresp."""
    if not CORRESP_BASELINE_FILE.exists():
        sys.exit(f'::error file=scripts/audit/corresp-coverage-baseline.json::'
                 f'Baseline-Datei fehlt ({CORRESP_BASELINE_FILE}). Einmalig mit '
                 f'"python scripts/audit/check-authority-cross-refs.py '
                 f'--update-baseline" erzeugen und committen (#370).')
    data = json.loads(CORRESP_BASELINE_FILE.read_text(encoding='utf-8'))
    return data['per_sigle']


def write_corresp_baseline(per_sigle):
    payload = {
        'comment': ('Lemmatisierte Tokens ohne @corresp je Sigle (#370-Ratsche). '
                    'Ein Anstieg ist ein Ingest-Fehler und wird rot; ein '
                    'Rueckgang ist Heilung und will nachgezogen werden. Nur via '
                    'check-authority-cross-refs.py --update-baseline aendern.'),
        'updated': date.today().isoformat(),
        'total': sum(per_sigle.values()),
        'per_sigle': dict(sorted(per_sigle.items())),
    }
    CORRESP_BASELINE_FILE.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def load_baseline():
    """Tolerierte dangling lexicon-IDs (Set) aus der committeten Baseline."""
    if not LEXICON_BASELINE_FILE.exists():
        sys.exit(f'::error file=scripts/audit/lexicon-baseline.json::'
                 f'Baseline-Datei fehlt ({LEXICON_BASELINE_FILE}). Einmalig mit '
                 f'"python scripts/audit/check-authority-cross-refs.py '
                 f'--update-baseline" erzeugen und committen (#152).')
    data = json.loads(LEXICON_BASELINE_FILE.read_text(encoding='utf-8'))
    return set(data['tolerated_ids'])


def write_baseline(ids):
    payload = {
        'comment': ('Tolerierte dangling lexicon.xml-IDs (#152/#115-Ratsche). '
                    'Nur via check-authority-cross-refs.py --update-baseline '
                    'aendern — Aufnahme neuer IDs ist eine KZW-Entscheidung.'),
        'updated': date.today().isoformat(),
        'count': len(ids),
        'tolerated_ids': sorted(ids),
    }
    LEXICON_BASELINE_FILE.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def collect_ids(filepath):
    """Return the set of all xml:id values in an XML file."""
    ids = set()
    tree = etree.parse(str(filepath))
    for elem in tree.iter():
        if not isinstance(elem.tag, str):
            continue
        xid = elem.get(f'{XML_NS}id')
        if xid:
            ids.add(xid)
    return ids


def sigle_of(filepath):
    """ABG.tei.xml -> ABG"""
    return filepath.name.split('.', 1)[0]


def build_authority_ids():
    """filename -> set of xml:id for every authority file."""
    auth_ids = {}
    for f in sorted(AUTHORITY_DIR.glob('*.xml')):
        ids = collect_ids(f)
        auth_ids[f.name] = ids
        print(f'  {f.name:20} {len(ids):>9,} ids')
    return auth_ids


def iter_refs(elem):
    """Yield (attribute, target_file, fragment) for authority-targeted refs.

    Splits whitespace-separated value lists (@ana/@corresp may carry several).
    Skips internal (#frag) and external (http...) references.
    """
    for attr in REF_ATTRS:
        val = elem.get(attr)
        if not val:
            continue
        for token in val.split():
            if '#' not in token:
                continue
            target_file, fragment = token.split('#', 1)
            if not target_file or not target_file.endswith('.xml'):
                continue  # internal or non-authority target
            yield attr, target_file, fragment


# Paralleler Scan (#284-Muster): der Worker parst eine Datei und gibt nur das
# zurueck, was die Aggregation braucht, naemlich die NICHT aufgeloesten Refs in
# Dokumentreihenfolge. Die Aggregation selbst bleibt im Elternprozess und laeuft
# in Dateireihenfolge, damit Zaehler, Einfuegereihenfolgen und damit der
# JSON-Bericht byte-gleich zur seriellen Fassung bleiben.
_AUTH_IDS = None


def _scan_init(auth_ids):
    global _AUTH_IDS
    _AUTH_IDS = auth_ids


def scan_file(fp):
    """(sigle, ohne @corresp, gescannte Refs, [(attr, tf, frag), ...] unaufgeloest)."""
    tree = etree.parse(str(fp))
    unresolved = []
    scanned = 0
    for elem in tree.iter():
        if not isinstance(elem.tag, str):
            continue
        for attr, tf, frag in iter_refs(elem):
            scanned += 1
            ids = _AUTH_IDS.get(tf)
            if ids is not None and frag in ids:
                continue
            unresolved.append((attr, tf, frag))
    return sigle_of(fp), count_missing_corresp(tree), scanned, unresolved


def iter_scans(files, auth_ids, jobs):
    """scan_file je Datei IN DATEIREIHENFOLGE. Gestartet wird mit der groessten:
    nach Namen kaemen OVG (66 MB), PL1 und PL2 so spaet dran, dass am Ende ein
    Worker allein laeuft (22.12.2026, acht Worker: Scan 14 s gegen 10,5 s)."""
    if jobs <= 1:
        _scan_init(auth_ids)
        yield from map(scan_file, files)
        return
    with concurrent.futures.ProcessPoolExecutor(
            max_workers=jobs, initializer=_scan_init, initargs=(auth_ids,)) as pool:
        laeufe = {f: pool.submit(scan_file, f)
                  for f in sorted(files, key=lambda f: f.stat().st_size, reverse=True)}
        try:
            for f in files:
                yield laeufe.pop(f).result()
        except BaseException:
            # sonst wartet das Verlassen des Pools auf alle uebrigen Dateien
            pool.shutdown(wait=False, cancel_futures=True)
            raise


def main():
    check = '--check' in sys.argv
    # Zwei Ratschen, zwei Anlaesse. Die #152-Ratsche wird nur nach einer
    # KZW-Entscheidung nachgezogen, die #370-Ratsche dagegen rein mechanisch,
    # sobald ein PR @corresp heilt. Beide am selben nackten Flag haengen zu
    # lassen hiesse: wer die #370-Ratsche nachzieht, nimmt still auch neue
    # dangling lexicon-IDs in die Baseline auf, und genau das soll die
    # #152-Ratsche verhindern. Deshalb nennen die beiden Warntexte unten den
    # jeweiligen Bereich. Das nackte Flag bleibt "beides", damit die in #152
    # dokumentierte Aufrufform weiter gilt.
    update_scope = None
    jobs = default_jobs()
    for arg in sys.argv[1:]:
        if arg.startswith('--jobs='):
            jobs = int(arg.split('=', 1)[1])
            if jobs < 1:
                print('--jobs muss mindestens 1 sein')
                return 1
        elif arg == '--update-baseline':
            update_scope = 'all'
        elif arg.startswith('--update-baseline='):
            update_scope = arg.split('=', 1)[1]
    if update_scope not in (None, 'all', 'lexicon', 'corresp'):
        print(f'Unbekannter Bereich "{update_scope}". '
              f'Erlaubt: --update-baseline[=lexicon|corresp|all]')
        return 1
    update_baseline = update_scope is not None
    if not TEI_DIR.exists() or not AUTHORITY_DIR.exists():
        print(f'Error: tei/ oder authority-files/ fehlt unter {PROJECT_ROOT}')
        return 1

    print('Building authority id-sets...')
    auth_ids = build_authority_ids()

    base_files = corpus_files(mit_ersetzten=True)
    jobs = min(jobs, len(base_files)) or 1
    print(f'\nScanning {len(base_files)} base corpus files with {jobs} worker process(es)...')

    total_scanned = 0
    total_unresolved = 0

    by_target = Counter()                     # target_file -> unresolved count
    by_attr = Counter()                       # attribute -> unresolved count
    distinct = defaultdict(lambda: {'count': 0, 'sigles': set()})  # (tf, frag) -> ...
    per_sigle = defaultdict(lambda: {'unresolved': 0, 'ids': Counter(), 'by_target': Counter()})
    missing_target_files = Counter()          # referenced .xml that we do not have
    missing_corresp = {}                      # sigle -> indexierte <w> ohne @corresp (#370)

    scans = iter_scans(base_files, auth_ids, jobs)
    for i, (sigle, ohne_corresp, scanned, unresolved) in enumerate(scans):
        if (i + 1) % 100 == 0:
            print(f'  {i + 1}/{len(base_files)}...', flush=True)
        missing_corresp[sigle] = ohne_corresp
        total_scanned += scanned
        for attr, tf, frag in unresolved:
            if tf not in auth_ids:
                missing_target_files[tf] += 1
            total_unresolved += 1
            by_target[tf] += 1
            by_attr[attr] += 1
            d = distinct[(tf, frag)]
            d['count'] += 1
            d['sigles'].add(sigle)
            ps = per_sigle[sigle]
            ps['unresolved'] += 1
            ps['ids'][f'{tf}#{frag}'] += 1
            ps['by_target'][tf] += 1
    scans.close()

    print(f'  done. {total_scanned:,} authority-targeted refs scanned.\n')

    # ---- categorise distinct unresolved ----
    distinct_pairs = [(tf, frag, info['count'], sorted(info['sigles']))
                      for (tf, frag), info in distinct.items()]
    distinct_pairs.sort(key=lambda x: (-x[2], x[0], x[1]))

    by_target_distinct = Counter()
    for tf, frag, cnt, sigles in distinct_pairs:
        by_target_distinct[tf] += 1

    # Negative type-IDs (variants.xml placeholders, the chsteiner question)
    neg_type = {}
    for tf, frag, cnt, sigles in distinct_pairs:
        if tf == 'variants.xml' and NEG_TYPE_RE.match(frag):
            neg_type[frag] = {'count': cnt, 'sigle_count': len(sigles)}

    # lexicon split: lemma corpses vs sense corpses
    lex_lemma = {}
    lex_sense = {}
    lex_other = {}
    for tf, frag, cnt, sigles in distinct_pairs:
        if tf != 'lexicon.xml':
            continue
        rec = {'count': cnt, 'sigles': sigles}
        if SENSE_RE.match(frag):
            lex_sense[frag] = rec
        elif LEMMA_RE.match(frag):
            lex_lemma[frag] = rec
        else:
            lex_other[frag] = rec

    neg_type_total = sum(v['count'] for v in neg_type.values())

    # ---- per-sigle top list ----
    sigle_rows = sorted(per_sigle.items(), key=lambda kv: -kv[1]['unresolved'])
    by_sigle_top = {}
    for sigle, info in sigle_rows[:40]:
        by_sigle_top[sigle] = {
            'unresolved': info['unresolved'],
            'by_target': dict(info['by_target']),
            'top_ids': dict(info['ids'].most_common(10)),
        }
    by_sigle_counts = {s: info['unresolved'] for s, info in sigle_rows}

    pct = (total_unresolved / total_scanned * 100) if total_scanned else 0.0

    report = {
        'meta': {
            'date': date.today().isoformat(),
            'script': 'scripts/audit/check-authority-cross-refs.py',
            'issue': 115,
            'corpus_files_scanned': len(base_files),
            'ref_attributes': list(REF_ATTRS),
        },
        'summary': {
            'total_refs_scanned': total_scanned,
            'total_unresolved': total_unresolved,
            'unresolved_pct': round(pct, 2),
            'distinct_unresolved_pairs': len(distinct_pairs),
        },
        'by_target_file': {
            tf: {'unresolved_refs': by_target[tf], 'distinct_ids': by_target_distinct[tf]}
            for tf in sorted(by_target, key=lambda t: -by_target[t])
        },
        'by_attribute': dict(by_attr.most_common()),
        'missing_target_files': dict(missing_target_files.most_common()),
        'negative_type_ids': {
            'distinct': len(neg_type),
            'total_refs': neg_type_total,
            'by_id': dict(sorted(neg_type.items(), key=lambda kv: -kv[1]['count'])),
        },
        'lexicon_corpses': {
            'lemma_ids': {'distinct': len(lex_lemma), 'refs': sum(r['count'] for r in lex_lemma.values())},
            'sense_ids': {'distinct': len(lex_sense), 'refs': sum(r['count'] for r in lex_sense.values())},
            'other': {'distinct': len(lex_other), 'refs': sum(r['count'] for r in lex_other.values())},
            'lemma_detail': dict(sorted(lex_lemma.items(), key=lambda kv: -kv[1]['count'])),
            'sense_detail': dict(sorted(lex_sense.items(), key=lambda kv: -kv[1]['count'])),
            'other_detail': lex_other,
        },
        'top_unresolved_ids': [
            {'target': tf, 'id': frag, 'refs': cnt, 'sigle_count': len(sigles)}
            for tf, frag, cnt, sigles in distinct_pairs[:100]
        ],
        'by_sigle_top40': by_sigle_top,
        'by_sigle_counts': by_sigle_counts,
        # Full distinct list for Phase-2 cleanup (target, id, ref-count, sigles).
        'distinct_unresolved': [
            {'target': tf, 'id': frag, 'refs': cnt, 'sigles': sigles}
            for tf, frag, cnt, sigles in distinct_pairs
        ],
    }

    with open(JSON_OUT, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    # ---- console summary ----
    print('=' * 60)
    print('Authority Cross-Reference Integrity Audit (#115)')
    print('=' * 60)
    print(f'Refs scanned:            {total_scanned:>12,}')
    print(f'Unresolved:              {total_unresolved:>12,}  ({pct:.2f} %)')
    print(f'Distinct (target, id):   {len(distinct_pairs):>12,}')
    print()
    print('By target file (unresolved refs / distinct ids):')
    for tf, info in report['by_target_file'].items():
        print(f'  {tf:20} {info["unresolved_refs"]:>10,} / {info["distinct_ids"]:>7,}')
    if missing_target_files:
        print('\nReferenced files NOT present in authority-files/:')
        for tf, c in missing_target_files.most_common():
            print(f'  {tf:20} {c:>10,}')
    print('\nBy attribute (unresolved):')
    for attr, c in by_attr.most_common():
        print(f'  @{attr:18} {c:>10,}')
    print(f'\nNegative type-IDs (variants.xml): {len(neg_type)} distinct, {neg_type_total:,} refs')
    for frag, info in list(report['negative_type_ids']['by_id'].items())[:8]:
        print(f'  {frag:16} {info["count"]:>9,} refs  ({info["sigle_count"]} sigles)')
    lc = report['lexicon_corpses']
    print(f'\nlexicon.xml corpses: '
          f'{lc["lemma_ids"]["distinct"]} lemma-ids ({lc["lemma_ids"]["refs"]:,} refs), '
          f'{lc["sense_ids"]["distinct"]} sense-ids ({lc["sense_ids"]["refs"]:,} refs), '
          f'{lc["other"]["distinct"]} other')
    print(f'\nTop unresolved sigles:')
    for sigle, info in sigle_rows[:8]:
        print(f'  {sigle:8} {info["unresolved"]:>10,}')
    print(f'\nReport written: {JSON_OUT}')

    current_lex_ids = {frag for tf, frag, cnt, sigles in distinct_pairs
                       if tf == 'lexicon.xml'}

    # #370: lemmatisierte Tokens ohne @corresp, je Sigle. Keine haengende
    # Referenz, deshalb oben unsichtbar, siehe Kommentar an CORRESP_BASELINE_FILE.
    corresp_now = {s: n for s, n in missing_corresp.items() if n}
    print(f'\nLemmatisierte Tokens ohne @corresp: '
          f'{sum(corresp_now.values()):,} in {len(corresp_now)} von '
          f'{len(base_files)} Dateien')
    for sigle, n in sorted(corresp_now.items(), key=lambda x: -x[1])[:8]:
        print(f'  {sigle:8} {n:>10,}')

    if update_baseline:
        if update_scope in ('all', 'lexicon'):
            write_baseline(current_lex_ids)
            print(f'\nBaseline geschrieben: {LEXICON_BASELINE_FILE} '
                  f'({len(current_lex_ids)} tolerierte IDs). Diff reviewen und '
                  f'committen — Aufnahme NEUER IDs ist eine KZW-Entscheidung (#152).')
        if update_scope in ('all', 'corresp'):
            write_corresp_baseline(corresp_now)
            print(f'Baseline geschrieben: {CORRESP_BASELINE_FILE} '
                  f'({sum(corresp_now.values()):,} Tokens in {len(corresp_now)} '
                  f'Sigeln, #370).')
        return 0

    if check:
        # CI gate: variants/persons/works/concepts/genres/names must resolve fully.
        # lexicon.xml carries a known ingest-backfill baseline (#44/#115) and is
        # gated as an ID-set ratchet (#152): any id outside the committed
        # baseline fails, the tolerated legacy set passes.
        # by_target enthaelt Refs auf komplett fehlende Zieldateien bereits
        # (jeder Ref auf eine unbekannte Datei ist unresolved); sie NOCHMAL aus
        # missing_target_files zu addieren zaehlte 2N statt N (#171 F68).
        offenders = {tf: c for tf, c in by_target.items() if tf != 'lexicon.xml'}
        if offenders:
            print('\nCI CHECK FAILED: unresolved corpus->authority refs outside lexicon.xml:')
            for tf, c in sorted(offenders.items(), key=lambda x: -x[1]):
                print(f'  {tf}: {c:,}')
            return 1
        baseline = load_baseline()
        new_ids = current_lex_ids - baseline
        stale_ids = baseline - current_lex_ids
        lex_refs = by_target.get('lexicon.xml', 0)
        if new_ids:
            sample = ', '.join(sorted(new_ids)[:10])
            print(f'\n::error file=scripts/audit/lexicon-baseline.json::'
                  f'CI CHECK FAILED: {len(new_ids)} NEUE dangling lexicon-IDs '
                  f'ausserhalb der Baseline (#152), z.B. {sample}. Ein Ingest hat '
                  f'Refs auf nicht existierende lexicon-IDs eingefuehrt. Entweder '
                  f'die fehlenden Lemmata/Senses in lexicon.xml backfillen '
                  f'(DATA-MODEL.md -> Ingest procedure, Backfill-Phase) oder die '
                  f'IDs bewusst und begruendet via --update-baseline tolerieren '
                  f'(KZW-Entscheidung, reviewbarer Datei-Diff). Details: '
                  f'scripts/audit/authority-cross-refs-audit.json -> lexicon_corpses.')
            return 1
        # #370-Ratsche: je Sigle darf die Zahl fallen, nie steigen.
        corresp_baseline = load_corresp_baseline()
        gestiegen = {s: (corresp_baseline.get(s, 0), n)
                     for s, n in corresp_now.items()
                     if n > corresp_baseline.get(s, 0)}
        if gestiegen:
            zeilen = ', '.join(f'{s} {alt:,} auf {neu:,}'
                               for s, (alt, neu) in sorted(gestiegen.items()))
            print(f'\n::error file=scripts/audit/corresp-coverage-baseline.json::'
                  f'CI CHECK FAILED: in {len(gestiegen)} Sigel(n) sind mehr '
                  f'lemmatisierte Tokens ohne @corresp als in der Baseline '
                  f'({zeilen}). Das ist zulaessige Auszeichnung, aber ein '
                  f'Anstieg heisst, dass ein Ingest die Variantenverknuepfung '
                  f'ausgelassen hat: die Tokens sind fuer variants.xml und '
                  f'damit fuer Stufe 2 der Lemma-Aufloesung unsichtbar (#370). '
                  f'Entweder @corresp nachtragen oder den Anstieg bewusst und '
                  f'begruendet via --update-baseline aufnehmen.')
            return 1
        # Verwaiste Typ-Tokens in lexicon.xml sense/@ana: keine Ratsche, 0 ist
        # der einzige zulaessige Stand, weil extract-variants.py --apply sie im
        # selben Lauf entfernt, in dem sie entstehen.
        ana_orphans = orphan_ana_in_lexicon(auth_ids['variants.xml'])
        if ana_orphans:
            n = sum(len(o) for _, o in ana_orphans.values())
            sample = ', '.join(f'{sid} {" ".join(o)}' for sid, (_, o)
                               in sorted(ana_orphans.items())[:3])
            print(f'\n::error file=authority-files/lexicon.xml::'
                  f'CI CHECK FAILED: {n} Typ-Tokens in {len(ana_orphans)} '
                  f'sense/@ana zeigen auf Typen, die variants.xml nicht fuehrt '
                  f'(z.B. {sample}). "python scripts/sync/extract-variants.py '
                  f'--apply" entfernt sie; lexicon.xml mitcommitten.')
            return 1
        gefallen = {s: (alt, corresp_now.get(s, 0))
                    for s, alt in corresp_baseline.items()
                    if corresp_now.get(s, 0) < alt}
        print(f'\nCI CHECK OK: variants/persons/works/concepts/genres/names = 0 unresolved. '
              f'lexicon.xml = {lex_refs:,} refs / {len(current_lex_ids):,} distinct ids, '
              f'alle innerhalb der Baseline ({len(baseline):,} tolerierte IDs, #44/#115/#152). '
              f'Tokens ohne @corresp = {sum(corresp_now.values()):,}, keine Sigle ueber '
              f'ihrer Baseline (#370). Verwaiste Typ-Tokens in lexicon.xml '
              f'sense/@ana = 0.')
        if gefallen:
            zeilen = ', '.join(f'{s} {alt:,} auf {neu:,}'
                               for s, (alt, neu) in sorted(gefallen.items()))
            print(f'::warning file=scripts/audit/corresp-coverage-baseline.json::'
                  f'{len(gefallen)} Sigel tragen weniger Tokens ohne @corresp als '
                  f'die Baseline ({zeilen}). Ratsche nachziehen: '
                  f'"python scripts/audit/check-authority-cross-refs.py '
                  f'--update-baseline=corresp" ausfuehren und die Datei '
                  f'mitcommitten. Der Bereich ist Absicht: das nackte Flag '
                  f'schriebe auch lexicon-baseline.json neu (#152).')
        if stale_ids:
            print(f'::warning file=scripts/audit/lexicon-baseline.json::'
                  f'{len(stale_ids)} Baseline-IDs sind nicht mehr dangling '
                  f'(Backfill/Korpus-Korrektur gelandet). Ratsche nachziehen: '
                  f'"python scripts/audit/check-authority-cross-refs.py '
                  f'--update-baseline=lexicon" ausfuehren und die geschrumpfte '
                  f'Datei mitcommitten (#152).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
