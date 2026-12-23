#!/usr/bin/env python3
"""Full two-stage RelaxNG validation for the MHDBDB corpus + authority files.

Runs each file against:
  Stage 1: tei_all.rng            (TEI P5 conformance)
  Stage 2: mhdbdb.rng              (corpus files only)
           mhdbdb-authority.rng    (authority files only)
           — whichever matches the file's location.

Python-native via lxml.etree.RelaxNG — no jing/java dependency. The
former version of this script only did structural Python assertions
because it was written before we knew lxml could handle RELAX NG
natively, and before we had the .rng files generated via rnc2rng.
Those assertions are now redundant with mhdbdb.rng itself, so they
are retired.

## Removed structural Python checks (history)

The pre-2026-04-15 version of this script performed these custom
Python-level assertions in addition to a well-formedness check:

  * Non-standard attributes: `@meaningRef` / `@wordRef` on `<w>`
  * `div/@type` whitelist (chapter, section, number, song, parallel,
    colophon, recipe)
  * `<suppplied>` typo detection (should be `<supplied>`)
  * `<seg type="pc">` forbidden (should be `<pc>`)
  * `<l>` forbidden in the 18 prose files listed in PROSE_SIGLES

All five checks are now enforced by schema/mhdbdb.rnc itself:

  * Non-standard attributes — excluded from the `w` pattern
  * `div/@type` — Enum in the `div` pattern
  * `<supplied>` — element is explicitly named (a typo-variant would
    fail the Stage-1 tei_all check as an unknown element)
  * `<pc>` — explicit element, no `seg type="pc"` accepted
  * Prose files — structurally enforced via the mixed-content model
    plus the GAP comments in mhdbdb.rnc

If a future migration reintroduces any of these patterns and fails to
update the schema, the existing Stage-2 validation will catch it.
Adding a parallel Python-only "strict mode" would duplicate logic and
drift over time. If a new invariant is discovered that RelaxNG cannot
express (e.g., a cross-file constraint like `@lemmaRef` pointing at a
real lemma in lexicon.xml), that should become a Stage-3 check — not
something bolted onto this validator. See docs/DECISIONS.md ADR-013
for the "Daten vor Schema" policy and docs/features/032-schema-followup.md
P3 section for Schematron candidates.

Usage:
    python scripts/audit/validate-corpus.py                      # all 667 + 8
    python scripts/audit/validate-corpus.py --sample ABG PUC     # specific sigles
    python scripts/audit/validate-corpus.py --corpus-only        # skip authority
    python scripts/audit/validate-corpus.py --authority-only     # skip corpus
    python scripts/audit/validate-corpus.py --fail-fast          # stop on first fail
    python scripts/audit/validate-corpus.py --jobs 1             # serial (default: min(8, cores))

Exit code: 1 on any Stage-2 failure, and on a full run also on a
Stage-1 failure of a file outside the known #30-baseline
(docs/TEI-MODEL.md §10); 2 if the schemas do not load or there is
nothing to validate; 0 otherwise. Baseline files do not fail the
run: they carry deliberate GAP patterns the custom schema accepts. A
file that newly fails tei_all (NEW) is red since 2026-11-03 (chsteiner;
until then only a printed hint): fix the data, or add the file to
KNOWN_TEI_ALL_BASELINE and TEI-MODEL.md §10 with its GAP category.
A baseline file that became valid (GONE) stays a hint. Runs on a
subset (--sample, --corpus-only, --authority-only) never compare
against the baseline.
"""
import argparse
import concurrent.futures
import glob
import io
import sys
import time
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ('utf-8', 'utf8'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', line_buffering=True)

from lxml import etree

# Gemeinsame Vorgabe fuer --jobs (#284), wie in build-corpus-index.py und extract-variants.py.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from corpus_files import default_jobs  # noqa: E402

# Alle Pfade an der Repo-Wurzel dieses Skripts verankert, nicht am cwd: aus
# einer anderen Kopie (Worktree) aufgerufen, validierte es sonst still die
# Dateien dieser anderen Kopie (fehlerjournal.md 104).
REPO = Path(__file__).resolve().parents[2]
SCHEMA_TEI_ALL = str(REPO / 'schema' / 'tei_all.rng')
SCHEMA_MHDBDB = str(REPO / 'schema' / 'mhdbdb.rng')
SCHEMA_MHDBDB_AUTH = str(REPO / 'schema' / 'mhdbdb-authority.rng')

# Known baseline (#30, since #139 with the four COR_* files): 39 corpus files that are not
# strict-tei_all-valid because they contain patterns documented as
# GAPs in mhdbdb.rnc (TKR, VOR and FDS: no GAP comment). They are listed in TEI-MODEL.md §10 with the
# GAP-Kategorie they fall under. Keep this set in sync with that doc.
KNOWN_TEI_ALL_BASELINE = frozenset({
    # @reason auf <w> (Compound-POS-Split wie wiltu = wilt + du)
    'ABS.tei.xml', 'AC1.tei.xml', 'AC2.tei.xml', 'AC3.tei.xml',
    'ADP.tei.xml', 'AGS.tei.xml', 'ENE.tei.xml', 'FLG.tei.xml',
    'FR1.tei.xml', 'FR3.tei.xml', 'JT.tei.xml', 'ROT.tei.xml',
    # <hi> direkt in Block-Kontext ohne Wrapper
    'DAL.tei.xml', 'DBK.tei.xml', 'DBS.tei.xml', 'DKA.tei.xml',
    'DKF.tei.xml', 'DKI.tei.xml', 'DKM.tei.xml', 'DKR.tei.xml',
    # <div> an von tei_all nicht erwarteter Position
    'DES2.tei.xml', 'DJEM.tei.xml', 'LVS.tei.xml', 'PUL.tei.xml',
    'RDS.tei.xml', 'RDV.tei.xml', 'RVB.tei.xml',
    # <w> direkt in Block-Kontext ohne Wrapper
    'DDE.tei.xml', 'KAA.tei.xml', 'PKP.tei.xml', 'PUC.tei.xml',
    # <p> an unerwarteter Position
    'LZT.tei.xml',
    # <w> direkt in <lg>, nach dem letzten <l>
    'FDS.tei.xml',
    # <head> nach <l> im selben <div>
    'TKR.tei.xml',
    # leeres <listPerson/> im Header
    'VOR.tei.xml',
    # <p>, <ab> oder <head> nach einem verschachtelten <div> (#139): das Elternrezept
    # laeuft nach dem Unterrezept weiter; die Segmentierung bleibt wie in der Quelle
    'COR_BS1.tei.xml', 'COR_GR1.tei.xml', 'COR_M11.tei.xml', 'COR_W1.tei.xml',
})
KNOWN_TEI_ALL_BASELINE_COUNT = len(KNOWN_TEI_ALL_BASELINE)  # 39


def load_schemas():
    tei_all = etree.RelaxNG(etree.parse(SCHEMA_TEI_ALL))
    mhdbdb = etree.RelaxNG(etree.parse(SCHEMA_MHDBDB))
    auth = etree.RelaxNG(etree.parse(SCHEMA_MHDBDB_AUTH))
    return tei_all, mhdbdb, auth


def validate_one(path, tei_all, stage2_schema, stage2_name):
    """Return (ok_s1, ok_s2, stage2_err_string_or_None)."""
    try:
        tree = etree.parse(str(path))
    except etree.XMLSyntaxError as e:
        return False, False, f'NOT WELL-FORMED: {e}'
    ok1 = tei_all.validate(tree)
    ok2 = stage2_schema.validate(tree)
    err = None
    if not ok2:
        err = '; '.join(str(e)[:200] for e in list(stage2_schema.error_log)[:2])
    return ok1, ok2, err


# Parallel: jeder Worker kompiliert die drei Schemata einmal im Initializer.
# Kompilierte RelaxNG-Objekte ueberleben keine Prozessgrenze, deshalb gehen
# nur Pfad und Schema-Name hinueber und nur drei Werte zurueck.
_SCHEMAS = None


def _worker_init():
    global _SCHEMAS
    tei_all, mhdbdb, auth = load_schemas()
    _SCHEMAS = {'tei_all': tei_all, 'mhdbdb': mhdbdb, 'mhdbdb-authority': auth}


def _validate_job(job):
    path, s2_name = job
    return validate_one(Path(path), _SCHEMAS['tei_all'], _SCHEMAS[s2_name], s2_name)


def iter_results(files, jobs):
    """Ergebnisse IN EINGABEREIHENFOLGE, damit Fortschritt, --fail-fast und
    Fehlerliste dieselben bleiben wie seriell (executor.map, nicht
    as_completed). chunksize=1 aus demselben Grund wie in
    build-corpus-index.py: die Dateigroessen streuen ueber Groessenordnungen.
    Bricht der Aufrufer ab (--fail-fast), canceled der map-Generator die
    offenen Futures in seinem finally."""
    if jobs <= 1:
        for path, s2_schema, s2_name in files:
            yield validate_one(path, _SCHEMAS['tei_all'], s2_schema, s2_name)
        return
    with concurrent.futures.ProcessPoolExecutor(max_workers=jobs,
                                                initializer=_worker_init) as pool:
        yield from pool.map(_validate_job, [(str(p), n) for p, _, n in files], chunksize=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sample', nargs='+', help='limit to specific sigles')
    ap.add_argument('--corpus-only', action='store_true', help='skip authority-files/')
    ap.add_argument('--authority-only', action='store_true', help='skip tei/')
    ap.add_argument('--fail-fast', action='store_true', help='stop on first stage-2 fail')
    ap.add_argument('--jobs', type=int, default=default_jobs(),
                    help='Worker-Prozesse (Vorgabe min(8, Kerne); 1 = seriell)')
    args = ap.parse_args()
    if args.jobs < 1:
        ap.error('--jobs muss mindestens 1 sein')

    # Auch bei --jobs > 1 einmal im Elternprozess: ein kaputtes Schema soll
    # mit Exit 2 und eigener Meldung enden, nicht als Fehler im Worker-Pool.
    global _SCHEMAS
    print('Loading schemas...')
    try:
        tei_all, mhdbdb, auth = load_schemas()
    except Exception as e:
        print(f'ERROR loading schemas: {e}', file=sys.stderr)
        sys.exit(2)
    _SCHEMAS = {'tei_all': tei_all, 'mhdbdb': mhdbdb, 'mhdbdb-authority': auth}

    # Build the work list
    files = []  # list of (path, stage2_schema, stage2_label)
    if args.sample:
        for s in args.sample:
            p_corpus = REPO / 'tei' / f'{s}.tei.xml'
            p_auth = REPO / 'authority-files' / f'{s}.xml'
            if p_corpus.exists():
                files.append((p_corpus, mhdbdb, 'mhdbdb'))
            elif p_auth.exists():
                files.append((p_auth, auth, 'mhdbdb-authority'))
            else:
                print(f'  MISSING: {s}')
    else:
        if not args.authority_only:
            # Bewusst NICHT corpus_files() aus scripts/corpus_files.py (#287):
            # dieses Skript fragt nicht "was ist der Korpus", sondern "ist jede
            # XML-Datei in diesen beiden Verzeichnissen schema-valide". Ein
            # versehentlich in tei/ liegender .disamb.-Zwischenstand soll hier
            # geprueft und nicht stillschweigend uebersprungen werden.
            for f in sorted(glob.glob(str(REPO / 'tei' / '*.tei.xml'))):
                files.append((Path(f), mhdbdb, 'mhdbdb'))
        if not args.corpus_only:
            for f in sorted(glob.glob(str(REPO / 'authority-files' / '*.xml'))):
                files.append((Path(f), auth, 'mhdbdb-authority'))

    if not files:
        print('Nothing to validate.', file=sys.stderr)
        sys.exit(2)

    jobs = min(args.jobs, len(files))
    print(f'Validating {len(files)} file(s) with {jobs} worker process(es)...')

    n_ok = 0
    n_s1_fail = 0
    n_s2_fail = 0
    s2_fails = []  # (path, stage2_name, err)
    s1_fail_files = []
    t0 = time.time()

    ergebnisse = iter_results(files, jobs)
    for i, ((path, s2_schema, s2_name), (ok1, ok2, err)) in enumerate(zip(files, ergebnisse), 1):
        if i % 100 == 0:
            print(f'  {i}/{len(files)} (elapsed {time.time() - t0:.0f}s)')
        if ok1 and ok2:
            n_ok += 1
        if not ok1:
            n_s1_fail += 1
            s1_fail_files.append(path.name)
        if not ok2:
            n_s2_fail += 1
            s2_fails.append((path.name, s2_name, err))
            if args.fail_fast:
                break
    ergebnisse.close()

    elapsed = time.time() - t0
    print()
    print(f'DONE in {elapsed:.0f}s')
    print(f'  Fully valid:        {n_ok}/{len(files)}')
    print(f'  Stage-1 fails:      {n_s1_fail}  (known baseline: {KNOWN_TEI_ALL_BASELINE_COUNT} corpus files)')
    print(f'  Stage-2 fails:      {n_s2_fail}')

    # Baseline check only makes sense for the full corpus run — on a
    # --sample or --corpus-only/--authority-only subset the number
    # naturally differs and a warning would be noise.
    is_full_run = not (args.sample or args.corpus_only or args.authority_only)
    new_fails = []
    if is_full_run:
        actual_s1 = set(s1_fail_files)
        new_fails = sorted(actual_s1 - KNOWN_TEI_ALL_BASELINE)
        missing = sorted(KNOWN_TEI_ALL_BASELINE - actual_s1)

        if n_s1_fail != KNOWN_TEI_ALL_BASELINE_COUNT:
            delta = n_s1_fail - KNOWN_TEI_ALL_BASELINE_COUNT
            marker = 'ABOVE baseline' if delta > 0 else 'below baseline'
            print(f'  WARN: stage-1 count {marker} by {abs(delta)}')

        if new_fails or missing:
            print(f'  Baseline drift vs TEI-MODEL.md §10:')
            for name in new_fails:
                print(f'    + NEW    {name}  (not in baseline, fails the run: fix the data or add it to the baseline)')
            for name in missing:
                print(f'    - GONE   {name}  (was in baseline, now valid — baseline can be shrunk)')
        elif s1_fail_files and n_s1_fail == KNOWN_TEI_ALL_BASELINE_COUNT:
            # Count matches baseline exactly — no drift, no need to dump the list.
            pass

    if s2_fails:
        print()
        print('Stage-2 failures (these break the build):')
        for name, stage, err in s2_fails[:20]:
            print(f'  {name}  ({stage})')
            if err:
                print(f'    {err}')

    if new_fails:
        print()
        print(f'Stage-1 failures outside the baseline (these break the build since 2026-11-03): {len(new_fails)}')
    # Nach einem --fail-fast-Abbruch ist die Stage-1-Liste unvollstaendig;
    # dann ist n_s2_fail > 0 und der Lauf ohnehin rot.
    sys.exit(1 if n_s2_fail > 0 or new_fails else 0)


if __name__ == '__main__':
    main()
